"""EV40 taşıyıcı kart (Pi HAT) -- bağlantı listesi (netlist), tek kaynak.

Her parça: referans -> (değer, kılıf, {pin: net}). Pin numaraları
datasheet'lerdeki numaralardır. check.py bu listeyi kontrol eder, draw.py
çizimleri ve tabloları buradan üretir. Bir bağlantıyı değiştirmek için
yalnızca bu dosyayı düzenleyin.

GPIO eşlemesi controller.yaml ile aynıdır (yazılım değişmeden çalışır).
"""
from __future__ import annotations

# ---- Raspberry Pi 40 pin konnektör: fiziksel pin -> BCM GPIO / güç
PI_HEADER = {
    1: "3V3", 2: "5V", 3: "GPIO2", 4: "5V", 5: "GPIO3", 6: "GND",
    7: "GPIO4", 8: "GPIO14", 9: "GND", 10: "GPIO15", 11: "GPIO17", 12: "GPIO18",
    13: "GPIO27", 14: "GND", 15: "GPIO22", 16: "GPIO23", 17: "3V3", 18: "GPIO24",
    19: "GPIO10", 20: "GND", 21: "GPIO9", 22: "GPIO25", 23: "GPIO11", 24: "GPIO8",
    25: "GND", 26: "GPIO7", 27: "ID_SD", 28: "ID_SC", 29: "GPIO5", 30: "GND",
    31: "GPIO6", 32: "GPIO12", 33: "GPIO13", 34: "GND", 35: "GPIO19", 36: "GPIO16",
    37: "GPIO26", 38: "GPIO20", 39: "GND", 40: "GPIO21",
}
# Kullanılmayan Pi pinleri (bağlantısız bırakılır).
PI_UNUSED = {"ID_SD", "ID_SC"}

# Opto girişler: kanal -> (GPIO, işlev, klemens, + pini, - pini)
INPUTS = [
    (1, "GPIO27", "Yukarı yavaş (A)", "J2", 1, 2),
    (2, "GPIO22", "Yukarı hızlı (B)", "J2", 3, 4),
    (3, "GPIO23", "Aşağı hızlı (C)", "J3", 1, 2),
    (4, "GPIO24", "Aşağı yavaş (D)", "J3", 3, 4),
    (5, "GPIO17", "Revizyon (I)", "J21", 1, 2),
    (6, "GPIO16", "Yedek giriş (G1)", "J21", 3, 4),
]

# Röle çıkışları: kanal -> (GPIO, işlev, klemens). ULN2003A INk = pin k,
# OUTk = pin 17-k.
OUTPUTS = [
    (1, "GPIO19", "Yukarı valf", "J4"),
    (2, "GPIO18", "Aşağı valf 1", "J5"),
    (3, "GPIO12", "Aşağı valf 2", "J6"),
    (4, "GPIO20", "Alarm 1", "J7"),
    (5, "GPIO21", "Alarm 2", "J8"),
    (6, "GPIO13", "Yedek çıkış", "J9"),
]

# Opto giriş seri direnci, sinyal gerilimine göre (LED akımı ~4-5 mA).
INPUT_R_BY_VOLTAGE = {
    "24 V DC/AC": "4.7 kΩ 0.5 W",
    "48 V DC/AC": "10 kΩ 0.5 W",
    "110 V DC/AC": "22 kΩ 1 W",
    "230 V AC": "2 × 47 kΩ 0.5 W seri (R_INnA + R_INnB)",
}

# Bu kartın kumanda giriş gerilimi. Arkel ARL-300 valf çıkışları (VA..VD)
# V11 valf beslemesini anahtarlar; sahada V11 = 220 V AC (kullanıcı ölçümü,
# 2026-12-14). 230 V AC'de iki 47 kΩ seri: ~2.4 mA, her direnç ~0.28 W ve
# ~165 V tepe (2010 kılıf: 0.75 W / 200 V sınırının içinde).
INPUT_VOLTAGE = "24-230 V AC/DC (evrensel sabit akım)"

PARTS: dict[str, tuple[str, str, dict]] = {}


def part(ref: str, value: str, package: str, pins: dict) -> None:
    assert ref not in PARTS, f"çift referans: {ref}"
    PARTS[ref] = (value, package, pins)


# ---------------------------------------------------------------- Pi
part("J1", "Raspberry Pi 2x20 dişi başlık", "PinSocket_2x20_P2.54mm",
     {p: n for p, n in PI_HEADER.items() if n not in PI_UNUSED})

# ---------------------------------------------------------------- 24 V giriş
part("J10", "2 pin takmalı klemens (24 VDC)", "2EDG 5.08mm 2P",
     {1: "VIN24_RAW", 2: "GND"})
part("F1", "Sigorta T 2 A (5x20 yuva)", "Fuseholder_5x20",
     {1: "VIN24_RAW", 2: "V24_F"})
part("D1", "SS54 (ters kutup koruma)", "D_SMC", {"A": "V24_F", "K": "V24"})
part("D2", "SMBJ28A (LM2596HV ile SMBJ33A)", "D_SMB", {"K": "V24", "A": "GND"})
part("C1", "470 µF 50 V elektrolitik", "CP_Radial_D10", {"+": "V24", "-": "GND"})
part("C2", "1 µF 50 V X7R", "C_1206", {1: "V24", 2: "GND"})

