# EV40 Hidrolik Asansör Kontrolcüsü — Kullanım ve Kurulum Kılavuzu

Sürüm: 0.1.0-dev · Kart: Raspberry Pi (`ev40m`) · Sürücü: Yaskawa GA700 (Modbus RTU)

> **Güvenlik:** Bu kontrolcü sadece pompa motorunun hızını ve valf çıkışlarını yönetir.
> Asansörün güvenlik zinciri (kapı kontakları, limit şalterleri, acil stop, kumanda
> kartı) bu sistemden **bağımsız** olmalı ve her zaman çalışır durumda kalmalıdır.
> Sürücü ve motor tarafında çalışma yapmadan önce enerjiyi kesin, sürücü
> kondansatörlerinin boşalmasını bekleyin (GA700 ekranı tamamen sönene kadar).

---

## 1. Sistem nedir, nasıl çalışır?

```
Asansör kumanda kartı ──(yön/hız sinyalleri)──► Raspberry Pi (ev40m)
                                                   │  ├─ basınç sensörü (MCP3002, SPI)
                                                   │  ├─ yağ sıcaklık sensörü (1-Wire)
                                                   │  └─ valf çıkışları (GPIO)
                                                   │
                                              MAX485 (RS-485, Modbus RTU)
                                                   │
                                          Yaskawa GA700 ──► Pompa motoru
```

- Kumanda kartı "yukarı / aşağı, hızlı / yavaş" sinyallerini verir.
- Pi bu sinyallere göre hız eğrisini hesaplar. Sürücüye Modbus üzerinden RUN komutunu ve frekans referansını gönderir, valf çıkışlarını sürer.
- Tüm ayarlar ve izleme, Pi'nin yayınladığı **web arayüzünden** yapılır. Program kurmaya gerek yoktur; telefon veya bilgisayar tarayıcısı yeterlidir.

---

## 2. Arayüze bağlanma

Pi açıldığında iki ağdan birine bağlanır:

