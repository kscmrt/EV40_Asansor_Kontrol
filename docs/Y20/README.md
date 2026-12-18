# EV40-PRO Y20 • mühendislik incelemesi

**Yalnızca tasarım çalışması.** Asansör üzerinde kullanıma veya siparişe açık değildir. Y19 üretim arşivi ve kontrol programındaki J22 kilidi korunmuştur. Y20'nin mekanik ölçüleri değişti. Klemensler ve kutu için Y19 montaj resmini kullanmayın.

## Kaynaklar

- [Doğrulama çıktılarının tamamı](DOGRULAMA.txt), [sayısal iz ölçümleri](pwm_audit.json) ve [KiCad üst görünüşü](Y20_B.png)

- [Elektriksel bağlantı listesi](../../controller/hardware/ev40_y20/netlist.py) ve [kontrol betiği](../../controller/hardware/ev40_y20/check.py)
- [PCB projesi](../../controller/hardware/ev40_y20/pcb/ev40_kart.kicad_pro) ve [yerleşim](../../controller/hardware/ev40_y20/pcb/ev40_kart.kicad_pcb)
- [Güç tasarımı önerileri](POWER.md) ve [ısıl değerlendirme](THERMAL.md). Bunlar ilk incelemedeki alternatifleri de içerir. Uygulanan adayın bağlantıları aşağıdadır.
- [Örnek bobin hesabı](EXAMPLE.csv) ve [hesaplama aracı](../../controller/hardware/ev40_y20/load_model.py)
- [Y19 ile Y20 arasındaki 30 parça farkı](CHANGES.csv) ve [dört sayfalık tasarım özeti](../../output/pdf/EV40_Y20_inceleme.pdf)

## Kartta doğrulanan sonuçlar

B yerleşimi ana Y20 projesine aktarıldı. İlk A yerleşiminin tamamlanmamış optimizasyonundan üretim dosyası alınmadı. U3 pin 2 için yalıtım sınırının mantık tarafında ayrı GND geçişi eklendi. U17 pin 2 ve 3, kısa bir bakır yol ve geçişle ortak dönüşe bağlandı. U1 altında sabit 1,3 mm ızgara iç izlere denk geliyordu. Aynı kenar payı ve açıklıkla uygun başlangıç noktası ve aralığı arayan ikinci adım 1,1 mm aralıkta 21 via yerleştirdi.

| Kontrol | Y20-B sonucu |
|---|---|
| Bağlantı listesi | 290 parça, 218 ağ, GPIO eşlemesi uyumlu |
| KiCad 10.0.8 DRC | Etkin kurallarda 0 hata, 0 uyarı ve 0 açık bağlantı |
| Yerleşim | H1 ile SG dolgusu arasındaki örneklenmiş mesafe 2,80 mm. U18 pin 6 ile C27 pin 1 arası 3,655 mm, C28 pin 1 arası 6,693 mm. |
| PWM izleri | J25 girişinde 2,50 mm, iki kanal ve şönt yollarında 1,25 mm minimum. Bazı dallar iç katmanda ve 0,60 mm delikli geçişler içeriyor. |
| Yazılım | 563 test geçti, 2 test atlandı. Basınç sapma referansı için geçersiz örnekler reddediliyor. |

DRC raporundaki yedi devre dışı denetim tam çıktıda listelenmiştir. Bunlar kütüphane ve kılıf eşleştirmesi, eksik avlu, via merkezleme ve ayar profilini kapsar. Sonuçlar proje kurallarına göre CAD ölçümüdür. Gerçek kart üzerinde akım, sıcaklık veya yalıtım ölçümü yapılmadı.

## Y20 bağlantı kararı

J10 ve F1 kontrol elektroniğinde kaldı. J25'ten gelen V_PWM_RAW, F6 üzerinden V_PWM1'e ve F7 üzerinden V_PWM2'ye ayrılıyor. J22 üzerindeki iki artı uç artık sigorta sonrasında ayrıdır. Birbirine bağlanmaları korumayı etkisizleştirebilir. J20 röle bobinlerinin ayrı girişidir. Kartın GND ağı ortaktır. J25 ve J10 arasında galvanik yalıtım yoktur.