# ---------------------------------------------------------------- 5 V buck
part("U1", "LM2596S-5.0 (veya LM2596HVS-5.0)", "TO-263-5",
     {1: "V24", 2: "SW", 3: "GND", 4: "5V", 5: "GND"})
part("L1", "33 µH ≥3 A güç bobini", "L_12x12", {1: "SW", 2: "5V"})
part("D3", "SS54 (serbest geçiş)", "D_SMC", {"A": "GND", "K": "SW"})
part("C3", "220 µF 16 V low-ESR", "CP_Radial_D8", {"+": "5V", "-": "GND"})
part("C4", "10 µF 16 V X7R", "C_1206", {1: "5V", 2: "GND"})
part("R1", "2.2 kΩ", "R_0805", {1: "5V", 2: "LED_PWR"})
part("LED1", "Yeşil LED (5 V var)", "LED_0805", {"A": "LED_PWR", "K": "GND"})

# ---------------------------------------------------------------- opto girişler (24-230 V AC/DC evrensel sabit akım)
# Her kanal: ABS10 (1000 V köprü) -> DN2540N8-G (400 V depletion MOSFET) + 1 kΩ (~2.2 mA sabit akım) -> LED -> PC817.
for ch, gpio, _name, term, p_pos, p_neg in INPUTS:
    part(f"BR_IN{ch}", "ABS10 (1000 V köprü diyot)", "Bridge_ABS",
         {1: f"IN{ch}_HV", 2: f"IN{ch}_RTN", 3: f"IN{ch}-", 4: f"IN{ch}+"})
    part(f"Q_IN{ch}", "DN2540N8-G (400 V sabit akım)", "SOT-89-3",
         {1: f"IN{ch}_G", 2: f"IN{ch}_HV", 3: f"IN{ch}_S"})
    part(f"R_CS{ch}", "1 kΩ", "R_0805", {1: f"IN{ch}_S", 2: f"IN{ch}_G"})
    part(f"LED_IN{ch}", "Sarı LED (giriş var)", "LED_0805",
         {"A": f"IN{ch}_G", "K": f"IN{ch}_L"})
    part(f"U_IN{ch}", "PC817", "SMDIP-4",
         {1: f"IN{ch}_L", 2: f"IN{ch}_RTN", 3: gpio, 4: "3V3"})
    part(f"R_PD{ch}", "10 kΩ", "R_0805", {1: gpio, 2: "GND"})
    part(f"C_IN{ch}", "4.7 µF 10 V", "C_0805", {1: gpio, 2: "GND"})

for term in ("J2", "J3", "J21"):
    pins = {}
    for ch, _g, _n, t, p_pos, p_neg in INPUTS:
        if t == term:
            pins[p_pos] = f"IN{ch}+"
            pins[p_neg] = f"IN{ch}-"
    part(term, "4 pin takmalı klemens (girişler)", "2EDG 5.08mm 4P", pins)

# ---------------------------------------------------------------- röle çıkışlar
part("J20", "2 pin takmalı klemens (bobin besleme 24-230V)", "2EDG 5.08mm 2P",
     {1: "VALF_IN", 2: "VALF_RTN"})
part("F5", "Sigorta T 5 A 250 V (TR5 yuva, bobin besleme)", "Fuseholder_TR5",
     {1: "VALF_IN", 2: "VALF_COM"})
uln = {8: "GND", 9: "5V", 7: "GND"}  # IN7 kullanılmıyor -> GND, OUT7 (10) boş
for ch, gpio, _name, term in OUTPUTS:
    uln[ch] = gpio
    uln[17 - ch] = f"K{ch}_DRV"
    part(f"R_GD{ch}", "10 kΩ (açılışta röle kapalı)", "R_0805", {1: gpio, 2: "GND"})
    if ch in (1, 2, 3):
        part(f"K{ch}", "HF41F/5-ZS (ince röle, 6 A 250 VAC)", "Relay_Slim",
             {"COIL1": "5V", "COIL2": f"K{ch}_DRV",
              "COM": "VALF_COM", "NO": f"K{ch}_NO", "NC": f"K{ch}_NC"})
        part(f"RV{ch}", "S07K275 varistör (DNP, AC yük)", "RV_Disc_D7",
             {1: "VALF_COM", 2: f"K{ch}_NO"})
        part(term, "2 pin takmalı klemens (valf çıkışı)", "2EDG 5.08mm 2P",
             {1: f"K{ch}_NO", 2: "VALF_RTN"})
    else:
        part(f"K{ch}", "HF41F/5-ZS (ince röle, 6 A 250 VAC)", "Relay_Slim",
             {"COIL1": "5V", "COIL2": f"K{ch}_DRV",
              "COM": f"K{ch}_COM", "NO": f"K{ch}_NO", "NC": f"K{ch}_NC"})
        part(f"RV{ch}", "S07K275 varistör (DNP, AC yük)", "RV_Disc_D7",
             {1: f"K{ch}_COM", 2: f"K{ch}_NO"})
        part(term, "3 pin takmalı klemens (C/NO/NC)", "2EDG 5.08mm 3P",
             {1: f"K{ch}_COM", 2: f"K{ch}_NO", 3: f"K{ch}_NC"})
    part(f"R_LK{ch}", "1 kΩ", "R_0805", {1: "5V", 2: f"LK{ch}"})
    part(f"LED_K{ch}", "Kırmızı LED (röle çekti)", "LED_0805",
         {"A": f"LK{ch}", "K": f"K{ch}_DRV"})
