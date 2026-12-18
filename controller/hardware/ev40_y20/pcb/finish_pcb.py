"""Freerouting sonucunu (out/ev40_kart.ses) karta alır, Y10 güvenlik/DFM
kurallarını uygular (via halkası, şebeke katmanlar arası GND keepout, U1
termal viaları, GND/SG stitching viaları), dört katmana GND/SG bakır dökümü
ekler, doldurur ve kaydeder.

  "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/ev40_kart/pcb/finish_pcb.py
"""
import fnmatch
import math
import pathlib
import sys

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent
PCB = HERE / "ev40_kart.kicad_pcb"
SES = HERE / "out" / "ev40_kart.ses"
MM = pcbnew.FromMM

b = pcbnew.LoadBoard(str(PCB))
for t in list(b.GetTracks()):
    b.Remove(t)
for z in [z for z in b.Zones() if not z.GetIsRuleArea() or z.GetZoneName() == "mains_keepout"]:
    b.Remove(z)
if not pcbnew.ImportSpecctraSES(b, str(SES)):
    sys.exit("SES içe aktarılamadı")
print("iz/via sayısı:", len(b.GetTracks()))

# 1. Via annular ring güvenlik kilidi (IPC Class 2 / JLCPCB standard >= 0,125 mm)
via_fixed = 0
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T:
        continue
    d_mm = pcbnew.ToMM(t.GetDrillValue())
    w_mm = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))
    if w_mm - d_mm + 1e-4 < 0.30:
        if w_mm >= 0.60 - 1e-4:
            t.SetDrill(MM(max(0.30, round(w_mm - 0.30, 3))))
        else:
            t.SetWidth(pcbnew.F_Cu, MM(round(d_mm + 0.30, 3)))
        via_fixed += 1
if via_fixed:
    print(f"via halka düzeltmesi: {via_fixed} via genişletildi")

# Input sınıfı 0.3 mm alt sınırını koru (evrensel sabit akım ~2.2 mA)
in_fixed = 0
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T and fnmatch.fnmatch(t.GetNetname(), "IN*"):
        if pcbnew.ToMM(t.GetWidth()) < 0.29:
            t.SetWidth(MM(0.3))
            in_fixed += 1
if in_fixed:
    print(f"Input iz genişletme: {in_fixed} iz 0.3 mm yapıldı")

min_fixed = 0
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T and pcbnew.ToMM(t.GetWidth()) < 0.149:
        t.SetWidth(MM(0.15))
        min_fixed += 1
if min_fixed:
    print(f"min iz genişletme: {min_fixed} iz 0.15 mm yapıldı")

# Termal kolları yollarla kesilip yetersiz kalan delikli GND pinleri
# (starved_thermal): dökümüne tam bağla. J1: 2.54 mm aralıkta kollar sığmıyor.
for ref in ("J1", "J10", "J25", "J11", "J12", "J13", "J17", "C3"):
    b.FindFootprintByReference(ref).SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

W = pcbnew.ToMM(b.GetBoardEdgesBoundingBox().GetWidth())
H = pcbnew.ToMM(b.GetBoardEdgesBoundingBox().GetHeight())
sys.path.insert(0, str(HERE))
from build_pcb import ISO_X1, ISO_Y1, BAR_X2, BAR_Y2  # noqa: E402

MAINS_PATTERNS = ("K*_COM", "K*_NO", "K*_NC", "VALF_*", "IN*+", "IN*-", "IN*_HV", "IN*_S", "IN*_G", "IN*_L", "IN*_RTN")


def is_mains_net(name: str) -> bool:
    return any(fnmatch.fnmatch(name, pat) for pat in MAINS_PATTERNS)


def add_zone_keepout_poly(pts, name="mains_keepout"):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetZoneName(name)
    z.SetDoNotAllowTracks(False)
    z.SetDoNotAllowVias(False)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    z.SetLayerSet(pcbnew.LSET.AllCuMask())
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(MM(x), MM(y))
    b.Add(z)


