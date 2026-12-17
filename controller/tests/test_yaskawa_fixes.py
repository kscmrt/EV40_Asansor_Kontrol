"""Phase-3 Yaskawa fixes, each backed by a reading from the real GA700
(2026-11-23):

- H5-11 = 0 on the drive: Modbus parameter writes only take effect after an
  ENTER command (0x0910 = apply in RAM, 0x0900 = also save to EEPROM). The
  controller never sent one, so its startup defaults were never applied.
- ENTER registers are write-only: reading them back fails, so they must be
  written without the usual read-back verification.
- E1-04/E1-06 read back 600/500 for 60/50 Hz -> 0.1 Hz units, not 0.01 Hz
  (writing 50 Hz as 5000 would have set E1-04, the frequency ceiling, to
  500 Hz).
- E2-01 read back 470 for the 47 A nameplate -> this drive size uses 0.1 A;
  smaller GA700/GA500 sizes use 0.01 A, so the unit is configurable.
"""
from __future__ import annotations

import pytest

from ev40ctl.control.compensation import C4_01_REGISTER
from ev40ctl.drives.yaskawa import ENTER_RAM, ENTER_SAVE, YaskawaDrive
from ev40ctl.modbus.yaskawa import YaskawaInverter

MOTOR = {"voltage": 400, "frequency": 50, "current_a": 47, "noload_current_a": 11.7,
         "resistance_ohm": 1.2, "pole_count": 2, "rpm": 2760}

E1_04, E1_06 = 0x303, 0x305
E2_01, E2_03 = 0x30E, 0x310
T1_04, T1_05 = 0x704, 0x705


def make(backend, current_unit_a=0.1) -> YaskawaDrive:
    return YaskawaDrive(YaskawaInverter(backend, 0x1F, 1, 9, 2, 2),
                        model="ga700", current_unit_a=current_unit_a)


def reads_of(backend, address):
    return [c for c in backend.calls if c[0] == "read" and c[2] == address]


class TestEnter:
    def test_enter_registers(self):
        assert (ENTER_SAVE, ENTER_RAM) == (0x0900, 0x0910)

    def test_defaults_are_applied_with_ram_enter(self, fake_backend):
        make(fake_backend).apply_defaults()
        assert fake_backend.writes()[-1] == (ENTER_RAM, 0)

    def test_motor_parameters_are_saved(self, fake_backend):
        make(fake_backend).apply_motor_parameters(MOTOR)
        assert fake_backend.writes()[-1] == (ENTER_SAVE, 0)

    def test_autotuning_data_is_saved(self, fake_backend):
        make(fake_backend).apply_autotuning_data(MOTOR)
        assert fake_backend.writes()[-1] == (ENTER_SAVE, 0)

    def test_torque_compensation_applied_in_ram_only(self, fake_backend):
        # C4-01 changes on every ride: never wear the EEPROM with it.
        make(fake_backend).set_torque_compensation(120)
        assert fake_backend.writes() == [(C4_01_REGISTER, 120), (ENTER_RAM, 0)]

    @pytest.mark.parametrize("persist,register", [(True, ENTER_SAVE), (False, ENTER_RAM)])
    def test_commit_params(self, fake_backend, persist, register):
        make(fake_backend).commit_params(persist=persist)
        assert fake_backend.writes() == [(register, 0)]

    @pytest.mark.parametrize("register", [ENTER_SAVE, ENTER_RAM])
    def test_enter_is_not_read_back(self, fake_backend, register):
        fake_backend.fail_reads = 99  # the real drive rejects reads of these
        make(fake_backend).write_register(register, 0)
        assert reads_of(fake_backend, register) == []
        assert fake_backend.writes() == [(register, 0)]

    def test_enter_write_failure_still_raises(self, fake_backend):
        fake_backend.fail_writes = 3
        with pytest.raises(IOError):
            make(fake_backend).commit_params(persist=True)

    def test_failed_enter_after_c4_01_does_not_raise(self, fake_backend):
        # C4-01 is written mid-ride: a failed RAM ENTER must not abort the
        # ride's speed command (it is still counted via on_write_error).
        errors = []
        drive = YaskawaDrive(YaskawaInverter(fake_backend, 0x1F, 1, 9, 2, 0,
                                             on_write_error=lambda: errors.append("w")),
                             current_unit_a=0.1)
        original = fake_backend.write_holding

        def fail_enter(slave, address, value):
            if address == ENTER_RAM:
                raise IOError("simulated")
            original(slave, address, value)

        fake_backend.write_holding = fail_enter
        drive.set_torque_compensation(120)
        assert fake_backend.regs[C4_01_REGISTER] == 120
        assert errors == ["w"]

    @pytest.mark.parametrize("register", [ENTER_SAVE, ENTER_RAM])
    def test_enter_register_only_accepts_zero(self, fake_backend, register):
        with pytest.raises(ValueError):
            make(fake_backend).write_parameter(register, 5)
        assert fake_backend.writes() == []

    def test_normal_parameter_write_still_verified(self, fake_backend):
        make(fake_backend).write_register(0x030F, 400)
        assert reads_of(fake_backend, 0x030F)


class TestAbortableDefaults:
    """Background re-apply (drive came back) must stop as soon as a ride
    starts -- checked before every register, and no ENTER for a partial set."""

    def test_abort_stops_before_next_register_and_skips_enter(self, fake_backend):
        calls = {"n": 0}

        def abort():
            calls["n"] += 1
            return calls["n"] > 3  # a ride starts after 3 registers

        with pytest.raises(RuntimeError, match="aborted"):
            make(fake_backend).apply_defaults(abort=abort)
        writes = fake_backend.writes()
        assert len(writes) == 3
        assert (ENTER_RAM, 0) not in writes

    def test_no_abort_applies_everything(self, fake_backend):
        make(fake_backend).apply_defaults(abort=lambda: False)
        assert fake_backend.writes()[-1] == (ENTER_RAM, 0)


class TestUnits:
    def test_frequency_parameters_in_tenths_of_hz(self, fake_backend):
        make(fake_backend).apply_motor_parameters(MOTOR)
        regs = fake_backend.regs
        assert (regs[E1_04], regs[E1_06]) == (500, 500)

    def test_autotune_base_frequency_in_tenths_of_hz(self, fake_backend):
        make(fake_backend).apply_autotuning_data(MOTOR)
        assert fake_backend.regs[T1_05] == 500

    def test_current_in_tenths_of_amp_for_this_drive(self, fake_backend):
        make(fake_backend, current_unit_a=0.1).apply_motor_parameters(MOTOR)
        assert (fake_backend.regs[E2_01], fake_backend.regs[E2_03]) == (470, 117)

    def test_current_in_hundredths_for_small_drives(self, fake_backend):
        make(fake_backend, current_unit_a=0.01).apply_motor_parameters(MOTOR)
        assert fake_backend.regs[E2_01] == 4700

    def test_autotune_current_uses_same_unit(self, fake_backend):
        make(fake_backend, current_unit_a=0.1).apply_autotuning_data(MOTOR)
        assert fake_backend.regs[T1_04] == 470

    @pytest.mark.parametrize("bad", [0, -0.1, 1.0])
    def test_invalid_current_unit_rejected(self, fake_backend, bad):
        with pytest.raises(ValueError):
            make(fake_backend, current_unit_a=bad)
