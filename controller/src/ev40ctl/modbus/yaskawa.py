"""Yaskawa drive control over Modbus RTU (MEMOBUS/RTU).

Register usage follows Yaskawa's standard MEMOBUS map for A1000-class drives
(documented in Yaskawa's own technical manuals):
  - holding register 0001h: Run command word (bit0 = forward run)
  - holding register 0002h: Frequency reference, in units of 0.01 Hz

The exact addresses are configurable (on_address / value_address) since
different drive families / parameter settings can remap them. controller.yaml's
defaults (on_address=1, on_value=9, value_address=2, slave_id=0x1F, retries=2,
poll_interval_ms=1000) are not generic assumptions -- they're copied directly
from the real device's own `lift.properties` (`yaskawa..onAddress/onValue/
valueAddress/slave/tries/pollTime`), found alongside pro-hydro. on_value=9
(0b1001) in particular is this exact installation's real run-command word,
not a guess from the Yaskawa manual's generic bit0-only convention -- bit3's
meaning isn't independently confirmed, but the value itself is ground truth.
See REVERSE_ENGINEERING_NOTES.md's hydro.defaults section for the drive
parameters (b1-01/b1-02 etc.) that must be set for the drive to actually
honor these two registers over Modbus in the first place.
"""
from __future__ import annotations

import logging
import random
import threading
from dataclasses import dataclass
from typing import Callable, Protocol

logger = logging.getLogger("ev40ctl.yaskawa")


class ModbusBackend(Protocol):
    def read_holding(self, slave: int, address: int) -> int: ...
    def write_holding(self, slave: int, address: int, value: int) -> None: ...
    # Optional (FC16, needed for 32-bit parameters on drives such as ABB):
    # def write_holding_multi(self, slave: int, address: int, values: list[int]) -> None: ...


class MockModbusBackend:
    """Simulated drive: tracks the registers written to it and reports a
    plausible current/frequency so the controller can be exercised without
    real hardware attached."""

    def __init__(self) -> None:
        self._regs: dict[int, int] = {}

    def read_holding(self, slave: int, address: int) -> int:
        if address not in self._regs:
            return 0
        return self._regs[address]

    def write_holding(self, slave: int, address: int, value: int) -> None:
        logger.info("mock modbus: slave=0x%02x reg=0x%04x <- %d", slave, address, value)
        self._regs[address] = value
        # Pretend the drive reports back roughly the commanded frequency.
        self._regs[0x1F] = value + random.randint(-2, 2)  # arbitrary status reg
        if address in (0x0001, 0x0002):  # run command / frequency reference (0.01 Hz)
            # Mirror into the monitor registers read by the UI charts:
            # output frequency 0x0024 (0.01 Hz) and a plausible current
            # 0x0026 (0.1 A units: ~6 A magnetising + load share). Like a
            # real drive, no output while the run command is off.
            ref = self._regs.get(0x0002, 0) if self._regs.get(0x0001, 0) else 0
            self._regs[0x0024] = max(0, ref + random.randint(-5, 5)) if ref else 0
            self._regs[0x0026] = 0 if ref == 0 else 60 + ref // 12 + random.randint(-3, 3)

    def write_holding_multi(self, slave: int, address: int, values: list[int]) -> None:
        for i, v in enumerate(values):
            self.write_holding(slave, address + i, v)


