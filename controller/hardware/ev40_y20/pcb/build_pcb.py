"""netlist.py'den KiCad PCB'si üretir: footprint atama, net atama, yerleşim,
kart kenarı, montaj delikleri, net sınıfları. Yönlendirme Freerouting ile
ayrı adımda yapılır (route.ps1), sonra finish_pcb.py bakır döker ve DRC'ye
hazırlar.

KiCad'in kendi Python'u ile çalıştırın:
  "C:/Program Files/KiCad/10.0/bin/python.exe" hardware/ev40_kart/pcb/build_pcb.py
Çıktı: pcb/ev40_kart.kicad_pcb + ev40_kart.kicad_pro
"""
from __future__ import annotations

import json
import fnmatch
import math
import os
import pathlib
import re
import sys

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import netlist as nl  # noqa: E402

FPDIR = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
OUT = HERE / "ev40_kart.kicad_pcb"
PRO = HERE / "ev40_kart.kicad_pro"

W, H = 230.0, 115.0            # kart ölçüsü, mm (Y18: A/B pulse + 2x PWM + CAN-Bus için 200x115)
PI_X0, PI_Y0 = 57.0, 52.0      # Pi Zero'nun sol üst köşesi (kart altında, üstten görünüş)
# Yalıtımlı bölge (sürücü tarafı, SG, sol üst) ve yalıtım şeridi (bakırsız)
ISO_X1, ISO_Y1 = 48.0, 48.0    # yalıtımlı bölgenin sağ/alt sınırı
BAR_X2, BAR_Y2 = 52.8, 52.0    # şeridin sağ/alt sınırı (Pi tarafı burada başlar)
RELAY_X0, RELAY_DX = 64.0, 19.2  # röle klemensleri (üst kenar)
RELAY_XS = {1: 74.8, 2: 89.5, 3: 104.2, 4: 121.5, 5: 141.3, 6: 161.1}
IN_X0, IN_DX = 69.5, 7.2      # kumanda girişi optoları
LEGEND_XY = (57.0, 84.0)       # J2/J3 açıklaması
PI_W, PI_H = 65.0, 30.0

MM = pcbnew.FromMM


