"""Programmable inputs and outputs (web UI "Giriş / Çıkış" page).

The board's spare and general-purpose channels get a function chosen in the
`io:` config section instead of a fixed meaning:

  name  id   terminal     hardware
  G1    in6  J3 G1±       230 V AC opto (like A/B/C/D), Pi GPIO16
  G2    di1  J16 G2±      24 V DC opto, TCA9555 port 1 bit 0
  G3    di2  J16 G3±      bit 1
  G4    di3  J16 G4±      bit 2
  Ç1    k4   J7 relay K4  Pi GPIO20 (limits.alarm1_pin)
  Ç2    k5   J8 relay K5  Pi GPIO21 (limits.alarm2_pin)
  Ç3    k6   J9 relay K6  Pi GPIO13
  Ç4-Ç7 do1..do4  J15    photoMOS dry contacts, TCA9555 port 0 bits 0..3

The names (G1.., Ç1..) are what the board's silkscreen prints; the ids stay
as config keys so existing controller.yaml files keep working.

The valve relays K1-K3 and the lift-controller inputs A/B/C/D/I keep their
fixed meaning: they are what makes the lift move and are never offered.

A channel the terminal drive adapter uses (RUN, fault reset, fault and ready
inputs) is "reserved": shown in the UI with its drive function, not
assignable. TCA9555 channels only exist on the new board; when the expander
does not answer they are shown as unavailable and everything else works.

Keys per channel: `<ch>_function` and `<ch>_invert` (input: contact is NC /
active when de-energised; output: contact OPEN while the function is true).
k4/k5 default to alarm1/alarm2, which keeps the old fixed alarm outputs.
"""
from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass
from typing import Callable

logger = logging.getLogger("ev40ctl.io")

INPUT_FUNCTIONS = {
    "none": "Kullanılmıyor",
    "pump_stop": "Pompa durdurma (motor termik, yağ termostatı…)",
    "alarm": "Harici alarm (kaydet + çıkışa aktar)",
    "drive_reset": "Sürücü arıza reset (kabin dururken)",
    "a3_monitor": "A3 / UCM valf konum izleme (S1–S3)",
    "oil_level": "Yağ seviyesi düşük (şamandıra)",
    "log": "Yalnız kaydet (olay loguna yaz)",
}
OUTPUT_FUNCTIONS = {
    "none": "Kullanılmıyor (açık)",
    "alarm1": "Alarm 1 (Limitler: basınç / sıcaklık)",
    "alarm2": "Alarm 2 (Limitler: basınç / sıcaklık)",
    "ready": "Sistem hazır (hata yok, sürücü cevap veriyor)",
    "moving": "Kabin hareket ediyor",
    "a3_valve": "A3 / Emniyet valfi (yukarı veya aşağı hareket varken)",
    "up": "Yukarı yönde",
    "down": "Aşağı yönde",
    "pump": "Pompa çalışıyor",
    "drive_fault": "Sürücü arızalı veya cevap vermiyor",
    "error": "Hata sayacı var",
    "ext_alarm": "Harici alarm girişi aktif",
    "pump_stop": "Pompa durdurma girişi aktif",
}


@dataclass(frozen=True)
class Channel:
    id: str
    kind: str          # "input" | "output"
    bus: str           # "gpio" | "tca"
    address: int       # GPIO number or TCA9555 bit
    name: str          # as printed on the board: G1.., Ç1..
    terminal: str      # where on the board
    rating: str        # what may be connected

    @property
    def label(self) -> str:
        return f"{self.name} ({self.terminal})"


_G1 = "24–230 V AC/DC evrensel giriş (A/B/C/D/I gibi)"
_G24 = "24 V DC giriş; besleme aynı klemensin +24V/0V ucunda"
_RELAY = "röle kontağı C/NO/NC, 6 A 250 V AC, DC en çok 30 V"
_DRY = "kuru kontak, 60 V 0,5 A AC/DC"


def channels(limits_cfg: dict) -> list[Channel]:
    return [
        Channel("in6", "input", "gpio", 16, "G1", "J21 klemensi, G1+ / G1−", _G1),
        Channel("di1", "input", "tca", 0, "G2", "J16 klemensi, G2+ / G2−", _G24),
        Channel("di2", "input", "tca", 1, "G3", "J16 klemensi, G3+ / G3−", _G24),
        Channel("di3", "input", "tca", 2, "G4", "J16 klemensi, G4+ / G4−", _G24),
        Channel("k4", "output", "gpio", int(limits_cfg.get("alarm1_pin") or 20), "Ç1", "J7 klemensi, röle K4", _RELAY),
        Channel("k5", "output", "gpio", int(limits_cfg.get("alarm2_pin") or 21), "Ç2", "J8 klemensi, röle K5", _RELAY),
        Channel("k6", "output", "gpio", 13, "Ç3", "J9 klemensi, röle K6", _RELAY),
        Channel("do1", "output", "tca", 0, "Ç4", "J15 klemensi, Ç4 uçları", _DRY),
        Channel("do2", "output", "tca", 1, "Ç5", "J15 klemensi, Ç5 uçları", _DRY),
        Channel("do3", "output", "tca", 2, "Ç6", "J15 klemensi, Ç6 uçları", _DRY),
        Channel("do4", "output", "tca", 3, "Ç7", "J15 klemensi, Ç7 uçları", _DRY),
    ]


