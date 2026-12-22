"""Allowlisted JSON events: no headers, bodies, query values or exception messages."""

import json
import logging
from datetime import UTC, datetime


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "time": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "event": record.msg
            if record.msg in {"request_completed", "internal_error", "request_summary"}
            else "event",
        }
        for key in (
            "request_id",
            "method",
            "route",
            "status",
            "status_counts",
            "sampled",
            "suppressed",
        ):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload)


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("eazy")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger
