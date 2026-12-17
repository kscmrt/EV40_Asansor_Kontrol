"""Brand profiles (drives/profiles.py) against the numbers printed in the
manuals (docs/arastirma/). These pin the register map so a typo in a table
shows up here, not on site."""
from __future__ import annotations

import pytest

from ev40ctl.drives.profile import ProfileDrive, ProfileMockBackend, ProfileSettings
from ev40ctl.drives.profiles import PROFILES
from ev40ctl.modbus.yaskawa import ModbusDevice


def make(brand: str, max_hz: float = 50.0, current: float = 10.0):
    p = PROFILES[brand]
    s = ProfileSettings(max_hz=max_hz, motor_current_a=current)
    backend = ProfileMockBackend(p, s)
    drive = ProfileDrive(ModbusDevice(backend, 1, 0), p, s, model="", sleep=lambda _s: None)
    return drive, backend


# --- parameter label -> PDU address, examples printed in the manuals ----------------
@pytest.mark.parametrize("brand,label,address", [
    ("danfoss", "3-41", 3409),      # [DAN-MB §4.1.13] register 3410 -> PDU 3409
    ("danfoss", "1-00", 999),
    ("invt", "P05.05", 0x0505),     # [GD20 §7.4.1]
    ("invt", "P10.01", 0x0A01),
    ("inovance", "F0-16", 0xF010),  # [MD500-PLUS p.692]
    ("inovance", "AC-08", 0xAC08),
    ("inovance", "F3-12", 0xF30C),
    ("inovance", "U0-11", 0x700B),
    ("mitsubishi", "Pr.7", 0x03EE),  # [ME-COM p.266] 41007 -> PDU 1006
    ("fuji", "S05", 0x0705),         # [FJ-AN183 p.4]
    ("fuji", "E15", 0x010F),
    ("fuji", "y14", 0x0E0E),
])
def test_label_addresses_match_manual_examples(brand, label, address):
    assert PROFILES[brand].param_address(label) == address


@pytest.mark.parametrize("brand,bad", [("danfoss", "341"), ("invt", "F0-10"), ("inovance", "P00.01"),
                                       ("mitsubishi", "C4-01"), ("fuji", "Q01")])
def test_label_parsers_reject_other_brands_formats(brand, bad):
    with pytest.raises(ValueError):
        PROFILES[brand].param_address(bad)


# --- run / stop / reference --------------------------------------------------------
@pytest.mark.parametrize("brand,register,run,stop", [
    ("danfoss", 2809, 0x047C, 0x043C),
    ("siemens", 99, 0x047F, 0x047E),
    ("schneider", 8501, 0x0001, 0x0000),
    ("invt", 0x2000, 0x0001, 0x0005),
    ("inovance", 0x2000, 0x0001, 0x0006),   # 0005 would be COAST on Inovance
    ("mitsubishi", 8, 0x0002, 0x0000),
    ("fuji", 0x0706, 0x0001, 0x0000),
])
def test_run_and_stop_words(brand, register, run, stop):
    drive, backend = make(brand)
    drive.set_running(True)
    assert backend.regs[register] == run
    drive.set_running(False)
    assert backend.regs[register] == stop


def test_siemens_leaves_switch_on_inhibit_before_run():
    drive, backend = make("siemens")
    written = []
    orig = backend.write_holding
    backend.write_holding = lambda sl, a, v: (written.append((a, v)), orig(sl, a, v))
    drive.set_running(True)
    assert written == [(99, 0x047E), (99, 0x047F)]


@pytest.mark.parametrize("brand,hz,raw", [
    ("danfoss", 25.0, 0x2000),       # 0x4000 = 100 % of 3-03 (= 50 Hz)
    ("siemens", 50.0, 0x4000),
    ("schneider", 37.5, 375),         # LFR 0.1 Hz
    ("invt", 10.0, 1000),             # 10 Hz = 03E8H [GD20 p.132]
    ("inovance", 35.0, 7000),         # [MD500-PLUS p.694] F0-10 = 50 Hz, 35 Hz -> 7000
    ("mitsubishi", 60.0, 6000),       # H1770 [ME-COM p.261]
    ("fuji", 30.0, 3000),             # [FJ-AN183 p.5]
    ("delta", 50.0, 5000),            # 2001H 0.01 Hz
])
def test_reference_scaling(brand, hz, raw):
    drive, backend = make(brand)
    drive.set_frequency_hz(hz)
    assert backend.regs[PROFILES[brand].ref_register] == raw


@pytest.mark.parametrize("brand", sorted(PROFILES))
def test_mock_output_frequency_follows_reference(brand):
    drive, _ = make(brand)
    drive.set_frequency_hz(40.0)
    drive.set_running(True)
    assert drive.read_monitor()["output_hz"] == pytest.approx(40.0, abs=0.1)
    drive.set_running(False)


# --- fault interlock ---------------------------------------------------------------
@pytest.mark.parametrize("brand", sorted(PROFILES))
def test_run_refused_while_drive_reports_fault(brand):
    p = PROFILES[brand]
    drive, backend = make(brand)
    if p.status_register is not None and p.fault_mask:
        backend.regs[p.status_register] = p.fault_mask
    else:
        assert p.fault_code_register is not None, "profile has no way to see a fault"
        backend.regs[p.fault_code_register] = 0x10
    with pytest.raises(RuntimeError, match="arıza"):
        drive.set_running(True)


def test_fuji_reset_drops_run_before_s14():
    drive, backend = make("fuji")
    written = []
    orig = backend.write_holding
    backend.write_holding = lambda sl, a, v: (written.append((a, v)), orig(sl, a, v))
    drive.reset_fault()
    assert written == [(0x0706, 0), (0x070E, 1)]


def test_delta_c2000_profile_commands_and_addresses():
    drive, backend = make("delta")
    drive.set_frequency_hz(35.0)
    assert backend.regs[0x2001] == 3500
    drive.set_running(True)
    assert backend.regs[0x2000] == 0x0012
    drive.set_running(False)
    assert backend.regs[0x2000] == 0x0001
    drive.reset_fault()
    assert backend.regs[0x2002] == 0x0002
    assert drive.resolve_param("09-01", None) == 0x0901


def test_mitsubishi_has_no_modbus_reset():
    # 40002 gets no reply [ME-COM p.258]; reset is left to the drive panel.
    drive, backend = make("mitsubishi")
    drive.reset_fault()
    assert backend.regs == {}


def test_danfoss_current_is_int32_high_word_first():
    drive, backend = make("danfoss")
    backend.regs[16139], backend.regs[16140] = 0x0001, 0x0000   # 65536 * 0.01 A
    assert drive.read_monitor()["current_a"] == pytest.approx(655.36)


def test_startup_writes_only_the_stop_word():
    # No parameter (EEPROM) writes at boot: only the safe stop command.
    for brand, p in PROFILES.items():
        drive, backend = make(brand)
        written = []
        orig = backend.write_holding
        backend.write_holding = lambda sl, a, v, o=orig, w=written: (w.append((a, v)), o(sl, a, v))
        drive.apply_defaults()
        assert written == list(p.stop), brand