def v(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


# ---------------------------------------------------------------- footprint eşleme
DIODE = {"K": "1", "A": "2"}
POLAR = {"+": "1", "-": "2"}
RELAY = {"COM": "11", "COIL1": "A1", "COIL2": "A2", "NO": "14", "NC": "12"}   # Finder 34.51 / HF41F


def footprint_for(package: str):
    """netlist kılıf adı -> (kütüphane, footprint, pin adı -> pad no)."""
    m = re.match(r"2EDG 3.81mm (\d)P", package)
    if m:
        n = m.group(1)
        return ("Connector_Phoenix_MC",
                f"PhoenixContact_MC_1,5_{n}-G-3.81_1x0{n}_P3.81mm_Horizontal", {})
    m = re.match(r"2EDG 5.08mm (\d)P", package)
    if m:
        n = m.group(1)
        return ("Connector_Phoenix_MSTB",
                f"PhoenixContact_MSTBA_2,5_{n}-G-5,08_1x0{n}_P5.08mm_Horizontal", {})
    table = {
        "PinSocket_2x20_P2.54mm": ("Connector_PinSocket_2.54mm", "PinSocket_2x20_P2.54mm_Vertical", {}),
        "Fuseholder_5x20": ("Fuse", "Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open", {}),
        "D_SMC": ("Diode_SMD", "D_SMC", DIODE),
        "D_SMB": ("Diode_SMD", "D_SMB", DIODE),
        "D_SMA": ("Diode_SMD", "D_SMA", DIODE),
        "SOD-123": ("Diode_SMD", "D_SOD-123", DIODE),
        "CP_Radial_D10": ("Capacitor_THT", "CP_Radial_D10.0mm_P5.00mm", POLAR),
        "CP_Radial_D8": ("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm", POLAR),
        "C_1206": ("Capacitor_SMD", "C_1206_3216Metric", {}),
        "C_0805": ("Capacitor_SMD", "C_0805_2012Metric", {}),
        "TO-263-5": ("Package_TO_SOT_SMD", "TO-263-5_TabPin3", {}),
        "L_12x12": ("Inductor_SMD", "L_12x12mm_H8mm", {}),
        "R_2512": ("Resistor_SMD", "R_2512_6332Metric", {}),
        "R_0805": ("Resistor_SMD", "R_0805_2012Metric", {}),
        "R_1206": ("Resistor_SMD", "R_1206_3216Metric", {}),
        "R_2010": ("Resistor_SMD", "R_2010_5025Metric", {}),
        "LED_0805": ("LED_SMD", "LED_0805_2012Metric", DIODE),
        "SMDIP-4": ("Package_DIP", "SMDIP-4_W9.53mm", {}),   # PC817X2CSP9F / LTV-814S (SMD bükük bacak)
        "Relay_Slim": ("Relay_THT", "Relay_SPDT_Finder_34.51_Vertical", RELAY),
        "SOIC-16 / DIP-16": ("Package_SO", "SOIC-16_3.9x9.9mm_P1.27mm", {}),
        "RV_Disc_D7": ("Varistor", "RV_Disc_D7mm_W3.4mm_P5mm", {}),
        "PinHeader_1x02": ("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", {}),
        "PinHeader_1x04": ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", {}),
        "PinHeader_2x02": ("Connector_PinHeader_2.54mm", "PinHeader_2x02_P2.54mm_Vertical", {}),
        "SW_SPST_6x6": ("Button_Switch_SMD", "SW_Push_1TS009xxxx-xxxx-xxxx_6x6x5mm", {}),
        "SW_DIP_2P": ("Button_Switch_SMD", "SW_DIP_SPSTx02_Slide_9.78x7.26mm_W8.61mm_P2.54mm", {}),
        "SW_DIP_5P": ("Button_Switch_SMD", "SW_DIP_SPSTx05_Slide_9.78x14.88mm_W8.61mm_P2.54mm", {}),
        "Buzzer_9mm": ("Buzzer_Beeper", "MagneticBuzzer_PUI_AT-0927-TT-6-R", {}),
        "SOIC-8": ("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", {}),
        "SOIC-8 / DIP-8": ("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm", {}),
        "SOT-23-5": ("Package_TO_SOT_SMD", "SOT-23-5", {}),
        "SOT-23": ("Package_TO_SOT_SMD", "SOT-23", {}),
        "Fuse_1206": ("Fuse", "Fuse_1206_3216Metric", {}),
        "Fuseholder_TR5": ("Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", {}),
        "L_0805": ("Inductor_SMD", "L_0805_2012Metric", {}),
        "SOIC-16W": ("Package_SO", "SOIC-16W_7.5x10.3mm_P1.27mm", {}),
        "Xtal_3215": ("Crystal", "Crystal_SMD_3215-2Pin_3.2x1.5mm", {}),
        "BatteryHolder_CR1220": ("Battery", "BatteryHolder_Keystone_3000_1x12mm", POLAR),
        "DCDC_MORNSUN_2W": ("@ev40", "Mornsun_B_S-2WR3_SIP", {}),
        "C_1210": ("Capacitor_SMD", "C_1210_3225Metric", {}),
        "SOT-223": ("Package_TO_SOT_SMD", "SOT-223-3_TabPin2", {}),
        "SOT-23-6": ("Package_TO_SOT_SMD", "SOT-23-6", {}),
        "MSOP-10": ("Package_SO", "MSOP-10_3x3mm_P0.5mm", {}),
        "TSSOP-24": ("Package_SO", "TSSOP-24_4.4x7.8mm_P0.65mm", {}),
        "TSSOP-28": ("Package_SO", "TSSOP-28_4.4x9.7mm_P0.65mm", {}),
        "SOIC-18W": ("Package_SO", "SOIC-18W_7.5x11.6mm_P1.27mm", {}),
        "TO-252-2": ("Package_TO_SOT_SMD", "TO-252-2", {}),
        "Xtal_5032": ("Crystal", "Crystal_SMD_5032-2Pin_5.0x3.2mm", {}),
        "SOP-4_PM": ("Package_SO", "SOP-4_3.8x4.1mm_P2.54mm", {}),  # AQY212GS: 2,54 mm adım, 6,8 mm bacak açıklığı
        "D_SMA_BI": ("Diode_SMD", "D_SMA", {}),
        "Bridge_ABS": ("Diode_SMD", "Diode_Bridge_Diotec_ABS", {}),
        "SOT-89-3": ("Package_TO_SOT_SMD", "SOT-89-3", {}),
    }
    return table[package]


# ---------------------------------------------------------------- net sınıfları
NETCLASSES = {
    # ad: (iz genişliği, boşluk, via çapı, via deliği) mm
    "Default": (0.25, 0.2, 0.65, 0.3),
    "PWMfeed": (2.5, 0.3, 1.6, 0.8),
    "PWMbranch": (1.25, 0.25, 1.2, 0.6),
    "Power": (1.0, 0.2, 0.8, 0.4),     # 0.2: TSSOP/MSOP pin aralığı (24 V için yeterli)
    "Contact": (2.0, 1.5, 1.0, 0.5),   # röle kontakları (230 V AC olabilir)
    "Input": (0.3, 0.3, 0.7, 0.35),     # evrensel girişler (24-230 V, ~2.2 mA sabit akım)
    "Iso": (0.3, 0.15, 0.8, 0.4),      # yalıtımlı sürücü tarafı (SG); 0.15: ADS1115 MSOP-10 0,5 mm adım; bariyer kuralı ayrı (2,5 mm)
}
PATTERNS = [
    ("K*_COM", "Contact"), ("K*_NO", "Contact"), ("K*_NC", "Contact"),
    ("VALF_*", "Contact"),
    ("IN*+", "Input"), ("IN*-", "Input"), ("IN*_HV", "Input"), ("IN*_S", "Input"),
    ("IN*_G", "Input"), ("IN*_L", "Input"), ("IN*_RTN", "Input"),
    ("VIN24_RAW", "Power"), ("V24_F", "Power"), ("V24", "Power"), ("SW", "Power"),
    ("5V", "Power"), ("GND", "Power"), ("V24_LOOP", "Power"), ("K*_DRV", "Power"),
    ("V_PWM_RAW", "PWMfeed"), ("V_PWM1", "PWMbranch"), ("V_PWM2", "PWMbranch"),
    ("PWM*_OUT", "PWMbranch"), ("PWM*_SH", "PWMbranch"),
] + [(n, "Iso") for n in sorted(nl.iso_nets())]


DRU = HERE / "ev40_kart.kicad_dru"
ISO_CLEARANCE_MM = 2.5
# Şebeke (230 V AC) bakırı -- kumanda girişleri (Input) ve röle kontakları
# (Contact) -- ile alçak gerilim (Pi/24 V SELV ve yalıtımlı SG) arası.
# IEC 60664-1 / EN 62368-1, 250 V rms, aşırı gerilim kategorisi II, kirlilik
# derecesi 2, güçlendirilmiş yalıtım: hava aralığı ≥ 3,0 mm, yüzey kaçağı
# (creepage) ≥ 5,0 mm. Kartta yarık olmadığı için yüzey kaçağı = bakır aralığı:
# her katmanda (iç katmanlar dahil, GND dökümü de bu kurala uyar) 5,0 mm.
HV_CLASSES = ("Input", "Contact")
HV_CLEARANCE_MM = 5.0
BARRIER_PARTS = ("PS1", "U3", "U9")   # bariyeri aşan parçalar


def write_rules():
    """Yalıtım: sürücü tarafı (Iso) ile Pi tarafı arasında en az 2,5 mm
    (24 V fonksiyonel yalıtım; PS1 pin 2-4 arası 3,28 mm, U9 gövde altı 3,9 mm)."""
    DRU.write_text(
        "(version 1)\n"
        f'(rule "yalitim"\n  (constraint clearance (min {ISO_CLEARANCE_MM}mm))\n'
        "  (condition \"A.NetClass == 'Iso' && B.NetClass != 'Iso'\"))\n"
        # Giriş optosunun LED uçları (pin 1-2) arası yalnız LED gerilimi (~1,2 V):
        # Input sınıfının 0,8 mm'si (şebeke girişleri arası) bu çifte uygulanmaz.
        '(rule "opto_led"\n  (constraint clearance (min 0.5mm))\n'
        "  (condition \"A.memberOfFootprint('U_IN*') && B.memberOfFootprint('U_IN*')\"))\n"
        '(rule "hv_cc_inner"\n  (constraint clearance (min 0.3mm))\n'
        "  (condition \"(A.memberOfFootprint('Q_IN*') && B.memberOfFootprint('Q_IN*')) || "
        "(A.memberOfFootprint('R_CS*') && B.memberOfFootprint('R_CS*'))\"))\n"
        '(rule "tssop24_exit"\n  (constraint clearance (min 0.15mm))\n'
        "  (condition \"A.memberOfFootprint('U13') || B.memberOfFootprint('U13')\"))\n"
        '(rule "msop10_exit"\n  (constraint clearance (min 0.15mm))\n'
        "  (condition \"A.memberOfFootprint('U17') || B.memberOfFootprint('U17')\"))\n"
        # En sonda: aynı anda birden çok kural eşleşirse sonuncusu geçerlidir.
        f'(rule "sebeke_230V"\n  (constraint clearance (min {HV_CLEARANCE_MM}mm))\n'
        "  (condition \"(A.NetClass == 'Input' || A.NetClass == 'Contact') && "
        "B.NetClass != 'Input' && B.NetClass != 'Contact'\"))\n",
        encoding="utf-8")


def write_project():
    classes = []
    for name, (w, c, vd, vh) in NETCLASSES.items():
        classes.append({
            "name": name, "clearance": c, "track_width": w, "via_diameter": vd, "via_drill": vh,
            "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_width": 0.2,
            "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "wire_width": 6, "bus_width": 12,
            "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)",
            "schematic_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647 if name == "Default" else 0,
        })
    pro = {
        "board": {"design_settings": {
            "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2},
            "rules": {"min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.5,
                      "min_via_annular_width": 0.15,
                      "min_through_hole_diameter": 0.3, "min_copper_edge_clearance": 0.5,
                      "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25},
            "rule_severities": {"lib_footprint_issues": "ignore", "lib_footprint_mismatch": "ignore"},
            "track_widths": [0.0, 0.25, 0.4, 1.0, 2.0],
            "via_dimensions": [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.65, "drill": 0.3},
                               {"diameter": 0.8, "drill": 0.4}],
        }},
        "meta": {"filename": PRO.name, "version": 3},
        # Kütüphane tablosu bu projeye bağlı değil (footprint'ler kartın içinde);
        # bu uyarılar kartla ilgili değil.
        "rule_severities_note": "lib_footprint_issues/mismatch ignored",
        "net_settings": {"classes": classes, "meta": {"version": 4},
                         "netclass_assignments": None,
                         "netclass_patterns": [{"netclass": c, "pattern": p} for p, c in PATTERNS]},
    }
    PRO.write_text(json.dumps(pro, indent=2), encoding="utf-8")
    write_rules()


# ---------------------------------------------------------------- yerleşim yardımcıları
def bbox(fp, margin=0.0):
    b = fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(b.GetLeft()) - margin, pcbnew.ToMM(b.GetTop()) - margin,
            pcbnew.ToMM(b.GetRight()) + margin, pcbnew.ToMM(b.GetBottom()) + margin)


