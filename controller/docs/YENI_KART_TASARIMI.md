# EV40 kontrol kartı — yeni kart tasarım önerisi

Durum: PCB hazır (DRC temiz), prototip üretimi bekleniyor, 2026-12-13.
Devre değerleri datasheet'lerdeki tipik uygulama devrelerine göre verildi.
Sahada denenmedi: ilk kartta `MONTAJ_VE_TEST.md` adımlarını uygulayın.

**Şema dosyaları:** [hardware/ev40_kart/](../hardware/ev40_kart/README.md).
Kesin bağlantı listesi `netlist.py`'dedir; bu belgedeki devre parçaları
özet niteliğindedir. Parça referansları (J10, U1, R_INnA ...) netlist ile
aynıdır.

## 1. Hedefler

1. **Yazılım değişmeden çalışsın.** Kart, Raspberry Pi'nin 40 pinli
   konnektörüne takılan bir taşıyıcı kart olacak. Bütün GPIO numaraları
   bugünkü `controller.yaml` ve `KULLANIM_KILAVUZU.md` ile aynı kalıyor.
2. **Pano içinde güvenilir çalışsın.** Girişler optokuplörle izole, röle
   çıkışları sabit klemensli. RS-485 hattı TVS ile korunuyor. 24 V besleme
   girişinde ters bağlantı ve aşırı gerilim koruması var.
3. **Sahada görülen sorunlar çözülsün:**
   - Pi yeniden başlayınca saati kayboluyordu (internet yoksa). Çözüm: RTC (PCF8523; Y7 ve öncesi DS3231).
   - Wi-Fi jumper'ının teması güvenilmezdi. Çözüm: kart üstünde sabit pin başlığı ve pull-up direnci.
   - Çıkış pinleri ilk sürüşe kadar tanımsız kalıyordu. Çözüm: sürücü girişlerinde pull-down; açılışta röleler kesin kapalı.
   - Basınç okuması 0.5 bar titriyordu. Çözüm: 12 bit ADC (MCP3202), RC filtre ve hassas şönt direnci.
   - MAX485'in yankısı ve DE/RE kontrolü belirsizdi. Çözüm: otomatik yönlü, yalıtımlı RS-485 devresi. Yankı korunduğu için mevcut `local_echo: true` ayarı aynen çalışır.
5. **Her marka sürücüyle çalışsın.** Modbus RTU profilleri (Yaskawa, ABB,
   Danfoss, Siemens, Schneider, INVT, Inovance, Mitsubishi, Fuji) ve
   Modbus'suz sürücüler için yalıtımlı klemens arayüzü (4.10).
4. **Parçalar Türkiye'den bulunsun.** Önerilen bütün parçalar Direnc.net,
   Robotistan, Özdisan, Motorobit, Robo90 veya SAMM'de listelenen parçalar.
   Stok ve fiyat sık değişiyor; sipariş öncesi kontrol edin.

## 2. Blok şeması

```
 24 VDC (pano) ──► [F1 sigorta + D1 ters kutup + TVS] ──► LM2596S-5.0 ──► 5 V ──► Pi Zero 2 W (40 pin)
                     │                                       │                      │ 3.3 V (Pi'den)
                     └──► 24 V döngü beslemesi ─► basınç       └──► röle bobinleri   ├─► MCP3202, PCF8523, TCA9555, opto çıkışları
                          sensörü (4-20 mA)

 Kumanda sinyalleri (A, B, D, C, I, yedek)   ──► 6 × PC817 opto ──► GPIO27, 22, 24, 23, 17, 16
 Basınç sensörü 4-20 mA ──► 150 Ω şönt + RC ──► MCP3202 CH0 ──► SPI0 CE0
 (yedek analog giriş)   ──► 150 Ω şönt + RC ──► MCP3202 CH1
 DS18B20 yağ sıcaklığı  ──► 4.7 kΩ pull-up  ──► GPIO4 (1-Wire)
 Sürücü Modbus RTU      ◄─► SM712 + bias/sonlandırma ◄─► CA-IS3082WX yalıtımlı (otomatik yön) ◄─► UART TX14/RX15
 Sürücü klemensleri     ◄─► AO 0-10 V / AI1-2 / 4 photoMOS / 3 AC opto ◄─► ISO1540 + TCA9555 (I2C)
 GPIO19, 18, 12, 20, 21, 13 ──► ULN2003A ──► 6 × ince röle (HF41F/5-ZS) ──► klemens (C / NO / NC)
 GPIO6 / GPIO5 ──► OK / HATA LED'leri
 GPIO26 ◄── Wi-Fi jumper (kart üstü pin başlığı)
 GPIO2 / GPIO3 (I2C1) ◄─► PCF8523 RTC + CR1220
```

