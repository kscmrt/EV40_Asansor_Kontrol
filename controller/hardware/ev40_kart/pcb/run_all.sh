#!/usr/bin/env bash
# Tüm PCB akışı: netlist -> yerleşim -> Freerouting -> bakır dökümü -> DRC -> çıktılar.
# Çalıştırma: bash hardware/ev40_kart/pcb/run_all.sh
set -euo pipefail
cd "$(dirname "$0")"
KPY="/c/Program Files/KiCad/10.0/bin/python.exe"
KCLI="/c/Program Files/KiCad/10.0/bin/kicad-cli.exe"
FR="/c/Users/Asus/tools/freerouting/cli/freerouting-cli.exe"
export PYTHONIOENCODING=utf-8
mkdir -p out
"$KPY" pi_model.py
"$KPY" dcdc_footprint.py
"$KPY" build_pcb.py
"$KPY" export_dsn.py
# ROTA_ATLA=1: önceki out/ev40_kart.ses kullanılır (yerleşim değişmediyse)
[ -n "${ROTA_ATLA:-}" ] || "$FR" -de out/ev40_kart.dsn -do out/ev40_kart.ses -mp 40 -l en > out/route.log 2>&1
grep "Auto-routing stage completed" out/route.log | sed 's/.*final score/final score/'
"$KPY" finish_pcb.py
"$KPY" silk_fix.py
"$KCLI" pcb drc --format json --severity-all --units mm -o out/drc.json ev40_kart.kicad_pcb > /dev/null || true
"$KPY" drc_summary.py

# Üretim dosyaları (JLCPCB/PCBWay vb.): Gerber + delik + dizgi listesi, görseller
rm -rf out/gerber && mkdir -p out/gerber
"$KCLI" pcb export gerbers --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" -o out/gerber/ ev40_kart.kicad_pcb > /dev/null
"$KCLI" pcb export drill --format excellon --excellon-separate-th -o out/gerber/ ev40_kart.kicad_pcb > /dev/null
"$KCLI" pcb export pos --format csv --units mm --side both -o out/dizgi_konumlari.csv ev40_kart.kicad_pcb > /dev/null
(cd out/gerber && powershell -NoProfile -Command "Compress-Archive -Force -Path * -DestinationPath ../ev40_kart_gerber.zip")
"$KCLI" pcb render --side top --width 1800 --height 1550 --quality high -o out/kart_ust.png ev40_kart.kicad_pcb > /dev/null 2>&1
"$KCLI" pcb render --side bottom --width 1800 --height 1550 --quality high -o out/kart_alt.png ev40_kart.kicad_pcb > /dev/null 2>&1
"$KCLI" pcb export svg --layers "F.Cu,F.Silkscreen,Edge.Cuts" --mode-single --fit-page-to-board --exclude-drawing-sheet -o out/ust_bakir.svg ev40_kart.kicad_pcb > /dev/null
"$KCLI" pcb export svg --layers "B.Cu,Edge.Cuts" --mode-single --fit-page-to-board --exclude-drawing-sheet -o out/alt_bakir.svg ev40_kart.kicad_pcb > /dev/null
ls out/gerber | wc -l | xargs echo "gerber dosyası:"

# 3B model (Pi Zero 2 W dahil) ve 3B görseller
mkdir -p out/3d
"$KCLI" pcb export step --subst-models --include-tracks --include-zones --force -o out/3d/ev40_kart.step ev40_kart.kicad_pcb > /dev/null
"$KCLI" pcb export glb --subst-models --include-tracks --include-zones --force -o out/3d/ev40_kart.glb ev40_kart.kicad_pcb > /dev/null
"$KCLI" pcb render --side top --rotate "-45,0,45" --perspective --floor --quality high --width 1800 --height 1300 --zoom 0.85 -o out/3d/kart_izometrik.png ev40_kart.kicad_pcb > /dev/null 2>&1
"$KCLI" pcb render --side top --rotate "-60,0,-30" --perspective --floor --quality high --width 1800 --height 1300 --zoom 0.85 -o out/3d/kart_izometrik2.png ev40_kart.kicad_pcb > /dev/null 2>&1
"$KCLI" pcb render --side bottom --rotate "-60,0,30" --perspective --quality high --width 1800 --height 1300 --zoom 0.85 -o out/3d/kart_alt_pi.png ev40_kart.kicad_pcb > /dev/null 2>&1
"$KCLI" pcb render --side front --rotate "-10,0,0" --perspective --quality high --width 1800 --height 900 -o out/3d/kart_yan.png ev40_kart.kicad_pcb > /dev/null 2>&1
ls out/3d
"$KPY" jlc_export.py
"$KPY" verify_pcb.py
