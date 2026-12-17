#!/usr/bin/env bash
# Deploy the 2026-12-13 soft-start change to the Pi:
#   - curve.start_time_s: start ramp for re-levelling / initial / levelling /
#     intermediate speeds (main.py, control/curve.py, param_limits.py, UI)
#   - speeds.initial 0.0 -> 0.015 m/s (pump pre-pressurises during build-up)
# The Pi config holds site-tuned values, so it is patched in place, not copied.
# Run from the controller folder:  bash deploy/deploy_softstart.sh [host]
set -euo pipefail
HOST="${1:-192.168.137.100}"
KEY="$HOME/.ssh/ev40_pi_key"
SSH=(ssh -o ConnectTimeout=8 -i "$KEY" "lift@$HOST")
APP=/home/lift/controller
FILES=(src/ev40ctl/main.py src/ev40ctl/control/curve.py src/ev40ctl/param_limits.py src/ev40ctl/api/static/index.html)
STAMP=$(date +%Y%m%d-%H%M)

# Only restart while the car stands still.
status=$("${SSH[@]}" "curl -s localhost:8080/api/status" || true)
echo "status: ${status:0:300}"
read -r -p "Kabin duruyor mu (yukari/asagi 0)? Devam icin 'e': " ok
[ "$ok" = "e" ] || exit 1

"${SSH[@]}" "cd $APP && mkdir -p backup-$STAMP-softstart && tar czf backup-$STAMP-softstart/files.tgz ${FILES[*]} config/controller.yaml"
for f in "${FILES[@]}"; do
  scp -o ConnectTimeout=8 -i "$KEY" "$f" "lift@$HOST:$APP/$f"
done

"${SSH[@]}" "cd $APP && python3 - <<'EOF'
import re
p = 'config/controller.yaml'
s = open(p, encoding='utf-8').read()
s, n = re.subn(r'(?m)^  initial: 0\.0\s*$', '  initial: 0.015', s)
print('initial patched:', n)
if 'start_time_s:' not in s:
    s, n = re.subn(r'(?m)^(  low_to_high_time_s: .*)$', r'\1\n  start_time_s: 0.6', s, count=1)
    print('start_time_s added:', n)
open(p, 'w', encoding='utf-8').write(s)
try:
    import yaml
except ImportError:
    print('yaml module missing: config not parse-checked here; check the service log')
else:
    yaml.safe_load(open(p, encoding='utf-8')); print('yaml ok')
EOF"

for f in "${FILES[@]}"; do
  local_md5=$(md5sum "$f" | cut -c1-32)
  remote_md5=$("${SSH[@]}" "md5sum $APP/$f" | cut -c1-32)
  [ "$local_md5" = "$remote_md5" ] && echo "ok  $f" || { echo "MD5 FARKLI: $f"; exit 1; }
done

"${SSH[@]}" "sudo systemctl restart ev40-controller && sleep 4 && systemctl is-active ev40-controller && grep -n '^  initial:\|start_time_s' $APP/config/controller.yaml && journalctl -u ev40-controller -n 15 --no-pager"
