"""Programmable inputs/outputs (control/io_functions.py)."""
from __future__ import annotations

import pytest

from ev40ctl.control import io_functions
from ev40ctl.control.io_functions import IoFunctions
from ev40ctl.io.i2c_devices import MockI2cBus, Tca9555
from ev40ctl.main import RunCommandGuard

LIMITS = {"alarm1_pin": 20, "alarm2_pin": 21}


class Rig:
    def __init__(self, cfg=None, expander=True, reserved=None):
        self.inputs: dict[int, bool] = {}
        self.outputs: dict[int, bool] = {}
        self.flags = {"alarm1": False, "alarm2": False, "moving": False, "ready": True}
        self.pump_stop_calls: list[bool] = []
        self.resets = 0
        self.ext_alarms = 0
        self.bus = MockI2cBus()
        self.tca = Tca9555(self.bus) if expander else None
        self.cfg = {**io_functions.defaults(LIMITS), **(cfg or {})}
        self.io = IoFunctions(
            self.cfg, LIMITS, lambda p: self.inputs.get(p, False),
            lambda p, v: self.outputs.__setitem__(p, v), self.tca,
            state={k: (lambda k=k: self.flags[k]) for k in self.flags},
            on_pump_stop=self.pump_stop_calls.append,
            on_drive_reset=self._reset, on_ext_alarm=self._ext, reserved=reserved)

    def _reset(self):
        self.resets += 1

    def _ext(self):
        self.ext_alarms += 1

    def set_tca_input(self, bit, on):
        self.bus.inputs = self.bus.inputs | (1 << bit) if on else self.bus.inputs & ~(1 << bit)


def test_defaults_keep_old_alarm_outputs():
    rig = Rig()
    rig.flags["alarm1"] = True
    rig.io.tick()
    assert rig.outputs == {20: True, 21: False, 13: False}


def test_output_follows_function_and_invert():
    rig = Rig({"k6_function": "moving", "k6_invert": True})
    rig.io.tick()
    assert rig.outputs[13] is True            # invert: open while moving, closed at rest
    rig.flags["moving"] = True
    rig.io.tick()
    assert rig.outputs[13] is False


def test_tca_output():
    rig = Rig({"do2_function": "ready"})
    rig.io.tick()
    assert rig.tca.output(1) is True
    rig.flags["ready"] = False
    rig.io.tick()
    assert rig.tca.output(1) is False


def test_pump_stop_input_edges():
    rig = Rig({"in6_function": "pump_stop", "k6_function": "pump_stop"})
    rig.io.tick()
    rig.inputs[16] = True
    rig.io.tick()
    rig.io.tick()
    rig.inputs[16] = False
    rig.io.tick()
    assert rig.pump_stop_calls == [True, False]


def test_nc_input_is_active_when_open():
    rig = Rig({"in6_function": "pump_stop", "in6_invert": True})
    rig.io.tick()                              # contact open (thermostat tripped)
    assert rig.io.pump_stop_active
    rig.inputs[16] = True
    rig.io.tick()
    assert not rig.io.pump_stop_active


def test_ext_alarm_counts_once_and_drives_output():
    rig = Rig({"di2_function": "alarm", "k6_function": "ext_alarm"})
    rig.set_tca_input(1, True)
    rig.io.tick()
    rig.io.tick()
    assert rig.ext_alarms == 1
    assert rig.outputs[13] is True


def test_drive_reset_on_rising_edge_only():
    rig = Rig({"di3_function": "drive_reset"})
    rig.set_tca_input(2, True)
    for _ in range(3):
        rig.io.tick()
    assert rig.resets == 1


def test_reserved_channel_untouched():
    rig = Rig({"do1_function": "ready"}, reserved={"do1": "Sürücü RUN"})
    rig.io.tick()
    assert rig.tca.output(0) is False
    snap = {r["id"]: r for r in rig.io.snapshot()["channels"]}
    assert snap["do1"]["function"] == "reserved"
    with pytest.raises(ValueError):
        rig.io.test_output("do1")


def test_no_expander_tca_channels_unavailable():
    rig = Rig({"do2_function": "ready", "di2_function": "alarm"}, expander=False)
    rig.io.tick()
    snap = {r["id"]: r for r in rig.io.snapshot()["channels"]}
    assert snap["do2"]["available"] is False
    assert snap["k6"]["available"] is True
    with pytest.raises(ValueError):
        rig.io.test_output("do2")


def test_output_test_pulse():
    rig = Rig()
    rig.io.test_output("k6", seconds=60)
    assert rig.outputs[13] is True
    rig.io._forced["k6"] = 0                   # expire
    rig.io.tick()
    assert rig.outputs[13] is False


def test_validate():
    io_functions.validate({"k6_function": "ready", "in6_invert": True}, LIMITS)
    with pytest.raises(ValueError):
        io_functions.validate({"k6_function": "pump_stop_x"}, LIMITS)
    with pytest.raises(ValueError):
        io_functions.validate({"in6_function": "ready"}, LIMITS)   # output function on an input
    with pytest.raises(ValueError):
        io_functions.validate({"k1_function": "ready"}, LIMITS)    # valve relay: not programmable


class FakeDrive:
    def __init__(self):
        self.running = False

    def set_running(self, on):
        self.running = on


def test_run_guard_inhibit():
    drive = FakeDrive()
    guard = RunCommandGuard(drive)
    guard.set_running(True)
    assert drive.running
    guard.set_inhibit(True)
    assert not drive.running                   # stops at once
    guard.set_running(True)
    assert not drive.running                   # refused while inhibited
    guard.set_inhibit(False)
    guard.set_running(True)
    assert drive.running
