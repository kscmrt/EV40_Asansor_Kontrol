# EV40 kartı: üretim, montaj ve devreye alma

Kart: 180 × 110 mm (Y9), 4 katman, 1,6 mm FR-4, 1 oz dış bakır, kurşunsuz HASL.
Eski 215 × 155 mm 2 katmanlı sürümün dosyaları: `pcb/arsiv_215x155/`.
Sürücü arayüzü (J15/J16/J17 ve J11 RS-485) yalıtımlıdır. Sol üstteki kesikli
çizginin içi sürücü tarafıdır (SG toprağı).

## 1. Sipariş (JLCPCB)

Dosyalar `pcb/out/` altındadır. `bash hardware/ev40_kart/pcb/run_all.sh`
komutu hepsini yeniden üretir.

| Dosya | Ne için |
|---|---|
| `ev40_kart_gerber.zip` | PCB üretimi (Gerber + delik) |
| `jlc/ev40_kart_BOM_JLC.csv` | Montaj BOM (Comment, Designator, Footprint, LCSC Part #) |
| `jlc/ev40_kart_CPL_JLC.csv` | Dizgi konumları (Designator, Mid X, Mid Y, Layer, Rotation) |
| `jlc/EKSIK_LCSC.txt` | LCSC numarası atanmamış satırlar. Şu an boş: 73 satırın hepsinin numarası var (aynı LCSC numaralı parçalar tek satırda birleştirilir) |
| `jlc/ev40_kart_parca_listesi.csv` | Tüm parçalar (elle lehim ve DNP dahil), Excel için |

PCB siparişinde şu ayarlar kullanılır:

- Layers 4, 180 × 110 mm, thickness 1,6 mm, HASL lead-free. Katman sırası Gerber dosya adlarındadır (F_Cu, In1_Cu, In2_Cu, B_Cu).
- Min. boşluk 0,15 mm, min. iz 0,15 mm, min. delik 0,3 mm. Bunlar standart kurallardır, ek ücret yok.

PCB Assembly ayarları:

- Economic, Top side.
- "Confirm Parts Placement" ekranında her entegrenin 1. pin noktasını kontrol edin.
- KiCad ile JLC kütüphanesinin sıfır yönü bazı kılıflarda farklıdır. Bilinen
  farklar `jlc_export.py` içindeki ROT_FIX tablosunda düzeltilir. Yine de
  önizleme son kontroldür.

LCSC numaraları jlcpcb.com parça sayfalarında MPN ile doğrulandı
(`docs/arastirma/parcalar_lcsc.md`). Stok her gün değişir: BOM ekranında stoğu
sıfır görünen satır için aynı değer ve kılıfta başka bir parça seçin.
Klemens fişleri (karşı parça: 3P/5P/8P WJ2EDGK, 5P C71373, 8P C71376) karta
lehimlenmez, ayrı sipariş edilir.

THT parçalar (klemensler, röleler, elektrolitikler, sigorta yuvası, PS1,
jumperlar) BOM'dadır. Pil yuvası (BT1, Keystone 3002, C238099) SMD'dir. Bunları JLC'ye taktırabilir ya da elle
lehimlemek için BOM ekranında "Do not place" seçebilirsiniz.

Elle lehimlenecek ve takılmayacak parçalar:

- **J1** (Pi 2×20 dişi başlık) kartın **alt** yüzüne elle lehimlenir. Alt
  yüz montajı JLC'de Standard PCBA ve yaklaşık +80 $ gerektirir.
- **RV1–RV6** varistörleri takılmaz (DNP). Röle kontağı 230 V AC yük
  anahtarlıyorsa sonradan takılır.
- Klemens fişleri (C71370/C71371/C71374 ve 5P/8P eşleri), 5×20 T2A sigorta,
  jumper kapakları ve CR1220 pil ayrıca alınır.

## 2. Montaj sonrası görsel kontrol

1. Polariteleri kontrol edin: D1/D3 (SS54), C1/C3 elektrolitik, C13 tantal
   (çizgi = +), LED'ler.
2. U3 (CA-IS3082W), U9 (ISO1540) ve PS1 bariyerin üstünde durur. Bariyer
   şeridinde lehim köprüsü veya kalıntı olmamalı. Gerekirse IPA ile temizleyin.
3. J1 alt yüzde, Pi'nin oturacağı tarafta olmalı. Ön yüzdeki
   "J1: Pi Zero 2 W ALTA TAKILIR" yazısına bakın.
4. Pi'yi **naylon** M2.5 vida ve naylon aralık parçasıyla bağlayın. Metal vida
   230 V bakırına 5 mm yalıtım aralığının içine girer.

## 3. Enerjisiz ölçümler

| Ölçüm | Beklenen |
|---|---|
| J10 +24 V – 0 V | > 1 kΩ (kısa devre yok) |
| 5 V – GND (Pi başlığı pin 2–6) | > 100 Ω |
| **SG – GND (yalıtım)** | **multimetre OL / > 10 MΩ** |
| SG – J10 0 V, SG – J16 0V | OL |
| J11 A – B | JP2 takılıysa ~120 Ω, değilse > 10 kΩ |

İsteğe bağlı yalıtım testi: J17'nin tüm uçlarını ve J11'i kısa devre edin. Pi
tarafına (J10 0V) karşı 500 V DC izolasyon ölçer uygulayın, sonuç > 100 MΩ
olmalı. Bu yalıtım fonksiyoneldir (24 V sistem). PS1 1,5 kV, ISO1540 ve
CA-IS3082W 2,5–5 kV dayanımlıdır.

## 4. Pi'siz ilk enerji

Akım sınırlı bir kaynak kullanın: 24 V, sınır 150 mA (röle yok, Pi yok).

| Nokta | Beklenen |
|---|---|
| 5 V (U1 çıkışı, Pi başlığı pin 2) | 5,0 V ± %4 |
| LED1 (yeşil) | yanar |
| V12I (PS1 pin 6) – SG | 11,5–13 V (R12 1 kΩ min. yük) |
| V5I (U7 çıkışı) – SG | 5,0 V ± %2 |
| V5REF (U8) – SG | 5,000 V ± 5 mV |
| Akım | < 80 mA |

## 5. Pi ile test

Pi'yi J1'e takın, akım sınırını 1 A'ya çıkarın. Servisi **durdurun**
(`sudo systemctl stop ev40-controller`). Sonra çalıştırın:

```
cd <kontrolcü klasörü>      # servis dosyasındaki WorkingDirectory
PYTHONPATH=src python3 -m ev40ctl.kart_testi
```

I2C açık olmalıdır (`dtparam=i2c_arm=on`; RTC için zaten açıktır) ve
`smbus2` kurulu olmalıdır (`requirements.txt`).

Araç sırayla şunları yapar:

1. I2C adreslerini tarar: 0x20 TCA9555, 0x48 ADS1115, 0x60 MCP4725, 0x68
   RTC (PCF8523; eski kartta DS3231). 0x48 ve 0x60 yalıtımlı taraftadır. Görünmüyorlarsa sırayla PS1,
   U7 (V5I) ve U9'a bakın.
2. J16 durum girişlerini okur. Test için J16 +24V'u F+'ya, F−'yi 0V'a
   bağlayın; IN1 = 1 olmalı.
3. AO kalibrasyonunu yapar ve önerilen `ao_gain_correction` değerini
   yazdırır. Değeri `controller.yaml` içinde `inverter.terminal.ao_gain_correction`
   olarak girin. Ardından J17 AO–SG arasını multimetreyle doğrulayın
   (5 V istendiğinde 5,00 V ± 0,03 V).
4. J17 AI1 ve AI2'yi okur. AO'yu AI1'e köprüleyerek karşılaştırabilirsiniz.

`--cikislar` ekiyle J15 kontaklarını (DO1 RUN … DO4 RST) 1 s kapatır. Bunu
yalnızca sürücü **bağlı değilken** çalıştırın ve kontakları multimetreyle
(süreklilik) izleyin.

Bu adımlardan sonra:

- Röle çıkışları ve kumanda girişleri web arayüzünden denenir (Durum sekmesi).
- RS-485 sürücü haberleşmesi Sürücü sekmesindeki kurulum adımlarıyla denenir.
  Uzun hatlarda hattın iki ucuna sonlandırma takılır (JP2). JP5'teki iki köprü
  bias'ı açar; bu yalnızca hatta bias yoksa gerekir.

## 6. Sürücüye bağlama (klemens modu)

| Kart | Sürücü |
|---|---|
| J15 RUN–RUN | İleri çalış girişi ile ortak ucu (kuru kontak, NPN/PNP fark etmez) |
| J15 RST–RST | Arıza reset girişi (isteğe bağlı) |
| J16 F+ / F− | Sürücü arıza rölesi. **Sağlıklıyken kapalı** olan kontak kullanılır; +24V → kontak → F+, F− → 0V |
| J17 AO / SG | Analog referans girişi (0-10 V) / analog ortak |
| J17 AI1 / AI2 | İsteğe bağlı: sürücünün çıkış frekansı ve akım analog çıkışları |

Sürücünün STO girişi bu karttan sürülmez; sürücü kılavuzuna göre bağlanır.
Sürücüye özel panel ayarları web arayüzünde, Sürücü sekmesindeki "Klemens
bağlantılı" kurulum adımlarındadır.

## 7. Bilinen sınırlar

- ISO1540'ın Pi tarafı çıkış düşük seviyesi 0,57–0,8 V'tur (I2C 3,3 V VIL
  sınırına yakın). Kart üzerindeki kısa I2C hattında sorun beklenmez. Hat
  uzatılmamalı ve I2C hızı 100 kHz'de kalmalıdır (Pi varsayılanı).
- PS1'in (B2412S-2WR3) %10 minimum yük ihtiyacı R12 ile karşılanır. R12
  sökülürse V12I yükselir.
- RTC: PCF8523T (Y8 ve sonrası). Pil (CR1220) takıldıktan sonra pile geçişi bir kez açın: `sudo i2cset -f -y 1 0x68 0x02 0x00`.
