# EV40 Asansör Kontrol — Proje Durumu (`PROJECT_STATE.md`)

Son Güncelleme: **2026-12-17** | Aktif Donanım Revizyonu: **Y19 (`200 × 115 mm`, 4 Katman)**

## Y20-B mühendislik çalışması

- [Y20 tasarımı](docs/Y20/README.md) ve [doğrulama kayıtları](docs/Y20/DOGRULAMA.txt). Kaynak kart `controller/hardware/ev40_y20/pcb/ev40_kart.kicad_pcb` dosyasıdır. Y19 üretim arşivi korunmuştur.
- Y20-B 230 × 115 mm, dört katman, 290 parça ve 218 ağ içerir. KiCad 10.0.8 etkin kontrollerinde 0 hata, 0 uyarı, 0 bağlantısız öğe. Kayıtlı B rotasından bağımsız yeniden oluşturma da geçti.
- U3 ve U17 toprak bağlantıları düzeltildi. U1 altında 21 termal via var. PWM ana beslemesinde en dar yol 2,50 mm, kanal ve şönt yollarında 1,25 mm.
- J25 pozitif PWM beslemesi ayrıldı. GND ortak. U17 yalnız J10 tarafındaki V24 hattını izliyor. J22 yazılım kilidi korunuyor. Yük, ısınma, koruma ve saha uygunluğu henüz doğrulanmadı.

## 1. Tamamlanan Donanım (PCB Y19)
- **Üretim Paketi:** `GUNCEL_Y19/` ve `GUNCEL_Y19/EV40_kart_Y19_uretim.zip` (önceki revizyonlar `ARSIV/Y8..Y18/` içinde).
- **Doğrulama:**
  - `check.py`: `279 parça, 210 net` — 0 hata.
  - Freerouting: `0 unrouted` (`3295` iz/via).
  - KiCad DRC: **`0 hata, 0 bağlantısız`**.
  - JLCPCB BOM/CPL: `92 BOM satırı, 278 parça, 278 CPL; LCSC eksik 0 satır (0 parça)`.
  - Donanım doğrulamaları (`verify_pcb.py`): `TÜM Y10 DONANIM DOĞRULAMALARI GEÇTİ.`
- **Y19 Eklenen Donanım Özellikleri (Y18 üzerine):**
  - `J24` (`3P`: `5V | HALL_IN | GND`) Hall / 0–10 V valf konum/basınç geri besleme girişi (`SMAJ12A` + koruma bölücüsü).
  - `U_IS1 / U_IS2` (`INA180A1IDBVR` + `50 mΩ 0.5 W %1` `1206` şönt) 2× oransal PWM valf akım ölçümü (`P1/P2`).
  - `U17` (`ADS1115IDGSR`, I2C `0x49`) 16-bit 4 kanallı ADC (`PWM1_IS`, `PWM2_IS`, `HALL_ADC`, `V24_MON`).
  - `V24_MON` direnç bölücü ile 24 V besleme gerilimi izleme.
  - `D_PWM1/2` `SS54` (`40 V 5 A Schottky SMB`, `C2887676`).
- **Mevcut Y18/Y19 Çekirdek Donanımı:**
  - `J10` (`24 VDC` sürekli kart besleme, `F1 2A`), `J20` (`24–230 V AC/DC` ortak bobin besleme, `F5 5A TR5`).
  - `J4–J6` 2 kablolu valf çıkışları (`K1–K3`), `J7–J9` bağımsız kuru kontaklar (`K4–K6`), `RV1–RV6` varistörler.
  - `J2` (`A/B`), `J3` (`C/D`), `J21` (`I/G1`) ayrık 4P 24–230 V AC/DC evrensel girişler.
  - `J18` (`4P`: `+24 | A | B | 0V`) çift kanallı `HCPL-0601` (enkoder veya tek/çift kanallı pulse debimetre).
  - `J22` (`4P`: `+24 | P1- | +24 | P2-`, `F6 5A`) 2× oransal PWM valf (`PCA9685` + `AOD4184A` + `SS54`).
  - `J23` (`3P`: `H | L | GND`) CAN-Bus (`MCP2515` + `8 MHz` + `TJA1051T/3` + `120 Ω` + `SM712`).
  - `J11` izole RS-485, `J17` izole analog (`0–10V`), `J15` 4× PhotoMOS, `J16` 3× 24V DI, `J12` basınç, `J13` yedek 4–20mA, `J14` DS18B20, `J19` OLED I2C, `SW_DRV` (5'li), `SW_CFG` (2'li: AP/TEL).

## 2. Tamamlanan Yazılım & Testler (`controller/`)
- **Test paketi** — `563 passed, 2 skipped`. Y19 ve Y20 regresyon testleri dahildir.
- **Y19 Yazılım Yenilikleri:**
  - Tam Valf Kütüphanesi (`VALVE_PROFILES`: `blain_ev40`, `blain_ev4`, `blain_sev`, `gmv_3010_vvvf`, `bucher_lrv`, `bucher_ivalve`, `moris_algi`, `ev40`, `gmv_blain_bucher`, `custom`) + Web UI'dan tek tıkla profil seçimi ve otomatik doldurma.
  - `POST /data/sensors_ext/zero` ile geçerli ölçüm geçici basınç sapma referansı olarak saklanır. İşlem sensör ölçeğini değiştirmez.
  - `SIU-1` takip sapması (`tracking_deviation`) ve kart aşırı sıcaklık (`board_overtemp >= 70 °C`) izleme (`diagnostics.py`).
  - `POST /data/jog` + Web UI **"Manuel Sürüş (Bas-Bırak)"** (`0,70 s` deadman timeout, pano sinyali ve yön kilidi).
  - `GET /data/valves`, `POST /data/valves/set`, `GET /data/sensors_ext`, `POST /data/sensors_ext/set`, `a3_monitor`, `oil_level`.
  - Wi-Fi AP/TEL DIP anahtar kontrolü, 1–5 flaş hata LED kodları, OLED durum ekranı, tek tıkla `/diagnostics.zip`, `pi_kurulum/` (`overlayroot` + `config.txt` boot GPIO kilidi).

- Eski dhcpcd servis ağı kurulumu WPA2-PSK/CCMP ve benzersiz parola gerektirir. Saha imajları otomatik güncellenmez. [Pi kurulumu](pi_kurulum/KURULUM.md)

## 3. Dokümantasyon
- **Revizyon uyarısı** — GUNCEL_Y19 klasöründe ve üretim ZIP dosyasında yer alan teknik PDF, Y18 revizyonudur. Y19 montajı için kullanmayın.
- [Y19 inceleme raporu ve yeni kılavuzlar](docs/Y19/README.md). J22 etkinleştirme ayarı kilitli. U17 izleme eklendi, fiziksel ölçüm bekliyor. Y19-B0 yalnızca yüksüz tezgâh varyantıdır.
