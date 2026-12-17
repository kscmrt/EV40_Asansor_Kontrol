#!/bin/sh
# Yeni kart (Y8 ve sonrası, PCF8523 RTC) için saat kurulumu. Pi'de bir kez çalıştırın:
#   cd controller && sudo deploy/setup-rtc.sh
# Sonra Pi'yi yeniden başlatın.
#
# 1. I2C'yi ve PCF8523 RTC sürücüsünü config.txt'ye ekler.
# 2. fake-hwclock'u kaldırır (saat artık RTC'den gelir).
# 3. PCF8523'ün pile geçişini açar (fabrikada kapalı gelir: Control_3 PM=111).
#    Ayar pil takılı kaldıkça korunur; pil değişirse betiği yeniden çalıştırın.
# Y7 ve öncesi kartlar (DS3231) için kullanmayın.

set -e

if [ "$(id -u)" != "0" ]; then
  echo "sudo ile çalıştırın: sudo deploy/setup-rtc.sh" >&2
  exit 1
fi

CFG=/boot/firmware/config.txt
[ -f "$CFG" ] || CFG=/boot/config.txt

grep -q '^dtparam=i2c_arm=on' "$CFG" || echo 'dtparam=i2c_arm=on' >> "$CFG"
grep -q '^dtoverlay=i2c-rtc,pcf8523' "$CFG" || echo 'dtoverlay=i2c-rtc,pcf8523' >> "$CFG"
echo "config.txt: I2C + PCF8523 eklendi ($CFG)"

if dpkg -s fake-hwclock >/dev/null 2>&1; then
  apt-get -y remove fake-hwclock
  update-rc.d -f fake-hwclock remove 2>/dev/null || true
fi

# Pile geçiş: Control_3 (0x02) = 0x00 -> standart pile geçiş, pil zayıf algılama açık.
# RTC sürücüsü yüklüyse adres meşgul görünür (UU): -f gerekir.
if command -v i2cset >/dev/null 2>&1; then
  if i2cset -f -y 1 0x68 0x02 0x00; then
    echo "PCF8523 pile geçiş açıldı"
  else
    echo "UYARI: 0x68 adresinde RTC yanıt vermedi; I2C açıldıktan sonra (yeniden başlatınca) betiği tekrar çalıştırın" >&2
  fi
else
  echo "UYARI: i2c-tools kurulu değil: sudo apt-get install i2c-tools, sonra betiği tekrar çalıştırın" >&2
fi

echo "Bitti. Pi'yi yeniden başlatın: sudo reboot"