part("U2", "ULN2003A", "SOIC-16 / DIP-16", uln)
part("C5", "100 nF", "C_0805", {1: "5V", 2: "GND"})

# ---------------------------------------------------------------- durum LED, jumper (U13 TCA9555 üzerinden)
part("R2", "470 Ω", "R_0805", {1: "LED_OK_P", 2: "LED_OK"})
part("LED2", "Yeşil LED (OK)", "LED_0805", {"A": "LED_OK", "K": "GND"})
part("R3", "470 Ω", "R_0805", {1: "LED_ERR_P", 2: "LED_ERR"})
part("LED3", "Kırmızı LED (HATA)", "LED_0805", {"A": "LED_ERR", "K": "GND"})
part("SW1", "Wi-Fi / Test butonu (6x6 SMD)", "SW_SPST_6x6", {1: "WIFI_AP_SW", 2: "GND"})
part("J19", "I2C OLED başlık (4 pin 2.54)", "PinHeader_1x04", {1: "GND", 2: "3V3", 3: "GPIO3", 4: "GPIO2"})
part("R4", "10 kΩ", "R_0805", {1: "WIFI_AP_SW", 2: "3V3"})

# ---------------------------------------------------------------- RS-485 (yalıtımlı)
# Sürücü tarafı (SG, V5I) Pi tarafından 2,5 kV yalıtımlıdır: farklı markaların
# RS-485 portlarının bir kısmı yalıtımsızdır; toprak farkı / sürücü gürültüsü
# Pi'ye ulaşmaz. Yön kontrolü öncekiyle aynı: DE = TX'in tersi (TX = 0 iken
# sürücü 0 basar, TX = 1 iken hat bias ile 1'de kalır); alıcı her zaman açık
# (yerel eko, controller.yaml local_echo: true).
# CA-IS3082WX (0,5 Mbps, 5 kVrms; ISO3082DW ile pin uyumlu ama o 200 kbps):
# 1 VDDA, 2/7/8 GNDA, 3 RO, 4 /RE, 5 DE, 6 DI, 9/10/15 GNDB, 12 A, 13 B, 16 VDDB.
part("U3", "CA-IS3082WX (yalıtımlı RS-485)", "SOIC-16W",
     {1: "3V3", 2: "GND", 3: "RS_RO", 4: "GND", 5: "RS_DE", 6: "GND", 7: "GND", 8: "GND",
      9: "SG", 10: "SG", 11: "SG", 12: "RS_A", 13: "RS_B", 14: "SG",   # 11, 14 = NC -> SG
      15: "SG", 16: "V5I"})
part("U4", "74LVC1G04", "SOT-23-5", {2: "GPIO14", 3: "GND", 4: "RS_DE", 5: "3V3"})
part("R5", "1 kΩ", "R_0805", {1: "RS_RO", 2: "GPIO15"})
part("R6", "10 kΩ (TX boşta 1)", "R_0805", {1: "GPIO14", 2: "3V3"})
# Bias + 120 Ω sonlandırma + AI1/AI2 4-20 mA seçimi: tek 5'li DIP anahtar (SW_DRV, SG tarafı).
part("R7", "680 Ω (bias A)", "R_0805", {1: "BIAS_A", 2: "V5I"})
part("R8", "680 Ω (bias B)", "R_0805", {1: "BIAS_B", 2: "SG"})
part("R9", "120 Ω 0.5 W (sonlandırma)", "R_1206", {1: "RS_A", 2: "RS_TERM"})
part("SW_DRV", "DIP anahtar 5'li (1:120R 2-3:BIAS 4-5:mA)", "SW_DIP_5P",
     {1: "RS_TERM", 10: "RS_B",
      2: "RS_A", 9: "BIAS_A",
      3: "RS_B", 8: "BIAS_B",
      4: "AI1_B", 7: "SG",
      5: "AI2_B", 6: "SG"})
part("D4", "SM712", "SOT-23", {1: "RS_A", 2: "RS_B", 3: "SG"})
part("C6", "100 nF", "C_0805", {1: "3V3", 2: "GND"})
part("C7", "100 nF", "C_0805", {1: "V5I", 2: "SG"})
part("J11", "3 pin takmalı klemens (RS-485 A/B/SG)", "2EDG 3.81mm 3P",
     {1: "RS_A", 2: "RS_B", 3: "SG"})