## 3. GPIO eşlemesi

Bu eşleme mevcut yazılımla birebir aynı. Yeni olanlar en sonda.

| İşlev | BCM GPIO | Fiziksel pin | Yön | Kartta |
|---|---|---|---|---|
| Yukarı yavaş istek (A) | 27 | 13 | giriş | Opto IN1 |
| Yukarı hızlı istek (B) | 22 | 15 | giriş | Opto IN2 |
| Aşağı yavaş istek (D) | 24 | 18 | giriş | Opto IN3 |
| Aşağı hızlı istek (C) | 23 | 16 | giriş | Opto IN4 |
| Revizyon (I) | 17 | 11 | giriş | Opto IN5 |
| Yukarı valf | 19 | 35 | çıkış | Röle K1 |
| Aşağı valf 1 | 18 | 12 | çıkış | Röle K2 |
| Aşağı valf 2 | 12 | 32 | çıkış | Röle K3 |
| Alarm 1 | 20 | 38 | çıkış | Röle K4 |
| Alarm 2 | 21 | 40 | çıkış | Röle K5 |
| OK LED | 6 | 31 | çıkış | LED D_OK |
| HATA LED | 5 | 29 | çıkış | LED D_ERR |
| Wi-Fi jumper | 26 | 37 | giriş | JP1 |
| RS-485 TX / RX | 14 / 15 | 8 / 10 | UART | CA-IS3082WX (yalıtımlı) |
| SPI0 MOSI / MISO / SCLK / CE0 | 10 / 9 / 11 / 8 | 19 / 21 / 23 / 24 | SPI | MCP3202 |
| 1-Wire (DS18B20) | 4 | 7 | giriş/çıkış | J14 |
| Kuyu enkoderi A (HCPL-0601, ters) | 7 | 26 | giriş | J14 |
| **Yeni:** I2C1 SDA / SCL | 2 / 3 | 3 / 5 | I2C | PCF8523 0x68, TCA9555 0x20; ISO1540 üzerinden MCP4725 0x60, ADS1115 0x48 |
| **Yeni:** TCA9555 kesmesi | 25 | 22 | giriş | U13 INT (R19 10 kΩ) |
| **Yeni:** yedek giriş | 16 | 36 | giriş | Opto IN6 |
| **Yeni:** yedek çıkış | 13 | 33 | çıkış | Röle K6 |

`config.txt`'deki mevcut satırlar aynen kalır: `dtparam=spi=on`,
`dtoverlay=w1-gpio`, `dtoverlay=disable-bt`. Eklenecek satırlar: `dtparam=i2c_arm=on`
ve `dtoverlay=i2c-rtc,pcf8523`.

## 4. Devre blokları

### 4.1 Güç girişi (24 VDC)

| Ref | Parça | Değer | Not |
|---|---|---|---|
| J10 | 2EDG takmalı klemens, 5.08 mm, 2 pin | +24 V / 0 V | |
| F1 | Yavaş atan sigorta 5×20 + PCB yuvası | T 2 A | İsterseniz polyfuse (2 A tutma) |
| D1 | Schottky diyot SS54 (SMC) | 5 A / 40 V | Ters bağlantı koruması, seri |
| D2 | TVS SMBJ28A (SMB) | 28 V | +24 V ile 0 V arası, aşırı gerilim |

Dikkat: LM2596'nın mutlak maksimum giriş gerilimi 45 V. SMBJ28A darbede
yaklaşık 45 V'a kadar kıstırır, yani sınırda. SMBJ33A ise yaklaşık 53 V'a
çıkar ve regülatörü öldürebilir. Bulunursa 60 V'luk **LM2596HVS-5.0**
kullanın; aynı pin dizilimi, aynı devre. O zaman SMBJ33A de uygun olur.
| C1 | Elektrolitik | 470 µF / 50 V | LM2596 girişi |
| C2 | Seramik | 1 µF / 50 V X7R | |

Pano beslemesi 24 VAC ise bu blok yetmez. Önüne bir köprü diyot (ör. KBP206)
ve en az 1000 µF / 50 V kondansatör ekleyin. Hangisinin olduğunu sahada ölçün.

### 4.2 5 V regülatör (LM2596S-5.0)

LM2596 datasheet'indeki sabit 5 V uygulama devresi kullanılıyor:

| Ref | Parça | Değer |
|---|---|---|
| U1 | LM2596S-5.0 (TO-263-5) | 5 V / 3 A, giriş 4.5–40 V |
| L1 | Güç bobini (SMD, ≥ 3 A doyma) | 33 µH |
| D3 | Schottky SS54 | 5 A / 40 V (geri besleme diyotu) |
| C3 | Low-ESR elektrolitik | 220 µF / 16 V |
| C4 | Seramik | 10 µF / 16 V |

Pin bağlantısı: 1 = VIN, 2 = OUT → L1, 3 = GND, 4 = FB → 5 V çıkışı,
5 = ON/OFF → GND.

5 V'tan beslenenler: Pi (yaklaşık 0.6 A), 6 röle bobini (6 × 72 mA ≈ 0.45 A)
ve LED'ler. Toplam yaklaşık 1.2 A, LM2596 için rahat. U1'in altına geniş bir
bakır alan ve termal via'lar koyun.

Bunun yerine hazır bir LM2596 modülü de kullanılabilir (Robotistan / Direnc.net),
ama sabit kart montajı için entegre daha güvenilir.

3.3 V: Pi'nin kendi 3.3 V regülatöründen alınıyor. Bu rayın toplam yükü
50 mA'nın altında (MCP3202, MAX3485, PCF8523, opto pull-down'ları), bu yüzden
ayrı bir regülatöre gerek yok.

### 4.3 Kumanda giriş optoları (6 kanal, ×6 aynı devre)

```
 IN+ ──R_INnA──R_INnB──┬──►|── LED (gösterge) ──► PC817 anot
                       │                          PC817 katot ──► IN−
                       └── D_INn (1N4148) ters paralel PC817'nin LED'ine (AC ve ters bağlantı koruması)

 PC817 kollektör ── +3.3 V
 PC817 emiter ─────┬── GPIOx
                   ├── R_PDn 10 kΩ ── GND  (pull-down, aktif = yüksek)
                   └── C 4.7 µF ── GND     (AC için tutma, τ ≈ 47 ms)
```

- Mantık bugünküyle aynı: sinyal varken GPIO **yüksek** okunur. `gpio.py`'deki
  `PUD_DOWN` aynen çalışır.
- 4.7 µF kondansatör, AC sinyalde yarım dalgalar arasındaki boşluğu doldurur.
  Yazılımdaki 50 ms tarama ile birlikte titreşimi süzer.
- R_INnA (ve 230 V AC için R_INnB), kumanda sinyalinin gerilimine göre seçilir. LED akımı yaklaşık 5 mA:

| Sinyal gerilimi | R_INnA (+R_INnB) | Güç |
|---|---|---|
| 24 V DC/AC | 4.7 kΩ | 0.25 W |
| 48 V DC/AC | 10 kΩ | 0.5 W |
| 110 V DC/AC | 22 kΩ | 1 W |
| 230 V AC | 2 × 47 kΩ seri | 2 × 0.5 W |

- **Önemli:** Bu sahada aşağı yön bobinleri kumandadan doğrudan besleniyor.
  Kartın okuduğu sinyaller muhtemelen o bobin gerilimleri. Sinyal gerilimini
  sahada ölçüp R_INnA'yı ona göre takın.
- 110 V veya 230 V için giriş tarafı ile Pi tarafı arasında en az 6 mm
  creepage mesafesi bırakın, PC817'nin altına PCB'de yarık açın. PC817'nin
  izolasyonu 5000 Vrms; zayıf nokta PCB yerleşimi olur.

### 4.4 Röle çıkışları (6 kanal)

```
 GPIOx ──┬── ULN2003A IN (giriş direnci entegre içinde)
         └── 10 kΩ ── GND      (açılışta röle kesin kapalı)

 ULN2003A OUT ── röle bobini ── +5 V
 ULN2003A COM ── +5 V          (dahili serbest geçiş diyotları)
 Röle C / NO / NC ── 3 pinli klemens (5.08 mm)
 + her kanala LED + 1 kΩ (bobine paralel, "röle çekti" göstergesi)
```

- ULN2003A, 3.3 V lojikle doğrudan sürülebilir. Kanal başına 500 mA veriyor,
  7. kanal boşta kalıyor.
- Röle: HF41F/5-ZS (5 mm ince, Finder 34.51 uyumlu, plastik kapalı), 5 V
  bobin 147 Ω (~34 mA), 6 A / 250 VAC ve 6 A / 30 VDC (rezistif).
  **DC tarafı 30 V'a kadar anma değerli.** Valf bobinleri 48 V
  veya 110 V DC ise bu röle kontak açarken ark yapar. Bu durumda DC anma
  değeri yüksek bir röle seçin (ör. Finder 40 serisi) ya da valfi bir ara
  kontaktörle sürün.
