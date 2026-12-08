"""Telegram sendMessage — retries, rate limit, no token logging."""

from __future__ import annotations

import logging
import time
from collections import deque

import requests

from core.app_config import telegram_chat_id, telegram_token
from core.log_redaction import redact

logger = logging.getLogger(__name__)

ALLOWED_HOST = "api.telegram.org"
MAX_PER_MINUTE = 20
_SEND_TIMES: deque[float] = deque()


def _rate_ok() -> bool:
    now = time.time()
    while _SEND_TIMES and now - _SEND_TIMES[0] > 60:
        _SEND_TIMES.popleft()
    return len(_SEND_TIMES) < MAX_PER_MINUTE


def send_message(text: str, *, timeout: float = 15.0) -> bool:
    token = telegram_token()
    chat = telegram_chat_id()
    if not token or not chat:
        logger.warning("Telegram not configured (missing token or chat id)")
        return False
    if not _rate_ok():
        logger.warning("Telegram rate limit (max %s/min)", MAX_PER_MINUTE)
        return False
    url = f"https://{ALLOWED_HOST}/bot{token}/sendMessage"
    payload = {"chat_id": chat, "text": text[:4000], "disable_web_page_preview": True}
    delays = (1.0, 2.0, 5.0)
    for attempt, delay in enumerate((0.0, *delays)):
        if delay:
            time.sleep(delay)
        try:
            resp = requests.post(url, json=payload, timeout=timeout)
            if resp.status_code == 200:
                _SEND_TIMES.append(time.time())
                return True
            logger.warning("Telegram HTTP %s: %s", resp.status_code, redact(resp.text[:200]))
        except requests.RequestException as exc:
            logger.warning("Telegram send failed: %s", redact(str(exc)))
        if attempt >= len(delays):
            break
    return False


def send_test_message() -> bool:
    return send_message("🔔 Crypto Scalper test — Telegram alerts are working.")