DEFAULT_FUNCTIONS = {"k4": "alarm1", "k5": "alarm2"}


def defaults(limits_cfg: dict | None = None) -> dict:
    out = {}
    for ch in channels(limits_cfg or {}):
        out[f"{ch.id}_function"] = DEFAULT_FUNCTIONS.get(ch.id, "none")
        out[f"{ch.id}_invert"] = False
    return out


def validate(values: dict, limits_cfg: dict) -> None:
    """ValueError (Turkish) for an unknown key or function."""
    by_id = {ch.id: ch for ch in channels(limits_cfg)}
    for key, value in values.items():
        ch_id, _, field = key.partition("_")
        ch = by_id.get(ch_id)
        if ch is None or field not in ("function", "invert"):
            raise ValueError(f"Giriş/Çıkış: bilinmeyen ayar {key!r}")
        if field == "invert":
            if not isinstance(value, bool):
                raise ValueError(f"Giriş/Çıkış / {key}: evet/hayır olmalı")
            continue
        allowed = INPUT_FUNCTIONS if ch.kind == "input" else OUTPUT_FUNCTIONS
        if value not in allowed:
            raise ValueError(f"Giriş/Çıkış / {ch.name}: '{value}' bu kanal için geçerli bir işlev değil")


TCA_RETRY_S = 1.0   # retry interval after an I2C error


