"""ABB ACS580 adapter (embedded fieldbus "EFB", Modbus RTU, ABB Drives profile).

NOT YET TESTED ON A REAL DRIVE. Everything here comes from ABB's own
"ACS580 standard control program Firmware manual", 3AXD50000016097 Rev J
(page numbers below are the manual's printed ones); see also
docs/SURUCU_REGISTERLERI.md. Verify read-only first on site.

Addressing (p. 577, 591, 442): the manual's 6-digit register numbers map to
the 0-based PDU address as `register - 400001`.
  - process data: 400001 control word, 400002 reference 1, 400004 status
    word, 400005 actual 1 (default 58.101..58.106 mapping)
  - any parameter, 58.33 Addressing mode = Mode 0 (factory default):
      16-bit  xx.yy -> 400000 + 100*xx + yy          (PDU 100*xx + yy - 1)
      32-bit  xx.yy -> 420000 + 200*xx + 2*yy        (PDU 19999 + 200*xx + 2*yy)
    32-bit word order: 58.34 factory default LO-HI (low word first).
  - 16-bit values use the parameter's "FbEq16" scaling (parameter chapter),
    32-bit values the "FbEq32" scaling (Additional parameter data, p. 499-536).

Run control, ABB Drives profile (p. 579-587): the drive follows a state
machine. 0x0476 (OFF1 low, OFF2/OFF3 high, REMOTE_CMD) brings it to READY TO
SWITCH ON and also stops it along its ramp; 0x047F from there runs it. The
controller keeps the drive parked at 0x0476 between rides.

Reference 1 in frequency mode: 20000 = parameter 46.02 Frequency scaling
(p. 422, 591). apply_defaults() writes 46.02 from `frequency_scaling_hz` so
both ends always agree.

Settings that must be made ON THE DRIVE PANEL before Modbus works at all
(they configure the link itself): 58.01 = Modbus RTU, 58.03 address,
58.04 = 115.2 kbps, 58.05 parity (factory 8E1; our bus is 8N1 -> 0),
58.25 = ABB Drives, then 58.06 = Refresh settings. Strongly recommended for
safety: 58.14 Communication loss action = Fault with a short 58.16 time, so
the drive stops if the controller goes silent mid-ride (factory: no action).
"""
from __future__ import annotations

import logging
import re
import time
from typing import Callable

from ev40ctl.modbus.yaskawa import ModbusDevice, make_backend
from ev40ctl.param_limits import Limit

logger = logging.getLogger("ev40ctl.drives.abb")

BRAND = "abb"

# --- process data (PDU addresses) -------------------------------------------
REG_CONTROL_WORD = 0      # 400001
REG_REFERENCE_1 = 1       # 400002
REG_STATUS_WORD = 3       # 400004

# ABB Drives profile control words (p. 579, state diagram p. 587)
CW_READY = 0x0476         # OFF1=0: ramp stop / park in READY TO SWITCH ON
CW_RUN = 0x047F           # OFF1..OFF3=1, operation enabled, ramps enabled
CW_RESET = 0x04F6         # CW_READY + bit 7 (fault reset on 0->1)

# Status word bits (p. 583)
SW_RDY_ON = 1 << 0        # READY TO SWITCH ON
SW_RDY_RUN = 1 << 1
SW_RDY_REF = 1 << 2       # OPERATION ENABLED
SW_TRIPPED = 1 << 3
SW_SWC_ON_INHIB = 1 << 6
SW_REMOTE = 1 << 9

REFERENCE_FULL_SCALE = 20000  # = 46.02 Frequency scaling (p. 422)


def param16(group: int, index: int) -> int:
    """PDU address of a 16-bit parameter, 58.33 Mode 0 (p. 442)."""
    if not (1 <= group <= 99 and 1 <= index <= 99):
        raise ValueError(f"ABB parameter {group}.{index:02d} outside Mode 0 range (1..99.1..99)")
    return 100 * group + index - 1


def param32(group: int, index: int) -> int:
    """PDU address of the first (low) word of a 32-bit parameter, Mode 0."""
    if not (1 <= group <= 99 and 1 <= index <= 99):
        raise ValueError(f"ABB parameter {group}.{index:02d} outside Mode 0 range (1..99.1..99)")
    return 420000 + 200 * group + 2 * index - 400001


