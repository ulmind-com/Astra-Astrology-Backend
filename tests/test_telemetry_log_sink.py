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
