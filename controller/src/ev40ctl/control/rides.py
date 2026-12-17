"""Ride (travel) logging.

Field set matches pro-hydro's own rides.csv header exactly (found in its
.rodata and confirmed against the stock UI's rides.html/rundetails.html):

    #;Up;Type;Temp;StartPress;StartTorq;StartValue;BuildPress;BuildValue;
    DropTime;NormPress;NormTorq;LevelTime;LevelValue;MaxValue;Duration

`RideTracker::endOfRide` (the function that builds this record in
pro-hydro) itself was never instruction-traced, but the official EV40-F
User Manual's Travels-detail popup (page 27, Section 4.9) independently
CONFIRMS the semantics of most of these fields by showing them labeled,
with a real example: "Torque compensation at start (%)", "Start
frequency (Hz)", "Max. pressure during build (bar)", "Pressure drop time
(s)", "Stabilized pressure (bar)". That resolved an open question: NormPress
is NOT "pressure at end of ride" (our original, disassembly-only guess)
but "stabilized pressure" -- the pressure reading once the build-up phase
settles, which is what the rest of the ride's speed/torque compensation
is computed against. Fixed accordingly below.

Fields we still can't populate from real data (type code, per-ride max
current/torque beyond what loss-compensation already computes) stay at
0/empty rather than guessed.
"""
from __future__ import annotations

import csv
import time
from dataclasses import dataclass, asdict
from pathlib import Path

FIELDS = [
    "number", "timestamp", "direction", "type", "temperature_c",
    "start_pressure_bar", "start_torque", "start_value",
    "build_pressure_bar", "build_value", "drop_time_s",
    "norm_pressure_bar", "norm_torque", "level_time_s", "level_value",
    "max_value", "duration_s",
]


@dataclass
class Ride:
    number: int
    timestamp: float
    direction: str
    type: str                    # e.g. "UI"/"DI" sequence code -- NOT computed yet, always ""
    temperature_c: float | None
    start_pressure_bar: float
    start_torque: float = 0.0        # real: first loss/torque-compensation value (see compensation.py) computed after build-up ends
    start_value: float = 0.0         # real: commanded Hz at that same moment (i.e. start of the acceleration phase proper)
    build_pressure_bar: float = 0.0  # real: PressureTracker's peak pressure during build-up
    build_value: float = 0.0         # NOT computed yet (no confirmed distinct meaning from build_pressure_bar found)
    drop_time_s: float = 0.0         # real: PressureTracker's peak-to-stabilized duration
    norm_pressure_bar: float = 0.0   # real: pressure once build-up STABILIZES (CONFIRMED meaning, see module docstring) -- falls back to end-of-ride pressure if the ride never reached "raised"/"stabilized" (e.g. a short inspection move)
    norm_torque: float = 0.0         # real: most recent loss/torque-compensation value computed while raised/stabilized
    level_time_s: float = 0.0        # real: time spent at levelling speed (from the "low" transition to ride end)
    level_value: float = 0.0         # real: Hz commanded for levelling speed when that phase started (before any levelling-recovery increase)
    max_value: float = 0.0           # real: highest Hz commanded at any point during the ride
    duration_s: float = 0.0          # real: total time the direction was active


class RideLog:
    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            with self._path.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(FIELDS)

    def _next_number(self) -> int:
        rides = self.read_all()
        return (rides[-1].number + 1) if rides else 1

    def record(self, direction: str, duration_s: float, start_pressure_bar: float,
               end_pressure_bar: float, temperature_c: float | None,
               start_torque: float = 0.0, start_value: float = 0.0,
               build_pressure_bar: float = 0.0, drop_time_s: float = 0.0,
               norm_pressure_bar: float | None = None, norm_torque: float = 0.0,
               level_time_s: float = 0.0, level_value: float = 0.0,
               max_value: float = 0.0) -> Ride:
        ride = Ride(
            number=self._next_number(),
            timestamp=time.time(),
            direction=direction,
            type="",
            temperature_c=temperature_c,
            start_pressure_bar=start_pressure_bar,
            start_torque=start_torque,
            start_value=start_value,
            build_pressure_bar=build_pressure_bar,
            drop_time_s=drop_time_s,
            # Falls back to end-of-ride pressure when the ride never reached
            # "raised"/"stabilized" (see Ride.norm_pressure_bar docstring).
            norm_pressure_bar=norm_pressure_bar if norm_pressure_bar else end_pressure_bar,
            norm_torque=norm_torque,
            level_time_s=level_time_s,
            level_value=level_value,
            max_value=max_value,
            duration_s=duration_s,
        )
        with self._path.open("a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(asdict(ride).values())
        return ride

    def read_all(self) -> list[Ride]:
        if not self._path.exists():
            return []
        out = []
        with self._path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                out.append(Ride(
                    number=int(row["number"]),
                    timestamp=float(row["timestamp"]),
                    direction=row["direction"],
                    type=row.get("type", ""),
                    temperature_c=float(row["temperature_c"]) if row.get("temperature_c") else None,
                    start_pressure_bar=float(row.get("start_pressure_bar") or 0),
                    start_torque=float(row.get("start_torque") or 0),
                    start_value=float(row.get("start_value") or 0),
                    build_pressure_bar=float(row.get("build_pressure_bar") or 0),
                    build_value=float(row.get("build_value") or 0),
                    drop_time_s=float(row.get("drop_time_s") or 0),
                    norm_pressure_bar=float(row.get("norm_pressure_bar") or 0),
                    norm_torque=float(row.get("norm_torque") or 0),
                    level_time_s=float(row.get("level_time_s") or 0),
                    level_value=float(row.get("level_value") or 0),
                    max_value=float(row.get("max_value") or 0),
                    duration_s=float(row.get("duration_s") or 0),
                ))
        return out

    def clear(self) -> None:
        with self._path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(FIELDS)
