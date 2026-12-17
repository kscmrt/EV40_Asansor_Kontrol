"""A pump-driving direction must stop the drive whenever it leaves an
active state without a speed command -- not only on the orderly "1-0" path.
Uses the real transition tables from config/controller.yaml."""
from __future__ import annotations

from pathlib import Path

import pytest

from ev40ctl.config import Config
from ev40ctl.control.state_machine import Direction

CFG = Config.load(Path(__file__).resolve().parent.parent / "config" / "controller.yaml")
UP = CFG.directions["up"]
DOWN = CFG.directions["down"]
LOW, HIGH, INSP = UP.inputs  # [low request, high request, inspection]


class RecordingExecutor:
    def __init__(self):
        self.sequences: list[list[str]] = []

    def start_sequence(self, direction, iteration_id, actions):
        self.sequences.append(list(actions))

    def conflicting(self, direction):
        return False

    def fault(self, direction, reason):
        direction.faulted = True


def make(cfg, name="up"):
    ex = RecordingExecutor()
    return Direction(name, cfg, ex), ex


def drive_to(d, pins_on):
    for pin in pins_on:
        d.changed(pin, True)


def test_up_drives_pump_down_does_not():
    assert make(UP)[0].drives_pump
    assert not make(DOWN, "down")[0].drives_pump


def test_orderly_stop_unchanged():
    d, ex = make(UP)
    drive_to(d, [LOW, HIGH])          # 0 -> 1 -> 3
    d.changed(HIGH, False)            # 3 -> 1: speed:low
    d.changed(LOW, False)             # 1 -> 0: table's own soft_stop
    assert ex.sequences[-2] == UP.transitions["3-1"]
    assert ex.sequences[-1] == UP.transitions["1-0"]
    assert ex.sequences[-1].count("soft_stop") == 1   # not doubled


def test_both_requests_dropping_together_stops_pump():
    """What the mock test showed: both inputs low in one GPIO poll are
    reported low-pin first, so the state goes 3 -> 2 -> 0. Before the fix
    "2" had no transition (ignored) and "0" only closed the valve."""
    d, ex = make(UP)
    drive_to(d, [LOW, HIGH])          # 3
    d.changed(LOW, False)             # 3 -> 2 (unlisted state, B alone)
    assert ex.sequences[-1] == ["soft_stop"]
    d.changed(HIGH, False)            # 2 -> 0
    assert ex.sequences[-1] == ["soft_stop", *UP.transitions["0"]]


def test_fault_combination_stops_pump():
    d, ex = make(UP)
    drive_to(d, [LOW, HIGH])          # 3
    d.changed(INSP, True)             # 3 -> 7: "fault"
    # No soft_stop ramp in front: the fault action itself drops RUN and
    # 0 Hz at once (ActionExecutor.fault -> main.emergency_stop).
    assert ex.sequences[-1] == UP.transitions["7"]
    assert "fault" in ex.sequences[-1]


def test_inspection_release_of_request_stops_pump():
    d, ex = make(UP)
    drive_to(d, [INSP, LOW])          # 0 -> 4 -> 5 (inspection ride, intermediate speed)
    assert any(a.startswith("speed:") for a in ex.sequences[-1])
    d.changed(LOW, False)             # 5 -> 4: table only closes the valve
    assert ex.sequences[-1] == ["soft_stop", *UP.transitions["4"]]


def test_transitions_from_idle_untouched():
    d, ex = make(UP)
    d.changed(HIGH, True)             # 0 -> 2 ("0-2": valve off, nothing running)
    assert ex.sequences[-1] == UP.transitions["0-2"]


def test_down_direction_never_gets_pump_stop():
    d, ex = make(DOWN, "down")
    low, high, insp = DOWN.inputs
    drive_to(d, [low, high])
    d.changed(low, False)
    d.changed(high, False)
    assert all("soft_stop" not in seq for seq in ex.sequences)


@pytest.mark.parametrize("old", [1, 3, 5, 7])
def test_every_exit_from_active_up_state_to_idle_stops(old):
    d, _ = make(UP)
    actions = UP.transitions.get(f"{old}-0") or UP.transitions.get("0")
    result = d._ensure_stop(old, 0, actions)
    assert "soft_stop" in result


def test_late_high_request_ramps_without_stopping():
    """Site test 2026-12-11: low request alone (re-levelling), then the high
    request arrives -> the car must ramp to high from its current speed, not
    run the "3" start sequence (speed:initial = 0 Hz + build-up wait)."""
    d, ex = make(UP)
    d.changed(LOW, True)    # 0 -> 1: re-levelling
    d.moving = True         # the executor ran speed:re_levelling
    d.changed(HIGH, True)   # 1 -> 3: late high request
    seq = ex.sequences[-1]
    assert "speed:high" in seq
    assert "speed:initial" not in seq
    assert "track_buildup" not in seq


def test_both_requests_together_from_standstill_still_build_pressure():
    """Site test 2026-12-11 (17:01:13): low then high 4 ms apart -> state
    passed through 1 while the car stood still; the start must still be
    the "3" sequence (0 Hz + build-up), not the moving shortcut."""
    d, ex = make(UP)
    d.changed(LOW, True)    # 0 -> 1, nothing commanded yet (wait:high)
    d.changed(HIGH, True)   # 1 -> 3
    assert ex.sequences[-1][:3] == ["output:19:on", "speed:initial", "track_buildup"]


def test_moving_flag_follows_speed_actions_and_stop():
    from ev40ctl.control.state_machine import ActionExecutor

    ex = ActionExecutor(gpio_write=lambda p, v: None, gpio_read=lambda p: False,
                        speed_change=lambda d, n: None, speeds={})
    d = Direction("up", UP, ex)
    ex.register_direction(d)
    d.iteration_id = 1
    ex.start_sequence(d, 1, ["speed:initial"])
    assert d.moving is False
    ex.start_sequence(d, 1, ["speed:re_levelling"])
    assert d.moving is True
    ex.start_sequence(d, 1, ["soft_stop"])
    assert d.moving is False
    ex.start_sequence(d, 1, ["speed:low"])
    assert d.moving is True
    d.changed(LOW, True)
    d.changed(LOW, False)   # back to 0 -> not moving
    assert d.moving is False


def test_normal_start_still_builds_pressure_first():
    """Both requests from standstill keep the 0 Hz + build-up start."""
    d, ex = make(UP)
    d.changed(HIGH, True)   # 0 -> 2
    d.changed(LOW, True)    # 2 -> 3
    seq = ex.sequences[-1]
    assert seq[:3] == ["output:19:on", "speed:initial", "track_buildup"]


def test_down_late_high_request_keeps_coils_on():
    """Down, low request first then high: coil 12 must not drop for 500 ms
    (the "3" sequence did that and jerked the car, site test 2026-12-11)."""
    d, ex = make(DOWN, "down")
    dlow, dhigh, _ = DOWN.inputs
    d.changed(dlow, True)    # 0 -> 1
    d.changed(dhigh, True)   # 1 -> 3
    seq = ex.sequences[-1]
    assert "output:12:off" not in seq
    assert not any(a.startswith("wait:") for a in seq)
    assert seq == ["output:18:on", "output:12:on"]