class SerialModbusBackend:
    """Real hardware backend via pymodbus (RTU over RS485)."""

    def __init__(self, port: str, baudrate: int, parity: str, stopbits: int, timeout_ms: int,
                 local_echo: bool = False) -> None:
        from pymodbus.client import ModbusSerialClient

        # local_echo: CONFIRMED on real hardware (GA700 + MAX485, 2026-11-23)
        # -- the transceiver echoes every request back to RX, so without
        # this pymodbus parsed its own 8 request bytes as the reply
        # ("list index out of range") while the drive's genuine reply
        # (e.g. 1F 03 02 C0 04 ...) sat in the buffer and was discarded as
        # "Cleanup recv buffer before send" on the next request.
        self._client = ModbusSerialClient(
            port=port,
            baudrate=baudrate,
            parity=parity,
            stopbits=stopbits,
            timeout=timeout_ms / 1000.0,
            handle_local_echo=local_echo,
        )
        # With local_echo, pymodbus itself consumes the echoed request, so a
        # value equal to the "predicted echo" is a genuine register value
        # (e.g. drive_init writes C1-01 @0x200 = 0, whose read-back 0 equals
        # (0x200 & 0xFF) << 8 and was falsely rejected).
        self._echo_guard = not local_echo
        if not self._client.connect():
            raise RuntimeError(f"cannot open serial {port}")

    def read_holding(self, slave: int, address: int) -> int:
        # pymodbus renamed this kwarg from `slave` to `device_id` within the
        # 3.x series itself (confirmed against 3.15.0, the version our own
        # requirements.txt pin of ">=3.6,<4.0" actually resolves to) -- the
        # old `slave=` kwarg was never exercised until the real serial
        # backend ran against real hardware for the first time this session
        # (every earlier test used MockModbusBackend, which never calls
        # pymodbus at all), so this incompatibility went undetected.
        result = self._client.read_holding_registers(address, count=1, device_id=slave)
        if result.isError():
            raise IOError(f"modbus read failed: slave={slave:#x} addr={address:#x}")
        value = result.registers[0]
        # CONFIRMED real failure mode, found live on real hardware this
        # session (see REVERSE_ENGINEERING_NOTES.md's "first real-hardware
        # bring-up" entry): on a marginal/open RS485 connection (e.g. no
        # drive actually attached, or a transceiver with DE/RE wired so it
        # echoes its own TX back to RX), the Pi can receive its OWN
        # transmitted read-request bytes back and misparse them as a valid
        # response -- byte[2] (the request's address-high byte) gets read
        # as the response's byte-count, and byte[3:5] (address-low,
        # quantity-high) as the "data". For a 1-register read that
        # predicted echo value is exactly (address_low_byte << 8) | 0 --
        # proven in testing: reading 0x0215 "returned" 0x1500 (=0x15<<8),
        # reading 0x0300 "returned" 0x0000 (=0x00<<8), both exact matches.
        # Treat an exact match as a comm failure rather than trusting it --
        # a real register legitimately holding that exact value is possible
        # but rare, and the cost of a false "failure" (a retry) is far
        # lower than the cost of a false "success" (acting on garbage).
        predicted_echo = (address & 0xFF) << 8
        if self._echo_guard and value == predicted_echo:
            raise IOError(
                f"modbus read for addr={address:#x} returned {value} ({value:#06x}), which "
                f"exactly matches this request's own echoed bytes -- almost certainly a "
                f"self-echo/loopback on the RS485 wiring (e.g. no real device attached), "
                f"not a genuine response. Treating as a communication failure."
            )
        return value

    def read_holding_once(self, slave: int, address: int) -> int:
        """read_holding() with pymodbus' own retries disabled (default 3,
        each costing a full timeout). Used by background monitoring, which
        runs under the inverter lock: four timeouts there would delay ride
        commands by seconds if the drive missed a reply (code review,
        2026-11-24). Ride commands keep the normal retry behaviour."""
        transaction = getattr(self._client, "transaction", None)
        if transaction is None or not hasattr(transaction, "retries"):
            return self.read_holding(slave, address)
        saved = transaction.retries
        transaction.retries = 0
        try:
            return self.read_holding(slave, address)
        finally:
            transaction.retries = saved

    def write_holding(self, slave: int, address: int, value: int) -> None:
        result = self._client.write_register(address, value, device_id=slave)
        if result.isError():
            raise IOError(f"modbus write failed: slave={slave:#x} addr={address:#x}")

    def write_holding_multi(self, slave: int, address: int, values: list[int]) -> None:
        """FC16 (write multiple registers) -- one telegram, so a 32-bit
        parameter's two halves land together."""
        result = self._client.write_registers(address, list(values), device_id=slave)
        if result.isError():
            raise IOError(f"modbus multi-write failed: slave={slave:#x} addr={address:#x}")


@dataclass
class YaskawaAlarm:
    code: str
    description: str


