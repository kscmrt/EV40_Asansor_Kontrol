# Kullanım ve arıza takibi
@01
## İlk bakışta hangi sayfaya gitmeliyim?
2 · Bağlantı ve cihaz kimliği   /   3 · Günlük kontrol   /   4 · Arıza kaydı
5 · Uyarıların anlamı   /   6–7 · Ekran rehberi   /   8 · Servis formu
> Bina sorumlusu için ilk dört sayfa yeterlidir. Ayar yazma, çıkış testi ve hareket komutları yetkili servis kapsamındadır. Ekranlar örnektir. Görsellerdeki değerleri kendi tesisinize aktarmayın.
# Doğru cihaza bağlanın
@06
## 01   Kurulum tipini öğrenin
Kurulum kaydından ağ adını ve adresi alın. ev40m ağ adı, ev40-ap bağlantı profilidir. Ağ şifresiz görünüyorsa bağlanmayın ve servise bildirin.
|Kurulum kaydı|Tarayıcıya yazılacak örnek adres
|Pi kurulum rehberi • NetworkManager|http://10.42.0.1:8080
|install-wifi-ap.sh • eski erişim noktası|http://192.168.4.1:8080
## 02   Kimliği doğrulayın
Telefonu yetkili servis ağına bağlayın. İnternet olmadığı uyarısı yerel erişime engel olmayabilir. Tarayıcıda kayıtlı adresi açın. Sistem ekranındaki kimlik ve sürümü servis kaydıyla karşılaştırın.
> Sayfa açılmazsa bağlı olduğunuz ağı ve telefonun gösterdiği ağ geçidini kaydedin. Kimlik farklıysa işlem yapmayın. Servis PIN’i istenirse yetkili kişiye başvurun.
# Günlük kontrolü kaydedin
@03
## 01   Ana Sayfa
Bağlantı göstergesini ve Sistem Sağlığı mesajını okuyun. Basınç (bar), yağ sıcaklığı (°C), motor frekansı (Hz) ve akımı (A) aynı saatle not edin. Boş alanı sıfır olarak kaydetmeyin.
## 02   Seferler
Olay saatine en yakın kaydı seçin. Yönü ve süreyi not edin. Aynı yöndeki önceki kayıtla karşılaştırın. Fark gördüğünüz aralığın ekran görüntüsünü alın.
## 03   Sonucu bildirin
Örnek kayıt • 14.32, aşağı yönde, iki seferde aynı uyarı. Basınç alanı boş. Bağlantı göstergesi çevrim içi. Ekran görüntüsü eklendi.
> Bağlantı kesilirse eski değerleri güncel kabul etmeyin. Beklenmeyen hareket veya olağan dışı ses varsa kullanımı durdurun ve tesisin acil durum prosedürünü uygulayın.
# Servise kanıt hazırlayın
@07
## 01   Olayı koruyun
Ana Sayfa üzerindeki mesajı ve saati kaydedin. Sistem bölümünde Uzman ayarlarını göster seçeneğini açın. Ayrıntılı Durum ekranına geçin. Sayaçları sıfırlamayın ve uyarıları temizlemeyin.
## 02   Teşhis dosyasını alın
Alarm ve hata sayaçlarının altındaki Teşhis Paketi İndir (.zip) düğmesini seçin. İndirilenler klasöründe ev40-teshis.zip dosyasını bulun. Arşivin açıldığını ve boş olmadığını kontrol edin.
## 03   İndirme başarısızsa
Loglar ekranında Şimdi Yenile ve ardından Logları indir seçeneklerini kullanın. İndirme yine başarısızsa hata metnini, cihaz kimliğini ve ekran görüntüsünü kaydedin.
> Bu işlem için Manuel Sürüş veya Basınç sapma referansını kaydet düğmesine basmayın. Teşhis dosyaları ayar ve işletme bilgisi içerebilir. Yalnızca yetkili servisle paylaşın.
# Uyarı ne anlatıyor?
## Ekranda gördüğünüz metne göre ilerleyin
|Belirti|Anlamı ve ilk işlem
|Bağlantı yok|Veri yenilenmiyor olabilir. Ağ ve cihaz kimliğini sayfa 2 ile karşılaştırın.
|401 veya PIN isteği|İşlem yetki gerektiriyor. Parola denemelerini bırakın. İstenen işlemi servise bildirin.
|Takip sapması|Yukarı komutunda hedef en az 8 Hz iken sürücü çıkışıyla fark 3 saniye boyunca 5 Hz’i aşmış olabilir. Hedef ve çıkış frekanslarını birlikte kaydedin.
|Sıfır noktası kayması|Yön komutu yokken basınç -0,5 barın altındadır veya kayıtlı referanstan fark 1,5 barı aşmıştır. Yük durumunu ve ölçümü kaydedin.
|U17 ölçümü geçersiz|Besleme izleme verisi yok. Son değerle karar vermeyin. Ayrıntılı Durum ekranındaki mesajı kaydedin.
|24 V düşük|Ölçüm 20 V altına düşmüş. Uyarı 21 V ve üzerindeki geçerli ölçümle kalkar. Servise bildirin.
|Kart aşırı sıcak|Yazılım Pi işlemci sıcaklığını izler. Bu değer yağ veya röle sıcaklığını göstermez. Uyarı saatini ve tekrar sıklığını kaydedin.
|Röle göstergesi aktif, yanıt yok|Gösterge tek başına bobin akımını veya valf hareketini doğrulamaz. Komutu tekrarlamadan servis çağırın.
## Basınç sapma referansı ne işe yarar?
İşlev, okunan basıncı sapma takibi için belleğe alır. Duran kabinde de basınç bulunabilir. Yanlış referans sonraki uyarıların yorumunu değiştirir. Geçersiz örnekler reddedilir. Yeniden başlatıldığında referans silinir.
> Uyarı kaybolsa bile tekrar eden olayı tarih ve saatle raporlayın. Eşikler yazılımın uyarı koşullarıdır. Tesisin kabul sınırları için onaylı proje kaydını kullanın.
# Standart ekranlar
@04
|Ekran|Ne okunur?|Servise aktarılacak bilgi
|Ana Sayfa|Durum ve kumanda sinyalleri|A/B yukarı, C/D aşağı, I revizyon. Yanan harfleri yazın.
|Kurulum Sihirbazı|Devreye alma adımları|Eksik adımı ve kayıt uyarısını belirtin.
|Seferler|Geçmiş hareket kayıtları|Olay saati, yön ve süre
|Giriş / Çıkış|Valf profili, K1 işlevi ve giriş atamaları|Etiket ile görünen profil farklıysa kaydetmeden çıkın.
|Wi-Fi|Bağlı ağ ve görünen ağlar|Ağ adını kaydedin. Parolayı görüntüden çıkarın.
|Sistem|Kimlik, sürüm ve çalışma süresi|Beklenmedik yeniden başlatma varsa çalışma süresini bildirin.
> Test düğmesi fiziksel çıkışı değiştirebilir. Sadece göstergeyi okumak için Test veya Kaydet düğmesine basmayın.
# Uzman ekranlarında inceleme
@16
|İncelenen konu|Bakılacak ekranlar ve kayıt
|Olay sırası|Ayrıntılı Durum ve Loglar. Aynı zaman aralığındaki sayaç, frekans ve hata metnini eşleştirin.
|Sürücü ve motor|Sürücü ile Motor. Model, iletişim durumu ve motor etiketi arasındaki farkları listeleyin.
|Hidrolik sistem|Hidrolik ve Kompanzasyon. Sensör ölçeğini ve yağ sıcaklığını aynı kayda ekleyin.
|Seyir|Hız Eğrisi ve Çalışma Modu. Seçili modu ve hangi yönde sorun görüldüğünü yazın.
|Konum|Kuyu ve Limitler. Enkoder seçimini ve uyarı veren sınırı kaydedin.
|Servis ayarları|Gelişmiş. Değişiklikten önce mevcut ayarları ve geri dönüş planını belgeleyin.
> Manuel sürüşteki 0,70 saniyelik komut zaman aşımı fiziksel duruş süresini garanti etmez. Bu rehber hareket deneyi veya devreye alma izni vermez.
# Servis bildirim formu
## Bir olay için tek form kullanın
|Kayıt|Doldurulacak alan
|Tesis ve asansör numarası|............................................................
|Tarih, saat ve saat dilimi|............................................................
|Cihaz kimliği ve sürüm|............................................................
|Bağlantı durumu|............................................................
|Yön, kat ve yük durumu|............................................................
|Aktif sinyaller|A (   )   B (   )   C (   )   D (   )   I (   )
|Basınç ve yağ sıcaklığı|................... bar          ................... °C
|Frekans ve akım|................... Hz           ................... A
|Uyarının tam metni|............................................................
|İlk görülme ve tekrar sayısı|............................................................
|Son bakım veya ayar değişikliği|............................................................
## Gözlem ve ekler
.........................................................................................................................
.........................................................................................................................
.........................................................................................................................
(   ) Ana Sayfa görüntüsü     (   ) Sefer kaydı     (   ) Teşhis ZIP     (   ) Log
## Teslim
Bildiren ...........................................     Teslim alan ...........................................
> Kullanıma dönüş kararını yetkili servis kaydına bağlayın. Bu form saha test tutanağı yerine geçmez.
