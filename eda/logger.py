"""M2.12 Logging - every EDA activity is logged twice:

1. eda.log            - human-readable text log
2. eda_activity.jsonl - one JSON object per activity (status, duration, details)
                        -> easy for Member 3 to push to a cloud dashboard
                           (CloudWatch / Azure Monitor / GCP Logging) and for
                           Member 4 to expose through an API.
"""
import functools
import json
import logging
import os
import time
from datetime import datetime, timezone

LOGGER_NAME = "credit_risk.eda"
_activity_path = None


def setup_logger(log_dir: str = "logs", level: int = logging.INFO) -> logging.Logger:
    """Configure the EDA logger (file + console). Safe to call more than once."""
    global _activity_path
    os.makedirs(log_dir, exist_ok=True)
    _activity_path = os.path.join(log_dir, "eda_activity.jsonl")

    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(level)
    logger.propagate = False
    for h in list(logger.handlers):
        logger.removeHandler(h)
        h.close()

    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")
    fh = logging.FileHandler(os.path.join(log_dir, "eda.log"), encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def get_logger() -> logging.Logger:
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        setup_logger()
    return logger


def _write_activity(record: dict) -> None:
    if _activity_path:
        with open(_activity_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, default=str) + "\n")


def log_activity(task_id: str, name: str):
    """Decorator: logs START / SUCCESS / FAILED with duration for one EDA step."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger()
            started = datetime.now(timezone.utc)
            t0 = time.perf_counter()
            logger.info(f"[{task_id}] START  {name}")
            try:
                result = func(*args, **kwargs)
            except Exception as exc:
                secs = round(time.perf_counter() - t0, 3)
                logger.error(f"[{task_id}] FAILED {name} after {secs}s: {exc}")
                _write_activity({"task_id": task_id, "activity": name, "status": "FAILED",
                                 "started_at": started.isoformat(), "duration_s": secs,
                                 "error": str(exc)})
                raise
            secs = round(time.perf_counter() - t0, 3)
            logger.info(f"[{task_id}] DONE   {name} in {secs}s")
            _write_activity({"task_id": task_id, "activity": name, "status": "SUCCESS",
                             "started_at": started.isoformat(), "duration_s": secs})
            return result
        return wrapper
    return decorator