# Standard Yaskawa A1000-family alarm/fault display codes (public, from
# Yaskawa's own technical manual). The drive reports the *current* alarm as
# a status word; map it through here for a human-readable message. Extend
# as you encounter codes specific to your drive/firmware.
ALARM_CODES: dict[str, YaskawaAlarm] = {
    "none": YaskawaAlarm("none", "no active alarm"),
    "uv1":  YaskawaAlarm("UV1", "DC bus undervoltage"),
    "ov":   YaskawaAlarm("OV", "DC bus overvoltage"),
    "oc":   YaskawaAlarm("oC", "overcurrent"),
    "ol1":  YaskawaAlarm("oL1", "motor overload"),
    "ol2":  YaskawaAlarm("oL2", "drive overload"),
    "oh":   YaskawaAlarm("oH", "heatsink overheat"),
    "lf":   YaskawaAlarm("LF", "output phase loss"),
    "pf":   YaskawaAlarm("PF", "main circuit voltage fault"),
    "gf":   YaskawaAlarm("GF", "ground fault"),
    "sc":   YaskawaAlarm("SC", "short circuit"),
    "cpf":  YaskawaAlarm("CPF", "control circuit fault"),
    "bus":  YaskawaAlarm("bUS", "option communication fault"),
}

# Note: register numbers like "E1-01"/"E2-05" seen in the stock UI's
# "Parameter Code" field are Yaskawa *parameter group* addresses (E1 = V/f
# pattern, E2 = Motor 2 parameters, etc.), not alarm codes -- that is the
# drive's standard arbitrary-parameter read/write mechanism, separate from
# the alarm status word above.


class ModbusDevice:
    """Brand-independent register access to one Modbus slave: bus lock,
    retries, err.comm.* callbacks, read-back verified writes, quiet reads
    for background monitoring. Drive adapters (Yaskawa, ABB, ...) build
    their run/reference logic on top of this."""

    def __init__(self, backend: ModbusBackend, slave_id: int, retries: int = 2,
                 on_read_error: Callable[[], None] | None = None,
                 on_write_error: Callable[[], None] | None = None) -> None:
        self._backend = backend
        self._slave = slave_id
        self._retries = retries
        self._lock = threading.Lock()
        # err.comm.read / err.comm.write -- distinct counters confirmed
        # against the stock product's translation keys (Messages_.txt).
        self._on_read_error = on_read_error
        self._on_write_error = on_write_error

    def _retrying(self, fn, is_write: bool):
        last_exc = None
        for _ in range(self._retries + 1):
            try:
                return fn()
            except Exception as e:  # noqa: BLE001
                last_exc = e
                logger.warning("communication error with inverter: %s", e)
        callback = self._on_write_error if is_write else self._on_read_error
        if callback:
            callback()
        raise last_exc

    def read_register(self, address: int) -> int:
        """Raw holding-register read -- backs the Advanced Parameters page
        (control/yaskawa_params.py), the same raw read/write mechanism the
        stock UI's `Ui::handleAddresses` exposes (confirmed to take an
        already-numeric address, not a label -- see yaskawa_params.py for
        where the label->address translation happens)."""
        with self._lock:
            return self._retrying(lambda: self._backend.read_holding(self._slave, address), is_write=False)

    def read_register_quiet(self, address: int) -> int:
        """Single-attempt read for background monitoring (UI charts): no
        retries at either level (ours or pymodbus', see
        SerialModbusBackend.read_holding_once) -- they would hold the
        lock/bus away from ride commands -- and no err.comm.read callback,
        so an unpowered drive doesn't fill the fault counters. Errors still
        raise to the caller."""
        read = getattr(self._backend, "read_holding_once", self._backend.read_holding)
        with self._lock:
            return read(self._slave, address)

    def write_command(self, address: int, value: int) -> None:
        """Write WITHOUT read-back verification, for write-only command
        registers (the ENTER commands 0x0900/0x0910): the GA700 answers a
        read of those with an exception, so write_register()'s verify step
        would always report a false failure. Retries and the err.comm.write
        callback still apply."""
        with self._lock:
            self._retrying(lambda: self._backend.write_holding(self._slave, address, value), is_write=True)

    def write_register(self, address: int, value: int) -> None:
        """Raw holding-register write -- used for C4-01 (torque compensation
        gain) via control/compensation.py's C4_01_REGISTER, plus
        drive_init.py/motor_init.py's startup parameter writes. Separate
        from set_frequency_hz/set_running since this isn't part of the
        standard run/frequency pair and the caller is expected to validate
        `value` against the drive's documented range (0-250 for C4-01) first.

        CONFIRMED real failure mode (see REVERSE_ENGINEERING_NOTES.md): a
        Modbus Write Single Register SUCCESS response is, by the protocol's
        own design, byte-for-byte identical to an echo of the request --
        so a self-echo/loopback on the RS485 wiring (nothing really
        listening) looks EXACTLY like a successful write to pymodbus; there
        is no way to tell the two apart from the write response alone. We
        read the register back immediately after writing and compare,
        since read_holding() above independently catches read-side
        self-echo -- this is the only reliable way to confirm the value
        actually landed on a real device."""
        with self._lock:
            self._retrying(lambda: self._backend.write_holding(self._slave, address, value), is_write=True)
            readback = self._retrying(lambda: self._backend.read_holding(self._slave, address), is_write=False)
            if readback != value:
                raise IOError(
                    f"write to {address:#x} did not verify: wrote {value}, read back {readback} "
                    f"-- the drive may not really be connected, or rejected/clamped the value"
                )

    def write_registers(self, address: int, values: list[int]) -> None:
        """FC16 multi-register write (one telegram) with read-back of every
        register, for 32-bit parameters. Same self-echo reasoning as
        write_register()."""
        multi = getattr(self._backend, "write_holding_multi", None)
        if multi is None:
            raise NotImplementedError("this Modbus backend has no multi-register write (FC16)")
        values = [v & 0xFFFF for v in values]
        with self._lock:
            self._retrying(lambda: multi(self._slave, address, values), is_write=True)
            for i, value in enumerate(values):
                readback = self._retrying(lambda i=i: self._backend.read_holding(self._slave, address + i),
                                          is_write=False)
                if readback != value:
                    raise IOError(f"write to {address + i:#x} did not verify: wrote {value}, "
                                  f"read back {readback}")


