"""Telegram alert worker — Binance WS + atomic triggers."""

from __future__ import annotations

import json
import logging
import sys
import threading
import time
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import websocket

from core.alerts import evaluate_candle_close, evaluate_tick, list_active
from core.app_config import bootstrap_worker, heartbeat_path, timezone_name
from core.log_redaction import install_redact_filter
from core.telegram_client import send_message

logger = logging.getLogger(__name__)

BACKOFF = (2, 5, 10, 30, 60)
POLL_SEC = 10
_WS_MAX_AGE_SEC = 23 * 3600


def _pkt_now() -> str:
    return datetime.now(ZoneInfo(timezone_name())).strftime("%H:%M PKT")


def _telegram_line(message: str) -> str:
    return f"🔔 {message} — {_pkt_now()}"


class AlertWorker:
    def __init__(self) -> None:
        self._last_prices: dict[str, float] = {}
        self._ws_connected = False
        self._symbols: list[str] = []
        self._last_telegram_ok: str | None = None
        self._stop = threading.Event()
        self._ws_started_at = 0.0
        self._last_backup_day = ""
        self._stream_key = ""

    def _write_heartbeat(self) -> None:
        payload = {
            "last_beat": datetime.now(UTC).isoformat(),
            "ws_connected": self._ws_connected,
            "symbols": self._symbols,
            "last_telegram_ok": self._last_telegram_ok,
        }
        path = heartbeat_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _maybe_backup(self) -> None:
        day = datetime.now(UTC).strftime("%Y-%m-%d")
        if day == self._last_backup_day:
            return
        from services.backup import backup_databases

        backup_databases(label=day)
        self._last_backup_day = day

    def _build_streams(self) -> str:
        alerts = list_active()
        self._symbols = sorted({a["symbol"] for a in alerts})
        parts: set[str] = set()
        for s in self._symbols:
            parts.add(f"{s.lower()}@aggTrade")
        for a in alerts:
            if a.get("alert_type") == "candle_close_beyond_zone" and a.get("timeframe"):
                parts.add(f"{a['symbol'].lower()}@kline_{a['timeframe']}")
        return "/".join(sorted(parts))

    def _handle_message(self, raw: str) -> None:
        try:
            msg = json.loads(raw)
            data = msg.get("data") or msg
            sym = str(data.get("s", "")).upper()
            if not sym:
                return
            if "p" in data:
                price = float(data["p"])
                prev = self._last_prices.get(sym)
                for _aid, text in evaluate_tick(sym, price, prev_price=prev):
                    if send_message(_telegram_line(text)):
                        self._last_telegram_ok = datetime.now(UTC).isoformat()
                self._last_prices[sym] = price
            elif data.get("e") == "kline":
                k = data.get("k") or {}
                if not k.get("x"):
                    return
                close = float(k["c"])
                for _aid, text in evaluate_candle_close(sym, close):
                    if send_message(_telegram_line(text)):
                        self._last_telegram_ok = datetime.now(UTC).isoformat()
        except (json.JSONDecodeError, TypeError, ValueError):
            return

    def _run_ws_once(self, streams: str) -> None:
        url = f"wss://fstream.binance.com/stream?streams={streams}"
        self._ws_started_at = time.time()

        def on_message(_ws: websocket.WebSocketApp, message: str) -> None:
            self._handle_message(message)

        def on_error(_ws: websocket.WebSocketApp, error: Exception) -> None:
            logger.warning("ws error: %s", error)

        def on_open(_ws: websocket.WebSocketApp) -> None:
            self._ws_connected = True

        def on_close(_ws: websocket.WebSocketApp, *_args) -> None:
            self._ws_connected = False

        app = websocket.WebSocketApp(url, on_message=on_message, on_error=on_error, on_open=on_open, on_close=on_close)
        while not self._stop.is_set():
            if time.time() - self._ws_started_at > _WS_MAX_AGE_SEC:
                break
            app.run_forever(ping_interval=20, ping_timeout=10, skip_utf8_validation=True)
            break

    def run(self) -> None:
        while not self._stop.is_set():
            self._write_heartbeat()
            self._maybe_backup()
            streams = self._build_streams()
            if not streams:
                self._ws_connected = False
                self._stop.wait(POLL_SEC)
                continue
            if streams != self._stream_key:
                self._stream_key = streams
            try:
                self._run_ws_once(streams)
            except Exception as exc:
                logger.warning("ws session: %s", exc)
            self._ws_connected = False
            for delay in BACKOFF:
                if self._stop.wait(delay):
                    return
            self._stream_key = ""

    def stop(self) -> None:
        self._stop.set()


def main() -> int:
    bootstrap_worker()
    install_redact_filter()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    worker = AlertWorker()
    try:
        worker.run()
    except KeyboardInterrupt:
        worker.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())