| Eleman | Tasarımda karşılığı | Açık konu |
|---|---|---|
| J25 | 1 PWM 24 V, 2 GND | Ters kutup ve akım sınırlama girişin önünde sağlanmalı. Kart üstünde ters kutup engeli yok. |
| J26 | 1 regüle 12 V, 2 GND, 3 OE_N | OE_N 3,3 V mantık hattıdır. 12 V veya 24 V saha girişi olarak kullanılamaz. |
| U14 | [PCA9685](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf) pin 23, 4,7 kΩ ile 3,3 V'a çekilir | Besleme sırası ve I²C kaybında beklenmeyen darbe testi gerekir. OE_N tek başına güvenlik işlevi değildir. |
| U18 | [UCC27524AD](https://www.ti.com/product/UCC27524A) SOIC-8, ENA/ENB beslemeye bağlı | Girişler boştayken düşük çıkış özelliği bulunur. Sürücü izinleri ayrı bir kilitleme sağlamaz. Donanım zaman aşımı ve bağımsız güç kesme henüz doğrulanmadı. |
| J22 | 1 V_PWM1, 2 PWM1_OUT, 3 V_PWM2, 4 PWM2_OUT | İki kanalın eşzamanlı 2,5 A taşıması tasarım hedefidir. |
| U17 | AIN0/1 şönt örneği, AIN2 J24, AIN3 V24 | V24 ölçümü yalnız J10 yolunu izler. J25 kesildiğinde yazılım hâlâ 24 V gösterebilir. |

## Doğrulanacak bileşen adayları

Bunlar tasarım karşılaştırması içindir. Sipariş kodu, kılıf ve tedarik eşleştirmesi imzalanmadı. Eski otomatik JLC çıktısı Y20 için kilitlidir.

| Konum | Aday | Seçim gerekçesi ve doğrulama |
|---|---|---|
| Q_PWM1/2 | [ST STD30N6LF6AG](https://www.st.com/resource/en/datasheet/std30n6lf6ag.pdf) | 60 V DPAK. 10 V kapı geriliminde 25 °C veri sayfası üst sınırı 25 mΩ. Isınmış durumda tekrar hesaplanmalı. |
| D_PWM1/2 | [Diodes B560C](https://www.diodes.com/part/view/B560C) | 60 V, 5 A SMC. Darbe akımı, bakır alanı ve bırakma süresi yükle ölçülmeli. |
| D_TV1/2 | [Littelfuse SMBJ28A](https://www.littelfuse.com/products/overvoltage-protection/tvs-diodes/surface-mount/smbj/smbj28a) | 28 V bekleme gerilimi. Kablo endüktansı dahil tepe gerilimi ve darbe enerjisi ölçülmeli. |
| R_IS1/2 | [Yageo PA2512FKM070R05E](https://www.digikey.com/en/products/detail/yageo/PA2512FKM070R05E/17015340) | 50 mΩ, 2 W, yüzde 1. 2,5 A için 125 mV ve 0,3125 W. R_SEN ile ölçüm dalı ayrıldı. GND dönüşü ortak olduğu için tam Kelvin bağlantısı sağlanmış sayılmaz. |
| F6/F7 | [Schurter MSF 125 0034.4257](https://us.schurter.com/pdf/english/typ_msf_125.pdf) | 4 A hızlı tip yalnız eğri karşılaştırma adayı. 6,4 mm gövde ile mevcut TR5 yuvasının mekanik uyumu kanıtlanmadı. Kesme kapasitesi, kaynak hata akımı ve devrenin L/R süresi doğrulanmadan parça seçilemez. |

## Hesabı tekrarlama

Proje kökünde çalıştırın.

```powershell
controller/.venv/Scripts/python controller/hardware/ev40_y20/check.py
python controller/hardware/ev40_y20/load_model.py --ohm 9.6 --mh 40 --hz 180 --volts 24
python controller/hardware/ev40_y20/pcb/build_y20.py
python controller/hardware/ev40_y20/pcb/build_y20.py --rebuild
```

KiCad 10 gereklidir. Parametresiz komut projedeki kartın DRC raporunu ve iz kontrollerini yeniler. Son komut ayrı geçici klasörde B yerleşimini üretir, SHA-256 özeti denetlenen SES rotasını içe alır, yerel düzeltmeleri ve serigrafiyi uygular. Aynı doğrulamalar bu kopyada da geçti. Rota değişirse yerel iz düzenlemeleri yeniden incelenmelidir.

Örnekte 9,6 Ω ve 40 mH varsayıldı. Model sabit direnç ve endüktans, 0,65 V serbest dönüş diyodu, 25 mΩ MOSFET ve 50 mΩ şönt kullanır. Her çevrim için akımın üstel yükselmesini ve sıfırda kesilen düşmesini hesaplar. Kaynak gücü ile bileşen kayıpları için 18 çalışma noktasında enerji dengesi sınanır. Isıl geri besleme, doyum, kablo ve anahtarlama kayıpları kapsam dışıdır. 24 V girişte yüzde 50 görev oranında ortalama bobin akımı 1,211 A iken şönt ortalaması 0,628 A çıkar. Tek ADC örneği ikisini de garanti etmez.

## Üretime geçişi engelleyen konular

Arşiv ve kopyalar dahil 39 PDF kaydı ile metin kaynaklarının taramasında oransal bobine ait doğrulanmış direnç veya endüktans bulunamadı. YENI_KART_TASARIMI.md içindeki 147 Ω değeri kart rölesi içindir. Örnek 9,6 Ω yük ve 75 mΩ toplam anahtar ile şönt direncinde, tam iletim için 24 V / 9,675 Ω ≈ 2,48 A hesaplanır. Aynı örnekte yüzde 10 daha yüksek gerilim 2,73 A verir. Tasarım hedefi kendiliğinden bir akım sınırı oluşturmaz.

- Gerçek bobinin model, soğuk ve sıcak direnç, endüktans, izin verilen akım ve bırakma süresi eksik.
- J25 koruması, F6/F7 seçimi, kısa devre açma süresi ve ortak GND dönüşünün akım taşıma kapasitesi doğrulanmalı.
- Sürücü besleme kondansatörlerinin çevrim alanı, şönt algılama hattı, akım yolları ve via kaplaması kontrol edilmeli.
- İzin kaybı, sürücü takılı kalması, MOSFET kısa devresi ve açılış durumlarında bağımsız enerji kesme ve geri bildirim testleri gerekiyor.
- Gerçek donanımda eşzamanlı yük ve sıcaklık ölçümü yapılmadı. PCB DRC veya yazılım testleri bu ölçümün yerini tutmaz.
