# EV40 taşıyıcı kart — şema paketi

Bu klasör, [docs/YENI_KART_TASARIMI.md](../../docs/YENI_KART_TASARIMI.md)'deki tasarımın şema ve bağlantı listesidir. **Henüz üretilmedi, prototipte denenmedi.** Değerler datasheet uygulama devrelerine göre seçildi.

| Dosya | İçerik |
|---|---|
| `netlist.py` | Tek kaynak: her parçanın her pini hangi nete bağlı |
| `check.py` | Kontroller: açık uç, kısa devre şüphesi, GPIO eşlemesinin `controller.yaml` ile aynılığı |
| `draw.py` | Blok şemaları `sema/*.svg` olarak çizer (schemdraw) |
| `build_docs.py` | Bu README'yi ve `ev40_kart.html`'i üretir |

Yeniden üretmek için (controller klasöründen):

```powershell
.venv/Scripts/python.exe hardware/ev40_kart/check.py
```

`draw.py` için `pip install schemdraw` gerekir.

KiCad veya EasyEDA'ya aktarırken: aşağıdaki **bağlantı listesi** her pinin netini verir; şemayı o programda bu listeye göre çizip ERC/DRC çalıştırın.

## Şemalar

### 1. Güç girişi ve 5 V regülatör

![1. Güç girişi ve 5 V regülatör](sema/1_guc.svg)

### 2. Kumanda girişi (6 kanal, n = 1…6)

![2. Kumanda girişi (6 kanal, n = 1…6)](sema/2_opto_giris.svg)

### 3. Röle çıkışı (6 kanal, n = 1…6)

![3. Röle çıkışı (6 kanal, n = 1…6)](sema/3_role_cikis.svg)

### 4. Yalıtımlı RS-485 (her marka Modbus RTU)

![4. Yalıtımlı RS-485 (her marka Modbus RTU)](sema/4_rs485.svg)

### 5. Basınç sensörü (4-20 mA, Element ELT-PT) ve ADC (2 kanal, n = 1, 2)

![5. Basınç sensörü (4-20 mA, Element ELT-PT) ve ADC (2 kanal, n = 1, 2)](sema/5_basinc_adc.svg)

### 6. Yağ sıcaklığı, RTC, durum LED'leri, Wi-Fi jumper