class IoFunctions:
    """Reads the programmable inputs and drives the programmable outputs.
    tick() runs from the main loop (every 0.2 s)."""

    def __init__(self, cfg: dict, limits_cfg: dict, gpio_read: Callable[[int], bool],
                 gpio_write: Callable[[int, bool], None], expander, state: dict[str, Callable[[], bool]],
                 on_pump_stop: Callable[[bool], None], on_drive_reset: Callable[[], None],
                 on_ext_alarm: Callable[[], None], reserved: dict[str, str] | None = None) -> None:
        self._cfg = cfg                      # live `io` section (edited from the UI)
        self._limits = limits_cfg
        self._read = gpio_read
        self._write = gpio_write
        self._tca = expander                 # Tca9555 or None (old board / no answer)
        self._state = state                  # output-function name -> current value
        self._on_pump_stop = on_pump_stop
        self._on_drive_reset = on_drive_reset
        self._on_ext_alarm = on_ext_alarm
        self.reserved = dict(reserved or {})
        self._lock = threading.Lock()
        self._inputs: dict[str, bool] = {}
        self._outputs: dict[str, bool] = {}
        self._forced: dict[str, float] = {}  # output test: channel -> until (monotonic)
        self._tca_ok = expander is not None
        # A read/write error no longer disables the expander for good: it is
        # retried after TCA_RETRY_S. While it can't be read, an input set to
        # "pump_stop" counts as ACTIVE (fail-safe: a thermal trip must not be
        # forgotten because one I2C transfer failed).
        self._tca_fault = False
        self._tca_retry_at = 0.0
        self.pump_stop_active = False
        self.ext_alarm_active = False
        self.a3_monitor_active = False
        self.oil_level_low = False

    def function(self, ch: Channel) -> str:
        if ch.id in self.reserved:
            return "reserved"
        return self._cfg.get(f"{ch.id}_function", DEFAULT_FUNCTIONS.get(ch.id, "none"))

    def available(self, ch: Channel) -> bool:
        return ch.bus == "gpio" or self._tca_ok

    def _tca_failed(self, what: str) -> None:
        if not self._tca_fault:
            logger.error("TCA9555 %s hatası: G2-G4 / Ç4-Ç7 yeniden denenecek; "
                         "'Pompa durdurma' girişi bu sürede AKTİF sayılır", what)
        self._tca_fault = True
        self._tca_retry_at = time.monotonic() + TCA_RETRY_S

    # ---- inputs ----

    def _read_inputs(self) -> dict[str, bool]:
        tca_bits = None
        if self._tca_ok and any(ch.bus == "tca" and ch.kind == "input" and self.function(ch) != "none"
                                for ch in channels(self._limits)):
            if not self._tca_fault or time.monotonic() >= self._tca_retry_at:
                try:
                    tca_bits = self._tca.read_inputs()
                    if self._tca_fault:
                        logger.info("TCA9555 yeniden okunabiliyor")
                    self._tca_fault = False
                except Exception:  # noqa: BLE001
                    self._tca_failed("okuma")
        out = {}
        for ch in channels(self._limits):
            if ch.kind != "input" or self.function(ch) in ("none", "reserved"):
                continue
            if ch.bus == "gpio":
                level = bool(self._read(ch.address))
            elif tca_bits is not None:
                level = bool(tca_bits >> ch.address & 1)
            elif self._tca_ok and self.function(ch) == "pump_stop":
                out[ch.id] = True            # unreadable: fail-safe, pump stays stopped
                continue
            else:
                continue
            out[ch.id] = level != bool(self._cfg.get(f"{ch.id}_invert", False))
        return out

    def _handle_inputs(self, active: dict[str, bool]) -> None:
        pump_stop = ext_alarm = a3_mon = oil_low = False
        for ch in channels(self._limits):
            if ch.id not in active:
                continue
            func, now, before = self.function(ch), active[ch.id], self._inputs.get(ch.id, False)
            if func == "pump_stop":
                pump_stop |= now
            elif func == "alarm":
                ext_alarm |= now
                if now and not before:
                    self._on_ext_alarm()
            elif func == "a3_monitor":
                a3_mon |= now
            elif func == "oil_level":
                oil_low |= now
            elif func == "drive_reset" and now and not before:
                logger.info("%s: sürücü arıza reset isteği", ch.label)
                self._on_drive_reset()
            if now != before and func in ("log", "alarm", "pump_stop", "a3_monitor", "oil_level"):
                log = logger.warning if now and func != "log" else logger.info
                log("%s (%s): %s", ch.label, INPUT_FUNCTIONS[func],
                    "AKTİF" if now else "normal")
        self._inputs = active
        if pump_stop != self.pump_stop_active:
            self.pump_stop_active = pump_stop
            self._on_pump_stop(pump_stop)
        self.ext_alarm_active = ext_alarm
        self.a3_monitor_active = a3_mon
        self.oil_level_low = oil_low

    # ---- outputs ----

    def _value(self, func: str) -> bool:
        if func == "ext_alarm":
            return self.ext_alarm_active
        if func == "pump_stop":
            return self.pump_stop_active
        if func == "a3_valve":
            getter = self._state.get("moving")
            return bool(getter()) if getter else False
        getter = self._state.get(func)
        return bool(getter()) if getter else False

    def _drive_outputs(self) -> None:
        now = time.monotonic()
        for ch in channels(self._limits):
            func = self.function(ch)
            if ch.kind != "output" or func == "reserved" or not self.available(ch):
                continue
            forced = self._forced.get(ch.id)
            if forced is not None and now < forced:
                level = True
            else:
                self._forced.pop(ch.id, None)
                if func == "none":
                    level = False
                else:
                    level = self._value(func) != bool(self._cfg.get(f"{ch.id}_invert", False))
            if self._outputs.get(ch.id) == level:
                continue
            try:
                if ch.bus == "gpio":
                    self._write(ch.address, level)
                else:
                    self._tca.set_output(ch.address, level)
            except Exception:  # noqa: BLE001
                logger.exception("%s yazılamadı", ch.label)
                if ch.bus == "tca":
                    self._tca_failed("yazma")
                continue
            self._outputs[ch.id] = level

    def tick(self) -> None:
        with self._lock:
            self._handle_inputs(self._read_inputs())
            self._drive_outputs()

    def test_output(self, ch_id: str, seconds: float = 2.0) -> None:
        """Close an output contact for a few seconds (commissioning)."""
        ch = next((c for c in channels(self._limits) if c.id == ch_id and c.kind == "output"), None)
        if ch is None:
            raise ValueError(f"bilinmeyen çıkış: {ch_id}")
        if ch.id in self.reserved:
            raise ValueError(f"{ch.name}: {self.reserved[ch.id]} için ayrılmış")
        if not self.available(ch):
            raise ValueError(f"{ch.name} bu kartta yok (yalnız yeni kartta var)")
        with self._lock:
            self._forced[ch.id] = time.monotonic() + seconds
            self._drive_outputs()

    def snapshot(self) -> dict:
        rows = []
        for ch in channels(self._limits):
            func = self.function(ch)
            state = (self._inputs.get(ch.id) if ch.kind == "input" else self._outputs.get(ch.id))
            rows.append({
                "id": ch.id, "kind": ch.kind, "name": ch.name, "terminal": ch.terminal,
                "rating": ch.rating,
                "function": func, "invert": bool(self._cfg.get(f"{ch.id}_invert", False)),
                "reserved": self.reserved.get(ch.id), "available": self.available(ch),
                "active": bool(state) if state is not None else None,
            })
        return {"channels": rows,
                "functions": {"input": INPUT_FUNCTIONS, "output": OUTPUT_FUNCTIONS},
                "pump_stop_active": self.pump_stop_active,
                "ext_alarm_active": self.ext_alarm_active,
                "a3_monitor_active": self.a3_monitor_active,
                "oil_level_low": self.oil_level_low}