# ---------------------------------------------------------------- basınç (4-20 mA) + ADC
# Sensör: Element ELT-PT, 0-100 bar göreceli, 4-20 mA 2 telli, G 1/4" (10...36 VDC besleme).
# Yük sınırı (Us - 10 V) / 0.02 A = 24 V'ta 700 Ω; 150 Ω şönt + PTC rahat sığar.
part("F2", "PTC 50 mA (sensör döngü beslemesi)", "Fuse_1206", {1: "V24", 2: "V24_LOOP"})
for ch, sig, adc, term in ((0, "P1_SIG", "ADC_CH0", "J12"), (1, "P2_SIG", "ADC_CH1", "J13")):
    n = ch + 1
    part(f"R_SH{n}", "150 Ω %0.1 25 ppm", "R_1206", {1: sig, 2: "GND"})
    part(f"D_P{n}", "SMAJ5.0A", "D_SMA", {"K": sig, "A": "GND"})
    part(f"R_F{n}", "1 kΩ", "R_0805", {1: sig, 2: adc})
    part(f"C_F{n}", "100 nF C0G/X7R", "C_0805", {1: adc, 2: "GND"})
    part(f"D_CL{n}", "BAT54S", "SOT-23", {1: "GND", 2: "3V3", 3: adc})
    part(term, "3 pin takmalı klemens (+24 V / sinyal / GND)", "2EDG 3.81mm 3P",
         {1: "V24_LOOP", 2: sig, 3: "GND"})
part("U5", "MCP3202 (veya MCP3002)", "SOIC-8 / DIP-8",
     {1: "GPIO8", 2: "ADC_CH0", 3: "ADC_CH1", 4: "GND",
      5: "GPIO10", 6: "GPIO9", 7: "GPIO11", 8: "VREF33"})
part("FB1", "Ferrit boncuk 600 Ω", "L_0805", {1: "3V3", 2: "VREF33"})
part("C8", "10 µF", "C_0805", {1: "VREF33", 2: "GND"})
part("C9", "100 nF", "C_0805", {1: "VREF33", 2: "GND"})

# ---------------------------------------------------------------- DS18B20 + kuyu enkoderi
# Ayrı soketler: sensörün 3V3/DATA ucu enkoderin +24V ucunun yanında olmasın
# (kayan bir tel 24 V'u Pi'ye taşımasın). J14 sıcaklık, J18 enkoder.
part("J14", "3 pin takmalı klemens (DS18B20 yağ sıcaklığı)", "2EDG 3.81mm 3P",
     {1: "3V3", 2: "OW_BUS", 3: "GND"})
part("J18", "4 pin takmalı klemens (enkoder / debimetre A-B)", "2EDG 3.81mm 4P",
     {1: "V24_ENC", 2: "ENC_A", 3: "ENC_B", 4: "GND"})
# Kuyu enkoderi / A-B debimetre: 24 V HTL (push-pull) A (GPIO7) + B (GPIO5), HCPL-0601 (10 Mbps).
part("F4", "PTC 200 mA (+24 V çıkış)", "Fuse_1206", {1: "V24", 2: "V24_ENC"})
part("R_EN", "3.3 kΩ 0.25 W", "R_1206", {1: "ENC_A", 2: "ENC_LA"})
part("D_EN", "1N4148 (ters gerilim/AC)", "SOD-123", {"A": "GND", "K": "ENC_LA"})
part("U_EN", "HCPL-0601 (hızlı opto, 10 Mbps)", "SOIC-8",
     {2: "ENC_LA", 3: "GND", 5: "GND", 6: "GPIO7", 7: "5V", 8: "5V"})
part("R_EP", "4.7 kΩ", "R_0805", {1: "GPIO7", 2: "3V3"})
part("C_EN", "100 nF", "C_0805", {1: "5V", 2: "GND"})
part("R_EN2", "3.3 kΩ 0.25 W", "R_1206", {1: "ENC_B", 2: "ENC_LB"})
part("D_EN2", "1N4148 (ters gerilim/AC)", "SOD-123", {"A": "GND", "K": "ENC_LB"})
part("U_EN2", "HCPL-0601 (hızlı opto, 10 Mbps)", "SOIC-8",
     {2: "ENC_LB", 3: "GND", 5: "GND", 6: "GPIO5", 7: "5V", 8: "5V"})
part("R_EP2", "4.7 kΩ", "R_0805", {1: "GPIO5", 2: "3V3"})
part("C_EN2", "100 nF", "C_0805", {1: "5V", 2: "GND"})
part("R10", "100 Ω", "R_0805", {1: "OW_BUS", 2: "GPIO4"})
part("R11", "4.7 kΩ (1-Wire pull-up)", "R_0805", {1: "GPIO4", 2: "3V3"})
part("D5", "BAT54S", "SOT-23", {1: "GND", 2: "3V3", 3: "OW_BUS"})

# ---------------------------------------------------------------- RTC
# PCF8523T (NXP, SO-8): VBAT girişi ve otomatik pile geçiş içinde; DS3231'den
# ~8 kat ucuz. 32.768 kHz kristal (12,5 pF; yük kapasitesi çipte, dış C yok)
# pinlere çok yakın. Linux: dtoverlay=i2c-rtc,pcf8523 (adres 0x68).
# Pin 7 (INT1/CLKOUT, açık drenaj) kullanılmıyor.
part("U6", "PCF8523T", "SOIC-8",
     {1: "RTC_OSCI", 2: "RTC_OSCO", 3: "VBAT", 4: "GND", 5: "GPIO2", 6: "GPIO3", 8: "3V3"})
