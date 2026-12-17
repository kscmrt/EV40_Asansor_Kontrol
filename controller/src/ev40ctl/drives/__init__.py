"""Brand-independent frequency-inverter layer.

`make_drive()` picks the adapter named by controller.yaml's
`inverter.driver`. To support a new brand: add `drives/<brand>.py` with a
class satisfying `Drive` and a `build(modbus_cfg, inverter_cfg, ...)`
function, then register it in `_BUILDERS` below.
"""
from __future__ import annotations

from typing import Callable

from ev40ctl.drives import abb, terminal, yaskawa
from ev40ctl.drives.profile import build_for
from ev40ctl.drives.profiles import PROFILES
from ev40ctl.drives.base import Drive

_BUILDERS = {
    yaskawa.BRAND: yaskawa.build,
    abb.BRAND: abb.build,   # ACS580 -- from the manual, not yet tested on a real drive
    terminal.BRAND: terminal.build,   # any drive by control terminals (new board's J15-J17)
    # data-driven Modbus profiles (drives/profiles.py) -- from the manuals, not yet tested
    **{name: build_for(profile) for name, profile in PROFILES.items()},
}

SUPPORTED_DRIVERS: tuple[str, ...] = tuple(sorted(_BUILDERS))


def make_drive(modbus_cfg, inverter_cfg,
               on_read_error: Callable[[], None] | None = None,
               on_write_error: Callable[[], None] | None = None) -> Drive:
    name = str(inverter_cfg.driver).strip().lower()
    builder = _BUILDERS.get(name)
    if builder is None:
        raise ValueError(
            f"unknown inverter driver {inverter_cfg.driver!r}; "
            f"supported: {', '.join(SUPPORTED_DRIVERS)}"
        )
    return builder(modbus_cfg, inverter_cfg,
                   on_read_error=on_read_error, on_write_error=on_write_error)


__all__ = ["Drive", "SUPPORTED_DRIVERS", "make_drive"]
