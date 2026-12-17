"""Shaft encoder counting, shaft learning and distance-based slowdown."""
from __future__ import annotations

import math
import threading

import pytest

from ev40ctl.config import Config
from ev40ctl.config_store import ConfigStore
from ev40ctl.control import shaft as shaft_mod
from ev40ctl.control.shaft import ShaftLearner, wait_for_hold
from ev40ctl.io.encoder import EncoderCounter, make_encoder


class Clock:
    def __init__(self, t: float = 100.0) -> None:
        self.t = t

    def __call__(self) -> float:
        return self.t


# ---- EncoderCounter ----

def test_mm_per_pulse_from_pulley():
    enc = EncoderCounter.from_config({"pulses_per_rev": 1000, "pulley_diameter_mm": 200})
    assert enc.mm_per_pulse == pytest.approx(math.pi * 200 / 1000)


def test_bad_geometry_rejected():
    with pytest.raises(ValueError):
        EncoderCounter.from_config({"pulses_per_rev": 0, "pulley_diameter_mm": 200})


def test_position_follows_sign_distance_does_not():
    enc = EncoderCounter(1.0, clock=Clock())
    enc.set_sign(1)
    for _ in range(10):
        enc.pulse()
    mark = enc.pulses
    enc.set_sign(-1)
    for _ in range(4):
        enc.pulse()
    assert enc.position_mm == 6.0
    assert enc.distance_mm(mark) == 4.0
    assert enc.pulses == 14


def test_speed_over_window():
    clock = Clock()
    enc = EncoderCounter(1.0, clock=clock, speed_window_s=0.2)
    # 0.5 m/s = 500 mm/s = 1 pulse every 2 ms at 1 mm/pulse
    for i in range(200):
        enc.pulse(t=99.6 + i * 0.002)
    clock.t = 99.6 + 199 * 0.002
    assert enc.speed_mps() == pytest.approx(0.5, rel=0.02)
    clock.t += 1.0
    assert enc.speed_mps() == 0.0
    assert enc.last_pulse_age_s() == pytest.approx(1.0)


def test_disabled_encoder_is_none():
    assert make_encoder({"enabled": False}) == (None, None)
    counter, inp = make_encoder({"enabled": True, "backend": "mock"})
    assert counter is not None and inp is None