part("Y1", "32.768 kHz kristal 12.5 pF", "Xtal_3215", {1: "RTC_OSCI", 2: "RTC_OSCO"})
part("BT1", "CR1220 pil yuvası", "BatteryHolder_CR1220", {"+": "VBAT", "-": "GND"})
part("C10", "100 nF", "C_0805", {1: "3V3", 2: "GND"})

# ---------------------------------------------------------------- sürücü arayüzü (her marka)
# Modbus'u olmayan veya klemensle bağlanacak sürücüler için (yazılım:
# drives/terminal.py). Pi tarafı: TCA9555 G/Ç genişletici (I2C 0x20).
# Sürücü tarafı (yalıtımlı, SG): MCP4725 DAC + ADS1115 ADC, ISO1540 ile.
#
# Yalıtımlı besleme: 24 V -> B2412S-2WR3 -> V12I (op-amp) -> 5 V LDO -> V5I
# (RS-485, ISO1540 2. taraf, ADS1115); LM4040 5,000 V -> V5REF (DAC referansı).
# Mornsun B_S-2WR3 SIP: pin 1 Vin, 2 GND, 4 0V, 6 +Vo (3 ve 5 yok); 2-4 arası
# 5,08 mm: yalıtım şeridi buradan geçer. Min. yük %10 (17 mA): R12 + diğer yükler.
part("PS1", "B2412S-2WR3 (24 V -> 12 V yalıtımlı 2 W)", "DCDC_MORNSUN_2W",
     {1: "V24", 2: "GND", 4: "SG", 6: "V12I"})
part("C11", "4.7 µF 50 V", "C_1206", {1: "V24", 2: "GND"})
part("C12", "10 µF 25 V", "C_1206", {1: "V12I", 2: "SG"})
part("R12", "1 kΩ 0.25 W (min. yük 12 mA)", "R_1206", {1: "V12I", 2: "SG"})
part("U7", "AMS1117-5.0", "SOT-223", {1: "SG", 2: "V5I", 3: "V12I"})
part("C13", "22 µF 16 V tantal (3528-B, ESR gerekli)", "C_1210", {1: "V5I", 2: "SG"})
part("R13", "1.2 kΩ", "R_0805", {1: "V12I", 2: "V5REF"})
part("U8", "LM4040AIM3-5.0 (%0,1)", "SOT-23", {1: "V5REF", 2: "SG", 3: "SG"})  # pin 3 anoda (TI önerisi)
part("C14", "1 µF", "C_0805", {1: "V5REF", 2: "SG"})
part("U9", "ISO1540DR (yalıtımlı I2C)", "SOIC-8",
     {1: "3V3", 2: "GPIO2", 3: "GPIO3", 4: "GND", 5: "SG", 6: "SCL_I", 7: "SDA_I", 8: "V5I"})
part("C15", "100 nF", "C_0805", {1: "3V3", 2: "GND"})
part("C16", "100 nF", "C_0805", {1: "V5I", 2: "SG"})
part("R14", "4.7 kΩ", "R_0805", {1: "SDA_I", 2: "V5I"})
part("R15", "4.7 kΩ", "R_0805", {1: "SCL_I", 2: "V5I"})
# DAC: 0-5 V (V5REF) -> x2 -> 0-10 V
part("U10", "MCP4725A0T (12 bit DAC, 0x60)", "SOT-23-6",
     {1: "DAC_OUT", 2: "SG", 3: "V5REF", 4: "SDA_I", 5: "SCL_I", 6: "SG"})
part("C17", "100 nF", "C_0805", {1: "V5REF", 2: "SG"})
part("U11", "OPA2171AIDR (36 V, RRO çift op-amp)", "SOIC-8",
     {1: "AO_BUF", 2: "AO_FB", 3: "DAC_OUT", 4: "SG", 5: "SG", 6: "OPB_FB", 7: "OPB_FB", 8: "V12I"})
part("C18", "100 nF", "C_0805", {1: "V12I", 2: "SG"})
part("R16", "10 kΩ %0.1", "R_0805", {1: "AO_BUF", 2: "AO_FB"})
part("R17", "10 kΩ %0.1", "R_0805", {1: "AO_FB", 2: "SG"})
part("R18", "100 Ω (çıkış koruma)", "R_0805", {1: "AO_BUF", 2: "AO"})
part("D6", "SMAJ12A", "D_SMA", {"K": "AO", "A": "SG"})
# ADC: AI1/AI2 sürücünün analog çıkışları (0-10 V), AIN2 = AO geri okuma
part("U12", "ADS1115IDGSR (16 bit ADC, 0x48)", "MSOP-10",
     {1: "SG", 2: "SG", 3: "SG",   # 2 = ALERT/RDY açık-drenaj, kullanılmıyor
      4: "ADC_AI1", 5: "ADC_AI2", 6: "ADC_AO", 7: "SG",
      8: "V5I", 9: "SDA_I", 10: "SCL_I"})
part("C19", "100 nF", "C_0805", {1: "V5I", 2: "SG"})
for n, src, dst in ((1, "AI1", "ADC_AI1"), (2, "AI2", "ADC_AI2"), (3, "AO", "ADC_AO")):
    part(f"R_A{n}H", "100 kΩ %0.1", "R_0805", {1: src, 2: dst})
    part(f"R_A{n}L", "47 kΩ %0.1", "R_0805", {1: dst, 2: "SG"})
    part(f"C_A{n}", "100 nF", "C_0805", {1: dst, 2: "SG"})
