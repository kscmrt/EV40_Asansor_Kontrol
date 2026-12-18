# EV40 kartı — Raspberry Pi kurulumu

Bu klasörde Pi'ye yüklenecek her şey var:

| Ne | Nerede |
|---|---|
| Kontrolcü yazılımı | `..\controller` (tamamı Pi'de `/home/lift/controller` olur) |
| Pi Zero 2 W açılış ayarları | `config.txt` eski kartlardan gelen şablondur. Y19 ve Y20 için GPIO ve çevre birimi eşleşmesini kurulu imajda doğrulayın. |
| Servis ve kurulum betikleri | `..\controller\deploy\` |
| Eski SD kartın açılış bölümü yedeği | `sd_boot_yedek\` (yalnız yedek; yeni kuruluma gerekmez) |

## 1. SD kartı hazırla (bilgisayarda)

1. Raspberry Pi Imager → Raspberry Pi OS **Lite (64-bit)**.
2. Imager ayarları: hostname `ev40m`, kullanıcı `lift`, SSH açık, Wi-Fi (saha ağı), ülke TR.
3. Yazma bitince SD kartı çıkarıp yeniden takın. "bootfs" sürücüsü açılır.
4. Bu klasördeki `config.txt` dosyasını bootfs'teki `config.txt` dosyasının **yerine** kopyalayın.
5. bootfs'teki `cmdline.txt` içinde `console=serial0,115200` varsa o parçayı silin
   (seri port RS-485'e ayrılır). Dosyanın geri kalanına dokunmayın: PARTUUID her SD kartta farklıdır.

## 2. Yazılımı Pi'ye kopyala (bilgisayarda, PowerShell)

Pi açıldıktan sonra:

```powershell
scp -r C:\Users\Asus\Desktop\EV40_Asansor_Kontrol\controller lift@ev40m.local:/home/lift/
```

(`.venv`, `hardware`, `tests` klasörleri Pi'de gerekmez; kopyalanırsa zararı yok.)

## 3. Pi'de kurulum (SSH ile: `ssh lift@ev40m.local`)

```sh
cd /home/lift/controller
chmod +x deploy/*.sh
sudo deploy/setup-pi.sh         # config.txt, seri konsol, udev, gruplar, paketler, watchdog
sudo pip3 install --break-system-packages "pymodbus>=3.6,<4.0"
sudo reboot
```

Yeniden açılınca:

```sh
cd /home/lift/controller
sudo deploy/setup-rtc.sh        # saat (PCF8523): pil takılıyken bir kez
sudo deploy/install.sh          # kontrolcü servisi, açılışta başlar
sudo cp deploy/ev40-wifi-jumper.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now ev40-wifi-jumper
```

`setup-pi.sh` tekrar çalıştırılabilir; yapılmış adımları atlar. Değiştirdiği
`config.txt` ve `cmdline.txt` dosyalarının ilk hâlini `*.ev40-yedek` olarak saklar.

Servis (`ev40-controller`) ağı beklemez, ağ yokken de çalışır. Ana döngü
10 s takılırsa systemd servisi yeniden başlatır; Pi tümden donarsa donanım
watchdog'u 15 s'de Pi'yi yeniden başlatır.

### NetworkManager ile servis ağı

Y19 ve Y20 kartlarında SW_CFG üzerindeki AP anahtarı servis yayınını seçer. Eski kartlarda JP1 aynı görevi görebilir. Ağ adı `ev40m`, bağlantı profili `ev40-ap` olmalıdır. Ağ geçişi SSH oturumunu kesebilir. İlk kurulumu yerel konsoldan yapın. Mevcut bir profili ikinci kez oluşturmayın.

```sh
sudo nmcli connection add type wifi ifname wlan0 con-name ev40-ap ssid ev40m \
     802-11-wireless.mode ap ipv4.method shared ipv4.addresses 10.42.0.1/24 \
     wifi-sec.key-mgmt wpa-psk wifi-sec.proto rsn \
     connection.autoconnect no connection.autoconnect-priority 0
sudo nmcli --ask connection up ev40-ap
sudo nmcli connection modify ev40-ap connection.autoconnect yes
sudo nmcli connection modify preconfigured connection.autoconnect-priority 100 \
     connection.autoconnect-retries 2
sudo reboot
```

Parola istendiğinde cihaza özgü, 12–63 yazdırılabilir ASCII karakterden oluşan güçlü bir parola girin. Parolayı komut geçmişine yazmayın. Şifresiz yayın açmayın. Yeniden başlatmadan sonra AP konumunda profilin ek parola istemeden etkinleştiğini, yanlış parolanın reddedildiğini ve doğru parola ile `http://10.42.0.1:8080` adresine erişildiğini doğrulayın. Parola kaydedilmemişse profili `sudo nmtui` ile düzenleyip WPA2 kişisel parolasını kalıcı kaydedin. Servis PIN korumasını ayrıca kontrol edin.

### Eski dhcpcd sistemi

Yalnızca NetworkManager bulunmayan eski imajda, `controller` klasöründen `sudo sh deploy/install-wifi-ap.sh` çalıştırın. Betik terminalde iki kez parola ister. Geçerli parola olmadan kuruluma başlamaz. WPA2-PSK ve CCMP kullanır. Adres `http://192.168.4.1:8080` olur. Şablonu tek başına kopyalamayın. Bu kurulum NetworkManager tabanlı `wifi_jumper_watch.py` ile birlikte kullanılmaz. Daha önce açık ağ kurulan cihazlar kendiliğinden güncellenmez. Bu cihazlarda servisi yerel konsoldan yeniden yapılandırın ve şifresiz bağlantının reddedildiğini kontrol edin.

## 4. Kontrol

```sh
systemctl status ev40-controller
i2cdetect -y 1                  # 20, 48, 60 ve UU (saat, 0x68). Y19 ve sonrasında ayrıca 49 (U17 ADS1115).
ls /sys/bus/spi/devices          # yalnız spi0.0 olmalı (spi0.1 yok = GPIO7 enkodere boş)
cd /home/lift/controller && PYTHONPATH=src python3 -m ev40ctl.kart_testi
```

`config/controller.yaml` içinde `gpio.backend: rpi` ve `modbus.backend: serial` olmalı.
**Eski Y18 PDF’sini Y19 montajında kullanmayın.** Üretim arşivindeki eski kopya da buna dahildir. [Y19 inceleme notlarını](../docs/Y19/README.md), [kullanıcı kılavuzunu](../output/pdf/EV40_Y19_kullanici.pdf) ve [teknik servis kılavuzunu](../output/pdf/EV40_Y19_donanim.pdf) inceleyin. Bu belgeler saha onayı vermez.