# 2. Katmanlar arası şebeke-GND çakışmasını önle:
#    Tüm Input/Contact bakırı altında/üstünde tüm katmanlarda zone fill yasaklanır.
MAINS_MARGIN_MM = 2.5
mains_boxes = []
keepout_cnt = 0
for t in b.GetTracks():
    if not is_mains_net(t.GetNetname()):
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        cx, cy = pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)
        r = pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2 + MAINS_MARGIN_MM
        pts = [(cx + r * math.cos(2 * math.pi * k / 8), cy + r * math.sin(2 * math.pi * k / 8)) for k in range(8)]
        add_zone_keepout_poly(pts)
        mains_boxes.append((cx - r, cy - r, cx + r, cy + r))
        keepout_cnt += 1
    else:
        x1, y1 = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
        x2, y2 = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
        hw = pcbnew.ToMM(t.GetWidth()) / 2 + MAINS_MARGIN_MM
        dx, dy = x2 - x1, y2 - y1
        L = math.hypot(dx, dy)
        if L < 1e-4:
            pts = [(x1 - hw, y1 - hw), (x1 + hw, y1 - hw), (x1 + hw, y1 + hw), (x1 - hw, y1 + hw)]
        else:
            ux, uy = dx / L, dy / L
            nx, ny = -uy, ux
            pts = [
                (x1 - ux * hw - nx * hw, y1 - uy * hw - ny * hw),
                (x2 + ux * hw - nx * hw, y2 + uy * hw - ny * hw),
                (x2 + ux * hw + nx * hw, y2 + uy * hw + ny * hw),
                (x1 - ux * hw + nx * hw, y1 - uy * hw + ny * hw),
            ]
        add_zone_keepout_poly(pts)
        mains_boxes.append((min(x1, x2) - hw, min(y1, y2) - hw, max(x1, x2) + hw, max(y1, y2) + hw))
        keepout_cnt += 1

for fp in b.GetFootprints():
    for pad in fp.Pads():
        if not is_mains_net(pad.GetNetname()):
            continue
        bb = pad.GetBoundingBox()
        x1 = pcbnew.ToMM(bb.GetLeft()) - MAINS_MARGIN_MM
        y1 = pcbnew.ToMM(bb.GetTop()) - MAINS_MARGIN_MM
        x2 = pcbnew.ToMM(bb.GetRight()) + MAINS_MARGIN_MM
        y2 = pcbnew.ToMM(bb.GetBottom()) + MAINS_MARGIN_MM
        add_zone_keepout_poly([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])
        mains_boxes.append((x1, y1, x2, y2))
        keepout_cnt += 1
print(f"şebeke katmanlar-arası keepout bölgesi: {keepout_cnt}")


def add_via(x_mm, y_mm, net, width_mm=0.65, drill_mm=0.3):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(MM(x_mm), MM(y_mm)))
    v.SetWidth(pcbnew.F_Cu, MM(width_mm))
    v.SetDrill(MM(drill_mm))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetNet(net)
    b.Add(v)
    return v


# 3. U1 (LM2596HVS-5.0 TO-263-5) GND termal viaları
#    İç katmanlarda U1 altından geçen sinyal izleriyle (örn. ENC_A, GPIO11) çakışmayı önle.
gnd_net = b.FindNet("GND")
sg_net = b.FindNet("SG")


def point_seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    l2 = dx * dx + dy * dy
    if l2 < 1e-9:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / l2))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


non_gnd_segs = []
non_gnd_pts = []
for t in b.GetTracks():
    if t.GetNetname() == "GND":
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        non_gnd_pts.append((pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y),
                            pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2 + 0.75))
    else:
        non_gnd_segs.append((pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y),
                             pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y),
                             pcbnew.ToMM(t.GetWidth()) / 2 + 0.75))

u1 = b.FindFootprintByReference("U1")
tab_pad = max((p for p in u1.Pads() if p.GetNetname() == "GND"),
              key=lambda p: p.GetBoundingBox().GetWidth() * p.GetBoundingBox().GetHeight())
tb = tab_pad.GetBoundingBox()
tx1, ty1 = pcbnew.ToMM(tb.GetLeft()) + 0.85, pcbnew.ToMM(tb.GetTop()) + 0.85
tx2, ty2 = pcbnew.ToMM(tb.GetRight()) - 0.85, pcbnew.ToMM(tb.GetBottom()) - 0.85
u1_vias = 0
x = tx1
while x <= tx2 + 1e-4:
    y = ty1
    while y <= ty2 + 1e-4:
        ok = (all(math.hypot(x - ox, y - oy) >= r for ox, oy, r in non_gnd_pts) and
              all(point_seg_dist(x, y, x1, y1, x2, y2) >= r for x1, y1, x2, y2, r in non_gnd_segs))
        if ok:
            add_via(x, y, gnd_net, 0.65, 0.3)
            u1_vias += 1
        y += 1.3
    x += 1.3
