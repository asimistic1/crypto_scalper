"""Redact secrets from log records."""

from __future__ import annotations

import logging
import re

# Telegram bot tokens: digits:alphanumeric
_TOKEN_RE = re.compile(r"\b\d{8,12}:[A-Za-z0-9_-]{30,}\b")
_HASH_RE = re.compile(r"\b[a-f0-9]{32,64}:[a-f0-9]{32,64}\b", re.I)


def redact(text: str) -> str:
    out = _TOKEN_RE.sub("[REDACTED_TOKEN]", text)
    return _HASH_RE.sub("[REDACTED_HASH]", out)


class RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact(record.msg)
        if record.args:
            record.args = tuple(redact(str(a)) if isinstance(a, str) else a for a in record.args)
        return True


def install_redact_filter() -> None:
    filt = RedactFilter()
    logging.getLogger().addFilter(filt)
    for name in ("core", "services", "streamlit", "__main__"):
        logging.getLogger(name).addFilter(filt)