# --- parameters ---------------------------------------------------------------
P_SAVE = param16(96, 7)                 # 96.07 Parameter save manually: 1 = save
P_OUTPUT_FREQUENCY_32 = param32(1, 6)   # 01.06, FbEq32 100 = 1 Hz
P_MOTOR_CURRENT_32 = param32(1, 7)      # 01.07, FbEq32 100 = 1 A
P_TRIPPING_FAULT = param16(4, 1)        # 04.01, fault code

# Motor nameplate (32-bit, FbEq32 from "Additional parameter data", p. 536).
# ABB derives the pole pairs itself (99.15), so there is no pole-count parameter.
MOTOR_PARAMS_32 = (
    # (config key, group, index, FbEq32 factor, label)
    ("current_a", 99, 6, 10, "99.06 Motor nominal current"),
    ("voltage", 99, 7, 10, "99.07 Motor nominal voltage"),
    ("frequency", 99, 8, 100, "99.08 Motor nominal frequency"),
    ("rpm", 99, 9, 1, "99.09 Motor nominal speed"),
    ("power_kw", 99, 10, 100, "99.10 Motor nominal power"),
)

_LABEL = re.compile(r"^\s*(\d{1,2})\.(\d{1,2})\s*$")


def default_parameters(frequency_scaling_hz: float) -> list[tuple[int, int, str, str]]:
    """The ABB counterpart of Yaskawa's hydro.defaults: (PDU address, raw
    16-bit value, label, why). Option numbers from the parameter chapter."""
    return [
        (param16(20, 1), 14, "20.01", "Ext1 commands = Embedded fieldbus"),
        (param16(20, 2), 1, "20.02", "Ext1 start trigger = Level (required with fieldbus)"),
        (param16(28, 11), 8, "28.11", "Ext1 frequency ref1 = EFB ref1"),
        (param16(46, 2), int(round(frequency_scaling_hz * 10)), "46.02",
         "Frequency scaling (FbEq16 10 = 1 Hz): 20000 on the bus = this"),
        (param16(28, 72), 0, "28.72", "Freq acceleration time 1 = 0 s: ramps are the controller's"),
        (param16(28, 73), 0, "28.73", "Freq deceleration time 1 = 0 s: ramps are the controller's"),
        (param16(21, 3), 1, "21.03", "Stop mode = Ramp"),
    ]


