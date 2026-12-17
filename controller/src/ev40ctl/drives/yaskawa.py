"""Yaskawa adapter (GA700, GA500, L1000H -- MEMOBUS/Modbus RTU).

The Modbus transport and run/frequency registers live in modbus/yaskawa.py,
the hydro.defaults list in control/drive_init.py, the motor/T1 registers in
control/motor_init.py, the label->address table in control/yaskawa_params.py
and the C4-01 address in control/compensation.py. This module gathers them
behind the brand-independent Drive interface and adds what only makes sense
per brand:

ENTER (confirmed on the real GA700, 2026-11-23): with H5-11 = 0 (factory
default) parameters written over Modbus are held pending and only take
effect after an ENTER command -- 0x0910 applies them in RAM, 0x0900 also
stores them in EEPROM. The controller never sent one before, so its
startup defaults were written but never applied. Both registers are
write-only (the drive rejects reads), so they skip read-back verification.
"""
from __future__ import annotations

import logging
from typing import Callable

from ev40ctl.control import drive_init, motor_init, yaskawa_params
from ev40ctl.control.compensation import C4_01_REGISTER
from ev40ctl.modbus.yaskawa import YaskawaInverter, make_inverter
from ev40ctl.param_limits import Limit

logger = logging.getLogger("ev40ctl.drives.yaskawa")

BRAND = "yaskawa"

ENTER_SAVE = 0x0900  # apply + store in EEPROM
ENTER_RAM = 0x0910   # apply in RAM only (lost at power-off)
ENTER_REGISTERS = frozenset({ENTER_SAVE, ENTER_RAM})

MONITOR_OUTPUT_FREQUENCY = 0x0024
MONITOR_OUTPUT_CURRENT = 0x0026

# C4-01 (torque compensation gain) range per the Yaskawa manual, as already
# enforced by main.py before it wrote the register directly.
C4_01_MIN = 0
C4_01_MAX = 250

# Motor-current parameter resolution (E2-01/E2-03/T1-04) depends on drive
# size: 0.01 A for small units, 0.1 A for larger ones (the 18.5 kW GA700 here
# reads 470 for 47 A). Only these two exist, so anything else is a typo.
CURRENT_UNITS_A = (0.01, 0.1)

# E1-01 input voltage setting range per voltage class (GA700 manual).
VOLTAGE_RANGE_V = {200: (155, 255), 400: (310, 510)}
# E2-04 motor poles: even numbers 2..48. E2-05 line-to-line resistance 0..65 ohm.
POLE_RANGE = (2, 48)
RESISTANCE_MAX_OHM = 65.0


