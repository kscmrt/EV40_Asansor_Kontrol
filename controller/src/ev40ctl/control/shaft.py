"""Shaft learning and distance-based slowdown (needs the shaft encoder).

What the lift controller (e.g. Arkel ARL-300) gives us per normal ride:
B (high request) drops at the slowdown point, a fixed distance before the
floor; A (low request) drops at the stop point. The distance between them
is set by the shaft switches/magnets, so it is the same ride after ride
for a given floor and direction -- but with a fixed deceleration TIME the
car reaches low speed at a different point every ride (load, oil
temperature), and the creep at low speed to the stop point varies.

Measured per ride (both directions):
  slowdown_mm   B drop -> A drop travel  (physical, repeatable)
  creep_mm      travel at or below ~low speed before A drops
  overrun_mm    travel after A drops (stop accuracy, measured 2 s later)

Distance-based slowdown (up direction only -- down is valve-driven, the
pump drive has no say in its speed):
  hold_mm = L - margin - creep_target - decel_mm
  L        = the SHORTEST slowdown distance of the last `window` rides
  decel_mm = (v_high + v_low) / 2 * dec_time  (S-curve and linear ramps
             have the same average speed)
When B drops, the car keeps high speed for hold_mm, then ramps down as
usual. Using the shortest learned L keeps the error on the safe side: a
floor with a longer slowdown distance just creeps longer than the target.

Safety: the lift controller's stop (A drop) always ends the ride, hold or
not. The hold is abandoned (normal deceleration starts at once) when the
encoder stops sending pulses, and it never lasts longer than 1.5x the time
the hold distance should take. Off unless `distance_slowdown: true`.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path

logger = logging.getLogger("ev40ctl.shaft")

DEFAULTS = {
    "distance_slowdown": False,
    "creep_target_mm": 60.0,
    "safety_margin_mm": 30.0,
    "min_rides": 5,
    "window": 10,
}

# Plausible slowdown distances; anything else is a missing pulse train or
# a ride that was not a normal high->low->stop sequence.
MIN_SLOWDOWN_MM = 50.0
MAX_SLOWDOWN_MM = 5000.0
# A pulse gap longer than this during a hold means the encoder is lost.
STALE_PULSE_S = 0.25
# Speed at or below low_speed * CREEP_FACTOR counts as creeping.
CREEP_FACTOR = 1.3
MAX_STORED_RIDES = 50


class ShaftLearner:
    def __init__(self, cfg: dict, path: str | Path | None = None,
                 clock=time.monotonic) -> None:
        self._cfg = cfg            # live config section (edited from the UI)
        self._path = Path(path) if path else None
        self._clock = clock
        self._lock = threading.Lock()
        self._active: dict[str, dict] = {}
        self.rides: dict[str, list[dict]] = {"up": [], "down": []}
        self._load()

    def setting(self, key: str):
        return self._cfg.get(key, DEFAULTS[key])

    # ---- ride lifecycle (called from main.py) ----

    def start(self, direction: str, pulses: int) -> None:
        with self._lock:
            self._active[direction] = {"start": pulses, "slowdown": None,
                                       "slowdown_t": None, "creep_start": None,
                                       "v_high": 0.0, "hold_mm": None}

    def slowdown(self, direction: str, pulses: int, speed_mps: float) -> None:
        """B dropped while A is still on: the slowdown point."""
        with self._lock:
            ride = self._active.get(direction)
            if ride is None or ride["slowdown"] is not None:
                return
            ride["slowdown"] = pulses
            ride["slowdown_t"] = self._clock()
            ride["v_high"] = speed_mps

    def sample(self, direction: str, pulses: int, speed_mps: float, low_speed_mps: float) -> None:
        """Called periodically during a ride: notes where creeping began."""
        with self._lock:
            ride = self._active.get(direction)
            if (ride is None or ride["slowdown"] is None or ride["creep_start"] is not None
                    or low_speed_mps <= 0):
                return
            if 0 < speed_mps <= low_speed_mps * CREEP_FACTOR:
                ride["creep_start"] = pulses

    def note_hold(self, direction: str, hold_mm: float) -> None:
        with self._lock:
            if direction in self._active:
                self._active[direction]["hold_mm"] = hold_mm

    def stop(self, direction: str, pulses: int, mm_per_pulse: float) -> dict | None:
        """A dropped (ride over). Returns the recorded ride, or None when it
        had no usable slowdown (re-levelling, inspection, encoder silent)."""
        with self._lock:
            ride = self._active.pop(direction, None)
        if ride is None or ride["slowdown"] is None:
            return None
        slowdown_mm = (pulses - ride["slowdown"]) * mm_per_pulse
        if not MIN_SLOWDOWN_MM <= slowdown_mm <= MAX_SLOWDOWN_MM:
            logger.info("%s: slowdown distance %.0f mm implausible, not learned",
                        direction, slowdown_mm)
            return None
        creep_mm = ((pulses - ride["creep_start"]) * mm_per_pulse
                    if ride["creep_start"] is not None else None)
        record = {
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "slowdown_mm": round(slowdown_mm, 1),
            "slowdown_s": round(self._clock() - ride["slowdown_t"], 2),
            "creep_mm": None if creep_mm is None else round(creep_mm, 1),
            "v_high_mps": round(ride["v_high"], 3),
            "hold_mm": None if ride["hold_mm"] is None else round(ride["hold_mm"], 1),
            "travel_mm": round((pulses - ride["start"]) * mm_per_pulse, 1),
            "overrun_mm": None,
        }
        with self._lock:
            rides = self.rides.setdefault(direction, [])
            rides.append(record)
            del rides[:-MAX_STORED_RIDES]
        logger.info("%s: shaft ride -- slowdown %.0f mm, creep %s mm, hold %s mm",
                    direction, slowdown_mm, record["creep_mm"], record["hold_mm"])
        self._save()
        return record

    def note_overrun(self, record: dict, overrun_mm: float) -> None:
        with self._lock:
            record["overrun_mm"] = round(overrun_mm, 1)
        self._save()

    # ---- learned values ----

    def learned_slowdown_mm(self, direction: str) -> float | None:
        """Shortest slowdown distance of the last `window` rides, once at
        least `min_rides` were recorded."""
        with self._lock:
            recent = self.rides.get(direction, [])[-int(self.setting("window")):]
            values = [r["slowdown_mm"] for r in recent]
        if len(values) < int(self.setting("min_rides")):
            return None
        return min(values)

    def hold_mm(self, direction: str, v_high_mps: float, v_low_mps: float,
                dec_time_s: float) -> float | None:
        """How far to keep high speed after B drops, or None for the normal
        (time-based) deceleration."""
        if direction != "up" or not self.setting("distance_slowdown"):
            return None
        length = self.learned_slowdown_mm(direction)
        if length is None or v_high_mps <= v_low_mps:
            return None
        decel_mm = (v_high_mps + v_low_mps) / 2.0 * max(0.0, dec_time_s) * 1000.0
        hold = (length - float(self.setting("safety_margin_mm"))
                - float(self.setting("creep_target_mm")) - decel_mm)
        return hold if hold > 1.0 else None

    def reset(self) -> None:
        with self._lock:
            self.rides = {"up": [], "down": []}
        self._save()

    def snapshot(self) -> dict:
        out = {"settings": {k: self.setting(k) for k in DEFAULTS}, "directions": {}}
        for direction in ("up", "down"):
            with self._lock:
                rides = list(self.rides.get(direction, []))
            out["directions"][direction] = {
                "learned_slowdown_mm": self.learned_slowdown_mm(direction),
                "ride_count": len(rides),
                "rides": rides[-int(self.setting("window")):],
            }
        return out

    # ---- persistence ----

    def _load(self) -> None:
        if not self._path or not self._path.exists():
            return
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            self.rides = {d: list(data.get(d, [])) for d in ("up", "down")}
        except (OSError, ValueError):
            logger.exception("shaft: could not read %s, starting empty", self._path)

    def _save(self) -> None:
        if not self._path:
            return
        with self._lock:
            data = json.dumps(self.rides, ensure_ascii=False, indent=1)
        try:
            tmp = self._path.with_suffix(".tmp")
            tmp.write_text(data, encoding="utf-8")
            tmp.replace(self._path)
        except OSError:
            logger.exception("shaft: could not write %s", self._path)


def wait_for_hold(distance_mm, hold_mm: float, v_high_mps: float, pulse_age_s,
                  still_valid, on_done, clock=time.monotonic, poll_s: float = 0.01) -> None:
    """Keep high speed until the car has travelled hold_mm since the
    slowdown point, then call on_done() once (from a timer thread).

    distance_mm(): travel since the slowdown point.
    pulse_age_s(): seconds since the last encoder pulse (None = never).
    still_valid(): False once the ride ended or a newer transition came --
    then nothing is called (the stop/new transition handles the drive).
    """
    max_s = 1.5 * hold_mm / 1000.0 / max(v_high_mps, 0.01) + 0.2
    started = clock()

    def check() -> None:
        if not still_valid():
            return
        travelled = distance_mm()
        age = pulse_age_s()
        reason = None
        if travelled >= hold_mm:
            reason = "hold distance reached"
        elif age is None or age > STALE_PULSE_S:
            reason = "encoder silent"
        elif clock() - started > max_s:
            reason = "hold time limit"
        if reason:
            logger.info("distance slowdown: %s (%.0f / %.0f mm) -- decelerating",
                        reason, travelled, hold_mm)
            on_done()
            return
        t = threading.Timer(poll_s, check)
        t.daemon = True
        t.start()

    check()
