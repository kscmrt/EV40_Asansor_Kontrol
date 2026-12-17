# EV40 kartı — Raspberry Pi kurulumu

Bu klasörde Pi'ye yüklenecek her şey var:

| Ne | Nerede |
|---|---|
| Kontrolcü yazılımı | `..\controller` (tamamı Pi'de `/home/lift/controller` olur) |
| Açılış ayarları (Y8/Y9 kart) | `config.txt` (bu klasörde) |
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

Kendi Wi-Fi yayını (`ev40m`, JP1 jumper'ı takılıyken açılır):

```sh
sudo nmcli connection add type wifi ifname wlan0 con-name ev40-ap ssid ev40m \
     802-11-wireless.mode ap ipv4.method shared ipv4.addresses 10.42.0.1/24 \
     wifi-sec.key-mgmt wpa-psk wifi-sec.psk 'BURAYA-SIFRE-YAZIN' \
     connection.autoconnect yes connection.autoconnect-priority 0
sudo nmcli connection modify preconfigured connection.autoconnect-priority 100 \
     connection.autoconnect-retries 2
sudo reboot
```

`BURAYA-SIFRE-YAZIN` yerine en az 8 karakterlik kendi şifrenizi yazın. Şifresiz yayın
açmayın: arayüzden sürücü parametresi ve ayar yazılabilir (kabin hareket ederken yazma
yazılımca engellenir, ama duran asansörde değil).

`deploy/install-wifi-ap.sh` eski (dhcpcd) sistem içindir; yeni Pi OS'ta kullanmayın.

## 4. Kontrol

```sh
systemctl status ev40-controller
i2cdetect -y 1                  # 20, 48, 60 ve UU (saat, 0x68) görünmeli
ls /sys/bus/spi/devices          # yalnız spi0.0 olmalı (spi0.1 yok = GPIO7 enkodere boş)
cd /home/lift/controller && PYTHONPATH=src python3 -m ev40ctl.kart_testi
```

`config/controller.yaml` içinde `gpio.backend: rpi` ve `modbus.backend: serial` olmalı.
Sonra kartın kullanma kılavuzundaki "İlk çalıştırma" listesine geçin:
`..\controller\hardware\ev40_kart\KULLANMA_KILAVUZU.pdf`.
