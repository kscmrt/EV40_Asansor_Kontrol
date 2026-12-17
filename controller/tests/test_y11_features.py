"""Tests for Y11 features: OledDisplay, BuzzerController, adc_to_v24, and low_24v."""
from __future__ import annotations

from ev40ctl.control.diagnostics import (
    BUZZER_TCA_BIT,
    BuzzerController,
    HydraulicHealthMonitor,
    adc_to_v24,
)
from ev40ctl.io.oled import OledDisplay, PAGES, WIDTH


class _MockOledBus:
    def __init__(self, fail_on_write: bool = False) -> None:
        self.fail_on_write = fail_on_write
        self.cmd_writes: list[tuple[int, list[int]]] = []
        self.data_writes: list[tuple[int, list[int]]] = []

    def write_i2c_block_data(self, addr: int, reg: int, data: list[int]) -> None:
        if self.fail_on_write:
            raise OSError("I2C bus error")
        if reg == 0x00:
            self.cmd_writes.append((addr, list(data)))
        elif reg == 0x40:
            self.data_writes.append((addr, list(data)))

    def write_byte_data(self, addr: int, reg: int, value: int) -> None:
        self.write_i2c_block_data(addr, reg, [value])


def test_oled_display_init_and_render_status():
    bus = _MockOledBus()
    oled = OledDisplay(bus, addr=0x3C)

    assert oled.enabled is True
    init_cmds = [b for _, chunk in bus.cmd_writes for b in chunk]
    assert 0xAE in init_cmds  # display off
    assert 0xAF in init_cmds  # display on

    bus.cmd_writes.clear()
    bus.data_writes.clear()

    ok = oled.render_status(
        hz=35.0,
        pressure_bar=18.5,
        temp_c=42.3,
        direction="UP",
        warning="LOW 24V",
    )
    assert ok is True

    # 8 pages, each page sets page address + 128 bytes of pixel data
    page_cmds = [chunk for _, chunk in bus.cmd_writes if chunk and (chunk[0] & 0xF0) == 0xB0]
    assert len(page_cmds) == PAGES
    total_data_bytes = sum(len(chunk) for _, chunk in bus.data_writes)
    assert total_data_bytes == WIDTH * PAGES
    # Non-zero pixels were rendered
    assert any(b != 0 for _, chunk in bus.data_writes for b in chunk)


def test_oled_display_none_bus_and_oserror():
    oled_none = OledDisplay(None)
    assert oled_none.enabled is False
    assert oled_none.render_status(0.0, 0.0, None, "IDLE") is False

    # OSError during init
    oled_fail_init = OledDisplay(_MockOledBus(fail_on_write=True))
    assert oled_fail_init.enabled is False
    assert oled_fail_init.render_status(0.0, 0.0, None, "IDLE") is False

    # OSError during render_status
    bus = _MockOledBus()
    oled = OledDisplay(bus)
    assert oled.enabled is True
    bus.fail_on_write = True
    assert oled.render_status(25.0, 12.0, 30.0, "DOWN") is False
    assert oled.enabled is False


def test_buzzer_controller_idempotent_state_tracking():
    calls: list[tuple[int, bool]] = []
    buzzer = BuzzerController(lambda bit, state: calls.append((bit, state)))

    assert BUZZER_TCA_BIT == 4
    assert buzzer.active is False

    # Initial False does not trigger redundant write
    buzzer.beep_fault(False)
    assert calls == []

    buzzer.beep_fault(True)
    buzzer.beep_fault(True)
    assert calls == [(4, True)]
    assert buzzer.active is True

    buzzer.beep_fault(False)
    buzzer.beep_fault(False)
    assert calls == [(4, True), (4, False)]
    assert buzzer.active is False


def test_adc_to_v24_conversion():
    # 24.0 V through 100k / 10k divider -> 2.1818 V -> ~2708 counts on 12-bit 3.3 V ADC
    assert abs(adc_to_v24(2708) - 24.0) < 0.05
    assert adc_to_v24(0) == 0.0


def test_hydraulic_monitor_low_24v_hysteresis():
    mon = HydraulicHealthMonitor()

    # Normal 24 V -> no warning
    assert mon.update(0.0, False, False, 0.0, 10.0, supply_24v=24.0) == []

    # 20.5 V before trigger -> no warning (hysteresis band)
    assert mon.update(1.0, False, False, 0.0, 10.0, supply_24v=20.5) == []

    # Drops below 20.0 V -> triggers low_24v
    w = mon.update(2.0, False, False, 0.0, 10.0, supply_24v=19.8)
    assert [item["code"] for item in w] == ["low_24v"]

    # Rises to 20.5 V -> keeps low_24v (hysteresis)
    w_keep = mon.update(3.0, False, False, 0.0, 10.0, supply_24v=20.5)
    assert [item["code"] for item in w_keep] == ["low_24v"]

    # Rises to >= 21.0 V -> clears low_24v
    assert mon.update(4.0, False, False, 0.0, 10.0, supply_24v=21.0) == []
