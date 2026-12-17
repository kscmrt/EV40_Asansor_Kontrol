"""Lower/upper bounds for every numeric setting the web UI can change.

One table, two users: the UI draws a slider from it (GET /data/param_limits)
and ConfigStore.update() rejects out-of-range values with it, so a typo in
the number box or a hand-made API call cannot store e.g. a 5 m/s speed.

GENERIC_LIMITS are brand-independent (hydraulic installation, speed curve,
alarm thresholds ...). Values that depend on the frequency inverter (motor
current vs. drive rating, voltage class, the torque-compensation register's
range ...) come from the drive adapter's `param_limits()` and override the
generic entry for the same key -- see drives/yaskawa.py.

Only keys listed here are checked; anything else in a section (internal
values written by the learning feature, model codes, flags) passes through.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Limit:
    min: float
    max: float
    step: float
    nullable: bool = False  # empty field allowed (= feature off / no limit)

    def as_dict(self) -> dict:
        return asdict(self)


# section -> key -> Limit. Section names are the ones POSTed to /data/<name>
# (the UI's "inst_" fields belong to "installation").
# Where the original EV40-F manual/UI documents a range ("Resmi aralık" in
# the UI notes) the same numbers are used here.
GENERIC_LIMITS: dict[str, dict[str, Limit]] = {
    "motor": {
        "voltage": Limit(200, 600, 1),
        "frequency": Limit(40, 100, 0.1),
        "power_kw": Limit(1, 100, 0.1),
        "current_a": Limit(1, 200, 0.1),
        "rpm": Limit(1000, 3000, 1),
        "noload_current_a": Limit(0, 100, 0.1, nullable=True),  # empty = not written (auto-tuning measures it)
        "resistance_ohm": Limit(0, 65, 0.001, nullable=True),  # empty = not written (auto-tuning measures it)
        "pole_count": Limit(2, 12, 2),
    },
    "installation": {
        "ram_diameter_mm": Limit(20, 300, 0.1),
        "number_of_rams": Limit(1, 10, 1),
        "suspension_ratio": Limit(1, 2, 1),
        "rated_flow_lpm": Limit(10, 1500, 0.1),
        "rated_frequency_hz": Limit(40, 100, 0.1),
        "conversion_factor": Limit(0.5, 2.0, 0.01),
        "conversion_offset": Limit(-20, 20, 0.1),
    },
    "curve": {
        "nominal_speed_ms": Limit(0.05, 1.2, 0.01),
        # EV40-F user manual: levelling / re-levelling 0.01-0.15 m/s.
        "levelling_speed_ms": Limit(0.01, 0.15, 0.01),
        "re_levelling_speed_ms": Limit(0.01, 0.15, 0.01),
        "intermediate_speed_ms": Limit(0.01, 0.3, 0.01),
        "acc_time_s": Limit(0.2, 10, 0.1),
        "dec_time_s": Limit(0.2, 10, 0.1),
        "buildup_timeout_s": Limit(0.5, 10, 0.1),
        "low_to_high_time_s": Limit(0.2, 10, 0.1),
        "start_time_s": Limit(0, 3, 0.1),
        "soft_stop_time_s": Limit(0, 1.5, 0.05),
    },
    # Same speeds, as the ride logic reads them (the UI saves both).
    "speeds": {
        "high": Limit(0.05, 1.2, 0.01),
        "levelling": Limit(0.01, 0.15, 0.01),
        "re_levelling": Limit(0.01, 0.15, 0.01),
        "intermediate": Limit(0.01, 0.3, 0.01),
        # Not on a UI page (config file only) but checked all the same: "low"
        # is the creep speed after the slowdown point, "initial" the small
        # pump speed during the up start's pressure build-up.
        "low": Limit(0.01, 0.15, 0.005),
        "initial": Limit(0, 0.05, 0.005),
    },
    "loss": {
        "rc": Limit(-10, 10, 0.01),
        "zero": Limit(-50, 50, 0.1),
        "slip_factor": Limit(0, 10, 0.1),
        "vpower": Limit(-3, 3, 0.1),
        "torque_gain_factor": Limit(0, 10, 0.01),
        "torque_gain_offset": Limit(0, 250, 1),
    },
    "limits": {
        # Pressure sensor span is ~0-90 bar (factor x 1023 + offset).
        "alarm1_low_bar": Limit(0, 90, 0.5),
        "alarm1_high_bar": Limit(0, 90, 0.5),
        "alarm1_max_temp_c": Limit(0, 100, 1),
        "alarm2_low_bar": Limit(0, 90, 0.5),
        "alarm2_high_bar": Limit(0, 90, 0.5),
        "alarm2_max_temp_c": Limit(0, 100, 1),
        "max_levelling_time_s": Limit(1, 20, 0.5),
        "frequency_increase_pct": Limit(1, 50, 1, nullable=True),
        "power_limit_kw": Limit(1, 100, 0.5, nullable=True),
        # Drive max output frequency (Yaskawa E1-04). Every frequency command
        # is clamped to it (drives/limit.py); empty = motor rated frequency.
        "max_frequency_hz": Limit(10, 120, 0.1, nullable=True),
    },
    # Sürücü tab: Modbus slave address, ABB 46.02 frequency scaling.
    "inverter": {
        "slave_id": Limit(1, 247, 1),
        "frequency_scaling_hz": Limit(10, 400, 0.1),
    },
    # Kuyu enkoderi (io/encoder.py) ve mesafeye göre yavaşlama (control/shaft.py).
    "encoder": {
        "pulses_per_rev": Limit(1, 100000, 1),
        "pulley_diameter_mm": Limit(20, 1000, 0.1),
        "creep_target_mm": Limit(10, 500, 1),
        "safety_margin_mm": Limit(0, 500, 1),
        "min_rides": Limit(3, 50, 1),
        "window": Limit(3, 50, 1),
    },
}

_LABELS_TR = {
    "motor": "Motor", "installation": "Kurulum", "curve": "Hız eğrisi",
    "speeds": "Hızlar", "loss": "Kompanzasyon", "limits": "Limitler",
    "inverter": "Sürücü", "encoder": "Enkoder",
}


def merge(overrides: dict[str, dict[str, Limit]] | None) -> dict[str, dict[str, Limit]]:
    out = {section: dict(keys) for section, keys in GENERIC_LIMITS.items()}
    for section, keys in (overrides or {}).items():
        out.setdefault(section, {}).update(keys)
    return out


def to_json(limits: dict[str, dict[str, Limit]]) -> dict:
    return {section: {k: lim.as_dict() for k, lim in keys.items()}
            for section, keys in limits.items()}


def _fmt(x: float) -> str:
    return f"{x:g}"


def check_value(section: str, key: str, value, limit: Limit) -> None:
    name = f"{_LABELS_TR.get(section, section)} / {key}"
    if value is None or value == "":
        if limit.nullable:
            return
        raise ValueError(f"{name}: boş bırakılamaz")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name}: sayı olmalı, gelen {value!r}")
    if not math.isfinite(value):
        raise ValueError(f"{name}: geçersiz sayı")
    if not limit.min <= value <= limit.max:
        raise ValueError(f"{name} = {_fmt(value)} izin verilen aralığın dışında "
                         f"({_fmt(limit.min)} … {_fmt(limit.max)})")
    # Whole-number steps (pole count, number of rams ...) must land on the grid.
    if limit.step >= 1:
        k = (value - limit.min) / limit.step
        if abs(k - round(k)) > 1e-9:
            raise ValueError(f"{name} = {_fmt(value)}: {_fmt(limit.min)}'den başlayarak "
                             f"{_fmt(limit.step)}'lik adımlarla olmalı")


def validate(section: str, data: dict, limits: dict[str, dict[str, Limit]],
             current: dict | None = None) -> None:
    """Raise ValueError (Turkish, shown in the UI) for the first bad value.
    `current` is the section as stored, for cross-field checks against
    values that were not part of this update."""
    section_limits = limits.get(section, {})
    for key, value in data.items():
        if key in section_limits:
            check_value(section, key, value, section_limits[key])

    merged = {**(current or {}), **data}

    def num(k):
        v = merged.get(k)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

    if section == "motor":
        cur, noload = num("current_a"), num("noload_current_a")
        if cur is not None and noload is not None and noload >= cur:
            raise ValueError(f"Motor / noload_current_a ({_fmt(noload)} A) motor akımından "
                             f"({_fmt(cur)} A) küçük olmalı")
    if section == "limits":
        for n in (1, 2):
            lo, hi = num(f"alarm{n}_low_bar"), num(f"alarm{n}_high_bar")
            # 0/0 means "alarm not configured" in the stock parameter files.
            if lo is not None and hi is not None and hi > 0 and lo >= hi:
                raise ValueError(f"Limitler / alarm{n}: min basınç ({_fmt(lo)}) max basınçtan "
                                 f"({_fmt(hi)}) küçük olmalı")
