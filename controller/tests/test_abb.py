"""ABB ACS580 adapter: addressing, state machine, scaling (manual-derived,
no real drive yet)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from ev40ctl.drives import abb, make_drive
from ev40ctl.drives.abb import (CW_READY, CW_RUN, REG_CONTROL_WORD, REG_REFERENCE_1,
                                REG_STATUS_WORD, AbbDrive, AbbMockBackend, param16, param32)
from ev40ctl.modbus.yaskawa import ModbusDevice


def drive(scaling=50.0, backend=None, **kw):
    backend = backend or AbbMockBackend(scaling)
    dev = ModbusDevice(backend, slave_id=1, retries=0)
    return AbbDrive(dev, frequency_scaling_hz=scaling, sleep=lambda s: None, **kw), backend


# --- addressing (manual p. 442 examples) -------------------------------------

def test_param16_matches_manual_example():
    # 22.80 -> register 402280 -> PDU 402280 - 400001
    assert param16(22, 80) == 402280 - 400001


def test_param32_matches_manual_example():
    # 22.80 -> register 424560
    assert param32(22, 80) == 424560 - 400001


@pytest.mark.parametrize("group,index", [(0, 1), (100, 1), (1, 0), (1, 100)])
def test_param_range_rejected(group, index):
    with pytest.raises(ValueError):
        param16(group, index)


def test_known_addresses():
    assert abb.P_SAVE == 409607 - 400001           # 96.07
    assert abb.P_OUTPUT_FREQUENCY_32 == 420212 - 400001  # 01.06
    assert abb.P_MOTOR_CURRENT_32 == 420214 - 400001     # 01.07


def test_resolve_param():
    d, _ = drive()
    assert d.resolve_param("28.72", None) == param16(28, 72)
    assert d.resolve_param(None, "0x10") == 16
    assert d.resolve_param(None, "2000") == 2000
    with pytest.raises(ValueError):
        d.resolve_param("C4-01", None)
    with pytest.raises(ValueError):
        d.resolve_param(None, None)


# --- run control ---------------------------------------------------------------

def test_start_from_power_up_goes_through_ready_then_run():
    d, be = drive()
    assert be.read_holding(1, REG_STATUS_WORD) & abb.SW_SWC_ON_INHIB  # power-up state
    d.set_running(True)
    assert be.read_holding(1, REG_CONTROL_WORD) == CW_RUN
    assert be.read_holding(1, REG_STATUS_WORD) & abb.SW_RDY_REF


def test_stop_parks_in_ready_and_next_start_needs_no_wait():
    d, be = drive()
    d.set_running(True)
    d.set_running(False)
    assert be.read_holding(1, REG_CONTROL_WORD) == CW_READY
    writes = []
    orig = be.write_holding
    be.write_holding = lambda s, a, v: (writes.append((a, v)), orig(s, a, v))
    d.set_running(True)
    assert writes == [(REG_CONTROL_WORD, CW_RUN)]


class StuckBackend(AbbMockBackend):
    """Drive that never leaves SWITCH-ON INHIBITED (e.g. run enable missing)."""

    def write_holding(self, slave, address, value):
        self._regs[address] = value


def test_start_times_out_if_drive_never_ready():
    t = [0.0]
    be = StuckBackend()
    dev = ModbusDevice(be, slave_id=1, retries=0)
    d = AbbDrive(dev, sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0])
    with pytest.raises(IOError, match="READY TO SWITCH ON"):
        d.set_running(True)
    assert be.read_holding(1, REG_CONTROL_WORD) == CW_READY  # never sent RUN


def test_start_refused_when_tripped():
    be = StuckBackend()
    be._regs[REG_STATUS_WORD] = abb.SW_TRIPPED
    d, _ = drive(backend=be)
    with pytest.raises(RuntimeError, match="fault"):
        d.set_running(True)


# --- reference / monitoring ------------------------------------------------------

@pytest.mark.parametrize("scaling,hz,raw", [(50.0, 50.0, 20000), (50.0, 25.0, 10000),
                                            (60.0, 30.0, 10000), (50.0, 0.0, 0)])
def test_reference_scaling(scaling, hz, raw):
    d, be = drive(scaling)
    d.set_frequency_hz(hz)
    assert be.read_holding(1, REG_REFERENCE_1) == raw
    assert d.last_hz == hz


def test_reference_clamped_to_int16():
    d, be = drive(50.0)
    d.set_frequency_hz(200.0)   # 80000 raw -> clamp
    assert be.read_holding(1, REG_REFERENCE_1) == 32767


def test_monitor_reads_32bit_lo_hi():
    d, be = drive(50.0)
    d.set_running(True)
    d.set_frequency_hz(40.0)
    mon = d.read_monitor()
    assert mon["output_hz"] == pytest.approx(40.0)
    assert mon["current_a"] == pytest.approx(30.0)


def test_monitor_signed_frequency():
    d, be = drive()
    be._set32(abb.P_OUTPUT_FREQUENCY_32, -1234)
    assert d.read_monitor()["output_hz"] == pytest.approx(-12.34)


def test_monitor_value_above_16_bits():
    d, be = drive()
    be._set32(abb.P_MOTOR_CURRENT_32, 70000)   # 700.00 A: needs the high word
    assert d.read_monitor()["current_a"] == pytest.approx(700.0)


# --- parameters --------------------------------------------------------------------

def test_apply_defaults_writes_list_and_parks_ready():
    d, be = drive(60.0)
    d.apply_defaults()
    assert be.read_holding(1, param16(20, 1)) == 14    # Embedded fieldbus
    assert be.read_holding(1, param16(28, 11)) == 8    # EFB ref1
    assert be.read_holding(1, param16(46, 2)) == 600   # 60.0 Hz, FbEq16 10 = 1 Hz
    assert be.read_holding(1, param16(28, 72)) == 0
    assert be.read_holding(1, REG_CONTROL_WORD) == CW_READY


def test_apply_defaults_abort():
    d, be = drive()
    calls = iter([False, False, True])
    with pytest.raises(RuntimeError, match="aborted"):
        d.apply_defaults(abort=lambda: next(calls))
    assert be.read_holding(1, param16(28, 11)) == 0    # third entry never written


def test_motor_parameters_32bit_and_saved():
    d, be = drive()
    d.apply_motor_parameters({"current_a": 22.5, "voltage": 400, "frequency": 50,
                              "rpm": 2900, "power_kw": 11, "pole_count": 2})
    def r32(a):
        return be.read_holding(1, a) | (be.read_holding(1, a + 1) << 16)
    assert r32(param32(99, 6)) == 225       # FbEq32 10 = 1 A
    assert r32(param32(99, 7)) == 4000      # 10 = 1 V
    assert r32(param32(99, 8)) == 5000      # 100 = 1 Hz
    assert r32(param32(99, 9)) == 2900
    assert r32(param32(99, 10)) == 1100     # 100 = 1 kW
    assert be._regs.get(abb.P_SAVE) == 0    # save was triggered and completed


def test_commit_without_persist_writes_nothing():
    d, be = drive()
    d.commit_params(persist=False)
    assert abb.P_SAVE not in be._regs


def test_autotuning_data_not_supported():
    d, _ = drive()
    with pytest.raises(RuntimeError, match="99.13"):
        d.apply_autotuning_data({})


def test_torque_compensation_never_writes():
    d, be = drive()
    before = dict(be._regs)
    d.set_torque_compensation(120)
    assert be._regs == before
    with pytest.raises(ValueError):
        d.set_torque_compensation(300)


def test_param_limits_from_rating():
    d, _ = drive(rated_current_a=25.0)
    assert d.param_limits()["motor"]["current_a"].max == 50.0
    d2, _ = drive()
    assert d2.param_limits() == {}


def test_make_drive_selects_abb_with_mock():
    modbus = SimpleNamespace(backend="mock", port="", baudrate=115200, parity="N",
                             stopbits=1, timeout_ms=200, local_echo=False)
    inv = SimpleNamespace(driver="ABB", model="acs580", slave_id=1, on_address=1,
                          on_value=9, value_address=2, retries=0, frequency_scaling_hz=50.0)
    d = make_drive(modbus, inv)
    assert d.brand == "abb"
    d.set_running(True)
    d.set_frequency_hz(10.0)
    assert d.read_monitor()["output_hz"] == pytest.approx(10.0)
