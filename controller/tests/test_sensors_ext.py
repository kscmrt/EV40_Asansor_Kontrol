from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ev40ctl.config import Config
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
