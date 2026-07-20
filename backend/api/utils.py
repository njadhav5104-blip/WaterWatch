"""
api/utils.py

Cross-cutting utilities:
    - Regex-based numeric input validation
    - Custom exceptions for invalid usage input
    - A threading-based background monthly report generator
"""

import re
import threading
import time
from datetime import datetime

# Matches positive integers or decimals, e.g. "12", "12.5", "0.75"
# Rejects negative numbers, letters, symbols, and empty strings.
LITRES_REGEX = re.compile(r"^\d+(\.\d{1,2})?$")

DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class InvalidUsageError(Exception):
    """Raised when a litres_used value is missing, negative, or non-numeric."""


class InvalidDateError(Exception):
    """Raised when a date string doesn't match YYYY-MM-DD."""


def validate_litres(value) -> float:
    """
    Validate a litres_used input using regex + exception handling.

    Accepts str, int, or float. Raises InvalidUsageError on anything
    negative, zero, non-numeric, or malformed.
    """
    if value is None:
        raise InvalidUsageError("litres_used is required.")

    text = str(value).strip()

    if not LITRES_REGEX.match(text):
        raise InvalidUsageError(
            f"'{value}' is not a valid positive number for litres_used."
        )

    litres = float(text)
    if litres <= 0:
        raise InvalidUsageError("litres_used must be greater than 0.")

    return round(litres, 2)


def validate_date(value: str) -> str:
    """Validate a date string is YYYY-MM-DD and represents a real calendar date."""
    if not value or not DATE_REGEX.match(str(value)):
        raise InvalidDateError(f"'{value}' is not a valid date (expected YYYY-MM-DD).")
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise InvalidDateError(f"'{value}' is not a real calendar date.") from exc
    return value


def validate_activity(value: str, allowed) -> str:
    if value not in allowed:
        raise InvalidUsageError(
            f"'{value}' is not a recognized activity. Choose from: {', '.join(allowed)}"
        )
    return value


class ReportGenerator(threading.Thread):
    """
    Generates a monthly report in a background thread so the request/response
    cycle isn't blocked while the aggregation/calculation work happens.

    Usage:
        gen = ReportGenerator(build_fn=lambda: advisor.monthly_report(2026, 7))
        gen.start()
        gen.join(timeout=5)          # wait for completion (bounded)
        result = gen.result          # the report dict, or None if it errored
    """

    def __init__(self, build_fn):
        super().__init__()
        self.build_fn = build_fn
        self.result = None
        self.error = None
        self._started_at = None
        self._finished_at = None

    def run(self):
        self._started_at = time.time()
        try:
            self.result = self.build_fn()
        except Exception as exc:  # noqa: BLE001 - surface any error to caller
            self.error = str(exc)
        finally:
            self._finished_at = time.time()

    @property
    def duration_seconds(self):
        if self._started_at is None or self._finished_at is None:
            return None
        return round(self._finished_at - self._started_at, 4)
