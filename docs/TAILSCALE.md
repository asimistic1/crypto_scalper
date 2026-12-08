# Private access via Tailscale Serve

The app listens on **127.0.0.1:8501** only — never `0.0.0.0`. Tailnet HTTPS:

```powershell
# Verify syntax on your machine:
tailscale serve --help

# Typical background proxy (CLI may vary slightly by Tailscale version):
tailscale serve --bg 8501
```

This should proxy `https://<machine>.<tailnet>.ts.net` → `http://127.0.0.1:8501`.

**Do not use Tailscale Funnel** (public internet). Check:

```powershell
tailscale funnel status
```

Run `scripts/windows/status.ps1` or `tools/check_tailscale.py` for funnel warnings.

## Phone test

1. Tailscale app logged in on phone and PC.
2. `tailscale serve` running.
3. Open `https://<pc-name>.<tailnet>.ts.net` on the phone.
4. Log in with app password.