class YaskawaInverter(ModbusDevice):
    def __init__(self, backend: ModbusBackend, slave_id: int, on_address: int, on_value: int,
                 value_address: int, retries: int = 2,
                 on_read_error: Callable[[], None] | None = None,
                 on_write_error: Callable[[], None] | None = None) -> None:
        super().__init__(backend, slave_id, retries,
                         on_read_error=on_read_error, on_write_error=on_write_error)
        self._on_address = on_address
        self._on_value = on_value
        self._value_address = value_address
        self.last_hz = 0.0  # last frequency actually commanded -- ramp-from reference

    def set_running(self, running: bool) -> None:
        with self._lock:
            value = self._on_value if running else 0
            self._retrying(lambda: self._backend.write_holding(self._slave, self._on_address, value), is_write=True)

    def set_frequency_hz(self, hz: float) -> None:
        with self._lock:
            raw = int(round(hz * 100))  # 0.01 Hz units
            self._retrying(lambda: self._backend.write_holding(self._slave, self._value_address, raw), is_write=True)
        self.last_hz = hz

    def get_status_word(self) -> int:
        with self._lock:
            return self._retrying(lambda: self._backend.read_holding(self._slave, self._on_address), is_write=False)


def make_backend(modbus_cfg) -> ModbusBackend:
    if modbus_cfg.backend == "mock":
        return MockModbusBackend()
    if modbus_cfg.backend == "serial":
        return SerialModbusBackend(
            modbus_cfg.port, modbus_cfg.baudrate, modbus_cfg.parity,
            modbus_cfg.stopbits, modbus_cfg.timeout_ms,
            local_echo=getattr(modbus_cfg, "local_echo", False),
        )
    raise ValueError(f"unknown modbus backend: {modbus_cfg.backend}")


def make_inverter(modbus_cfg, inverter_cfg,
                   on_read_error: Callable[[], None] | None = None,
                   on_write_error: Callable[[], None] | None = None) -> YaskawaInverter:
    backend = make_backend(modbus_cfg)
    return YaskawaInverter(
        backend,
        inverter_cfg.slave_id,
        inverter_cfg.on_address,
        inverter_cfg.on_value,
        inverter_cfg.value_address,
        inverter_cfg.retries,
        on_read_error=on_read_error,
        on_write_error=on_write_error,
    )
