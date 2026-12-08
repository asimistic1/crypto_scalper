#!/usr/bin/env bash
# Ubuntu 24.04 (x86_64 or aarch64) — non-root app user, Python 3.13 venv
set -euo pipefail

APP_USER="${APP_USER:-cryptoscalper}"
APP_ROOT="${APP_ROOT:-/opt/crypto-scalper}"
REPO_DIR="$(cd "$(dirname "$0")/../.." && pwd)"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo bash setup.sh"
  exit 1
fi

if ! id "$APP_USER" &>/dev/null; then
  useradd --system --create-home --shell /bin/bash "$APP_USER"
fi

apt-get update
apt-get install -y curl git build-essential libsqlite3-dev

if ! command -v uv &>/dev/null; then
  curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh
fi

mkdir -p "$APP_ROOT"
rsync -a --exclude venv --exclude .git --exclude data --exclude logs \
  "$REPO_DIR/" "$APP_ROOT/"
chown -R "$APP_USER:$APP_USER" "$APP_ROOT"

sudo -u "$APP_USER" bash -lc "
  cd '$APP_ROOT'
  uv python install 3.13
  uv venv --python 3.13 venv
  . venv/bin/activate
  pip install -U pip
  pip install -r requirements.txt
"

if [[ ! -f "$APP_ROOT/.env" ]]; then
  cp "$APP_ROOT/.env.example" "$APP_ROOT/.env"
  chmod 600 "$APP_ROOT/.env"
  chown "$APP_USER:$APP_USER" "$APP_ROOT/.env"
fi

mkdir -p "$APP_ROOT/data" "$APP_ROOT/logs" "$APP_ROOT/data/backups"
chown -R "$APP_USER:$APP_USER" "$APP_ROOT/data" "$APP_ROOT/logs"

echo "Done. Edit $APP_ROOT/.env then install systemd units from deploy/linux/*.service"