print(f"U1 termal via: {u1_vias}")

# 4. GND ve SG 4 katmanlı bakır dökümü
POLYS = {
    "GND": [(BAR_X2 + 0.3, 0.5), (W - 0.5, 0.5), (W - 0.5, H - 0.5), (0.5, H - 0.5),
            (0.5, BAR_Y2 + 0.3), (BAR_X2 + 0.3, BAR_Y2 + 0.3)],
    "SG": [(0.5, 0.5), (ISO_X1 - 0.3, 0.5), (ISO_X1 - 0.3, ISO_Y1 - 0.3), (0.5, ISO_Y1 - 0.3)],
}
zones_by_net = {"GND": [], "SG": []}
for net_name, poly in POLYS.items():
    net = b.FindNet(net_name)
    for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer)
        z.SetNet(net)
        z.SetLocalClearance(MM(0.4))
        z.SetMinThickness(MM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)  # SMD tam, delikli termal
        z.SetThermalReliefGap(MM(0.4))
        z.SetThermalReliefSpokeWidth(MM(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        o = z.Outline()
        o.NewOutline()
        for px, py in poly:
            o.Append(MM(px), MM(py))
        b.Add(z)
        zones_by_net[net_name].append(z)

pcbnew.ZONE_FILLER(b).Fill(b.Zones())

# 5. GND ve SG stitching viaları (tüm pad/iz/via/delik ve şebeke keepoutlarından uzak)
obstacles_pt = []
for fp in b.GetFootprints():
    for pad in fp.Pads():
        bb = pad.GetBoundingBox()
        cx = pcbnew.ToMM(bb.GetCenter().x)
        cy = pcbnew.ToMM(bb.GetCenter().y)
        r = max(pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())) / 2 + 1.0
        obstacles_pt.append((cx, cy, r))

track_segs = []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        cx, cy = pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)
        obstacles_pt.append((cx, cy, pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2 + 0.9))
    else:
        x1, y1 = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
        x2, y2 = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
        track_segs.append((x1, y1, x2, y2, pcbnew.ToMM(t.GetWidth()) / 2 + 0.9))

rule_zones = [z for z in b.Zones() if z.GetIsRuleArea()]


def can_stitch(px, py, net_name):
    if px < 2.0 or px > W - 2.0 or py < 2.0 or py > H - 2.0:
        return False
    if net_name == "SG":
        if not (2.0 <= px <= ISO_X1 - 1.5 and 2.0 <= py <= ISO_Y1 - 1.5):
            return False
    else:
        if px <= BAR_X2 + 1.5 and py <= BAR_Y2 + 1.5:
            return False
    for x1, y1, x2, y2 in mains_boxes:
        if x1 - 3.2 <= px <= x2 + 3.2 and y1 - 3.2 <= py <= y2 + 3.2:
            return False
    pt = pcbnew.VECTOR2I(MM(px), MM(py))
    for rz in rule_zones:
        if rz.Outline().Contains(pt):
            return False
    for ox, oy, r in obstacles_pt:
        if math.hypot(px - ox, py - oy) < r:
            return False
    for x1, y1, x2, y2, r in track_segs:
        if point_seg_dist(px, py, x1, y1, x2, y2) < r:
            return False
    # En az F.Cu ve B.Cu üzerinde dolu bakır içinde olmalı
    filled = sum(1 for z in zones_by_net[net_name] if z.HitTestFilledArea(z.GetFirstLayer(), pt))
    return filled >= 3


stitch_cnt = {"GND": 0, "SG": 0}
for net_name, net in (("SG", sg_net), ("GND", gnd_net)):
    step = 10.0 if net_name == "SG" else 13.0
    gx = 4.0
    while gx <= W - 4.0:
        gy = 4.0
        while gy <= H - 4.0:
            if can_stitch(gx, gy, net_name):
                add_via(gx, gy, net, 0.65, 0.3)
                obstacles_pt.append((gx, gy, 1.2))
                stitch_cnt[net_name] += 1
            gy += step
        gx += step
print(f"stitching via: GND={stitch_cnt['GND']}, SG={stitch_cnt['SG']}")

pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(str(PCB), b)
print("kaydedildi:", PCB)
