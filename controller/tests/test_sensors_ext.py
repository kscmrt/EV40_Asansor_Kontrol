from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ev40ctl.main import sensor_handlers
from ev40ctl.config import Config
from ev40ctl.control.diagnostics import HydraulicHealthMonitor
from ev40ctl.control.io_functions import INPUT_FUNCTIONS, IoFunctions


class FakeExpander:
    def __init__(self, bits: int = 0) -> None:
        self.bits = bits

    def read_inputs(self) -> int:
        return self.bits

    def set_output(self, bit: int, val: bool) -> None:
        pass


def test_sensors_ext_defaults_loaded():
    cfg = Config.load(Path(__file__).resolve().parent.parent / "config" / "controller.yaml")
    assert cfg.sensors_ext["j13_mode"] == "none"
    assert cfg.sensors_ext["j18_mode"] == "encoder"
    assert cfg.sensors_ext["pwm_freq_hz"] == 180
    assert cfg.sensors_ext["can_bitrate"] == 250000


def test_io_a3_monitor_and_oil_level():
    assert "a3_monitor" in INPUT_FUNCTIONS
    assert "oil_level" in INPUT_FUNCTIONS
    exp = FakeExpander(bits=0b11)  # di1=bit 0, di2=bit 1
    eng = IoFunctions(
        cfg={"di1_function": "a3_monitor", "di2_function": "oil_level"},
        limits_cfg={},
        gpio_read=lambda _p: False,
        gpio_write=lambda _p, _v: None,
        expander=exp,
        state={},
        on_pump_stop=lambda _b: None,
        on_drive_reset=lambda: None,
        on_ext_alarm=lambda: None,
    )
    eng.tick()
    snap = eng.snapshot()
    assert snap["a3_monitor_active"] is True
    assert snap["oil_level_low"] is True


def test_siu1_tracking_deviation_and_board_overtemp():
    mon = HydraulicHealthMonitor()
    # Up travel at 20 Hz, drive output stuck at 5 Hz -> SIU-1 after 3.0 s
    mon.update(0.0, True, False, 20.0, 10.0, out_hz=5.0, board_temp_c=45.0)
    assert all(w["code"] != "tracking_deviation" for w in mon.warnings)
    w = mon.update(3.5, True, False, 20.0, 10.0, out_hz=5.0, board_temp_c=72.0)
    codes = {x["code"] for x in w}
    assert "tracking_deviation" in codes
    assert "board_overtemp" in codes

    # Clear when idle & cooled
    w2 = mon.update(5.0, False, False, 0.0, 10.0, out_hz=0.0, board_temp_c=60.0)
    assert w2 == []


def test_zero_point_drift_and_calibration():
    mon = HydraulicHealthMonitor()
    assert mon.calibrate_zero(12.0) == 12.0
    # Drift > 1.5 bar while idle -> zero_point_drift
    w = mon.update(1.0, False, False, 0.0, 14.0)
    assert any(x["code"] == "zero_point_drift" for x in w)
    # Re-calibrate clears warning
    mon.calibrate_zero(14.0)
    assert all(x["code"] != "zero_point_drift" for x in mon.warnings)


@pytest.fixture
def sensors():
    cfg = SimpleNamespace(sensors_ext={"pwm_enabled": True, "pwm_locked": False, "j13_mode": "none"})
    store, pressure, monitor = Mock(), Mock(), Mock()
    read, write, zero = sensor_handlers(cfg, store, pressure, monitor)
    return SimpleNamespace(read=read, write=write, zero=zero, store=store,
                           pressure=pressure, monitor=monitor)


def test_j22_locked_even_with_stale_enabled_config(sensors):
    assert sensors.read() == {"pwm_enabled": False, "pwm_locked": True, "j13_mode": "none"}
    response = sensors.write({"pwm_enabled": True})
    assert response["ok"] is False and "J22" in response["error"]
    sensors.store.update_section.assert_not_called()


def test_j22_remains_off_when_saving_unrelated_settings(sensors):
    result = sensors.write({"j13_mode": "pressure2_4_20ma"})
    assert result["ok"] is True
    section, saved = sensors.store.update_section.call_args.args
    assert section == "sensors_ext"
    assert saved["pwm_enabled"] is False
    assert saved["j13_mode"] == "pressure2_4_20ma"


@pytest.mark.parametrize("failure", [None, OSError("sensor unavailable")])
def test_bad_reference_leaves_existing_offset_untouched(sensors, failure):
    sensors.pressure.reference_bar.return_value = None
    sensors.pressure.reference_bar.side_effect = failure
    response = sensors.zero({})
    assert response["ok"] is False and response["error"]
    sensors.monitor.calibrate_zero.assert_not_called()


def test_valid_reference_is_passed_without_rounding(sensors):
    sensors.pressure.reference_bar.return_value = 8.126
    sensors.monitor.calibrate_zero.return_value = 8.126
    assert sensors.zero({}) == {"ok": True, "zero_offset_bar": 8.13}
    sensors.monitor.calibrate_zero.assert_called_once_with(8.126)
