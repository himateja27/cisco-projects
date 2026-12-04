import logging
import re
import sys
from typing import TextIO

import structlog
from structlog.types import EventDict, WrappedLogger

SENSITIVE_FIELD_NAMES = frozenset(
    {"password", "token", "api_key", "authorization", "secret"}
)
SAFE_DEVICE_ID_PATTERN = re.compile(r"[A-Za-z0-9_.-]{1,64}")


def redact_sensitive_fields(
    logger: WrappedLogger, method_name: str, event_dict: EventDict
) -> EventDict:
    for key in event_dict:
        if key.casefold() in SENSITIVE_FIELD_NAMES:
            event_dict[key] = "***"
    return event_dict


def safe_device_id(device_id: str) -> str:
    return device_id if SAFE_DEVICE_ID_PATTERN.fullmatch(device_id) else "<invalid>"


def configure_logging(stream: TextIO | None = None) -> None:
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True, key="timestamp"),
        redact_sensitive_fields,
    ]

    formatter = structlog.stdlib.ProcessorFormatter(
        processor=structlog.processors.JSONRenderer(),
        foreign_pre_chain=shared_processors,
    )
    handler = logging.StreamHandler(stream or sys.stderr)
    handler.setFormatter(formatter)

    netpulse_logger = logging.getLogger("netpulse")
    netpulse_logger.handlers.clear()
    netpulse_logger.addHandler(handler)
    netpulse_logger.setLevel(logging.INFO)
    netpulse_logger.propagate = False

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        cache_logger_on_first_use=True,
    )
