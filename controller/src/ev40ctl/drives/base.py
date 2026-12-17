"""The brand-independent drive interface.

Everything outside `ev40ctl.drives` talks to the frequency inverter only
through this Protocol, so supporting another brand means writing one
adapter module, not touching the elevator logic.

Units are always SI at this boundary (Hz, A, V, ohm); each adapter owns its
brand's register map and scaling.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Drive(Protocol):
    brand: str
    model: str

    @property
    def last_hz(self) -> float:
        """Last frequency successfully commanded (ramp-from reference)."""
        ...

    # --- run control -------------------------------------------------------
    def set_running(self, running: bool) -> None: ...
    def set_frequency_hz(self, hz: float) -> None: ...

    # --- monitoring ----------------------------------------------------------
    def read_monitor(self) -> dict:
        """{"output_hz": float, "current_a": float} measured by the drive.
        Must fail fast (no retries) and must not count as a comm fault --
        it is polled in the background for the UI."""
        ...

    # --- raw parameter access (Advanced Parameters page) -------------------
    def resolve_param(self, label: str | None, address: str | None) -> int: ...
    def read_register(self, address: int) -> int: ...

    def write_register(self, address: int, value: int) -> None:
        """Raw write. Brands that hold parameter writes pending (Yaskawa:
        ENTER) do NOT apply them here -- call commit_params()."""
        ...

    def commit_params(self, persist: bool) -> None:
        """Make pending parameter writes take effect; persist=True also
        stores them in non-volatile memory. No-op for brands that apply
        writes immediately."""
        ...

    def write_parameter(self, address: int, value: int) -> None:
        """User-initiated single parameter change: write, verify, commit
        and persist."""
        ...

    # --- commissioning -----------------------------------------------------
    def apply_defaults(self, abort=None) -> None:
        """Write the brand's baseline settings for this application
        (run/reference from Modbus, ramps owned by the controller, ...).
        abort: optional callable checked between writes; True stops the
        sequence with RuntimeError and leaves nothing committed."""
        ...

    def apply_motor_parameters(self, motor_cfg: dict) -> None: ...
    def apply_autotuning_data(self, motor_cfg: dict) -> None: ...

    def param_limits(self) -> dict:
        """{section: {key: param_limits.Limit}} for settings whose valid
        range depends on this drive (motor current vs. drive rating, voltage
        class, torque-compensation register range ...). Merged over
        param_limits.GENERIC_LIMITS; return {} if nothing is drive-specific."""
        ...

    # --- live tuning -------------------------------------------------------
    def set_torque_compensation(self, value: int) -> None:
        """Write the drive's torque-compensation gain. The valid range and
        unit are brand-specific (Yaskawa C4-01: 0..250); out-of-range values
        must raise ValueError without writing anything."""
        ...
