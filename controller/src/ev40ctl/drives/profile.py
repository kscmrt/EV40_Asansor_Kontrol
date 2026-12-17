"""Data-driven Modbus RTU adapter: one class, one `Profile` table per brand.

Most inverters are controlled the same way over Modbus: write a control
word (or a short sequence of them) to run/stop/reset, write a frequency
reference in some scaling, read a status word, output frequency, output
current and a fault code. Only the register numbers, values and scalings
differ, so each brand is a `Profile` in drives/profiles.py, every value
cited from the manufacturer's manual (docs/arastirma/*.md).

Yaskawa (ENTER command, T1 tuning) and ABB (state machine with status
polling) keep their own adapters; everything else goes through here.

Write policy (same as the other adapters):
  - run/stop/reference writes are commands: no read-back, ride-critical;
  - start-up defaults are verified writes (read back), RAM only where the
    drive allows it, never a periodic EEPROM write;
  - monitoring reads are quiet (single attempt, no fault counters).
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Callable

from ev40ctl.modbus.yaskawa import ModbusDevice, make_backend

logger = logging.getLogger("ev40ctl.drives.profile")

Write = tuple[int, int]                      # (PDU address, raw value)
Default = tuple[int, int, str, str]          # (PDU address, raw, label, why)


@dataclass(frozen=True)
class Monitor:
    register: int
    lsb: float                    # SI units per LSB (Hz or A)
    signed: bool = False
    words: int = 1                # 2 = 32-bit value
    low_word_first: bool = True
    # Value is a fraction of a configured full scale instead of fixed units
    # (e.g. current as % of motor rated current): lsb is then per-unit and
    # `scale_by` names the settings attribute to multiply with.
    scale_by: str | None = None


@dataclass(frozen=True)
class MotorParam:
    key: str                      # motor: section key in controller.yaml
    register: int
    factor: float                 # raw = value * factor
    label: str
    words: int = 1


@dataclass(frozen=True)
class Profile:
    brand: str                    # controller.yaml inverter.driver
    title: str
    source: str                   # manual(s) the values come from
    # run control
    run: tuple[Write, ...]
    stop: tuple[Write, ...]
    reset: tuple[Write, ...]
    # reference: raw = hz * ref_per_hz  (ref_mode "hz")
    #            raw = hz / max_hz * ref_full_scale  (ref_mode "percent")
    ref_register: int
    ref_mode: str = "hz"
    ref_per_hz: float = 100.0
    ref_full_scale: int = 0x4000
    # status / monitors
    status_register: int | None = None
    fault_mask: int = 0
    output_hz: Monitor | None = None
    current: Monitor | None = None
    fault_code_register: int | None = None
    # parameters
    param_address: Callable[[str], int] | None = None
    param_label_example: str = ""
    defaults: Callable[["ProfileSettings"], list[Default]] = lambda s: []
    save: tuple[Write, ...] = ()            # persist pending writes to EEPROM
    motor: tuple[MotorParam, ...] = ()
    command_registers: frozenset[int] = frozenset()   # no read-back on write
    sequence_delay_s: float = 0.02         # between writes of run/stop/reset sequences


@dataclass
class ProfileSettings:
    max_hz: float = 50.0          # frequency that ref_full_scale means (percent mode)
    motor_current_a: float = 10.0  # for current monitors scaled by rated current


class ProfileDrive:
    has_parameters = True

    def __init__(self, device: ModbusDevice, profile: Profile, settings: ProfileSettings,
                 model: str, sleep: Callable[[float], None] = time.sleep) -> None:
        if profile.ref_mode not in ("hz", "percent"):
            raise ValueError(f"{profile.brand}: ref_mode must be hz|percent")
        if not 1.0 <= settings.max_hz <= 600.0:
            raise ValueError(f"max_hz must be 1..600, got {settings.max_hz}")
        self._dev = device
        self.p = profile
        self.s = settings
        self.brand = profile.brand
        self.model = model
        self._sleep = sleep
        self._last_hz = 0.0
        self._running = False

    @property
    def last_hz(self) -> float:
        return self._last_hz

    # --- run control -------------------------------------------------------------
    def _sequence(self, writes: tuple[Write, ...]) -> None:
        for i, (address, value) in enumerate(writes):
            if i:
                self._sleep(self.p.sequence_delay_s)
            self._dev.write_command(address, value & 0xFFFF)

    def set_running(self, running: bool) -> None:
        if running:
            self._check_not_faulted()
        self._sequence(self.p.run if running else self.p.stop)
        self._running = running

    def _check_not_faulted(self) -> None:
        """Before RUN: status-word fault bit, or (brands without one) a
        non-zero active fault code."""
        if self.p.status_register is not None and self.p.fault_mask:
            status = self._dev.read_register(self.p.status_register)
            if status & self.p.fault_mask:
                raise RuntimeError(f"{self.p.title}: sürücü arızada (durum 0x{status:04x}); önce arızayı giderin")
        elif self.p.fault_code_register is not None:
            code = self._dev.read_register(self.p.fault_code_register)
            if code:
                raise RuntimeError(f"{self.p.title}: sürücü arızada (arıza kodu {code}); önce arızayı giderin")

    def encode_reference(self, hz: float) -> int:
        if self.p.ref_mode == "hz":
            raw = round(hz * self.p.ref_per_hz)
        else:
            raw = round(hz / self.s.max_hz * self.p.ref_full_scale)
        return max(-32768, min(32767, raw)) & 0xFFFF

    def set_frequency_hz(self, hz: float) -> None:
        self._dev.write_command(self.p.ref_register, self.encode_reference(hz))
        self._last_hz = hz

    def reset_fault(self) -> None:
        self._sequence(self.p.reset)

    # --- monitoring --------------------------------------------------------------
    def _read_monitor(self, m: Monitor) -> float:
        words = [self._dev.read_register_quiet(m.register + i) for i in range(m.words)]
        if m.words == 1:
            value = words[0]
            bits = 16
        else:
            lo, hi = (words[0], words[1]) if m.low_word_first else (words[1], words[0])
            value = (hi << 16) | lo
            bits = 32
        if m.signed and value >> (bits - 1):
            value -= 1 << bits
        scaled = value * m.lsb
        if m.scale_by:
            scaled *= getattr(self.s, m.scale_by)
        return scaled

    def read_monitor(self) -> dict:
        hz = abs(self._read_monitor(self.p.output_hz)) if self.p.output_hz else 0.0
        amps = abs(self._read_monitor(self.p.current)) if self.p.current else 0.0
        return {"output_hz": round(float(hz), 2), "current_a": round(float(amps), 2)}

    def read_fault_code(self) -> int | None:
        if self.p.fault_code_register is None:
            return None
        return self._dev.read_register_quiet(self.p.fault_code_register)

    # --- parameters --------------------------------------------------------------
    def resolve_param(self, label: str | None, address: str | None) -> int:
        if label:
            if self.p.param_address is None:
                raise ValueError(f"{self.p.title}: parametre etiketi desteklenmiyor, register adresi girin")
            return self.p.param_address(label.strip())
        if address:
            value = int(str(address).strip(), 0)
            if not 0 <= value <= 0xFFFF:
                raise ValueError(f"register address out of range: {address}")
            return value
        raise ValueError(f"parametre etiketi (örn. {self.p.param_label_example}) veya register adresi girin")

    def read_register(self, address: int) -> int:
        return self._dev.read_register(address)

    def write_register(self, address: int, value: int) -> None:
        if address in self.p.command_registers:
            self._dev.write_command(address, value & 0xFFFF)
        else:
            self._dev.write_register(address, value & 0xFFFF)

    def commit_params(self, persist: bool) -> None:
        if persist and self.p.save:
            self._sequence(self.p.save)
            logger.info("%s: parameter save requested", self.brand)

    def write_parameter(self, address: int, value: int) -> None:
        self.write_register(address, value)
        self.commit_params(persist=True)

    def apply_defaults(self, abort=None) -> None:
        for address, value, label, why in self.p.defaults(self.s):
            if abort is not None and abort():
                raise RuntimeError(f"drive init aborted before {label}: car no longer idle")
            self.write_register(address, value)
            logger.info("%s init: %s (reg %d) <- %d  # %s", self.brand, label, address, value, why)
        self._sequence(self.p.stop)

    def apply_motor_parameters(self, motor_cfg: dict) -> None:
        if not self.p.motor:
            raise RuntimeError(f"{self.p.title}: motor etiket değerleri sürücü panelinden girilir")
        for mp in self.p.motor:
            value = motor_cfg.get(mp.key)
            if value is None:
                continue
            raw = int(round(float(value) * mp.factor))
            if mp.words == 2:
                self._dev.write_registers(mp.register, [raw & 0xFFFF, (raw >> 16) & 0xFFFF])
            else:
                self.write_register(mp.register, raw)
            logger.info("%s motor: %s <- %s (raw %d)", self.brand, mp.label, value, raw)
        self.commit_params(persist=True)

    def apply_autotuning_data(self, motor_cfg: dict) -> None:
        raise RuntimeError(f"{self.p.title}: motor tanıma sürücü panelinden başlatılır")

    def param_limits(self) -> dict:
        return {}

    def set_torque_compensation(self, value: int) -> None:
        if not 0 <= value <= 250:
            raise ValueError(f"torque compensation must be 0..250, got {value}")
        logger.debug("%s: torque compensation %d ignored (set on the drive)", self.brand, value)


class ProfileMockBackend:
    """In-memory drive following a profile: RUN copies the reference into the
    output-frequency monitor so the dev UI's charts move."""

    def __init__(self, profile: Profile, settings: ProfileSettings) -> None:
        self.p = profile
        self.s = settings
        self.regs: dict[int, int] = {}
        self.running = False

    def read_holding(self, slave: int, address: int) -> int:
        return self.regs.get(address, 0)

    read_holding_once = read_holding

    def _refresh(self) -> None:
        raw = self.regs.get(self.p.ref_register, 0)
        if raw & 0x8000:
            raw -= 0x10000
        hz = (raw / self.p.ref_per_hz if self.p.ref_mode == "hz"
              else raw / self.p.ref_full_scale * self.s.max_hz) if self.running else 0.0
        for mon, value in ((self.p.output_hz, hz), (self.p.current, (6 + hz * 0.6) if self.running else 0.0)):
            if mon is None:
                continue
            per = mon.lsb * (getattr(self.s, mon.scale_by) if mon.scale_by else 1.0)
            raw_v = int(round(value / per)) & 0xFFFF_FFFF
            if mon.words == 1:
                self.regs[mon.register] = raw_v & 0xFFFF
            else:
                lo, hi = raw_v & 0xFFFF, raw_v >> 16
                self.regs[mon.register], self.regs[mon.register + 1] = (lo, hi) if mon.low_word_first else (hi, lo)

    def write_holding(self, slave: int, address: int, value: int) -> None:
        self.regs[address] = value
        if self.p.run and (address, value) == self.p.run[-1]:
            self.running = True
        elif self.p.stop and (address, value) == self.p.stop[-1]:
            self.running = False
        self._refresh()

    def write_holding_multi(self, slave: int, address: int, values: list[int]) -> None:
        for i, v in enumerate(values):
            self.write_holding(slave, address + i, v)


def build_for(profile: Profile):
    def build(modbus_cfg, inverter_cfg,
              on_read_error: Callable[[], None] | None = None,
              on_write_error: Callable[[], None] | None = None) -> ProfileDrive:
        settings = ProfileSettings(
            max_hz=float(getattr(inverter_cfg, "frequency_scaling_hz", 50.0)),
            motor_current_a=float(getattr(inverter_cfg, "rated_current_a", None) or 10.0),
        )
        backend = (ProfileMockBackend(profile, settings) if modbus_cfg.backend == "mock"
                   else make_backend(modbus_cfg))
        device = ModbusDevice(backend, inverter_cfg.slave_id, getattr(inverter_cfg, "retries", 2),
                              on_read_error=on_read_error, on_write_error=on_write_error)
        return ProfileDrive(device, profile, settings, model=getattr(inverter_cfg, "model", ""))
    return build
