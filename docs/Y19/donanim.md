# Kart ve bağlantı referansı
@ust
## Y19   /   200 × 115 mm   /   4 katman
2 · Güç ve röleler   /   3 · Kumanda ve sürücü   /   4 · Sensörler ve PWM
5 · Arıza ayrımı   /   6 · Devreye alma öncesi kayıt
Üst görünüşte röleler üst kenardadır. Solda sürücü, sağda kart beslemesi ve genişleme, altta kumanda ve sensör bağlantıları bulunur. Pinleri kart baskısındaki 1 işaretinden okuyun. Karşı fişin görünüşü ters olabilir.
> Yalnızca teknik personel içindir. Yüksüz B0 varyantında J20, J22, F5, F6 ve RV1–RV6 takılmaz. Haricî yük bağlamayın. J20 ve haricî kontaklarda tehlikeli gerilim bulunabilir. İşe başlamadan tüm enerji kaynaklarını tesis prosedürüne göre ayırın, yeniden enerjilenmeyi önleyin, depolanmış enerjiyi kontrol altına alın ve izolasyonu doğrulayın.
# Güç yollarını ayırın
## J10   /   Kart ve PWM beslemesi
|Tasarım yolu|Görev
|J10.1 → F1 → D1 → V24|24 V DC kart girişi. J10.2 kartın GND dönüşüdür. F1 tasarım değeri T 2 A.
|V24 → F6 → V24_PWM|J22’nin iki pozitif pini aynı kaynağı kullanır. F6 tasarım değeri T 5 A.
|V24 → U1|Pi ve yardımcı elektronik için 5 V üretimi
> Açık tasarım konusu • F6 üzerindeki 5 A işareti J22 için kullanılabilir akımı göstermez. F1 ortak giriştedir. İki kanalda 2,5 A sürekli yük kabulü yapılmamalı. Sigortayı büyütmeyin. Yük bütçesi ve ısıl doğrulama tamamlanmadan PWM yükünü devreye almayın.
## J20   /   Haricî bobin devresi
|Klemens|Pin 1|Pin 2|Pin 3
|J20|VALF_IN|VALF_RTN|—
|J4 • K1|K1 NO|VALF_RTN|—
|J5 • K2|K2 NO|VALF_RTN|—
|J6 • K3|K3 NO|VALF_RTN|—
|J7, J8, J9 • K4–K6|COM|NO|NC
J20 girişi F5 üzerinden K1–K3 ortak hattına gider. J4–J6 dönüşü J20 ile ortaktır. J7–J9 ayrı kontaklardır. COM ortak, NO normalde açık, NC normalde kapalı kontağı belirtir.
## Proje kaydında aranacaklar
Bobin etiketi, AC/DC türü, ilk çekme ve tutma akımları, koruma elemanı ve röle yük sınıfını eşleştirin. RV1–RV6 için netlistteki DNP ifadesi parçanın takılmayabileceğini gösterir. Gerçek dizgiyi kontrol edin.
# Kumanda ve sürücü
## Pano girişleri   /   Alt kenar
|Klemens|Pin 1 ve 2|Pin 3 ve 4
|J2|A+ / A− • yukarı yavaş|B+ / B− • yukarı hızlı
|J3|C+ / C− • aşağı hızlı|D+ / D− • aşağı yavaş
|J21|I+ / I− • revizyon|G1+ / G1− • atanabilir
Ana Sayfa lambalarını pano sinyal listesiyle karşılaştırın. G1 işlevini Giriş / Çıkış ekranından okuyun. Ayrı giriş çiftleri için ortak dönüş varsaymayın.
## Sürücü tarafı   /   Pin numarası sırasıyla
|Klemens|1 → son pin|Kontrol
|J11|A+, B−, SG|RS-485. A/B adlandırmasını sürücü dokümanından doğrulayın.
|J17|AO, SG, AI1, AI2, SG|Analog çıkış ve iki giriş. SG sürücü tarafı referansıdır.
|J15|DO1 A/B, DO2 A/B, DO3 A/B, DO4 A/B|Dört çift komut kontağı. Ç4–Ç7 işlevini kaydedin.
|J16|+24 V, GND, DI1+/−, DI2+/−, DI3+/−|G2–G4 durum çiftleri. NC seçimini pano şemasıyla eşleştirin.
## SW_DRV anahtar kaydı
1 hat sonlandırmasını, 2 ve 3 polarizasyonu, 4 ve 5 sırasıyla AI1 ve AI2 akım yükünü seçer. Son iki anahtarda ON konumu 499 Ω yükü devreye alır. Konumu cihazın gerçek çıkış türü ve ağ topolojisiyle karşılaştırın.
> Başka bir sürücüde kullanılan RUN veya RST terminal numarasını taşımayın. Sürücü modeli, parametre ataması, sinyal türü ve ortak uç onaylı şemada birlikte bulunmalıdır.
# Sensörler ve genişleme
|Klemens|Pin 1 → son pin|Tasarım işlevi
|J12|+24 V, P1_SIG, GND|Birincil 4–20 mA basınç
|J13|+24 V, P2_SIG, GND|İkinci analog kanal. Seçili türü ve üst ölçeği kaydedin.
|J14|3V3, veri, GND|DS18B20 yağ sıcaklığı
|J18|+24 V, A, B, GND|Enkoder veya darbe çıkışlı debimetre
|J19|GND, 3V3, SCL, SDA|OLED • I²C
|J22|V24_PWM, PWM1_OUT, V24_PWM, PWM2_OUT|İki PWM kanalı. Sayfa 2’deki akım kısıtına bakın.
|J23|CAN_H, CAN_L, GND|CAN hattı
|J24|5 V, HALL_IN, GND|Konum geri bildirimi. Pin 1 besleme, pin 2 sinyal girişidir.
## U17 ölçüm kanalları
Tasarımda ADS1115 adresi 0x49’dur. AIN0 ve AIN1 akım algılama çıkışlarını, AIN2 Hall bölücüsünü, AIN3 V24 besleme bölücüsünü alır.
|Kanal|Beklenen ilişki • ideal bileşen değerleri
|AIN2|Giriş × 47 / 147. Örneğin 10 V sinyal için yaklaşık 3,20 V.
|AIN3|V24 × 10 / 110. Örneğin 24 V için yaklaşık 2,18 V.
> Ayrıntılı Durum ekranında U17 besleme, Hall ve iki şönt örneğini gösterir. 20 V altında uyarı oluşur, 21 V ve üzerinde kalkar. Şönt örnekleri ortalama bobin akımını göstermez. Fiziksel ölçümler doğrulama bekliyor.
# Arızayı hangi kayıttan ayırırım?
## Önce zamanı ve yönü eşleştirin
|Gözlem|Karşılaştırılacak kayıt|Karar
|Ana Sayfa açık, valf yanıtı yok|J10 ile J20 ayrı yollardır. K1–K3 atamasını ve pano olay kaydını karşılaştırın.|Bobin hattını köprülemeyin. Bulguyu elektrik sorumlusuna iletin.
|Pano komutu ile A–D farklı|J2 ve J3 çiftlerini proje terminal listesi ve giriş göstergeleriyle eşleştirin.|Fark çözülmeden hareket denemesi yapmayın.
|Sürücü erişilemiyor|J11, sürücü modeli, istasyon adresi, hız, parite ve SW_DRV kaydı|Çakışan parametreyi işaretleyin. Toplu parametre yazmayın.
|Basınç sabit veya boş|J12/J13 seçimi, dönüştürücü aralığı ve birim|Boş veriyi 0 bar saymayın. Sıfır kaydını değiştirmeyin.
|Takip sapması|Aynı zaman aralığında komut Hz ve sürücü çıkış Hz|Bu karşılaştırma doğrudan kabin hızı ölçmez.
|Aşırı sıcaklık|Pi işlemci değeri ve J14 yağ sıcaklığı|İki kaynağı ayrı raporlayın. İşlemci uyarısı 70 °C’de başlar.
## Bağlantı sorunu
SW_CFG üzerindeki AP ve TEL konumlarını forma yazın. Kurulum profiline göre ev40m ağı için 10.42.0.1 veya 192.168.4.1 adresi kullanılabilir. Port 8080’dir. Ağ profilini ve cihaz kimliğini doğrulayın.
> Teşhis ZIP dosyasını ve sürücü hata geçmişini koruyun. Tekrarlanan reset işlemleri arıza nedenini gizleyebilir.
# Teknik inceleme formu
## Enerji verme öncesi belge kontrolü
Tesis ..............................................    Kart seri no ........................................
Tarih ..............................................    Yazılım sürümü .................................
|Kontrol|Kanıt veya belge numarası|Durum
|Kart revizyonu ve onaylı pano şeması|.....................................|...................
|J10 toplam yük bütçesi, F1 ve F6 seçiciliği|.....................................|...................
|J20 bobin etiketi ve koruma düzeni|.....................................|...................
|K1–K6 işlevleri ve gerçek RV dizgisi|.....................................|...................
|J11/J17 sinyal tipi ve referans uçları|.....................................|...................
|J15/J16 işlev listesi ve NC mantığı|.....................................|...................
|J12/J13 ölçekleri ve J18 sensör tipi|.....................................|...................
|J22 ısıl test ve U17 ölçüm kaydı|.....................................|...................
|Bağımsız güvenlik devresi incelemesi|.....................................|...................
## Anahtar konumları ve açık maddeler
SW_DRV    1 ........   2 ........   3 ........   4 ........   5 ........      SW_CFG    AP ........   TEL ........
.......................................................................................................................
.......................................................................................................................
İnceleyen ...........................................     İmza ........................................
> Durum alanına uygun, açık veya kapsam dışı yazın. Açık maddeleri sorumlusuna iletin. Bu form uygunluk belgesi veya işletme izni değildir.

