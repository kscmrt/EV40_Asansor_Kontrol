# EV40-PRO Y19 — Endüstriyel Donanım, Elektrik ve Saha Bağlantı Kılavuzu

**Doküman No:** `DOC-EV40-HW-Y19` · **Revizyon:** `Y19 (200 × 115 mm · 4 Katman · 279 Parça · 210 Net)` · **Standartlar:** `EN 81-20/50 · IEC 60664-1 · CiA 417`

---

## İçindekiler

1. [Teknik Özellikler, İzolasyon ve Kablo Standardı](#1-teknik-özellikler-i̇zolasyon-ve-kablo-standardı)
2. [Kart Yerleşimi ve Pin 1 Referanslı Klemens Haritası](#2-kart-yerleşimi-ve-pin-1-referanslı-klemens-haritası-y19)
3. [Elektrik, Güç Beslemesi (J10, J20) ve Bobin Bağlantıları](#3-elektrik-güç-beslemesi-j10-j20-ve-bobin-bağlantıları)
4. [Asansör Kumanda Panosu Sinyalleri (J2, J3, J21)](#4-asansör-kumanda-panosu-sinyalleri-j2-j3-j21)
5. [DIP Anahtarlar (SW_DRV ve SW_CFG) — Kesin Kullanım Rehberi](#5-dip-anahtarlar-sw_drv-ve-sw_cfg--kesin-kullanım-rehberi)
6. [Frekans İnvertörü (Sürücü) Kablo-Kablo Bağlantıları](#6-frekans-i̇nvertörü-sürücü-kablo-kablo-bağlantıları)
7. [Hidrolik Valf Bloğu Bağlantıları & Bucher DELCON Dönüşümü](#7-hidrolik-valf-bloğu-bağlantıları--bucher-delcon-dönüşümü)
8. [Sensörler, Kuyu Enkoderi, Debimetre ve OLED Bağlantıları](#8-sensörler-kuyu-enkoderi-debimetre-ve-oled-bağlantıları)
9. [LED Göstergeleri, Hata Kodları ve Sigorta (F1–F6) Matrisi](#9-led-göstergeleri-hata-kodları-ve-sigorta-f1f6-matrisi)
10. [İlk Enerji Verme & Multimetre Doğrulama Prosedürü](#10-i̇lk-enerji-verme--multimetre-doğrulama-prosedürü)
11. [Mekanik Montaj ve Pano İçi Ölçüler](#11-mekanik-montaj-ve-pano-i̇çi-ölçüler)

---

## 1. Teknik Özellikler, İzolasyon ve Kablo Standardı

| Parametre | Değer / Standart | Açıklama |
| :--- | :--- | :--- |
| Kart Beslemesi (`J10`) | `24 V DC` (±%15), maks. `2 A` (`F1`) | Emniyet devresi **öncesinden** sürekli (7/24) beslenir. |
| Bobin Beslemesi (`J20`) | `24–230 V AC/DC`, maks. `5 A` (`F5`) | Pano **emniyet devresi çıkışından** beslenir (EN 81-20). |
| Yüksek Gerilim İzolasyonu | `5,0 mm` boşluk (IEC 60664-1) | Üst röle/şebeke bölgesi ile düşük gerilim lojik tarafı arasında. |
| Sürücü Tarafı İzolasyonu | `2,5 kV` galvanik izolasyon (`SG`) | `J11` (RS-485) ve `J17` (0–10 V) tamamen yalıtımlıdır. |
| Röle Kontak Kapasitesi | `6 A / 250 V AC` (`J4–J9`) | `J4–J6` varistörlü (`RV1–RV3`); `J7–J9` C/NO/NC kuru kontak. |
| Oransal PWM Çıkışı (`J22`) | 2× `24 V DC / 2,5 A` (`F6 5A`) | 50–1500 Hz, `INA180A1` bobin akım geri beslemeli. |

> **TEHLİKE:** `J2, J3, J21` ve `J4–J9, J20` klemensleri **230 V AC** taşıyabilir. Enerji kesilmeden dokunmayın, IP20 koruma kapağı kullanın ve Pi Zero 2 W'yi yalnızca **naylon M2.5 vida** (`H5–H8`) ile sabitleyin.

### Kablo Kesiti, Ekranlama ve Sıkma Torku

| Devre Grubu | Klemensler | Önerilen Kablo | Sıkma Torku | Ekranlama |
| :--- | :--- | :--- | :--- | :--- |
| Güç & Bobin (5,08 mm) | `J10, J20, J4–J9, J22` | `0,75–1,5 mm²` çok telli + yüksük | `0,5 Nm` | Gerekmez |
| Kumanda Girişleri (5,08 mm) | `J2, J3, J21` | `0,50–0,75 mm²` çok telli + yüksük | `0,5 Nm` | Gerekmez |
| RS-485, CAN, Analog (3,81 mm) | `J11, J17, J23, J24` | `0,25–0,50 mm²` ekranlı bükülü çift | `0,25 Nm` | **Tek uçtan** `SG` veya PE baraya |
| Sensör, Enkoder, G/Ç (3,81 mm) | `J12–J16, J18` | `0,25–0,50 mm²` ekranlı kablo | `0,25 Nm` | Tek uçtan `0V/PE` |

---

## 2. Kart Yerleşimi ve Pin 1 Referanslı Klemens Haritası (Y19)

| Üst Yüz (Y19) | Alt Yüz (Y19) |
| :---: | :---: |
| ![Üst Yüz](images/hw_kart_ust.png) | ![Alt Yüz](images/hw_kart_alt.png) |
| **3B İzometrik** | **Yan Profil** |
| ![3B İzometrik](images/hw_kart_izometrik.png) | ![Yan Profil](images/hw_kart_yan.png) |

| Kenar | Klemens | Pin 1 (▷) | Pin 2 | Pin 3 | Pin 4 | Pin 5–8 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Üst | `J20 BOBİN` | `+/L` | `-/N` | — | — | — |
| Üst | `J4 VALF1/A3` | `ÇIK` (K1 NO) | `-/N` | — | — | — |
| Üst | `J5 AŞAĞI 1` | `ÇIK` (K2 NO) | `-/N` | — | — | — |
| Üst | `J6 AŞAĞI 2` | `ÇIK` (K3 NO) | `-/N` | — | — | — |
| Üst | `J7–J9` | `C` | `NO` | `NC` | — | — |
| Sağ | `J10 24VDC` | `+24V` | `0V` | — | — | — |
| Sağ | `J22 PWM` | `+24` (P1+) | `P1-` | `+24` (P2+) | `P2-` | — |
| Sağ | `J23 CAN` | `H` | `L` | `GND` | — | — |
| Sağ | `J24 HALL` | `+5V` | `SIG` | `0V` | — | — |
| Sol | `J11 RS485` | `A+` | `B-` | `SG` | — | — |
| Sol | `J17 ANALOG` | `AO` | `SG` | `AI1` | `AI2` | `5: SG` |
| Sol | `J15 KOMUT` | `Ç4+` | `Ç4-` | `Ç5+` | `Ç5-` | `5–6: Ç6± · 7–8: Ç7±` |
| Alt | `J16 DURUM` | `+24V` | `0V` | `G2+` | `G2-` | `5–6: G3± · 7–8: G4±` |
| Alt | `J2 YUKARI` | `A+` | `A-` | `B+` | `B-` | — |
| Alt | `J3 AŞAĞI` | `C+` | `C-` | `D+` | `D-` | — |
| Alt | `J21 REV/G1` | `I+` | `I-` | `G1+` | `G1-` | — |
| Alt | `J14 SICAKLIK` | `3V3` | `DAT` | `0V` | — | — |
| Alt | `J18 ENKODER` | `+24V` | `A` | `B` | `0V` | — |
| Alt | `J13 / J12` | `+24V` | `SIG` | `0V` | — | — |
| İç | `J19 OLED` | `GND` | `3V3` | `SCL` | `SDA` | — |

---

## 3. Elektrik, Güç Beslemesi (J10, J20) ve Bobin Bağlantıları

| Kaynak (Pano) | Hedef (Kart Klemensi & Pin) | Kablo | Önemli Kural |
| :--- | :--- | :--- | :--- |
| MeanWell `HDR-30-24 (+V)` / Pano +24 V | `J10 · Pin 1 (+24V)` | Kırmızı `1,0 mm²` | Emniyet devresi **öncesinden** alınır. |
| MeanWell `HDR-30-24 (-V)` / Pano 0 V | `J10 · Pin 2 (0V)` | Mavi `1,0 mm²` | `F1 (2 A)` korumalı. |
| Pano Emniyet Devresi Çıkışı (`+/L`) | `J20 · Pin 1 (+/L)` | Kahverengi `1,5 mm²` | Kapı/Acil Stop'ta kesilmelidir. |
| Pano Ortak Nötr / 0 V (`-/N`) | `J20 · Pin 2 (-/N)` | Mavi `1,5 mm²` | `J4, J5, J6` Pin 2 ile ortaktır. |
| Yukarı / A3 · Aşağı Hızlı · Aşağı Yavaş | `J4 / J5 / J6 · Pin 1 (ÇIK) & Pin 2 (-/N)` | 2× `1,0 mm²` | `110/180 V DC` bobinlerde valf ucuna ters paralel `1N4007` diyot takın (katot `|` → `+`). |

---

## 4. Asansör Kumanda Panosu Sinyalleri (J2, J3, J21)

| Pano Çıkışı | Kart Klemensi & Pin | Giriş LED'i | Görev / GPIO |
| :--- | :--- | :--- | :--- |
| Yukarı Yavaş | `J2 · Pin 1 (A+)` & `Pin 2 (A-)` | `LED_IN1` (Sarı) | Yukarı yavaş (GPIO27) |
| Yukarı Hızlı | `J2 · Pin 3 (B+)` & `Pin 4 (B-)` | `LED_IN2` (Sarı) | Yukarı hızlı (GPIO22) |
| Aşağı Hızlı | `J3 · Pin 1 (C+)` & `Pin 2 (C-)` | `LED_IN3` (Sarı) | Aşağı hızlı (GPIO23) |
| Aşağı Yavaş | `J3 · Pin 3 (D+)` & `Pin 4 (D-)` | `LED_IN4` (Sarı) | Aşağı yavaş (GPIO24) |
| Revizyon | `J21 · Pin 1 (I+)` & `Pin 2 (I-)` | `LED_IN5` (Sarı) | Revizyon (GPIO17) |
| Programlı Giriş 1 | `J21 · Pin 3 (G1+)` & `Pin 4 (G1-)` | `LED_IN6` (Sarı) | Programlanabilir (GPIO16) |

---

## 5. DIP Anahtarlar (SW_DRV ve SW_CFG) — Kesin Kullanım Rehberi

### `SW_DRV` (5'li DIP — Sol Üst, Sürücü Tarafı)
- **1 (`120R`):** ON → `J11` A+/B- arasına `120 Ω` sonlandırma direnci bağlar. (Tek sürücüde **ON**)
- **2 (`BIAS+`) & 3 (`BIAS-`):** ON → `A+/B-` hattını `680 Ω` ile polarlar. (Tek sürücüde **ON**)
- **4 (`mA1`) & 5 (`mA2`):** OFF → `J17 AI1/AI2` **0–10 V**; ON → `499 Ω` yükle **0–20 / 4–20 mA** okur (örn. Danfoss).

### `SW_CFG` (2'li DIP — Alt Orta, Pi Tarafı)

| 1 (AP) | 2 (TEL) | Kart Davranışı |
| :--- | :--- | :--- |
| OFF | OFF | Wi-Fi kapalı (EN 12015/12016 sıfır RF emisyonu) |
| **ON** | OFF | `ev40-ap` erişim noktası açık (`192.168.4.1:8080`) |
| OFF | **ON** | Kayıtlı Wi-Fi / Telefon Hotspot + Tailscale aktif |
| ON | ON | `ev40-ap` öncelikli servis modu |

---

## 6. Frekans İnvertörü (Sürücü) Kablo-Kablo Bağlantıları

| Kart (`J11`) | Yaskawa GA700/L1000H | ABB ACS580/380 | Delta C2000+ | Danfoss FC302 |
| :--- | :--- | :--- | :--- | :--- |
| `Pin 1 (A+)` | `D+` | `D+` | `SG+` | `68 (+)` |
| `Pin 2 (B-)` | `D-` | `D-` | `SG-` | `69 (-)` |
| `Pin 3 (SG)` | `IG` | `DGND` | `GND` | `61` |

**Analog / Klemens (Opsiyonel):** `J17 Pin 1 (AO)` → `A1/AI1/AVI/53`, `J17 Pin 2 (SG)` → `AC/AGND/ACM/55`, `J15 Pin 1-2 (Ç4)` → `RUN (S1/DI1/MI1/18)`, `J15 Pin 7-8 (Ç7)` → `RST`, `J16 Pin 1 (+24V)` → `MA`, `MB` → `J16 Pin 3 (G2+)`, `J16 Pin 4 (G2-)` ↔ `J16 Pin 2 (0V)`.

---

## 7. Hidrolik Valf Bloğu Bağlantıları & Bucher DELCON Dönüşümü

| DELCON / NTA-1/2 | EV40-PRO Y19 Klemens & Pin | Açıklama |
| :--- | :--- | :--- |
| `K1` / `K2` | `J2 Pin 3-4 (B±)` / `J2 Pin 1-2 (A±)` | Yukarı Hızlı / Yavaş |
| `K3` / `K4` | `J3 Pin 1-2 (C±)` / `J3 Pin 3-4 (D±)` | Aşağı Hızlı / Yavaş |
| `K5` / `K6–K8` | `J21 Pin 1-2 (I±)` / `J21 Pin 3-4 (G1±)` | Revizyon / Ara Hız |
| PWM Bobinler | `J22 Pin 1-2 (+24/P1-)` & `Pin 3-4 (+24/P2-)` | 2× Oransal PWM (`F6 5A`) |
| `IWK-1` | `J24 Pin 1 (+5V) · Pin 2 (SIG) · Pin 3 (0V)` | Hall / 0–10 V sürgü geri besleme |
| `18–17a/b` | `J7 Pin 1 (C) · Pin 2 (NO) · Pin 3 (NC)` | Arıza rölesi |

---

## 8. Sensörler, Kuyu Enkoderi, Debimetre ve OLED Bağlantıları

- **2 Telli 4–20 mA (`J12 / J13`):** `(+)` → `Pin 1 (+24V)`, `(−)` → `Pin 2 (SIG)`, `Pin 3` **BOŞ**.
- **3 Telli 4–20 mA (`J12 / J13`):** `V+` → `Pin 1 (+24V)`, `Out` → `Pin 2 (SIG)`, `GND` → `Pin 3 (0V)`.
- **DS18B20 (`J14`):** Kırmızı → `Pin 1 (3V3)`, Sarı/Beyaz → `Pin 2 (DAT)`, Siyah/Mavi → `Pin 3 (0V)`.
- **24 V HTL Enkoder / Debimetre (`J18`):** `Pin 1 (+24V)`, `Pin 2 (A)`, `Pin 3 (B)`, `Pin 4 (0V)`.
- **OLED I2C (`J19`):** `1: GND`, `2: 3V3`, `3: SCL`, `4: SDA`.

---

## 9. LED Göstergeleri, Hata Kodları ve Sigorta (F1–F6) Matrisi

- `LED1` (Yeşil): 5 V besleme · `LED2` (Yeşil): Sistem OK · `LED3` (Kırmızı): **1** Sıcaklık, **2** Basınç, **3** RS-485, **4** Pompa/basınç yok, **5** Aşırı basınç/sıcaklık.
- `LED_IN1..6` (Sarı): Kumanda girişleri · `LED_K1..6` (Kırmızı): Röle çekili · `LED_DO1..4` / `LED_PWM1..2` (Mavi): PhotoMOS/PWM aktif.
- Sigortalar: `F1 (2A)` J10, `F5 (5A)` J20, `F6 (5A)` J22, `F2 (50mA PTC)` J12/J13, `F3 (200mA PTC)` J16, `F4 (200mA PTC)` J18.

---

## 10. İlk Enerji Verme & Multimetre Doğrulama Prosedürü

| Ölçüm Noktası | Beklenen Değer | Hata Varsa Kontrol |
| :--- | :--- | :--- |
| `J10 · Pin 1 (+) – Pin 2 (−)` | `24,0 V DC` (±%15) | Güç kaynağı ve `F1 (2 A)` |
| `J12 / J13 · Pin 1 (+) – Pin 3 (−)` | `24,0 V DC` | `F2 (50 mA PTC)` |
| `J14 · Pin 1 (+) – Pin 3 (−)` | `3,30 V DC` | Kısa devre kontrolü |
| `J24 · Pin 1 (+) – Pin 3 (−)` | `5,00 V DC` | 5 V regülatör (`U1`) |
| `J12 · Pin 2 (SIG) – Pin 3 (−)` | `0,60 V` (4 mA) – `3,00 V` (20 mA) | Sensör kablosu kopuk/ters |

---

## 11. Mekanik Montaj ve Pano İçi Ölçüler

- **Kart Ölçüsü:** `200,0 × 115,0 mm` (4 katman FR-4, `1,6 mm`).
- **Köşe Montaj Delikleri (`H1–H4`):** M3 (`Ø 3,2 mm`), `(5, 5)`, `(195, 5)`, `(5, 110)`, `(195, 110)`.
- **Pi Zero 2 W (`H5–H8`):** M2.5 (`Ø 2,7 mm`), **yalnızca naylon vida ve 11–12 mm aralayıcı**.
