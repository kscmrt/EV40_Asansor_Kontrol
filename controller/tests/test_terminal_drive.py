"""Terminal-mode adapter and the I2C chips behind it (mock bus)."""
from __future__ import annotations

import pytest

from ev40ctl.drives.terminal import TerminalDrive, TerminalSettings
from ev40ctl.io.i2c_devices import Ads1115, Mcp4725, MockI2cBus, Tca9555


def make(**kw):
    bus = MockI2cBus()
    bus.inputs = 0x01            # fault relay closed = drive healthy (fail-safe default)
    s = TerminalSettings(i2c_backend="mock", **kw)
    d = TerminalDrive(Tca9555(bus), Mcp4725(bus), Ads1115(bus, sleep=lambda _s: None), s,
                      sleep=lambda _s: None)
    return d, bus


def test_expander_powers_up_with_contacts_open_before_outputs_enabled():
    bus = MockI2cBus()
    Tca9555(bus)
    assert bus.regs[(0x20, Tca9555.REG_OUT0)] == 0
    assert bus.regs[(0x20, Tca9555.REG_CFG0)] == 0x00
    assert bus.regs[(0x20, Tca9555.REG_CFG1)] == 0xFF


def test_run_closes_do1_and_stop_opens_it():
    d, bus = make()
    d.set_running(True)
    assert bus.regs[(0x20, Tca9555.REG_OUT0)] & 0x01
    d.set_running(False)
    assert not bus.regs[(0x20, Tca9555.REG_OUT0)] & 0x01


def test_reference_scales_to_ten_volts_at_max_hz():
    d, bus = make(max_hz=60.0)
    d.set_frequency_hz(30.0)
    assert bus.dac_code[0x60] == round(5.0 / 10.0 * 4095)
    d.set_frequency_hz(80.0)              # clamped
    assert bus.dac_code[0x60] == 4095
    assert d.last_hz == 60.0


def test_dac_fast_mode_frame():
    bus = MockI2cBus()
    dac = Mcp4725(bus)
    dac.write_code(0xABC)
    assert bus.dac_code[0x60] == 0xABC


def test_fault_input_blocks_run():
    d, bus = make(fault_input=0, fault_active_high=True)
    bus.inputs = 0x01
    with pytest.raises(RuntimeError):
        d.set_running(True)
    assert not bus.regs[(0x20, Tca9555.REG_OUT0)] & 0x01


def test_fault_active_low_nc_contact():
    d, bus = make(fault_input=1, fault_active_high=False)
    bus.inputs = 0x02           # NC contact closed = healthy
    assert not d.fault_active()
    bus.inputs = 0x00
    assert d.fault_active()


def test_monitor_reads_drive_analog_outputs():
    d, bus = make(hz_monitor_channel=0, hz_monitor_full_scale=50.0,
                  current_monitor_channel=1, current_full_scale_a=20.0)
    bus.ao_loopback = False
    bus.analog_in = [5.0, 2.5, 0, 0]
    m = d.read_monitor()
    assert m["output_hz"] == pytest.approx(25.0, abs=0.05)
    assert m["current_a"] == pytest.approx(5.0, abs=0.05)


def test_monitor_without_feedback_shows_reference_only_while_running():
    d, _ = make()
    d.set_frequency_hz(20.0)
    assert d.read_monitor()["output_hz"] == 0.0
    d.set_running(True)
    assert d.read_monitor()["output_hz"] == 20.0


def test_reset_pulses_do4():
    d, bus = make(reset_output=3)
    d.reset_fault()
    assert not bus.regs[(0x20, Tca9555.REG_OUT0)] & 0x08


def test_no_parameters_in_terminal_mode():
    d, _ = make()
    with pytest.raises(RuntimeError):
        d.write_parameter(1, 2)
    with pytest.raises(RuntimeError):
        d.apply_motor_parameters({})


def test_ads1115_config_word_channel_2():
    bus = MockI2cBus()
    adc = Ads1115(bus, sleep=lambda _s: None)
    adc.read_volts(2)
    assert bus._ads_mux[0x48] == 6
