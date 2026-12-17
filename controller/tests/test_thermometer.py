"""1-Wire DS18B20 oil-temperature reading (io/thermometer.py).

Real failure seen 2026-11-23: with the sensor unplugged, W1Backend raised in
its constructor and ev40-controller crash-looped (35 restarts, no web UI).
A missing or broken sensor must degrade to "no reading" instead.
"""
from __future__ import annotations

import pytest

from ev40ctl.io import thermometer
from ev40ctl.io.thermometer import W1Backend, parse_w1_slave

VALID = "12 01 4b 46 7f ff 0e 10 2c : crc=2c YES\n12 01 4b 46 7f ff 0e 10 2c t=17125\n"
ALL_ZERO = "00 00 00 00 00 00 00 00 00 : crc=00 YES\n00 00 00 00 00 00 00 00 00 t=0\n"
BAD_CRC = "12 01 4b 46 7f ff 0e 10 2c : crc=2c NO\n12 01 4b 46 7f ff 0e 10 2c t=17125\n"


@pytest.fixture
def w1_bus(tmp_path, monkeypatch):
    monkeypatch.setattr(thermometer, "W1_BASE", tmp_path)
    return tmp_path


def plug_sensor(bus, text=VALID, name="28-9d59cb0664ff"):
    dev = bus / name
    dev.mkdir()
    (dev / "w1_slave").write_text(text)
    return dev


class TestParse:
    def test_valid_reading(self):
        assert parse_w1_slave(VALID) == pytest.approx(17.125)

    @pytest.mark.parametrize("text", ["", ALL_ZERO, BAD_CRC, "garbage"])
    def test_invalid_readings_are_none(self, text):
        assert parse_w1_slave(text) is None


class TestW1Backend:
    def test_reads_present_sensor(self, w1_bus):
        plug_sensor(w1_bus)
        assert W1Backend().read_celsius() == pytest.approx(17.125)

    def test_missing_sensor_does_not_raise(self, w1_bus):
        backend = W1Backend()
        assert backend.read_celsius() is None

    def test_sensor_plugged_in_later_is_found(self, w1_bus):
        backend = W1Backend()
        assert backend.read_celsius() is None
        plug_sensor(w1_bus)
        assert backend.read_celsius() == pytest.approx(17.125)

    def test_sensor_removed_after_start_gives_none(self, w1_bus):
        dev = plug_sensor(w1_bus)
        backend = W1Backend()
        (dev / "w1_slave").unlink()
        dev.rmdir()
        assert backend.read_celsius() is None

    def test_make_thermometer_survives_missing_sensor(self, w1_bus):
        th = thermometer.make_thermometer({"backend": "w1", "max_errors": 4, "interval_s": 1})
        try:
            assert th.read() is None
        finally:
            th.stop()
