"""Print your Telegram chat ID after you message the bot (one getUpdates call)."""

from __future__ import annotations

import os
import sys

import requests
from dotenv import load_dotenv

from core.log_redaction import redact


def main() -> int:
    load_dotenv()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("Set TELEGRAM_BOT_TOKEN in .env first.", file=sys.stderr)
        return 1
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        print(redact(str(exc)), file=sys.stderr)
        return 1
    for item in data.get("result", []):
        msg = item.get("message") or {}
        chat = msg.get("chat") or {}
        cid = chat.get("id")
        if cid is None:
            continue
        title = chat.get("title") or chat.get("username") or chat.get("first_name") or "?"
        print(f"TELEGRAM_CHAT_ID={cid}  (chat: {title})")
        print("Add TELEGRAM_CHAT_ID to your .env — token is never printed.")
        return 0
    print("No messages yet. Open Telegram, message your bot, run this again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())