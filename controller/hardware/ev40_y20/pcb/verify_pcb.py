"""EV40 PCB otomatik doğrulama betiği (Y20+).
KiCad 10 Python ile çalıştırılır:
  "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/ev40_y20/pcb/verify_pcb.py
"""
import fnmatch
import json
import math
import pathlib
import sys

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent
PCB = HERE / "ev40_kart.kicad_pcb"
DRC = HERE / "out" / "drc.json"
MM = pcbnew.ToMM

sys.path.insert(0, str(HERE))
import build_pcb as _bp  # noqa: E402

errors = []


def fail(msg: str) -> None:
    errors.append(msg)
    print(f"FAIL: {msg}")


# 1. KiCad DRC kontrolü
if not DRC.exists():
    fail(f"DRC dosyası yok: {DRC}")
else:
    drc = json.loads(DRC.read_text(encoding="utf-8"))
    if DRC.stat().st_mtime < PCB.stat().st_mtime:
        fail("DRC eski")
    if drc["source"] != PCB.name or not {"warning", "error"} <= set(drc["included_severities"]):
        fail("DRC kaynağı veya kapsamı yanlış")
    drc_errs = [v for v in drc["violations"] if v.get("severity") == "error"]
    unconn = drc["unconnected_items"]
    print("DRC uyarıları:", sum(v["severity"] == "warning" for v in drc["violations"]))
    if drc_errs:
        fail(f"DRC'de {len(drc_errs)} hata var")
    if unconn:
        fail(f"DRC'de {len(unconn)} bağlantısız öğe var")
    print(f"DRC {len(drc_errs)} hata, {len(unconn)} bağlantısız")

b = pcbnew.LoadBoard(str(PCB))
b.BuildConnectivity()
connectivity = b.GetConnectivity()
ground = b.FindFootprintByReference("J10").FindPadByNumber("2")
ground_ids = {item.m_Uuid.AsString() for item in connectivity.GetConnectedItems(ground)}
for ref, pin in (("U3","2"),("U17","2"),("U17","3")):
    pad = b.FindFootprintByReference(ref).FindPadByNumber(pin)
    if pad.m_Uuid.AsString() not in ground_ids:
        fail(f"{ref}.{pin} J10 GND dönüşünden kopuk")

# Compare physical pad nets, not just labels on the schematic.
for ref in ("J10", "J22", "J25", "J26", "U14", "U17", "U18", "F6", "F7",
            "C27", "C28", "D_TV1", "D_TV2", "D_PWM1", "D_PWM2",
            "Q_PWM1", "Q_PWM2", "R_IS1", "R_IS2", "U_IS1", "U_IS2",
            "R_OE", "R_SEN1", "R_SEN2", "R_PG1", "R_PG2", "R_PDM1", "R_PDM2"):
    fp = b.FindFootprintByReference(ref)
    if fp is None:
        fail(f"Eksik parça {ref}")
        continue
    actual = {}
    for pad in fp.Pads():
        actual.setdefault(pad.GetNumber(), set()).add(pad.GetNetname())
    for pin, expected in _bp.nl.PARTS[ref][2].items():
        pad_num = {"K": "1", "A": "2"}.get(pin, str(pin))
        if actual.get(pad_num) != {expected}:
            fail(f"{ref}.{pin} PCB neti {actual.get(pad_num)}, beklenen {expected}")

# 2. İz genişliği ve via annular ring kontrolü
CONTACT_PATS = ("K*_COM", "K*_NO", "K*_NC")
INPUT_PATS = ("IN*+", "IN*-", "IN*_HV", "IN*_S", "IN*_G", "IN*_L", "IN*_RTN")
POWER_1MM = ("5V", "V24", "SW", "V24_F", "V24_LOOP", "K*_DRV")
iso_nets = set(_bp.nl.iso_nets())


def match_any(name: str, pats) -> bool:
    return any(fnmatch.fnmatch(name, p) for p in pats)


narrow_tracks = []
bad_vias = []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        w = MM(t.GetWidth(pcbnew.F_Cu))
        d = MM(t.GetDrillValue())
        ring = (w - d) / 2.0
        if ring < 0.149:
            bad_vias.append((t.GetNetname(), w, d, ring))
        continue

    net = t.GetNetname()
    w = MM(t.GetWidth())
    if net == "V_PWM_RAW":
        min_w = 2.5
    elif net in ("PWM1_SH", "PWM2_SH", "V_PWM1", "V_PWM2", "PWM1_OUT", "PWM2_OUT"):
        min_w = 1.25
    elif match_any(net, CONTACT_PATS):
        min_w = 0.149
    elif match_any(net, INPUT_PATS):
        min_w = 0.29
    elif net in ("V24", "5V", "SW", "V24_F", "V24_LOOP"):
        min_w = 0.149
    elif net in iso_nets:
        min_w = 0.149
    else:
        min_w = 0.149
    if w < min_w:
        narrow_tracks.append((net, w, min_w, t.GetLayerName()))

