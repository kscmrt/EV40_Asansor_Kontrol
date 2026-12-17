"""Bring-up tool (ev40ctl.kart_testi) against the mock I2C bus."""
from __future__ import annotations

import pytest

from ev40ctl import kart_testi
from ev40ctl.io.i2c_devices import Ads1115, Mcp4725, MockI2cBus


def quiet(*_a, **_k):
    pass


@pytest.mark.parametrize("error", [1.0, 0.98, 1.03])
def test_ao_calibration_recovers_the_gain_error(error):
    bus = MockI2cBus()
    bus.ao_gain_error = error
    dac, adc = Mcp4725(bus), Ads1115(bus, sleep=quiet)
    cal = kart_testi.calibrate_ao(dac, adc, sleep=quiet)
    assert cal["ok"]
    assert cal["gain_correction"] == pytest.approx(1 / error, abs=0.002)
    # with the suggested correction the readback matches the request
    dac.gain_correction = cal["gain_correction"]
    dac.write_volts(5.0)
    assert adc.read_volts(2) == pytest.approx(5.0, abs=0.01)


def test_calibration_leaves_ao_at_zero_and_keeps_old_correction():
    bus = MockI2cBus()
    dac, adc = Mcp4725(bus, gain_correction=1.01), Ads1115(bus, sleep=quiet)
    kart_testi.calibrate_ao(dac, adc, sleep=quiet)
    assert dac.code == 0 and dac.gain_correction == 1.01


def test_gross_error_is_reported_as_fault():
    bus = MockI2cBus()
    bus.ao_gain_error = 0.5          # e.g. wrong op-amp gain resistor
    cal = kart_testi.calibrate_ao(Mcp4725(bus), Ads1115(bus, sleep=quiet), sleep=quiet)
    assert not cal["ok"]


def test_run_passes_on_healthy_board_and_opens_all_contacts():
    bus = MockI2cBus()
    lines = []
    assert kart_testi.run(bus, outputs=True, sleep=quiet, out=lines.append)
    assert bus.regs[(0x20, 0x02)] == 0          # TCA9555 OUT0: all contacts open
    assert lines[-1] == "SONUÇ: GEÇTİ"


class IsolatedSideDead(MockI2cBus):
    def read_byte_data(self, addr, reg):
        if addr in (0x48, 0x60):
            raise OSError(121, "Remote I/O error")
        return super().read_byte_data(addr, reg)


def test_missing_isolated_side_fails_and_skips_analog():
    lines = []
    assert not kart_testi.run(IsolatedSideDead(), outputs=False, sleep=quiet, out=lines.append)
    assert any("Yalıtımlı taraf yanıt vermiyor" in l for l in lines)
