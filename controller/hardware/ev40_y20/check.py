"""netlist.py için elektriksel ve yazılım uyumluluk kontrolleri.

Çalıştırma (controller klasöründen):
    .venv/Scripts/python.exe hardware/ev40_y20/check.py
Hata varsa çıkış kodu 1 olur.
"""
from __future__ import annotations

import pathlib
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import netlist as nl  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


nets = nl.nets()

# 1. Her net en az iki pine bağlı olmalı (açık uç yok).
for net, pins in sorted(nets.items()):
    if len(pins) < 2 and net not in nl.SINGLE_PIN_OK:
        err(f"tek bağlantılı net: {net} {pins}")

# 2. Güç netleri birbirine kısa devre olmamalı: bir pin iki nete bağlanamaz
#    (sözlük yapısı bunu zaten engeller); bir parçanın iki pini aynı güç
#    netine bağlıysa yalnızca izin verilen parçalarda olmalı.
POWER = {"GND", "3V3", "5V", "V24", "VREF33", "V24_LOOP", "SG", "V5I", "V12I", "V5REF", "V24_OUT", "V24_ENC", "V24_PWM"}
ALLOWED_MULTI = {"J1", "U2", "U6", "U3", "U1", "U10", "U11", "U12", "U13", "U14", "U15", "U17", "U_IS1", "U_IS2", "J17", "J22", "SW_DRV", "SW_CFG", "U8", "U_EN", "U_EN2", "U16"}
for ref, (_v, _p, pins) in nl.PARTS.items():
    seen: dict[str, int] = {}
    for net in pins.values():
        seen[net] = seen.get(net, 0) + 1
    for net, count in seen.items():
        if count > 1 and ref not in ALLOWED_MULTI and not (ref == "U18" and net == "V12_GATE" and count == 3):
            err(f"{ref}: {count} pini aynı nette ({net}) -- kısa devre?")

# 3. Pi'nin güç pinlerine başka bir sinyal bağlanmamalı; her GPIO yalnızca
#    bir işlev için kullanılmalı.
gpio_users: dict[str, set[str]] = {}
for net, pins in nets.items():
    if net.startswith("GPIO"):
        gpio_users[net] = {r for r, _ in pins if r != "J1"}
        if not any(r == "J1" for r, _ in pins):
            err(f"{net} Pi konnektörüne bağlı değil")

# 4. controller.yaml ile GPIO eşlemesi aynı olmalı.
cfg = yaml.safe_load((ROOT / "config" / "controller.yaml").read_text(encoding="utf-8"))
expected_inputs = set(cfg["directions"]["up"]["inputs"]) | set(cfg["directions"]["down"]["inputs"])
expected_outputs = set(cfg["directions"]["up"]["outputs"]) | set(cfg["directions"]["down"]["outputs"])
alarms = cfg.get("alarm") or cfg.get("alarms") or {}
for key in ("alarm1_pin", "alarm2_pin"):
    pin = None
    for section in cfg.values():
        if isinstance(section, dict) and key in section:
            pin = section[key]
    if pin is None:
        err(f"controller.yaml'da {key} bulunamadı")
    else:
        expected_outputs.add(pin)

board_inputs = {int(g[4:]) for _c, g, *_ in nl.INPUTS}
board_outputs = {int(g[4:]) for _c, g, *_ in nl.OUTPUTS}
missing_in = expected_inputs - board_inputs
missing_out = expected_outputs - board_outputs
if missing_in:
    err(f"yazılımın okuduğu girişler kartta yok: {sorted(missing_in)}")
if missing_out:
    err(f"yazılımın sürdüğü çıkışlar kartta yok: {sorted(missing_out)}")
for pin_key in ("ok_pin", "error_pin"):
    pin = cfg["signal"][pin_key]
    if f"GPIO{pin}" not in nets:
        err(f"signal.{pin_key} = GPIO{pin} kartta bağlı değil")
for g in (14, 15):  # UART (/dev/ttyAMA0)
    if f"GPIO{g}" not in nets:
        err(f"UART GPIO{g} bağlı değil")
for g in (8, 9, 10, 11):  # SPI0 CE0 (MCP3002/3202)
    if f"GPIO{g}" not in nets:
        err(f"SPI GPIO{g} bağlı değil")
if "GPIO4" not in nets:
    err("1-Wire GPIO4 bağlı değil")
if "GPIO26" not in nets:
    err("Wi-Fi jumper GPIO26 bağlı değil")

# 5. Girişler opto çıkışından, çıkışlar ULN2003'e gitmeli; ve her giriş
#    pull-down'lı olmalı (sinyal yokken 0 okunur, yazılımdaki PUD_DOWN gibi).
for ch, gpio, *_ in nl.INPUTS:
    users = gpio_users.get(gpio, set())
    if not {f"U_IN{ch}", f"R_PD{ch}"} <= users:
        err(f"giriş {ch} ({gpio}): opto/pull-down eksik: {users}")
for ch, gpio, *_ in nl.OUTPUTS:
    users = gpio_users.get(gpio, set())
    if not {"U2", f"R_GD{ch}"} <= users:
        err(f"çıkış {ch} ({gpio}): ULN2003/pull-down eksik: {users}")
    if nl.PARTS["U2"][2].get(17 - ch) != f"K{ch}_DRV":
        err(f"ULN2003 OUT{ch} (pin {17 - ch}) K{ch} bobinine gitmiyor")

