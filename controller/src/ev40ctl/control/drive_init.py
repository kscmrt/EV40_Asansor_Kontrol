"""One-time Yaskawa drive parameter initialization.

pro-hydro's own `lift.properties` has `yaskawa..initialize = hydro.defaults`
-- at startup it writes every line of that file to the drive via the same
label->address resolver traced for C4-01 (see REVERSE_ENGINEERING_NOTES.md).
Critically this includes b1-01=2 and b1-02=2 ("frequency reference via
Modbus" / "run command via Modbus") -- the parameters that put the drive
into Modbus-controlled mode in the first place. Without this, a drive that
isn't already configured this way (factory default, or reset) will simply
ignore run/frequency-reference writes over Modbus.

DRIVE_DEFAULTS below is `hydro.defaults` (the real device's own file,
found alongside pro-hydro) with every label resolved to its real register
address using the confirmed 22-entry Yaskawa group table + the confirmed
hex fallback (`stoul(label, nullptr, 16)` for labels without a '-').

One line, "0A.H2-01 = 33", is deliberately OMITTED: its label resolves to
group prefix "0A.H2" which does not exist in the real device's own 22-entry
table, so `InverterDataManager::translate()` returns false and the write
never happens -- on the real device either. This looks like an authoring
bug in pro-hydro's own shipped hydro.defaults (the intended target was
almost certainly plain H2-01 = 0x40b, "Safe disable mode / main contactor
feedback" per its own comment). We replicate the real device's observed
behavior (skip it) rather than guess at a "corrected" address for a
safety-adjacent parameter we can't verify.
"""
from __future__ import annotations

import logging

logger = logging.getLogger("ev40ctl.drive_init")

# (register_address, value, label, comment) -- comment copied from hydro.defaults.
DRIVE_DEFAULTS: list[tuple[int, int, str, str]] = [
    (0x180, 2, "b1-01", "Speed reference by modbus"),
    (0x181, 2, "b1-02", "Command reference by modbus"),
    (0x102, 2, "A1-02", "Open loop vector control"),
    (0x223, 0, "C6-01", "Heavy duty"),
    (0x40c, 15, "H2-02", "Outputs in pass through mode"),
    (0x40d, 15, "H2-03", "Outputs in pass through mode"),
    (0x200, 0, "C1-01", "Reset the curve values"),
    (0x201, 0, "C1-02", "Reset the curve values"),
    (0x202, 0, "C1-03", "Reset the curve values"),
    (0x203, 0, "C1-04", "Reset the curve values"),
    (0x204, 0, "C1-05", "Reset the curve values"),
    (0x205, 0, "C1-06", "Reset the curve values"),
    (0x206, 0, "C1-07", "Reset the curve values"),
    (0x207, 0, "C1-08", "Reset the curve values"),
    (0x208, 0, "C1-09", "Reset the curve values"),
    (0x209, 0, "C1-10", "Reset the curve values"),
    (0x20a, 0, "C1-11", "Reset the curve values"),
    (0x20b, 0, "C2-01", "Reset the curve values"),
    (0x20c, 0, "C2-02", "Reset the curve values"),
    (0x20d, 0, "C2-03", "Reset the curve values"),
    (0x224, 3, "C6-02", "8 kHz carrier"),
    (0x216, 20, "C4-02", "Compensation delay time (too-high default causes a parameter error)"),
    (0x187, 1, "b1-08", "Allow RUN while in program mode"),
    (0x502, 0, "o1-03", "Set units of measurement to 0.01 Hz"),
    (0x570, 0, "570", "Disable online tuning (n6-01, slip compensation limitation)"),
    (0x0a, 2, "0A.04B6", "Silent fan (L8-10)"),
]

SKIPPED_LABEL = "0A.H2-01"
SKIPPED_REASON = (
    "label resolves to group prefix '0A.H2', which does not exist in the "
    "drive's address table -- this line fails to apply on the real device "
    "too (likely an authoring bug in pro-hydro's own hydro.defaults)"
)


def apply_defaults(inverter, abort=None) -> None:
    """abort: optional callable checked before every register; if it
    returns True the sequence stops with RuntimeError (used by the
    background re-apply, which must yield to a ride starting meanwhile)."""
    logger.warning("%s: skipped (%s)", SKIPPED_LABEL, SKIPPED_REASON)
    for address, value, label, comment in DRIVE_DEFAULTS:
        if abort is not None and abort():
            raise RuntimeError(f"drive init aborted before {label}: car no longer idle")
        inverter.write_register(address, value)
        logger.info("drive init: %s (reg 0x%04x) <- %d  # %s", label, address, value, comment)
    logger.info("drive init: applied %d of %d hydro.defaults parameters",
                len(DRIVE_DEFAULTS), len(DRIVE_DEFAULTS) + 1)