- Endüktif yük (valf bobini) koruması: her kontağa bir koruma elemanı yeri
  bırakın. AC için 275 V varistör (S07K275, kartta yeri var, DNP) veya RC snubber (100 Ω + 100 nF
  X2). DC için bobinin uçlarına ters paralel diyot daha etkilidir.
- Bu sahada aşağı valfler kumandadan doğrudan sürülüyor. K2/K3 ancak
  kablolama karta alınırsa işe yarar. Ondan önce `"1"`/`"3"` sıralarının bu
  valfte ne yaptığını doğrulayın (bkz. `controller.yaml` yorumları).

### 4.5 RS-485 (her marka Modbus RTU) — otomatik yönlü, yalıtımlı

Şema: `sema/4_rs485.svg`.

```
 Pi TX (GPIO14) ──┬── U3 CA-IS3082WX DI (6)          Pi tarafı: VDDA 3V3, GNDA GND
     R6 10k→3V3   └── U4 74LVC1G04 ── DE (5)   (TX = 0 iken sür)
 /RE (4) ── GND         (alıcı hep açık → yankı; local_echo: true aynen)
 RO (3) ── R5 1 kΩ ── Pi RX (GPIO15)
 ═══════════ 5 kVrms yalıtım ═══════════        hat tarafı: VDDB V5I, GNDB SG
 A (12) ── JP5 1-2 ── R7 680 Ω ── V5I     (bias, iki köprü takılı = açık)
 B (13) ── JP5 3-4 ── R8 680 Ω ── SG
 A–B arası R9 120 Ω + JP2 (hat sonuysa takılı)
 A, B ── D4 SM712 ── SG
 Klemens J11: 1 A / 2 B / 3 SG (sürücünün RS-485 0 V / COM ucuna)
```

- **Neden yalıtımlı:** Sürücünün 0 V'u pano toprağından birkaç volt kayabilir
  ve sürücü çıkışında yüksek dv/dt var. Yalıtım bu farkı Pi'den uzak tutar.
  V5I/SG beslemesi sürücü arayüzüyle ortaktır (4.10).
- **CA-IS3082WX:** 0,5 Mbps, 5 kVrms, ISO3082 ile pin uyumlu. 115200 baud'da
  rahat; ISO3082 200 kbps'ye kadar çıkar ve yedek olarak takılabilir.
- **Bias:** Hattın yalnız bir noktasında açık olmalı. Sürücünün kendi bias'ı
  varsa (Danfoss, Siemens) JP5'i çıkarın.
- **Sahada doğrulayın:** İlk çalıştırmada `err.comm.crc` ve `warn.comm.tmo`
  sayaçlarını izleyin.

### 4.6 Basınç sensörü (4-20 mA) ve ADC

**Seçilen sensör: Element ELT-PT** (yerli, elementswitch.com) basınç
transmitteri. Sipariş: 0–100 bar göreceli, 4-20 mA 2 telli, G 1/4"
bağlantı. Katalog: besleme 10…36 VDC, doğruluk ≤ ±%0,2 FS (100 bar'da
±0,2 bar), 316L paslanmaz, IP65, DIN soket. Yük sınırı (Us − 10 V) / 0,02 A:
24 V'ta 700 Ω, kartın 150 Ω şöntü ve PTC'si rahatça sığar.

