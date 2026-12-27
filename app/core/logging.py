"""Loguru based logging setup, with uvicorn/stdlib logs routed through it."""

import logging
import sys

from loguru import logger

from app.core.config import settings


class _InterceptHandler(logging.Handler):
    """Redirects stdlib logging records into loguru."""

    def emit(self, record: logging.LogRecord) -> None:
        try:
            level: str | int = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        msg = record.getMessage()

        # Demote background pool cancellation & telemetry exporter noise so transient
        # upstream blips (e.g. Grafana OTLP 500 or shutdown timeout) do not fire
        # Sentry ERROR alerts or loop back into the OTLP log exporter.
        is_pymongo_noise = (
            record.name.startswith("pymongo")
            or "MongoClient background task encountered an error" in msg
            or "_OperationCancelled" in msg
        )
        is_otel_noise = (
            record.name.startswith(("opentelemetry", "sentry_sdk"))
            or "Failed to export " in msg
            or "otlp-gateway" in msg
            or ("Transient error" in msg and "exporting" in msg)
        )
        if (is_pymongo_noise or is_otel_noise) and level in ("ERROR", "CRITICAL", 40, 50):
            level = "WARNING"

        frame, depth = logging.currentframe(), 0
        while frame and (
            depth == 0 or frame.f_code.co_filename in (logging.__file__, __file__)
        ):
            frame = frame.f_back
            depth += 1

        skip_otel = is_otel_noise or record.name.startswith("urllib3")
        bound = logger.bind(otel_skip=True) if skip_otel else logger
        bound.opt(depth=depth, exception=record.exc_info).log(level, msg)


def setup_logging() -> None:
    logger.remove()
    logger.add(
        sys.stdout,
        level=settings.LOG_LEVEL.upper(),
        backtrace=settings.DEBUG,
        diagnose=settings.DEBUG,
        enqueue=True,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
            "<level>{message}</level>"
        ),
    )

    logging.basicConfig(handlers=[_InterceptHandler()], level=0, force=True)
    for name in (
        "uvicorn",
        "uvicorn.access",
        "uvicorn.error",
        "fastapi",
        "pymongo",
        "pymongo.client",
        "pymongo.periodic_executor",
        "pymongo.topology",
        "pymongo.pool",
        "pymongo.serverSelection",
        "opentelemetry",
        "opentelemetry.exporter",
        "opentelemetry.sdk",
    ):
        std_logger = logging.getLogger(name)
        std_logger.handlers = [_InterceptHandler()]
        std_logger.propagate = False
        if name.startswith(("pymongo", "opentelemetry")):
            std_logger.setLevel(logging.WARNING)

    if settings.loki_configured:
        try:
            from logging_loki import LokiHandler

            loki_handler = LokiHandler(
                url=settings.GRAFANA_LOKI_URL,
                tags={
                    "app": settings.APP_NAME.lower(),
                    "environment": settings.APP_ENV,
                },
                auth=(settings.GRAFANA_LOKI_USER, settings.GRAFANA_LOKI_TOKEN),
                version="1",
            )
            logger.add(
                loki_handler.emit,
                level=settings.LOG_LEVEL.upper(),
                enqueue=True,
                serialize=True,
            )
            logger.info("Grafana Cloud Loki logging enabled.")
        except Exception as exc:
            logger.warning("Failed to configure Grafana Loki handler: {}", exc)

    # logger.remove() above also dropped the OpenTelemetry log sink, which is
    # attached earlier, when the app is built. Put it back, or no log after
    # this point reaches Grafana.
    from app.core.telemetry import attach_log_sink

    attach_log_sink()