![6. Yağ sıcaklığı, RTC, durum LED'leri, Wi-Fi jumper](sema/6_sicaklik_rtc_led.svg)

### 7. Sürücü arayüzü: yalıtımlı besleme, I2C, AO 0-10 V, AI1/AI2

![7. Sürücü arayüzü: yalıtımlı besleme, I2C, AO 0-10 V, AI1/AI2](sema/7_surucu_analog.svg)

### 8. Sürücü arayüzü: TCA9555, kuru kontak çıkışlar, durum girişleri

![8. Sürücü arayüzü: TCA9555, kuru kontak çıkışlar, durum girişleri](sema/8_surucu_dijital.svg)

## Kanal tabloları

### Girişler

| n | GPIO | İşlev | Klemens (+ / −) |
|---|---|---|---|
| 1 | GPIO27 | Yukarı yavaş (A) | J2-1 / J2-2 |
| 2 | GPIO22 | Yukarı hızlı (B) | J2-3 / J2-4 |
| 3 | GPIO24 | Aşağı yavaş (D) | J2-5 / J2-6 |
| 4 | GPIO23 | Aşağı hızlı (C) | J3-1 / J3-2 |
| 5 | GPIO17 | Revizyon (I) | J3-3 / J3-4 |
| 6 | GPIO16 | Yedek giriş | J3-5 / J3-6 |

Giriş direnci R_INnA (+R_INnB), sinyal gerilimine göre:

| Sinyal | Direnç |
|---|---|
| 24 V DC/AC | 4.7 kΩ 0.5 W |
| 48 V DC/AC | 10 kΩ 0.5 W |
| 110 V DC/AC | 22 kΩ 1 W |
| 230 V AC | 2 × 47 kΩ 0.5 W seri (R_INnA + R_INnB) |

### Röle çıkışları

| n | GPIO | İşlev | Klemens (COM / NO / NC) | ULN2003 IN / OUT pini |
|---|---|---|---|---|
| 1 | GPIO19 | Yukarı valf | J4-1 / J4-2 / J4-3 | 1 / 16 |
| 2 | GPIO18 | Aşağı valf 1 | J5-1 / J5-2 / J5-3 | 2 / 15 |
| 3 | GPIO12 | Aşağı valf 2 | J6-1 / J6-2 / J6-3 | 3 / 14 |
| 4 | GPIO20 | Alarm 1 | J7-1 / J7-2 / J7-3 | 4 / 13 |
| 5 | GPIO21 | Alarm 2 | J8-1 / J8-2 / J8-3 | 5 / 12 |
| 6 | GPIO13 | Yedek çıkış | J9-1 / J9-2 / J9-3 | 6 / 11 |

## Raspberry Pi konnektörü (J1)

| Pin | Sinyal | Kartta bağlı olduğu parçalar |
|---|---|---|
| 1 | 3V3 | C6, C10, C15, C20, D5, D_CL1, D_CL2, FB1, J14, R4, R6, R11, R19, R_EP, U3, U4, U6, U9, U13, U_DI1, U_DI2, U_DI3, U_IN1, U_IN2, U_IN3, U_IN4, U_IN5, U_IN6 |
| 2 | 5V | C3, C4, C5, C_EN, K1, K2, K3, K4, K5, K6, L1, R1, R_LK1, R_LK2, R_LK3, R_LK4, R_LK5, R_LK6, U1, U2, U_EN |
| 3 | GPIO2 | U6, U9, U13 |
| 4 | 5V | C3, C4, C5, C_EN, K1, K2, K3, K4, K5, K6, L1, R1, R_LK1, R_LK2, R_LK3, R_LK4, R_LK5, R_LK6, U1, U2, U_EN |
| 5 | GPIO3 | U6, U9, U13 |
| 6 | GND | BT1, C1, C2, C3, C4, C5, C6, C8, C9, C10, C11, C15, C20, C_DI1, C_DI2, C_DI3, C_EN, C_F1, C_F2, C_IN1, C_IN2, C_IN3, C_IN4, C_IN5, C_IN6, D2, D3, D5, D_CL1, D_CL2, D_EN, D_P1, D_P2, J10, J12, J13, J14, J16, J18, JP1, K_DO1, K_DO2, K_DO3, K_DO4, LED1, LED2, LED3, LED_DO1, LED_DO2, LED_DO3, LED_DO4, PS1, R_DP1, R_DP2, R_DP3, R_GD1, R_GD2, R_GD3, R_GD4, R_GD5, R_GD6, R_PD1, R_PD2, R_PD3, R_PD4, R_PD5, R_PD6, R_SH1, R_SH2, U1, U2, U3, U4, U5, U6, U9, U13, U_EN |
| 7 | GPIO4 | R10, R11 |
| 8 | GPIO14 | R6, U4 |
| 9 | GND | BT1, C1, C2, C3, C4, C5, C6, C8, C9, C10, C11, C15, C20, C_DI1, C_DI2, C_DI3, C_EN, C_F1, C_F2, C_IN1, C_IN2, C_IN3, C_IN4, C_IN5, C_IN6, D2, D3, D5, D_CL1, D_CL2, D_EN, D_P1, D_P2, J10, J12, J13, J14, J16, J18, JP1, K_DO1, K_DO2, K_DO3, K_DO4, LED1, LED2, LED3, LED_DO1, LED_DO2, LED_DO3, LED_DO4, PS1, R_DP1, R_DP2, R_DP3, R_GD1, R_GD2, R_GD3, R_GD4, R_GD5, R_GD6, R_PD1, R_PD2, R_PD3, R_PD4, R_PD5, R_PD6, R_SH1, R_SH2, U1, U2, U3, U4, U5, U6, U9, U13, U_EN |
| 10 | GPIO15 | R5 |
| 11 | GPIO17 | C_IN5, R_PD5, U_IN5 |
| 12 | GPIO18 | R_GD2, U2 |
| 13 | GPIO27 | C_IN1, R_PD1, U_IN1 |
| 14 | GND | BT1, C1, C2, C3, C4, C5, C6, C8, C9, C10, C11, C15, C20, C_DI1, C_DI2, C_DI3, C_EN, C_F1, C_F2, C_IN1, C_IN2, C_IN3, C_IN4, C_IN5, C_IN6, D2, D3, D5, D_CL1, D_CL2, D_EN, D_P1, D_P2, J10, J12, J13, J14, J16, J18, JP1, K_DO1, K_DO2, K_DO3, K_DO4, LED1, LED2, LED3, LED_DO1, LED_DO2, LED_DO3, LED_DO4, PS1, R_DP1, R_DP2, R_DP3, R_GD1, R_GD2, R_GD3, R_GD4, R_GD5, R_GD6, R_PD1, R_PD2, R_PD3, R_PD4, R_PD5, R_PD6, R_SH1, R_SH2, U1, U2, U3, U4, U5, U6, U9, U13, U_EN |
| 15 | GPIO22 | C_IN2, R_PD2, U_IN2 |
| 16 | GPIO23 | C_IN4, R_PD4, U_IN4 |
| 17 | 3V3 | C6, C10, C15, C20, D5, D_CL1, D_CL2, FB1, J14, R4, R6, R11, R19, R_EP, U3, U4, U6, U9, U13, U_DI1, U_DI2, U_DI3, U_IN1, U_IN2, U_IN3, U_IN4, U_IN5, U_IN6 |
| 18 | GPIO24 | C_IN3, R_PD3, U_IN3 |
| 19 | GPIO10 | U5 |
| 20 | GND | BT1, C1, C2, C3, C4, C5, C6, C8, C9, C10, C11, C15, C20, C_DI1, C_DI2, C_DI3, C_EN, C_F1, C_F2, C_IN1, C_IN2, C_IN3, C_IN4, C_IN5, C_IN6, D2, D3, D5, D_CL1, D_CL2, D_EN, D_P1, D_P2, J10, J12, J13, J14, J16, J18, JP1, K_DO1, K_DO2, K_DO3, K_DO4, LED1, LED2, LED3, LED_DO1, LED_DO2, LED_DO3, LED_DO4, PS1, R_DP1, R_DP2, R_DP3, R_GD1, R_GD2, R_GD3, R_GD4, R_GD5, R_GD6, R_PD1, R_PD2, R_PD3, R_PD4, R_PD5, R_PD6, R_SH1, R_SH2, U1, U2, U3, U4, U5, U6, U9, U13, U_EN |
| 21 | GPIO9 | U5 |
| 22 | GPIO25 | R19, U13 |
| 23 | GPIO11 | U5 |
| 24 | GPIO8 | U5 |
| 25 | GND | BT1, C1, C2, C3, C4, C5, C6, C8, C9, C10, C11, C15, C20, C_DI1, C_DI2, C_DI3, C_EN, C_F1, C_F2, C_IN1, C_IN2, C_IN3, C_IN4, C_IN5, C_IN6, D2, D3, D5, D_CL1, D_CL2, D_EN, D_P1, D_P2, J10, J12, J13, J14, J16, J18, JP1, K_DO1, K_DO2, K_DO3, K_DO4, LED1, LED2, LED3, LED_DO1, LED_DO2, LED_DO3, LED_DO4, PS1, R_DP1, R_DP2, R_DP3, R_GD1, R_GD2, R_GD3, R_GD4, R_GD5, R_GD6, R_PD1, R_PD2, R_PD3, R_PD4, R_PD5, R_PD6, R_SH1, R_SH2, U1, U2, U3, U4, U5, U6, U9, U13, U_EN |
| 26 | GPIO7 | R_EP, U_EN |
| 27 | ID_SD | boş |
| 28 | ID_SC | boş |
| 29 | GPIO5 | R3 |
| 30 | GND | BT1, C1, C2, C3, C4, C5, C6, C8, C9, C10, C11, C15, C20, C_DI1, C_DI2, C_DI3, C_EN, C_F1, C_F2, C_IN1, C_IN2, C_IN3, C_IN4, C_IN5, C_IN6, D2, D3, D5, D_CL1, D_CL2, D_EN, D_P1, D_P2, J10, J12, J13, J14, J16, J18, JP1, K_DO1, K_DO2, K_DO3, K_DO4, LED1, LED2, LED3, LED_DO1, LED_DO2, LED_DO3, LED_DO4, PS1, R_DP1, R_DP2, R_DP3, R_GD1, R_GD2, R_GD3, R_GD4, R_GD5, R_GD6, R_PD1, R_PD2, R_PD3, R_PD4, R_PD5, R_PD6, R_SH1, R_SH2, U1, U2, U3, U4, U5, U6, U9, U13, U_EN |
| 31 | GPIO6 | R2 |
| 32 | GPIO12 | R_GD3, U2 |
| 33 | GPIO13 | R_GD6, U2 |
| 34 | GND | BT1, C1, C2, C3, C4, C5, C6, C8, C9, C10, C11, C15, C20, C_DI1, C_DI2, C_DI3, C_EN, C_F1, C_F2, C_IN1, C_IN2, C_IN3, C_IN4, C_IN5, C_IN6, D2, D3, D5, D_CL1, D_CL2, D_EN, D_P1, D_P2, J10, J12, J13, J14, J16, J18, JP1, K_DO1, K_DO2, K_DO3, K_DO4, LED1, LED2, LED3, LED_DO1, LED_DO2, LED_DO3, LED_DO4, PS1, R_DP1, R_DP2, R_DP3, R_GD1, R_GD2, R_GD3, R_GD4, R_GD5, R_GD6, R_PD1, R_PD2, R_PD3, R_PD4, R_PD5, R_PD6, R_SH1, R_SH2, U1, U2, U3, U4, U5, U6, U9, U13, U_EN |
| 35 | GPIO19 | R_GD1, U2 |
| 36 | GPIO16 | C_IN6, R_PD6, U_IN6 |
| 37 | GPIO26 | JP1, R4 |
| 38 | GPIO20 | R_GD4, U2 |
| 39 | GND | BT1, C1, C2, C3, C4, C5, C6, C8, C9, C10, C11, C15, C20, C_DI1, C_DI2, C_DI3, C_EN, C_F1, C_F2, C_IN1, C_IN2, C_IN3, C_IN4, C_IN5, C_IN6, D2, D3, D5, D_CL1, D_CL2, D_EN, D_P1, D_P2, J10, J12, J13, J14, J16, J18, JP1, K_DO1, K_DO2, K_DO3, K_DO4, LED1, LED2, LED3, LED_DO1, LED_DO2, LED_DO3, LED_DO4, PS1, R_DP1, R_DP2, R_DP3, R_GD1, R_GD2, R_GD3, R_GD4, R_GD5, R_GD6, R_PD1, R_PD2, R_PD3, R_PD4, R_PD5, R_PD6, R_SH1, R_SH2, U1, U2, U3, U4, U5, U6, U9, U13, U_EN |
| 40 | GPIO21 | R_GD5, U2 |

## Malzeme listesi (netlist'ten)

Satın alma bağlantıları ve fiyatlar: tasarım belgesinin 5. bölümü.

| Değer | Kılıf | Adet | Referanslar |
|---|---|---|---|
| CR1220 pil yuvası | BatteryHolder_CR1220 | 1 | BT1 |
| 470 µF 50 V elektrolitik | CP_Radial_D10 | 1 | C1 |
| 1 µF 50 V X7R | C_1206 | 1 | C2 |
| 220 µF 16 V low-ESR | CP_Radial_D8 | 1 | C3 |
| 10 µF 16 V X7R | C_1206 | 1 | C4 |
| 100 nF | C_0805 | 18 | C5, C6, C7, C9, C10, C15, C16, C17, C18, C19, C20, C_A1, C_A2, C_A3, C_DI1, C_DI2, C_DI3, C_EN |
| 10 µF | C_0805 | 1 | C8 |
| 4.7 µF 50 V | C_1206 | 1 | C11 |
| 10 µF 25 V | C_1206 | 1 | C12 |
| 22 µF 16 V tantal (3528-B, ESR gerekli) | C_1210 | 1 | C13 |
| 1 µF | C_0805 | 1 | C14 |
| 100 nF C0G/X7R | C_0805 | 2 | C_F1, C_F2 |
| 4.7 µF 10 V | C_0805 | 6 | C_IN1, C_IN2, C_IN3, C_IN4, C_IN5, C_IN6 |
| SS54 (ters kutup koruma) | D_SMC | 1 | D1 |
| SMBJ28A (LM2596HV ile SMBJ33A) | D_SMB | 1 | D2 |
| SS54 (serbest geçiş) | D_SMC | 1 | D3 |
| SM712 | SOT-23 | 1 | D4 |
| BAT54S | SOT-23 | 3 | D5, D_CL1, D_CL2 |
| SMAJ12A | D_SMA | 3 | D6, D_A1, D_A2 |
| 1N4148 (ters gerilim/AC) | SOD-123 | 7 | D_EN, D_IN1, D_IN2, D_IN3, D_IN4, D_IN5, D_IN6 |
| SMAJ5.0A | D_SMA | 2 | D_P1, D_P2 |
| Sigorta T 2 A (5x20 yuva) | Fuseholder_5x20 | 1 | F1 |
| PTC 50 mA (sensör döngü beslemesi) | Fuse_1206 | 1 | F2 |
| PTC 200 mA (+24 V çıkış) | Fuse_1206 | 2 | F3, F4 |
| Ferrit boncuk 600 Ω | L_0805 | 1 | FB1 |
| Raspberry Pi 2x20 dişi başlık | PinSocket_2x20_P2.54mm | 1 | J1 |
| 6 pin takmalı klemens (girişler) | 2EDG 5.08mm 6P | 2 | J2, J3 |
| 3 pin takmalı klemens (C/NO/NC) | 2EDG 5.08mm 3P | 6 | J4, J5, J6, J7, J8, J9 |
| 2 pin takmalı klemens (24 VDC) | 2EDG 5.08mm 2P | 1 | J10 |
| 3 pin takmalı klemens (RS-485 A/B/SG) | 2EDG 3.81mm 3P | 1 | J11 |
| 3 pin takmalı klemens (+24 V / sinyal / GND) | 2EDG 3.81mm 3P | 2 | J12, J13 |
| 3 pin takmalı klemens (DS18B20 yağ sıcaklığı) | 2EDG 3.81mm 3P | 1 | J14 |
| 8 pin takmalı klemens (sürücü komut kontakları) | 2EDG 3.81mm 8P | 1 | J15 |
| 8 pin takmalı klemens (sürücü durum girişleri) | 2EDG 3.81mm 8P | 1 | J16 |
| 5 pin takmalı klemens (AO / SG / AI1 / AI2 / SG) | 2EDG 3.81mm 5P | 1 | J17 |
| 3 pin takmalı klemens (kuyu enkoderi) | 2EDG 3.81mm 3P | 1 | J18 |
| Wi-Fi jumper (2 pin 2.54) | PinHeader_1x02 | 1 | JP1 |
| Sonlandırma jumper | PinHeader_1x02 | 1 | JP2 |
| AI1 akım modu jumper | PinHeader_1x02 | 1 | JP3 |
| AI2 akım modu jumper | PinHeader_1x02 | 1 | JP4 |
| Bias jumper (2x2, iki köprü takılı = bias açık) | PinHeader_2x02 | 1 | JP5 |
| HF41F/5-ZS (ince röle, 6 A 250 VAC) | Relay_Slim | 6 | K1, K2, K3, K4, K5, K6 |
| AQY212GS (photoMOS) | SOP-4_PM | 4 | K_DO1, K_DO2, K_DO3, K_DO4 |
| 33 µH ≥3 A güç bobini | L_12x12 | 1 | L1 |
| Yeşil LED (5 V var) | LED_0805 | 1 | LED1 |
| Yeşil LED (OK) | LED_0805 | 1 | LED2 |
| Kırmızı LED (HATA) | LED_0805 | 1 | LED3 |
| Mavi LED (kontak kapalı) | LED_0805 | 4 | LED_DO1, LED_DO2, LED_DO3, LED_DO4 |
| Sarı LED (giriş var) | LED_0805 | 6 | LED_IN1, LED_IN2, LED_IN3, LED_IN4, LED_IN5, LED_IN6 |
| Kırmızı LED (röle çekti) | LED_0805 | 6 | LED_K1, LED_K2, LED_K3, LED_K4, LED_K5, LED_K6 |
| B2412S-2WR3 (24 V -> 12 V yalıtımlı 2 W) | DCDC_MORNSUN_2W | 1 | PS1 |
| 2.2 kΩ | R_0805 | 1 | R1 |
| 470 Ω | R_0805 | 2 | R2, R3 |
| 10 kΩ | R_0805 | 10 | R4, R_DP1, R_DP2, R_DP3, R_PD1, R_PD2, R_PD3, R_PD4, R_PD5, R_PD6 |
| 1 kΩ | R_0805 | 13 | R5, R_F1, R_F2, R_LD1, R_LD2, R_LD3, R_LD4, R_LK1, R_LK2, R_LK3, R_LK4, R_LK5, R_LK6 |
| 10 kΩ (TX boşta 1) | R_0805 | 1 | R6 |
| 680 Ω (bias A) | R_0805 | 1 | R7 |
| 680 Ω (bias B) | R_0805 | 1 | R8 |
| 120 Ω 0.5 W (sonlandırma) | R_1206 | 1 | R9 |
| 100 Ω | R_0805 | 1 | R10 |
| 4.7 kΩ (1-Wire pull-up) | R_0805 | 1 | R11 |
| 1 kΩ 0.25 W (min. yük 12 mA) | R_1206 | 1 | R12 |
| 1.2 kΩ | R_0805 | 1 | R13 |
| 4.7 kΩ | R_0805 | 3 | R14, R15, R_EP |
| 10 kΩ %0.1 | R_0805 | 2 | R16, R17 |
| 100 Ω (çıkış koruma) | R_0805 | 1 | R18 |
| 10 kΩ (INT pull-up) | R_0805 | 1 | R19 |
| S07K275 varistör (DNP, AC yük) | RV_Disc_D7 | 6 | RV1, RV2, RV3, RV4, RV5, RV6 |
| SMAJ33CA (çift yönlü) | D_SMA_BI | 4 | RV_DO1, RV_DO2, RV_DO3, RV_DO4 |
| 100 kΩ %0.1 | R_0805 | 3 | R_A1H, R_A2H, R_A3H |
| 47 kΩ %0.1 | R_0805 | 3 | R_A1L, R_A2L, R_A3L |
| 499 Ω %0.1 0.25 W | R_1206 | 2 | R_B1, R_B2 |
| 2.2 kΩ 0.5 W | R_2010 | 3 | R_DI1, R_DI2, R_DI3 |
| 220 Ω | R_0805 | 4 | R_DO1, R_DO2, R_DO3, R_DO4 |
| 3.3 kΩ 0.25 W | R_1206 | 1 | R_EN |
| 10 kΩ (açılışta röle kapalı) | R_0805 | 6 | R_GD1, R_GD2, R_GD3, R_GD4, R_GD5, R_GD6 |
| 47 kΩ 0.5 W (230 V AC giriş) | R_2010 | 12 | R_IN1A, R_IN1B, R_IN2A, R_IN2B, R_IN3A, R_IN3B, R_IN4A, R_IN4B, R_IN5A, R_IN5B, R_IN6A, R_IN6B |
| 150 Ω %0.1 25 ppm | R_1206 | 2 | R_SH1, R_SH2 |
| LM2596S-5.0 (veya LM2596HVS-5.0) | TO-263-5 | 1 | U1 |
| ULN2003A | SOIC-16 / DIP-16 | 1 | U2 |
| CA-IS3082WX (yalıtımlı RS-485) | SOIC-16W | 1 | U3 |
| 74LVC1G04 | SOT-23-5 | 1 | U4 |
| MCP3202 (veya MCP3002) | SOIC-8 / DIP-8 | 1 | U5 |
| PCF8523T | SOIC-8 | 1 | U6 |
| AMS1117-5.0 | SOT-223 | 1 | U7 |
| LM4040AIM3-5.0 (%0,1) | SOT-23 | 1 | U8 |
| ISO1540DR (yalıtımlı I2C) | SOIC-8 | 1 | U9 |
| MCP4725A0T (12 bit DAC, 0x60) | SOT-23-6 | 1 | U10 |
| OPA2171AIDR (36 V, RRO çift op-amp) | SOIC-8 | 1 | U11 |
| ADS1115IDGSR (16 bit ADC, 0x48) | MSOP-10 | 1 | U12 |
| TCA9555PWR (G/Ç genişletici, 0x20) | TSSOP-24 | 1 | U13 |
| LTV-814S (AC girişli opto) | SMDIP-4 | 3 | U_DI1, U_DI2, U_DI3 |
| HCPL-0601 (hızlı opto, 10 Mbps) | SOIC-8 | 1 | U_EN |
| PC817 | SMDIP-4 | 6 | U_IN1, U_IN2, U_IN3, U_IN4, U_IN5, U_IN6 |
| 32.768 kHz kristal 12.5 pF | Xtal_3215 | 1 | Y1 |

## Bağlantı listesi (net → pinler)

| Net | Pin sayısı | Pinler (parça.pin) |
|---|---|---|
| GPIO10 | 2 | J1.19 U5.5 |
| GPIO11 | 2 | J1.23 U5.7 |
| GPIO12 | 3 | J1.32 R_GD3.1 U2.3 |
| GPIO13 | 3 | J1.33 R_GD6.1 U2.6 |
| GPIO14 | 3 | J1.8 R6.1 U4.2 |
| GPIO15 | 2 | J1.10 R5.2 |
| GPIO16 | 4 | C_IN6.1 J1.36 R_PD6.1 U_IN6.3 |
| GPIO17 | 4 | C_IN5.1 J1.11 R_PD5.1 U_IN5.3 |
| GPIO18 | 3 | J1.12 R_GD2.1 U2.2 |
| GPIO19 | 3 | J1.35 R_GD1.1 U2.1 |
| GPIO2 | 4 | J1.3 U6.5 U9.2 U13.23 |
| GPIO20 | 3 | J1.38 R_GD4.1 U2.4 |
| GPIO21 | 3 | J1.40 R_GD5.1 U2.5 |
| GPIO22 | 4 | C_IN2.1 J1.15 R_PD2.1 U_IN2.3 |
| GPIO23 | 4 | C_IN4.1 J1.16 R_PD4.1 U_IN4.3 |
| GPIO24 | 4 | C_IN3.1 J1.18 R_PD3.1 U_IN3.3 |
| GPIO25 | 3 | J1.22 R19.1 U13.1 |
| GPIO26 | 3 | J1.37 JP1.1 R4.1 |
| GPIO27 | 4 | C_IN1.1 J1.13 R_PD1.1 U_IN1.3 |
| GPIO3 | 4 | J1.5 U6.6 U9.3 U13.22 |
| GPIO4 | 3 | J1.7 R10.2 R11.1 |
| GPIO5 | 2 | J1.29 R3.1 |
| GPIO6 | 2 | J1.31 R2.1 |
| GPIO7 | 3 | J1.26 R_EP.1 U_EN.6 |
| GPIO8 | 2 | J1.24 U5.1 |
| GPIO9 | 2 | J1.21 U5.6 |
| 3V3 | 30 | C6.1 C10.1 C15.1 C20.1 D5.2 D_CL1.2 D_CL2.2 FB1.1 J1.1 J1.17 J14.1 R4.2 R6.2 R11.2 R19.2 R_EP.2 U3.1 U4.5 U6.8 U9.1 U13.24 U_DI1.4 U_DI2.4 U_DI3.4 U_IN1.4 U_IN2.4 U_IN3.4 U_IN4.4 U_IN5.4 U_IN6.4 |
| 5V | 24 | C3.+ C4.1 C5.1 C_EN.1 J1.2 J1.4 K1.COIL1 K2.COIL1 K3.COIL1 K4.COIL1 K5.COIL1 K6.COIL1 L1.2 R1.1 R_LK1.1 R_LK2.1 R_LK3.1 R_LK4.1 R_LK5.1 R_LK6.1 U1.4 U2.9 U_EN.7 U_EN.8 |
| ADC_AI1 | 4 | C_A1.1 R_A1H.2 R_A1L.1 U12.4 |
| ADC_AI2 | 4 | C_A2.1 R_A2H.2 R_A2L.1 U12.5 |
| ADC_AO | 4 | C_A3.1 R_A3H.2 R_A3L.1 U12.6 |
| ADC_CH0 | 4 | C_F1.1 D_CL1.3 R_F1.2 U5.2 |
| ADC_CH1 | 4 | C_F2.1 D_CL2.3 R_F2.2 U5.3 |
| AI1 | 4 | D_A1.K J17.3 R_A1H.1 R_B1.1 |
| AI1_B | 2 | JP3.1 R_B1.2 |
| AI2 | 4 | D_A2.K J17.4 R_A2H.1 R_B2.1 |
| AI2_B | 2 | JP4.1 R_B2.2 |
| AO | 4 | D6.K J17.1 R18.2 R_A3H.1 |
| AO_BUF | 3 | R16.1 R18.1 U11.1 |
| AO_FB | 3 | R16.2 R17.1 U11.2 |
| BIAS_A | 2 | JP5.2 R7.1 |
| BIAS_B | 2 | JP5.4 R8.1 |
| DAC_OUT | 2 | U10.1 U11.3 |
| DI1+ | 2 | J16.3 R_DI1.1 |
| DI1- | 2 | J16.4 U_DI1.2 |
| DI1_A | 2 | R_DI1.2 U_DI1.1 |
| DI1_G | 4 | C_DI1.1 R_DP1.1 U13.13 U_DI1.3 |
| DI2+ | 2 | J16.5 R_DI2.1 |
| DI2- | 2 | J16.6 U_DI2.2 |
| DI2_A | 2 | R_DI2.2 U_DI2.1 |
| DI2_G | 4 | C_DI2.1 R_DP2.1 U13.14 U_DI2.3 |
| DI3+ | 2 | J16.7 R_DI3.1 |
| DI3- | 2 | J16.8 U_DI3.2 |
| DI3_A | 2 | R_DI3.2 U_DI3.1 |
| DI3_G | 4 | C_DI3.1 R_DP3.1 U13.15 U_DI3.3 |
| DO1A | 3 | J15.1 K_DO1.3 RV_DO1.1 |
| DO1B | 3 | J15.2 K_DO1.4 RV_DO1.2 |
| DO1_G | 3 | R_DO1.1 R_LD1.1 U13.4 |
| DO1_L | 2 | K_DO1.1 R_DO1.2 |
| DO2A | 3 | J15.3 K_DO2.3 RV_DO2.1 |
| DO2B | 3 | J15.4 K_DO2.4 RV_DO2.2 |
| DO2_G | 3 | R_DO2.1 R_LD2.1 U13.5 |
| DO2_L | 2 | K_DO2.1 R_DO2.2 |
| DO3A | 3 | J15.5 K_DO3.3 RV_DO3.1 |
| DO3B | 3 | J15.6 K_DO3.4 RV_DO3.2 |
| DO3_G | 3 | R_DO3.1 R_LD3.1 U13.6 |
| DO3_L | 2 | K_DO3.1 R_DO3.2 |
| DO4A | 3 | J15.7 K_DO4.3 RV_DO4.1 |
| DO4B | 3 | J15.8 K_DO4.4 RV_DO4.2 |
| DO4_G | 3 | R_DO4.1 R_LD4.1 U13.7 |
| DO4_L | 2 | K_DO4.1 R_DO4.2 |
| ENC_A | 2 | J18.3 R_EN.1 |
| ENC_LA | 3 | D_EN.K R_EN.2 U_EN.2 |
| GND | 101 | BT1.- C1.- C2.2 C3.- C4.2 C5.2 C6.2 C8.2 C9.2 C10.2 C11.2 C15.2 C20.2 C_DI1.2 C_DI2.2 C_DI3.2 C_EN.2 C_F1.2 C_F2.2 C_IN1.2 C_IN2.2 C_IN3.2 C_IN4.2 C_IN5.2 C_IN6.2 D2.A D3.A D5.1 D_CL1.1 D_CL2.1 D_EN.A D_P1.A D_P2.A J1.6 J1.9 J1.14 J1.20 J1.25 J1.30 J1.34 J1.39 J10.2 J12.3 J13.3 J14.3 J16.2 J18.1 JP1.2 K_DO1.2 K_DO2.2 K_DO3.2 K_DO4.2 LED1.K LED2.K LED3.K LED_DO1.K LED_DO2.K LED_DO3.K LED_DO4.K PS1.2 R_DP1.2 R_DP2.2 R_DP3.2 R_GD1.2 R_GD2.2 R_GD3.2 R_GD4.2 R_GD5.2 R_GD6.2 R_PD1.2 R_PD2.2 R_PD3.2 R_PD4.2 R_PD5.2 R_PD6.2 R_SH1.2 R_SH2.2 U1.3 U1.5 U2.8 U2.7 U3.2 U3.4 U3.6 U3.7 U3.8 U4.3 U5.4 U6.4 U9.4 U13.12 U13.21 U13.2 U13.3 U13.16 U13.17 U13.18 U13.19 U13.20 U_EN.3 U_EN.5 |
| IN1+ | 2 | J2.1 R_IN1A.1 |
| IN1- | 3 | D_IN1.A J2.2 U_IN1.2 |
| IN1_A | 3 | D_IN1.K LED_IN1.A R_IN1B.2 |
| IN1_L | 2 | LED_IN1.K U_IN1.1 |
| IN1_M | 2 | R_IN1A.2 R_IN1B.1 |
| IN2+ | 2 | J2.3 R_IN2A.1 |
| IN2- | 3 | D_IN2.A J2.4 U_IN2.2 |
| IN2_A | 3 | D_IN2.K LED_IN2.A R_IN2B.2 |
| IN2_L | 2 | LED_IN2.K U_IN2.1 |
| IN2_M | 2 | R_IN2A.2 R_IN2B.1 |
| IN3+ | 2 | J2.5 R_IN3A.1 |
| IN3- | 3 | D_IN3.A J2.6 U_IN3.2 |
| IN3_A | 3 | D_IN3.K LED_IN3.A R_IN3B.2 |
| IN3_L | 2 | LED_IN3.K U_IN3.1 |
| IN3_M | 2 | R_IN3A.2 R_IN3B.1 |
| IN4+ | 2 | J3.1 R_IN4A.1 |
| IN4- | 3 | D_IN4.A J3.2 U_IN4.2 |
| IN4_A | 3 | D_IN4.K LED_IN4.A R_IN4B.2 |
| IN4_L | 2 | LED_IN4.K U_IN4.1 |
| IN4_M | 2 | R_IN4A.2 R_IN4B.1 |
| IN5+ | 2 | J3.3 R_IN5A.1 |
| IN5- | 3 | D_IN5.A J3.4 U_IN5.2 |
| IN5_A | 3 | D_IN5.K LED_IN5.A R_IN5B.2 |
| IN5_L | 2 | LED_IN5.K U_IN5.1 |
| IN5_M | 2 | R_IN5A.2 R_IN5B.1 |
| IN6+ | 2 | J3.5 R_IN6A.1 |
| IN6- | 3 | D_IN6.A J3.6 U_IN6.2 |
| IN6_A | 3 | D_IN6.K LED_IN6.A R_IN6B.2 |
| IN6_L | 2 | LED_IN6.K U_IN6.1 |
| IN6_M | 2 | R_IN6A.2 R_IN6B.1 |
| K1_COM | 3 | J4.1 K1.COM RV1.1 |
| K1_DRV | 3 | K1.COIL2 LED_K1.K U2.16 |
| K1_NC | 2 | J4.3 K1.NC |
| K1_NO | 3 | J4.2 K1.NO RV1.2 |
| K2_COM | 3 | J5.1 K2.COM RV2.1 |
| K2_DRV | 3 | K2.COIL2 LED_K2.K U2.15 |
| K2_NC | 2 | J5.3 K2.NC |
| K2_NO | 3 | J5.2 K2.NO RV2.2 |
| K3_COM | 3 | J6.1 K3.COM RV3.1 |
| K3_DRV | 3 | K3.COIL2 LED_K3.K U2.14 |
| K3_NC | 2 | J6.3 K3.NC |
| K3_NO | 3 | J6.2 K3.NO RV3.2 |
| K4_COM | 3 | J7.1 K4.COM RV4.1 |
| K4_DRV | 3 | K4.COIL2 LED_K4.K U2.13 |
| K4_NC | 2 | J7.3 K4.NC |
| K4_NO | 3 | J7.2 K4.NO RV4.2 |
| K5_COM | 3 | J8.1 K5.COM RV5.1 |
| K5_DRV | 3 | K5.COIL2 LED_K5.K U2.12 |
| K5_NC | 2 | J8.3 K5.NC |
| K5_NO | 3 | J8.2 K5.NO RV5.2 |
| K6_COM | 3 | J9.1 K6.COM RV6.1 |
| K6_DRV | 3 | K6.COIL2 LED_K6.K U2.11 |
| K6_NC | 2 | J9.3 K6.NC |
| K6_NO | 3 | J9.2 K6.NO RV6.2 |
| LDO1 | 2 | LED_DO1.A R_LD1.2 |
| LDO2 | 2 | LED_DO2.A R_LD2.2 |
| LDO3 | 2 | LED_DO3.A R_LD3.2 |
| LDO4 | 2 | LED_DO4.A R_LD4.2 |
| LED_ERR | 2 | LED3.A R3.2 |
| LED_OK | 2 | LED2.A R2.2 |
| LED_PWR | 2 | LED1.A R1.2 |
| LK1 | 2 | LED_K1.A R_LK1.2 |
| LK2 | 2 | LED_K2.A R_LK2.2 |
| LK3 | 2 | LED_K3.A R_LK3.2 |
| LK4 | 2 | LED_K4.A R_LK4.2 |
| LK5 | 2 | LED_K5.A R_LK5.2 |
| LK6 | 2 | LED_K6.A R_LK6.2 |
| OPB_FB | 2 | U11.6 U11.7 |
| OW_BUS | 3 | D5.3 J14.2 R10.1 |
| P1_SIG | 4 | D_P1.K J12.2 R_F1.1 R_SH1.1 |
| P2_SIG | 4 | D_P2.K J13.2 R_F2.1 R_SH2.1 |
| RS_A | 5 | D4.1 J11.1 JP5.1 R9.1 U3.12 |
| RS_B | 5 | D4.2 J11.2 JP2.2 JP5.3 U3.13 |
| RS_DE | 2 | U3.5 U4.4 |
| RS_RO | 2 | R5.1 U3.3 |
| RS_TERM | 2 | JP2.1 R9.2 |
| RTC_OSCI | 2 | U6.1 Y1.1 |
| RTC_OSCO | 2 | U6.2 Y1.2 |
| SCL_I | 4 | R15.1 U9.6 U10.5 U12.10 |
| SDA_I | 4 | R14.1 U9.7 U10.4 U12.9 |
| SG | 44 | C7.2 C12.2 C13.2 C14.2 C16.2 C17.2 C18.2 C19.2 C_A1.2 C_A2.2 C_A3.2 D4.3 D6.A D_A1.A D_A2.A J11.3 J17.2 J17.5 JP3.2 JP4.2 PS1.4 R8.2 R12.2 R17.2 R_A1L.2 R_A2L.2 R_A3L.2 U3.9 U3.10 U3.11 U3.14 U3.15 U7.1 U8.2 U8.3 U9.5 U10.2 U10.6 U11.4 U11.5 U12.1 U12.2 U12.3 U12.7 |
| SW | 3 | D3.K L1.1 U1.2 |
| V12I | 7 | C12.1 C18.1 PS1.6 R12.1 R13.1 U7.3 U11.8 |
| V24 | 10 | C1.+ C2.1 C11.1 D1.K D2.K F2.1 F3.1 F4.1 PS1.1 U1.1 |
| V24_ENC | 2 | F4.2 J18.2 |
| V24_F | 2 | D1.A F1.2 |
| V24_LOOP | 3 | F2.2 J12.1 J13.1 |
| V24_OUT | 2 | F3.2 J16.1 |
| V5I | 11 | C7.1 C13.1 C16.1 C19.1 R7.2 R14.2 R15.2 U3.16 U7.2 U9.8 U12.8 |
| V5REF | 5 | C14.1 C17.1 R13.2 U8.1 U10.3 |
| VBAT | 2 | BT1.+ U6.3 |
| VIN24_RAW | 2 | F1.1 J10.1 |
| VREF33 | 4 | C8.1 C9.1 FB1.2 U5.8 |