def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


PI_KEEP = (PI_X0, PI_Y0, PI_X0 + PI_W, PI_Y0 + PI_H)
placed: list[tuple[str, tuple]] = []
# Yerleşimde şebeke yalıtımı: (ref, pad kutusu, şebeke mi) -- yönlendirmeden
# önce pedler arası HV_CLEARANCE_MM (+ iz geçişi için pay) sağlanır.
placed_pads: list[tuple[str, tuple, bool]] = []
HV_PLACE_MARGIN_MM = 0.5


def is_hv_net(name: str) -> bool:
    return any(fnmatch.fnmatchcase(name, pat) for pat, cls in PATTERNS if cls in HV_CLASSES)


def pad_boxes(fp):
    out = []
    for pd in fp.Pads():
        n = pd.GetNetname()
        if not n:
            continue
        b = pd.GetBoundingBox()
        out.append(((pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()),
                     pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())), is_hv_net(n)))
    return out


def box_gap(a, b):
    dx = max(0.0, max(a[0], b[0]) - min(a[2], b[2]))
    dy = max(0.0, max(a[1], b[1]) - min(a[3], b[3]))
    return math.hypot(dx, dy)


def hv_ok(fp, ref):
    need = HV_CLEARANCE_MM + HV_PLACE_MARGIN_MM
    for box, hv in pad_boxes(fp):
        for r, pb, phv in placed_pads:
            if r != ref and hv != phv and box_gap(box, pb) < need:
                if os.environ.get("EV40_HV_DEBUG"):
                    print("HV çakışma:", ref, box, "<->", r, pb, round(box_gap(box, pb), 2))
                return False
    return True


def is_smd(fp):
    return all(p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD for p in fp.Pads() if p.GetNumber())


ISO_NETS = nl.iso_nets()


def domain_ok(fp, ref, b):
    """Yalıtımlı parça yalıtımlı bölgede, Pi tarafı parçası dışarıda kalmalı."""
    if ref in nl.ISOLATORS or ref not in nl.PARTS:
        return True
    nets = set(nl.PARTS[ref][2].values())
    if nets <= ISO_NETS:
        return b[2] <= ISO_X1 and b[3] <= ISO_Y1
    if not nets & ISO_NETS:
        return b[0] >= BAR_X2 or b[1] >= BAR_Y2
    return True


def fits(fp, ref, margin=0.4):
    b = bbox(fp, margin)
    if b[0] < 1.0 or b[1] < 1.0 or b[2] > W - 1.0 or b[3] > H - 1.0:
        return False
    if not domain_ok(fp, ref, bbox(fp)):
        return False
    if ref != "J1" and overlap(b, PI_KEEP) and not is_smd(fp):
        return False  # Pi'nin altına yalnızca alçak SMD parça
    if any(overlap(b, pb) for _r, pb in placed):
        return False
    return hv_ok(fp, ref)


def commit(fp, ref, margin=0.4):
    placed.append((ref, bbox(fp, margin)))
    placed_pads.extend((ref, box, hv) for box, hv in pad_boxes(fp))


def place_at(fp, ref, x, y, rot=0.0):
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(v(x, y))
    commit(fp, ref)


def place_near(fp, ref, x, y, rots=(0, 90)):
    """(x, y) çevresinde çakışmayan ilk yer (spiral arama)."""
    for r in range(0, 60):
        rad = r * 0.8
        steps = max(1, int(2 * math.pi * rad / 1.2))
        for k in range(steps):
            a = 2 * math.pi * k / steps
            px, py = x + rad * math.cos(a), y + rad * math.sin(a)
            for rot in rots:
                fp.SetOrientationDegrees(rot)
                fp.SetPosition(v(px, py))
                if fits(fp, ref):
                    commit(fp, ref)
                    return
    if os.environ.get("EV40_TASLAK"):          # yerleşim denemesi: sığmayanı kartın dışına koy
        print(f"SIĞMADI: {ref} ({x},{y})")
        fp.SetPosition(v(W + 20, y))
        placed.append((ref, (W + 19, y, W + 19, y)))
        return
    raise RuntimeError(f"{ref}: ({x},{y}) çevresinde yer bulunamadı")


