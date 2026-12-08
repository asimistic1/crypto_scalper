"""Price alerts — SQLite WAL, atomic trigger (worker + browser)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from core.app_config import data_dir

STATUS_ACTIVE = "active"
STATUS_TRIGGERED = "triggered"
MAX_ALERTS = 50

ALERTS_PATH = data_dir() / "alerts.db"


def set_alerts_path(path: Path) -> None:
    global ALERTS_PATH
    ALERTS_PATH = path


@dataclass
class Alert:
    id: int | None
    symbol: str
    alert_type: str
    price: float
    zone_low: float | None
    zone_high: float | None
    status: str
    created_at: str
    triggered_at: str | None = None
    trigger_price: float | None = None
    timeframe: str | None = None


def _conn() -> sqlite3.Connection:
    ALERTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(ALERTS_PATH, timeout=30)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            price REAL NOT NULL,
            zone_low REAL,
            zone_high REAL,
            active INTEGER NOT NULL DEFAULT 1,
            status TEXT NOT NULL DEFAULT 'active',
            trigger_price REAL,
            timeframe TEXT,
            created_at TEXT NOT NULL,
            triggered_at TEXT
        )
        """
    )
    _migrate(c)
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS alert_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_id INTEGER,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    return c


def _migrate(c: sqlite3.Connection) -> None:
    cols = {row[1] for row in c.execute("PRAGMA table_info(alerts)")}
    if "status" not in cols:
        c.execute("ALTER TABLE alerts ADD COLUMN status TEXT NOT NULL DEFAULT 'active'")
    if "trigger_price" not in cols:
        c.execute("ALTER TABLE alerts ADD COLUMN trigger_price REAL")
    if "timeframe" not in cols:
        c.execute("ALTER TABLE alerts ADD COLUMN timeframe TEXT")
    c.execute("UPDATE alerts SET status='triggered' WHERE active=0 AND status='active'")
    c.execute("UPDATE alerts SET status='active' WHERE active=1 AND (status IS NULL OR status='')")


def active_count() -> int:
    with _conn() as conn:
        return int(
            conn.execute(
                "SELECT COUNT(*) FROM alerts WHERE status=?",
                (STATUS_ACTIVE,),
            ).fetchone()[0]
        )


