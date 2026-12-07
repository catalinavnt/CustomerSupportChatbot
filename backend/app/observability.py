import json
import logging
import os
from contextvars import ContextVar
from datetime import datetime, timezone

request_id = ContextVar("request_id", default="-")
logger = logging.getLogger("support")

class JsonFormatter(logging.Formatter):
    def format(self, record):
        data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "event": record.getMessage(),
            "request_id": request_id.get(),
        }

        data.update(getattr(record, "fields", {}))

        return json.dumps(data)

def configure_logging():
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)

    logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
    logger.propagate = False

def log_event(event, *, level=logging.INFO, **fields):
    logger.log(
        level,
        event,
        extra={"fields": fields},
    )