"""Pressure build-up tracking.

Minimal starting point: watches pressure readings during a run and flags
when it has risen or dropped past a configured threshold, which the rest of
the controller can use to decide when to end the build-up phase. This is a
much simpler, from-scratch version of the "detect raise/drop and stabilize"
behaviour you asked about earlier -- tune the thresholds to your own
installation rather than treating these numbers as authoritative.
"""
from __future__ import annotations

import logging
import time

logger = logging.getLogger("ev40ctl.tracker")


class PressureTracker:
    def __init__(self, min_raise_bar: float = 0.5, min_drop_bar: float = 0.1,
                 stabilize_s: float = 0.2) -> None:
        self.min_raise = min_raise_bar
        self.min_drop = min_drop_bar
        self.stabilize_s = stabilize_s
        self._baseline: float | None = None
        self._peak: float | None = None
        self._stable_since: float | None = None
        # CONFIRMED semantics (official EV40-F User Manual, Travels-detail
        # popup, page 27): "Max. pressure during build (bar)" and "Pressure
        # drop time (s)" are real fields the stock UI shows per ride --
        # exposed here so main.py can surface them in rides.csv instead of
        # leaving control/rides.py's build_pressure_bar/drop_time_s at 0.
        self.peak_time: float | None = None
        self.stabilized_time: float | None = None

    @property
    def peak(self) -> float | None:
        return self._peak

    def reset(self, start_pressure: float) -> None:
        self._baseline = start_pressure
        self._peak = start_pressure
        self._stable_since = None
        self.peak_time = None
        self.stabilized_time = None

    def update(self, pressure: float) -> str:
        """Call on every new pressure reading. Returns one of:
        "building", "raised", "stabilized" -- caller decides what to do."""
        if self._baseline is None:
            self.reset(pressure)
            return "building"

        if pressure > self._peak:
            self._peak = pressure
            self._stable_since = None
            self.peak_time = time.monotonic()

        raised = (self._peak - self._baseline) >= self.min_raise
        dropped = raised and (self._peak - pressure) >= self.min_drop

        if dropped:
            if self._stable_since is None:
                self._stable_since = time.monotonic()
            elif time.monotonic() - self._stable_since >= self.stabilize_s:
                logger.info("pressure stabilized: peak=%.2f now=%.2f", self._peak, pressure)
                self.stabilized_time = time.monotonic()
                return "stabilized"
            return "raised"

        if raised:
            return "raised"

        return "building"
