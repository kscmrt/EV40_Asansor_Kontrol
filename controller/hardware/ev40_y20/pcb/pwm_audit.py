"""Inspect final tracks and high-current vias, independent of net class configuration."""
from pathlib import Path
from collections import Counter
import json
import pcbnew as k

base = Path(__file__).resolve().parent
b = k.LoadBoard(str(base/"ev40_kart.kicad_pcb"))
mm = k.ToMM


def pad(ref, num):
    return b.FindFootprintByReference(ref).FindPadByNumber(str(num)).GetPosition()


def dist(a, i, b, j):
    p = pad(a, i)
    q = pad(b, j)
    return round(mm(((p.x-q.x)**2+(p.y-q.y)**2)**0.5), 3)


report = {"pad_distance_mm": {}, "tracks": {}}
for c in ("C27", "C28"):
    report["pad_distance_mm"][f"U18.6-{c}.1"] = dist("U18", 6, c, 1)
for i in (1, 2):
    report["pad_distance_mm"][f"R_IS{i}.1-R_SEN{i}.1"] = dist(f"R_IS{i}", 1, f"R_SEN{i}", 1)
    report["pad_distance_mm"][f"R_IS{i}.2-U_IS{i}.4"] = dist(f"R_IS{i}", 2, f"U_IS{i}", 4)
for net in ("V_PWM_RAW", "V_PWM1", "V_PWM2", "PWM1_OUT", "PWM2_OUT",
            "PWM1_SH", "PWM2_SH", "PWM1_G", "PWM2_G", "V12_GATE"):
    widths, lengths, vias = [], Counter(), []
    for t in b.GetTracks():
        if t.GetNetname() != net:
            continue
        if t.Type() == k.PCB_VIA_T:
            vias.append(mm(t.GetDrillValue()))
        else:
            widths.append(mm(t.GetWidth()))
            lengths[t.GetLayerName()] += t.GetLength() / 1e6
    report["tracks"][net] = {
        "min_width_mm": min(widths, default=None),
        "summed_segment_mm": {name:round(v, 3) for name, v in lengths.items()},
        "drills_mm": vias,
    }
errors = []
for net, data in report["tracks"].items():
    minimum = 2.5 if net == "V_PWM_RAW" else .25 if net.endswith("_G") or net == "V12_GATE" else 1.25
    if data["min_width_mm"] is None or data["min_width_mm"] < minimum:
        errors.append(f"{net}: missing or below {minimum} mm")
report["errors"] = errors
print(json.dumps(report, indent=2))
if errors:
    raise SystemExit(1)
