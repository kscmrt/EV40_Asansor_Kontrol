"""Frequency ceiling in front of any drive adapter.

Every frequency command (ramps, levelling recovery, manual paths) goes
through set_frequency_hz, so the ceiling sits here once instead of in each
caller. The limit is the drive's own maximum output frequency (Yaskawa
E1-04): above it the GA700 rejects the write (site test 2026-12-11,
`modbus write failed ... addr=0x2` at 64.6 Hz with E1-04 = 50 Hz), and an
unbounded value from a bad setting or the levelling recovery must never
reach the drive. Negative values are clamped to 0.

Everything else is delegated to the wrapped drive unchanged.
"""
from __future__ import annotations

import logging
from typing import Callable

logger = logging.getLogger("ev40ctl.drives.limit")


def max_frequency_hz(cfg) -> float:
    """limits.max_frequency_hz (= drive E1-04), else the motor's rated
    frequency, else 50 Hz."""
    for value in (cfg.limits.get("max_frequency_hz"), cfg.motor.get("frequency")):
        try:
            hz = float(value)
        except (TypeError, ValueError):
            continue
        if hz > 0:
            return hz
    return 50.0


class FrequencyLimitedDrive:
    def __init__(self, drive, limit_hz: Callable[[], float]) -> None:
        object.__setattr__(self, "_drive", drive)
        object.__setattr__(self, "_limit_hz", limit_hz)
        object.__setattr__(self, "_warned_at", None)

    def set_frequency_hz(self, hz: float) -> None:
        limit = self._limit_hz()
        clamped = min(max(float(hz), 0.0), limit)
        if clamped != hz and self._warned_at != round(hz, 1):
            object.__setattr__(self, "_warned_at", round(hz, 1))
            logger.warning("frequency %.2f Hz limited to %.2f Hz (max %.1f Hz)", hz, clamped, limit)
        self._drive.set_frequency_hz(clamped)

    def __getattr__(self, name):
        return getattr(self._drive, name)

    def __setattr__(self, name, value) -> None:
        setattr(self._drive, name, value)
