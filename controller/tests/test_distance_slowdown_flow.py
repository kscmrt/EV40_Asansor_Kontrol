"""End to end through main.build(): mock GPIO + mock drive + mock encoder.

An up ride with a learned shaft must keep high speed after B drops until
the hold distance is covered, then decelerate; the ride is recorded.
"""
from __future__ import annotations

import copy
import threading
import time
from pathlib import Path

import pytest

from ev40ctl import main
from ev40ctl.config import Config
from ev40ctl.control.counters import Counters
from ev40ctl.control.learn import LearnTracker
from ev40ctl.control.rides import RideLog
from ev40ctl.control.shaft import ShaftLearner
from ev40ctl.io.encoder import EncoderCounter

SRC = Path(__file__).resolve().parent.parent / "config" / "controller.yaml"


class FakePressure:
    def read_bar(self):
        return 20.0


class FakeThermometer:
    def read(self):
        return 30.0


class Pulser:
    """Feeds the encoder 1 pulse/ms (1 mm/pulse -> 1.0 m/s) while running."""

    def __init__(self, enc: EncoderCounter) -> None:
        self.enc = enc
        self.on = threading.Event()
        self.stop = threading.Event()
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        # Pulses follow the wall clock (1 per ms) however late the thread is
        # scheduled, so the measured speed stays 1.0 m/s under CPU load.
        sent, t_on = 0, None
        while not self.stop.is_set():
            if self.on.is_set():
                now = time.monotonic()
                if t_on is None:
                    t_on, sent = now, 0
                due = int((now - t_on) * 1000)
                for _ in range(due - sent):
                    self.enc.pulse(t=now)
                sent = due
            else:
                t_on = None
            time.sleep(0.001)


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "RAMP_STEP_S", 0.01)
    cfg = Config.load(SRC)
    cfg.gpio = {**cfg.gpio, "backend": "mock", "poll_interval_ms": 10, "high_input_timeout_ms": 50}
    cfg.modbus.backend = "mock"
    cfg.curve = {**copy.deepcopy(cfg.curve), "align_buildup": False, "acc_time_s": 0.05,
                 "dec_time_s": 0.1, "start_time_s": 0.0, "soft_stop_time_s": 0.0}
    # max_frequency_hz raised: the yaml's high speed is above the site's
    # 50 Hz drive limit, and this test checks the slowdown logic, not the clamp.
    cfg.limits = {**cfg.limits, "power_limit_kw": None, "max_levelling_time_s": None,
                  "max_frequency_hz": 200.0}
    cfg.loss = {**cfg.loss, "write_to_hardware": False}
    cfg.pump = {"model": ""}                 # no pressure correction: exact Hz
    cfg.encoder = {"enabled": True, "backend": "mock", "distance_slowdown": True,
                   "creep_target_mm": 60, "safety_margin_mm": 30, "min_rides": 3, "window": 10}
    enc = EncoderCounter(1.0)
    shaft = ShaftLearner(cfg.encoder)
    for _ in range(3):                       # learned: 1000 mm slowdown distance
        shaft.start("up", 0)
        shaft.slowdown("up", 0, 1.0)
        shaft.stop("up", 1000, 1.0)
    gpio, directions, inverter, _t, installation = main.build(
        cfg, RideLog(tmp_path / "rides.csv"), Counters(tmp_path / "c.json"),
        LearnTracker(3), FakePressure(), FakeThermometer(), encoder=enc, shaft=shaft)
    pulser = Pulser(enc)
    yield cfg, gpio, inverter, installation, enc, shaft, pulser
    pulser.stop.set()


def set_input(gpio, pin, value):
    gpio._backend.set_input(pin, value)
    for listener in gpio._listeners:
        listener(pin, value)


def wait_until(cond, timeout=3.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.005)
    return False


def test_up_ride_holds_high_then_decelerates(setup):
    cfg, gpio, inverter, installation, enc, shaft, pulser = setup
    low_pin, high_pin, _insp = cfg.directions["up"].inputs
    high_hz = installation.speed_to_hz(cfg.speeds["high"])
    low_hz = installation.speed_to_hz(cfg.speeds["low"])

    set_input(gpio, low_pin, True)
    set_input(gpio, high_pin, True)
    pulser.on.set()
    assert wait_until(lambda: abs(inverter.last_hz - high_hz) < 0.01), inverter.last_hz
    time.sleep(0.3)                          # speed estimate settles at ~1 m/s

    mark = enc.pulses
    set_input(gpio, high_pin, False)          # B drops: slowdown point
    t0 = time.monotonic()
    time.sleep(0.3)
    assert abs(inverter.last_hz - high_hz) < 0.01, "must still hold high speed"
    assert wait_until(lambda: abs(inverter.last_hz - low_hz) < 0.01, timeout=3.0)
    held_mm = enc.distance_mm(mark)
    # hold = 1000 - 30 - 60 - (1.0 + 0.06) / 2 * 0.1 s = 857 mm, + ~100 mm while the
    # 0.1 s ramp runs (the mock pulser does not slow down); the 1.5x time
    # limit would only stop it near 1300 mm.
    assert 780 <= held_mm <= 1150, held_mm
    assert time.monotonic() - t0 > 0.7

    set_input(gpio, low_pin, False)           # A drops: stop
    pulser.on.clear()
    rides = shaft.rides["up"]
    assert len(rides) == 4
    assert rides[-1]["hold_mm"] == pytest.approx(857, abs=40)


def test_silent_encoder_falls_back_to_normal_deceleration(setup):
    cfg, gpio, inverter, installation, enc, shaft, pulser = setup
    low_pin, high_pin, _insp = cfg.directions["up"].inputs
    high_hz = installation.speed_to_hz(cfg.speeds["high"])
    low_hz = installation.speed_to_hz(cfg.speeds["low"])

    set_input(gpio, low_pin, True)
    set_input(gpio, high_pin, True)
    pulser.on.set()
    assert wait_until(lambda: abs(inverter.last_hz - high_hz) < 0.01)
    time.sleep(0.3)
    set_input(gpio, high_pin, False)
    pulser.on.clear()                         # encoder cable cut at the slowdown point
    assert wait_until(lambda: abs(inverter.last_hz - low_hz) < 0.01, timeout=1.0)
    set_input(gpio, low_pin, False)


def test_no_hold_without_learning(setup):
    cfg, gpio, inverter, installation, enc, shaft, pulser = setup
    shaft.reset()
    low_pin, high_pin, _insp = cfg.directions["up"].inputs
    high_hz = installation.speed_to_hz(cfg.speeds["high"])
    low_hz = installation.speed_to_hz(cfg.speeds["low"])

    set_input(gpio, low_pin, True)
    set_input(gpio, high_pin, True)
    pulser.on.set()
    assert wait_until(lambda: abs(inverter.last_hz - high_hz) < 0.01)
    time.sleep(0.3)
    set_input(gpio, high_pin, False)
    assert wait_until(lambda: abs(inverter.last_hz - low_hz) < 0.01, timeout=0.6)
    time.sleep(0.15)
    set_input(gpio, low_pin, False)
    pulser.on.clear()
    assert wait_until(lambda: len(shaft.rides["up"]) >= 1)
    assert shaft.rides["up"][-1]["hold_mm"] is None
