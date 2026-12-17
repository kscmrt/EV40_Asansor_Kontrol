"""JLCPCB montaj dosyaları: BOM (Comment, Designator, Footprint, LCSC Part #)
ve CPL (Designator, Mid X, Mid Y, Layer, Rotation), ayrıca insan için okunur
tam parça listesi.

- LCSC numaraları docs/arastirma/parcalar_lcsc.md (ve sonraki doğrulama)
  kaynaklıdır. Bulunamayanlar boş bırakılır: JLC BOM aracı onları
  "eşleşmedi" diye gösterir, siparişte elle seçilir (out/jlc/EKSIK_LCSC.txt).
- J1 (Pi başlığı, kartın ALT yüzü) ve DNP parçalar (varistörler) montaj
  dosyalarına girmez; J1 elle lehimlenir.
- CPL dönüşleri: KiCad ile JLC kütüphanesinin sıfır yönü bazı kılıflarda
  farklıdır; bilinen farklar ROT_FIX tablosunda. Sipariş ekranındaki
  yerleşim önizlemesinde her parçanın 1. pini mutlaka kontrol edilir.
"""
from __future__ import annotations

import csv
import pathlib
import re
import sys
from collections import defaultdict

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import netlist as nl  # noqa: E402

OUT = HERE / "out" / "jlc"
HAND_SOLDER = {"J1"}                       # alt yüz, elle
DNP_PREFIX = ()                             # Y11: RV1-6 varistörler BOM/CPL'e dahil
DNP_KEEP = ("RV_DO",)                      # RV_DO* = SMAJ33CA, takılır

