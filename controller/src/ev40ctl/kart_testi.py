"""Yeni kartın sürücü arayüzü için devreye alma testi (Pi üzerinde, servis
DURDURULMUŞKEN çalıştırılır: ikisi aynı I2C çiplerini sürer).

    python -m ev40ctl.kart_testi              # okuma + AO kalibrasyonu
    python -m ev40ctl.kart_testi --cikislar   # + J15 kontaklarını sırayla kapatır

Adımlar:
  1. I2C adresleri: TCA9555 0x20, ADS1115 0x48, MCP4725 0x60, RTC 0x68 (PCF8523; eski kartta DS3231).
     0x48 / 0x60 yalıtımlı taraftadır: görünmüyorsa PS1 / U7 (V5I) / U9 bakın.
  2. J16 girişleri G2..G4 okunur.
  3. AO kalibrasyonu: AO 1, 5, 9 V'a ayarlanır, ADS1115 AIN2 (AO geri okuma,
     %0,1 bölücü) ile ölçülür, önerilen `ao_gain_correction` yazdırılır.
     Sonuç bir multimetreyle J17 AO-SG arasında doğrulanmalıdır.
  4. J17 AI1/AI2 gerilimleri okunur.
  5. --cikislar: J15 çıkışları Ç4..Ç7 sırayla 1 s kapatılır. Sürücü BAĞLI OLMAMALI
     (Ç4 = RUN): kontakları multimetreyle (süreklilik) izleyin.
Sonunda AO = 0 V ve tüm kontaklar açık bırakılır.
"""
from __future__ import annotations

import argparse
import errno
import statistics
import time
from typing import Callable

from ev40ctl.io.i2c_devices import (ADDR_ADS1115, ADDR_DS3231, ADDR_MCP4725, ADDR_TCA9555,
                                    AO_READBACK_CH, Ads1115, Mcp4725, Tca9555, open_bus)

CAL_POINTS_V = (1.0, 5.0, 9.0)
MAX_NONLINEARITY = 0.01      # noktalar arası kazanç farkı (%1) -> donanım hatası şüphesi
GAIN_LIMITS = (0.95, 1.05)   # bundan büyük sapma kalibrasyonla değil onarımla çözülür


def scan(bus) -> dict[int, bool]:
    found = {}
    for addr in (ADDR_TCA9555, ADDR_ADS1115, ADDR_MCP4725, ADDR_DS3231):
        try:
            bus.read_byte_data(addr, 0)
            found[addr] = True
        except OSError as e:
            # EBUSY (16): the kernel's rtc driver (dtoverlay=i2c-rtc) owns the
            # address -- the chip answered at boot, so it is present ("UU" in
            # i2cdetect).
            found[addr] = e.errno == errno.EBUSY
    return found


def calibrate_ao(dac: Mcp4725, adc: Ads1115, sleep: Callable[[float], None] = time.sleep,
                 samples: int = 4) -> dict:
    """AO'yu düzeltmesiz sürüp AIN2'den ölçer. Dönen `gain_correction`,
    terminal.ao_gain_correction ayarına yazılacak değerdir."""
    saved = dac.gain_correction
    dac.gain_correction = 1.0
    ratios, rows = [], []
    try:
        for v in CAL_POINTS_V:
            dac.write_volts(v)
            sleep(0.05)
            measured = statistics.fmean(adc.read_volts(AO_READBACK_CH) for _ in range(samples))
            rows.append((v, measured))
            ratios.append(measured / v)
    finally:
        dac.gain_correction = saved
        dac.write_volts(0.0)
    err = statistics.fmean(ratios)
    spread = (max(ratios) - min(ratios)) / err
    ok = GAIN_LIMITS[0] <= err <= GAIN_LIMITS[1] and spread <= MAX_NONLINEARITY
    return {"points": rows, "gain_correction": round(1.0 / err, 4), "nonlinearity": spread, "ok": ok}


def run(bus, outputs: bool, sleep: Callable[[float], None] = time.sleep, out=print) -> bool:
    ok = True
    names = {ADDR_TCA9555: "TCA9555 (G/Ç)", ADDR_ADS1115: "ADS1115 (ADC, yalıtımlı)",
             ADDR_MCP4725: "MCP4725 (DAC, yalıtımlı)", ADDR_DS3231: "RTC saat (PCF8523 / DS3231)"}
    found = scan(bus)
    out("1) I2C")
    for addr, present in found.items():
        out(f"   0x{addr:02x} {names[addr]:26s} {'VAR' if present else 'YOK'}")
        ok &= present
    if not found[ADDR_TCA9555]:
        out("   TCA9555 yok: diğer adımlar atlandı.")
        return False
    io = Tca9555(bus)
    bits = io.read_inputs()
    out("2) J16 girişleri: " + "  ".join(f"G{i + 2}={'1' if bits >> i & 1 else '0'}" for i in range(3)))
    if found[ADDR_ADS1115] and found[ADDR_MCP4725]:
        adc, dac = Ads1115(bus), Mcp4725(bus)
        cal = calibrate_ao(dac, adc, sleep)
        out("3) AO kalibrasyonu (AIN2 geri okuma):")
        for v, m in cal["points"]:
            out(f"   istenen {v:4.1f} V  ölçülen {m:6.3f} V")
        out(f"   önerilen ao_gain_correction = {cal['gain_correction']}  "
            f"(doğrusallık farkı %{cal['nonlinearity'] * 100:.2f}) -> {'UYGUN' if cal['ok'] else 'HATALI: U10/U11/R16/R17 kontrol'}")
        ok &= cal["ok"]
        out(f"4) J17 AI1 = {adc.read_volts(0):.3f} V   AI2 = {adc.read_volts(1):.3f} V")
    else:
        out("3-4) Yalıtımlı taraf yanıt vermiyor: AO/AI testi atlandı.")
    if outputs:
        out("5) J15 kontakları (sürücü bağlı OLMAMALI):")
        for i, name in enumerate(("Ç4 RUN", "Ç5", "Ç6", "Ç7 RST")):
            io.set_output(i, True)
            out(f"   {name}: KAPALI (1 s)")
            sleep(1.0)
            io.set_output(i, False)
    for i in range(4):
        io.set_output(i, False)
    out("SONUÇ: " + ("GEÇTİ" if ok else "HATA VAR"))
    return ok


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--i2c", default="smbus", choices=("smbus", "mock"))
    ap.add_argument("--cikislar", action="store_true", help="J15 kontaklarını sırayla kapat")
    args = ap.parse_args()
    raise SystemExit(0 if run(open_bus(args.i2c), args.cikislar) else 1)


if __name__ == "__main__":
    main()
