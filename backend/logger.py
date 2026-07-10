import logging
import json
import time
import os
from typing import Optional

os.makedirs("logs", exist_ok=True)

_file_handler = logging.FileHandler("logs/privacylens.log")
_file_handler.setFormatter(logging.Formatter("%(message)s"))
_logger = logging.getLogger("privacylens")
_logger.setLevel(logging.INFO)
_logger.addHandler(_file_handler)
_logger.propagate = False


def log_event(
    event_type: str,
    url: str = "",
    provider: str = "",
    latency_ms: float = 0.0,
    outcome: str = "",
    confidence: float = 0.0,
    cache_hit: bool = False,
    error: str = "",
    extra: Optional[dict] = None,
):
    record = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "event_type": event_type,
        "url": url,
        "provider": provider,
        "latency_ms": round(latency_ms, 1),
        "outcome": outcome,
        "confidence": confidence,
        "cache_hit": cache_hit,
        "error": error,
    }
    if extra:
        record.update(extra)
    _logger.info(json.dumps(record))
