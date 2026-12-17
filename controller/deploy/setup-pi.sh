#!/bin/sh
# Pi işletim sistemi hazırlığı (yeni kart Y8/Y9 ve eski kart). Pi'de bir kez:
#   cd controller && sudo deploy/setup-pi.sh
# Sonra Pi'yi yeniden başlatın. Betik tekrar çalıştırılabilir: yapılmış
# adımları atlar. Ardından sırayla: deploy/setup-rtc.sh (yalnız yeni kart),
# deploy/install.sh.
#
# 1. config.txt: SPI (basınç ADC), spi0-1cs (GPIO7 = enkoder girişi; yoksa
#    SPI sürücüsü GPIO7'yi CE1 çıkışı yapar), 1-Wire GPIO4 (DS18B20), I2C,
#    UART + Bluetooth kapalı (ttyAMA0 = sürücü Modbus hattı).
# 2. Seri konsol kapatılır: serial-getty@ttyAMA0 maskelenir, cmdline.txt'den
#    console=serial0/ttyAMA0 silinir.
# 3. udev kuralı: /dev/ttyAMA0 dialout grubuna (60-ev40-serial.rules).
# 4. Servis kullanıcısı gpio, dialout, spi, i2c gruplarına eklenir.
# 5. Paketler: python3-rpi.gpio (lgpio), spidev, smbus2, serial, yaml, i2c-tools.
# 6. Donanım watchdog: Pi kilitlenirse (çekirdek donması) 15 s'de yeniden başlar.

set -e

if [ "$(id -u)" != "0" ]; then
  echo "sudo ile çalıştırın: sudo deploy/setup-pi.sh" >&2
  exit 1
fi

DEPLOY_DIR="$(cd "$(dirname "$0")" && pwd)"
RUN_USER="${SUDO_USER:-pi}"

CFG=/boot/firmware/config.txt
[ -f "$CFG" ] || CFG=/boot/config.txt
CMDLINE=/boot/firmware/cmdline.txt
[ -f "$CMDLINE" ] || CMDLINE=/boot/cmdline.txt

cp -n "$CFG" "$CFG.ev40-yedek" 2>/dev/null || true
cp -n "$CMDLINE" "$CMDLINE.ev40-yedek" 2>/dev/null || true

add_line() {
  grep -qxF "$1" "$CFG" || { echo "$1" >> "$CFG"; echo "config.txt + $1"; }
}
add_line 'dtparam=spi=on'
add_line 'dtoverlay=spi0-1cs'
add_line 'dtoverlay=w1-gpio,gpiopin=4'
add_line 'dtparam=i2c_arm=on'
add_line 'enable_uart=1'
add_line 'dtoverlay=disable-bt'
# Boot anında 6 röle çıkışını donanım seviyesinde LOW tut (yanlış çekmeyi önler)
add_line 'gpio=12,13,18,19,20,21=op,dl'

# Seri konsol kapalı: ttyAMA0 yalnız sürücü haberleşmesi için
sed -i -e 's/console=serial0,[0-9]* *//g' -e 's/console=ttyAMA0,[0-9]* *//g' "$CMDLINE"
systemctl mask serial-getty@ttyAMA0.service >/dev/null 2>&1 || true
systemctl disable hciuart.service >/dev/null 2>&1 || true

install -m 0644 "$DEPLOY_DIR/60-ev40-serial.rules" /etc/udev/rules.d/60-ev40-serial.rules
udevadm control --reload-rules 2>/dev/null || true

for g in gpio dialout spi i2c; do
  if getent group "$g" >/dev/null; then
    usermod -aG "$g" "$RUN_USER"
  fi
done
echo "kullanıcı $RUN_USER grupları: $(id -nG "$RUN_USER")"

apt-get update
apt-get install -y python3-rpi.gpio python3-spidev python3-smbus2 python3-serial \
  python3-yaml python3-ruamel.yaml python3-pip i2c-tools || \
  echo "UYARI: bazı paketler kurulamadı; KURULUM.md 'Paketler' adımına bakın" >&2

# Donanım watchdog (systemd besler). ev40-controller servisinin kendi
# WatchdogSec'i ayrıdır: o yalnız servisi yeniden başlatır.
mkdir -p /etc/systemd/system.conf.d
cat > /etc/systemd/system.conf.d/ev40-watchdog.conf <<'CONF'
[Manager]
RuntimeWatchdogSec=15
RebootWatchdogSec=2min
CONF
add_line 'dtparam=watchdog=on'

# SD kart yazma koruması: günlükleri RAM'de tut (elektrik kesintisinde bozulmayı önler)
mkdir -p /etc/systemd/journald.conf.d
cat > /etc/systemd/journald.conf.d/ev40-ram.conf <<'JCONF'
[Journal]
Storage=volatile
RuntimeMaxUse=32M
JCONF
systemctl restart systemd-journald 2>/dev/null || true

# Wi-Fi DIP anahtarları: 1:AP -> ev40-ap, 2:TEL -> çevredeki ağlara 12345678 ile otomatik bağlanır
# (ayrıca personel web arayüzü Wi-Fi sekmesinden ağ tarayıp istediği ağı kaydedebilir).

# Tailscale uzaktan güvenli erişim (CGNAT / port açma gerektirmez)
if [ "${INSTALL_TAILSCALE:-1}" = "1" ]; then
  if ! command -v tailscale >/dev/null 2>&1; then
    if command -v curl >/dev/null 2>&1; then
      curl -fsSL https://tailscale.com/install.sh | sh || \
        echo "UYARI: Tailscale kurulamadı (internet yok olabilir); daha sonra: curl -fsSL https://tailscale.com/install.sh | sh" >&2
    fi
  fi
  if command -v tailscale >/dev/null 2>&1; then
    systemctl enable --now tailscaled >/dev/null 2>&1 || true
    if [ -n "${TAILSCALE_AUTHKEY:-}" ]; then
      tailscale up --authkey="$TAILSCALE_AUTHKEY" --ssh >/dev/null 2>&1 || true
    else
      echo "Tailscale kuruldu. Bağlamak için bir kez: sudo tailscale up"
    fi
  fi
fi

echo
echo "tamam. Şimdi: sudo reboot"
echo "İsteğe bağlı (salt-okunur kök): sudo raspi-config nonint do_overlayfs 0"
echo "Sonra (yeni kart): sudo deploy/setup-rtc.sh, ardından: sudo deploy/install.sh"
