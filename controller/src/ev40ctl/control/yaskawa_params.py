"""Label <-> Modbus-address translation for Yaskawa drive parameters.

CONFIRMED from disassembly (see REVERSE_ENGINEERING_NOTES.md,
"InverterDataManager::translate()" / "ModbusDataManager::translate()"):
a label like "C4-01" is split on '-'; the group prefix ("C4") is looked up
in a 22-entry table to get its base address, and the final address is
`base + param_number - 1`. A label with no '-' (e.g. a bare hex string
like "570") falls back to `stoul(label, nullptr, 16)` -- parsed directly
as hex.

This is what backs the stock UI's "Advanced Parameters" page
(`Ui::handleAddresses`, confirmed to take an already-numeric address from
the request rather than resolving the label itself -- the label->address
resolution happens one layer down, in the DataManager, which is what this
module replicates). We didn't have this as a reusable, general-purpose
function before now -- drive_init.py/motor_init.py instead used
pre-resolved addresses inline.
"""
from __future__ import annotations

# The confirmed 22-entry Yaskawa group base-address table (from
# disassembly). Cross-checked against the GA700 Başlangıç Kılavuzu's own
# hex parameter table (TOWP C710617 17D) this session -- A1, b1, C1, C2,
# C6, E1, E2 all match exactly (e.g. GA700's own table: A1-02=0x102,
# b1-01=0x180, C1-01=0x200, C2-01=0x20B, C6-01=0x223, E1-01=0x300,
# E2-01=0x30E -- every one lands exactly on base+param-1 using the
# addresses below).
GROUP_BASE: dict[str, int] = {
    "A1": 0x101, "A2": 0x106, "b1": 0x180, "C1": 0x200, "C2": 0x20b,
    "C3": 0x20f, "C4": 0x215, "C6": 0x223, "d1": 0x280, "E1": 0x300,
    "E2": 0x30e, "E3": 0x31a, "E4": 0x321, "T1": 0x701, "P1": 0x600,
    "P3": 0x617, "P4": 0x625, "P6": 0x62c, "H5": 0x425, "H2": 0x40b,
    "o1": 0x500, "o2": 0x505,
}

# CONFIRMED EXCEPTION (GA700 Başlangıç Kılavuzu's own hex table, found
# this session): H1 group (digital input function select) does NOT
# follow the base+param-1 formula. H1-01/H1-02 sit at a completely
# different, non-adjacent address (0x438/0x439) while H1-03..H1-08 start
# fresh at 0x400 -- i.e. the formula would be flatly wrong for H1-01/02 if
# applied naively. We don't have a GROUP_BASE entry for "H1" at all (so a
# formula-based lookup for H1-09+ correctly fails loud rather than
# guessing) -- these 8 are hardcoded from the confirmed table instead.
# Also note (not yet acted on): GA700's own table lists d1-17 at 0x292,
# not the 0x290 the formula would predict from d1-01=0x280 -- the "d1"
# group may have its own undocumented gap too; we have no explicit
# override for it since nothing in this codebase writes d1-17, but this
# is a reminder that GROUP_BASE's formula isn't guaranteed gap-free for
# every group, only the ones actually cross-checked above.
KNOWN_OVERRIDES: dict[str, int] = {
    "H1-01": 0x438, "H1-02": 0x439,
    "H1-03": 0x400, "H1-04": 0x401, "H1-05": 0x402, "H1-06": 0x403,
    "H1-07": 0x404, "H1-08": 0x405,
}


class UnknownParameterGroup(ValueError):
    pass


def translate_label(label: str) -> int:
    """Resolve a Yaskawa parameter label ("C4-01", "E1-13", or a bare hex
    string like "570") to its Modbus holding-register address. Checks
    KNOWN_OVERRIDES first (confirmed exceptions to the formula), then
    falls back to GROUP_BASE's base+param-1 formula. Raises
    UnknownParameterGroup if the group prefix isn't in GROUP_BASE (matching
    the real device's own `translate()` returning false in that case --
    see drive_init.py's documented "0A.H2-01" skip for a real example)."""
    if label in KNOWN_OVERRIDES:
        return KNOWN_OVERRIDES[label]
    if "-" in label:
        group, _, param = label.partition("-")
        if group not in GROUP_BASE:
            raise UnknownParameterGroup(f"unknown parameter group: {group!r} (from label {label!r})")
        try:
            param_num = int(param, 10)
        except ValueError as e:
            raise ValueError(f"non-numeric parameter number in label {label!r}") from e
        return GROUP_BASE[group] + param_num - 1
    try:
        return int(label, 16)
    except ValueError as e:
        raise ValueError(f"label {label!r} has no '-' and isn't valid hex either") from e


def resolve(label: str | None, address: str | None) -> int:
    """Accepts either a symbolic label ("C4-01", via translate_label) or a
    plain numeric address (e.g. "0x215" or "533", via Python's own base-0
    int parsing). Mirrors the stock UI's Advanced Parameters page, which
    (per `Ui::handleAddresses`) accepts an already-numeric address
    directly -- we additionally accept the symbolic label for
    convenience. Exactly one of label/address should be given."""
    if label:
        return translate_label(label.strip())
    if not address or not address.strip():
        raise ValueError("either a label or a numeric address must be given")
    return int(address.strip(), 0)
