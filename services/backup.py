"""SQLite online backup with retention and integrity check."""

from __future__ import annotations

import logging
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

from core.app_config import backup_dir, backup_retention_days, data_dir

logger = logging.getLogger(__name__)

DB_NAMES = ("journal.db", "alerts.db", "settings.db")


def _integrity_ok(path: Path) -> bool:
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        row = con.execute("PRAGMA integrity_check").fetchone()
        con.close()
        return row is not None and row[0] == "ok"
    except sqlite3.Error:
        return False


def backup_databases(*, label: str | None = None) -> list[Path]:
    dest_root = backup_dir()
    dest_root.mkdir(parents=True, exist_ok=True)
    stamp = label or datetime.now(UTC).strftime("%Y-%m-%d")
    saved: list[Path] = []
    src_root = data_dir()
    for name in DB_NAMES:
        src = src_root / name
        if not src.exists():
            continue
        dest = dest_root / f"{stamp}_{name}"
        try:
            with sqlite3.connect(src) as src_con:
                with sqlite3.connect(dest) as dst_con:
                    src_con.backup(dst_con)
            if not _integrity_ok(dest):
                dest.unlink(missing_ok=True)
                logger.error("integrity_check failed for %s", dest.name)
                continue
            saved.append(dest)
        except sqlite3.Error as exc:
            logger.error("backup %s: %s", name, exc)
    _prune(dest_root)
    return saved


def _prune(root: Path) -> None:
    keep = backup_retention_days()
    cutoff = datetime.now(UTC) - timedelta(days=keep)
    for p in root.glob("*_*.db"):
        try:
            mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=UTC)
            if mtime < cutoff:
                p.unlink()
        except OSError:
            continue