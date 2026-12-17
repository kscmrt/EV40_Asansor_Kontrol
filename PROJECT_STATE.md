# EV40 Asansör Kontrol — Proje Durumu (`PROJECT_STATE.md`)

Son Güncelleme: **2026-12-16** | Aktif Donanım Revizyonu: **Y18 (`200 × 115 mm`, 4 Katman)**

## 1. Tamamlanan Donanım (PCB Y18)
- **Üretim Paketi:** `GUNCEL_Y18/` ve `GUNCEL_Y18/EV40_kart_Y18_uretim.zip` (önceki revizyonlar `ARSIV/Y8..Y17/` içinde).
- **Doğrulama:**
  - `check.py`: `263 parça, 203 net` — 0 hata.
  - Freerouting: `0 unrouted` (`3118` iz/via).
  - KiCad DRC: **`0 hata, 0 bağlantısız`**.
  - JLCPCB BOM/CPL: `90 BOM satırı, 262 parça, 262 CPL; LCSC eksik 0 satır`.
  - Donanım doğrulamaları (`verify_pcb.py`): `TÜM Y10 DONANIM DOĞRULAMALARI GEÇTİ.`
- **Y18 Özellikleri:**
  - `J10` (`24 VDC` sürekli kart besleme, `F1 2A`), `J20` (`24–230 V AC/DC` ortak bobin besleme, `F5 5A TR5`).
  - `J4–J6` 2 kablolu valf çıkışları (`K1–K3`), `J7–J9` bağımsız kuru kontaklar (`K4–K6`), `RV1–RV6` varistörler.
  - `J2` (`A/B`), `J3` (`C/D`), `J21` (`I/G1`) ayrık 4P 24–230 V AC/DC evrensel girişler.
  - `J18` (`4P`: `+24 | A | B | 0V`) çift kanallı `HCPL-0601` (enkoder veya tek/çift kanallı pulse debimetre).
  - `J22` (`4P`: `+24 | P1- | +24 | P2-`, `F6 5A`) 2× oransal PWM valf (`PCA9685` + `AOD4184A` + `SS54`).
  - `J23` (`3P`: `H | L | GND`) CAN-Bus (`MCP2515` + `8 MHz` + `TJA1051T/3` + `120 Ω` + `SM712`).
  - `J11` izole RS-485, `J17` izole analog (`0–10V`), `J15` 4× PhotoMOS, `J16` 3× 24V DI, `J12` basınç, `J13` yedek 4–20mA, `J14` DS18B20, `J19` OLED I2C, `SW_DRV` (5'li), `SW_CFG` (2'li: AP/TEL).

## 2. Tamamlanan Yazılım & Testler (`controller/`)
- **Test Paketi (`pytest`):** **`530 passed, 2 skipped`**.
- **Yeni Özellikler:**
  - `POST /data/jog` + Web UI **"Manuel Sürüş (Bas-Bırak)"** (`0,70 s` deadman timeout, pano sinyali ve yön kilidi).
  - `GET /data/valves`, `POST /data/valves/set` + **Valf Bloğu Profili** (`EV40`, `GMV/Blain/Bucher`, `A3 / Emniyet Valfi`).
  - `GET /data/sensors_ext`, `POST /data/sensors_ext/set` + **Sensör & Genişleme Ayarları** (`J13`, `J18`, `J22` PWM, `J23` CAN).
  - `a3_monitor` ve `oil_level` dijital giriş işlevleri (`io_functions.py`).
  - Wi-Fi AP/TEL DIP anahtar kontrolü, 1–5 flaş hata LED kodları, OLED durum ekranı, tek tıkla `/diagnostics.zip`, `pi_kurulum/` (`overlayroot` + `config.txt` boot GPIO kilidi).

## 3. Dokümantasyon
- `controller/hardware/ev40_kart/KULLANMA_KILAVUZU.html` ve `KULLANMA_KILAVUZU.pdf` (Y18 görselleri + 3 adet SVG bağlantı şeması) oluşturuldu ve `GUNCEL_Y18/3_sema_ve_gorseller/` içine kopyalandı.
