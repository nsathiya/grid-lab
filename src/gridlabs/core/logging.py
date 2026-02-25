"""Structured logging helpers for ingest, backtest, and report."""

import logging
import sys
from typing import Optional


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Return a logger with a single stream handler if none configured."""
    log = logging.getLogger(name)
    if not log.handlers:
        h = logging.StreamHandler(sys.stdout)
        h.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
        log.addHandler(h)
        log.setLevel(level)
    return log


def log_missing_intervals(log: logging.Logger, missing: int, total: int) -> None:
    """Log count of missing intervals for QC."""
    if missing > 0:
        log.warning("Missing intervals: %d of %d (%.2f%%)", missing, total, 100.0 * missing / total)
    else:
        log.info("No missing intervals (continuity OK).")