class AbbDrive:
    brand = BRAND

    def __init__(self, device: ModbusDevice, model: str = "acs580",
                 frequency_scaling_hz: float = 50.0, rated_current_a: float | None = None,
                 ready_timeout_s: float = 1.0,
                 sleep: Callable[[float], None] = time.sleep,
                 clock: Callable[[], float] = time.monotonic) -> None:
        if not 0.1 <= frequency_scaling_hz <= 1000.0:
            raise ValueError(f"frequency_scaling_hz must be 0.1..1000 (46.02 range), got {frequency_scaling_hz}")
        if rated_current_a is not None and rated_current_a <= 0:
            raise ValueError(f"rated_current_a must be positive, got {rated_current_a}")
        self._dev = device
        self.model = model
        self.frequency_scaling_hz = frequency_scaling_hz
        self.rated_current_a = rated_current_a
        self._ready_timeout_s = ready_timeout_s
        self._sleep = sleep
        self._clock = clock
        self._last_hz = 0.0

    @property
    def last_hz(self) -> float:
        return self._last_hz

    # --- run control -------------------------------------------------------
    def _wait_ready_to_switch_on(self) -> None:
        deadline = self._clock() + self._ready_timeout_s
        while True:
            sw = self._dev.read_register(REG_STATUS_WORD)
            if sw & SW_TRIPPED:
                raise RuntimeError(f"ABB drive is in fault (status 0x{sw:04x}); reset it first")
            if sw & SW_RDY_ON and not sw & SW_SWC_ON_INHIB:
                return
            if self._clock() >= deadline:
                raise IOError(f"ABB drive did not reach READY TO SWITCH ON (status 0x{sw:04x})")
            self._sleep(0.05)

    def set_running(self, running: bool) -> None:
        if not running:
            # OFF1: ramp stop (the controller has already ramped to 0 Hz) and
            # stay parked in READY TO SWITCH ON for the next ride.
            self._dev.write_command(REG_CONTROL_WORD, CW_READY)
            return
        sw = self._dev.read_register(REG_STATUS_WORD)
        if not (sw & SW_RDY_ON) or sw & SW_SWC_ON_INHIB:
            # After power-up / a fault reset the drive sits in SWITCH-ON
            # INHIBITED and only leaves it on an OFF1=0 control word.
            self._dev.write_command(REG_CONTROL_WORD, CW_READY)
            self._wait_ready_to_switch_on()
        self._dev.write_command(REG_CONTROL_WORD, CW_RUN)

    def set_frequency_hz(self, hz: float) -> None:
        raw = int(round(hz / self.frequency_scaling_hz * REFERENCE_FULL_SCALE))
        raw = max(-32768, min(32767, raw))
        self._dev.write_command(REG_REFERENCE_1, raw & 0xFFFF)
        self._last_hz = hz

    def reset_fault(self) -> None:
        """Bit 7 rising edge (p. 580). Not part of the Drive interface yet."""
        self._dev.write_command(REG_CONTROL_WORD, CW_READY)
        self._dev.write_command(REG_CONTROL_WORD, CW_RESET)
        self._dev.write_command(REG_CONTROL_WORD, CW_READY)

    # --- monitoring ----------------------------------------------------------
    def _read32_quiet(self, address: int, signed: bool) -> int:
        lo = self._dev.read_register_quiet(address)        # 58.34 LO-HI
        hi = self._dev.read_register_quiet(address + 1)
        value = (hi << 16) | lo
        if signed and value & 0x8000_0000:
            value -= 1 << 32
        return value

    def read_monitor(self) -> dict:
        hz = self._read32_quiet(P_OUTPUT_FREQUENCY_32, signed=True) / 100.0
        amps = self._read32_quiet(P_MOTOR_CURRENT_32, signed=False) / 100.0
        return {"output_hz": round(hz, 2), "current_a": round(amps, 2)}

    # --- raw parameter access ----------------------------------------------
    def resolve_param(self, label: str | None, address: str | None) -> int:
        """Label "xx.yy" -> its 16-bit register (FbEq16 scaling applies);
        or a raw PDU address (decimal or 0x hex)."""
        if label:
            m = _LABEL.match(label)
            if not m:
                raise ValueError(f"ABB parameter label must look like 28.72, got {label!r}")
            return param16(int(m.group(1)), int(m.group(2)))
        if address:
            value = int(str(address).strip(), 0)
            if not 0 <= value <= 0xFFFF:
                raise ValueError(f"register address out of range: {address}")
            return value
        raise ValueError("give a parameter label (e.g. 28.72) or a register address")

    def read_register(self, address: int) -> int:
        return self._dev.read_register(address)

    def write_register(self, address: int, value: int) -> None:
        if address in (REG_CONTROL_WORD, REG_REFERENCE_1, P_SAVE):
            # Command registers: no read-back (control word / reference are
            # consumed by the state machine, 96.07 reverts to 0 when done).
            self._dev.write_command(address, value & 0xFFFF)
        else:
            self._dev.write_register(address, value & 0xFFFF)

    def commit_params(self, persist: bool) -> None:
        """ABB applies Modbus writes immediately; only persisting needs an
        explicit 96.07 save -- fieldbus writes are NOT saved automatically."""
        if not persist:
            return
        self._dev.write_command(P_SAVE, 1)
        logger.info("abb: 96.07 parameter save requested")

    def write_parameter(self, address: int, value: int) -> None:
        self.write_register(address, value)
        if address != P_SAVE:
            self.commit_params(persist=True)

    # --- commissioning -----------------------------------------------------
    def apply_defaults(self, abort=None) -> None:
        # Re-applied on every boot, so no 96.07 save (no flash wear), same
        # policy as the Yaskawa adapter's RAM-only ENTER.
        for address, value, label, comment in default_parameters(self.frequency_scaling_hz):
            if abort is not None and abort():
                raise RuntimeError(f"drive init aborted before {label}: car no longer idle")
            self._dev.write_register(address, value)
            logger.info("abb init: %s (reg %d) <- %d  # %s", label, address, value, comment)
        # Park in READY TO SWITCH ON so the first ride starts at once.
        self._dev.write_command(REG_CONTROL_WORD, CW_READY)

    def apply_motor_parameters(self, motor_cfg: dict) -> None:
        for key, group, index, factor, label in MOTOR_PARAMS_32:
            value = motor_cfg.get(key)
            if value is None:
                continue
            raw = int(round(float(value) * factor))
            self._dev.write_registers(param32(group, index), [raw & 0xFFFF, (raw >> 16) & 0xFFFF])
            logger.info("abb motor: %s <- %s (raw %d)", label, value, raw)
        self.commit_params(persist=True)

    def apply_autotuning_data(self, motor_cfg: dict) -> None:
        raise RuntimeError("ABB: the motor ID run is started on the drive itself (99.13 ID run "
                           "requested); it needs no T1-style data from the controller")

    # --- live tuning -------------------------------------------------------
    def set_torque_compensation(self, value: int) -> None:
        if not 0 <= value <= 250:
            raise ValueError(f"torque compensation must be 0..250, got {value}")
        # No equivalent of Yaskawa C4-01 is mapped for ABB yet (scalar mode
        # IR compensation is 97.13, a different quantity). Never write a
        # guessed register: ignore, loudly.
        logger.warning("abb: torque compensation %d ignored -- not supported on ABB yet", value)

    def param_limits(self) -> dict:
        motor: dict[str, Limit] = {}
        if self.rated_current_a:
            # 99.06 allowed range in scalar control: 0..2 x IN of the drive (p. 485).
            motor["current_a"] = Limit(1, round(2.0 * self.rated_current_a, 1), 0.1)
        return {"motor": motor} if motor else {}


