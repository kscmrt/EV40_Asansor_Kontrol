"""Terminal-mode adapter: ANY inverter, wired by its control terminals.

For drives without Modbus (or when the installer prefers wires), the new
board's drive interface gives the same control the Modbus adapters do:

  - RUN: a photoMOS dry contact (J15 DO1) closed into the drive's FWD/RUN
    input. Being a dry contact it works with sink (NPN) and source (PNP)
    input logic and with the drive's own +24 V or common.
  - Frequency reference: isolated 0-10 V (J17 AO) into the drive's voltage
    analog input, rescaled so 10 V = `max_hz`. The drive's own accel/decel
    times must be set to their minimum: the controller owns the ramp and
    updates this voltage every control tick, exactly as it writes the Modbus
    reference on the other adapters.
  - FAULT (and READY) back from the drive's relay/open-collector outputs into
    opto inputs (J16), read through the TCA9555 expander.
  - Optional monitors: the drive's analog outputs (0-10 V) into the isolated
    ADS1115, scaled to output frequency and output current.

There are no drive parameters in this mode: everything else (motor data,
input functions, AI scaling, ramps) is set on the drive's keypad, following
the per-brand checklist in drives/catalog.py.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Callable

from ev40ctl.io.i2c_devices import Ads1115, Mcp4725, Tca9555, open_bus

logger = logging.getLogger("ev40ctl.drives.terminal")

BRAND = "terminal"


@dataclass
class TerminalSettings:
    max_hz: float = 50.0                 # drive frequency at AO = 10 V (drive's AI gain)
    run_output: int = 0                  # TCA9555 port-0 bit = J15 DO1
    reset_output: int | None = 3         # DO4 pulsed to reset a drive fault
    fault_input: int | None = 0          # port-1 bit = J16 IN1 (drive fault relay)
    # Fail-safe (default): the drive's fault relay is wired CLOSED = healthy,
    # so a de-energised input (fault, drive unpowered, broken wire) = fault.
    fault_active_high: bool = False
    ready_input: int | None = None       # J16 IN2, e.g. drive "ready" output
    hz_monitor_channel: int | None = None    # ADS1115 channel of drive AO "output frequency"
    hz_monitor_full_scale: float = 50.0       # Hz at 10 V on that channel
    current_monitor_channel: int | None = None
    current_full_scale_a: float = 20.0        # A at 10 V on that channel
    ao_gain_correction: float = 1.0      # site calibration of the 0-10 V output
    i2c_backend: str = "smbus"           # smbus (Pi) | mock


class TerminalDrive:
    brand = BRAND
    has_parameters = False

    def __init__(self, expander: Tca9555, dac: Mcp4725, adc: Ads1115 | None,
                 settings: TerminalSettings, model: str = "generic",
                 sleep: Callable[[float], None] = time.sleep) -> None:
        if not 1.0 <= settings.max_hz <= 400.0:
            raise ValueError(f"max_hz must be 1..400, got {settings.max_hz}")
        self._io = expander
        self._dac = dac
        self._adc = adc
        self.s = settings
        self.model = model
        self._sleep = sleep
        self._last_hz = 0.0
        dac.gain_correction = settings.ao_gain_correction

    @property
    def last_hz(self) -> float:
        return self._last_hz

    # --- status inputs ---------------------------------------------------------
    def fault_active(self) -> bool:
        if self.s.fault_input is None:
            return False
        level = self._io.read_input(self.s.fault_input)
        return level if self.s.fault_active_high else not level

    def ready(self) -> bool | None:
        if self.s.ready_input is None:
            return None
        return self._io.read_input(self.s.ready_input)

    # --- run control -------------------------------------------------------------
    def set_running(self, running: bool) -> None:
        if running and self.fault_active():
            raise RuntimeError("sürücü arıza kontağı aktif (G2 girişi): önce sürücüdeki arızayı giderin")
        self._io.set_output(self.s.run_output, running)

    def set_frequency_hz(self, hz: float) -> None:
        hz = max(0.0, min(self.s.max_hz, hz))
        self._dac.write_volts(hz / self.s.max_hz * self._dac.full_scale_v)
        self._last_hz = hz

    def reset_fault(self) -> None:
        if self.s.reset_output is None:
            raise RuntimeError("arıza reset çıkışı tanımlı değil (reset_output)")
        self._io.set_output(self.s.reset_output, True)
        self._sleep(0.3)
        self._io.set_output(self.s.reset_output, False)

    # --- monitoring --------------------------------------------------------------
    def read_monitor(self) -> dict:
        hz = 0.0
        amps = 0.0
        if self._adc is not None and self.s.hz_monitor_channel is not None:
            hz = self._adc.read_volts(self.s.hz_monitor_channel) / 10.0 * self.s.hz_monitor_full_scale
        elif self._io.output(self.s.run_output):
            hz = self._last_hz          # no feedback wired: show the reference
        if self._adc is not None and self.s.current_monitor_channel is not None:
            amps = self._adc.read_volts(self.s.current_monitor_channel) / 10.0 * self.s.current_full_scale_a
        return {"output_hz": round(float(hz), 2), "current_a": round(float(amps), 2)}

    # --- parameters: none in terminal mode ---------------------------------------
    _NO_PARAMS = "klemens modunda sürücü parametresi okunamaz/yazılamaz; sürücü panelini kullanın"

    def resolve_param(self, label, address) -> int:
        raise RuntimeError(self._NO_PARAMS)

    def read_register(self, address: int) -> int:
        raise RuntimeError(self._NO_PARAMS)

    def write_register(self, address: int, value: int) -> None:
        raise RuntimeError(self._NO_PARAMS)

    def write_parameter(self, address: int, value: int) -> None:
        raise RuntimeError(self._NO_PARAMS)

    def commit_params(self, persist: bool) -> None:
        return None

    def apply_defaults(self, abort=None) -> None:
        # Nothing to write: park the outputs in a safe state.
        self._io.set_output(self.s.run_output, False)
        self.set_frequency_hz(0.0)
        logger.info("terminal drive: outputs parked (RUN open, AO 0 V)")

    def apply_motor_parameters(self, motor_cfg: dict) -> None:
        raise RuntimeError("klemens modunda motor etiket değerleri sürücü panelinden girilir")

    def apply_autotuning_data(self, motor_cfg: dict) -> None:
        raise RuntimeError("klemens modunda motor tanıma sürücü panelinden başlatılır")

    def param_limits(self) -> dict:
        return {}

    def set_torque_compensation(self, value: int) -> None:
        if not 0 <= value <= 250:
            raise ValueError(f"torque compensation must be 0..250, got {value}")
        logger.debug("terminal drive: torque compensation %d ignored (set it on the drive)", value)


def build(modbus_cfg, inverter_cfg,
          on_read_error: Callable[[], None] | None = None,
          on_write_error: Callable[[], None] | None = None) -> TerminalDrive:
    raw = dict(getattr(inverter_cfg, "terminal", None) or {})
    if modbus_cfg.backend == "mock":
        raw["i2c_backend"] = "mock"
    unknown = set(raw) - set(TerminalSettings.__dataclass_fields__)
    if unknown:
        raise ValueError(f"inverter.terminal: unknown keys {sorted(unknown)}")
    settings = TerminalSettings(**raw)
    bus = open_bus(settings.i2c_backend)
    adc = Ads1115(bus) if (settings.hz_monitor_channel is not None
                           or settings.current_monitor_channel is not None
                           or settings.i2c_backend == "mock") else None
    return TerminalDrive(Tca9555(bus), Mcp4725(bus), adc, settings,
                         model=getattr(inverter_cfg, "model", "generic"))