# 6. Bir GPIO birden fazla görevde mi? (giriş ve çıkış aynı pin)
in_g = {g for _c, g, *_ in nl.INPUTS}
out_g = {g for _c, g, *_ in nl.OUTPUTS}
special = {"GPIO2", "GPIO3", "GPIO4", "GPIO5", "GPIO6", "GPIO8", "GPIO9", "GPIO10",
           "GPIO11", "GPIO14", "GPIO15", "GPIO26"}
for a, b, name in ((in_g, out_g, "giriş/çıkış"), (in_g, special, "giriş/özel"),
                   (out_g, special, "çıkış/özel")):
    if a & b:
        err(f"aynı GPIO iki görevde ({name}): {sorted(a & b)}")

# 7. Güç bütçesi (5 V rayı, LM2596 3 A).
# 6. Yalıtım bariyeri: sürücü tarafı (SG) ile Pi tarafı (GND) yalnızca
#    yalıtkan parçalar üzerinden "karşılaşır". Bu parçaların pinleri iki
#    tarafa ayrılır; diğer her parça tek bir tarafta kalmalı.
ISOLATORS = nl.ISOLATORS
iso = nl.iso_nets()
for ref, (pi_side, drv_side) in ISOLATORS.items():
    pins = nl.PARTS[ref][2]
    bad = [pins[p] for p in pi_side if p in pins and pins[p] in iso]
    if bad:
        err(f"{ref}: Pi tarafı pini yalıtımlı nette {bad}")
leak = iso & {"GND", "3V3", "5V", "V24"} | {n for n in iso if n.startswith("GPIO")}
if leak:
    err(f"yalıtım bariyeri delinmiş: {sorted(leak)} sürücü tarafına bağlı")
ISO_NETS = sorted(iso)

budget_5v = 0.6 + len(nl.OUTPUTS) * (0.034 + 0.003) + 0.01  # Pi + röle (HF41F 147 Ω) + LED
if budget_5v > 2.5:
    err(f"5 V yükü çok yüksek: {budget_5v:.2f} A")

def require_pins(ref, expected):
    actual = nl.PARTS[ref][2]
    for pin, name in expected.items():
        if actual.get(pin) != name:
            err(f"{ref}.{pin} beklenen {name}, bulunan {actual.get(pin)}")


require_pins("J25", {1: "V_PWM_RAW", 2: "GND"})
require_pins("J26", {1: "V12_GATE", 2: "GND", 3: "PWM_OE_N"})
require_pins("U14", {6: "PWM1_IN", 7: "PWM2_IN", 23: "PWM_OE_N"})
require_pins("R_OE", {1: "3V3", 2: "PWM_OE_N"})
require_pins("U18", {1: "V12_GATE", 2: "PWM1_IN", 3: "GND", 4: "PWM2_IN",
                     5: "PWM2_DRV", 6: "V12_GATE", 7: "PWM1_DRV", 8: "V12_GATE"})
require_pins("U17", {1: "3V3", 4: "PWM1_IS", 5: "PWM2_IS", 6: "HALL_ADC",
                     7: "V24_MON", 8: "3V3", 9: "GPIO2", 10: "GPIO3"})
if set(nets["V_PWM_RAW"]) != {("J25", 1), ("F6", 1), ("F7", 1)}:
    err(f'J25 ham güç hattı {nets["V_PWM_RAW"]}')
for ch in (1, 2):
    rail = f"V_PWM{ch}"
    out = f"PWM{ch}_OUT"
    sh = f"PWM{ch}_SH"
    require_pins(f"F{5+ch}", {1: "V_PWM_RAW", 2: rail})
    require_pins("J22", {2*ch-1: rail, 2*ch: out})
    require_pins(f"D_TV{ch}", {"K": rail, "A": "GND"})
    require_pins(f"D_PWM{ch}", {"K": rail, "A": out})
    require_pins(f"R_PG{ch}", {1: f"PWM{ch}_DRV", 2: f"PWM{ch}_G"})
    require_pins(f"R_PDM{ch}", {1: f"PWM{ch}_G", 2: sh})
    require_pins(f"Q_PWM{ch}", {1: f"PWM{ch}_G", 2: out, 3: sh})
    require_pins(f"R_IS{ch}", {1: sh, 2: "GND"})
    require_pins(f"R_SEN{ch}", {1: sh, 2: f"PWM{ch}_SENSE"})
    require_pins(f"U_IS{ch}", {1: f"PWM{ch}_IS", 3: f"PWM{ch}_SENSE", 4: "GND"})
    if nl.PARTS[f"R_IS{ch}"][1] != "R_2512":
        err("Y20 şönt kılıfı 2512 olmalı")

if errors:
    print("HATALAR:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print(f"OK: {len(nl.PARTS)} parça, {len(nets)} net; GPIO eşlemesi controller.yaml ile aynı; "
      f"5 V yükü ~{budget_5v:.2f} A; yalıtımlı taraf {len(ISO_NETS)} net")