def create_alert(
    symbol: str,
    alert_type: str,
    price: float,
    *,
    zone_low: float | None = None,
    zone_high: float | None = None,
    timeframe: str | None = None,
    **zone: Any,
) -> int:
    if active_count() >= MAX_ALERTS:
        raise ValueError("Maximum 50 active alerts")
    if price <= 0:
        raise ValueError("Invalid price")
    zl = zone_low if zone_low is not None else zone.get("zone_low")
    zh = zone_high if zone_high is not None else zone.get("zone_high")
    with _conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO alerts(
              symbol, alert_type, price, zone_low, zone_high, active, status, timeframe, created_at
            ) VALUES (?,?,?,?,?,1,?,?,?)
            """,
            (
                symbol[:20],
                alert_type[:32],
                float(price),
                zl,
                zh,
                STATUS_ACTIVE,
                (timeframe or "")[:8] or None,
                datetime.now(UTC).isoformat(),
            ),
        )
        return int(cur.lastrowid)


def atomic_trigger(alert_id: int, trigger_price: float, message: str) -> bool:
    """First evaluator wins; returns True if this call triggered the alert."""
    with _conn() as conn:
        cur = conn.execute(
            """
            UPDATE alerts
            SET status=?, triggered_at=?, trigger_price=?, active=0
            WHERE id=? AND status=?
            """,
            (
                STATUS_TRIGGERED,
                datetime.now(UTC).isoformat(),
                float(trigger_price),
                int(alert_id),
                STATUS_ACTIVE,
            ),
        )
        if cur.rowcount != 1:
            return False
        conn.execute(
            "INSERT INTO alert_history(alert_id, message, created_at) VALUES (?,?,?)",
            (alert_id, message[:500], datetime.now(UTC).isoformat()),
        )
        return True


def mark_triggered(alert_id: int, price: float) -> None:
    """Browser sync after client-side detection."""
    atomic_trigger(alert_id, price, f"triggered @ {price:.6g}")


def list_active(symbol: str | None = None) -> list[dict]:
    with _conn() as conn:
        if symbol:
            rows = conn.execute(
                "SELECT id, symbol, alert_type, price, zone_low, zone_high, status, created_at, triggered_at, trigger_price, timeframe "
                "FROM alerts WHERE status=? AND symbol=? ORDER BY id DESC",
                (STATUS_ACTIVE, symbol),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, symbol, alert_type, price, zone_low, zone_high, status, created_at, triggered_at, trigger_price, timeframe "
                "FROM alerts WHERE status=? ORDER BY id DESC",
                (STATUS_ACTIVE,),
            ).fetchall()
    keys = [
        "id",
        "symbol",
        "alert_type",
        "price",
        "zone_low",
        "zone_high",
        "status",
        "created_at",
        "triggered_at",
        "trigger_price",
        "timeframe",
    ]
    out = [dict(zip(keys, r, strict=False)) for r in rows]
    for d in out:
        d["active"] = 1
    return out


def alerts_for_chart(symbol: str) -> list[dict]:
    return [
        {
            "id": int(a["id"]),
            "type": a["alert_type"],
            "price": float(a["price"]),
            "zone_low": a.get("zone_low"),
            "zone_high": a.get("zone_high"),
        }
        for a in list_active(symbol)
    ]


def _cross_hit(atype: str, level: float, prev: float | None, price: float) -> bool:
    if prev is None:
        if atype == "cross_above":
            return price >= level
        if atype == "cross_below":
            return price <= level
        return False
    if atype == "cross_above":
        return prev < level <= price
    if atype == "cross_below":
        return prev > level >= price
    return False


def should_fire(alert: dict, *, prev_price: float | None, price: float, candle_close: float | None = None) -> bool:
    atype = alert["alert_type"]
    level = float(alert["price"])
    zlo, zhi = alert.get("zone_low"), alert.get("zone_high")
    if atype in ("cross_above", "cross_below"):
        return _cross_hit(atype, level, prev_price, price)
    if atype == "in_zone" and zlo is not None and zhi is not None:
        return float(zlo) <= price <= float(zhi)
    if atype == "candle_close_beyond_zone" and candle_close is not None:
        if zhi is not None and candle_close > float(zhi):
            return True
        if zlo is not None and candle_close < float(zlo):
            return True
    return False


def format_alert_message(alert: dict, price: float) -> str:
    sym = alert["symbol"].replace("USDT", "/USDT")
    atype = alert["alert_type"].replace("_", " ")
    tf = alert.get("timeframe") or ""
    extra = f" ({tf})" if tf else ""
    return f"{sym} {atype} @ {price:.4g}{extra}"


def evaluate_tick(
    symbol: str,
    price: float,
    *,
    prev_price: float | None = None,
    candle_close: float | None = None,
) -> list[tuple[int, str]]:
    """Evaluate and atomically trigger; returns (id, message) for winners only."""
    fired: list[tuple[int, str]] = []
    for alert in list_active(symbol):
        if not should_fire(alert, prev_price=prev_price, price=price, candle_close=candle_close):
            continue
        msg = format_alert_message(alert, price)
        if atomic_trigger(int(alert["id"]), price, msg):
            fired.append((int(alert["id"]), msg))
    return fired


def evaluate_candle_close(symbol: str, close: float) -> list[tuple[int, str]]:
    fired: list[tuple[int, str]] = []
    for alert in list_active(symbol):
        if alert.get("alert_type") != "candle_close_beyond_zone":
            continue
        if not should_fire(alert, prev_price=None, price=close, candle_close=close):
            continue
        msg = format_alert_message(alert, close)
        if atomic_trigger(int(alert["id"]), close, msg):
            fired.append((int(alert["id"]), msg))
    return fired


def evaluate_alerts(symbol: str, price: float) -> list[str]:
    """Legacy: level-cross without prev (may fire on startup if already beyond)."""
    return [m for _, m in evaluate_tick(symbol, price, prev_price=None)]