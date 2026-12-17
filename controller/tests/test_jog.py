from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ev40ctl.control.jog import ManualJogController


class FakeGpio:
    def __init__(self) -> None:
        self.pins: dict[int, bool] = {}

    def write(self, pin: int, value: bool) -> None:
        self.pins[pin] = bool(value)


class FakeDrive:
    def __init__(self) -> None:
        self.running = False
        self.last_hz = 0.0
        self.freq_history: list[float] = []
        self.run_history: list[bool] = []

    def set_running(self, running: bool) -> None:
        self.running = bool(running)
        self.run_history.append(self.running)

    def set_frequency_hz(self, hz: float) -> None:
        self.last_hz = float(hz)
        self.freq_history.append(self.last_hz)


def _make_jog():
    gpio = FakeGpio()
    drv = FakeDrive()
    jog = ManualJogController(
        gpio=gpio,
        inverter=drv,
        run_guard=drv,
        up_pins=[19],
        down_pins=[18, 12],
        timeout_s=0.70,
        max_hz=25.0,
        min_hz=3.0,
        default_hz=15.0,
    )
    return jog, gpio, drv


def test_jog_up_start_and_stop():
    jog, gpio, drv = _make_jog()
    res = jog.command("up", hz=15.0, now=10.0)
    assert res["ok"] is True
    assert res["active"] is True
    assert res["direction"] == "up"
    assert res["hz"] == 15.0
    assert gpio.pins[19] is True
    assert gpio.pins[18] is False
    assert gpio.pins[12] is False
    assert drv.running is True
    assert drv.last_hz == 15.0

    stop_res = jog.command("stop", now=10.2)
    assert stop_res["ok"] is True
    assert stop_res["active"] is False
    assert gpio.pins[19] is False
    assert gpio.pins[18] is False
    assert gpio.pins[12] is False
    assert drv.running is False
    assert drv.last_hz == 0.0


def test_jog_down_start_and_stop():
    jog, gpio, drv = _make_jog()
    res = jog.command("down", hz=15.0, now=20.0)
    assert res["ok"] is True
    assert res["active"] is True
    assert res["direction"] == "down"
    assert res["hz"] == 0.0
    assert gpio.pins[19] is False
    assert gpio.pins[18] is True
    assert gpio.pins[12] is True
    assert drv.running is False
    assert drv.last_hz == 0.0

    jog.stop()
    assert jog.snapshot()["active"] is False
    assert gpio.pins[18] is False
    assert gpio.pins[12] is False


def test_jog_deadman_timeout():
    jog, gpio, drv = _make_jog()
    jog.command("up", hz=12.0, now=100.0)
    jog.tick(now=100.5)
    assert jog.snapshot()["active"] is True
    assert drv.running is True

    # Heartbeat refreshes deadline
    jog.command("up", hz=12.0, now=100.6)
    jog.tick(now=101.1)
    assert jog.snapshot()["active"] is True

    # Exceed 0.70 s without heartbeat
    jog.tick(now=101.35)
    snap = jog.snapshot()
    assert snap["active"] is False
    assert snap["last_reason"] == "timeout"
    assert gpio.pins[19] is False
    assert drv.running is False
    assert drv.last_hz == 0.0


def test_jog_direction_interlock():
    jog, gpio, drv = _make_jog()
    jog.command("up", hz=15.0, now=1.0)
    res = jog.command("down", now=1.1)
    assert res["ok"] is False
    assert res["active"] is False
    assert res["last_reason"] == "interlock"
    assert gpio.pins[19] is False
    assert gpio.pins[18] is False
    assert gpio.pins[12] is False
    assert drv.running is False
    assert drv.last_hz == 0.0


def test_jog_panel_active_rejection_and_cutoff():
    jog, gpio, drv = _make_jog()
    rejected = jog.command("up", hz=15.0, panel_active=True, now=5.0)
    assert rejected["ok"] is False
    assert rejected["active"] is False
    assert rejected["last_reason"] == "panel_active"
    assert drv.running is False

    # Start normally, then panel becomes active
    assert jog.command("up", hz=15.0, panel_active=False, now=6.0)["ok"] is True
    jog.tick(now=6.1, panel_active=True)
    snap = jog.snapshot()
    assert snap["active"] is False
    assert snap["last_reason"] == "panel_active"
    assert gpio.pins[19] is False
    assert drv.running is False
    assert drv.last_hz == 0.0

    # Stop command is never rejected even if panel_active=True
    stop_res = jog.command("stop", panel_active=True, now=6.2)
    assert stop_res["ok"] is True


def test_jog_frequency_clamping():
    jog, _gpio, drv = _make_jog()
    res_high = jog.command("up", hz=50.0, now=1.0)
    assert res_high["hz"] == 25.0
    assert drv.last_hz == 25.0

    res_low = jog.command("up", hz=0.5, now=1.1)
    assert res_low["hz"] == 3.0
    assert drv.last_hz == 3.0


def test_jog_set_pins_a3_safety_and_disabled():
    jog, gpio, drv = _make_jog()

    # A3 safety mode: K1 (19) opens in both up and down
    jog.set_pins([19], [19, 18, 12])
    assert jog.command("down", now=1.0)["ok"] is True
    assert gpio.pins[19] is True
    assert gpio.pins[18] is True
    assert gpio.pins[12] is True
    assert drv.running is False
    jog.stop()
    assert gpio.pins[19] is False

    # EV40 disabled K1 mode: up uses VFD only, K1 stays off
    jog.set_pins([], [18, 12])
    assert jog.command("up", hz=15.0, now=2.0)["ok"] is True
    assert gpio.pins[19] is False
    assert drv.running is True
    assert drv.last_hz == 15.0
    jog.stop()
