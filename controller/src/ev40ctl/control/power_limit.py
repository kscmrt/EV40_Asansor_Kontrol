"""Energy saving / power-grid limitation (CONFIRMED from the official
EV40-F User Manual, Sections 4.11 "Power limitation", 6.3.1 "Deceleration
time compensation" and 6.4 "Energy saving mode" -- read in full this
session, not previously available):

  "Power limitation is used when there is supply power limitation. When
  used, the EV40-F system will determine the nominal speed according to
  the available supply power from the grid [...] The system is able to
  calculate the expected power by the drive during the build-up phase and
  can decrease the speed in order to satisfy the available supply power
  condition [...] When power limitation is used, elevator speed will be
  less than the nominal speed. This would normally cause longer levelling
  time. However, travel times have been programmed so levelling times
  remain the same." (Section 4.11)

  "In case the drive runs with a slower speed than the nominal speed,
  removal of upward run signal is delayed by tx seconds in order to
  ensure the shortest possible travel time and good ride quality [...]
  tx time is calculated by the Pro-Hydro system automatically." (6.3.1)

Neither the exact power-estimation formula nor the exact tx formula is
published (both are described only qualitatively, as "the system
calculates ... automatically") -- these are NOT disassembly-confirmed
values, unlike most of the rest of this codebase. The implementation
below is our own first-principles engineering derivation, clearly
separated so it can be swapped out if real travel-log data later shows it
doesn't match the real device's behaviour closely enough.

Power estimation: standard hydraulic power formula, P[kW] = p[bar] *
Q[l/min] / 600 (1 kW = 600 bar*l/min). `pressure_bar` is read at the
start of the ride (a direct proxy for car load, exactly as the empty-car
static pressure / "load" relationship is used elsewhere in this
codebase and in the manual's own Travels menu, which logs "start
pressure" as "an indication of the load").

Deceleration time compensation derivation: our `_ramp_frequency` ramps
linearly from the current speed to the levelling speed over a FIXED
duration T (curve.dec_time_s), regardless of starting
speed. Distance covered during that ramp is the area under a linear
speed-vs-time segment: D = T * (v_start + v_level) / 2. At the factor-k
power-limited speed (v_start = k * v_nominal) this distance is shorter
than at full nominal speed by:

    deficit = D_nominal - D_limited = T * v_nominal * (1 - k) / 2

To cover that deficit before starting the (fixed-duration, same-shape)
deceleration ramp -- so the car still reaches the levelling point at
roughly the same physical location -- we hold the current (reduced) full
speed for an extra tx seconds:

    tx = deficit / (k * v_nominal) = T * (1 - k) / (2 * k)

tx -> 0 as k -> 1 (no power limiting in effect), matching the manual's
own description that this only matters "in case the drive runs with a
slower speed than the nominal speed".
"""
from __future__ import annotations

from ev40ctl.control.hydraulics import Installation


def hydraulic_power_kw(pressure_bar: float, flow_lpm: float) -> float:
    return pressure_bar * flow_lpm / 600.0


def limited_speed_ms(nominal_speed_ms: float, pressure_bar: float,
                      installation: Installation, power_limit_kw: float) -> tuple[float, float]:
    """Returns (speed_ms, factor_k) where factor_k = speed_ms / nominal_speed_ms
    (1.0 if no limiting was needed). Never returns a speed below 0."""
    if power_limit_kw is None or power_limit_kw <= 0 or nominal_speed_ms <= 0 or pressure_bar <= 0:
        return nominal_speed_ms, 1.0

    area = installation.ram_area_m2()
    flow_m3_s = nominal_speed_ms * area * installation.number_of_rams / installation.suspension_ratio
    nominal_flow_lpm = flow_m3_s * 60_000.0
    expected_power_kw = hydraulic_power_kw(pressure_bar, nominal_flow_lpm)

    if expected_power_kw <= power_limit_kw:
        return nominal_speed_ms, 1.0

    factor_k = power_limit_kw / expected_power_kw
    return nominal_speed_ms * factor_k, factor_k


def decel_compensation_s(factor_k: float, dec_ramp_duration_s: float) -> float:
    """tx: extra seconds to hold full (power-limited) speed before starting
    the deceleration ramp, so the car still covers the expected deceleration
    distance despite running slower than nominal. 0 when factor_k >= 1
    (no power limiting was in effect for this ride) or no ramp is configured."""
    if factor_k is None or factor_k >= 1.0 or factor_k <= 0.0 or dec_ramp_duration_s <= 0:
        return 0.0
    return dec_ramp_duration_s * (1.0 - factor_k) / (2.0 * factor_k)