def pad_xy(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num:
            return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
    raise KeyError(num)


def place_edge_terminal(fp, ref, edge, along):
    """Takmalı klemens: fiş tarafı kart kenarına bakacak şekilde."""
    best = None
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(v(0, 0))
        b = bbox(fp)
        px, py = pad_xy(fp, "1")
        qx, qy = pad_xy(fp, "2")
        # pin sırası kenara paralel olmalı
        if edge in ("top", "bottom") and abs(qy - py) > 0.01:
            continue
        if edge in ("left", "right") and abs(qx - px) > 0.01:
            continue
        # fiş tarafı: bbox'un pad hattından en uzak kenarı
        d = {"top": py - b[1], "bottom": b[3] - py, "left": px - b[0], "right": b[2] - px}
        if best is None or d[edge] > best[1]:
            best = (rot, d[edge])
    fp.SetOrientationDegrees(best[0])
    fp.SetPosition(v(0, 0))
    b = bbox(fp)
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    if edge == "top":
        x, y = along - cx, 1.5 - b[1]
    elif edge == "bottom":
        x, y = along - cx, H - 1.5 - b[3]
    elif edge == "left":
        x, y = 1.5 - b[0], along - cy
    else:
        x, y = W - 1.5 - b[2], along - cy
    fp.SetPosition(v(x, y))
    edge_margin = 0.2 if edge == "bottom" else 0.4
    if not fits(fp, ref, margin=edge_margin):
        raise RuntimeError(f"{ref} kenara sığmadı")
    commit(fp, ref, margin=edge_margin)
    # pin adları / başlık için parçasız şerit (sol ve alt kenar)
    b = bbox(fp)
    if edge == "left":
        placed.append((ref + "_etiket", (b[2], b[1], b[2] + 4.0, b[3])))
    elif edge == "bottom":
        placed.append((ref + "_etiket", (b[0], b[1] - 2.4, b[2], b[1])))
    elif edge == "top":
        placed.append((ref + "_etiket", (b[0], b[3], b[2], b[3] + (3.4 if ref in RELAY_TITLES else 2.5))))
    elif edge == "right":
        placed.append((ref + "_etiket", (b[0] - 6.5, b[1], b[0], b[3])))


def relay_rot(fp):
    """Kontak pedi (11) bobin pedinden (A1) yukarıda olacak dönüş."""
    for rot in (90, 270, 0, 180):
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(v(0, 0))
        if pad_xy(fp, "11")[1] < pad_xy(fp, "A1")[1] - 5:
            return rot
    raise RuntimeError("röle yönü bulunamadı")


def opto_rot(fp):
    """Optonun şebeke tarafı (pin 1-2) aşağıda, J2/J3'e bakan dönüş."""
    for rot in (90, 270):
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(v(0, 0))
        if pad_xy(fp, "1")[1] > pad_xy(fp, "3")[1] + 5:
            return rot
    raise RuntimeError("opto yönü bulunamadı")


def place_pi_socket(fp):
    """Pi Zero 2 WH (pinler yukarı) kartın ALTINDA durur, bu kart HAT gibi
    üstüne oturur; dişi soket kartın alt yüzündedir. Üstten bakınca Pi'nin
    kendi üst görünüşü: pin 1 (8.37, 4.77), tek pinler iç sırada, 2-4-6..
    kenar sırasında, pinler +x yönünde artar. Soketi alta çevirmek bu aynalı
    dizilimi verir (üstte bırakılırsa döndürmeyle elde edilemez)."""
    fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for rot in (0, 90, 180, 270):
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(v(0, 0))
        p1, p2, p3 = pad_xy(fp, "1"), pad_xy(fp, "2"), pad_xy(fp, "3")
        if abs(p3[0] - p1[0] - 2.54) < 0.01 and abs(p2[1] - p1[1] + 2.54) < 0.01:
            break
    else:
        raise RuntimeError("Pi soketi yönü bulunamadı")
    tx, ty = PI_X0 + 8.37, PI_Y0 + 4.77
    fp.SetPosition(v(tx - p1[0], ty - p1[1]))
    commit(fp, "J1")


# ---- Bağlantı etiketleri (serigrafi): doğrudan saha fonksiyon adları
TERMINAL_LABELS = {
    "J10": ("BESLEME 24VDC", {"1": "+24V", "2": "0V"}),
    "J11": ("MODBUS RS485", {"1": "A+", "2": "B-", "3": "SG"}),
    "J17": ("SURUCU ANALOG", {"1": "0-10V", "2": "SG", "3": "AI1", "4": "AI2", "5": "SG"}),
    "J16": ("SURUCU DURUM (24V)", {"1": "+24", "2": "0V", "3": "HT+", "4": "HT-",
                                    "5": "HZ+", "6": "HZ-", "7": "ST+", "8": "ST-"}),
    "J15": ("SURUCU KOMUT (KURU)", {"1": "RUN", "2": "RUN", "3": "RST", "4": "RST",
                                    "5": "DO3", "6": "DO3", "7": "DO4", "8": "DO4"}),
    "J12": ("BASINC 4-20mA", {"1": "+24V", "2": "SIG", "3": "0V"}),
    "J13": ("YEDEK 4-20mA", {"1": "+24V", "2": "SIG", "3": "0V"}),
    "J14": ("YAG SICAKLIK", {"1": "3V3", "2": "DAT", "3": "0V"}),
    "J18": ("ENKODER/DEBI", {"1": "+24", "2": "A", "3": "B", "4": "0V"}),
    "J22": ("PWM VALF 24V", {"1": "+24", "2": "P1-", "3": "+24", "4": "P2-"}),
    "J23": ("CAN-BUS", {"1": "H", "2": "L", "3": "GND"}),
    "J25": ("PWM IN 24V", {"1": "+24", "2": "0V"}),
    "J26": ("GATE", {"1": "+12", "2": "0V", "3": "OE#"}),
    "J24": ("HALL / 0-10V FB", {"1": "+5V", "2": "SIG", "3": "0V"}),
    "J2": ("J2 YUKARI (24-230V)",
           {"1": "A+", "2": "A-", "3": "B+", "4": "B-"}),
    "J3": ("J3 ASAGI (24-230V)",
           {"1": "C+", "2": "C-", "3": "D+", "4": "D-"}),
    "J21": ("J21 REV/G1 (24-230V)",
            {"1": "I+", "2": "I-", "3": "G1+", "4": "G1-"}),
    "J20": ("J20 BOBIN", {"1": "+/L", "2": "-/N"}),
}
RELAY_TITLES = {
    "J4": ("K1", "J4 VALF1/A3"),
    "J5": ("K2", "J5 ASAGI 1"),
    "J6": ("K3", "J6 ASAGI 2"),
    "J7": ("K4", "J7 ALARM 1"),
    "J8": ("K5", "J8 ALARM 2"),
    "J9": ("K6", "J9 YEDEK"),
}
for _term, (_kref, _rtitle) in RELAY_TITLES.items():
    if _term in ("J4", "J5", "J6"):
        TERMINAL_LABELS[_term] = (_rtitle, {"1": "CIK", "2": "-/N"})
    else:
        TERMINAL_LABELS[_term] = (_rtitle, {"1": "C", "2": "NO", "3": "NC"})


def add_text(board, text, x, y, size=1.2, layer=None, rot=0.0, justify="center"):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetLayer(pcbnew.F_SilkS if layer is None else layer)
    t.SetTextSize(v(size, size))
    t.SetTextThickness(MM(size * 0.15))
    t.SetTextAngleDegrees(rot)
    t.SetHorizJustify({"left": pcbnew.GR_TEXT_H_ALIGN_LEFT, "right": pcbnew.GR_TEXT_H_ALIGN_RIGHT,
                       "center": pcbnew.GR_TEXT_H_ALIGN_CENTER}[justify])
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    t.SetPosition(v(x, y))
    board.Add(t)


def label_terminals(board, fps):
    """Her klemensin pinlerinin yanına pin adını, biraz içeriye başlığını yazar."""
    for ref, (title, pins) in TERMINAL_LABELS.items():
        fp = fps[ref]
        fp.Reference().SetVisible(False)
        b = bbox(fp)
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        dist = {"top": b[1], "bottom": H - b[3], "left": b[0], "right": W - b[2]}
        edge = min(dist, key=dist.get)
        for num, name in pins.items():
            px, py = pad_xy(fp, num)
            if ref == "J16":
                pin_sz = 0.72
            elif ref in ("J2", "J3", "J21"):
                pin_sz = 0.78
            elif ref in RELAY_TITLES or ref in ("J20", "J11", "J10", "J14", "J18", "J12", "J13", "J22", "J23", "J24", "J25", "J26"):
                pin_sz = 0.85
            else:
                pin_sz = 0.95
            if edge == "top":
                add_text(board, name, px, b[3] + (0.85 if ref in RELAY_TITLES else 0.90), pin_sz)
            elif edge == "bottom":
                add_text(board, name, px, b[1] - (0.85 if ref in ("J2", "J3", "J21") else 1.1), pin_sz)
            elif edge == "left":
                add_text(board, name, b[2] + 0.8, py, pin_sz, justify="left")
            else:
                add_text(board, name, b[0] - 0.7, py, pin_sz, justify="right")
        if ref in RELAY_TITLES:
            _kref, rtitle = RELAY_TITLES[ref]
            add_text(board, rtitle, cx, b[3] + 2.35, 0.82)
        elif edge == "top":
            tx = cx + 1.8 if ref == "J20" else cx
            add_text(board, title, tx, b[3] + 2.25, 0.80)
        elif edge == "bottom":
            if ref in ("J2", "J3", "J21"):
                short_title = {"J2": "J2 YUKARI", "J3": "J3 ASAGI", "J21": "J21 REV/G1"}[ref]
                add_text(board, short_title, cx, b[1] - 2.05, 0.78)
            else:
                add_text(board, title, cx, b[1] - 2.8, 0.95)
        elif edge == "left":
            short = {"J15": "SURUCU KOMUT (KURU)", "J17": "SURUCU ANALOG (SG)"}[ref]
            ty = b[1] - 1.0 if ref == "J15" else b[1] - 1.2
            add_text(board, short, b[0] + 0.5, ty, 0.95, justify="left")
        else:
            add_text(board, title, b[0] - 5.6, cy, 0.95, rot=90)

    # Arka yüz (B.SilkS) saha hızlı başvuru tablosu
    back_legend = [
        "EV40 HIDROLIK ASANSOR KARTI - Y20",
        f"J2: {TERMINAL_LABELS['J2'][0]}  |  J3: {TERMINAL_LABELS['J3'][0]}",
        f"J21: {TERMINAL_LABELS['J21'][0]}  |  J20: BOBIN BES 24-230V (F5 5A)",
        "J16: HT=Hata  HZ=Hazir  ST=STO",
        "SW_DRV: 1=120R  2-3=BIAS  4-5=AI mA",
        "SW_CFG: 1=AP (ev40-ap)  2=TEL (Hotspot)  OFF=Kapali",
    ]
    for i, line in enumerate(back_legend):
        add_text(board, line, 88.0, 84.5 + i * 2.0, 0.90,
                 layer=pcbnew.B_SilkS, justify="center")

    # SW_DRV (5'li DIP): her anahtarın pad Y hizasına net etiket
    b_drv = bbox(fps["SW_DRV"])
    for idx, lbl in ((1, "1:120R"), (2, "2:BIAS"), (3, "3:BIAS"), (4, "4:mA1"), (5, "5:mA2")):
        _px, py = pad_xy(fps["SW_DRV"], str(idx))
        add_text(board, lbl, b_drv[2] + 0.45, py, 0.72, justify="left")

    # SW_CFG (2'li DIP): anahtar 1 ve 2 hizalı etiket
    b_cfg = bbox(fps["SW_CFG"])
    if abs(fps["SW_CFG"].GetOrientationDegrees() % 180) < 1.0:
        for idx, lbl in ((1, "1:AP"), (2, "2:TEL")):
            _px, py = pad_xy(fps["SW_CFG"], str(idx))
            add_text(board, lbl, b_cfg[2] + 0.55, py, 0.82, justify="left")
    else:
        add_text(board, "1:AP  2:TEL", (b_cfg[0] + b_cfg[2]) / 2, b_cfg[1] - 1.1, 0.82)

    # J19 (OLED I2C): pin etiketleri + başlık
    b_j19 = bbox(fps["J19"])
    for pnum, plbl in (("1", "G"), ("2", "3V"), ("3", "SC"), ("4", "SD")):
        px, _py = pad_xy(fps["J19"], pnum)
        add_text(board, plbl, px, b_j19[1] - 1.0, 0.75)
    add_text(board, "OLED I2C", (b_j19[0] + b_j19[2]) / 2, b_j19[3] + 1.1, 0.85)

    # SW1, BZ1, F1, LED1..LED3 fonksiyon etiketleri
    b_sw1 = bbox(fps["SW1"])
    add_text(board, "WiFi/TEST", (b_sw1[0] + b_sw1[2]) / 2, b_sw1[1] - 1.0, 0.85)
    b_bz1 = bbox(fps["BZ1"])
    add_text(board, "BUZZER", b_bz1[2] + 0.6, (b_bz1[1] + b_bz1[3]) / 2, 0.85, justify="left")
    fps["F1"].Reference().SetVisible(False)
    b_f1 = bbox(fps["F1"])
    add_text(board, "F1 2A", (b_f1[0] + b_f1[2]) / 2, b_f1[1] - 1.0, 0.90)
    fps["F5"].Reference().SetVisible(False)
    b_f5 = bbox(fps["F5"])
    add_text(board, "F5 5A", (b_f5[0] + b_f5[2]) / 2, b_f5[3] + 1.0, 0.80)
    for lref, llbl in (("LED1", "5V"), ("LED2", "OK"), ("LED3", "HATA")):
        bl = bbox(fps[lref])
        add_text(board, llbl, (bl[0] + bl[2]) / 2, bl[1] - 0.9, 0.80)
    for ch, lbl in ((1, "A"), (2, "B"), (3, "C"), (4, "D"), (5, "I"), (6, "G1")):
        bl = bbox(fps[f"LED_IN{ch}"])
        add_text(board, lbl, bl[0] - 0.45, (bl[1] + bl[3]) / 2, 0.72, justify="right")
    for b_, lbl in ((1, "RUN"), (2, "RST"), (3, "DO3"), (4, "DO4")):
        bl = bbox(fps[f"LED_DO{b_}"])
        add_text(board, lbl, bl[2] + 0.5, (bl[1] + bl[3]) / 2, 0.72, justify="left")
    for ch in range(1, 7):
        bl = bbox(fps[f"LED_K{ch}"])
        add_text(board, f"K{ch}", (bl[0] + bl[2]) / 2, bl[3] + 0.8, 0.75)

    # Pi Zero: soket altta, Pi kartın altına takılır
    add_text(board, "J1: Pi Zero 2 W ALTA TAKILIR", PI_X0 + 7, PI_Y0 + 1.4, 1.0,
             justify="left")
    add_text(board, "Pi Zero 2 W (40 pin, pin 1 = kare ped)",
             PI_X0 + PI_W / 2, PI_Y0 + PI_H / 2, 1.5, layer=pcbnew.B_SilkS)
    add_text(board, "EV40 Y15 - 24-230V: Pi vidalari NAYLON M2.5",
             PI_X0 + PI_W / 2, PI_Y0 + PI_H / 2 + 3.0, 1.2, layer=pcbnew.B_SilkS)
    for (x1, y1), (x2, y2) in (((0, 0), (PI_W, 0)), ((PI_W, 0), (PI_W, PI_H)),
                               ((PI_W, PI_H), (0, PI_H)), ((0, PI_H), (0, 0))):
        sh = pcbnew.PCB_SHAPE(board)
        sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
        sh.SetLayer(pcbnew.B_SilkS)
        sh.SetWidth(MM(0.15))
        sh.SetStart(v(PI_X0 + x1, PI_Y0 + y1))
        sh.SetEnd(v(PI_X0 + x2, PI_Y0 + y2))
        board.Add(sh)


def attach_pi_model(fp):
    """J1'e Pi Zero 2 W modelini ekler (pi_model.py üretir). Görüntü .wrl,
    STEP/GLB dışa aktarımı `--subst-models` ile aynı adlı .step'i kullanır."""
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = "${KIPRJMOD}/3d/pi_zero2w.wrl"
    fp.Models().push_back(m)


def add_isolation_barrier(board):
    """Yalıtım şeridi: iz/via yasak bölge (Freerouting da görür) + serigrafi.
    Bariyeri aşan parçalarda (PS1, U3, U9) şerit, iki taraftaki pedlerin
    arasına daralır: pedler şeridin dışında kalır, gövde altından iz geçmez."""
    mid = (ISO_X1 + BAR_X2) / 2
    bridges = []
    for ref in BARRIER_PARTS:
        fp = board.FindFootprintByReference(ref)
        iso_right = pi_left = None
        y1 = y2 = None
        for pad in fp.Pads():
            bb = pad.GetBoundingBox()
            l, r = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetRight())
            t, btm = pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetBottom())
            y1 = t if y1 is None else min(y1, t)
            y2 = btm if y2 is None else max(y2, btm)
            if (l + r) / 2 < mid:
                iso_right = r if iso_right is None else max(iso_right, r)
            else:
                pi_left = l if pi_left is None else min(pi_left, l)
        gap = (iso_right + 0.25, pi_left - 0.25)
        assert gap[1] - gap[0] >= ISO_CLEARANCE_MM - 0.5 - 1e-6, f"{ref}: bariyer aralığı dar {gap}"
        assert iso_right < BAR_X2 and pi_left > ISO_X1, f"{ref}: pedler bariyeri yanlış tarafta"
        bridges.append((y1 - 0.2, y2 + 0.2, gap))
    bridges.sort()
    strips, y = [], 0.0
    for y1, y2, (gx1, gx2) in bridges:
        if y1 > y:
            strips.append((ISO_X1, y, BAR_X2, y1))
        strips.append((gx1, y1, gx2, y2))
        y = y2
    strips.append((ISO_X1, y, BAR_X2, ISO_Y1))
    strips.append((0.0, ISO_Y1, BAR_X2, BAR_Y2))       # yatay şerit
    for x1, y1, x2, y2 in strips:
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetLayerSet(pcbnew.LSET.AllCuMask())
        o = z.Outline()
        o.NewOutline()
        for x, y in ((x1, y1), (x2, y1), (x2, y2), (x1, y2)):
            o.Append(MM(x), MM(y))
        board.Add(z)
    mid_x, mid_y = (ISO_X1 + BAR_X2) / 2, (ISO_Y1 + BAR_Y2) / 2
    for (x1, y1), (x2, y2) in (((mid_x, 1.0), (mid_x, mid_y)), ((1.0, mid_y), (mid_x, mid_y))):
        n = int(math.hypot(x2 - x1, y2 - y1) // 2)
        for k in range(n):
            if k % 2:
                continue
            t0, t1 = k / n, (k + 1) / n
            sh = pcbnew.PCB_SHAPE(board)
            sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
            sh.SetLayer(pcbnew.F_SilkS)
            sh.SetWidth(MM(0.2))
            sh.SetStart(v(x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0))
            sh.SetEnd(v(x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1))
            board.Add(sh)
    # bariyer şeridinin içinde (bakır yok), kesikli çizginin üstünde
    add_text(board, "YALITIMLI SÜRÜCÜ TARAFI (SG)  /  Pi TARAFI aşağıda", 22, ISO_Y1 + 0.9, 1.0)


# ---------------------------------------------------------------- ana akış
def main():
    write_project()
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)   # kompakt kart: 4 katman (iç katmanlar GND/SG dökümü + iz)

    # kart kenarı
    corners = [(0, 0), (W, 0), (W, H), (0, H)]
    for (x1, y1), (x2, y2) in zip(corners, corners[1:] + corners[:1]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(v(x1, y1))
        s.SetEnd(v(x2, y2))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.1))
        board.Add(s)

    # netler
    nets = {}
    for name in sorted(nl.nets()):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni

    fps = {}
    for ref, (value, package, pins) in nl.PARTS.items():
        lib, name, pinmap = footprint_for(package)
        libdir = str(HERE / "ev40.pretty") if lib == "@ev40" else os.path.join(FPDIR, lib + ".pretty")
        fp = pcbnew.FootprintLoad(libdir, name)
        if fp is None:
            raise RuntimeError(f"footprint yok: {lib}:{name}")
        fp.SetReference(ref)
        fp.SetValue(value[:40])
        fp.SetFPIDAsString(f"{lib.lstrip('@')}:{name}")
        board.Add(fp)
        pads_by_num = {}
        for p in fp.Pads():
            pads_by_num.setdefault(p.GetNumber(), []).append(p)
        for pin, net in pins.items():
            num = pinmap.get(str(pin), str(pin))
            if num not in pads_by_num:
                raise RuntimeError(f"{ref}: pin {pin} -> pad {num} footprint'te yok")
            for p in pads_by_num[num]:
                p.SetNet(nets[net])
        fp.Reference().SetTextSize(v(0.8, 0.8))
        fp.Reference().SetTextThickness(MM(0.12))
        if ref.startswith(("R_", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9",
                           "C_", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9",
                           "D_", "D1", "D2", "D3", "D4", "D5", "D6", "FB", "Q_", "Y1", "RV_DO",
                           "BR_IN", "R_CS", "LED1", "LED2", "LED3", "LED_IN", "LED_DO", "LED_K")):
            fp.Reference().SetVisible(False)
        for g in list(fp.GraphicalItems()):
            if hasattr(g, "GetText") and g.GetText() == "REF**":
                fp.Remove(g)
        fps[ref] = fp

    # montaj delikleri: köşeler (M3) + Pi Zero (M2.5)
    def add_hole_keepout(hx, hy, radius_mm, block_tracks=True):
        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetDoNotAllowTracks(block_tracks)
        z.SetDoNotAllowVias(block_tracks)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
        z.SetLayerSet(pcbnew.LSET.AllCuMask())
        o = z.Outline()
        o.NewOutline()
        for k in range(12):
            ang = 2 * math.pi * k / 12
            o.Append(MM(hx + radius_mm * math.cos(ang)), MM(hy + radius_mm * math.sin(ang)))
        board.Add(z)

    holes = [(4, 4), (W - 4, 4), (4, H - 4), (W - 4, H - 4)]
    for i, (x, y) in enumerate(holes, 1):
        fp = pcbnew.FootprintLoad(os.path.join(FPDIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        fp.SetReference(f"H{i}")
        board.Add(fp)
        place_at(fp, f"H{i}", x, y)
        placed_pads.append((f"H{i}", (x - 3.0, y - 3.0, x + 3.0, y + 3.0), False))   # M3 vida başı
        # H1 SG yalıtımlı bölgede: vida başı / rondela için >= 2,9 mm delik-bakır mesafesi
        add_hole_keepout(x, y, 4.5 if i == 1 else 3.5)
    for i, (dx, dy) in enumerate([(3.5, 3.5), (61.5, 3.5), (3.5, 26.5), (61.5, 26.5)], 5):
        fp = pcbnew.FootprintLoad(os.path.join(FPDIR, "MountingHole.pretty"), "MountingHole_2.7mm_M2.5")
        fp.SetReference(f"H{i}")
        board.Add(fp)
        place_at(fp, f"H{i}", PI_X0 + dx, PI_Y0 + dy)
        # Pi tutturma: NAYLON M2.5 vida + aralık parçası (zorunlu, şebeke yalıtımı); delik kenarı + pay
        hx, hy = PI_X0 + dx, PI_Y0 + dy
        placed_pads.append((f"H{i}", (hx - 2.0, hy - 2.0, hx + 2.0, hy + 2.0), False))
        add_hole_keepout(hx, hy, 2.2, block_tracks=False)

    place_pi_socket(fps["J1"])

    # ---- kenar klemensleri
    # üst: yalıtımlı J11/J17 (solda), röle klemensleri (5,08 mm, 230 V)
    place_edge_terminal(fps["J11"], "J11", "top", 20)
    place_edge_terminal(fps["J17"], "J17", "left", 28)
    place_edge_terminal(fps["J20"], "J20", "top", 60.1)
    for ch, _g, _n, term in nl.OUTPUTS:
        place_edge_terminal(fps[term], term, "top", RELAY_XS[ch])
    # sağ: 24 V girişi + PWM + CAN-Bus + Hall/0-10V
    place_edge_terminal(fps["J25"], "J25", "right", 15)
    place_edge_terminal(fps["J10"], "J10", "right", 30)
    place_edge_terminal(fps["J26"], "J26", "bottom", 209)
    place_edge_terminal(fps["J22"], "J22", "right", 50)
    place_edge_terminal(fps["J23"], "J23", "right", 72.5)
    place_edge_terminal(fps["J24"], "J24", "right", 90.5)
    # sol: sürücü komut kontakları; alt: durum girişleri, kumanda girişleri, sensörler
    place_edge_terminal(fps["J15"], "J15", "left", 69.8)
    place_edge_terminal(fps["J16"], "J16", "bottom", 25)
    place_edge_terminal(fps["J2"], "J2", "bottom", 54.5)
    place_edge_terminal(fps["J3"], "J3", "bottom", 79.5)
    place_edge_terminal(fps["J21"], "J21", "bottom", 104.5)
    place_edge_terminal(fps["J14"], "J14", "bottom", 126.0)
    place_edge_terminal(fps["J18"], "J18", "bottom", 144.0)
    place_edge_terminal(fps["J13"], "J13", "bottom", 163.0)
    place_edge_terminal(fps["J12"], "J12", "bottom", 180.0)
    # Y20-B prioritise low-side shunt taps and driver bypass capacitors.
    for ref, x, y, rot in (
        ("U18", 180, 53, 0), ("C27", 186, 53.65, 90), ("C28", 189, 53.65, 90),
        ("Q_PWM1", 200, 39, 0), ("Q_PWM2", 200, 61, 0),
        ("R_IS1", 192, 45, 180), ("R_IS2", 192, 67, 180),
        ("R_SEN1", 195, 48.6, 180), ("R_SEN2", 195, 70.6, 180),
        ("U_IS1", 189, 49.5, 0), ("U_IS2", 189, 71.5, 0),
        ("C_IS1", 185, 48, 90), ("C_IS2", 185, 70, 90),
    ):
        place_near(fps[ref], ref, x, y, rots=(rot,))


    # ---- yalıtım bariyerini aşan parçalar (Pi tarafı sağda)
    # PS1: pin sırası yatay, giriş (1, 2) sağda Pi tarafında, çıkış (4, 6)
    # solda; şerit 2 ile 4 arasındaki 5,08 mm boşluktan geçer.
    fps["PS1"].SetOrientationDegrees(180)
    fps["PS1"].SetPosition(v(0, 0))
    p2, p4 = pad_xy(fps["PS1"], "2"), pad_xy(fps["PS1"], "4")
    dx = (ISO_X1 + BAR_X2) / 2 - (p2[0] + p4[0]) / 2
    fps["PS1"].SetPosition(v(dx, 20 - p2[1]))
    commit(fps["PS1"], "PS1")
    # 180°: 1. taraf (Pi, pin 1-8 / 1-4) sağda, 2. taraf (SG) solda, şeridin iki yanında
    for ref, y, rot in (("U3", 31, 180), ("U9", 42, 180)):
        fp = fps[ref]
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(v((ISO_X1 + BAR_X2) / 2, y))
        commit(fp, ref)

    # ---- röleler (klemensin altında, boyuna) ve sürücü
    for ch, *_r in nl.OUTPUTS:
        # kontak pedleri (11/12/14) klemens tarafında (üstte), bobin altta: 230 V üst şeritte kalır
        place_near(fps[f"K{ch}"], f"K{ch}", RELAY_XS[ch] - 2.0, 32, rots=(relay_rot(fps[f"K{ch}"]),))
    for i, (ch, *_r) in enumerate(nl.OUTPUTS):
        kx = pcbnew.ToMM(fps[f"K{ch}"].GetPosition().x)
        if ch in (1, 2, 3):
            place_near(fps[f"RV{ch}"], f"RV{ch}", kx + 7.35, 22.0, rots=(90,))
        else:
            place_near(fps[f"RV{ch}"], f"RV{ch}", kx + 7.8 if i < 5 else kx - 7.8, 22.0, rots=(0,))
        place_near(fps[f"LED_K{ch}"], f"LED_K{ch}", kx - 5.5, 47.5, rots=(0,))
        place_near(fps[f"R_LK{ch}"], f"R_LK{ch}", kx - 5.5, 44.5, rots=(0,))
    place_near(fps["F5"], "F5", 64.5, 22.0, rots=(90, 0))
    # Durum LED çubuğu (5V, OK, HATA) tek yatay çizgide
    place_near(fps["LED1"], "LED1", 86.5, 40.5, rots=(0,))
    place_near(fps["LED2"], "LED2", 90.0, 40.5, rots=(0,))
    place_near(fps["LED3"], "LED3", 93.5, 40.5, rots=(0,))
    placed.append(("STATUS_LED_etiket", (84.5, 37.5, 95.5, 39.6)))
    # kumanda girişi optoları: Pi altında, J2/J3 üstünde 6 özdeş sütun (24-230V AC/DC evrensel)
    for ch, *_r in nl.INPUTS:
        place_near(fps[f"U_IN{ch}"], f"U_IN{ch}", IN_X0 + (ch - 1) * IN_DX, 64.5,
                   rots=(opto_rot(fps[f"U_IN{ch}"]),))
    # evrensel giriş sabit akım + köprü + LED: şebeke tarafı, 6 özdeş sütun
    for ch, *_r in nl.INPUTS:
        x = IN_X0 + (ch - 1) * IN_DX
        place_near(fps[f"Q_IN{ch}"], f"Q_IN{ch}", x, 73.6, rots=(90,))
        place_near(fps[f"R_CS{ch}"], f"R_CS{ch}", x, 77.8, rots=(0,))
        place_near(fps[f"BR_IN{ch}"], f"BR_IN{ch}", x, 83.4, rots=(90,))
        place_near(fps[f"LED_IN{ch}"], f"LED_IN{ch}", x, 88.8, rots=(0,))
    for ch, *_r in nl.INPUTS:
        x = IN_X0 + (ch - 1) * IN_DX
        place_near(fps[f"R_PD{ch}"], f"R_PD{ch}", x - 1.5, 50.5, rots=(90,))
        place_near(fps[f"C_IN{ch}"], f"C_IN{ch}", x + 1.5, 50.5, rots=(90,))
    place_near(fps["U2"], "U2", 109, 50, rots=(0, 90))

    place_near(fps["BT1"], "BT1", 132, 54, rots=(0, 90))   # THT: Pi alanının dışında
    # ---- güç bölümü (sağ orta, J10 yanında)
    place_near(fps["F1"], "F1", 163, 53, rots=(0, 90))
    # buck döngüsü kısa: U1 -> D3 -> L1 -> C3 bir arada (önce yerleşir)
    for ref, (x, y) in {"U1": (155, 72), "D3": (147, 82), "L1": (140, 74), "C3": (129, 78),
                        "C4": (130, 70), "D1": (154, 52), "D2": (146, 52), "C1": (170, 62),
                        "C2": (163, 58), "R1": (128, 64)}.items():
        place_near(fps[ref], ref, x, y)

    # ---- büyük parçalar
    place_near(fps["U6"], "U6", 106, 58, rots=(90, 0))           # RTC: Pi altında (SMD)
    # kristal: U6'nın gerçek yerine göre, OSCI/OSCO (pin 1-2) dibinde (iz < 5 mm)
    _o1, _o2 = pad_xy(fps["U6"], "1"), pad_xy(fps["U6"], "2")
    place_near(fps["Y1"], "Y1", (_o1[0] + _o2[0]) / 2, (_o1[1] + _o2[1]) / 2, rots=(0, 90))
    place_near(fps["U5"], "U5", 151, 82)           # ADC: J12/J13 yakını
    place_near(fps["U4"], "U4", 56, 32)            # RS-485 yön: U3 yanında
    place_near(fps["SW_CFG"], "SW_CFG", 122, 87, rots=(0,))
    _b_cfg = bbox(fps["SW_CFG"])
    placed.append(("SW_CFG_etiket", (_b_cfg[2], _b_cfg[1] - 0.3, _b_cfg[2] + 4.8, _b_cfg[3] + 0.3)))
    place_near(fps["SW1"], "SW1", 118, 70)
    _b_sw1 = bbox(fps["SW1"])
    placed.append(("SW1_etiket", (_b_sw1[0] - 1.0, _b_sw1[1] - 2.2, _b_sw1[2] + 1.0, _b_sw1[1])))
    place_near(fps["J19"], "J19", 136, 90, rots=(90, 0))
    _b_j19 = bbox(fps["J19"])
    placed.append(("J19_etiket", (_b_j19[0] - 0.5, _b_j19[1] - 2.4, _b_j19[2] + 0.5, _b_j19[3] + 2.2)))
    place_near(fps["BZ1"], "BZ1", 46, 56)
    place_near(fps["SW_DRV"], "SW_DRV", 10, 17, rots=(0,))
    _b_drv = bbox(fps["SW_DRV"])
    placed.append(("SW_DRV_etiket", (_b_drv[2], _b_drv[1] - 0.3, _b_drv[2] + 4.4, _b_drv[3] + 0.3)))
    place_near(fps["U_EN"], "U_EN", 174, 24, rots=(0, 90))   # enkoder/debimetre A
    place_near(fps["U_EN2"], "U_EN2", 174, 33, rots=(0, 90)) # enkoder/debimetre B
    # Y18/Y19: CAN-Bus (U15, Y2, U16) + 2x Oransal PWM (F6, U14, Q_PWM1/2, D_PWM1/2)
    for ref, x, y in (("F7", 209, 26), ("D_TV1", 210, 35), ("D_TV2", 210, 66)):
        place_near(fps[ref], ref, x, y, rots=(0, 90))
    place_near(fps["F6"], "F6", 210, 12, rots=(0, 90))
    place_near(fps["U15"], "U15", 172, 85, rots=(0, 90))
    place_near(fps["Y2"], "Y2", 172, 95, rots=(0, 90))
    place_near(fps["U16"], "U16", 163, 76, rots=(0, 90))
    place_near(fps["R_CAN"], "R_CAN", 163, 83, rots=(0, 90))
    place_near(fps["D_CAN"], "D_CAN", 163, 88, rots=(0, 90))
    place_near(fps["U14"], "U14", 171, 71, rots=(0, 90))
    place_near(fps["D_PWM1"], "D_PWM1", 210, 44, rots=(0, 90))
    place_near(fps["D_PWM2"], "D_PWM2", 210, 57, rots=(0, 90))
    # Y19: 16-bit ADC (U17) + 2x INA180A1 akım sensörü (U_IS1/2)
    place_near(fps["U17"], "U17", 162, 94, rots=(0, 90))
    # yalıtımlı taraf
    for ref, (x, y) in {"U7": (34, 20), "U8": (30, 38), "U11": (24, 26), "U10": (34, 30),
                        "U12": (14, 34)}.items():
        place_near(fps[ref], ref, x, y)

    # ---- opto girişler ve kuru kontak çıkışlar (4 özdeş satır + 3 özdeş giriş, U13'ten ÖNCE)
    for b_ in range(1, 5):
        y = 56.0 + (b_ - 1) * 6.5
        place_near(fps[f"K_DO{b_}"], f"K_DO{b_}", 18.5, y, rots=(0,))
        place_near(fps[f"RV_DO{b_}"], f"RV_DO{b_}", 26.5, y, rots=(0,))
        place_near(fps[f"LED_DO{b_}"], f"LED_DO{b_}", 32.0, y, rots=(90,))
    for b_ in range(1, 4):
        x = 18.0 + (b_ - 1) * 9.5
        place_near(fps[f"U_DI{b_}"], f"U_DI{b_}", x, 82.0, rots=(90,))
        place_near(fps[f"R_DI{b_}"], f"R_DI{b_}", x, 91.5, rots=(0,))
    place_near(fps["U13"], "U13", 42.0, 66.5)      # G/Ç genişletici

    # ---- küçük parçalar: bağlı oldukları ana parçanın yanına
    anchors = {}
    for i, (ch, *_r) in enumerate(nl.OUTPUTS):
        x = RELAY_X0 + i * RELAY_DX
        anchors[f"R_GD{ch}"] = (102 + i * 2.2, 57)   # ULN2003 altında, röle pinlerinden uzak
    anchors.update({
        "C5": (115, 46), "R2": (93, 50), "R3": (105, 46), "R4": (123, 76),
        "F2": (161, 80), "C8": (145, 84), "C9": (147, 86), "FB1": (155, 86),
        "R10": (137, 84), "R11": (139, 82), "D5": (135, 80), "C10": (79, 56),
        # RS-485 (Pi tarafı: U4, R5, R6, C6; yalıtımlı: R7-R9, D4, C7)
        "R5": (58, 28), "R6": (58, 36), "C6": (57, 24),
        "R7": (6, 26), "R8": (10, 26), "R9": (8, 30), "D4": (18, 18), "C7": (38, 26),
        # yalıtımlı besleme, I2C, DAC/ADC
        "C11": (58, 18), "C12": (38, 16), "R12": (30, 16), "C13": (28, 22), "R13": (34, 42),
        "C14": (38, 42), "C15": (58, 42), "C16": (40, 36), "R14": (26, 42), "R15": (22, 42),
        "C17": (30, 34), "C18": (20, 22), "R16": (20, 30), "R17": (24, 32), "R18": (16, 22),
        "D6": (10, 20), "C19": (10, 40),
        "R_A1H": (4, 34), "R_A1L": (8, 36), "C_A1": (6, 40),
        "R_A2H": (4, 30), "R_A2L": (16, 40), "C_A2": (4, 42),
        "R_A3H": (20, 36), "R_A3L": (22, 38), "C_A3": (18, 38),
        "D_A1": (12, 20), "D_A2": (26, 18),
        "C20": (44, 60), "R19": (48, 62),
        "R_BZ": (44, 68), "Q_BZ": (46, 68), "D_BZ": (48, 66),
        "R_WT": (122, 82),
        "F3": (48, 80), "R_B1": (6, 22), "R_B2": (6, 18),
        # kuyu enkoderi (J14 4-5): U_EN optosu J14 üstünde
        # (kartta tek boş cep: sağ kenar, J10 altı)
        "R_EN": (180, 39), "D_EN": (177, 39), "F4": (136, 82),
        "R_EP": (177, 34), "C_EN": (177, 31),
        "R_EN2": (188, 39), "D_EN2": (185, 39),
        "R_EP2": (191, 34), "C_EN2": (191, 31),
        "C21": (171, 52),
        "R_PG1": (189, 39), "R_PDM1": (189, 42), "R_LPWM1": (200, 33), "LED_PWM1": (204, 33),
        "R_PG2": (189, 60), "R_PDM2": (189, 63), "R_LPWM2": (199, 71), "LED_PWM2": (203, 71),
        "C22": (171, 91), "C23": (171, 95), "C24": (179, 82), "C25": (158, 72),
        "R_SEN1": (188, 48), "R_SEN2": (188, 70), "C27": (183, 50), "C28": (179, 50), "R_OE": (177, 71),
        "R_IS1": (189, 45), "C_IS1": (180, 45),
        "R_IS2": (189, 67), "C_IS2": (180, 67),
        "D_HALL": (181, 37), "R_HH": (178, 37), "R_HL": (178, 40), "C_HALL": (184, 37),
        "R_VMH": (181, 21), "R_VML": (181, 24), "C_VM": (126, 46),
        "C26": (126, 50),
    })
    for b_ in range(1, 5):
        y = 56.0 + (b_ - 1) * 6.8
        anchors.update({f"R_DO{b_}": (28, y), f"R_LD{b_}": (30, y + 2)})
    for b_ in range(1, 4):
        x = 20 + (b_ - 1) * 10
        anchors.update({f"R_DP{b_}": (x + 4, 80), f"C_DI{b_}": (x + 4, 83)})
    for n in (1, 2):
        x = 165 - (n - 1) * 14
        for r, dy in (("R_SH{}", 76), ("D_P{}", 78), ("R_F{}", 80), ("C_F{}", 82), ("D_CL{}", 84)):
            anchors[r.format(n)] = (x + (2 if "F" in r else 0), dy)
    for ref, fp in fps.items():
        if any(ref == r for r, _b in placed):
            continue
        if ref not in anchors:
            raise RuntimeError(f"{ref} için yer tanımı yok")
        place_near(fp, ref, *anchors[ref])

    # ---- SMD dizgi fiducials (F.Cu, 3 köşe)
    for idx, (fx, fy) in enumerate(((31, 93), (120, 96), (166, 45)), 1):
        fid = pcbnew.FootprintLoad(os.path.join(FPDIR, "Fiducial.pretty"), "Fiducial_1mm_Mask2mm")
        fid.SetReference(f"FID{idx}")
        fid.SetValue("Fiducial")
        fid.Reference().SetVisible(False)
        fid.Value().SetVisible(False)
        board.Add(fid)
        place_near(fid, f"FID{idx}", fx, fy, rots=(0,))

    add_isolation_barrier(board)
    attach_pi_model(fps["J1"])
    label_terminals(board, fps)
    pcbnew.SaveBoard(str(OUT), board)
    print(f"kaydedildi: {OUT} ({len(fps)} parça + {len(holes) + 4} delik, {len(nets)} net)")


if __name__ == "__main__":
    main()