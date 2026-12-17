"""Brand-independent drive layer (ev40ctl.drives): the factory picks an
adapter from inverter.driver, and the Yaskawa adapter must behave exactly
like the code it wraps (modbus/yaskawa.py + control/drive_init.py,
motor_init.py, compensation.py, yaskawa_params.py)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from conftest import FakeBackend
from ev40ctl.control import motor_init
from ev40ctl.control.compensation import C4_01_REGISTER
from ev40ctl.control.drive_init import DRIVE_DEFAULTS
from ev40ctl.drives import Drive, SUPPORTED_DRIVERS, make_drive
from ev40ctl.drives.yaskawa import ENTER_RAM, ENTER_SAVE, YaskawaDrive
from ev40ctl.modbus.yaskawa import YaskawaInverter

MOTOR = {"voltage": 400, "frequency": 50, "current_a": 47, "noload_current_a": 6,
         "resistance_ohm": 1.2, "pole_count": 2, "rpm": 2760, "power_kw": 18.4}


def cfgs(driver="yaskawa", model="ga700"):
    modbus = SimpleNamespace(backend="mock", port="/dev/ttyAMA0", baudrate=115200,
                             parity="N", stopbits=1, timeout_ms=200, local_echo=True)
    inverter = SimpleNamespace(driver=driver, model=model, slave_id=0x1F, on_address=1,
                               on_value=9, value_address=2, retries=2)
    return modbus, inverter


@pytest.fixture
def drive(fake_backend) -> YaskawaDrive:
    inv = YaskawaInverter(fake_backend, 0x1F, 1, 9, 2, 2)
    return YaskawaDrive(inv, model="ga700")


class TestFactory:
    def test_yaskawa_driver_gives_yaskawa_adapter(self):
        d = make_drive(*cfgs())
        assert isinstance(d, YaskawaDrive)
        assert isinstance(d, Drive)

    def test_brand_and_model_exposed(self):
        d = make_drive(*cfgs(model="ga500"))
        assert (d.brand, d.model) == ("yaskawa", "ga500")

    def test_driver_name_is_case_insensitive(self):
        assert isinstance(make_drive(*cfgs(driver="Yaskawa")), YaskawaDrive)

    def test_unknown_driver_lists_supported(self):
        with pytest.raises(ValueError, match="yaskawa"):
            make_drive(*cfgs(driver="acme"))

    def test_supported_drivers_registry(self):
        assert "yaskawa" in SUPPORTED_DRIVERS

    def test_error_callbacks_forwarded(self, fake_backend):
        errors = []
        inv = YaskawaInverter(fake_backend, 0x1F, 1, 9, 2, 2,
                              on_write_error=lambda: errors.append("w"))
        fake_backend.fail_writes = 3
        with pytest.raises(IOError):
            YaskawaDrive(inv).set_running(True)
        assert errors == ["w"]


class TestRunControl:
    def test_running_and_frequency_hit_same_registers(self, drive, fake_backend):
        drive.set_running(True)
        drive.set_frequency_hz(18.06)
        drive.set_running(False)
        assert fake_backend.writes() == [(1, 9), (2, 1806), (1, 0)]

    def test_last_hz_tracks_commanded_frequency(self, drive):
        drive.set_frequency_hz(53.89)
        assert drive.last_hz == pytest.approx(53.89)

    def test_raw_register_access(self, drive, fake_backend):
        fake_backend.regs[0x20] = 0xC004
        assert drive.read_register(0x20) == 0xC004
        drive.write_register(0x030F, 400)
        assert fake_backend.regs[0x030F] == 400


class TestYaskawaSpecifics:
    # Phase 3 appends an ENTER command after each group of parameter writes
    # (see test_yaskawa_fixes.py); everything before it must still match the
    # legacy modules exactly.
    def test_apply_defaults_writes_hydro_defaults_in_order(self, drive, fake_backend):
        drive.apply_defaults()
        written = [a for a, _ in fake_backend.writes()]
        assert written == [a for a, _, _, _ in DRIVE_DEFAULTS] + [ENTER_RAM]

    def test_motor_parameters_match_legacy_module(self, drive, fake_backend):
        legacy = FakeBackend()
        motor_init.apply_motor_parameters(YaskawaInverter(legacy, 0x1F, 1, 9, 2, 2), MOTOR)
        drive.apply_motor_parameters(MOTOR)
        assert fake_backend.writes() == legacy.writes() + [(ENTER_SAVE, 0)]

    def test_autotuning_data_matches_legacy_module(self, drive, fake_backend):
        legacy = FakeBackend()
        motor_init.apply_autotuning_data(YaskawaInverter(legacy, 0x1F, 1, 9, 2, 2), MOTOR)
        drive.apply_autotuning_data(MOTOR)
        assert fake_backend.writes() == legacy.writes() + [(ENTER_SAVE, 0)]

    def test_torque_compensation_writes_c4_01(self, drive, fake_backend):
        drive.set_torque_compensation(120)
        assert fake_backend.writes() == [(C4_01_REGISTER, 120), (ENTER_RAM, 0)]

    @pytest.mark.parametrize("bad", [-1, 251])
    def test_torque_compensation_range_checked(self, drive, fake_backend, bad):
        with pytest.raises(ValueError):
            drive.set_torque_compensation(bad)
        assert fake_backend.writes() == []

    def test_torque_compensation_unverified_write_raises(self, drive, fake_backend):
        # main.py counts err.comm.fail on exactly this failure path.
        fake_backend.clamp[C4_01_REGISTER] = 0
        with pytest.raises(IOError, match="did not verify"):
            drive.set_torque_compensation(120)

    def test_resolve_param_by_label_and_address(self, drive):
        assert drive.resolve_param("C4-01", None) == C4_01_REGISTER
        assert drive.resolve_param(None, "0x20") == 0x20