if narrow_tracks:
    fail(f"{len(narrow_tracks)} dar iz bulundu (ilk 5): {narrow_tracks[:5]}")
else:
    print("OK: Kontrol edilen iz genişlikleri alt sınırı karşılıyor")

if bad_vias:
    fail(f"{len(bad_vias)} via annular ring < 0,15 mm: {bad_vias[:5]}")
else:
    print("OK: Tüm viaların annular ring değeri >= 0,15 mm")

# 3. Komşu katman Şebeke - GND çakışma kontrolü
gnd_zones = {z.GetFirstLayer(): z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND"}
sg_zones = {z.GetFirstLayer(): z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "SG"}
if len(gnd_zones) != 4 or len(sg_zones) != 4:
    fail("Dört katmanda da GND ve SG dolgu bölgeleri bekleniyor")
adj_pairs = [(pcbnew.F_Cu, pcbnew.In1_Cu), (pcbnew.In1_Cu, pcbnew.In2_Cu), (pcbnew.In2_Cu, pcbnew.B_Cu)]
overlaps = 0
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        continue
    net = t.GetNetname()
    if not (match_any(net, CONTACT_PATS) or match_any(net, INPUT_PATS)):
        continue
    l_trk = t.GetLayer()
    x1, y1 = MM(t.GetStart().x), MM(t.GetStart().y)
    x2, y2 = MM(t.GetEnd().x), MM(t.GetEnd().y)
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 0.5) + 1)
    for la, lb in adj_pairs:
        other = lb if l_trk == la else (la if l_trk == lb else None)
        if other is None or other not in gnd_zones:
            continue
        z = gnd_zones[other]
        for k in range(steps + 1):
            px = x1 + (x2 - x1) * k / steps
            py = y1 + (y2 - y1) * k / steps
            if z.HitTestFilledArea(other, pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py))):
                overlaps += 1
                break

if overlaps:
    fail(f"Komşu katmanlarda {overlaps} şebeke-GND çakışması var")
else:
    print("OK: Komşu katmanlarda şebeke-GND çakışması 0")

# 4. H1 -> SG bakır mesafesi
h1 = b.FindFootprintByReference("H1").GetPosition()
min_h1_sg = None
for deg in range(0, 360, 5):
    rad = math.radians(deg)
    for r in [x * 0.1 for x in range(16, 60)]:
        px, py = MM(h1.x) + r * math.cos(rad), MM(h1.y) + r * math.sin(rad)
        pt = pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py))
        if any(z.HitTestFilledArea(l, pt) for l, z in sg_zones.items()):
            min_h1_sg = r - 1.6 if min_h1_sg is None else min(min_h1_sg, r - 1.6)
            break

if not sg_zones:
    fail("SG dolgu bölgesi bulunamadı")
elif min_h1_sg is None:
    print("H1 çevresinde örneklenen 5,9 mm yarıçap içinde SG dolgu bulunamadı")
elif min_h1_sg < 2.50:
    fail(f"H1 -> SG bakır mesafesi yetersiz: {min_h1_sg:.2f} mm < 2,50 mm")
else:
    print(f"OK: H1 -> SG bakır mesafesi {min_h1_sg:.2f} mm (>= 2,50 mm)")

# 5. U1 termal via ve FID1..FID3 kontrolü
u1 = b.FindFootprintByReference("U1")
tab_pad = max((p for p in u1.Pads() if p.GetNetname() == "GND"),
              key=lambda p: p.GetBoundingBox().GetWidth() * p.GetBoundingBox().GetHeight())
tb = tab_pad.GetBoundingBox()
u1_vias = sum(
    1 for t in b.GetTracks()
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND" and tb.Contains(t.GetPosition())
)
if u1_vias < 20:
    fail(f"U1 termal via sayısı yetersiz: {u1_vias} < 20")
else:
    print(f"OK: U1 termal via sayısı {u1_vias}")

fids = [ref for ref in ("FID1", "FID2", "FID3") if b.FindFootprintByReference(ref) is not None]
if len(fids) != 3:
    fail(f"Eksik fiducial var: {fids}")
else:
    print("OK: FID1, FID2, FID3 mevcut")

if errors:
    sys.exit(1)
print("Y20 PCB otomatik kontrolleri geçti. Akım ve ısıl yeterlilik ölçülmedi.")
