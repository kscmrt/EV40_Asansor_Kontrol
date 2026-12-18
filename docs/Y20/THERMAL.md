# Y20 tasarım incelemesi • iki adet 2,5 A PWM kanalı

**Karar** — Y19 güç katı doğrudan devralınamaz. Aşağıdaki değerler tasarım hesabıdır. Y20 bakır ve parça seçimleriyle karşılaştırılmalı, numune üzerinde ölçülmelidir. Yazılım kilidi korunmalıdır.

## Y19'dan taşınacak riskler

Kaynaklar [netlist](../../controller/hardware/ev40_kart/netlist.py) ve [KiCad kartı](../../controller/hardware/ev40_kart/pcb/ev40_kart.kicad_pcb). Her ağın düz iz uzunluğu katmanlar boyunca toplandı. Dallar dahildir. Toplam uzunluk tek bir akım yolu anlamına gelmez.

| Ağ | İz genişliği | Toplam / iç katman (mm) | Via adedi ve delik (mm) |
|---|---:|---:|---:|
| V24_PWM | 1 mm | 170,54 / 123,58 | 5 × 0,40 |
| PWM1_OUT | 1 mm | 59,53 / 53,24 | 3 × 0,40 |
| PWM2_OUT | 1 mm | 124,63 / 86,14 | 3 × 0,40 |
| PWM1_SH | 0,25 mm | 77,71 / 74,81 | 3 × 0,30 |
| PWM2_SH | 0,25 mm | 92,36 / 19,81 | 3 × 0,30 |

SH ağında MOSFET kaynağı ile şönt arasından yük akımı geçer. 35 µm bakır, 20 °C ve 0,01724 Ω·mm²/m varsayımıyla 0,25 mm genişlikte yalnız 10 mm iz 19,7 mΩ yapar. 2,5 A altında 49 mV düşüm ve 123 mW kayıp oluşur. Bu iz ölçüme katılırsa 125 mV şönt sinyaline göre yaklaşık %39 ek hata mümkündür. 1 mm genişlikte 50 mm ortak iz 5 A taşırsa yaklaşık 0,62 W kayıp oluşur. Hesap via ve bağlantı kaybını içermez. Sıcaklık ve ince iç katman bakırı kaybı artırır.

Y20 kontrolü için MOSFET, şönt ve ölçü yükseltecini bitişik yerleştirin. Kaynak akımı şöntün güç pedine geniş ve kısa bakırdan ulaşmalı. Algılama için şönt pedlerinden iki ayrı Kelvin bağlantısı alın. Dönüşü ve via geçişlerini de güç yolu olarak inceleyin. DRC raporu termal yeterliliği göstermez.

## Kanal başına ilk kayıp bütçesi

| Bileşen | Hesap ve sınır |
|---|---|
| Besleme | İki yük tam iletimde 24 V × 5 A = 120 W alabilir. Kartın yardımcı tüketimi ve toleranslar ayrıca hesaplanır. |
| 50 mΩ şönt | 2,5 A sürekli akımda 125 mV ve 312,5 mW. 0,5 W nominal değerinin %62,5'i. 1 W veya üstü aday için sıcaklığa bağlı güç düşümü ve darbe dayanımı kontrol edilmeli. |
| AOD4184A | [Üretici verisi](https://www.aosmd.com/products/mosfets/medium-voltage-mosfets-40v-400v/aod4184a) 4,5 V kapı geriliminde 9,5 mΩ, 10 V'ta 7 mΩ azami direnç verir. 25 °C taban hesabı 59 ve 44 mW. Sıcak direnç ve anahtarlama kayıpları ayrıca eklenir. |
| Kapı sürme | [PCA9685](https://www.nxp.com/docs/en/data-sheet/PCA9685.pdf) 3,3 V beslemeli. 100 Ω ve 10 kΩ ağı ile ideal üst sınır 3,3 × 10000 / 10100 − 0,125 ≈ 3,14 V. Yukarıdaki MOSFET direnç sınırları burada kullanılamaz. 3,3 V giriş uyumlu sürücü, doğrulanmış VGS ve enerjisizken kapalı donanım izni gerekir. |
| Anahtarlama | Örnek 24 V, 2,5 A, 1500 Hz ve toplam geçiş süresi 2 µs için ½ × V × I × t × f = 90 mW. Süre varsayımdır. Gerçek VDS ve ID dalga şekillerinden enerji hesaplanmalı. |
| Serbest dönüş diyodu | Örnek sabit 2,5 A ve 0,6 V düşümde anlık 1,5 W. %50 serbest dönüşte ortalama yaklaşık 0,75 W. Gerçek akım dalgası, sıcak VF ve PCB ısıl direnci kontrol edilmeli. 40 V MOSFET ve diyot için besleme geçicileri dahil gerilim payı kanıtlanmalı. |

## Ölçüm zinciri

[INA180A1](https://www.ti.com/product/INA180) kazancı 20 V/V, 50 mΩ ile 1 V/A. 2,5 A iletim akımı yaklaşık 2,5 V üretir. Şönt %1, kazanç %0,8 ve giriş ofseti 150 µV varsayımıyla 2,5 A noktasında ilk hata bütçesi yaklaşık 48 mA. ADC, bakır, sıcaklık ve zamanlama hataları eklenmemiştir.

[ADS1115](https://www.ti.com/product/ADS1115) tek dönüştürücüyü çoklar. Yazılım 128 örnek/sn ayarında kanal başına en az 7,8 ms dönüşüm süresi kullanır. [İzleme iş parçacığı](../../controller/src/ev40ctl/io/y19.py) her taramadan sonra 450 ms bekler. Serbest dönüş akımı şöntten geçmez. Bu değerlerden bobin akımı regülasyonu veya hızlı aşırı akım koruması türetilemez.

## Üretim öncesi kapatma ölçütleri

1. Gerçek kart revizyonu, bakır kalınlığı, via kaplaması, kasa ortam sıcaklığı, bobin R/L değerleri, kaynak toleransı ve üretici sıcaklık eğrilerini test kaydına ekleyin.
2. Yalnızca yetkin güç elektroniği laboratuvarında, hareketli sistemden ayrılmış temsilî yükle iki kanalı aynı anda inceleyin. Tam iletimde şönt ve bakır, kısmi görev oranlarında diyot ve anahtarlama kaybı için en sıcak durumu belirleyin.
3. Her iki kanalda VGS, VDS tepe değeri, serbest dönüş gerilimi, şönt fark gerilimi ve bağımsız akım probunu aynı zaman tabanında kaydedin. Sıcak birleşim tahminlerini parça bazındaki tasarım sınırlarıyla karşılaştırın.
4. Kontrolcü açılışı, yeniden başlama, besleme sıralaması ve haberleşme kaybında istenmeyen çıkış bulunmadığını kanıtlayın. Donanım akım koruması için açma süresini MOSFET güvenli çalışma alanı, diyot, şönt ve bakır dayanımıyla karşılaştırın.
5. Ölçümler, toleranslar veya onaylı hedefler eksikse 2 × 2,5 A sürekli çalışma iddiasını yayımlamayın.
