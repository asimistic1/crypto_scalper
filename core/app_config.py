"""Application configuration from environment (cross-platform paths)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[1]


def _env_bool(name: str, default: bool = False) -> bool:
    v = os.environ.get(name, "").strip().lower()
    if not v:
        return default
    return v in ("1", "true", "yes", "on")


def load_env() -> None:
    load_dotenv(REPO_ROOT / ".env", override=False)


def data_dir() -> Path:
    raw = os.environ.get("DATA_DIR", "").strip()
    return Path(raw) if raw else REPO_ROOT / "data"


def backup_dir() -> Path:
    raw = os.environ.get("BACKUP_DIR", "").strip()
    return Path(raw) if raw else data_dir() / "backups"


def app_host() -> str:
    return os.environ.get("APP_HOST", "127.0.0.1").strip() or "127.0.0.1"


def app_port() -> int:
    return int(os.environ.get("APP_PORT", "8501"))


def timezone_name() -> str:
    return os.environ.get("TIMEZONE", "Asia/Karachi").strip() or "Asia/Karachi"


def backup_retention_days() -> int:
    return int(os.environ.get("BACKUP_RETENTION_DAYS", "14"))


def dev_mode() -> bool:
    return _env_bool("DEV_MODE")


def password_hash() -> str | None:
    h = os.environ.get("APP_PASSWORD_HASH", "").strip()
    return h or None


def telegram_token() -> str | None:
    t = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    return t or None


def telegram_chat_id() -> str | None:
    c = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    return c or None


def heartbeat_path() -> Path:
    return data_dir() / "worker_heartbeat.json"


def require_password_config(*, exit_on_fail: bool = True) -> bool:
    """Refuse to run without APP_PASSWORD_HASH unless DEV_MODE=1."""
    if password_hash():
        return True
    if dev_mode():
        return True
    msg = (
        "APP_PASSWORD_HASH is required. Set it in .env "
        "(python tools/make_password_hash.py) or DEV_MODE=1 for local dev only."
    )
    if exit_on_fail:
        print(msg, file=sys.stderr)
        sys.exit(1)
    return False


def bootstrap() -> None:
    load_env()
    require_password_config(exit_on_fail=True)
    data_dir().mkdir(parents=True, exist_ok=True)
    backup_dir().mkdir(parents=True, exist_ok=True)


def bootstrap_worker() -> None:
    """Worker / backup processes — no Streamlit password gate."""
    load_env()
    data_dir().mkdir(parents=True, exist_ok=True)
    backup_dir().mkdir(parents=True, exist_ok=True)