for n, net in ((1, "AI1"), (2, "AI2")):
    part(f"D_A{n}", "SMAJ12A", "D_SMA", {"K": net, "A": "SG"})
    # 0-20 mA çıkışlı sürücüler (örn. Danfoss AO42) için yük direnci: SW_DRV 4-5 ON -> 20 mA = 10 V.
    part(f"R_B{n}", "499 Ω %0.1 0.25 W", "R_1206", {1: net, 2: f"AI{n}_B"})
part("J17", "5 pin takmalı klemens (AO / SG / AI1 / AI2 / SG)", "2EDG 3.81mm 5P",
     {1: "AO", 2: "SG", 3: "AI1", 4: "AI2", 5: "SG"})

# G/Ç genişletici (Pi tarafı, 3,3 V). P0.0-P0.3: photoMOS çıkışlar,
# P1.0-P1.2: sürücü durum girişleri, INT -> GPIO25.
tca = {24: "3V3", 12: "GND", 21: "GND", 2: "GND", 3: "GND", 22: "GPIO3", 23: "GPIO2", 1: "GPIO25"}
for b in range(4):
    tca[4 + b] = f"DO{b + 1}_G"
tca[8] = "BZ_CTRL"              # P04: 5 V aktif buzzer sürücüsü
tca[9] = "LED_OK_P"             # P05: OK yeşil LED
tca[10] = "LED_ERR_P"           # P06: HATA kırmızı LED
tca[11] = "GND"                 # P07: kullanılmıyor
for b in range(3):
    tca[13 + b] = f"DI{b + 1}_G"
tca[16] = "WIFI_TEL_SW"         # P1.3: 2'li Wi-Fi DIP anahtar 2 (Telefon Hotspot)
tca[17] = "WIFI_AP_SW"          # P1.4: 2'li Wi-Fi DIP anahtar 1 (AP) + SW1
for b in range(5, 8):
    tca[13 + b] = "GND"          # kullanılmayan girişler boşta kalmasın
part("U13", "TCA9555PWR (G/Ç genişletici, 0x20)", "TSSOP-24", tca)
part("C20", "100 nF", "C_0805", {1: "3V3", 2: "GND"})
part("R19", "10 kΩ (INT pull-up)", "R_0805", {1: "GPIO25", 2: "3V3"})

# Kuru kontak çıkışlar (photoMOS, 60 V 0,5 A AC/DC): NPN/PNP her girişe uyar.
for b in range(1, 5):
    part(f"R_DO{b}", "220 Ω", "R_0805", {1: f"DO{b}_G", 2: f"DO{b}_L"})
    part(f"K_DO{b}", "AQY212GS (photoMOS)", "SOP-4_PM", {1: f"DO{b}_L", 2: "GND", 3: f"DO{b}A", 4: f"DO{b}B"})
    part(f"RV_DO{b}", "SMAJ33CA (çift yönlü)", "D_SMA_BI", {1: f"DO{b}A", 2: f"DO{b}B"})
    part(f"R_LD{b}", "1 kΩ", "R_0805", {1: f"DO{b}_G", 2: f"LDO{b}"})
    part(f"LED_DO{b}", "Mavi LED (kontak kapalı)", "LED_0805", {"A": f"LDO{b}", "K": "GND"})
part("J15", "8 pin takmalı klemens (sürücü komut kontakları)", "2EDG 3.81mm 8P",
     {1: "DO1A", 2: "DO1B", 3: "DO2A", 4: "DO2B", 5: "DO3A", 6: "DO3B", 7: "DO4A", 8: "DO4B"})

# Sürücü durum girişleri (24 V, ~10 mA: röle kontaklarının min. yükü 10 mA).
# İki yönlü opto: açık kollektör çıkışlarda kutup fark etmez.
# Kuru kontaklar için J16'da sigortalı +24 V / 0 V çıkışı var.
# IN1 = arıza (fail-safe: kapalı = sağlam), IN2 = hazır/çalışıyor, IN3 = STO geri bildirimi/yedek.
for b in range(1, 4):
    part(f"R_DI{b}", "2.2 kΩ 0.5 W", "R_2010", {1: f"DI{b}+", 2: f"DI{b}_A"})
    part(f"U_DI{b}", "LTV-814S (AC girişli opto)", "SMDIP-4", {1: f"DI{b}_A", 2: f"DI{b}-", 3: f"DI{b}_G", 4: "3V3"})
    part(f"R_DP{b}", "10 kΩ", "R_0805", {1: f"DI{b}_G", 2: "GND"})
    part(f"C_DI{b}", "100 nF", "C_0805", {1: f"DI{b}_G", 2: "GND"})
part("F3", "PTC 200 mA (+24 V çıkış)", "Fuse_1206", {1: "V24", 2: "V24_OUT"})
part("J16", "8 pin takmalı klemens (sürücü durum girişleri)", "2EDG 3.81mm 8P",
     {1: "V24_OUT", 2: "GND", 3: "DI1+", 4: "DI1-", 5: "DI2+", 6: "DI2-", 7: "DI3+", 8: "DI3-"})

