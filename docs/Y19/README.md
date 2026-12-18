# EV40-PRO Y19 incelemesi · 17 Aralık 2026

**Karar önerisi** — Üretim paketini mevcut haliyle montaj talimatı olarak dağıtmayın. Aşağıdaki ilk üç maddeyi tasarım ve üretim sorumlularıyla kapatın.

## Güncel inceleme nüshaları

- [Kullanıcı rehberi](../../output/pdf/EV40_Y19_kullanici.pdf) · [Çevrim dışı HTML](kullanici.html)
- [Teknik servis referansı](../../output/pdf/EV40_Y19_donanim.pdf) · [Çevrim dışı HTML](donanim.html)

## Y19-B0 yüksüz inceleme varyantı

[Yüksüz tezgâh paketi](../../output/Y19_B0_YUKSUZ_TEZGAH.zip) yalnızca dizgi farkını ve yeni rehberleri içerir. J20, J22, F5, F6 ve RV1–RV6 takılmaz. BOM ve CPL içinde 268 referans eşleşir. Gerber değiştirilmedi. Asansöre veya haricî yüke bağlanmaz. Yeniden üretim için kılavuzlardan sonra python docs/Y19/bench.py çalıştırılır.

Y19 arayüzü ve sensör ayar API’si PWM etkinleştirmeyi engeller. Bu yazılım kısıtı mevcut kartın elektriğini kesmez. Yüklü sistem için J22 güç yolu, sürücü, şöntler, termal sınırlar ve bağımsız koruma yeniden değerlendirilmelidir.

Bileşen kaynakları [TI ADS1115](https://www.ti.com/lit/ds/symlink/ads1115.pdf) ve [TI INA180](https://www.ti.com/lit/ds/symlink/ina180.pdf).

## Bulgular ve kabul ölçütleri

1. **Ortak besleme kapasitesi.** controller/hardware/ev40_kart/netlist.py içinde J10 → F1 (T 2 A) → D1 → V24 → F6 (T 5 A) → J22. Eski bağlantı rehberindeki 2 × 2,5 A değeri eşzamanlı sürekli yük olarak desteklenmiyor. Kartın kendi tüketimi de aynı girişten karşılanıyor. Elektrik tasarım sorumlusu giriş akımı, PWM görev oranı, koruma koordinasyonu ve sıcaklık artışını en ağır yük için belgelemeli. Sigorta değişikliği önerilmedi.
2. **Üretim arşivinde Y18 kılavuzu.** GUNCEL_Y19 altında hem PDF hem üretim ZIP içindeki aynı PDF kapağında Y18 yazıyor. Metinde J24 yok. controller/hardware/ev40_kart altındaki PDF de Y18. Eski dosyada geçen bağlantı ve akım değerlerini Y19 için kullanmayın. Onaylı Y19 montaj belgesini oluşturup ZIP içeriğini ve dış kopyayı sürüm ve dosya özetiyle karşılaştırın. Yeni teknik referans bu onayın yerine geçmez.
3. **Dizgi kararı belirsiz.** GUNCEL_Y19 içindeki JLC BOM, RV1–RV6 açıklamasında DNP içeriyor. Altı referansın tamamı CPL içinde de mevcut. Tedarikçi sipariş ekranında takılacak parçaları yük tipine göre kesinleştirin. BOM açıklaması ile dizgi listesini aynı karara göre yayımlayın.
4. **U17 ölçümleri.** Y19Monitor ayrı iş parçacığında 0x49 adresini okur. system.y19_u17 açık ve GPIO arka ucu rpi olduğunda çalışır. Mevcut kurulum dosyalarında bu anahtar yoksa izleme kapalıdır. /status içindeki u17 alanı güncel değerleri veya hata durumunu taşır. İki saniyeden eski veri kullanılmaz. Şönt örnekleri akım sınırlama için kullanılamaz. Kanal ölçekleri, kopma ve düşük besleme uyarısı tezgâhta doğrulanmalı.
5. **Teşhis terimleri.** main.py ve control/diagnostics.py içinde board_temp_c işlemci sıcaklığından geliyor. Takip sapması komut ve sürücü frekanslarını karşılaştırıyor. Sıfır işlevi o anki basıncı bellekte referans alıyor. Arayüz referansın geçici olduğunu ve işlemci sıcaklığı kaynağını belirtir.
6. **Ağ kurulumları.** NetworkManager kurulumunda profil `ev40-ap`, ağ adı `ev40m`, adres `10.42.0.1` olarak korunur. Eski dhcpcd kurulumunda `192.168.4.1` kullanılır. Güncellenen betik terminalden cihaza özgü parola almadan kuruluma başlamaz ve WPA2-PSK/CCMP yapılandırır. Eski imajları ayrıca güncelleyin. Sahada şifresiz erişimin engellendiğini, yeniden başlatma sonrası AP/TEL işlevini ve servis PIN korumasını doğrulayın. [Kurulum rehberi](../../pi_kurulum/KURULUM.md)

## Kapsam ve sınırlar

Dört ana PDF, üretim kopyası, ilgili Markdown bölümleri, arayüz, seçili Python kod yolları, kart netlisti, BOM/CPL ve iki ZIP incelendi. İki ZIP CRC kontrolünü geçti. 563 test geçti, 2 test atlandı. KiCad 10 hata düzeyinde DRC sonucu 0 ihlal, 0 bağlantısız pad. Fiziksel test yapılmadı. Sürücü modellerine özel bağlantılar ve standart uygunluğu doğrulanmadı. Eski kullanıcı belgeleri karşılaştırma için korunmuştur.

Genel enerji izolasyonu yaklaşımı için [OSHA 1910.147](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147) incelendi. Yerel mevzuat değerlendirmesi kapsam dışındadır.

## Yeniden oluşturma

Proje kökünde PyMuPDF ve Pillow kurulu Python ile `python docs/Y19/build.py` çalıştırın. Kaynak metinlerde # sayfa, ## ara başlık, @ görsel, | tablo satırı, > uyarı belirtir. PDF ve HTML dosyaları aynı kaynaktan üretilir.
