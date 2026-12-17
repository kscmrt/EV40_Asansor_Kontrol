"""Oil temperature reading via a DS18B20 1-Wire sensor (w1-gpio/w1-therm
kernel modules expose these under /sys/bus/w1/devices/*/w1_slave)."""
from __future__ import annotations

import logging
import random
import threading
from pathlib import Path
from typing import Callable, Protocol

logger = logging.getLogger("ev40ctl.thermometer")

W1_BASE = Path("/sys/bus/w1/devices")

# Background poll period when the config gives none (controller.yaml's
# sensors.temperature.interval_s). Oil temperature changes slowly.
DEFAULT_POLL_INTERVAL_S = 10.0
# Floor so a bad config can't turn the poller into a busy loop on the bus.
MIN_POLL_INTERVAL_S = 1.0


class TemperatureBackend(Protocol):
    def read_celsius(self) -> float | None: ...


class MockTemperatureBackend:
    def __init__(self, baseline: float = 38.0) -> None:
        self._baseline = baseline

    def read_celsius(self) -> float | None:
        return self._baseline + random.uniform(-0.3, 0.3)


class W1Backend:
    """DS18B20 on the w1-gpio bus.

    A missing sensor is NOT fatal (it used to raise here and crash-loop the
    whole controller, taking the web UI and drive control down with it):
    reads return None -- which the Thermometer turns into warn.temp.read /
    err.temp.inv -- and the bus is re-scanned on every read, so a sensor
    plugged in later is picked up without a restart.
    """

    def __init__(self) -> None:
        self._device: Path | None = None
        self._missing_logged = False
        self._find_device()

    def _find_device(self) -> Path | None:
        devices = sorted(p for p in W1_BASE.glob("28-*") if p.is_dir())
        if not devices:
            if not self._missing_logged:
                logger.error("no 1-Wire DS18B20 sensor found under %s -- "
                             "temperature unavailable until one appears", W1_BASE)
                self._missing_logged = True
            self._device = None
            return None
        self._device = devices[0] / "w1_slave"
        self._missing_logged = False
        logger.info("temperature sensor found: %s", self._device)
        return self._device

    def read_celsius(self) -> float | None:
        device = self._device or self._find_device()
        if device is None:
            return None
        try:
            text = device.read_text()
        except OSError as e:
            logger.warning("invalid read from temperature sensor: %s", e)
            self._device = None  # re-scan next time (sensor unplugged?)
            return None
        return parse_w1_slave(text)


def parse_w1_slave(text: str) -> float | None:
    """Parse w1-therm's two-line w1_slave output; None for anything invalid.

    Besides a failed CRC, two broken-bus cases are rejected explicitly:
    an empty read (seen on real hardware -- it used to crash the whole
    service with IndexError) and an all-zero scratchpad. All-zero bytes
    have CRC 0x00, so the kernel reports "crc=00 YES" and "t=0" even
    though no sensor answered (DQ held low / sensor unpowered).
    """
    lines = text.splitlines()
    if len(lines) < 2 or "YES" not in lines[0]:
        return None  # empty/truncated read or CRC check failed
    raw_bytes = lines[0].split(":", 1)[0].split()
    if raw_bytes and all(b == "00" for b in raw_bytes):
        return None  # all-zero scratchpad: no sensor actually answered
    marker = "t="
    idx = lines[1].find(marker)
    if idx < 0:
        return None
    try:
        return int(lines[1][idx + len(marker):]) / 1000.0
    except ValueError:
        return None


class Thermometer:
    def __init__(self, backend: TemperatureBackend, max_errors: int,
                 on_read_error: Callable[[], None] | None = None,
                 on_max_errors_exceeded: Callable[[], None] | None = None,
                 sample_count: int = 1,
                 inhibit: Callable[[], bool] | None = None,
                 poll_interval_s: float = DEFAULT_POLL_INTERVAL_S) -> None:
        self._backend = backend
        self._max_errors = max_errors
        self._error_count = 0
        self._last_valid: float | None = None
        self._on_read_error = on_read_error
        self._on_max_errors_exceeded = on_max_errors_exceeded
        # CONFIRMED gap (see REVERSE_ENGINEERING_NOTES.md's "Sensors.cpp"
        # entry): same AveragingSensor pattern as io/adc.py's PressureSensor
        # -- sample_count=1 (default) keeps old single-read behaviour.
        self._sample_count = max(1, sample_count)
        # CONFIRMED gap ("W1t.cpp"/TemperatureInhibitListener): the real
        # device suppresses 1-Wire reads while a specific GPIO input is
        # active (likely to avoid electrical noise on the bus near an
        # energized relay/valve). WHICH pin is installation-specific wiring
        # we never confirmed, so `inhibit` is an opt-in callback the caller
        # wires to whatever pin applies on their install (see
        # controller.yaml's sensors.temperature.inhibit_pin) -- None means
        # the suppression never triggers, i.e. unchanged old behaviour.
        self._inhibit = inhibit
        self._interval_s = max(MIN_POLL_INTERVAL_S, float(poll_interval_s))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Poll the sensor on a background thread.

        A 1-Wire read takes ~750ms when healthy and ~3s when the bus is
        broken; read() used to do it synchronously, so every caller (main
        loop at 5Hz, the /status HTTP handler, ride logging) blocked on it
        and a bad sensor made the whole web UI time out.
        """
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._poll_loop, name="thermometer", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _poll_loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.poll()
            except Exception:  # never let one bad read kill the poller
                logger.exception("temperature poll failed")
            self._stop.wait(self._interval_s)

    def read(self) -> float | None:
        """Latest valid temperature. Non-blocking once start() was called."""
        if self._thread is None:
            return self.poll()
        return self._last_valid

    def poll(self) -> float | None:
        if self._inhibit is not None and self._inhibit():
            logger.debug("temperature read suppressed (inhibit pin active)")
            return self._last_valid
        value = self._read_averaged()
        if value is None:
            self._error_count += 1
            if self._on_read_error:
                self._on_read_error()  # warn.temp.read
            if self._error_count > self._max_errors:
                logger.error("max. temperature read errors exceeded")
                if self._on_max_errors_exceeded:
                    self._on_max_errors_exceeded()  # err.temp.inv
                self._last_valid = None
            return self._last_valid
        self._error_count = 0
        self._last_valid = value
        return value

    def _read_averaged(self) -> float | None:
        if self._sample_count == 1:
            return self._backend.read_celsius()
        samples = [v for _ in range(self._sample_count) if (v := self._backend.read_celsius()) is not None]
        if not samples:
            return None
        return sum(samples) / len(samples)


def make_thermometer(cfg: dict, on_read_error: Callable[[], None] | None = None,
                      on_max_errors_exceeded: Callable[[], None] | None = None,
                      inhibit: Callable[[], bool] | None = None) -> Thermometer:
    backend: TemperatureBackend
    if cfg["backend"] == "mock":
        backend = MockTemperatureBackend()
    elif cfg["backend"] == "w1":
        backend = W1Backend()
    else:
        raise ValueError(f"unknown temperature backend: {cfg['backend']}")
    thermometer = Thermometer(backend, cfg.get("max_errors", 4), on_read_error, on_max_errors_exceeded,
                              sample_count=cfg.get("sample_count", 1), inhibit=inhibit,
                              poll_interval_s=cfg.get("interval_s", DEFAULT_POLL_INTERVAL_S))
    thermometer.start()
    return thermometer