# ---------------------------------------------------------------- Y11: buzzer + 24 V izleme
# 5 V aktif buzzer (U13 P04 -> R_BZ -> Q_BZ 2N7002 -> BZ1)
part("R_BZ", "1 kΩ", "R_0805", {1: "BZ_CTRL", 2: "BZ_G"})
part("Q_BZ", "2N7002", "SOT-23", {1: "BZ_G", 2: "GND", 3: "BZ_K"})
part("BZ1", "5 V aktif buzzer", "Buzzer_9mm", {1: "5V", 2: "BZ_K"})
part("D_BZ", "1N4148 (ters gerilim/AC)", "SOD-123", {"K": "5V", "A": "BZ_K"})

# Yapılandırma 2'li Wi-Fi DIP anahtar: 1=AP (ev40-ap), 2=TEL (Telefon Hotspot); ikisi OFF=Wi-Fi kapalı
part("SW_CFG", "DIP anahtar 2'li (1:AP 2:TEL)", "SW_DIP_2P",
     {1: "WIFI_AP_SW", 4: "GND", 2: "WIFI_TEL_SW", 3: "GND"})
part("R_WT", "10 kΩ", "R_0805", {1: "WIFI_TEL_SW", 2: "3V3"})

# ---------------------------------------------------------------- Y18: 2x Oransal PWM (24V, 2.5A)
part("U14", "PCA9685PW (16 kanal I2C PWM, 0x40)", "TSSOP-28",
     {1: "GND", 2: "GND", 3: "GND", 4: "GND", 5: "GND",
      6: "PWM1_IN", 7: "PWM2_IN", 14: "GND",
      23: "PWM_OE_N", 24: "GND", 25: "GND", 26: "GPIO3", 27: "GPIO2", 28: "3V3"})
part("C21", "100 nF", "C_0805", {1: "3V3", 2: "GND"})
# Y20 engineering candidate. J25 must have upstream current, surge and
# reverse polarity protection. J26 is logic level, not a field safety input.
part("J25", "PWM 24 VDC", "2EDG 5.08mm 2P", {1: "V_PWM_RAW", 2: "GND"})
part("J26", "Gate 12 V / GND / OE_N (3V3)", "2EDG 3.81mm 3P",
     {1: "V12_GATE", 2: "GND", 3: "PWM_OE_N"})
part("R_OE", "4.7 kΩ", "R_0805", {1: "3V3", 2: "PWM_OE_N"})
part("U18", "UCC27524AD (12 V)", "SOIC-8",
     {1: "V12_GATE", 2: "PWM1_IN", 3: "GND", 4: "PWM2_IN",
      5: "PWM2_DRV", 6: "V12_GATE", 7: "PWM1_DRV", 8: "V12_GATE"})
part("C27", "100 nF 25 V X7R", "C_0805", {1: "V12_GATE", 2: "GND"})
part("C28", "4.7 µF 25 V X7R", "C_1206", {1: "V12_GATE", 2: "GND"})
for ch in (1, 2):
    rail = f"V_PWM{ch}"
    part(f"F{5+ch}", "TR5 DC fuse TBD", "Fuseholder_TR5", {1: "V_PWM_RAW", 2: rail})
    part(f"D_TV{ch}", "SMBJ28A", "D_SMB", {"K": rail, "A": "GND"})
    part(f"R_PG{ch}", "47 Ω", "R_0805", {1: f"PWM{ch}_DRV", 2: f"PWM{ch}_G"})
    part(f"R_PDM{ch}", "10 kΩ", "R_0805", {1: f"PWM{ch}_G", 2: f"PWM{ch}_SH"})
    part(f"Q_PWM{ch}", "60 V NMOS DPAK TBD", "TO-252-2",
         {1: f"PWM{ch}_G", 2: f"PWM{ch}_OUT", 3: f"PWM{ch}_SH"})
    part(f"R_IS{ch}", "50 mΩ 2 W 1%", "R_2512", {1: f"PWM{ch}_SH", 2: "GND"})
    part(f"R_SEN{ch}", "0 Ω sense", "R_0805", {1: f"PWM{ch}_SH", 2: f"PWM{ch}_SENSE"})
    part(f"U_IS{ch}", "INA180A1IDBVR (20 V/V)", "SOT-23-5",
         {1: f"PWM{ch}_IS", 2: "GND", 3: f"PWM{ch}_SENSE", 4: "GND", 5: "3V3"})
    part(f"C_IS{ch}", "100 nF", "C_0805", {1: "3V3", 2: "GND"})
    part(f"D_PWM{ch}", "60 V 5 A Schottky SMC", "D_SMC",
         {"K": rail, "A": f"PWM{ch}_OUT"})
    part(f"R_LPWM{ch}", "2.2 kΩ 0.5 W", "R_2010", {1: rail, 2: f"LPWM{ch}"})
    part(f"LED_PWM{ch}", "Mavi LED", "LED_0805",
         {"A": f"LPWM{ch}", "K": f"PWM{ch}_OUT"})
