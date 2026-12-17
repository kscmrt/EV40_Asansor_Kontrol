#!/usr/bin/env bash
# Deploy all 2026-12-13 (soft-start) + 2026-12-15 (E1-04 clamp, safety batch,
# watchdog, atomic writes, 409 while moving) changes to the Raspberry Pi.
#
# The Pi config holds site-tuned values, so it is patched in place, not copied.
# Usage (from controller/ directory):
#   bash deploy/deploy_all.sh [host] [--with-service]
set -euo pipefail

HOST="192.168.137.100"
WITH_SERVICE=0
for arg in "$@"; do
  case "$arg" in
    --with-service) WITH_SERVICE=1 ;;
    *) HOST="$arg" ;;
  esac
done

KEY="$HOME/.ssh/ev40_pi_key"
SSH=(ssh -o ConnectTimeout=8 -i "$KEY" "lift@$HOST")
APP=/home/lift/controller
STAMP=$(date +%Y%m%d-%H%M)

# Ensure local working tree has required files
mapfile -t FILES < <(find src/ev40ctl -type f \( -name '*.py' -o -name '*.html' \) | sort)
[ "${#FILES[@]}" -gt 0 ] || { echo "src/ev40ctl dosyaları bulunamadı (controller/ dizininden çalıştırın)"; exit 1; }

# 1. Only deploy/restart while the car stands still.
status=$("${SSH[@]}" "curl -s localhost:8080/api/status" || true)
echo "Pi durumu: ${status:0:300}"
read -r -p "Kabin duruyor mu (yukari/asagi 0)? Devam icin 'e': " ok
[ "$ok" = "e" ] || exit 1

# 2. Backup current Pi src + config + service
"${SSH[@]}" "cd $APP && mkdir -p backup-$STAMP-all && tar czf backup-$STAMP-all/src-config.tgz src/ev40ctl config/controller.yaml deploy/ev40-controller.service"

# 3. Copy all src/ev40ctl files (creating any new subdirectories)
"${SSH[@]}" "cd $APP && mkdir -p src/ev40ctl/api/static src/ev40ctl/control src/ev40ctl/drives src/ev40ctl/io src/ev40ctl/modbus"
for f in "${FILES[@]}"; do
  scp -q -o ConnectTimeout=8 -i "$KEY" "$f" "lift@$HOST:$APP/$f"
done

# 4. Patch config/controller.yaml in place (keep site-tuned values intact)
"${SSH[@]}" "cd $APP && python3 - <<'EOF'
import re

p = 'config/controller.yaml'
s = open(p, encoding='utf-8').read()

# 2026-12-13 soft-start
s, n1 = re.subn(r'(?m)^  initial: 0\.0\s*$', '  initial: 0.015', s)
print('speeds.initial patched:', n1)
if 'start_time_s:' not in s:
    s, n2 = re.subn(r'(?m)^(  low_to_high_time_s: .*)$', r'\1\n  start_time_s: 0.6', s, count=1)
    print('curve.start_time_s added:', n2)

# 2026-12-15 E1-04 frequency clamp
if 'max_frequency_hz:' not in s:
    s, n3 = re.subn(r'(?m)^(limits:\s*)$', r'\1\n  max_frequency_hz: 50.0', s, count=1)
    print('limits.max_frequency_hz added:', n3)

open(p, 'w', encoding='utf-8').write(s)
try:
    import yaml
except ImportError:
    print('yaml module missing: config not parse-checked here; check the service log')
else:
    yaml.safe_load(open(p, encoding='utf-8'))
    print('yaml ok')
EOF"

# 5. Verify MD5 of every copied file
for f in "${FILES[@]}"; do
  local_md5=$(md5sum "$f" | cut -c1-32)
  remote_md5=$("${SSH[@]}" "md5sum $APP/$f" | cut -c1-32)
  [ "$local_md5" = "$remote_md5" ] && echo "ok  $f" || { echo "MD5 FARKLI: $f"; exit 1; }
done

# 6. Optional systemd service update (Type=notify + watchdog)
if [ "$WITH_SERVICE" -eq 1 ]; then
  scp -q -o ConnectTimeout=8 -i "$KEY" deploy/ev40-controller.service "lift@$HOST:$APP/deploy/ev40-controller.service"
  "${SSH[@]}" "sudo cp $APP/deploy/ev40-controller.service /etc/systemd/system/ev40-controller.service && sudo systemctl daemon-reload"
fi

# 7. Restart service and verify health
"${SSH[@]}" "sudo systemctl restart ev40-controller && sleep 4 && systemctl is-active ev40-controller && journalctl -u ev40-controller -n 20 --no-pager"