def test_parallel_pulses_are_all_counted():
    enc = EncoderCounter(1.0)
    threads = [threading.Thread(target=lambda: [enc.pulse() for _ in range(1000)]) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert enc.pulses == 4000


# ---- ShaftLearner ----

CFG = {"distance_slowdown": True, "creep_target_mm": 60, "safety_margin_mm": 30,
       "min_rides": 3, "window": 10}


def ride(learner: ShaftLearner, direction: str, slowdown_pulses: int, start=0, creep_at=None):
    learner.start(direction, start)
    learner.slowdown(direction, start + 1000, 0.6)
    if creep_at is not None:
        learner.sample(direction, start + 1000 + creep_at, 0.05, 0.06)
    return learner.stop(direction, start + 1000 + slowdown_pulses, 1.0)


def test_learns_shortest_slowdown_after_min_rides():
    learner = ShaftLearner(dict(CFG))
    ride(learner, "up", 900)
    ride(learner, "up", 850)
    assert learner.learned_slowdown_mm("up") is None          # 2 < min_rides
    ride(learner, "up", 880)
    assert learner.learned_slowdown_mm("up") == 850.0
    assert learner.learned_slowdown_mm("down") is None


def test_window_drops_old_rides():
    learner = ShaftLearner({**CFG, "window": 3})
    for mm in (500, 900, 910, 920):
        ride(learner, "up", mm)
    assert learner.learned_slowdown_mm("up") == 900.0


def test_ride_without_slowdown_not_learned():
    learner = ShaftLearner(dict(CFG))
    learner.start("up", 0)
    assert learner.stop("up", 5000, 1.0) is None              # re-levelling: B never dropped
    assert learner.rides["up"] == []


def test_implausible_slowdown_not_learned():
    learner = ShaftLearner(dict(CFG))
    assert ride(learner, "up", 10) is None                     # encoder nearly silent
    assert ride(learner, "up", 9000) is None


def test_creep_distance_recorded():
    learner = ShaftLearner(dict(CFG))
    rec = ride(learner, "up", 900, creep_at=700)
    assert rec["creep_mm"] == 200.0
    assert rec["slowdown_mm"] == 900.0


def test_hold_formula():
    learner = ShaftLearner(dict(CFG))
    for _ in range(3):
        ride(learner, "up", 1000)
    # decel 0.6 -> 0.06 m/s over 1.5 s: (0.66 / 2) * 1.5 = 0.495 m = 495 mm
    hold = learner.hold_mm("up", 0.6, 0.06, 1.5)
    assert hold == pytest.approx(1000 - 30 - 60 - 495)


def test_no_hold_when_off_unlearned_or_down():
    learner = ShaftLearner({**CFG, "distance_slowdown": False})
    for _ in range(3):
        ride(learner, "up", 1000)
        ride(learner, "down", 1000)
    assert learner.hold_mm("up", 0.6, 0.06, 1.5) is None       # switched off
    learner._cfg["distance_slowdown"] = True                   # live UI change
    assert learner.hold_mm("up", 0.6, 0.06, 1.5) is not None
    assert learner.hold_mm("down", 0.6, 0.06, 1.5) is None     # valves: no pump control
    assert ShaftLearner(dict(CFG)).hold_mm("up", 0.6, 0.06, 1.5) is None  # nothing learned


def test_no_hold_when_slowdown_too_short():
    learner = ShaftLearner(dict(CFG))
    for _ in range(3):
        ride(learner, "up", 400)
    assert learner.hold_mm("up", 0.6, 0.06, 1.5) is None       # ramp alone needs 495 mm


def test_persists_and_reloads(tmp_path):
    path = tmp_path / "shaft.json"
    learner = ShaftLearner(dict(CFG), path)
    for _ in range(3):
        ride(learner, "up", 950)
    again = ShaftLearner(dict(CFG), path)
    assert again.learned_slowdown_mm("up") == 950.0
    again.reset()
    assert ShaftLearner(dict(CFG), path).learned_slowdown_mm("up") is None


# ---- wait_for_hold ----

def run_hold(distances, ages, hold=100.0, v=0.5, max_polls=200):
    """Drive wait_for_hold synchronously with scripted encoder readings."""
    clock = Clock(0.0)
    done = []
    pending = []
    orig_timer = shaft_mod.threading.Timer

    class FakeTimer:
        def __init__(self, _delay, fn):
            self.fn = fn
            self.daemon = True

        def start(self):
            pending.append(self.fn)

    shaft_mod.threading.Timer = FakeTimer
    try:
        it_d, it_a = iter(distances), iter(ages)
        last = {"d": 0.0, "a": 0.0}

        def dist():
            last["d"] = next(it_d, last["d"])
            return last["d"]

        def age():
            last["a"] = next(it_a, last["a"])
            return last["a"]

        wait_for_hold(dist, hold, v, age, lambda: True, lambda: done.append(clock.t), clock=clock)
        polls = 0
        while pending and not done and polls < max_polls:
            clock.t += 0.01
            pending.pop(0)()
            polls += 1
    finally:
        shaft_mod.threading.Timer = orig_timer
    return done, polls


def test_hold_ends_at_distance():
    done, polls = run_hold([0, 20, 50, 80, 101], [0.002] * 10)
    assert len(done) == 1 and polls == 4


def test_hold_ends_when_encoder_silent():
    done, polls = run_hold([0, 10, 10, 10], [0.002, 0.002, 0.3])
    assert len(done) == 1 and polls == 2


def test_hold_has_time_limit():
    # 100 mm at 0.5 m/s should take 0.2 s; limit 1.5 x 0.2 + 0.2 = 0.5 s
    done, polls = run_hold([0] + [1] * 1000, [0.002] * 1000)
    assert len(done) == 1
    assert done[0] == pytest.approx(0.51, abs=0.02)


def test_hold_abandoned_silently_when_ride_ended():
    done = []
    wait_for_hold(lambda: 0.0, 100.0, 0.5, lambda: 0.0, lambda: False, lambda: done.append(1))
    assert done == []


# ---- config plumbing ----

def test_config_loads_encoder_section(tmp_path):
    from pathlib import Path
    src = Path(__file__).resolve().parent.parent / "config" / "controller.yaml"
    cfg = Config.load(src)
    assert cfg.encoder["pin"] == 7
    assert cfg.encoder["enabled"] is False
    assert cfg.encoder["distance_slowdown"] is False


def test_encoder_section_is_editable_and_validated(tmp_path):
    from ev40ctl import param_limits
    from ev40ctl.control.hydraulics import Installation
    path = tmp_path / "c.yaml"
    path.write_text("installation: {}\nspeeds: {}\nencoder:\n  creep_target_mm: 60\n", encoding="utf-8")
    sections = {"encoder": {"creep_target_mm": 60}}
    inst = Installation(ram_diameter_mm=110, number_of_rams=1, suspension_ratio=2,
                        rated_flow_lpm=180, rated_frequency_hz=50.0,
                        conversion_factor=1.13, conversion_offset=0)
    store = ConfigStore(path, inst, {}, sections=sections,
                        validator=lambda n, v, c: param_limits.validate(
                            n, v, param_limits.GENERIC_LIMITS, c))
    store.update_section("encoder", {"creep_target_mm": 80, "distance_slowdown": True})
    assert sections["encoder"] == {"creep_target_mm": 80, "distance_slowdown": True}
    assert "creep_target_mm: 80" in path.read_text(encoding="utf-8")
    with pytest.raises(ValueError):
        store.update_section("encoder", {"creep_target_mm": 5000})
