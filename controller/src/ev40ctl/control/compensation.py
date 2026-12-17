"""Pressure/temperature-based torque compensation.

Confirmed from disassembly (see ../../../REVERSE_ENGINEERING_NOTES.md for
the full traced call chain -- now closed end to end):

    main() lambda -> Tracker::getCompensation -> LossEstimator::getLoss
      -> Tracker::setTorqueCompensation (rescales) -> YaskawaDataManager::
      setTorqueCompensation -> Yaskawa parameter C4-01 ("Torque Compensation
      Gain", documented range 0.00-2.50, stored as an int in 0.01 units
      i.e. register range 0-250)

    P      = pressure_bar + temperature_c          (summed, confirmed twice in the binary)
    V      = viscosity_cst(temperature_c, oil.A, oil.B)   (viscosity.py, ASTM D341 Walther)
    loss   = (factor * P + offset) * V**vpower + slip_factor * P
    scaled = loss * torque_factor + torque_offset   (hydro::TorqueParameters,
             a LinearConversion loaded from the separate "torque = <factor> <offset>"
             config line -- NOT part of LossParameters)
    register_value = int(scaled)

With your real values (loss.* from "loss = 0 -0.5 170 0", torque factor/
offset from "torque = 0 100"): torque_factor=0, so `scaled` is always
exactly 100 regardless of `loss` -- meaning your real machine has this
feature's pressure/temperature dependence switched off and just commands
the Yaskawa factory-default gain (100/100 = 1.00) at all times. Every
number cross-checks: the register, its documented range, and this result
all agree, which is why this version is trusted more than the earlier one.

HARDWARE WRITE (opt-in): the real Modbus address for C4-01 is known --
traced InverterDataManager::translate() and hydro::loadTranslation()'s
group-base-address table: C4 group starts at 0x0215, and "C4-01" =
base + param# - 1 = 0x0215. See C4_01_REGISTER below.
main.py writes `compute()`'s result to that register via
YaskawaInverter.write_register(), but ONLY when
`loss.write_to_hardware: true` is set in controller.yaml (default: false)
-- this is a real drive parameter and should be enabled deliberately,
after you've reviewed what `compute()` returns for your own loss.*/torque
config, not as a side effect of upgrading this software. When disabled,
main.py still computes and logs the value every speed change so you can
watch it before flipping the switch.
"""
from __future__ import annotations

import logging

from ev40ctl.control.viscosity import viscosity_cst

logger = logging.getLogger("ev40ctl.compensation")

# Confirmed via disassembly (InverterDataManager::translate + hydro::loadTranslation):
# Yaskawa MEMOBUS group base addresses, C4-01 = C4_GROUP_BASE + 1 - 1.
C4_01_REGISTER = 0x0215


class LossCompensator:
    def __init__(self, offset: float = 0.0, factor: float = 0.0, slip_factor: float = 0.0,
                 vpower: float = 0.0, oil_a: float = 9.36378, oil_b: float = 3.66229,
                 torque_factor: float = 0.0, torque_offset: float = 100.0) -> None:
        self.offset = offset
        self.factor = factor
        self.slip_factor = slip_factor
        self.vpower = vpower
        self.oil_a = oil_a
        self.oil_b = oil_b
        self.torque_factor = torque_factor
        self.torque_offset = torque_offset

    def loss(self, pressure_bar: float, temperature_c: float) -> float:
        """LossEstimator::getLoss port -- the pre-rescale value."""
        p = pressure_bar + temperature_c
        v = viscosity_cst(temperature_c, self.oil_a, self.oil_b)
        try:
            return (self.factor * p + self.offset) * (v ** self.vpower) + self.slip_factor * p
        except (ValueError, OverflowError, ZeroDivisionError):
            logger.warning("loss computation failed (p=%.2f v=%.2f) -- defaulting to 0", p, v)
            return 0.0

    def compute(self, pressure_bar: float, temperature_c: float) -> int:
        """Full chain: raw loss -> TorqueParameters linear rescale -> int.
        This is the value pro-hydro would write to Yaskawa parameter C4-01
        (Torque Compensation Gain, valid range 0-250). Not written to any
        hardware register by this module -- see module docstring."""
        raw = self.loss(pressure_bar, temperature_c)
        scaled = raw * self.torque_factor + self.torque_offset
        value = int(scaled)
        if not (0 <= value <= 250):
            logger.warning("computed C4-01 value %d is outside the drive's documented "
                            "0-250 range -- do not write this to real hardware as-is", value)
        return value

    @staticmethod
    def from_config(loss_cfg: dict, oil_cfg: dict | None = None) -> "LossCompensator":
        oil_cfg = oil_cfg or {}
        return LossCompensator(
            offset=loss_cfg.get("zero", 0.0),
            factor=loss_cfg.get("loss_estimator_factor", 0.0),
            slip_factor=loss_cfg.get("slip_factor", 0.0),
            vpower=loss_cfg.get("vpower", 0.0),
            oil_a=oil_cfg.get("viscosity_a", 9.36378),
            oil_b=oil_cfg.get("viscosity_b", 3.66229),
            torque_factor=loss_cfg.get("torque_gain_factor", 0.0),
            torque_offset=loss_cfg.get("torque_gain_offset", 100.0),
        )
