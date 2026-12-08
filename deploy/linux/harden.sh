#!/usr/bin/env bash
# Basic hardening for a private crypto dashboard host. Review before running.
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run as root: sudo bash harden.sh"
  exit 1
fi

apt-get install -y ufw fail2ban unattended-upgrades

# SSH: keys only
if grep -q '^PasswordAuthentication' /etc/ssh/sshd_config; then
  sed -i 's/^PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
else
  echo "PasswordAuthentication no" >> /etc/ssh/sshd_config
fi
if grep -q '^PermitRootLogin' /etc/ssh/sshd_config; then
  sed -i 's/^PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config
else
  echo "PermitRootLogin no" >> /etc/ssh/sshd_config
fi
systemctl reload ssh || systemctl reload sshd

# Firewall: deny incoming by default; allow SSH until Tailscale-only SSH is configured
ufw default deny incoming
ufw default allow outgoing
ufw allow OpenSSH comment 'SSH until tailscale-only'
echo "After Tailscale works, consider: ufw delete allow OpenSSH && ufw allow in on tailscale0 to any port 22"
ufw --force enable

dpkg-reconfigure -plow unattended-upgrades || true

echo "Oracle Cloud: if SSH breaks, use Oracle serial console; iptables may need tailscale0 accept rules."
echo "Verify: tailscale funnel status (must be OFF)"