# EV40 Controller — Son Kullanıcı Kılavuzu

**Hidrolik Asansör Kontrol Kartı Web Arayüzü Kullanım ve Devreye Alma Rehberi**

---

## İçindekiler

1. [Giriş ve Sistem Özeti](#1-giriş-ve-sistem-özeti)
2. [Kullanıcı Rollerine Göre Kullanım Senaryoları](#2-kullanıcı-rollerine-göre-kullanım-senaryoları)
3. [İlk Bağlantı, Menü Yapısı ve Güvenlik](#3-ilk-bağlantı-menü-yapısı-ve-güvenlik)
4. [Standart Ekranlar (Günlük Kullanım ve Temel Kurulum)](#4-standart-ekranlar-günlük-kullanım-ve-temel-kurulum)
   - [4.1 Ana Sayfa](#41-ana-sayfa)
   - [4.2 Kurulum Sihirbazı (5 Adım)](#42-kurulum-sihirbazı-5-adım)
   - [4.3 Seferler](#43-seferler)
   - [4.4 Giriş / Çıkış](#44-giriş--çıkış)
   - [4.5 Wi-Fi](#45-wi-fi)
   - [4.6 Sistem](#46-sistem)
5. [Uzman Ekranları (İleri Düzey Ayar ve Teşhis)](#5-uzman-ekranları-i̇leri-düzey-ayar-ve-teşhis)
   - [5.1 Ayrıntılı Durum ve Manuel Sürüş (Bas-Bırak)](#51-ayrıntılı-durum-ve-manuel-sürüş-bas-bırak)
   - [5.2 Sürücü](#52-sürücü)
   - [5.3 Motor](#53-motor)
   - [5.4 Hidrolik](#54-hidrolik)
   - [5.5 Hız Eğrisi](#55-hız-eğrisi)
   - [5.6 Çalışma Modu](#56-çalışma-modu)
   - [5.7 Kuyu (Enkoder)](#57-kuyu-enkoder)
   - [5.8 Limitler](#58-limitler)
   - [5.9 Kompanzasyon](#59-kompanzasyon)
   - [5.10 Loglar](#510-loglar)
   - [5.11 Gelişmiş](#511-gelişmiş)
6. [Sık Karşılaşılan Hatalar ve Çözümleri](#6-sık-karşılaşılan-hatalar-ve-çözümleri)
7. [Sıkça Sorulan Sorular (SSS) ve Terimler Sözlüğü](#7-sıkça-sorulan-sorular-sss-ve-terimler-sözlüğü)

---

## 1. Giriş ve Sistem Özeti

**EV40 Controller**, hidrolik asansörlerde pompa motorunu süren frekans invertörünü (sürücüyü) ve hidrolik valf bobinlerini akıllı biçimde yöneten kontrol kartının web arayüzüdür. Herhangi bir özel bilgisayar programına ihtiyaç duymadan; telefon, tablet veya dizüstü bilgisayar tarayıcısı üzerinden çalışır.

### Bu arayüz ile neler yapılabilir?
- Asansörün o anki durumunu (**Bekliyor**, **Yukarı**, **Aşağı**, **Revizyon**), sistem basıncını (**bar**), yağ sıcaklığını (**°C**), motor frekansını (**Hz**) ve akımını (**A**) anlık izlemek,
- Son 50 seferin hız/basınç/akım grafiklerini ve sefer tablosunu incelemek,
- 5 adımlı **Kurulum Sihirbazı** ile sürücü, motor, hidrolik ve hız ayarlarını kolayca yapmak,
- **Valf Profili** kütüphanesinden kullanılan valf bloğunu (Blain EV40/EV4/SEV, GMV 3010/NGV, Bucher LRV/iValve, Moris/Algi) tek tıkla seçmek,
- Pano sinyali yokken **Bas-Bırak Manuel Sürüş** ile kabini güvenli şekilde test etmek,
- Olası arıza durumlarında **Teşhis Paketi İndir (.zip)** ve **Logları indir** butonlarıyla tüm kayıtları dışa aktarmak.

---

## 2. Kullanıcı Rollerine Göre Kullanım Senaryoları

### 2.1 Bina Yöneticisi / Operatör (Temel İzleme)
Teknik ayarlara girmeden yalnızca asansörün sağlığını ve son seferlerini takip etmek isteyen kullanıcılar içindir.
1. Kartın Wi-Fi ağına bağlanıp tarayıcıdan arayüzü açın.
2. **Ana Sayfa** üzerinden **Sistem Sağlığı** kutusunun *"✓ Her şey yolunda"* gösterdiğini doğrulayın.
3. **Ölçümler** kartından basınç (`bar`) ve yağ sıcaklığı (`°C`) değerlerine göz atın.
4. Bir şikâyet varsa **Seferler** sekmesine geçerek son yolculukların süresini ve basıncını kontrol edin.

### 2.2 Saha Bakım Teknisyeni (Servis ve Arıza Giderme)
Sahada kablolama, sensör kalibrasyonu, manuel hareket testi ve arıza teşhisi yapan teknisyenler içindir.
1. Kart üzerindeki `SW_CFG-1 (AP)` anahtarını **ON** konumuna getirip `ev40-ap` ağına bağlanın.
2. **Ana Sayfa → Kumanda Sinyalleri** bölümünden asansör panosundan gelen `A, B, D, C, I` harflerinin doğru yandığını kontrol edin.
3. **⚙ Uzman ayarları ▾ → Ayrıntılı Durum** sekmesine geçin:
   - Kabin dururken **Sensör Sıfır Kalibrasyonu (Zero-Point)** butonuna basarak basınç sıfır noktasını kalibre edin.
   - Pano sinyali yokken **Manuel Sürüş (Bas-Bırak)** alanından **▲ YUKARI (Basılı Tut)** veya **▼ AŞAĞI (Basılı Tut)** butonlarıyla kabini test edin.
4. Uzaktan destek gerekiyorsa **Wi-Fi** sekmesinden kartı telefonunuzun paylaşım ağına bağlayın veya **Teşhis Paketi İndir (.zip)** ile arıza paketini indirin.

### 2.3 Devreye Alma Mühendisi / Uzman (Tam Kurulum)
Yeni bir asansörü ilk kez devreye alan veya valf/sürücü/kuyu ayarlarını optimize eden mühendisler içindir.
1. **Kurulum Sihirbazı** ekranındaki 5 adımı (1: Sürücü → 2: Motor etiketi → 3: Hidrolik → 4: Hızlar → 5: Deneme) sırayla tamamlayın.
2. **Giriş / Çıkış** sekmesinden **Valf Profili**, **Sensör & Genişleme Ayarları (J13 · J18 · J22 PWM · J23 CAN)** ve **G1–G4 / Ç1–Ç7** atamalarını yapın.
3. **⚙ Uzman ayarları ▾** menüsünü açarak **Sürücü**, **Motor** (Auto-Tuning hazırlığı ve SEIM pompa seçimi), **Hız Eğrisi**, **Kuyu**, **Limitler**, **Kompanzasyon** ve **Gelişmiş** sekmelerinden ince ayarları tamamlayın.

---

## 3. İlk Bağlantı, Menü Yapısı ve Güvenlik

### 3.1 Arayüze Bağlanma
1. Kontrol kartı üzerindeki `SW_CFG-1 (AP)` DIP anahtarını **ON** konumuna alın.
2. Telefon veya bilgisayarınızın Wi-Fi ayarlarından `ev40-ap` (kartın kendi yayını) ağına bağlanın.
3. Tarayıcınızı açın ve adres çubuğuna `http://192.168.4.1:8080` yazın.
4. Sağ üst köşedeki durum kapsülü yeşil renkli **`● çevrim içi`** durumuna geçtiğinde kartla iletişim kurulmuş demektir.

### 3.2 İki Seviyeli Menü Yapısı
Arayüz, karmaşayı önlemek için iki katmanlı tasarlanmıştır:
- **Standart Menü (Üst Satır):** Her zaman görünür — `Ana Sayfa`, `Kurulum Sihirbazı`, `Seferler`, `Giriş / Çıkış`, `Wi-Fi`, `Sistem`.
- **Uzman Menüsü (Alt Satır):** Sağ üstteki **`⚙ Uzman ayarları ▾`** butonuna basıldığında açılır (veya **Sistem → Uzman ayarlarını göster** butonundan). Bu tercih tarayıcınızda hatırlanır.

### 3.3 Servis PIN Koruması
Bazı kritik ayar değişikliklerinde sistem sizden **"Servis PIN giriniz:"** penceresi ile PIN isteyebilir (`HTTP 401`). Geçerli PIN girildiğinde oturum boyunca (`sessionStorage`) hatırlanır ve tekrar sorulmaz.

---

## 4. Standart Ekranlar (Günlük Kullanım ve Temel Kurulum)

### 4.1 Ana Sayfa

![Ana Sayfa ekran görüntüsü](images/01_ana_sayfa.png)

Ana Sayfa, sisteme girdiğinizde karşılaştığınız özet kontrol panelidir:
- **Üst Durum Kartı:** Kabinin o anki durumunu (**Bekliyor**, yön veya revizyon durumu) ve kısa açıklamasını gösterir.
- **Sistem Sağlığı:** Sistemde sorun yoksa yeşil kutuda **`✓ Her şey yolunda`** yazar. Bir uyarı veya hata sayacı varsa kutu sarıya/kırmızıya döner ve **Uyarıları Temizle** ile **Olay kaydını aç →** butonları görünür.
- **Ölçümler:** 4 ana kutuda anlık **BASINÇ (bar)**, **YAĞ (°C)**, **MOTOR (Hz)** ve **AKIM (A)** değerlerini gösterir.
- **Kumanda Sinyalleri:** Asansör panosundan gelen **`A` (yukarı yavaş)**, **`B` (yukarı hızlı)**, **`D` (aşağı yavaş)**, **`C` (aşağı hızlı)** ve **`I` (revizyon)** sinyallerini canlı lamba olarak gösterir. Sinyal gelen harf yeşile döner.
- **Hızlı Erişim Kartları:** En alttaki 4 buton sizi doğrudan **Kurulum Sihirbazı**, **Seferler**, **Giriş / Çıkış** veya **Ayrıntılı Durum** sayfalarına götürür.

---

### 4.2 Kurulum Sihirbazı (5 Adım)

![Kurulum Sihirbazı ekran görüntüsü](images/02_kurulum_sihirbazi.png)

Yeni kurulumda gereken temel ayarları 5 numaralı kart hâlinde sunar. Kaydetmek kabini hareket ettirmez; kontrolcüyü yeniden başlatmanız istenirse bunu **kabin dururken** yapın.

1. **Adım 1 — Sürücü:** Bağlı invertörün marka/model özetini gösterir. Değiştirmek için **Sürücü seç / değiştir →** butonuna basın.
2. **Adım 2 — Motor etiketi:** Motor plakasından okuyarak **Gerilim (V)**, **Akım (A)**, **Güç (kW)**, **Devir (dev/dk)** ve **Frekans (Hz)** alanlarını doldurun ve **Kaydet** butonuna basın. Ayrıntılar için **Tüm motor ayarları →** bağlantısını kullanın.
3. **Adım 3 — Hidrolik:** **Silindir (ram) çapı (mm)**, **Silindir sayısı (adet)**, **Askı oranı (1 veya 2)** ve **Pompa debisi (50 Hz, l/dk)** değerlerini girip **Kaydet** butonuna basın.
4. **Adım 4 — Hızlar:** **Seyir hızı (m/s)**, **Kat hizalama hızı (m/s)**, **Kalkış (hızlanma) süresi (s)** ve **Duruş (yavaşlama) süresi (s)** değerlerini ayarlayıp **Kaydet** butonuna basın.
5. **Adım 5 — Deneme:** Kabin boşken yapılacak 4 maddelik kontrol listesini (Kumanda sinyalleri, yukarı/aşağı sefer, Seferler grafiği, Sistem sağlığı) ve **Ana Sayfa** / **Seferler** kısayol butonlarını içerir.

---

### 4.3 Seferler

![Seferler ekran görüntüsü](images/03_seferler.png)

Son yolculukların grafiksel ve tablosal kaydını tutar (son 50 sefer, saniyede 5 örnekle kalkıştan duruştan 2 sn sonrasına kadar):
- **Sefer Grafiği:** Üstteki açılır listeden (`#trace-select`) incelemek istediğiniz seferi seçin, **Yenile** butonuna basın. Altında **Frekans (Hz)**, **Basınç (bar)** ve **Motor akımı (A)** grafikleri çizilir.
- **Seferler Tablosu:** `#`, `Yön`, `Süre`, `Basınç` ve `Sıcaklık` sütunlarıyla tüm kayıtları listeler.
- **Geçmişi Temizle:** Kırmızı buton tüm kayıtlı sefer geçmişini sıfırlar (yalnızca bakım sonrası temiz başlangıç gerektiğinde kullanın).

---

### 4.4 Giriş / Çıkış

![Giriş / Çıkış ekran görüntüsü](images/04_giris_cikis.png)

Donanım üzerindeki valf bloğunu, genişleme sensörlerini ve programlanabilir giriş/çıkış klemenslerini yönetir:
1. **Valf Bloğu ve Vana Röleleri (K1–K3):**
   - **Valf Profili** listesinden sisteminize uygun profili seçin (*GMV / Blain / Bucher*, *Blain EV40*, *Blain EV4*, *Blain SEV*, *GMV 3010 / NGV*, *Bucher LRV / VF-LRV*, *Bucher iValve*, *Moris VEM / Algi AZRS*, *EV40 (Klasik)* veya *Özel*).
   - **K1 (J4) Rölesi İşlevi** alanında *Yukarı Valf*, *A3 / Emniyet Valfi* veya *Kapalı / Kullanılmıyor* seçilebilir. Ardından **Valf Ayarını Kaydet** butonuna basın.
2. **Sensör & Genişleme Ayarları (J13 · J18 · J22 PWM · J23 CAN):**
   - **J13 (Yedek 4–20 mA):** *Kullanılmıyor*, *4–20 mA Debimetre (L/dk)*, *2. Basınç Sensörü (bar)* veya *4–20 mA Yağ Sıcaklığı (°C)* + **J13 Üst Ölçek**.
   - **J18 (A/B Hızlı Pulse):** *Kuyu Enkoderi*, *Pulse Debimetre (Tek Kanal A)* veya *Çift Kanallı A/B Debimetre (Kracht/VSE)* + **Debimetre Kalibrasyonu (Pals / Litre)**.
   - **J22 Oransal PWM Frekansı (Hz, 50–1500)** ve **J22 PWM Çıkışları Aktif (24 V, 2.5 A)** onay kutusu.
   - **J23 CAN-Bus (CANopen Lift) Hızı** (`125 / 250 / 500 kbps`) ve **J23 CAN-Bus Aktif** onay kutusu. Kaydetmek için **Sensör & Genişleme Kaydet** butonuna basın.
3. **Giriş / Çıkış (G1–G4 ve Ç1–Ç7):**
   - **Girişler** bölümünde `G1–G4` klemenslerine işlev atanır ve normalde kapalı kontaklar için `NC` kutusu işaretlenir (`G1` 24–230 V AC/DC, `G2–G4` 24 V DC'dir).
   - **Çıkışlar** bölümünde `Ç1–Ç7` klemenslerine işlev atanır, `Ters` kutusuyla çıkış terslenebilir ve kabin dururken **Test** düğmesiyle çıkış kontağı 2 saniye kapatılarak denenebilir. Kaydetmek için **Kaydet** butonuna basın.

---

### 4.5 Wi-Fi

![Wi-Fi ekran görüntüsü](images/05_wifi.png)

Kartı sahadaki bir Wi-Fi ağına (veya teknisyen telefonunun internet paylaşımına) bağlamak için kullanılır:
- **Şu anki bağlantı:** Kartın o an bağlı olduğu ağı gösterir.
- **Ağ adı** ve **Şifre:** Çevredeki ağlar alttaki **Görünen ağlar** tablosunda (`Güvenlik`, `Sinyal`) listelenir. İsterseniz listeden seçip şifreyi yazın ve **Bağlan** butonuna basın; ağ listesini tazelemek için **Listeyi yenile** kullanın.
- **Wi-Fi olayları:** Bağlantı geçmişini (`data/wifi.log`) gösterir; **Logları indir** butonuyla kayıtları indirebilirsiniz.

> **Not:** Kart yeni bir ağa bağlanırken mevcut ağdan ayrılır; bağlantınız kısa süreli kopabilir. Kart yeni ağa bağlanamazsa otomatik olarak eski ağına döner.

---

### 4.6 Sistem

![Sistem ekran görüntüsü](images/06_sistem.png)

- **Sistem Bilgisi:** Cihazın **Kimlik**, **Sürüm** ve **Çalışma süresi** bilgilerini salt okunur olarak gösterir.
- **Uzman Ayarları:** İkinci menü satırını açıp kapatmak için **Uzman ayarlarını göster** / **Uzman ayarlarını gizle** butonunu içerir.

---

## 5. Uzman Ekranları (İleri Düzey Ayar ve Teşhis)

Bu ekranlara üst menünün sağındaki **`⚙ Uzman ayarları ▾`** butonuna tıklayarak ulaşabilirsiniz.

### 5.1 Ayrıntılı Durum ve Manuel Sürüş (Bas-Bırak)

![Ayrıntılı Durum ekran görüntüsü](images/07_ayrintili_durum.png)

- **Anlık Durum:** Basınç (`bar`), Yağ Sıcaklığı (`°C`), Referans Frekansı (`Hz`), Çıkış Frekansı (`Hz`) ve Motor Akımı (`A`) değerlerini yüksek hassasiyetle gösterir.
- **Manuel Sürüş (Bas-Bırak):** Pano sinyali yokken test hareketi yaptırır. **Yukarı Hız (Hz, 5–25)** kutusundan hızı belirleyip **▲ YUKARI (Basılı Tut)** veya **▼ AŞAĞI (Basılı Tut)** butonuna basılı tutun. Parmağınızı çektiğinizde veya bağlantı koptuğunda **0,7 sn içinde** otomatik durur.
- **Canlı Grafik:** Son 2 dakikayı saniyede bir güncelleyerek Frekans, Basınç ve Motor akımı eğrilerini çizer.
- **Yön Sinyalleri:** Yukarı ve Aşağı yön girişlerinin anlık durumunu gösterir.
- **Alarm & Hata Sayaçları:** Oluşan hata sayılarını listeler. Altındaki butonlar:
  - **Sayaçları Sıfırla**
  - **Teşhis Paketi İndir (.zip)** (ayarlar, seyirler, alarmlar ve loglar tek pakette)
  - **Sensör Sıfır Kalibrasyonu (Zero-Point)** (kabin dururken basınç sensörü sıfırını kalibre eder)

---

### 5.2 Sürücü

![Sürücü ekran görüntüsü](images/08_surucu.png)

- **Marka** ve **Model** açılır listelerinden bağlı frekans invertörünü seçin ve **Modbus adresi** değerini (ör. Yaskawa'da `1F (hex) = 31`) girin. ABB sürücülerde ek olarak **Frekans ölçeği (%100 referans)** alanı görünür.
- **Kaydet** butonuna bastıktan sonra değişikliğin geçerli olması için kabin dururken **Kontrolcüyü Yeniden Başlat** butonuna basın.
- Alttaki **Kurulum Adımları** kartı, seçtiğiniz sürücü markası için sürücü tuş takımından yapılacak ayarları ve kontrolcünün otomatik yazdığı parametreleri listeler.

---

### 5.3 Motor

![Motor ekran görüntüsü](images/09_motor.png)

- **SB Motor modeli:** Katalogdan bir motor seçerek alanları otomatik doldurabilir veya motor plakasındaki **Motor voltajı (V)**, **Motor frekansı (Hz)**, **Motor gücü (kW)**, **Motor akımı (A)**, **Devir hızı (RPM)**, **Boşta akım (A)**, **Sargı direnci (Ω)** ve **Kutup sayısı (pole)** değerlerini elle girebilirsiniz.
- **Kaydet** ayarları saklar; **Sürücüye Şimdi Yaz** ise yeniden başlatmaya gerek kalmadan değerleri anında sürücünün E1/E2 parametrelerine yazar.
- **Motor Tanıma (Auto-Tuning) hazırlığı:** **T1 Alanlarını Sürücüye Yaz** butonu, sürücünün T1 menüsünü önceden doldurur (başlatma işlemi güvenlik gereği sürücünün kendi tuş takımından yapılır).
- **SEIM Pompa modeli & Debi Önerisi:** Pompa modelini seçip **Kaydet** dediğinizde sistem basınç artışına göre pompa iç kaçağını (slip) otomatik telafi eder. Alttaki **Pompa mili devri (RPM)** ve **Yağ viskozitesi (`50 cSt` / `25 cSt`)** ile hesaplanan debiyi **Kurulum → Pompa nominal debisi alanına yaz** butonuyla aktarabilirsiniz.

---

### 5.4 Hidrolik

![Hidrolik ekran görüntüsü](images/10_hidrolik.png)

Fiziksel kuyu ve silindir ölçülerini tanımlar:
- **Ram çapı (mm)**, **Ram sayısı (adet)**, **Süspansiyon oranı (`1` veya `2`)**, **Pompa nominal debisi (l/dk, 50Hz'de)**, **Kalibrasyon faktörü** ve **Kalibrasyon ofseti**.
- Saha ölçümünde gerçek hız hesaplanandan yavaşsa *Kalibrasyon faktörü* artırılır, hızlıysa azaltılır. Değişiklikleri **Kaydet** butonuyla saklayın.

---

### 5.5 Hız Eğrisi

![Hız Eğrisi ekran görüntüsü](images/11_hiz_egrisi.png)

Asansörün hız profilini ve rampa sürelerini belirler:
- **Nominal (yüksek) hız (m/s)**, **Levelling (kat hizalama) hızı (m/s)**, **Re-levelling hızı (m/s)**, **Ara (inceleme) hızı (m/s)**
- **İvmelenme süresi (s)**, **Yavaşlama süresi (s)**, **Yavaştan hızlıya geçiş süresi (s)**, **Kalkış basınç bekleme süresi (s)**, **Seviyeleme kalkış yumuşatma süresi (s)**, **Soft-stop süresi (s)**
- Her alanın altında bulunan kaydırma çubuğu (slider) ve yeşil/kırmızı ok açıklamaları, değer artırılıp azaltıldığında ne olacağını sade biçimde anlatır. Kaydetmek için **Kaydet** butonuna basın.

---

### 5.6 Çalışma Modu

![Çalışma Modu ekran görüntüsü](images/12_calisma_modu.png)

**Mod** açılır listesinden seçim yapıp **Uygula** butonuna basın:
- **0 — Normal çalışma:** Standart yolcu taşıma modu.
- **1 — Öğrenme modu:** Yeterli sayıda yukarı seferi sonrasında gerçek basınç verisinden kalkış eşikleri (`min_raise` / `min_drop`) için öneri üretir (alttaki *Öğrenme Durumu* kartında görünür).
- **2 — Basınç tahliye testi:** Bakım amaçlı özel test modu.

---

### 5.7 Kuyu (Enkoder)

![Kuyu Enkoderi ekran görüntüsü](images/13_kuyu.png)

`J18` klemensine bağlı kuyu enkoderi ve **Mesafeye Göre Yavaşlama** ayarlarını içerir:
- **Enkoder bağlı** onay kutusu, **Darbe / tur** ve **Kasnak çapı (mm)** (değişiklik yeniden başlatma gerektirir).
- **Mesafeye göre yavaşlama açık**, **Hedef yavaş seyir (mm)**, **Güvenlik payı (mm)**, **Öğrenme sefer sayısı**, **Pencere (son N sefer)**.
- Kaydetmek için **Kaydet**, öğrenilen kuyu mesafelerini silmek için **Öğrenilenleri Sil**, alttaki tabloyu güncellemek için **Yenile** butonunu kullanın.

---

### 5.8 Limitler

![Limitler ekran görüntüsü](images/14_limitler.png)

- **Alarm 1** ve **Alarm 2** için alt/üst basınç (`bar`), maksimum sıcaklık (`°C`) ve **NC (normalde kapalı kontak)** seçenekleri.
- **Max levelling süresi (s)** ve **Frekans artış yüzdesi (%/3sn)** (zayıf pompada kat hizalama uzarsa frekansı kademeli artırır).
- **Sürücü max frekansı (E1-04, Hz)** ve **Güç limiti (kW)**. Kaydetmek için **Kaydet** butonuna basın.

---

### 5.9 Kompanzasyon

![Kompanzasyon ekran görüntüsü](images/15_kompanzasyon.png)

Yük altında sürücüye gönderilen tork telafi değerini (`C4-01`) hesaplayan modelin parametreleridir:
- **Normalize kayıp faktörü (rc)**, **Sıfır basınç kaybı (zero)**, **Motor kayma kompanzasyonu (slip_factor)**, **Viskozite doğrusallığı (vpower)**, **Tork kazanç faktörü** ve **Taban tork kazancı**. Ayarladıktan sonra **Kaydet** butonuna basın.

---

### 5.10 Loglar

![Loglar ekran görüntüsü](images/16_loglar.png)

Sistemin kalıcı olay günlüğünü (`data/app.log`) canlı renkli satırlar hâlinde (`ERROR` kırmızı, `WARNING` sarı, `INFO` mavi, `DEBUG` gri) gösterir:
- **Otomatik yenile (3sn)** onay kutusu ile canlı takip açılıp kapatılabilir.
- **Şimdi Yenile** ve **Logları indir** butonlarıyla loglar güncellenebilir veya dosya olarak indirilebilir.

---

### 5.11 Gelişmiş

![Gelişmiş Parametreler ekran görüntüsü](images/17_gelismis.png)

- **Sürekli Adaptif Öğrenme:** *Tüm sürüşleri takip et ve valf basıncını otomatik ayarla* seçeneğini açıp **Kaydet** butonuna bastığınızda sistem yağ sıcaklığı ve aşınma değişimlerine göre kalkış/duruş yumuşaklığını arka planda uyarlar.
- **Sık kullanılan parametreler & Ham Register Erişimi:** Tablodan bir parametreye tıkladığınızda **Parametre etiketi** otomatik dolar (veya **ham adres** yazılır). **Oku** ve **Yaz** butonlarıyla doğrudan sürücü register'larına erişilir. *Dikkat: Yanlış register'a yazmak sürücüye zarar verebilir.*

---

## 6. Sık Karşılaşılan Hatalar ve Çözümleri

| Sorun / Hata | Olası Neden | Çözüm |
| :--- | :--- | :--- |
| **Tarayıcıda `http://192.168.4.1:8080` açılmıyor** | `SW_CFG-1 (AP)` kapalı veya cihaz başka Wi-Fi ağında | Kart üzerindeki 1. DIP anahtarı **ON** yapın, `ev40-ap` ağına bağlanın ve sayfayı yenileyin. |
| **Sağ üstte kırmızı `bağlantı yok` uyarısı** | Wi-Fi kopması veya kontrolcü servisinin yeniden başlaması | Wi-Fi bağlantınızı kontrol edin; kontrolcüyü yeniden başlattıysanız 5–10 sn bekleyin. |
| **Ayar kaydederken `"Servis PIN giriniz:"` çıkıp hata veriyor** | Yetkisiz işlem (`401`) veya yanlış PIN | Doğru Servis PIN'ini girin. |
| **Giriş kutusu kırmızı çerçeveli uyarı veriyor** | Değer izin verilen resmi aralığın dışında veya geçersiz adım | Kutu altındaki *"İzin verilen aralık: ..."* mesajına uygun bir değer girin. |
| **Bas-Bırak Manuel Sürüş çalışmıyor** | Asansör panosundan aktif yön sinyali geliyor | **Ana Sayfa → Kumanda Sinyalleri** bölümündeki `A, B, C, D, I` lambalarının sönük olduğunu doğrulayın. |
| **Aşağı komutta röle çekiyor ama valf açmıyor** | `J20` klemensinde bobin beslemesi yok veya `F5 (5 A)` sigortası atmış | Pano emniyet devresi beslemesini ve kart üzerindeki `F5` sigortasını kontrol edin. |
| **`SIU-1` takip sapması veya `zero_point_drift` uyarısı** | Basınç sensörü sıfırı kaymış veya valf komutu ile gerçek tepki uyuşmuyor | Kabin dururken **Ayrıntılı Durum → Sensör Sıfır Kalibrasyonu (Zero-Point)** butonuna basın; `J24`/`J12` kablolarını kontrol edin. |
| **Sürücü haberleşme hatası / `3` flaş** | `J11` RS-485 `A+/B-` ters veya Modbus adresi/hızı uyumsuz | **Sürücü** sekmesindeki `Modbus adresi` ile sürücü `H5-01` ve `H5-02` ayarlarını eşleştirin. |

---

## 7. Sıkça Sorulan Sorular (SSS) ve Terimler Sözlüğü

### Sıkça Sorulan Sorular
- **Ayarları kaydedersem asansör aniden hareket eder mi?**
  Hayır. Parametre kaydetmek kabini hareket ettirmez. Yalnızca yeniden başlatma gereken durumlarda işlemi kabin dururken yapmanız önerilir.
- **Uzman ayarlarını açmazsam normal çalışmada bir şey eksik kalır mı?**
  Hayır. Standart menüdeki 6 sekme günlük izleme, kurulum sihirbazı, valf/I/O seçimi ve Wi-Fi için yeterlidir.
- **Uzaktan destek için ne göndermeliyim?**
  **Ayrıntılı Durum** sekmesindeki **Teşhis Paketi İndir (.zip)** butonuna basıp oluşan `ev40-teshis.zip` dosyasını paylaşmanız yeterlidir.

### Sade Terimler Sözlüğü
- **bar:** Hidrolik yağ basıncı birimi.
- **Hz (Hertz):** Sürücünün pompa motoruna gönderdiği hız/frekans birimi (`0 Hz` durur, `50 Hz` tam hız).
- **Levelling / Re-levelling:** Kabinin kat hizasına yavaşça yanaşması ve yük değişince kat seviyesini düzeltmesi.
- **PWM (Oransal Sürüş):** Valf bobinine tam aç/kapa yerine ince ayarlı güç göndererek yumuşak akış sağlama yöntemi.
- **Zero-Point (Sıfır Kalibrasyonu):** Kabin dururken basınç sensörünün başlangıç noktasını sıfırlama işlemi.
- **Modbus / RS-485:** Kart ile frekans invertörü arasındaki dijital haberleşme hattı.