Mevcut kalibrasyon (`factor 0.11314`, `offset -24.47`, 0 bar'da raw ≈ 216),
3.3 V referans varsayılırsa yaklaşık 170 Ω şöntlü, 0–100 bar aralığında
4-20 mA'lık bir sensöre uyuyor. Bu bir çıkarım; sensör etiketine bakarak
doğrulayın. Yeni kartta:

```
 +24 V ── F2 PTC 50 mA ── J12-1 (+24V) ── sensör ── J12-2 (SIG)
 J12-2 (SIG) ──┬── R_SH1 150 Ω %0.1 25 ppm ── GND      (20 mA → 3.00 V)
             └── 1 kΩ ──┬── MCP3202 CH0
                        ├── 100 nF ── GND          (RC ≈ 0.1 ms, gürültü filtresi)
                        └── BAT54S → 3.3 V / GND  (aşırı gerilim kıskacı)
 J12-2 (SIG) ── TVS SMAJ5.0A ── GND                   (kablo yolu ESD/darbe)

 MCP3202: VDD/VREF ── ferrit boncuk ── 3.3 V, 10 µF + 100 nF
          CS ── GPIO8 (CE0), CLK ── GPIO11, DIN ── GPIO10, DOUT ── GPIO9
 CH1: aynı devre, yedek 4-20 mA girişi (ikinci sensör veya ileride kullanım için)
```

- 150 Ω şönt ile 20 mA = 3.00 V, 22 mA'lık sensör aşımı = 3.3 V. ADC sınırı aşılmıyor.
- **MCP3202 (12 bit), MCP3002 (10 bit) yerine:** Çözünürlük 4 kat artıyor
  (0–100 bar'da yaklaşık 0.03 bar/sayım). İki entegre aynı aileden ve aynı SPI
  bağlantısını kullanıyor, ama komut biçimi farklı. Bu yüzden `io/adc.py`'ye
  küçük bir `Mcp3202Backend` eklemek ve `factor`/`offset`'i yeniden kalibre
  etmek gerekiyor.
- Yazılımı hiç değiştirmemek isterseniz aynı footprint'e MCP3002 de
  takılabilir (ikisi de DIP-8/SOIC-8, aynı pin dizilimi: 1 CS, 2 CH0,
  3 CH1, 4 VSS, 5 DIN, 6 DOUT, 7 CLK, 8 VDD).
- 3.3 V'u referans olarak kullanmak ucuz ama gürültülü. Daha iyi doğruluk
  için ayrı bir referans (ör. 3.0 V ya da 2.5 V referans entegresi)
  düşünülebilir. Şönt değerini de buna göre küçültün.

### 4.7 Yağ sıcaklığı (DS18B20)

```
 J14: 3.3 V / DATA / 0V (3 pin klemens; yalnız DS18B20)
 J18: 0V / +24V / A (3 pin klemens; kuyu enkoderi, ayrı soket)
 DATA ── GPIO4,  4.7 kΩ pull-up → 3.3 V
 DATA ── ESD diyot (ör. BAT54S → 3.3 V / GND), 100 Ω seri
```

Su geçirmez, paslanmaz uçlu prob kullanın (Direnc.net / Robo90 / Özdisan;
1–5 m). Uzun kabloda pull-up'ı 2.2 kΩ'a düşürmek gerekebilir.

### 4.8 RTC (PCF8523)

DS3231 (~6 $, "extended" ve stoğu az) yerine NXP PCF8523T (~0,8 $) +
32.768 kHz kristal (12,5 pF). Doğruluk ±20 ppm (günde ~2 s); kayıt saati
için yeterli.

```
 PCF8523T (SO-8): VDD ── 3.3 V, VBAT ── CR1220 yuvası (Keystone 3000)
 OSCI/OSCO ── Y1 32.768 kHz (dış kondansatör yok; yük kapasitesi çipte)
 SDA ── GPIO2, SCL ── GPIO3   (Pi'nin dahili 1.8 kΩ pull-up'ları yeterli)
 INT1/CLKOUT: boşta. Adres 0x68.
```

`config.txt`: `dtparam=i2c_arm=on` ve `dtoverlay=i2c-rtc,pcf8523`.
PCF8523 pile geçişi fabrikada kapalı gelir (Control_3 PM=111). Pil
takıldıktan sonra bir kez açın: `sudo i2cset -f -y 1 0x68 0x02 0x00`
(pil takılı kaldıkça ayar korunur). Ardından
`fake-hwclock` paketini kaldırın. Böylece Pi internetsiz yeniden başlasa da
saat doğru kalır ve log'lardaki zaman damgaları güvenilir olur.

Y7 ve öncesi kartlarda DS3231 vardı (`dtoverlay=i2c-rtc,ds3231`).

### 4.9 Göstergeler, Wi-Fi jumper, Pi bağlantısı

- OK LED: GPIO6 → 470 Ω → yeşil LED → GND. HATA LED: GPIO5 → 470 Ω → kırmızı LED → GND.
- Ayrıca: 5 V güç LED'i (2.2 kΩ), her giriş için opto LED'i, her röle için röle LED'i.
- Wi-Fi jumper: GPIO26 → 2 pinli 2.54 mm başlık → GND, 10 kΩ pull-up → 3.3 V.
  Jumper kart üzerinde sabit duruyor; eski kablolu bağlantıdaki temas sorunu ortadan kalkıyor.
- Pi bağlantısı: 2×20 dişi pin başlığı. Pi Zero 2 W, Pi 3 ve Pi 4 ile uyumlu.
  Pi'yi 4 adet M2.5 aralayıcıyla sabitleyin.

### 4.10 Sürücü arayüzü (her marka) — yalıtımlı analog + kuru kontak

Şemalar: `sema/7_surucu_analog.svg`, `sema/8_surucu_dijital.svg`.
Modbus'ı olmayan veya klemensle sürülmesi istenen sürücüler için. Yazılım:
`drives/terminal.py` (klemens modu). Bağlantı örnekleri:
`docs/SURUCU_REGISTERLERI.md` 6. bölüm.

**Yalıtımlı besleme (SG tarafı):**
24 V ── PS1 B2412S-2WR3 (1,5 kV) ── V12I ── U7 AMS1117-5.0 ── V5I.
V12I ── R13 1,2 kΩ ── U8 LM4040 5,000 V (%0,1) ── V5REF (DAC referansı).
R12 1 kΩ, PS1'in %10 minimum yükünü sağlar.

**I2C:** U9 ISO1540, GPIO2/3'ü yalıtır. Sürücü tarafında MCP4725 (0x60) ve
ADS1115 (0x48) var. Pi tarafındaki TCA9555 (0x20) ve PCF8523 (0x68) aynı bus'ta.

| İşlev | Devre | Klemens |
|---|---|---|
| AO 0-10 V (frekans referansı) | U10 MCP4725 (0-5 V, V5REF) → U11 OPA2171 ×2, R18 100 Ω, D6 SMAJ12A | J17-1 AO, J17-2 SG |
| AI1 / AI2 0-10 V (sürücünün analog çıkışı) | 100k/47k %0,1 bölücü + 100 nF → ADS1115 AIN0/AIN1; SMAJ12A | J17-3, J17-4, J17-5 SG |
| AI1/AI2 0-20 mA | JP3/JP4 takılı: 499 Ω %0,1 yük | aynı |
| AO geri okuma | AO → bölücü → AIN2 (kalibrasyon: `kart_testi`) | — |
| DO1-DO4 kuru kontak (RUN, yön, hız, RST) | TCA9555 P0.0-0.3 → 220 Ω → AQY212GS photoMOS, SMAJ33CA, mavi LED | J15 1-8 (DOnA/DOnB) |
| DI1-DI3 (arıza, hazır, STO geri bildirimi) | 2,2 kΩ 0,5 W → LTV-814S AC opto → TCA9555 P1.0-1.2 | J16 3-8 |
| Kuru kontaklar için +24 V | F3 PTC 200 mA | J16-1 +24V, J16-2 0V |

- **photoMOS:** 60 V, 0,5 A AC/DC, yönsüz. Sürücünün NPN veya PNP
  (sink/source) dijital girişine fark etmeden bağlanır.
- **AC opto girişleri:** Kutup fark etmez. 24 V'ta ~10 mA, sürücü rölelerinin
  minimum kontak yükü için yeterli. IN1 arıza girişi fail-safe çalışır:
  kapalı = sağlam.
- **Yalıtım mesafesi:** SG ile Pi tarafı arasında DRC kuralıyla en az 2,5 mm
  (24 V fonksiyonel yalıtım). Yalıtım şeridi PS1, U3 ve U9'un gövdesi altından
  geçer.

## 5. Malzeme listesi (BOM)

Fiyatlar 2026-12 aramalarında görülen KDV dahil değerler. "—" olanların
fiyatını mağazada kontrol edin. Stoklar sık değişiyor.

| # | Parça | Adet | Nereden | Görülen fiyat |
|---|---|---|---|---|
| 1 | Raspberry Pi Zero 2 W (header'lı: Zero 2 WH) | 1 | [Robotistan](https://www.robotistan.com/raspberry-pi-zero-2w), [Direnc.net](https://www.direnc.net/raspberry-pi-zero-2-w), [Robo90 WH](https://www.robo90.com/raspberry-pi-zero-2-wh) | 984–1.607 TL (stok değişken) |
| 2 | LM2596S-5.0 (TO-263-5) | 1 | [Direnc.net](https://www.direnc.net/lm2596s-50nopb-5v-3a-smd-voltaj-regulatoru-en), [Motorobit](https://www.motorobit.com/lm2596s-5v-smd-dpak-2-voltage-regulator) | — |
| 3 | 33 µH güç bobini (≥ 3 A) | 1 | Direnc.net / Özdisan | — |
| 4 | SS54 Schottky | 2 | Direnc.net / Özdisan | — |
| 5 | SMBJ28A TVS (LM2596HV ile: SMBJ33A) | 1 | Özdisan ([SMBJ33A sayfası](https://www.ozdisan.com/guc-yari-iletkenleri/diyot-modul-diyot-dogrultucular/tvs-diyotlar/SMBJ33A)) | — |
| 6 | 470 µF/50 V, 220 µF/16 V low-ESR, 10 µF, 1 µF, 100 nF | takım | Direnc.net | — |
| 7 | Sigorta yuvası 5×20 + T 2 A sigorta | 1 | Direnc.net | — |
| 8 | PC817 optokuplör (DIP-4 veya SOP-4) | 6 | [Robotistan](https://www.robotistan.com/pc817-ltv817-dip4-optocoupler), [Direnc.net](https://www.direnc.net/pc817-sop4-smd-transistor-cikisli-optokuplor-entegresi-en), [Motorobit](https://www.motorobit.com/pc817-optocoupler-ic-dip-4) | — |
| 9 | 1N4148, 4.7 kΩ (veya sinyal gerilimine göre), 10 kΩ, 4.7 µF | 6'şar | Direnc.net | — |
| 10 | ULN2003A (DIP-16 veya SOIC-16) | 1 | [Robotistan SOIC](https://www.robotistan.com/uln2003-so16), [Motorobit DIP](https://www.motorobit.com/uln2003-dip16-integrated) | 14–18 TL |
| 11 | HF41F/5-ZS ince röle (LCSC C91698) | 6 | JLC dizgi | — |
| 12 | S10K275 varistör veya RC snubber (opsiyonel) | 6 | Direnc.net | — |
| 13 | CA-IS3082WX (SOIC-16W, yalıtımlı RS-485; yedek ISO3082DW) | 1 | JLC dizgi (LCSC numarası `pcb/jlc_export.py`'de) | — |
| 14 | 74LVC1G04 (SOT-23-5) | 1 | Özdisan | — |
| 15 | SM712 TVS (SOT-23) | 1 | [Özdisan](https://www.ozdisan.com/en/p/tvs-diodes-386/semtech-sm712-tct-349782) | — |
| 16 | 120 Ω, 680 Ω ×2, 2 pin jumper | 1 takım | Direnc.net | — |
| 17 | MCP3202 (DIP-8 / SOIC-8) | 1 | [Direnc.net](https://www.direnc.net/mcp3202-dip8-analog-dijital-cevirici-entegre-en), [Özdisan](https://www.ozdisan.com/entegre-devreler-ics/interface-entegreleri/ic-analogdan-dijitale-donusturucu-entegreler/MCP3202-BIP) | — |
| 18 | 150 Ω %0.1 şönt direnci | 2 | Özdisan | — |
| 19 | BAT54S, SMAJ5.0A, ferrit boncuk, PTC 50 mA | 2'şer | Özdisan / Direnc.net | — |
| 19b | Basınç transmitteri Element ELT-PT, 0–100 bar, 4-20 mA 2 telli, G 1/4" | 1 | Element (elementswitch.com) | teklif alınacak |
| 20 | DS18B20 su geçirmez prob | 1 | [Direnc.net](https://www.direnc.net/ds18b20-sicaklik-sensoru-su-gecirmez), [Robo90](https://www.robo90.com/ds18b20-sicaklik-sensoru-su-gecirmez-2-metre), [Özdisan](https://ozdisan.com/maker-urunleri/arduino/arduino-urunleri/DS18B20-THERMAL-PROBE) | — |
| 21 | PCF8523T (SO-8) + 32.768 kHz kristal + CR1220 yuvası | 1 | JLC montajında (C2651516, C97606, C238097) | ~1 $ |
| 22 | 2EDG takmalı klemens 5.08 mm (2/3/4/6 pin, erkek + dişi) | ~12 | [Özdisan](https://ozdisan.com/konnektor-ve-baglanti-elemanlari/klemensler/gecmeli-klemensler/2edgk-5-08-06p-14-00ch) | — |
| 23 | 2×20 dişi pin başlığı, M2.5 aralayıcılar | 1 | Direnc.net | — |
| 24 | LED'ler (yeşil/kırmızı/sarı), 470 Ω / 1 kΩ / 2.2 kΩ | ~16 | Direnc.net | — |
| 25 | Sürücü arayüzü: B2412S-2WR3, AMS1117-5.0, LM4040-5.0, ISO1540, MCP4725, OPA2171, ADS1115, TCA9555, 4 × AQY212GS, 3 × LTV-814S | 1 takım | JLC dizgi; tam liste `pcb/out/jlc/ev40_kart_BOM_JLC.csv` | — |

Pi dışındaki parçaların toplamını bu aramalardan çıkaramadım; fiyatların
çoğu sayfalarda görünmüyordu. Sepeti oluşturunca toplamı görürsünüz.

**Dizgili üretim (JLCPCB):** Bütün 90 BOM satırının LCSC numarası
`hardware/ev40_kart/pcb/jlc_export.py` içinde. Numaraların doğrulaması:
`docs/arastirma/parcalar_lcsc.md`. Sipariş adımları:
`hardware/ev40_kart/MONTAJ_VE_TEST.md`.

## 6. PCB notları

- 4 katmanlı, 180 × 100 mm (ilk sürüm 215 × 155 mm, 2 katman: `pcb/arsiv_215x155/`),
  1.6 mm, 1 oz bakır. Yer kazancı: 5 mm ince röleler (HF41F), düşük gerilim
  klemenslerinde 3,81 mm adım, CR1220 pil. Röle, giriş ve 24 V klemensleri
  230 V nedeniyle 5,08 mm kaldı. Pano içine M3
  aralayıcıyla montaj. KiCad dosyası: `hardware/ev40_kart/pcb/`; tamamı
  `run_all.sh` ile üretilir (yerleşim, Freerouting, DRC, gerber, 3D).
- Son DRC: 0 hata, 0 bağlantısız. Kalan uyarılar yalnız serigrafi çakışması.
- Sürücü arayüzü ve RS-485'in yalıtımlı tarafı (SG) sol üstte toplanır.
  Pi tarafına en az 2,5 mm mesafe DRC kuralıyla zorlanır.
- Yerleşim bölgeleri: (1) güç girişi ve regülatör, (2) röleler ve klemensleri
  bir kenarda, (3) opto girişleri karşı kenarda, (4) RS-485 ve analog
  bölüm Pi'ye yakın, rölelerden uzak.
- Röle kontak tarafı ile düşük gerilim tarafı arasında en az 6 mm
  creepage bırakın, gerekirse yarık açın. 230 V sinyal girişi kullanılacaksa
  opto bölümüne de aynısı uygulanır.
- Analog toprak (şönt, MCP3202) tek noktadan ana toprağa bağlanmalı. Röle
  dönüş akımları ADC toprağının üzerinden geçmemeli.
- Üretim: JLCPCB veya PCBWay Türkiye'ye gönderim yapıyor. SMD dizgi de
  yaptırılabilir. Türkiye içinde de PCB üreten firmalar var.
- Prototip için önce DIP parçalı (PC817 DIP-4, ULN2003 DIP-16, MCP3202
  DIP-8) bir sürüm elde lehimlemesi kolaylaştırır.

## 7. Yazılım tarafında gerekenler

| Değişiklik | Gerekli mi | İş |
|---|---|---|
| GPIO numaraları | Hayır | Aynı kalıyor |
| RS-485 | Hayır | Otomatik yön + yankı; `local_echo: true` aynen |
| Sürücü markası | Arayüzden seçilir | `drives/profiles.py` (Modbus) veya `terminal` (klemens). Kurulum adımları web arayüzünde |
| Kart testi | İlk açılışta | `python3 -m ev40ctl.kart_testi`: I2C taraması, AO kalibrasyonu, kontak testi (`--cikislar`) |
| MCP3202 desteği | MCP3202 takılırsa evet | `io/adc.py`'ye `Mcp3202Backend` ekle, `factor`/`offset`'i yeniden kalibre et |
| Basınç sensörü (ELT-PT) | Evet | `factor`/`offset`'i yeni sensöre göre kalibre et (0 bar + manometreyle bir basınç noktası) |
| Çıkışları açılışta kapatmak | Önerilir | `main.py` açılışta 19/18/12/20/21/13'e 0 yazsın (donanımdaki pull-down'a ek güvence) |
| RTC | Evet | `config.txt`'ye iki satır ekle, `fake-hwclock`'u kaldır |
| Yedek giriş/çıkış (GPIO16/13) | Hayır | İhtiyaç olunca `controller.yaml`'a eklenir |

## 8. Açık sorular (tasarımı kesinleştirmeden önce sahada ölçün)

1. Kumandanın A/B/C/D/I sinyallerinin gerilimi ve türü (24 V DC mi, valf
   bobini gerilimi mi, AC mi). Optokuplör giriş direnci R_INnA buna göre seçilecek.
2. Valf bobinlerinin gerilimi ve AC/DC olması. Röle seçimi ve kontak
   koruması buna bağlı.
3. Panoda 24 VDC besleme var mı ve ne kadar akım verebiliyor? Kart 24 V'tan
   yaklaşık 0.35 A çeker, basınç sensörü döngüsüyle birlikte 0.4 A.
4. Valf bloğundaki manometre ağzı: G1/4 mü, 1/4 NPT mi? Çalışma basıncı
   (boş/dolu kabin) ve emniyet valfi ayarı: 100 bar'lık sensör yeterli mi?
5. Sürücü ile pano arasında RS-485 hattı ne kadar uzun? Hat sonu
   sonlandırmasını (JP2) ve bias'ı (JP5) buna göre ayarlayın.
