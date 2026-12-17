"""OK/Error status LED driver.

pro-hydro's own `StatusSignaller::setStatus(unsigned)` is now fully decoded
(see REVERSE_ENGINEERING_NOTES.md, file #29) -- every branch of its
decision tree and the real meaning of each status bit (fatal, RunState,
CommunicationState, pressure error, temperature error) is confirmed. The
real device multiplexes FOUR independent fault signals onto a SINGLE LED
as a diagnostic blink code (specific 2-tick windows within a 16-tick cycle
blink to indicate which fault is active) -- not ported here on purpose:
our own `SignalManager` drives two separate physical pins (ok_pin,
error_pin) directly, which is simpler and doesn't need a blink code to be
readable. What IS carried over are the confirmed duty-cycle VALUES used by
the real device's own simpler branches:

    0xffff  -- always on (healthy/idle, RunState idle and no fault)
    0x3333  -- fast 25%-duty blink (busy, RunState in {2,3})
    0xff00  -- slow 50%-duty blink (busy, RunState in {4..7}, or fatal)
    0xfffc  -- almost always on, brief 2-tick blip (busy, comm state clean)

This module's own simplified 3-state model: OK=0xffff, BUSY=0x3333,
ERROR=0xff00 -- stepped bit by bit like the real device, just driving two
pins instead of one multiplexed diagnostic code.
"""
from __future__ import annotations

import logging
import threading

logger = logging.getLogger("ev40ctl.signal")

PATTERN_OK = 0xFFFF
PATTERN_BUSY = 0x3333
PATTERN_ERROR = 0xFF00

BLINK_OK = 0
BLINK_TEMP_SENSOR = 1       # 1 flaş: yağ sıcaklık sensörü (DS18B20) yok / arızalı
BLINK_PRESSURE_SENSOR = 2   # 2 flaş: basınç sensörü (4-20 mA) veya hidrolik basınç arızası
BLINK_DRIVE_FAULT = 3       # 3 flaş: sürücü VFD hatası veya Modbus haberleşme kopukluğu
BLINK_LOW_24V = 4           # 4 flaş: düşük 24 V pano beslemesi (< 20 V)
BLINK_SYSTEM_LOCK = 5       # 5 flaş: kritik sistem / kumanda kilidi arızası


def blink_pattern_bits(code: int, pause_ticks: int = 6) -> tuple[bool, ...]:
    """Kırmızı hata LED'i için N-flaş + duraklama bit dizisi üretir (200 ms adım)."""
    if code <= 0:
        return ()
    return (True, False) * int(code) + (False,) * max(1, int(pause_ticks))


def resolve_fault_blink_code(
    *,
    temp_c: float | None,
    pressure_bar: float | None,
    hw_warnings: list[dict] | None = None,
    has_drive_fault: bool = False,
    has_comm_fault: bool = False,
    has_system_fault: bool = False,
) -> int:
    """Aktif arızalara göre öncelikli kırmızı LED yanıp sönme kodunu (0..5) seçer."""
    if has_system_fault:
        return BLINK_SYSTEM_LOCK
    if has_drive_fault or has_comm_fault:
        return BLINK_DRIVE_FAULT
    codes = {str(w.get("code", "")) for w in (hw_warnings or [])}
    if pressure_bar is None or "pump_no_pressure" in codes or "pressure_leak" in codes:
        return BLINK_PRESSURE_SENSOR
    if temp_c is None:
        return BLINK_TEMP_SENSOR
    if "low_24v" in codes:
        return BLINK_LOW_24V
    return BLINK_OK


class SignalManager:
    def __init__(self, gpio_write, ok_pin: int, error_pin: int, interval_ms: int = 200) -> None:
        self._write = gpio_write
        self._ok_pin = ok_pin
        self._error_pin = error_pin
        self._interval = interval_ms / 1000.0
        self._error = False
        self._error_code = 0
        self._busy = False
        self._step = 0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def set_error(self, is_error: bool) -> None:
        if is_error != self._error:
            logger.info("signal state -> %s", "ERROR" if is_error else ("BUSY" if self._busy else "OK"))
        self._error = is_error
        if not is_error:
            self._error_code = 0

    def set_error_code(self, code: int) -> None:
        """Kırmızı hata LED'ini N defa yanıp sönecek koda (0=yok, 1..5=kod) ayarlar."""
        c = max(0, int(code))
        if c != self._error_code or (c > 0) != self._error:
            self._step = 0
            logger.info("signal error_code -> %d", c)
        self._error_code = c
        self._error = c > 0

    def set_busy(self, is_busy: bool) -> None:
        if is_busy != self._busy and not self._error:
            logger.debug("signal state -> %s", "BUSY" if is_busy else "OK")
        self._busy = is_busy

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _run(self) -> None:
        while not self._stop.is_set():
            if self._error and self._error_code > 0:
                bits = blink_pattern_bits(self._error_code)
                bit = int(bits[self._step % len(bits)])
            else:
                if self._error:
                    pattern = PATTERN_ERROR
                elif self._busy:
                    pattern = PATTERN_BUSY
                else:
                    pattern = PATTERN_OK
                bit = (pattern >> (self._step % 16)) & 1

            if self._error:
                self._write(self._ok_pin, False)
                self._write(self._error_pin, bool(bit))
            else:
                self._write(self._ok_pin, bool(bit))
                self._write(self._error_pin, False)

            self._step += 1
            self._stop.wait(self._interval)
