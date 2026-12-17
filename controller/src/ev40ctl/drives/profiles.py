"""Modbus RTU profiles for the brands without a dedicated adapter.

Every number below is cited from the manufacturer documents summarised in
docs/arastirma/ (file and manual references in brackets). NONE of these is
tested on a real drive yet: catalog.py marks them "untested", and the
installer verifies read-only first (monitor page) before the first ride.

Policy shared by all profiles:
  - The controller writes ONLY the control word and the frequency reference
    (both RAM / process data in every manual read). Start-up `defaults` are
    deliberately empty: communication, command/reference source, ramps
    (minimum), stop mode and comm-loss trip are set once on the drive's
    keypad, from the checklist in catalog.py. This avoids any cyclic or
    boot-time EEPROM write (Fuji and INVT store Modbus parameter writes in
    EEPROM; Danfoss/Schneider/Siemens only with an extra save command).
  - Motor nameplate and auto-tuning are done on the drive's keypad.

PDU addresses (0-based, what goes on the wire) are used throughout.
"""
from __future__ import annotations

import re

from ev40ctl.drives.profile import Monitor, Profile

DOCS = "docs/arastirma/"


# ------------------------------------------------------------------ label parsers
def _danfoss_address(label: str) -> int:
    """'3-41' -> parameter 341 -> register 3410 -> PDU 3409 [DAN-MB §4.1.13]."""
    m = re.fullmatch(r"(\d{1,2})-(\d{2})", label)
    if not m:
        raise ValueError(f"Danfoss parametresi 3-41 biçiminde olmalı, verilen {label!r}")
    return (int(m.group(1)) * 100 + int(m.group(2))) * 10 - 1


def _invt_address(label: str) -> int:
    """'P00.06' -> 0x0006, 'P14.04' -> 0x0E04 [GD20 §7.4.1 p.131]."""
    m = re.fullmatch(r"[Pp]?(\d{2})\.(\d{2})", label)
    if not m:
        raise ValueError(f"INVT parametresi P00.06 biçiminde olmalı, verilen {label!r}")
    return int(m.group(1)) << 8 | int(m.group(2))


def _inovance_address(label: str) -> int:
    """'F0-10' -> 0xF00A, 'A0-05' -> 0xA005, 'U0-04' -> 0x7004 (MD500-PLUS
    Software Guide 19011580 A04, p.692-693)."""
    m = re.fullmatch(r"([FfAaUu])([0-9A-Fa-f])-(\d{2})", label)
    if not m:
        raise ValueError(f"Inovance parametresi F0-10 biçiminde olmalı, verilen {label!r}")
    group = {"F": 0xF0, "A": 0xA0, "U": 0x70}[m.group(1).upper()] | int(m.group(2), 16)
    return group << 8 | int(m.group(3))


def _mitsubishi_address(label: str) -> int:
    """'Pr.7' -> register 41007 -> PDU 1006 [ME-COM p.266]."""
    m = re.fullmatch(r"(?:[Pp]r\.?)?\s*(\d{1,4})", label)
    if not m:
        raise ValueError(f"Mitsubishi parametresi Pr.7 biçiminde olmalı, verilen {label!r}")
    return 41000 + int(m.group(1)) - 40001


_FUJI_GROUPS = {"F": 0x00, "E": 0x01, "C": 0x02, "P": 0x03, "H": 0x04, "A": 0x05, "O": 0x06,
                "S": 0x07, "M": 0x08, "R": 0x0A, "J": 0x0D, "Y": 0x0E, "W": 0x0F, "X": 0x10,
                "Z": 0x11, "B": 0x12, "D": 0x13}


def _fuji_address(label: str) -> int:
    """'F07' -> 0x0007, 'S05' -> 0x0705 [FJ-AN183 p.4]."""
    m = re.fullmatch(r"([A-Za-z])(\d{2})", label)
    if not m or m.group(1).upper() not in _FUJI_GROUPS:
        raise ValueError(f"Fuji fonksiyon kodu F07 biçiminde olmalı, verilen {label!r}")
    return _FUJI_GROUPS[m.group(1).upper()] << 8 | int(m.group(2))


