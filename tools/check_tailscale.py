"""Warn if Tailscale Funnel is enabled (public exposure)."""

from __future__ import annotations

import subprocess
import sys


def main() -> int:
    try:
        out = subprocess.check_output(
            ["tailscale", "funnel", "status"],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=10,
        )
    except FileNotFoundError:
        print("tailscale CLI not found — install Tailscale first.")
        return 1
    except subprocess.CalledProcessError as exc:
        out = exc.output or ""
    low = out.lower()
    if "funnel" in low and ("on" in low or "enabled" in low or "active" in low):
        print("WARNING: Tailscale Funnel may be ON — disable for private-only access.")
        print(out.strip())
        return 2
    print("Funnel check OK (no active public funnel detected).")
    print(out.strip() or "(no funnel output)")
    return 0


if __name__ == "__main__":
    sys.exit(main())