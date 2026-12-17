"""Writes motor nameplate data to the Yaskawa drive's V/f and motor
parameter groups (E1/E2), so the drive is actually tuned for the motor
physically connected to it.

CONFIRMED from disassembly (see REVERSE_ENGINEERING_NOTES.md): pro-hydro's
own `hydro::setMotor(DataManager&, const Motor&)` (2616 bytes) writes the
Motor struct to 19 separate Yaskawa parameters -- E1-01/04/05/06/07/08/09/
10/13 (V/f curve) and E2-01/02/03/04/05/06/07/08/10 (motor 1 parameters),
plus C3-01 (slip compensation gain). This was previously entirely missing
from ev40ctl: `motor.*` config existed and was editable from the web UI,
but was never actually written to the drive.

Deliberately NOT ported 1:1. We only write the subset that maps directly
and safely from plain nameplate data you can read off the motor's own
label -- voltage, frequency, rated current, no-load current, resistance,
pole count:

    E1-01  input AC supply voltage       (1V)
    E1-04  max output frequency          (0.1Hz) -- set to motor.frequency,
           not higher: this also acts as a safety ceiling, since it makes
           the drive refuse/clamp any frequency reference ev40ctl might
           compute above the motor's rated frequency (relevant right now --
           our installation.speed_to_hz() calibration is NOT yet verified
           against a real measured car speed and has produced unrealistic
           Hz values in testing; see controller.yaml's own caveat on
           speeds.high)
    E1-06  base frequency                (0.1Hz)
    E1-13  base voltage                  (0.1V)
    E2-01  motor rated current           (0.01A or 0.1A, drive-size dependent)
    E2-03  motor no-load current         (same unit as E2-01)

UNITS CONFIRMED on the real GA700 (2026-11-23): E1-04/E1-06 read back 600/500
for 60/50 Hz, so frequency parameters are 0.1 Hz (they were written as
0.01 Hz before -- 50 Hz would have set E1-04, the frequency ceiling, to
500 Hz). E2-01 read back 470 for the 47 A nameplate, so that drive size
uses 0.1 A; smaller sizes use 0.01 A, hence `current_unit_a` (set from
controller.yaml's inverter.current_unit_a). The frequency REFERENCE
register (0x0002) is a different thing and stays 0.01 Hz (o1-03 = 0).
    E2-04  number of motor poles         (1 pole)
    E2-05  motor line-to-line resistance (0.001 ohm)

Deliberately SKIPPED (not derivable from nameplate data alone, and a wrong
guess here risks real mistuning): E1-05/07/08/09/10 (the V/f curve's mid/
min points -- these describe the curve SHAPE, not just two endpoints) and
E2-02/06/07/08/10 (rated slip, leak inductance, iron saturation
coefficients, mechanical loss -- motor-construction-specific, normally
obtained by running the Yaskawa drive's own Auto-Tuning procedure, not by
manual entry). C3-01 (slip compensation gain) is also skipped -- we have
no source value for it; the drive's own factory default is reasonable
until you have a reason to change it.

If you need vector-control-grade precision (rather than this V/f-level
tuning), run the drive's own Auto-Tuning (T1 group) after confirming
these basics are correct -- that measures the skipped parameters directly
from the real motor instead of guessing them. See
`apply_autotuning_data()` below for the safely-automatable part of that.
"""
from __future__ import annotations

import logging

logger = logging.getLogger("ev40ctl.motor_init")

# Confirmed Yaskawa group base addresses (see REVERSE_ENGINEERING_NOTES.md):
# E1=0x300, E2=0x30e.
E1_01_INPUT_VOLTAGE = 0x300
E1_04_MAX_FREQUENCY = 0x303
E1_06_BASE_FREQUENCY = 0x305
E1_13_BASE_VOLTAGE = 0x30c
E2_01_RATED_CURRENT = 0x30e
E2_03_NOLOAD_CURRENT = 0x310
E2_04_POLE_COUNT = 0x311
E2_05_RESISTANCE_OHM = 0x312

# CONFIRMED (Yaskawa L1000H Quick Start Guide, "Induction Motor Auto-Tuning"
# parameter table + T1 base address 0x701 from our own disassembly-derived
# 22-entry group table): T1-03/04/05/06/07 are the nameplate fields the
# Auto-Tuning menu asks for (rated voltage/current/base frequency/pole
# count/base speed). T1-02 (rated power) is also asked for but its raw
# Modbus scale isn't stated anywhere we've read and we won't guess it --
# left for manual entry at the keypad. T1-01 (tuning *mode* -- Rotational
# vs Stationary) and the actual tuning START are deliberately NOT written
# here either: the documented procedure has you press the physical RUN
# key on the drive's own keypad after confirming these values ("Tuning
# Ready?" prompt) -- there's no confirmed Modbus equivalent for that step,
# and guessing one risks energizing/rotating the motor unexpectedly.
T1_03_RATED_VOLTAGE = 0x703
T1_04_RATED_CURRENT = 0x704
T1_05_BASE_FREQUENCY = 0x705
T1_06_POLE_COUNT = 0x706
T1_07_BASE_SPEED_RPM = 0x707

