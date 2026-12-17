"""Behavioural contract every registered drive adapter must satisfy.

Runs against each name in SUPPORTED_DRIVERS through make_drive() with the
mock Modbus backend, so a new brand is covered as soon as it is registered.
(`isinstance(d, Drive)` only checks that members exist, not behaviour.)
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from ev40ctl.drives import SUPPORTED_DRIVERS, make_drive


def cfgs(driver):
    modbus = SimpleNamespace(backend="mock", port="", baudrate=115200, parity="N",
                             stopbits=1, timeout_ms=200, local_echo=False)
    inverter = SimpleNamespace(driver=driver, model="test", slave_id=1, on_address=1,
                               on_value=9, value_address=2, retries=0)
    return modbus, inverter


@pytest.fixture(params=SUPPORTED_DRIVERS)
def drive(request):
    return make_drive(*cfgs(request.param))


def test_identifies_itself(drive, request):
    assert drive.brand == request.node.callspec.params["drive"]
    assert drive.model == "test"


def test_last_hz_follows_commanded_frequency(drive):
    assert drive.last_hz == 0.0
    drive.set_frequency_hz(25.5)
    assert drive.last_hz == pytest.approx(25.5)


def test_run_stop_does_not_raise(drive):
    drive.set_running(True)
    drive.set_running(False)


def test_torque_compensation_rejects_negative(drive):
    with pytest.raises(ValueError):
        drive.set_torque_compensation(-1)


def test_apply_defaults_on_mock(drive):
    drive.apply_defaults()


@pytest.mark.parametrize("persist", [True, False])
def test_commit_params_does_not_raise(drive, persist):
    drive.commit_params(persist=persist)


def test_write_parameter_lands(drive):
    if not getattr(drive, "has_parameters", True):
        pytest.skip("adapter has no drive parameters")
    drive.write_parameter(0x0215, 42)
    assert drive.read_register(0x0215) == 42


def test_read_monitor_returns_si_values(drive):
    drive.set_frequency_hz(25.0)
    monitor = drive.read_monitor()
    assert set(monitor) == {"output_hz", "current_a"}
    assert all(isinstance(v, float) for v in monitor.values())


def test_resolve_numeric_address(drive):
    if not getattr(drive, "has_parameters", True):
        pytest.skip("adapter has no drive parameters")
    assert drive.resolve_param(None, "0x20") == 0x20
