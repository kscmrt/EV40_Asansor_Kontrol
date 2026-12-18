"""Pressure sensor reading via an MCP3002 SPI ADC.

Raw ADC counts (0-1023 for the 10-bit MCP3002) are converted to bar using a
linear factor/offset pair, same shape of calibration as the UI's
status.pressureFactor / status.pressureOffset fields.
"""
from __future__ import annotations

import math
import threading

import logging
import random
from typing import Callable, Protocol

logger = logging.getLogger("ev40ctl.adc")


class PressureBackend(Protocol):
    def read_raw(self) -> int: ...


class MockPressureBackend:
    def __init__(self, baseline: int = 420) -> None:
        self._baseline = baseline

    def read_raw(self) -> int:
        return max(0, min(1023, self._baseline + random.randint(-3, 3)))


class Mcp3002Backend:
    """Real hardware backend via spidev. Only importable on Linux w/ SPI.

    Also reads the MCP3202 (12-bit) fitted on the new board (Y8+): both chips
    share the start/SGL/ODD/MSBF/null bit layout, and this 16-clock frame
    ends after the 12-bit result's B2, so the value read is the MCP3202
    result >> 2 -- the same 0..1023 scale as the MCP3002. The 10-bit
    resolution (~0.34 bar/count on a 0-250 bar, 150 ohm 4-20 mA input) is
    enough here; calibrate factor/offset on site as before."""

    def __init__(self, ce: int, channel: int) -> None:
        import spidev

        self._spi = spidev.SpiDev()
        self._spi.open(0, ce)
        self._spi.max_speed_hz = 1_000_000
        self._channel = channel
        # main loop, ride tracer, HTTP status and the build-up tracker all read
        # the pressure: one SPI transfer at a time.
        self._lock = threading.Lock()

    def read_raw(self) -> int:
        # MCP3002 single-ended read sequence -- this exact command byte and
        # response assembly was confirmed by disassembling pro-hydro's own
        # io::MCP3002::getValue() (see REVERSE_ENGINEERING_NOTES.md), not
        # guessed: cmd = (channel+6) << 4, a 2-byte full-duplex transfer,
        # response = ((resp[0] << 8) & 0x300) | resp[1].
        cmd = (self._channel + 6) << 4
        with self._lock:
            reply = self._spi.xfer2([cmd & 0xFF, 0x00])
        value = ((reply[0] << 8) & 0x300) | reply[1]
        return value


class PressureSensor:
    """Mirrors the stock UI's two distinct failure modes: `rpressure >= 1023`
    (ADC rail / overflow) and computed bar <= 0 (no/invalid sensor
    reading) -- see status.pressure.overflow / status.pressure.invalid in
    the original product's translations. Wired to counters in main.py."""

    def __init__(self, backend: PressureBackend, factor: float, offset: float,
                 on_overflow: Callable[[], None] | None = None,
                 on_invalid: Callable[[], None] | None = None,
                 sample_count: int = 1) -> None:
        self._backend = backend
        self._factor = factor
        self._offset = offset
        self._on_overflow = on_overflow
        self._on_invalid = on_invalid
        # CONFIRMED gap (see REVERSE_ENGINEERING_NOTES.md's "Sensors.cpp"
        # entry): the real device's AveragingSensor samples N times and
        # averages, reducing ADC noise -- we previously did a single raw
        # read per call. sample_count=1 (default) preserves that old
        # behaviour exactly; set higher to enable averaging. The exact N
        # and the real device's invalid-reading threshold aren't
        # disassembly-confirmed, so this only discards full-scale (1023,
        # already our own overflow signal) outliers, not a guessed cutoff.
        self._sample_count = max(1, sample_count)

    def read_raw(self) -> int:
        if self._sample_count == 1:
            return self._backend.read_raw()
        samples = [self._backend.read_raw() for _ in range(self._sample_count)]
        valid = [s for s in samples if s < 1023] or samples
        return round(sum(valid) / len(valid))

    def reference_bar(self) -> float | None:
        """Reject a faulty sample rather than saving it as the drift baseline."""
        samples = [self._backend.read_raw() for _ in range(self._sample_count)]
        bars = [raw * self._factor + self._offset for raw in samples]
        if any(not 0 < raw < 1023 for raw in samples):
            return None
        if any(not math.isfinite(bar) or bar <= 0 for bar in bars):
            return None
        return sum(bars) / len(bars)

    def read_bar(self) -> float:
        raw = self.read_raw()
        if raw >= 1023:
            logger.warning("pressure ADC reading overflowed (raw=%d)", raw)
            if self._on_overflow:
                self._on_overflow()
        bar = raw * self._factor + self._offset
        if bar <= 0:
            logger.warning("invalid pressure reading: %.2f bar (raw=%d)", bar, raw)
            if self._on_invalid:
                self._on_invalid()
        return bar


def make_pressure_sensor(cfg: dict, on_overflow: Callable[[], None] | None = None,
                          on_invalid: Callable[[], None] | None = None) -> PressureSensor:
    if cfg["backend"] == "mock":
        backend: PressureBackend = MockPressureBackend()
    elif cfg["backend"] == "mcp3002":
        backend = Mcp3002Backend(cfg["spi_ce"], cfg["spi_channel"])
    else:
        raise ValueError(f"unknown pressure backend: {cfg['backend']}")
    return PressureSensor(backend, cfg["factor"], cfg["offset"], on_overflow, on_invalid,
                           sample_count=cfg.get("sample_count", 1))
