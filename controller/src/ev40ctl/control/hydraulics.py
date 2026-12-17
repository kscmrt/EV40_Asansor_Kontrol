"""Speed (m/s) <-> pump drive frequency (Hz) conversion for a hydraulic
elevator, from first-principles hydraulics (not reverse-engineered from any
other product -- this is standard positive-displacement-pump math):

  ram cross-section area   A  = pi * (ram_diameter_m / 2)^2        [m^2]
  required oil flow        Q  = v * A * number_of_rams / suspension_ratio
                                                                     [m^3/s]
  pump flow scales ~linearly with motor frequency for a fixed-displacement
  pump, so if `rated_flow_lpm` is the flow at `rated_frequency_hz`:

      hz = rated_frequency_hz * (Q_in_l_per_min / rated_flow_lpm)

`suspension_ratio` is the roping/multiplication ratio between ram movement
and cabin movement (1:1 direct-acting is the common case -> ratio 1).
A `conversion_factor` / `conversion_offset` pair is kept for site
calibration against measured reality (e.g. actual valve/pipe losses this
simple model does not capture) -- start at factor=1, offset=0 and tune
from measured speed vs. commanded frequency on your own installation.

`speed_to_hz`/`hz_to_speed` take an optional `pressure_correction`
multiplier (default 1.0, i.e. unchanged behaviour). This class stays
catalog-agnostic on purpose -- generic first-principles hydraulics, not
tied to any specific pump's data -- so the actual pressure-dependent
correction factor is computed by the caller (main.py, from
catalog/seim_pumps.py's pressure_correction_factor() against the live-
measured system pressure) and passed in here as a plain number.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Installation:
    ram_diameter_mm: float
    number_of_rams: int
    suspension_ratio: float
    rated_flow_lpm: float
    rated_frequency_hz: float = 50.0
    conversion_factor: float = 1.0
    conversion_offset: float = 0.0

    def ram_area_m2(self) -> float:
        d_m = self.ram_diameter_mm / 1000.0
        return math.pi * (d_m / 2.0) ** 2

    def speed_to_hz(self, speed_ms: float, pressure_correction: float = 1.0) -> float:
        area = self.ram_area_m2()
        flow_m3_s = speed_ms * area * self.number_of_rams / self.suspension_ratio
        flow_lpm = flow_m3_s * 60_000.0
        hz = self.rated_frequency_hz * (flow_lpm / self.rated_flow_lpm) * pressure_correction
        return hz * self.conversion_factor + self.conversion_offset

    def hz_to_speed(self, hz: float, pressure_correction: float = 1.0) -> float:
        hz_raw = (hz - self.conversion_offset) / self.conversion_factor / pressure_correction
        flow_lpm = self.rated_flow_lpm * (hz_raw / self.rated_frequency_hz)
        flow_m3_s = flow_lpm / 60_000.0
        area = self.ram_area_m2()
        return flow_m3_s * self.suspension_ratio / (area * self.number_of_rams)

    @staticmethod
    def from_config(cfg: dict) -> "Installation":
        return Installation(
            ram_diameter_mm=cfg["ram_diameter_mm"],
            number_of_rams=cfg["number_of_rams"],
            suspension_ratio=cfg["suspension_ratio"],
            rated_flow_lpm=cfg["rated_flow_lpm"],
            rated_frequency_hz=cfg.get("rated_frequency_hz", 50.0),
            conversion_factor=cfg.get("conversion_factor", 1.0),
            conversion_offset=cfg.get("conversion_offset", 0.0),
        )
