"""Test defaults — never require real .env secrets."""

from __future__ import annotations

import os

os.environ.setdefault("DEV_MODE", "1")