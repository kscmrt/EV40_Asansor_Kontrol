"""GPIO input/output abstraction.

Two backends:
 - "mock": in-memory, for development off the real hardware. Pins can be
   toggled programmatically (see MockGpioBackend.set_input) or through the
   dev HTTP API, which is useful for exercising the state machine without a
   Raspberry Pi attached.
 - "rpi": real GPIO via RPi.GPIO, for deployment on the actual controller.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Protocol

logger = logging.getLogger("ev40ctl.gpio")

InputListener = Callable[[int, bool], None]


class GpioBackend(Protocol):
    def read(self, pin: int) -> bool: ...
    def write(self, pin: int, value: bool) -> None: ...


class MockGpioBackend:
    """In-memory GPIO for development/testing."""

    def __init__(self) -> None:
        self._inputs: dict[int, bool] = {}
        self._outputs: dict[int, bool] = {}

    def read(self, pin: int) -> bool:
        return self._inputs.get(pin, False)

    def write(self, pin: int, value: bool) -> None:
        self._outputs[pin] = value
        logger.info("mock gpio: output %d -> %s", pin, value)

    def set_input(self, pin: int, value: bool) -> None:
        """Test hook: simulate a physical input changing."""
        self._inputs[pin] = value

    @property
    def outputs(self) -> dict[int, bool]:
        return dict(self._outputs)


class RpiGpioBackend:
    """Real hardware backend using RPi.GPIO. Only importable on a Pi."""

    def __init__(self) -> None:
        import RPi.GPIO as GPIO  # noqa: N814

        self._gpio = GPIO
        self._gpio.setmode(GPIO.BCM)
        self._configured: set[int] = set()
        # Called from the GPIO poll thread, the main loop, timer callbacks and
        # the HTTP threads: setup + access of one pin must not interleave.
        self._lock = threading.Lock()

    def _ensure_input(self, pin: int) -> None:
        if pin not in self._configured:
            self._gpio.setup(pin, self._gpio.IN, pull_up_down=self._gpio.PUD_DOWN)
            self._configured.add(pin)

    def _ensure_output(self, pin: int, value: bool) -> None:
        if pin not in self._configured:
            # initial= sets the level together with the direction: no glitch
            self._gpio.setup(pin, self._gpio.OUT,
                             initial=self._gpio.HIGH if value else self._gpio.LOW)
            self._configured.add(pin)

    def read(self, pin: int) -> bool:
        with self._lock:
            self._ensure_input(pin)
            return bool(self._gpio.input(pin))

    def write(self, pin: int, value: bool) -> None:
        with self._lock:
            self._ensure_output(pin, value)
            self._gpio.output(pin, value)


def make_backend(name: str) -> GpioBackend:
    if name == "mock":
        return MockGpioBackend()
    if name == "rpi":
        return RpiGpioBackend()
    raise ValueError(f"unknown gpio backend: {name}")


class GpioManager:
    """Polls a set of input pins and fires listeners on change, debounced
    by poll_interval_ms. Also exposes write() for outputs."""

    def __init__(self, backend: GpioBackend, poll_interval_ms: int = 50) -> None:
        self._backend = backend
        self._poll_interval = poll_interval_ms / 1000.0
        self._watched: dict[int, bool] = {}
        self._listeners: list[InputListener] = []
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def watch(self, pins: list[int]) -> None:
        for p in pins:
            if p not in self._watched:
                self._watched[p] = self._backend.read(p)

    def add_listener(self, listener: InputListener) -> None:
        self._listeners.append(listener)

    def write(self, pin: int, value: bool) -> None:
        self._backend.write(pin, value)

    def read(self, pin: int) -> bool:
        return self._backend.read(pin)

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _run(self) -> None:
        while not self._stop.is_set():
            for pin, last in list(self._watched.items()):
                current = self._backend.read(pin)
                if current != last:
                    self._watched[pin] = current
                    logger.info("gpio %d changed to %s", pin, current)
                    for listener in self._listeners:
                        listener(pin, current)
            time.sleep(self._poll_interval)