class AbbMockBackend:
    """In-memory ACS580 for the dev UI and tests: follows the ABB Drives
    state machine closely enough for set_running(), mirrors reference 1 into
    01.06/01.07 so the charts move."""

    def __init__(self, frequency_scaling_hz: float = 50.0) -> None:
        self._regs: dict[int, int] = {REG_STATUS_WORD: 0x0070}  # SWITCH-ON INHIBITED, OFF2/OFF3 inactive
        self._scale = frequency_scaling_hz

    def read_holding(self, slave: int, address: int) -> int:
        return self._regs.get(address, 0)

    def read_holding_once(self, slave: int, address: int) -> int:
        return self.read_holding(slave, address)

    def _set32(self, address: int, value: int) -> None:
        value &= 0xFFFF_FFFF
        self._regs[address] = value & 0xFFFF
        self._regs[address + 1] = value >> 16

    def _update_monitors(self) -> None:
        running = self._regs.get(REG_CONTROL_WORD) == CW_RUN
        raw = self._regs.get(REG_REFERENCE_1, 0)
        if raw & 0x8000:
            raw -= 0x10000
        hz = raw / REFERENCE_FULL_SCALE * self._scale if running else 0.0
        self._set32(P_OUTPUT_FREQUENCY_32, int(round(hz * 100)))
        self._set32(P_MOTOR_CURRENT_32, int(round((6 + abs(hz) * 0.6) * 100)) if running else 0)

    def write_holding(self, slave: int, address: int, value: int) -> None:
        logger.info("abb mock: reg %d <- %d", address, value)
        self._regs[address] = value
        if address == REG_CONTROL_WORD:
            if value & 0x0001 == 0:
                self._regs[REG_STATUS_WORD] = 0x0231  # RDY_ON, OFF2/OFF3 inactive, REMOTE
            elif value == CW_RUN and self._regs[REG_STATUS_WORD] & SW_RDY_ON:
                self._regs[REG_STATUS_WORD] = 0x0337  # + RDY_RUN, RDY_REF, AT_SETPOINT
        if address == P_SAVE:
            self._regs[P_SAVE] = 0  # save completes at once
        self._update_monitors()

    def write_holding_multi(self, slave: int, address: int, values: list[int]) -> None:
        for i, v in enumerate(values):
            self.write_holding(slave, address + i, v)


def build(modbus_cfg, inverter_cfg,
          on_read_error: Callable[[], None] | None = None,
          on_write_error: Callable[[], None] | None = None) -> AbbDrive:
    scaling = float(getattr(inverter_cfg, "frequency_scaling_hz", 50.0))
    backend = AbbMockBackend(scaling) if modbus_cfg.backend == "mock" else make_backend(modbus_cfg)
    device = ModbusDevice(backend, inverter_cfg.slave_id, getattr(inverter_cfg, "retries", 2),
                          on_read_error=on_read_error, on_write_error=on_write_error)
    return AbbDrive(
        device,
        model=getattr(inverter_cfg, "model", "acs580"),
        frequency_scaling_hz=scaling,
        rated_current_a=getattr(inverter_cfg, "rated_current_a", None),
    )
