#!/bin/sh
# Run this ON THE PI, from inside the copied controller/ directory:
#   cd controller && sudo deploy/install.sh
#
# Installs ev40-controller as a systemd service so it starts automatically
# on every boot (after wifi/network comes up), the same way pro-hydro did
# via run.sh -- except via systemd instead of an rc script.

set -e

if [ "$(id -u)" != "0" ]; then
  echo "run this with sudo: sudo deploy/install.sh" >&2
  exit 1
fi

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
RUN_USER="${SUDO_USER:-pi}"

echo "project dir: $PROJECT_DIR"
echo "service user: $RUN_USER"

sed \
  -e "s#/home/pi/controller#$PROJECT_DIR#g" \
  -e "s/^User=pi/User=$RUN_USER/" \
  "$PROJECT_DIR/deploy/ev40-controller.service" > /etc/systemd/system/ev40-controller.service

systemctl daemon-reload
systemctl enable ev40-controller.service
systemctl restart ev40-controller.service

echo
echo "done. check status with:"
echo "  systemctl status ev40-controller"
echo "  journalctl -u ev40-controller -f"
