# EV40 Y20 • PWM güç katı tasarım incelemesi

**Durum** — Tasarım önerisi. Aşağıdaki bileşenler adaydır. PCB üzerinde uygulanmaları ve fiziksel performansları ayrıca kontrol edilmelidir. Bu belge sipariş, montaj veya hareket izni vermez.

## Y19'dan devralınan sınırlar

Y19 netlistinde J10 → F1 (T 2 A) → D1 → V24 → F6 (T 5 A) → J22 yolu kart beslemesiyle ortaktır. J20 farklı bir bobin devresidir. J22 için J20 kullanılamaz. İki kanalda eşzamanlı 2,5 A hedefi nominal 24 V'ta yalnız yükler için 5 A ve 120 W gerektirir. Sigortanın etiket değeri garantili kesme akımı veya sürekli çalışma akımı değildir.

U14 çıkışları 3,3 V ile beslenir. 2,5 A'de 50 mΩ şönt kaynak ucunu 125 mV yükseltir. İdeal durumda dahi kapı-kaynak farkı yaklaşık 3,175 V olur. [AOS AOD4184A](https://www.aosmd.com/products/mosfets/medium-voltage-mosfets-40v-400v/aod4184a) için bu seviyede iletim direnci garantisi gösterilemedi. Mevcut 40 V MOSFET ve SS54 gerilim payları darbelerle birlikte değerlendirilmelidir.

## Önerilen güç yolu

1. J25 ile yalnız PWM için ayrı, akım sınırlamalı 24 V DC kaynak ve ayrı güç dönüşü alınır. Giriş kablosu ve kart girişi için DC kesme kapasiteli koruma, ters polarite engeli, darbe bastırma ve yerel kapasitör grubu gerekir. Kaynağın kısa devre akımı, kablo ve ortam sınırları bilinmeden sigorta değeri sabitlenmemeli. J10 ile pozitif hatlar birleşmemeli.
2. İki bağımsız dal için [TI TPS26630](https://www.ti.com/product/TPS2663) ailesinden akım sınırlama ve kilitli kapanma değerlendirilmeli. Ters giriş için üreticinin haricî FET devresi gereklidir. Eşik alt toleransı normal tepe akımının üzerinde, üst toleransı en zayıf elemanın izin verilen akım-zaman zarfında olmalı. Kısa devre ve sıcaklık hatasından sonra kendiliğinden yeniden enerjilenme olmamalı. J22 pin 1 ve 3 ayrı korunmuş dal çıkışları olur, köprülenmez.
3. Her dalda J22 pozitif çıkışı → bobin → J22 anahtarlanan uç → N-MOSFET → şönt → PGND. Dönüş diyodu aynı dalın koruma sonrası pozitif ucuna bağlanır. 60 V sınıfında [Nexperia PSMN013-60HS](https://assets.nexperia.com/documents/data-sheet/PSMN013-60HS.pdf) ve [ST STPS5L60](https://www.st.com/en/diodes-and-rectifiers/stps5l60.html) adaydır. Kılıf ve pin eşleşmesi yeniden yapılmalı. Diyodun serbest dönüş süresi valf bırakma süresini etkiler. Gerçek bobin endüktansı, akım sönümü ve kablo darbeleri ölçülmeli.
4. [TI UCC27524A](https://www.ti.com/product/UCC27524A) için regüle 12 V sürücü kaynağı ve yerel bypass önerilir. ENA ve ENB boşta etkin olduğundan düşük seviyeye çeken donanım gerekir. U14 /OE açılışta yüksek olmalı. İzin zinciri ve bağımsız zaman aşımı sürücüyü devreden çıkarmalı. MOSFET kısa devresinde kapı sinyalini kesmek yetmez. Enerjiyi kesen bağımsız yol ve geri bildirimi sistem güvenlik tasarımında doğrulanmalı.
5. PGND yüksek akımı J25 dönüşüne taşımalı. Ortak referanslı tasarımda mantık GND bağlantısı kontrollü tek noktada kurulmalı. Harici kaynakların kendi ortaklamaları ek dönüş yolu yaratabilir. Bu mimari galvanik izolasyon sağlamaz. Şöntün iki ucundan ayrı Kelvin izleriyle [INA180A1](https://www.ti.com/product/INA180) girişlerine gidilmeli.

## Isıl ve ölçüm bütçesi

| Öğe | 2,5 A kanal başına hesap | Tasarım kontrolü |
|---|---|---|
| 50 mΩ şönt | 0,3125 W, 125 mV | En az 1 W aday, sıcaklıkta güç indirimi ve darbe kapasitesi kontrolü |
| INA180A1 | 20 V/V ile 2,5 V | ADC referansı, sapma, tolerans ve doyum |
| MOSFET | 6,25 × sıcak RDS(on) watt, tam iletim | Anahtarlama kayıpları ayrıca eklenmeli |
| Ortak güç yolu | Her 10 mΩ için 5 A'de 0,25 W ve 50 mV | Klemens, dar boğaz, via ve dönüş birlikte ölçülmeli |

U17 AIN3 Y19'da kartın V24 hattını izler. Ayrı J25 gerilimi için ek ölçüm veya ayrı arıza geri bildirimi gerekir. Şönt serbest dönüş akımını görmez. Asenkron [ADS1115](https://www.ti.com/product/ADS1115) örneklerinden güvenli akım kesme veya ortalama bobin akımı çıkarılamaz.

## Tasarımı kapatmak için gereken kanıt

- Bobin etiketleri, soğuk/sıcak direnç, endüktans, sürekli ve tepe akımı, görev oranı, kaynak toleransı, ortam üst sınırı, bakır kalınlığı ve kablo bilgisi kayıtlı olmalı.
- Her iki kanalda eşzamanlı yükte termal denge, en dar bakır kesiti ve klemens sıcaklığı ölçülmeli. Gerilim darbeleri, kısa devre enerjisi ve kapama süreleri ilgili bileşen sınırlarıyla karşılaştırılmalı.
- Hareket mekanizmasından ayrılmış test düzeneğinde açılış, işlemci kilitlenmesi, I²C kaybı, gerilim düşüşü, tek kaynak kaybı, arızalı anahtar ve yeniden besleme durumları incelenmeli. Kanıt tamamlanana kadar PWM kilidi korunmalı.
