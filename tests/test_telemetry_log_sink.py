"""Logs must keep reaching Grafana after startup's logging setup.

Telemetry attaches its Loguru sink when the app is built; setup_logging() runs
later and starts with logger.remove(), which used to drop that sink for good.
"""

from loguru import logger

from app.core import telemetry
from app.core.logging import setup_logging


class _FakeOtelLogger:
    def __init__(self) -> None:
        self.bodies: list[str] = []

    def emit(self, record) -> None:
        self.bodies.append(record.body)


def _sent(fake: _FakeOtelLogger, text: str) -> int:
    logger.complete()
    return sum(1 for body in fake.bodies if body == text)


def test_logs_still_reach_grafana_after_setup_logging(monkeypatch):
    fake = _FakeOtelLogger()
    monkeypatch.setattr(telemetry, "_otel_logger", fake)
    monkeypatch.setattr(telemetry, "_log_sink_id", None)
    try:
        telemetry.attach_log_sink()  # what init_telemetry does when the app is built
        setup_logging()  # what startup does later
        logger.info("after-startup line")
        assert _sent(fake, "after-startup line") == 1
    finally:
        if telemetry._log_sink_id is not None:
            logger.remove(telemetry._log_sink_id)


def test_attaching_twice_does_not_duplicate_logs(monkeypatch):
    fake = _FakeOtelLogger()
    monkeypatch.setattr(telemetry, "_otel_logger", fake)
    monkeypatch.setattr(telemetry, "_log_sink_id", None)
    try:
        telemetry.attach_log_sink()
        telemetry.attach_log_sink()
        logger.info("only once")
        assert _sent(fake, "only once") == 1
    finally:
        if telemetry._log_sink_id is not None:
            logger.remove(telemetry._log_sink_id)


def test_no_sink_without_telemetry(monkeypatch):
    monkeypatch.setattr(telemetry, "_otel_logger", None)
    monkeypatch.setattr(telemetry, "_log_sink_id", None)
    telemetry.attach_log_sink()
    assert telemetry._log_sink_id is None


def test_internal_otel_export_errors_do_not_loop_back_or_stay_error(monkeypatch):
    import logging

    from app.core.logging import _InterceptHandler

    fake = _FakeOtelLogger()
    monkeypatch.setattr(telemetry, "_otel_logger", fake)
    monkeypatch.setattr(telemetry, "_log_sink_id", None)
    seen_levels: list[str] = []
    sink_id = logger.add(lambda msg: seen_levels.append(msg.record["level"].name), level="DEBUG")
    try:
        telemetry.attach_log_sink()
        handler = _InterceptHandler()
        otel_logger = logging.getLogger("opentelemetry.exporter.otlp.proto.http._log_exporter")
        record = otel_logger.makeRecord(
            name=otel_logger.name,
            level=logging.ERROR,
            fn="fake.py",
            lno=10,
            msg="Failed to export logs batch code: 500, reason: Internal Server Error",
            args=(),
            exc_info=None,
        )
        handler.emit(record)
        logger.complete()
        assert fake.bodies == []
        assert "WARNING" in seen_levels
        assert "ERROR" not in seen_levels
    finally:
        logger.remove(sink_id)
        if telemetry._log_sink_id is not None:
            logger.remove(telemetry._log_sink_id)
            telemetry._log_sink_id = None


def test_sentry_before_send_drops_all_otel_batch_errors():
    from app.core.sentry import _before_send

    prefix = "2026-12-21 08:15:44.153 | ERROR    | logging:callHandlers:1762 - "
    for msg in (
        f"{prefix}Failed to export logs batch code: 500, reason: Internal Server Error",
        f"{prefix}Failed to export spans batch code: 500, reason: Internal Server Error",
        f"{prefix}Failed to export logs batch due to timeout, max retries or shutdown.",
    ):
        assert _before_send({"logger": "logging", "logentry": {"message": msg}}, {}) is None

    legit = {"logger": "app.api", "logentry": {"message": "Payment verification mismatch"}}
    assert _before_send(legit, {}) is legit


def test_shutdown_telemetry_drains_and_resets_providers(monkeypatch):
    class _FakeProvider:
        def __init__(self) -> None:
            self.flushed = False
            self.shut_down = False

        def force_flush(self, timeout_millis: int = 3000) -> bool:
            self.flushed = True
            return True

        def shutdown(self) -> None:
            self.shut_down = True

    p_log, p_trace, p_metric = _FakeProvider(), _FakeProvider(), _FakeProvider()
    monkeypatch.setattr(telemetry, "_log_provider", p_log)
    monkeypatch.setattr(telemetry, "_tracer_provider", p_trace)
    monkeypatch.setattr(telemetry, "_meter_provider", p_metric)
    monkeypatch.setattr(telemetry, "_otel_logger", _FakeOtelLogger())
    monkeypatch.setattr(telemetry, "_log_sink_id", None)

    telemetry.attach_log_sink()
    assert telemetry._log_sink_id is not None

    telemetry.shutdown_telemetry()
    assert p_log.flushed and p_log.shut_down
    assert p_trace.flushed and p_trace.shut_down
    assert p_metric.flushed and p_metric.shut_down
    assert telemetry._log_sink_id is None
    assert telemetry._otel_logger is None