# değer (netlist'teki metin) -> (LCSC, MPN, not)
LCSC: dict[str, tuple[str, str, str]] = {
    # --- güç
    "Sigorta T 2 A (5x20 yuva)": ("C3131", "BLX-A 5x20", "THT; sigorta ayrıca (5x20 T2A)"),
    "SS54 (ters kutup koruma)": ("C5204950", "SS54 (TWGMC)", "SMC"),
    "SS54 (serbest geçiş)": ("C5204950", "SS54 (TWGMC)", "SMC"),
    "SMBJ28A (LM2596HV ile SMBJ33A)": ("C113997", "SMBJ28A (MDD)", ""),
    "470 µF 50 V elektrolitik": ("C2916286", "ERJ1HM471G16C35T", "THT"),
    "1 µF 50 V X7R": ("C1848", "CL31B105KBHNNNE", "Basic"),
    "LM2596S-5.0 (veya LM2596HVS-5.0)": ("C347445", "LM2596HVS-5.0 (UMW)", "57V HV"),
    "33 µH ≥3 A güç bobini": ("C2452956", "CDRH127/LDNP-330MC", ""),
    "220 µF 16 V low-ESR": ("C165498", "NXA 25V 220M 8x11.5", "THT"),
    "10 µF 16 V X7R": ("C13585", "CL31A106KBHNNNE", "Basic"),
    "B2412S-2WR3 (24 V -> 12 V yalıtımlı 2 W)": ("C2992384", "B2412S-2WR3 (YLPTEC)", "THT SIP"),
    "AMS1117-5.0": ("C6187", "AMS1117-5.0", "Basic"),
    "LM4040AIM3-5.0 (%0,1)": ("C529567", "LM4040AIM3X-5.0/NOPB", ""),
    # --- giriş / çıkış
    "PC817": ("C66405", "PC817X2CSP9F", "SMD bükük bacak"),
    "1N4148 (ters gerilim/AC)": ("C81598", "1N4148W", "Basic"),
    "4.7 kΩ 0.5 W": ("C513572", "RC2010FK-074K7L", "24 V giriş"),
    "0 Ω köprü": ("C144433", "AC2010JK-070RL", "24 V giriş"),
    "47 kΩ 0.5 W (230 V AC giriş)": ("C421826", "201007F4702T4E", "0,75 W 200 V; iki adet seri"),
    "HF41F/5-ZS (ince röle, 6 A 250 VAC)": ("C91698", "HF41F/5-ZS", "THT, Finder 34.51 uyumlu"),
    "ULN2003A": ("C7512", "ULN2003ADR", "Basic"),
    "AQY212GS (photoMOS)": ("C719745", "AQY212GS (Panasonic)", "eş: C415471 AQY212GSX; ucuz klon C7435107 GAQY212GS"),
    # --- haberleşme, ölçüm
    "CA-IS3082WX (yalıtımlı RS-485)": ("C970942", "CA-IS3082WX", ""),
    "74LVC1G04": ("C7827", "SN74LVC1G04DBVR", ""),
    "SM712": ("C7420375", "SM712", "Preferred"),
    "ISO1540DR (yalıtımlı I2C)": ("C179739", "ISO1540DR", ""),
    "MCP4725A0T (12 bit DAC, 0x60)": ("C144198", "MCP4725A0T-E/CH", ""),
    "OPA2171AIDR (36 V, RRO çift op-amp)": ("C40904", "OPA2171AIDR", ""),
    "ADS1115IDGSR (16 bit ADC, 0x48)": ("C37593", "ADS1115IDGSR", ""),
    "ADS1115IDGSR (16 bit ADC, 0x49)": ("C37593", "ADS1115IDGSR", ""),
    "50 mΩ 0.5 W %1 (akım şöntü)": ("C25457", "RL1206FR-070R05L", "1206 50mΩ 1% 0.5W"),
    "INA180A1IDBVR (20 V/V akım sensörü)": ("C471091", "INA180A1IDBVR", "TI SOT-23-5 20V/V"),
    "3 pin takmalı klemens (Hall / 0-10V geri besleme)": ("C8406", "WJ15EDGRC-3.81-03P-14-00A", "THT 3,81 mm; fiş C8413 ayrıca"),
    "TCA9555PWR (G/Ç genişletici, 0x20)": ("C465732", "TCA9555PWR", ""),
    "MCP3202 (veya MCP3002)": ("C56997", "MCP3202-CI/SN", ""),
    "PCF8523T": ("C2651516", "PCF8523T/1,118", "NXP SO-8, VBAT + pile geçiş içinde"),
    "32.768 kHz kristal 12.5 pF": ("C97606", "SC-32S 32.768kHz 20PPM 12.5pF", "Seiko 3215"),
    "PTC 50 mA (sensör döngü beslemesi)": ("C2830235", "JK-nSMD005-60", ""),
    "150 Ω %0.1 25 ppm": ("C870430", "RT1206BRD07150RL", "stok kontrol"),
    "SMAJ5.0A": ("C19077523", "SMAJ5.0A", "Preferred"),
    "BAT54S": ("C8592", "BAT54S", ""),
    "Ferrit boncuk 600 Ω": ("C1017", "GZ2012D601TF", "Basic"),
    "CR1220 pil yuvası": ("C238097", "Keystone 3000", "THT"),
    # --- pasifler (Basic)
    "100 nF": ("C49678", "CC0805KRX7R9BB104", "Basic"),
    "100 nF C0G/X7R": ("C49678", "CC0805KRX7R9BB104", "Basic"),
    "4.7 µF 10 V": ("C1779", "CL21A475KAQNNNE", "Basic"),
    "10 µF": ("C15850", "CL21A106KAYNNNE", "Basic"),
    "2.2 kΩ": ("C17520", "0805W8F2201T5E", "Basic"),
    "10 kΩ": ("C17414", "0805W8F1002T5E", "Basic"),
    "10 kΩ (açılışta röle kapalı)": ("C17414", "0805W8F1002T5E", "Basic"),
    "10 kΩ (TX boşta 1)": ("C17414", "0805W8F1002T5E", "Basic"),
    "10 kΩ (INT pull-up)": ("C17414", "0805W8F1002T5E", "Basic"),
    "1 kΩ": ("C17513", "0805W8F1001T5E", "Basic"),
    "470 Ω": ("C17710", "0805W8F4700T5E", "Basic"),
    "680 Ω (bias A)": ("C17798", "0805W8F6800T5E", "Basic"),
    "680 Ω (bias B)": ("C17798", "0805W8F6800T5E", "Basic"),
    "100 Ω": ("C17408", "0805W8F1000T5E", "Basic"),
    "100 Ω (çıkış koruma)": ("C17408", "0805W8F1000T5E", "Basic"),
    "4.7 kΩ (1-Wire pull-up)": ("C17673", "0805W8F4701T5E", "Basic"),
    "4.7 kΩ": ("C17673", "0805W8F4701T5E", "Basic"),
    "3.3 kΩ 0.25 W": ("C26032", "1206W4F3301T5E", "1206 (C26033 = 5.1 kΩ, değil)"),
    "120 Ω 0.5 W (sonlandırma)": ("C17909", "120 Ω 1206 1 % (UNI-ROYAL)", "Basic 0,25 W yeterli (RS-485 ~0,03 W)"),
    "Yeşil LED (5 V var)": ("C2297", "KT-0805G", "Basic"),
    "Yeşil LED (OK)": ("C2297", "KT-0805G", "Basic"),
    "Sarı LED (giriş var)": ("C2296", "KT-0805Y", "Basic"),
    "Kırmızı LED (röle çekti)": ("C84256", "NCD0805R1", "Basic"),
    "Kırmızı LED (HATA)": ("C84256", "NCD0805R1", "Basic"),
    # --- konnektörler
    "2 pin takmalı klemens (24 VDC)": ("C3697", "WJ2EDGRC-5.08-02P-14-00A", "THT; fiş C71370 ayrıca"),
    "2 pin takmalı klemens (bobin besleme 24-230V)": ("C3697", "WJ2EDGRC-5.08-02P-14-00A", "THT 5,08 mm 15A/300V; fiş C71370 ayrıca"),
    "2 pin takmalı klemens (valf çıkışı)": ("C3697", "WJ2EDGRC-5.08-02P-14-00A", "THT 5,08 mm 15A/300V; fiş C71370 ayrıca"),
    "Sigorta T 5 A 250 V (TR5 yuva, bobin besleme)": ("C2935664", "TR5 5A 250V + yuva", "THT TR5 5,08 mm, 5A 250V gecikmeli"),
    "3 pin takmalı klemens (C/NO/NC)": ("C8377", "WJ2EDGRC-5.08-03P-14-00A", "THT; fiş C71371 ayrıca"),
    "3 pin takmalı klemens (RS-485 A/B/SG)": ("C8406", "WJ15EDGRC-3.81-03P-14-00A", "THT 3,81 mm; fiş C8413 (WJ15EDGK) ayrıca"),
    "3 pin takmalı klemens (+24 V / sinyal / GND)": ("C8406", "WJ15EDGRC-3.81-03P-14-00A", "THT 3,81 mm; fiş C8413 (WJ15EDGK) ayrıca"),
    "3 pin takmalı klemens (DS18B20 yağ sıcaklığı)": ("C8406", "WJ15EDGRC-3.81-03P-14-00A", "THT 3,81 mm; fiş C8413 (WJ15EDGK) ayrıca"),
    "3 pin takmalı klemens (kuyu enkoderi)": ("C8406", "WJ15EDGRC-3.81-03P-14-00A", "THT 3,81 mm; fiş C8413 (WJ15EDGK) ayrıca"),
    "4 pin takmalı klemens (enkoder / debimetre A-B)": ("C8407", "WJ15EDGRC-3.81-04P-14-00A", "THT 3,81 mm; fiş C8414 ayrıca"),
    "4 pin takmalı klemens (oransal PWM 24V)": ("C8381", "WJ2EDGRC-5.08-04P-14-00A", "THT 5,08 mm 15A; fiş C71372 ayrıca"),
    "3 pin takmalı klemens (CAN-Bus)": ("C8406", "WJ15EDGRC-3.81-03P-14-00A", "THT 3,81 mm; fiş C8413 ayrıca"),
    "PCA9685PW (16 kanal I2C PWM, 0x40)": ("C141414", "PCA9685PW,118", "NXP TSSOP-28"),
    "AOD4184A (40 V 50 A MOSFET)": ("C471913", "AOD4184A", "TO-252-2 40V 50A logic-level"),
    "SS54 (40 V 5 A Schottky SMB)": ("C2887676", "SS54", "SMB 40V 5A (DO-214AA)"),
    "MCP2515-I/SO (SPI CAN denetleyici)": ("C54549", "MCP2515-I/SO", "Microchip SOIC-18W"),
    "8 MHz kristal (CAN)": ("C115962", "X50328MSB2GI", "SMD 5032 8MHz 20pF"),
    "22 pF": ("C1804", "0805CG220J500NT", "Basic"),
    "TJA1051T/3 (CAN alıcı-verici)": ("C38695", "TJA1051T/3,118", "NXP SOIC-8 3.3V VIO"),
    "HCPL-0601 (hızlı opto, 10 Mbps)": ("C45303", "HCPL-0601-500E", "Broadcom, SOIC-8; 6N137 pin uyumlu"),
    "6 pin takmalı klemens (girişler)": ("C8435", "WJ2EDGRC-5.08-06P-14-00A", "THT; fiş C71374 ayrıca"),
    "4 pin takmalı klemens (girişler)": ("C8381", "WJ2EDGRC-5.08-04P-14-00A", "THT 5,08 mm; fiş C71372 ayrıca"),
    "DIP anahtar 5'li (1:120R 2-3:BIAS 4-5:mA)": ("C6331175", "2.54-5P TPGT", "SMD DIP 5P"),
    "DIP anahtar 2'li (1:AP 2:TEL)": ("C6331180", "2.54-2P TPGT", "SMD DIP 2P"),
    "ABS10 (1000 V köprü diyot)": ("C65028", "ABS10", "1000 V 1 A ABS köprü diyot"),
    "DN2540N8-G (400 V sabit akım)": ("C145573", "DN2540N8-G", "400 V depletion MOSFET SOT-89"),
    "Wi-Fi / Test butonu (6x6 SMD)": ("C2837531", "KH-6X6X5H-STM", "SMD 6x6mm"),
    "I2C OLED başlık (4 pin 2.54)": ("C2691448", "PZ254V-11-04P", "THT 1x4P 2.54mm"),
    "5 V aktif buzzer": ("C96493", "HNB09A05", "THT 9mm aktif buzzer"),
    "2N7002": ("C8545", "2N7002", "Basic"),
    "S07K275 varistör (DNP, AC yük)": ("C317764", "07D431K", "THT 275VAC"),
    "Raspberry Pi 2x20 dişi başlık": ("C132132", "DS1023-2*20SF11", "ALT yüz, elle lehim"),
    # --- 2026-12 doğrulama (jlcpcb.com/partdetail sayfaları, docs/arastirma/parcalar_lcsc.md ek B)
    "LTV-814S (AC girişli opto)": ("C125118", "LTV-814S-TA1", "Lite-On"),
    "22 µF 16 V tantal (3528-B, ESR gerekli)": ("C8020", "TAJB226K016RNJ", "ESR 2,3 Ω"),
    "SMAJ12A": ("C113957", "SMAJ12A (MDD)", ""),
    "SMAJ33CA (çift yönlü)": ("C115251", "SMAJ33CA (MDD)", ""),
    "PTC 200 mA (+24 V çıkış)": ("C69680", "nSMD020-30V", "200 mA / 30 V"),
    "Mavi LED (kontak kapalı)": ("C84259", "NCD0805B2", ""),
    "1.2 kΩ": ("C17379", "0805W8F1201T5E", "Basic"),
    "220 Ω": ("C17557", "0805W8F2200T5E", "Basic"),
    "100 kΩ %0.1": ("C478884", "PTFR0805B100KP9", "0,1 % 25 ppm"),
    "47 kΩ %0.1": ("C865515", "RT0805BRD0747KL", "0,1 % 25 ppm (YAGEO; C479101 stokta yok)"),
    "10 kΩ %0.1": ("C478887", "PTFR0805B10K0P9", "0,1 % 25 ppm"),
    "499 Ω %0.1 0.25 W": ("C351462", "PTFR1206B499RP9", "0,1 % 25 ppm"),
    "2.2 kΩ 0.5 W": ("C877306", "RC2010FK-072K2L", "750 mW"),
    "1 kΩ 0.25 W (min. yük 12 mA)": ("C4410", "1206W4F1001T5E", "Basic"),
    "1 µF": ("C28323", "CL21B105KBFNNNE", "50 V X7R"),
    "4.7 µF 50 V": ("C51205", "CL31B475KBHNNNE", "X7R"),
    "10 µF 25 V": ("C13585", "CL31A106KBHNNNE", "Basic, 50 V X5R"),
    "5 pin takmalı klemens (AO / SG / AI1 / AI2 / SG)": ("C8395", "WJ15EDGRC-3.81-05P-14-00A", "THT 3,81 mm; fiş C3804 (WJ15EDGK) ayrıca"),
    "8 pin takmalı klemens (sürücü komut kontakları)": ("C14235", "WJ15EDGRC-3.81-8P", "THT 3,81 mm; fiş C14234 (WJ15EDGK) ayrıca"),
    "8 pin takmalı klemens (sürücü durum girişleri)": ("C14235", "WJ15EDGRC-3.81-8P", "THT 3,81 mm; fiş C14234 (WJ15EDGK) ayrıca"),
}

