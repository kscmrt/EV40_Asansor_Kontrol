"""Safety behaviour added after the 2026-12 project review:

- the "fault" action latches: outputs off at once, pump stopped, no table
  actions until every input of the direction is released;
- up and down requested together faults both directions;
- inputs already active at start-up are loaded without running a
  transition, and a motion request found there latches a fault;
- every frequency command is clamped to the drive maximum (E1-04);
- config/counter files are replaced atomically;
- an unreadable TCA9555 keeps a "pump stop" input active (fail-safe);
- the API refuses settings writes while the car moves.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from ev40ctl.api import server as api_server
from ev40ctl.config import Config
from ev40ctl.control import io_functions
from ev40ctl.control.io_functions import IoFunctions
from ev40ctl.control.state_machine import ActionExecutor, Direction
from ev40ctl.drives.limit import FrequencyLimitedDrive, max_frequency_hz
from ev40ctl.fsutil import atomic_write_text

CFG = Config.load(Path(__file__).resolve().parent.parent / "config" / "controller.yaml")
UP, DOWN = CFG.directions["up"], CFG.directions["down"]
U_LOW, U_HIGH, INSP = UP.inputs
D_LOW, D_HIGH, _ = DOWN.inputs


class Rig:
    def __init__(self):
        self.pins: dict[int, bool] = {}
        self.writes: list[tuple[int, bool]] = []
        self.speeds: list[tuple[str, str]] = []
        self.faults: list[tuple[str, str]] = []
        self.ex = ActionExecutor(self.write, lambda p: self.pins.get(p, False),
                                 lambda d, n: self.speeds.append((d, n)), dict(CFG.speeds),
                                 on_fault=lambda d, r: self.faults.append((d, r)))
        self.up = Direction("up", UP, self.ex)
        self.down = Direction("down", DOWN, self.ex)
        self.ex.register_direction(self.up)
        self.ex.register_direction(self.down)

    def write(self, pin, value):
        self.pins[pin] = value
        self.writes.append((pin, value))

    def outputs_off(self, d):
        return all(not self.pins.get(p, False) for p in d.outputs)


def wait(cond, timeout=2.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.005)
    return cond()


def test_fault_combination_latches_and_switches_outputs_off():
    rig = Rig()
    rig.up.changed(U_LOW, True)
    rig.up.changed(U_HIGH, True)
    assert wait(lambda: rig.pins.get(UP.outputs[0]))          # valve opened by the ride
    rig.up.changed(INSP, True)                                # state 7: invalid
    assert wait(lambda: rig.faults)
    assert rig.up.faulted and rig.outputs_off(rig.up)
    assert rig.faults[0][0] == "up"

    n_speeds = len(rig.speeds)
    rig.up.changed(INSP, False)                               # still requested: stays latched
    time.sleep(0.05)
    assert rig.up.faulted and rig.outputs_off(rig.up)
    assert len(rig.speeds) == n_speeds                        # no table actions ran

    rig.up.changed(U_HIGH, False)
    rig.up.changed(U_LOW, False)                              # all released
    assert not rig.up.faulted
    rig.up.changed(U_LOW, True)                               # next ride works again
    # "0-1" first waits up to high_input_timeout_ms (2 s) for the high request
    assert wait(lambda: rig.pins.get(UP.outputs[0]), timeout=4.0)


def test_up_and_down_together_faults_both():
    rig = Rig()
    rig.up.changed(U_LOW, True)
    assert wait(lambda: rig.pins.get(UP.outputs[0]), timeout=4.0)   # after the 2 s wait:high
    rig.down.changed(D_LOW, True)
    assert rig.up.faulted and rig.down.faulted
    assert rig.outputs_off(rig.up) and rig.outputs_off(rig.down)
    assert {d for d, _ in rig.faults} == {"up", "down"}


def test_shared_inspection_input_is_not_a_conflict():
    rig = Rig()
    rig.up.changed(INSP, True)
    rig.down.changed(INSP, True)
    rig.up.changed(U_LOW, True)                               # inspection ride up
    assert not rig.up.faulted and not rig.down.faulted


def test_startup_sync_motion_request_latches():
    rig = Rig()
    rig.pins[U_LOW] = True
    rig.up.sync_initial(lambda p: rig.pins.get(p, False))
    assert rig.up.state == 1 and rig.up.faulted
    rig.up.changed(U_HIGH, True)                              # ignored while latched
    assert rig.speeds == []
    rig.up.changed(U_HIGH, False)
    rig.up.changed(U_LOW, False)
    assert not rig.up.faulted


def test_startup_sync_inspection_only_is_not_a_fault():
    rig = Rig()
    rig.pins[INSP] = True
    rig.up.sync_initial(lambda p: rig.pins.get(p, False))
    assert rig.up.state == 4 and not rig.up.faulted


class FakeDrive:
    def __init__(self):
        self.hz: list[float] = []
        self.last_hz = 0.0

    def set_frequency_hz(self, hz):
        self.hz.append(hz)
        self.last_hz = hz


def test_frequency_clamped_to_drive_max():
    drive = FakeDrive()
    limited = FrequencyLimitedDrive(drive, lambda: 50.0)
    limited.set_frequency_hz(64.6)          # site test 2026-12-11: E1-04 = 50 Hz
    limited.set_frequency_hz(-3.0)
    limited.set_frequency_hz(30.0)
    assert drive.hz == [50.0, 0.0, 30.0]
    assert limited.last_hz == 30.0          # other attributes pass through
    limited.last_hz = 0.0                   # and can be set through the wrapper
    assert drive.last_hz == 0.0


def test_max_frequency_source():
    class C:
        limits = {"max_frequency_hz": None}
        motor = {"frequency": 60}
    assert max_frequency_hz(C) == 60.0
    C.limits = {"max_frequency_hz": 50.0}
    assert max_frequency_hz(C) == 50.0
    C.limits, C.motor = {}, {}
    assert max_frequency_hz(C) == 50.0


def test_atomic_write_keeps_old_file_on_error(tmp_path):
    target = tmp_path / "controller.yaml"
    atomic_write_text(target, "old: 1\n")

    with pytest.raises(TypeError):
        atomic_write_text(target, 123)        # write fails midway
    assert target.read_text() == "old: 1\n"
    assert [p.name for p in tmp_path.iterdir()] == ["controller.yaml"]   # no temp left
    atomic_write_text(target, "new: 2\n")
    assert target.read_text() == "new: 2\n"


class BrokenTca:
    def __init__(self):
        self.broken = True

    def read_inputs(self):
        if self.broken:
            raise OSError("I2C NACK")
        return 0

    def set_output(self, bit, value):
        pass


def test_unreadable_tca_counts_pump_stop_active(monkeypatch):
    monkeypatch.setattr(io_functions, "TCA_RETRY_S", 0.0)
    limits = {"alarm1_pin": 20, "alarm2_pin": 21}
    tca = BrokenTca()
    calls: list[bool] = []
    tca_inputs = [c for c in io_functions.channels(limits) if c.bus == "tca" and c.kind == "input"]
    if not tca_inputs:
        pytest.skip("no TCA input channels")
    cfg = {**io_functions.defaults(limits), f"{tca_inputs[0].id}_function": "pump_stop"}
    io = IoFunctions(cfg, limits, lambda p: False, lambda p, v: None, tca,
                     state={}, on_pump_stop=calls.append, on_drive_reset=lambda: None,
                     on_ext_alarm=lambda: None)
    io.tick()
    assert io.pump_stop_active and calls == [True]
    tca.broken = False                       # bus recovers: retried, input reads normal
    io.tick()
    assert not io.pump_stop_active and calls == [True, False]
    assert io.available(tca_inputs[0])       # not disabled for good


@pytest.fixture
def api():
    state = {"idle": False, "updates": []}
    srv = api_server.start_server(
        "127.0.0.1", 0, lambda: {"ok": True},
        config_provider=lambda: {}, config_update_handler=state["updates"].append,
        section_getter=lambda n: {}, section_updater=lambda n, d: state["updates"].append(d),
        extra_routes={"POST": {"/data/params/read": lambda d: {"ok": True}}},
        write_guard=lambda path: None if path == "/data/params/read" or state["idle"] else "moving")
    yield f"http://127.0.0.1:{srv.server_address[1]}", state
    srv.shutdown()


def post(url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=3) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def test_api_refuses_writes_while_moving(api):
    base, state = api
    assert post(base + "/data/curve", {"acc_time_s": 3}) == 409
    assert post(base + "/config", {"speeds": {}}) == 409
    assert post(base + "/data/params/read", {"label": "E1-04"}) == 200   # read allowed
    assert state["updates"] == []
    state["idle"] = True
    assert post(base + "/data/curve", {"acc_time_s": 3}) == 200
    assert len(state["updates"]) == 1