part("J22", "4 pin takmalı klemens (oransal PWM 24V)", "2EDG 5.08mm 4P",
     {1: "V_PWM1", 2: "PWM1_OUT", 3: "V_PWM2", 4: "PWM2_OUT"})

# ---------------------------------------------------------------- Y18: CAN-Bus / CANopen Lift (MCP2515 + TJA1051T/3)
part("U15", "MCP2515-I/SO (SPI CAN denetleyici)", "SOIC-18W",
     {1: "CAN_TX", 2: "CAN_RX", 7: "CAN_OSC2", 8: "CAN_OSC1", 9: "GND",
      12: "GPIO26", 13: "GPIO11", 14: "GPIO10", 15: "GPIO9", 16: "GPIO6",
      17: "3V3", 18: "3V3"})
part("Y2", "8 MHz kristal (CAN)", "Xtal_5032", {1: "CAN_OSC1", 2: "CAN_OSC2"})
part("C22", "22 pF", "C_0805", {1: "CAN_OSC1", 2: "GND"})
part("C23", "22 pF", "C_0805", {1: "CAN_OSC2", 2: "GND"})
part("C24", "100 nF", "C_0805", {1: "3V3", 2: "GND"})
part("U16", "TJA1051T/3 (CAN alıcı-verici)", "SOIC-8",
     {1: "CAN_TX", 2: "GND", 3: "5V", 4: "CAN_RX", 5: "3V3",
      6: "CAN_L", 7: "CAN_H", 8: "GND"})
part("C25", "100 nF", "C_0805", {1: "5V", 2: "GND"})
part("R_CAN", "120 Ω 0.5 W (sonlandırma)", "R_1206", {1: "CAN_H", 2: "CAN_L"})
part("D_CAN", "SM712", "SOT-23", {1: "CAN_H", 2: "CAN_L", 3: "GND"})
part("J23", "3 pin takmalı klemens (CAN-Bus)", "2EDG 3.81mm 3P",
     {1: "CAN_H", 2: "CAN_L", 3: "GND"})

# ---------------------------------------------------------------- Y19: Hall / 0-10V FB, 24V İzleme, ADS1115 (0x49)
part("J24", "3 pin takmalı klemens (Hall / 0-10V geri besleme)", "2EDG 3.81mm 3P",
     {1: "5V", 2: "HALL_IN", 3: "GND"})
part("D_HALL", "SMAJ12A", "D_SMA", {"K": "HALL_IN", "A": "GND"})
part("R_HH", "100 kΩ %0.1", "R_0805", {1: "HALL_IN", 2: "HALL_ADC"})
part("R_HL", "47 kΩ %0.1", "R_0805", {1: "HALL_ADC", 2: "GND"})
part("C_HALL", "100 nF", "C_0805", {1: "HALL_ADC", 2: "GND"})

part("R_VMH", "100 kΩ %0.1", "R_0805", {1: "V24", 2: "V24_MON"})
part("R_VML", "10 kΩ %0.1", "R_0805", {1: "V24_MON", 2: "GND"})
part("C_VM", "100 nF", "C_0805", {1: "V24_MON", 2: "GND"})

part("U17", "ADS1115IDGSR (16 bit ADC, 0x49)", "MSOP-10",
     {1: "3V3", 2: "GND", 3: "GND",
      4: "PWM1_IS", 5: "PWM2_IS", 6: "HALL_ADC", 7: "V24_MON",
      8: "3V3", 9: "GPIO2", 10: "GPIO3"})
part("C26", "100 nF", "C_0805", {1: "3V3", 2: "GND"})

# Tek bağlantılı olması normal olan netler (açıklamalı).
SINGLE_PIN_OK: dict[str, str] = {
    "K1_NC": "boşta NC kontağı",
    "K2_NC": "boşta NC kontağı",
    "K3_NC": "boşta NC kontağı",
}


def nets() -> dict[str, list[tuple[str, object]]]:
    out: dict[str, list[tuple[str, object]]] = {}
    for ref, (_v, _p, pins) in PARTS.items():
        for pin, net in pins.items():
            out.setdefault(net, []).append((ref, pin))
    return out


# Yalıtım bariyerini aşan parçalar: ref -> (Pi tarafı pinleri, sürücü tarafı pinleri)
ISOLATORS = {
    "U3": ({1, 2, 3, 4, 5, 6, 7, 8}, {9, 10, 11, 12, 13, 14, 15, 16}),
    "U9": ({1, 2, 3, 4}, {5, 6, 7, 8}),
    "PS1": ({1, 2}, {4, 6}),
}


def iso_nets() -> set[str]:
    """Sürücü tarafındaki (SG) netler: SG'den başlayıp yalıtkanlar hariç
    parçalar üzerinden yayılarak bulunur."""
    iso = {"SG"}
    changed = True
    while changed:
        changed = False
        for ref, (_v, _p, pins) in PARTS.items():
            if ref in ISOLATORS:
                continue
            nets_ = set(pins.values())
            if iso & nets_ and not nets_ <= iso:
                iso |= nets_
                changed = True
    for ref, (_pi, drv) in ISOLATORS.items():
        pins = PARTS[ref][2]
        iso |= {pins[p] for p in drv if p in pins}
    return iso