class YaskawaDrive:
    brand = BRAND

    def __init__(self, inverter: YaskawaInverter, model: str = "ga700",
                 current_unit_a: float = motor_init.DEFAULT_CURRENT_UNIT_A,
                 voltage_class: int = 400, rated_current_a: float | None = None) -> None:
        if not any(abs(current_unit_a - u) < 1e-9 for u in CURRENT_UNITS_A):
            raise ValueError(f"current_unit_a must be one of {CURRENT_UNITS_A}, got {current_unit_a}")
        if voltage_class not in VOLTAGE_RANGE_V:
            raise ValueError(f"voltage_class must be one of {tuple(VOLTAGE_RANGE_V)}, got {voltage_class}")
        if rated_current_a is not None and rated_current_a <= 0:
            raise ValueError(f"rated_current_a must be positive, got {rated_current_a}")
        self._inverter = inverter
        self.model = model
        self.current_unit_a = current_unit_a
        self.voltage_class = voltage_class
        self.rated_current_a = rated_current_a

    @property
    def last_hz(self) -> float:
        return self._inverter.last_hz

    # --- run control -------------------------------------------------------
    def set_running(self, running: bool) -> None:
        self._inverter.set_running(running)

    def set_frequency_hz(self, hz: float) -> None:
        self._inverter.set_frequency_hz(hz)

    # --- monitoring ----------------------------------------------------------
    def read_monitor(self) -> dict:
        """Actual output frequency and motor current (MEMOBUS monitor
        registers 0x0024 / 0x0026). Output frequency follows o1-03 = 0
        (0.01 Hz, set by the startup defaults); output current uses the same
        size-dependent resolution as E2-01 -- confirmed on the GA700 here:
        0x0026 read 294 while the ride drew ~29.4 A."""
        raw_hz = self._inverter.read_register_quiet(MONITOR_OUTPUT_FREQUENCY)
        raw_a = self._inverter.read_register_quiet(MONITOR_OUTPUT_CURRENT)
        return {"output_hz": round(raw_hz / 100.0, 2),
                "current_a": round(raw_a * self.current_unit_a, 2)}

    # --- raw parameter access ----------------------------------------------
    def resolve_param(self, label: str | None, address: str | None) -> int:
        return yaskawa_params.resolve(label, address)

    def read_register(self, address: int) -> int:
        return self._inverter.read_register(address)

    def write_register(self, address: int, value: int) -> None:
        if address in ENTER_REGISTERS:
            if value != 0:
                # Only 0 is a defined ENTER value; refuse anything else
                # rather than send an undocumented command (e.g. a typo on
                # the Advanced Parameters page).
                raise ValueError(f"ENTER register 0x{address:04x} only accepts 0, got {value}")
            self._inverter.write_command(address, value)
        else:
            self._inverter.write_register(address, value)

    def commit_params(self, persist: bool) -> None:
        register = ENTER_SAVE if persist else ENTER_RAM
        self._inverter.write_command(register, 0)
        logger.info("yaskawa: ENTER 0x%04x (%s)", register, "save to EEPROM" if persist else "apply in RAM")

    def write_parameter(self, address: int, value: int) -> None:
        """Manual write from the Advanced Parameters page: write, verify,
        then ENTER + save so the change survives a power cycle. Writing an
        ENTER register directly just sends that command."""
        self.write_register(address, value)
        if address not in ENTER_REGISTERS:
            self.commit_params(persist=True)

    # --- commissioning -----------------------------------------------------
    def apply_defaults(self, abort=None) -> None:
        # Re-applied on every boot, so RAM is enough -- no EEPROM wear.
        # abort: see drive_init.apply_defaults; no ENTER for a partial set.
        drive_init.apply_defaults(self._inverter, abort=abort)
        self.commit_params(persist=False)

    def apply_motor_parameters(self, motor_cfg: dict) -> None:
        motor_init.apply_motor_parameters(self._inverter, motor_cfg,
                                          current_unit_a=self.current_unit_a)
        self.commit_params(persist=True)

    def apply_autotuning_data(self, motor_cfg: dict) -> None:
        motor_init.apply_autotuning_data(self._inverter, motor_cfg,
                                         current_unit_a=self.current_unit_a)
        self.commit_params(persist=True)

    def param_limits(self) -> dict:
        """Setting ranges this drive imposes (overrides param_limits.GENERIC_LIMITS).
        E2-01 accepts 10-200 % of the drive's rated current; that rating
        depends on the exact model/size (CIPR code), so it is only enforced
        once `inverter.rated_current_a` is set in controller.yaml."""
        v_lo, v_hi = VOLTAGE_RANGE_V[self.voltage_class]
        motor = {
            "voltage": Limit(v_lo, v_hi, 1),
            "pole_count": Limit(POLE_RANGE[0], POLE_RANGE[1], 2),
            "resistance_ohm": Limit(0, RESISTANCE_MAX_OHM, 0.001, nullable=True),
        }
        if self.rated_current_a:
            motor["current_a"] = Limit(round(0.1 * self.rated_current_a, 1),
                                       round(2.0 * self.rated_current_a, 1), 0.1)
        return {
            "motor": motor,
            # Base torque gain goes straight into C4-01.
            "loss": {"torque_gain_offset": Limit(C4_01_MIN, C4_01_MAX, 1)},
        }

    # --- live tuning -------------------------------------------------------
    def set_torque_compensation(self, value: int) -> None:
        if not C4_01_MIN <= value <= C4_01_MAX:
            raise ValueError(f"C4-01 must be {C4_01_MIN}..{C4_01_MAX}, got {value}")
        self._inverter.write_register(C4_01_REGISTER, value)
        # Changes on every ride: apply in RAM, never wear the EEPROM. This
        # runs mid-ride, so a failed ENTER is logged and counted (by the
        # inverter's on_write_error) but must not abort the speed command.
        try:
            self.commit_params(persist=False)
        except Exception as e:  # noqa: BLE001
            logger.warning("yaskawa: ENTER after C4-01 failed, value stays pending: %s", e)


def build(modbus_cfg, inverter_cfg,
          on_read_error: Callable[[], None] | None = None,
          on_write_error: Callable[[], None] | None = None) -> YaskawaDrive:
    inverter = make_inverter(modbus_cfg, inverter_cfg,
                             on_read_error=on_read_error, on_write_error=on_write_error)
    return YaskawaDrive(
        inverter,
        model=getattr(inverter_cfg, "model", "ga700"),
        current_unit_a=getattr(inverter_cfg, "current_unit_a", motor_init.DEFAULT_CURRENT_UNIT_A),
        voltage_class=getattr(inverter_cfg, "voltage_class", 400),
        rated_current_a=getattr(inverter_cfg, "rated_current_a", None),
    )
