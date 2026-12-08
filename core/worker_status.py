"""Read alert worker heartbeat for UI."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from core.app_config import heartbeat_path


def read_heartbeat() -> dict[str, Any]:
    path = heartbeat_path()
    if not path.exists():
        return {"status": "red", "detail": "No heartbeat file — worker not running?"}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"status": "red", "detail": "Invalid heartbeat JSON"}
    last = data.get("last_beat")
    try:
        age = (datetime.now(UTC) - datetime.fromisoformat(last)).total_seconds()
    except (TypeError, ValueError):
        age = 9999.0
    if age > 45:
        status = "red"
    elif age > 25:
        status = "yellow"
    else:
        status = "green"
    data["status"] = status
    data["age_sec"] = age
    return data