def _delta_address(label: str) -> int:
    """'01-00' -> 0x0100, '09-01' -> 0x0901 (Delta C2000 / C2000 Plus / MS300)."""
    m = re.fullmatch(r"(\d{2})-(\d{2})", label.strip())
    if not m:
        raise ValueError(f"Delta parametresi 01-00 biçiminde olmalı, verilen {label!r}")
    group, param = int(m.group(1)), int(m.group(2))
    if not (0 <= group <= 15 and 0 <= param <= 99):
        raise ValueError(f"Delta parametre aralığı dışı: {label!r}")
    return group << 8 | param


# ------------------------------------------------------------------ profiles
PROFILES: dict[str, Profile] = {
    # Danfoss FC 302 / FC 102, FC profile [DAN-MB], [DAN-302PG]
    # (surucu_siemens_schneider_danfoss.md). CTW reg 2810 / REF 2811 /
    # STW 2910 (PDU = reg - 1). REF 0x4000 = 100 % = 3-03 Maximum Reference.
    "danfoss": Profile(
        brand="danfoss", title="Danfoss VLT",
        source=DOCS + "surucu_siemens_schneider_danfoss.md (MG92B102, AU275636650261en)",
        run=((2809, 0x047C),),
        stop=((2809, 0x043C),),
        reset=((2809, 0x04BC), (2809, 0x043C)),
        ref_register=2810, ref_mode="percent", ref_full_scale=0x4000,
        status_register=2909, fault_mask=1 << 3,
        output_hz=Monitor(16129, 0.1),                              # 16-13, 0.1 Hz
        current=Monitor(16139, 0.01, words=2, low_word_first=False),  # 16-14 Int32, high word first
        param_address=_danfoss_address, param_label_example="3-41",
    ),
    # Siemens SINAMICS G120 / G120C (Modbus) and V20 [SIE-FB] [SIE-V20].
    # STW1 40100 / HSW 40101 / ZSW1 40110 (PDU = reg - 40001). HSW 0x4000 =
    # p2000 (G120: rpm, V20: Hz); frequency_scaling_hz = the Hz that p2000 means.
    "siemens": Profile(
        brand="siemens", title="Siemens SINAMICS",
        source=DOCS + "surucu_siemens_schneider_danfoss.md (A5E34229197B, A5E34559884)",
        run=((99, 0x047E), (99, 0x047F)),
        stop=((99, 0x047E),),
        reset=((99, 0x04FE), (99, 0x047E)),
        ref_register=100, ref_mode="percent", ref_full_scale=0x4000,
        status_register=109, fault_mask=1 << 3,
        output_hz=Monitor(341, 0.01, signed=True),   # r0024
        current=Monitor(344, 0.01),                   # r0027
        fault_code_register=399,                      # r0947[0]
    ),
    # Schneider Altivar ATV320 / ATV340 / ATV630, I/O profile [SE-320MB]
    # [SE-320CP] [SE-600CP]. Addresses as printed (no offset).
    "schneider": Profile(
        brand="schneider", title="Schneider Altivar",
        source=DOCS + "surucu_siemens_schneider_danfoss.md (NVE41308, NVE41316, EAV64332)",
        run=((8501, 0x0001),),
        stop=((8501, 0x0000),),
        reset=((8501, 0x0080), (8501, 0x0000)),      # needs rSF = Cd07 on the panel
        ref_register=8502, ref_mode="hz", ref_per_hz=10.0,   # LFR 0.1 Hz
        status_register=3201, fault_mask=1 << 3,
        output_hz=Monitor(3202, 0.1, signed=True),    # RFR
        current=Monitor(3204, 0.1),                   # LCR
        fault_code_register=7121,                     # LFT
    ),
    # INVT Goodrive GD20 / GD200A [GD20 V2.1 ch.7] [GD200A V2.9 ch.9]
    # (surucu_invt_inovance_ls_nidec.md). Max 57600 baud.
    "invt": Profile(
        brand="invt", title="INVT Goodrive",
        source=DOCS + "surucu_invt_inovance_ls_nidec.md (66001-00430, 66001-00342)",
        run=((0x2000, 0x0001),),
        stop=((0x2000, 0x0005),),
        reset=((0x2000, 0x0007),),
        ref_register=0x2001, ref_mode="hz", ref_per_hz=100.0,
        output_hz=Monitor(0x3000, 0.01),
        current=Monitor(0x3004, 0.1),                 # GD20: 0.1 A
        fault_code_register=0x2102,
        param_address=_invt_address, param_label_example="P00.06",
    ),
    # Inovance MD500-PLUS (+ MD38TX1 RS-485 card) [19011580 A04 p.692-705].
    # 1000H reference: 10000 = 100 % of F0-10 maximum frequency.
    "inovance": Profile(
        brand="inovance", title="Inovance MD500",
        source=DOCS + "surucu_invt_inovance_ls_nidec.md (19011580 A04)",
        run=((0x2000, 0x0001),),
        stop=((0x2000, 0x0006),),                     # 0006 = ramp stop (0005 = coast)
        reset=((0x2000, 0x0007),),
        ref_register=0x1000, ref_mode="percent", ref_full_scale=10000,
        output_hz=Monitor(0x1001, 0.01),
        current=Monitor(0x1004, 0.01),                # resolution UNVERIFIED (0.01/0.1 A by size)
        fault_code_register=0x8000,
        param_address=_inovance_address, param_label_example="F0-10",
    ),
    # Mitsubishi FR-E800 (and FR-A800 register map) [ME-COM IB(NA)-0600871ENG-Q].
    # 40009 control/status, 40014 frequency RAM (never 40015 = EEPROM).
    "mitsubishi": Profile(
        brand="mitsubishi", title="Mitsubishi FR-E800/A800",
        source=DOCS + "surucu_delta_fuji_mitsubishi_hitachi.md (IB(NA)-0600871ENG-Q)",
        run=((8, 0x0002),),
        stop=((8, 0x0000),),
        reset=(),            # 40002 reset gets no reply: reset on the drive panel
        ref_register=13, ref_mode="hz", ref_per_hz=100.0,
        status_register=8, fault_mask=1 << 15,
        output_hz=Monitor(200, 0.01),                 # 40201
        current=Monitor(201, 0.01),                   # 40202
        fault_code_register=500,                      # 40501 (low byte)
        param_address=_mitsubishi_address, param_label_example="Pr.7",
    ),
    # Fuji FRENIC-Ace (E2), RS-485 port 2 (DX+/DX-) [FJ-AN183] [FJ-485 24A7-E-0082].
    # Max 38400 baud. M11 current is 0.01 % of the INVERTER rated current, so
    # for Fuji inverter.rated_current_a in controller.yaml must hold the
    # drive's rated current (catalog.py tells the installer).
    "fuji": Profile(
        brand="fuji", title="Fuji FRENIC-Ace",
        source=DOCS + "surucu_delta_fuji_mitsubishi_hitachi.md (FECA-AN-183, 24A7-E-0082)",
        run=((0x0706, 0x0001),),                      # S06 FWD
        stop=((0x0706, 0x0000),),
        reset=((0x0706, 0x0000), (0x070E, 0x0001)),   # clear run, then S14 = 1
        ref_register=0x0705, ref_mode="hz", ref_per_hz=100.0,   # S05 0.01 Hz
        status_register=0x080E, fault_mask=1 << 11,   # M14 ALM
        output_hz=Monitor(0x0809, 0.01),              # M09
        current=Monitor(0x080B, 0.0001, scale_by="motor_current_a"),  # M11, 0.01 %
        fault_code_register=0x0810,                   # M16
        param_address=_fuji_address, param_label_example="F07",
        sequence_delay_s=0.03,                        # 25-30 ms per write [FJ-485 p.3-12]
    ),
    # Delta C2000 / C2000 Plus / MS300 [C2000 User Manual Ch. 12 Modbus RTU].
    # 0x2000: 0x0012 = Run+FWD, 0x0001 = Stop; 0x2001 = freq (0.01 Hz);
    # 0x2002 bit 1 (0x0002) = Fault Reset; 0x2100 = error/warn, 0x2103 = out Hz, 0x2104 = out A.
    "delta": Profile(
        brand="delta", title="Delta C2000 / C2000 Plus / MS300",
        source="Delta C2000 / C2000 Plus User Manual (Ch. 12 Modbus RTU)",
        run=((0x2000, 0x0012),),
        stop=((0x2000, 0x0001),),
        reset=((0x2002, 0x0002),),
        ref_register=0x2001, ref_mode="hz", ref_per_hz=100.0,
        output_hz=Monitor(0x2103, 0.01),
        current=Monitor(0x2104, 0.01),
        fault_code_register=0x2100,
        param_address=_delta_address, param_label_example="01-00",
    ),
}
