# Deploy on Linux (Ubuntu 24.04 — Oracle ARM or VPS)

Private access only: app on `127.0.0.1:8501`, **Tailscale Serve** on the tailnet, **never Funnel**.

## 1. Prepare the server

```bash
# As root or with sudo
git clone <your-repo-url> /opt/crypto-scalper-src   # or scp from Windows
cd /opt/crypto-scalper-src/deploy/linux
sudo bash setup.sh
```

`setup.sh` creates user `cryptoscalper`, installs Python 3.13 (via `uv`), venv, and copies `.env.example` → `/opt/crypto-scalper/.env` with mode `600`.

Edit `/opt/crypto-scalper/.env`: `APP_PASSWORD_HASH`, Telegram keys, paths, timezone.

## 2. Migrate data from Windows

On Windows (app stopped):

```powershell
# Zip data/ and backups/
Compress-Archive -Path data\* -DestinationPath crypto-data.zip
```

Copy `crypto-data.zip` to the server, then:

```bash
sudo -u cryptoscalper unzip crypto-data.zip -d /opt/crypto-scalper/data/
sudo chmod 600 /opt/crypto-scalper/.env
sudo chown -R cryptoscalper:cryptoscalper /opt/crypto-scalper/data
```

## 3. Install systemd units

```bash
sudo cp deploy/linux/crypto-app.service deploy/linux/crypto-alert-worker.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now crypto-app.service crypto-alert-worker.service
```

Check: `systemctl status crypto-app crypto-alert-worker`

## 4. Tailscale Serve

```bash
sudo tailscale up
tailscale serve --help   # confirm syntax for your version
sudo tailscale serve --bg 8501
tailscale funnel status  # must be OFF
```

Open `https://<hostname>.<tailnet>.ts.net` from a tailnet device.

## 5. Hardening (recommended)

```bash
sudo bash deploy/linux/harden.sh
```

Review SSH access (key-only) before closing your session. After Tailscale is stable, SSH may be restricted to `tailscale0` only — see script comments.

## Oracle Cloud note

Ubuntu images may use `iptables` rules managed by Oracle — `harden.sh` mentions leaving Tailscale and SSH paths intact. Test `tailscale ping` after enabling UFW.