# Frequency PARAMETERS (E1-04/E1-06/T1-05) are 0.1 Hz -- see module docstring.
FREQUENCY_PARAM_UNIT_HZ = 0.1
# Legacy default; large GA700/GA500 sizes (e.g. the 18.5 kW unit in this
# installation) use 0.1 A -- pass current_unit_a explicitly.
DEFAULT_CURRENT_UNIT_A = 0.01


def _scaled(value: float, unit: float) -> int:
    return int(round(value / unit))


def apply_motor_parameters(inverter, motor_cfg: dict,
                           current_unit_a: float = DEFAULT_CURRENT_UNIT_A) -> None:
    voltage = motor_cfg.get("voltage")
    frequency = motor_cfg.get("frequency")
    current_a = motor_cfg.get("current_a")
    noload_current_a = motor_cfg.get("noload_current_a")
    resistance_ohm = motor_cfg.get("resistance_ohm")
    pole_count = motor_cfg.get("pole_count")

    writes: list[tuple[int, int, str]] = []
    if voltage is not None:
        writes.append((E1_01_INPUT_VOLTAGE, int(round(voltage)), "E1-01 input voltage"))
        writes.append((E1_13_BASE_VOLTAGE, int(round(voltage * 10)), "E1-13 base voltage"))
    if frequency is not None:
        raw_hz = _scaled(frequency, FREQUENCY_PARAM_UNIT_HZ)
        writes.append((E1_04_MAX_FREQUENCY, raw_hz, "E1-04 max frequency"))
        writes.append((E1_06_BASE_FREQUENCY, raw_hz, "E1-06 base frequency"))
    if current_a is not None:
        writes.append((E2_01_RATED_CURRENT, _scaled(current_a, current_unit_a), "E2-01 rated current"))
    if noload_current_a is not None:
        writes.append((E2_03_NOLOAD_CURRENT, _scaled(noload_current_a, current_unit_a),
                       "E2-03 no-load current"))
    if resistance_ohm is not None:
        writes.append((E2_05_RESISTANCE_OHM, int(round(resistance_ohm * 1000)), "E2-05 line-to-line resistance"))
    if pole_count is not None:
        writes.append((E2_04_POLE_COUNT, int(pole_count), "E2-04 number of poles"))

    for address, raw, label in writes:
        inverter.write_register(address, raw)
        logger.info("motor init: %s (reg 0x%04x) <- %d", label, address, raw)
    logger.info("motor init: wrote %d Yaskawa registers from motor config", len(writes))


def apply_autotuning_data(inverter, motor_cfg: dict,
                          current_unit_a: float = DEFAULT_CURRENT_UNIT_A) -> None:
    """Pre-fills the drive's Auto-Tuning (T1) nameplate fields from the
    same motor.* config the Motor tab already collects, so you don't have
    to re-key voltage/current/frequency/poles/speed on the drive's own
    tiny keypad. See the module docstring and T1_0x constants above for
    exactly what is and isn't written, and why. After calling this:
      1. On the drive's own keypad, enter the Auto-Tuning menu.
      2. Select T1-01 (tuning mode -- 0=Rotational [recommended, ropes
         must be removed], 1/2/4=Stationary variants if rope removal
         isn't possible).
      3. Enter T1-02 (motor rated power, kW) by hand -- not written here.
      4. Confirm T1-03/04/05/06/07 already match the nameplate (this
         function just wrote them).
      5. Press RUN on the keypad when prompted "Tuning Ready?" and wait
         for "End" -- do not touch the motor until it's shown and the
         motor has fully stopped.
    """
    voltage = motor_cfg.get("voltage")
    current_a = motor_cfg.get("current_a")
    frequency = motor_cfg.get("frequency")
    pole_count = motor_cfg.get("pole_count")
    rpm = motor_cfg.get("rpm")

    writes: list[tuple[int, int, str]] = []
    if voltage is not None:
        writes.append((T1_03_RATED_VOLTAGE, int(round(voltage * 10)), "T1-03 rated voltage"))
    if current_a is not None:
        writes.append((T1_04_RATED_CURRENT, _scaled(current_a, current_unit_a), "T1-04 rated current"))
    if frequency is not None:
        writes.append((T1_05_BASE_FREQUENCY, _scaled(frequency, FREQUENCY_PARAM_UNIT_HZ),
                       "T1-05 base frequency"))
    if pole_count is not None:
        writes.append((T1_06_POLE_COUNT, int(pole_count), "T1-06 number of poles"))
    if rpm is not None:
        writes.append((T1_07_BASE_SPEED_RPM, int(round(rpm)), "T1-07 base speed"))

    for address, raw, label in writes:
        inverter.write_register(address, raw)
        logger.info("autotuning data: %s (reg 0x%04x) <- %d", label, address, raw)
    logger.info("autotuning data: wrote %d of 5 T1 nameplate fields -- "
                "T1-01 (mode) and T1-02 (power) still need manual entry at the keypad, "
                "and tuning itself must be started with the keypad RUN key", len(writes))
