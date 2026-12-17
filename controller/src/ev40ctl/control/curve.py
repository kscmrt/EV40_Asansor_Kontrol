"""Speed-curve timings, read from the `curve:` section of controller.yaml.

These are the values the web UI's "Hız & Eğri" tab edits:
  acc_time_s          ramp duration to the "high" speed (acceleration)
  low_to_high_time_s  ramp duration to "high" when already moving at low /
                      re-levelling speed (up "1-3" transition)
  dec_time_s          ramp duration to the "low" speed (deceleration)
  buildup_timeout_s   longest wait at the "initial" speed for the pressure
                      build-up before the up ride accelerates anyway
                      (track_buildup)
  start_time_s        start ramp for re-levelling / initial / levelling /
                      intermediate speeds (0 or unset: jump directly)

acc_start_s/acc_end_s and dec_start_s/dec_end_s are kept in the config as
the value recorded from parameters.txt, but they no longer set the ramps:
they were not shown in the UI, so ramp changes made there had no effect
(found on site, 2026-12-11).
"""
from __future__ import annotations

DEFAULT_BUILDUP_TIMEOUT_S = 3.0


def ramp_duration_s(speed_name: str, curve_cfg: dict, from_hz: float = 0.0,
                    to_hz: float = 0.0, from_speed: str | None = None) -> float:
    """Ramp time for a speed change to `speed_name`.

    "high" from standstill (the "3" start sequence: 0 Hz or the small
    "initial" pre-pressurising speed first) uses acc_time_s; "high" while
    already moving (the "1-3" transition: low or re-levelling speed, then
    the high request) uses low_to_high_time_s, falling back to acc_time_s
    when that is not set. from_speed is the speed name commanded before
    this one: "initial" counts as standstill, because the car does not move
    at that speed (it only builds pressure).

    Other speed names (initial, levelling, intermediate, re_levelling):
    speeding up from below uses start_time_s, scaled by the part of the
    change still to do, so a repeated command during a start ramp keeps
    the same rate (the "0-1" transition sends speed:re_levelling twice).
    Without start_time_s, or when slowing down, they jump directly: 0.
    The re-levelling start jumped 0 -> 8 Hz in one write and gave a
    pressure spike (site, 2026-12-11)."""
    if speed_name == "high":
        moving = from_hz > 0 and from_speed != "initial"
        if moving and curve_cfg.get("low_to_high_time_s") is not None:
            return float(curve_cfg["low_to_high_time_s"])
        return float(curve_cfg.get("acc_time_s") or 0.0)
    if speed_name == "low":
        return float(curve_cfg.get("dec_time_s") or 0.0)
    start_time = float(curve_cfg.get("start_time_s") or 0.0)
    if start_time <= 0 or to_hz <= from_hz or to_hz <= 0:
        return 0.0
    return start_time * (1.0 - max(0.0, from_hz) / to_hz)


def s_curve(u: float) -> float:
    """Ramp shape: fraction of the speed change done at fraction u (0..1)
    of the ramp time. Smoothstep 3u^2 - 2u^3: zero slope at both ends, so
    the speed change starts and ends softly instead of with a jolt.

    Symmetric around (0.5, 0.5), so the average speed over the ramp is the
    same as the linear ramp's -- the car covers the same distance, and
    power_limit.decel_compensation_s still holds."""
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def buildup_timeout_s(curve_cfg: dict) -> float:
    value = curve_cfg.get("buildup_timeout_s")
    return DEFAULT_BUILDUP_TIMEOUT_S if value is None else float(value)