# KiCad -> JLC sıfır yönü farkı (derece), kılıf adının başına göre.
ROT_FIX = [
    (r"^SOT-223", 180), (r"^SOT-23", 180), (r"^SOIC-", 270), (r"^SOP-", 270),
    (r"^TSSOP-", 270), (r"^MSOP-", 270), (r"^SMDIP-", 270), (r"^TO-263", 270),
]


def rot_fix(fp_name: str) -> int:
    for pat, deg in ROT_FIX:
        if re.match(pat, fp_name):
            return deg
    return 0


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    board = pcbnew.LoadBoard(str(HERE / "ev40_kart.kicad_pcb"))
    groups: dict[tuple, list[str]] = defaultdict(list)
    cpl, missing, full = [], defaultdict(list), []
    first_value: dict[tuple, str] = {}
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        if ref not in nl.PARTS:
            continue                                   # montaj delikleri vb.
        value, package, _ = nl.PARTS[ref]
        fp_name = str(fp.GetFPID().GetLibItemName())
        lcsc, mpn, note = LCSC.get(value, ("", "", ""))
        dnp = ref.startswith(DNP_PREFIX) and not ref.startswith(DNP_KEEP)
        side = "Bottom" if fp.IsFlipped() else "Top"
        status = "DNP" if dnp else ("elle" if ref in HAND_SOLDER else "montaj")
        full.append([ref, value, fp_name, lcsc, mpn, side, status, note])
        if dnp or ref in HAND_SOLDER:
            continue
        # JLC aynı LCSC numarasını tek satırda ister: değer farklı olsa da birleştir
        key = (fp_name, lcsc, "" if lcsc else value)
        groups[key].append(ref)
        first_value[key] = min(first_value.get(key, value), value, key=len)   # en sade ad
        if not lcsc:
            missing[value].append(ref)
        pos = fp.GetPosition()
        rot = (fp.GetOrientationDegrees() + rot_fix(fp_name)) % 360
        cpl.append([ref, f"{pcbnew.ToMM(pos.x):.3f}mm", f"{-pcbnew.ToMM(pos.y):.3f}mm", side, f"{rot:.1f}"])

    with open(OUT / "ev40_kart_BOM_JLC.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for key, refs in sorted(groups.items(), key=lambda g: sorted(g[1])[0]):
            fp_name, lcsc = key[0], key[1]
            w.writerow([first_value[key], ",".join(sorted(refs)), fp_name, lcsc])
    with open(OUT / "ev40_kart_CPL_JLC.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(cpl)
    with open(OUT / "ev40_kart_parca_listesi.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Referans", "Değer", "Footprint", "LCSC", "MPN", "Yüz", "Durum", "Not"])
        w.writerows(full)
    lines = [f"{v}: {', '.join(sorted(r))}" for v, r in sorted(missing.items())]
    (OUT / "EKSIK_LCSC.txt").write_text(
        "LCSC numarası atanmamış parçalar (JLC BOM ekranında elle seçin):\n" + "\n".join(lines) + "\n",
        encoding="utf-8")
    n_parts = sum(len(r) for r in groups.values())
    print(f"JLC: {len(groups)} BOM satırı, {n_parts} parça, {len(cpl)} CPL; "
          f"LCSC eksik {len(missing)} satır ({sum(len(r) for r in missing.values())} parça)")


if __name__ == "__main__":
    main()
