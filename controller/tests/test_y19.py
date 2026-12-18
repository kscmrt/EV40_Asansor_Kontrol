import time
import pytest
from ev40ctl.io.y19 import Y19Monitor, read_frame
from ev40ctl.io.i2c_devices import Ads1115
from ev40ctl.control.diagnostics import HydraulicHealthMonitor
from ev40ctl.io.adc import PressureSensor


class Bus:
    closed = False
    fault = False

    def write_i2c_block_data(self, addr, reg, data):
        assert addr == 0x49 and reg == 1
        self.ch = (data[0] >> 4) - 12

    def read_i2c_block_data(self, addr, reg, length):
        assert addr == 0x49 and length == 2
        if self.fault:
            raise OSError("NACK")
        if reg == 1:
            return [128, 0]
        return divmod(round([0.25, 0.5, 10*47/147, 24/11][self.ch] / Ads1115.LSB_V), 256)

    def close(self):
        self.closed = True


def test_registers_and_dividers():
    adc = Ads1115(Bus(), address=0x49, divider=1, sleep=lambda _: None)
    assert read_frame(adc) == pytest.approx(
        dict(shunt1_a=.25, shunt2_a=.5, hall_v=10, supply_v=24), abs=.001)


def test_rail_invalidates_frame():
    class Rail:
        def read_volts(self, channel):
            return 3.31 if channel == 2 else 1
    with pytest.raises(ValueError):
        read_frame(Rail())


def test_disabled_no_bus():
    mon = Y19Monitor(False, lambda _: pytest.fail("unexpected bus access"))
    mon.start()
    assert mon.snapshot() == {"state": "disabled"}
    mon.stop()


def test_stale_and_loss_clear_measurements():
    bus = Bus()
    now = [0.]
    mon = Y19Monitor(True, lambda _: bus, lambda: now[0])
    def wait_for(state):
        deadline = time.monotonic() + 3
        while mon.snapshot()["state"] != state:
            assert time.monotonic() < deadline
            time.sleep(.01)
    mon.start()
    try:
        wait_for("ok")
        bus.fault = True
        now[0] = 3
        assert mon.snapshot() == {"state": "stale"}
        wait_for("error")
        assert mon.snapshot() == {"state": "error"}
    finally:
        mon.stop()
    assert bus.closed


def test_supply_warning_hysteresis_and_loss():
    health = HydraulicHealthMonitor()
    def codes(t, v):
        return {w["code"] for w in health.update(t, False, False, 0, 1,
                supply_24v=v, u17_fault=v is None)}
    assert codes(0, 19) == {"low_24v"}
    assert codes(1, None) == {"low_24v", "u17_unavailable"}
    assert codes(2, 20.5) == {"low_24v"}
    assert codes(3, 21) == set()


@pytest.mark.parametrize("samples, expected", [
    ([150, 250], 10.0), ([0, 250], None), ([1023, 250], None),
    ([100, 250], None), ([99, 250], None),
])
def test_reference_requires_valid_samples(samples, expected):
    class Source:
        def read_raw(self):
            return samples.pop(0)

    pressure = PressureSensor(Source(), .1, -10, sample_count=2)
    assert pressure.reference_bar() == expected
