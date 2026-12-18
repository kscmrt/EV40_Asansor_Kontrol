#!/bin/sh
# Run this ON THE PI, from inside the copied controller/ directory:
#   cd controller && sudo deploy/install-wifi-ap.sh
#
# Legacy WPA2-PSK service AP, ev40m at 192.168.4.1:8080.
# Requires a terminal and a unique passphrase. Never install the template alone.
#
# NOTE: this is the classic dhcpcd+hostapd+dnsmasq approach (Raspberry Pi
# OS Bullseye and earlier). If your Pi runs Raspberry Pi OS Bookworm with
# NetworkManager instead of dhcpcd, this script will warn you rather than
# silently fight with it -- ask if you hit that.

set -eu

if [ "$(id -u)" != "0" ]; then
  echo "run this with sudo: sudo deploy/install-wifi-ap.sh" >&2
  exit 1
fi

if systemctl is-active --quiet NetworkManager 2>/dev/null; then
  echo "NetworkManager is running on this Pi -- this script targets the"
  echo "older dhcpcd-based networking instead and may conflict with it."
  echo "Stop here and ask before continuing on a NetworkManager system."
  exit 1
fi

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "WPA2 is mandatory. Changing wlan0 may disconnect your session." >&2
staged="$(mktemp /run/ev40-hostapd.XXXXXX)"
trap 'rm -f "$staged"' EXIT
trap 'exit 1' HUP INT TERM
python3 "$PROJECT_DIR/deploy/prepare_ap.py" "$staged"

echo "installing hostapd + dnsmasq..."
apt-get update -qq
apt-get install -y hostapd dnsmasq

echo "stopping services while we configure..."
systemctl stop hostapd dnsmasq 2>/dev/null || true

install -o root -g root -m 600 "$staged" /etc/hostapd/hostapd.conf

if grep -q '^DAEMON_CONF=' /etc/default/hostapd 2>/dev/null; then
  sed -i 's#^DAEMON_CONF=.*#DAEMON_CONF="/etc/hostapd/hostapd.conf"#' /etc/default/hostapd
else
  echo 'DAEMON_CONF="/etc/hostapd/hostapd.conf"' >> /etc/default/hostapd
fi

cp "$PROJECT_DIR/deploy/dnsmasq-ev40.conf" /etc/dnsmasq.d/ev40.conf

if ! grep -q "interface wlan0" /etc/dhcpcd.conf 2>/dev/null; then
  cat >> /etc/dhcpcd.conf <<'EOF'

# --- ev40-controller: wlan0 as a static-IP access point ---
interface wlan0
    static ip_address=192.168.4.1/24
    nohook wpa_supplicant
EOF
  echo "added static IP block to /etc/dhcpcd.conf"
else
  echo "wlan0 already configured in /etc/dhcpcd.conf, leaving it as-is"
fi

rfkill unblock wlan 2>/dev/null || true
systemctl unmask hostapd
systemctl enable hostapd dnsmasq
systemctl restart dhcpcd
systemctl restart dnsmasq
systemctl restart hostapd

echo
echo "done. SSID 'ev40m' (WPA2-PSK) should now be broadcasting."
echo "a reboot is the most reliable way to confirm everything comes up"
echo "together on boot: sudo reboot"
echo
echo "check status with:"
echo "  systemctl status hostapd dnsmasq"
