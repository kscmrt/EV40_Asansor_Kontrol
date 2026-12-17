"""Alarm 1 / Alarm 2 contact outputs (own equivalent of InverterIO::run()'s
periodic alarm-threshold check -- confirmed via disassembly: it reads
AlarmDefinition limits from ParameterManager, compares live pressure/
temperature against them, and sets/resets a GPIO contact, logging
"alarm 1" / "no alarm 1 (anymore)" on each transition -- matches the
rodata strings found in pro-hydro exactly).

This mirrors the stock UI's Limits page concept (alarm1/alarm2: min/max
pressure + max temperature, each an independent contact meant to feed
back to the building's elevator controller) but is a fresh implementation
against our own `limits` config shape, not a decompiled port of
InverterIO::run() itself.

NO/NC: CONFIRMED (official EV40-F User Manual Section 4.11): "NO/NC
indicates whether the switches are normally open (NO) or normally
closed (NC)." We physically output the alarm via our own Pi GPIO pins
(alarm1_pin/alarm2_pin) rather than the stock product's drive relays
(M3-M4/M5-M6 on the Yaskawa drive) -- see REVERSE_ENGINEERING_NOTES.md
for why we didn't replicate that exact routing (it would need guessed
Yaskawa H2-xx MFDO parameter values we can't confirm without the GA700
Technical Manual). The NO/NC *polarity* logic is identical either way:
with alarmN_nc=True the output pin is driven the opposite of `active`
(contact closed = no alarm = pin high when idle, matching a normally-
closed dry contact), with alarmN_nc=False (default, matches NO) the pin
follows `active` directly, as before.
"""
from __future__ import annotations

import logging
from typing import Callable

logger = logging.getLogger("ev40ctl.alarms")


class AlarmMonitor:
    def __init__(self, gpio_write: Callable[[int, bool], None],
                 alarm1_pin: int | None, alarm2_pin: int | None) -> None:
        self._write = gpio_write
        self._alarm1_pin = alarm1_pin
        self._alarm2_pin = alarm2_pin
        self._alarm1_active = False
        self._alarm2_active = False
        # Contact level of each alarm output (NO/NC applied); read by the
        # programmable outputs (control/io_functions.py, functions alarm1/2).
        self.levels = {1: False, 2: False}

    def check(self, limits_cfg: dict, pressure_bar: float, temperature_c: float | None) -> None:
        self._check_one(1, self._alarm1_pin, limits_cfg.get("alarm1_low_bar", 0),
                         limits_cfg.get("alarm1_high_bar", 999), limits_cfg.get("alarm1_max_temp_c", 999),
                         limits_cfg.get("alarm1_nc", False),
                         pressure_bar, temperature_c, is_alarm1=True)

        if limits_cfg.get("alarm2_enabled", False):
            self._check_one(2, self._alarm2_pin, limits_cfg.get("alarm2_low_bar", 0),
                             limits_cfg.get("alarm2_high_bar", 999), limits_cfg.get("alarm2_max_temp_c", 999),
                             limits_cfg.get("alarm2_nc", False),
                             pressure_bar, temperature_c, is_alarm1=False)
        else:
            self.levels[2] = False

    def _check_one(self, number: int, pin: int | None, low: float, high: float, max_temp: float, nc: bool,
                   pressure_bar: float, temperature_c: float | None, is_alarm1: bool) -> None:
        active = pressure_bar < low or pressure_bar > high or (temperature_c is not None and temperature_c > max_temp)

        was_active = self._alarm1_active if is_alarm1 else self._alarm2_active
        if is_alarm1:
            self._alarm1_active = active
        else:
            self._alarm2_active = active

        self.levels[number] = (not active) if nc else active
        if pin is not None:
            # NC: contact "closed" (pin high) means NO alarm -- the inverse
            # of the NO (default) wiring, where pin high means alarm active.
            self._write(pin, (not active) if nc else active)

        if active and not was_active:
            logger.warning("alarm %d", number)
        elif was_active and not active:
            logger.info("no alarm %d (anymore)", number)