| Durum | Ne yapmalı | Arayüz adresi |
|---|---|---|
| **`prom` ağı açık** (atölye/PC hotspot'u) | Bilgisayarı/telefonu da `prom` ağına bağlayın | **http://ev40m.local:8080/** |
| **`prom` yok** (sahada) | Telefonla **`ev40m`** Wi-Fi yayınına bağlanın (şifresiz) | **http://10.42.0.1:8080/** (veya ev40m.local:8080) |

Davranış:
- Pi açılışta `prom`'u arar, bulamazsa ~1 dakika içinde kendi `ev40m` yayınını açar.
- `ev40m` yayınındayken **kimse bağlı değilse** `prom`'u kendiliğinden tekrar dener: 3 dakika sonra, sonra 6, 12, 24, en fazla 30 dakika aralıkla. Yayına bağlı biri varsa bağlantısı koparılmaz.
- **Wi-Fi jumper'ı** (GPIO26, fiziksel pin 37 ile GND arası) takılıysa Pi her zaman `ev40m` yayınında kalır ve `prom`'u denemez. Sahada kalıcı kullanım için önerilir.

> `ev40m.local` adresi Windows'ta açılmazsa: Bonjour/mDNS eksik olabilir. IP
> adresini kullanın (PC hotspot ayarlarındaki "bağlı cihazlar" listesinde görünür).

**Uyarı:** `ev40m` yayını ve arayüz şu anda **şifresizdir**. Yayın menzilindeki herkes arayüzden sürücü parametresi yazabilir. Kalıcı kullanıma geçmeden önce yayına şifre konmalıdır.

---

## 3. İlk kurulum (yeni bir asansöre takarken)

### 3.1 Kablolama kontrol listesi

| Bağlantı | Pi pini (BCM) | Not |
|---|---|---|
| Yukarı — yavaş istek (A) | GPIO27 | giriş |
| Yukarı — hızlı istek (B) | GPIO22 | giriş |
| Aşağı — yavaş istek | GPIO24 | giriş |
| Aşağı — hızlı istek | GPIO23 | giriş |
| Revizyon (inspection) | GPIO17 | giriş, iki yönde ortak |
| Yukarı valf çıkışı | GPIO19 | çıkış |
| Aşağı valf çıkışları | GPIO18, GPIO12 | çıkış |
| Durum LED'i OK / HATA | GPIO6 / GPIO5 | çıkış |
| Alarm 1 / Alarm 2 kontağı | GPIO20 / GPIO21 | çıkış |
| Wi-Fi jumper | GPIO26 (pin 37) ↔ GND | takılı = sadece kendi yayını |
| MAX485 (RS-485) | UART `/dev/ttyAMA0` (TX/RX) + DE/RE | A/B hattı → GA700 MEMOBUS klemensleri |
| Basınç sensörü | MCP3002, SPI CE0, kanal 0 | |
| Yağ sıcaklık sensörü | 1-Wire (DS18B20) | |

RS-485 hattı uzunsa uçlara 120 Ω sonlandırma direnci takın. GA700 üzerindeki sonlandırma anahtarını da açın.

### 3.2 Yaskawa GA700 ön ayarları (sürücü panelinden, bir kez)

Bunlar Modbus ile haberleşmenin **ön şartıdır**. Sürücü cevap vermezse Pi bunları yazamaz, bu yüzden panelden girilmelidir:

| Parametre | Değer | Anlamı |
|---|---|---|
| H5-01 | **1F** (hex) | Modbus slave adresi = 31 |
| H5-02 | **8** | 115200 baud |
| H5-03 | 0 | Parite yok |
| H5-11 | 0 (fabrika) | Yazılan parametreler ENTER ile uygulanır (yazılım bunu otomatik yapar) |

H5 ayarlarından sonra sürücünün **enerjisini kesip tekrar verin**, aksi halde iletişim ayarları geçerli olmaz.

Kalan sürücü ayarlarını (Modbus'tan çalıştırma b1-01/b1-02 = 2, kontrol yöntemi, rampa sıfırlama, taşıyıcı frekans vb.) **Pi her açılışta kendisi yazar**. Sürücü Pi'den sonra enerjilenirse, sürücü cevap vermeye başladığı ve asansör durduğu anda bu ayarlar otomatik olarak yeniden yazılır.

### 3.3 Arayüzden ilk ayarlar — sırasıyla

1. **Durum** sekmesi → bağlantıyı doğrulayın:
   - Basınç pompa duruyorken ~0 bar ve yağ sıcaklığı makul bir değer göstermeli.
   - Çıkış frekansı ve motor akımı kutularında "—" yerine **0.00** görünmeli; bu, sürücüyle haberleşmenin çalıştığını gösterir.
   - Alarm & Hata sayaçları artmamalı.
2. **Motor** sekmesi → motor etiketindeki değerleri girin: voltaj, frekans, güç, akım, devir, boşta akım, kutup sayısı. SB motorlarda "SB Motor modeli" listesinden seçim alanları otomatik doldurur. **Kaydet** → **Sürücüye Şimdi Yaz**.
3. **Motor tanıma (auto-tuning)** — ses ve verim için önemlidir:
   1. **T1 Alanlarını Sürücüye Yaz** butonuna basın.
   2. Sürücü panelinden **duran tip (stationary)** tanıma başlatın. Hidrolik pompada motor serbest dönemeyeceği için rotasyonel tanıma **yapılmaz**.
   3. Tanıma sırasında kumanda kartından sefer verilmemelidir.
4. **Kurulum** sekmesi → piston çapı (mm), piston sayısı, askı oranı, pompa nominal debisi (l/dk @ 50 Hz). Pompa modelini Motor sekmesinden seçtiyseniz "Kurulum → Pompa nominal debisi alanına yaz" bunu doldurur.
5. **Hız Eğrisi** sekmesi → nominal, seviyeleme, ara ve yeniden seviyeleme hızları (m/s) ile hızlanma ve yavaşlama süreleri. İlk denemelerde **düşük hızla** (örn. 0.3 m/s) başlayın, sonra artırın.
6. **Limitler** sekmesi → basınç ve sıcaklık alarm sınırları, alarm kontaklarının NO/NC seçimi.
7. **Durum → Yön Sinyalleri**: kumanda kartından revizyonda yukarı/aşağı verip doğru girişlerin yandığını kontrol edin.

### 3.4 İlk sürüşler

1. Revizyonda kısa bir **yukarı** sürüş yapın. Durum sekmesindeki canlı grafikte "Referans" ve "Çıkış (sürücü)" frekans eğrileri birbirini takip etmeli.
2. Kabin hızını ölçün (metre ve kronometre). Ölçülen hız ayarlanandan farklıysa **Kurulum → dönüşüm katsayısı** ile düzeltin.
3. Aşağı yönü deneyin, sonra normal seferlere geçin.
4. Her seferin grafiğini **Seferler** sekmesindeki "Sefer Grafiği" listesinden açıp inceleyin. Son 50 sefer saklanır.

---

## 4. Günlük kullanım — sekmeler

| Sekme | Ne işe yarar |
|---|---|
| **Durum** | Basınç, yağ sıcaklığı, referans/çıkış frekansı, motor akımı; son 2 dakikanın canlı grafiği; yön sinyalleri; hata sayaçları (**Sayaçları Sıfırla**). |
| **Motor** | Motor etiket bilgileri, sürücüye yazma, auto-tuning hazırlığı, SEIM pompa modeli. |
| **Kurulum** | Piston, askı, pompa debisi ve hız→frekans dönüşüm katsayısı. |
| **Hız Eğrisi** | Hızlar, rampa süreleri, basınç oluşumu (build-up) takibi. |
| **Çalışma Modu** | Normal / Öğrenme / Basınç tahliye testi. Öğrenme modu birkaç yukarı seferden sonra eğri için **öneri** üretir; öneriyi uygulamak sizin kararınızdır. |
| **Seferler** | Son seferlerin kayıtları ve **sefer grafiği** (frekans, basınç, akım). |
| **Loglar** | Olay kaydı. Arıza ararken ilk bakılacak yer burasıdır. |
| **Kompanzasyon** | Basınç kaybı / tork kompanzasyonu (C4-01) ayarları. |
| **Limitler** | Alarm sınırları ve çıkışları. |
| **Gelişmiş** | Sürücü modeli; sürücünün **ham parametrelerini** etiket (örn. `C4-01`) veya adres ile okuma/yazma. Yazılan değer sürücüye kalıcı (EEPROM) kaydedilir. **Ne yaptığınızdan emin değilseniz kullanmayın.** |
| **Sistem** | Kimlik, sürüm, çalışma süresi. |

Ayarlar **Kaydet/Uygula** ile Pi'nin kartına yazılır ve enerji kesilse de korunur.

Her sayısal ayarın altında bir **kaydırma çubuğu** vardır; çubuğun iki ucunda o ayarın izin verilen en düşük ve en yüksek değeri yazar. Değeri çubukla da, kutuya elle yazarak da değiştirebilirsiniz. Aralık dışındaki bir değer kırmızıyla işaretlenir ve kaydedilmez. Sürücüye bağlı sınırlar (motor voltajı, motor akımı, kutup sayısı, C4-01) takılı sürücüye göre belirlenir.

---

## 5. Sorun giderme

| Belirti | Olası neden / yapılacak |
|---|---|
| Arayüz açılmıyor | Doğru ağa bağlı mısınız (§2)? `ev40m` yayınında **10.42.0.1:8080** deneyin. Pi'yi yeniden başlatın ve 1–2 dakika bekleyin. |
| Çıkış frekansı / akım "—" | Sürücüyle haberleşme yok: sürücü enerjisi, RS-485 A/B kabloları (ters olabilir), H5-01/H5-02 ayarları (§3.2). Sürücü sonradan enerjilenirse ayarlar otomatik yazılır; Loglar'da *"startup defaults re-applied"* satırını görmelisiniz. |
| Haberleşme hata sayacı artıyor | Kablo, sonlandırma direnci, topraklama. Sayaçları sıfırlayıp bir süre izleyin. |
| Basınç negatif veya anlamsız (örn. −24 bar) | Basınç sensörü bağlı değil ya da kablosu kopuk. |
| Sıcaklık "—" | 1-Wire sensörü bağlı değil. Sistem çalışmaya devam eder, ancak öğrenme modu soğuk yağda sefer saymaz. |
| Motor bağırıyor / zorlanıyor | Motor etiket değerlerini kontrol edin, duran tip auto-tuning yapın (§3.3), sonra Kompanzasyon ayarlarını düzenleyin. |
| Sürücü arızada (ekranda kod var) | Kodu not edin. Arızayı sürücü panelinden resetleyin ve Loglar'a bakın. |

### Uzaktan bakım (teknik kişi için)

```powershell
ssh lift@ev40m.local
```

Pi üzerinde:

```
systemctl status ev40-controller        # servis durumu
journalctl -u ev40-controller -f        # canlı log
sudo systemctl restart ev40-controller  # yeniden başlat
journalctl -u ev40-wifi-jumper -n 50    # Wi-Fi geçiş kayıtları
```

---

## 6. Yeni bir karta sıfırdan kurulum (teknik kişi için)

1. Raspberry Pi Imager ile Raspberry Pi OS (Bookworm, Lite) yazın:
   - hostname `ev40m`, kullanıcı `lift`, SSH açık
   - Wi-Fi: `prom` ağının adı ve şifresi (Imager bunu `preconfigured` adlı bağlantı olarak kaydeder)
2. `raspi-config` ile şunları açın:
   - **SPI** ve **1-Wire**
   - **Serial Port** ayarında: oturum konsolu **kapalı**, seri donanım **açık**
   - Bluetooth'un UART'ı kullanmaması için `/boot/firmware/config.txt` dosyasına `dtoverlay=disable-bt` ekleyin; böylece `/dev/ttyAMA0` RS-485'e kalır
3. Bağımlılıklar:
   ```
   sudo apt install python3-yaml python3-ruamel.yaml python3-serial python3-spidev python3-rpi.gpio python3-pip
   sudo pip3 install --break-system-packages "pymodbus>=3.6,<4.0"
   ```
4. `controller` klasörünü `/home/lift/controller` altına kopyalayın, sonra:
   ```
   cd /home/lift/controller && sudo deploy/install.sh
   ```
   Bu komut servisi kurar ve açılışta otomatik başlatır.
5. Kendi Wi-Fi yayınını (NetworkManager) oluşturun:
   ```
   sudo nmcli connection add type wifi ifname wlan0 con-name ev40-ap ssid ev40m \
        802-11-wireless.mode ap ipv4.method shared ipv4.addresses 10.42.0.1/24 \
        connection.autoconnect yes connection.autoconnect-priority 0
   sudo nmcli connection modify preconfigured connection.autoconnect-priority 100 \
        connection.autoconnect-retries 2
   ```
   (`deploy/install-wifi-ap.sh` eski dhcpcd sistemi içindir; NetworkManager'lı Pi'de kullanmayın.)
6. Wi-Fi jumper servisini kurun:
   ```
   sudo cp deploy/ev40-wifi-jumper.service /etc/systemd/system/
   sudo systemctl daemon-reload && sudo systemctl enable --now ev40-wifi-jumper
   ```
7. `config/controller.yaml` dosyasında `gpio.backend: rpi`, `modbus.backend: serial` ve `local_echo: true` olduğunu kontrol edin. Bu kartta GA700 boyutu için `current_unit_a: 0.1` kullanılıyor; küçük sürücülerde bu değer 0.01'dir.
8. Arayüzü açıp §3.3'teki adımlarla devam edin.

---

## 7. Bilinen açık konular

- Arayüz ve `ev40m` yayını şifresiz.
- Kurulum sekmesindeki dönüşüm katsayısı (1.13) başka bir tesisattan geldi; gerçek hız ölçümüyle kalibre edilmeli.
- Duran tip auto-tuning henüz yapılmadı.
- Revizyon girişi (GPIO17) kablolaması doğrulanmadı.
- Motor akımı (47 A) ile sürücünün ağır görev (heavy duty) akımı karşılaştırılmalı. Bunun için sürücü etiketindeki CIPR kodu gerekiyor.
