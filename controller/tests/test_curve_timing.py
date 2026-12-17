"""The UI's acceleration/deceleration fields must set the ramps
(found on site 2026-12-11: they did not, the ramps came from
acc_start_s..acc_end_s / dec_start_s..dec_end_s, which the UI never shows)."""
import pytest

from ev40ctl import param_limits
from ev40ctl.control import curve

CURVE = {"acc_start_s": 1, "acc_end_s": 2, "acc_time_s": 5,
         "dec_start_s": 0.7, "dec_end_s": 1.5, "dec_time_s": 4.5,
         "buildup_timeout_s": 2.2}


def test_high_ramp_uses_acc_time():
    assert curve.ramp_duration_s("high", CURVE) == 5


def test_low_ramp_uses_dec_time():
    assert curve.ramp_duration_s("low", CURVE) == 4.5


@pytest.mark.parametrize("name", ["initial", "levelling", "intermediate", "re_levelling"])
def test_other_speeds_jump(name):
    assert curve.ramp_duration_s(name, CURVE) == 0


def test_missing_ramp_time_means_no_ramp():
    assert curve.ramp_duration_s("high", {}) == 0
    assert curve.ramp_duration_s("low", {"dec_time_s": None}) == 0


def test_buildup_timeout_is_its_own_parameter():
    assert curve.buildup_timeout_s(CURVE) == 2.2
    # Changing the acceleration ramp must not change the build-up wait.
    assert curve.buildup_timeout_s({**CURVE, "acc_time_s": 9}) == 2.2


def test_buildup_timeout_default():
    assert curve.buildup_timeout_s({}) == curve.DEFAULT_BUILDUP_TIMEOUT_S


def test_buildup_timeout_limits():
    limits = param_limits.GENERIC_LIMITS
    param_limits.validate("curve", {"buildup_timeout_s": 2.2}, limits)
    with pytest.raises(ValueError):
        param_limits.validate("curve", {"buildup_timeout_s": 0}, limits)
    with pytest.raises(ValueError):
        param_limits.validate("curve", {"buildup_timeout_s": 11}, limits)


def test_state_machine_buildup_wait_follows_buildup_timeout():
    """track_buildup's deadline comes from buildup_timeout_s, not acc_time_s."""
    import inspect
    from ev40ctl.control import state_machine
    src = inspect.getsource(state_machine)
    assert "curve_timing.buildup_timeout_s(self._curve_cfg)" in src
    assert '"acc_time_s"' not in src


# --- ramp shape (S-curve, 2026-12-11: high->low felt abrupt with a linear ramp)

def test_s_curve_endpoints():
    assert curve.s_curve(0) == 0
    assert curve.s_curve(1) == 1
    assert curve.s_curve(-0.5) == 0
    assert curve.s_curve(1.5) == 1


def test_s_curve_is_monotonic():
    values = [curve.s_curve(i / 100) for i in range(101)]
    assert all(b >= a for a, b in zip(values, values[1:]))


def test_s_curve_starts_and_ends_softer_than_linear():
    # First and last 10 % of the ramp change the speed far less than linear.
    assert curve.s_curve(0.1) < 0.05
    assert 1 - curve.s_curve(0.9) < 0.05


def test_s_curve_keeps_ramp_distance():
    """Same average speed as the linear ramp -> same distance travelled
    during deceleration, so the car still reaches the floor at low speed."""
    n = 10_000
    mean = sum(curve.s_curve((i + 0.5) / n) for i in range(n)) / n
    assert abs(mean - 0.5) < 1e-6


def test_ramp_frequency_sends_s_curve_setpoints(monkeypatch):
    import threading
    from ev40ctl import main

    class FakeTimer:
        def __init__(self, _delay, fn):
            self.fn = fn
            self.daemon = True

        def start(self):
            self.fn()

    monkeypatch.setattr(threading, "Timer", FakeTimer)

    class Inverter:
        last_hz = 40.0
        sent: list = []

        def set_frequency_hz(self, hz):
            self.sent.append(hz)

    inv = Inverter()
    done = []
    main._ramp_frequency(inv, counters=None, direction="up", to_hz=10.0,
                         duration_s=main.RAMP_STEP_S * 10, iteration_id=1,
                         get_iteration_id=lambda d: 1, on_done=lambda: done.append(True))
    assert len(inv.sent) == 10
    assert inv.sent[-1] == 10.0
    expected = [40.0 + (10.0 - 40.0) * curve.s_curve(i / 10) for i in range(1, 11)]
    assert inv.sent == expected
    # Softer than linear at the start: the first step changes less than 1/10.
    assert 40.0 - inv.sent[0] < 3.0
    assert done == [True]


# --- low -> high while moving (up "1-3", 2026-12-11)

def test_high_from_standstill_uses_acc_time():
    cfg = {**CURVE, "low_to_high_time_s": 3}
    assert curve.ramp_duration_s("high", cfg, from_hz=0.0) == 5


def test_high_while_moving_uses_low_to_high_time():
    cfg = {**CURVE, "low_to_high_time_s": 3}
    assert curve.ramp_duration_s("high", cfg, from_hz=10.0) == 3


def test_high_while_moving_falls_back_to_acc_time():
    assert curve.ramp_duration_s("high", CURVE, from_hz=10.0) == 5


def test_low_to_high_limits():
    limits = param_limits.GENERIC_LIMITS
    param_limits.validate("curve", {"low_to_high_time_s": 3}, limits)
    with pytest.raises(ValueError):
        param_limits.validate("curve", {"low_to_high_time_s": 0}, limits)


# --- soft start (2026-12-13): re-levelling start jumped 0 -> 8 Hz in one write;
# "initial" > 0 makes the pump pre-pressurise during the build-up wait.

START = {**CURVE, "start_time_s": 0.6, "low_to_high_time_s": 3}


def test_start_ramp_from_standstill():
    assert curve.ramp_duration_s("re_levelling", START, from_hz=0.0, to_hz=8.0) == 0.6


def test_start_ramp_scaled_by_remaining_change():
    # Second speed:re_levelling of "0-1" while the first ramp is a quarter done.
    assert curve.ramp_duration_s("re_levelling", START, from_hz=2.0, to_hz=8.0) == pytest.approx(0.45)
    assert curve.ramp_duration_s("re_levelling", START, from_hz=8.0, to_hz=8.0) == 0


@pytest.mark.parametrize("name", ["initial", "levelling", "intermediate"])
def test_start_ramp_applies_to_other_slow_speeds(name):
    assert curve.ramp_duration_s(name, START, from_hz=0.0, to_hz=5.0) == 0.6


def test_slowing_to_levelling_still_jumps():
    assert curve.ramp_duration_s("levelling", START, from_hz=10.0, to_hz=6.0) == 0


def test_high_after_initial_uses_acc_time():
    # initial ~2 Hz only builds pressure: the car starts from standstill.
    assert curve.ramp_duration_s("high", START, from_hz=2.3, to_hz=46.0, from_speed="initial") == 5


def test_high_after_relevelling_uses_low_to_high_time():
    assert curve.ramp_duration_s("high", START, from_hz=8.0, to_hz=46.0,
                                 from_speed="re_levelling") == 3


def test_start_time_limits():
    limits = param_limits.GENERIC_LIMITS["curve"]["start_time_s"]
    assert limits.min == 0 and limits.max == 3


def test_newer_command_replaces_in_flight_ramp(monkeypatch):
    """A second frequency command for the same direction stops the first
    ramp: only the newer ramp keeps writing (no two ramps in turn)."""
    import threading
    from ev40ctl import main

    pending = []

    class ManualTimer:
        def __init__(self, _delay, fn):
            self.fn = fn
            self.daemon = True

        def start(self):
            pending.append(self.fn)

    monkeypatch.setattr(threading, "Timer", ManualTimer)

    class Inverter:
        def __init__(self):
            self.last_hz = 0.0
            self.sent = []

        def set_frequency_hz(self, hz):
            self.last_hz = hz
            self.sent.append(hz)

    inv = Inverter()
    first_done = []
    main._ramp_frequency(inv, None, "up", 8.0, main.RAMP_STEP_S * 4, 1, lambda d: 1,
                         on_done=lambda: first_done.append(True))
    first_steps = list(pending)
    pending.clear()
    main._ramp_frequency(inv, None, "up", 8.0, main.RAMP_STEP_S * 4, 1, lambda d: 1)
    for fn in first_steps:
        fn()  # old ramp's next step: must do nothing
    while pending:
        pending.pop(0)()
    assert inv.sent[-1] == 8.0
    assert all(b >= a for a, b in zip(inv.sent, inv.sent[1:]))
    assert first_done == []
