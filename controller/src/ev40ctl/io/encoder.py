"""Shaft encoder input (new board: J18, HCPL-0601 opto -> GPIO7).

A single-channel 24 V HTL encoder on the overspeed-governor pulley (or a
toothed belt pulley). The governor rope moves with the car 1:1, whatever
the suspension ratio, so rope travel = car travel:

    mm_per_pulse = pi * pulley_diameter_mm / pulses_per_rev

There is no B channel: the travel direction is known from which direction
(up/down) the lift controller is requesting, see EncoderCounter.set_sign().

The opto output is inverted (LED on -> GPIO7 low); counting falling edges
counts one edge per encoder period, which is all a single channel needs.

Backends:
 - "rpi": RPi.GPIO edge callback (add_event_detect). Python handles a few
   kHz of callbacks; at 0.6 m/s, 200 mm pulley, 1024 ppr that is ~1 kHz.
 - "mock": no hardware; tests and the dev API call EncoderCounter.pulse().
"""
from __future__ import annotations

import logging
import math
import threading
import time
from collections import deque
from typing import Callable

logger = logging.getLogger("ev40ctl.encoder")

DEFAULTS = {
    "enabled": False,
    "backend": "rpi",
    "pin": 7,
    "pulses_per_rev": 1024,
    "pulley_diameter_mm": 200.0,
}

# Pulse timestamps kept for the speed estimate. 4096 covers > 2 s at 2 kHz.
_HISTORY = 4096


class EncoderCounter:
    """Thread-safe pulse counter with signed position and a speed estimate.

    `pulses` only ever increases (raw edge count). `position_mm` adds or
    subtracts each pulse according to the current sign (+1 up, -1 down);
    it is relative to power-on, not an absolute shaft position.
    """

    def __init__(self, mm_per_pulse: float, clock: Callable[[], float] = time.monotonic,
                 speed_window_s: float = 0.2) -> None:
        if mm_per_pulse <= 0:
            raise ValueError("mm_per_pulse must be > 0")
        self.mm_per_pulse = mm_per_pulse
        self._clock = clock
        self._window = speed_window_s
        self._lock = threading.Lock()
        self._pulses = 0
        self._position_pulses = 0
        self._sign = 1
        self._times: deque[float] = deque(maxlen=_HISTORY)

    @classmethod
    def from_config(cls, cfg: dict, **kwargs) -> "EncoderCounter":
        merged = {**DEFAULTS, **(cfg or {})}
        ppr = float(merged["pulses_per_rev"])
        diameter = float(merged["pulley_diameter_mm"])
        if ppr <= 0 or diameter <= 0:
            raise ValueError("encoder: pulses_per_rev and pulley_diameter_mm must be > 0")
        return cls(math.pi * diameter / ppr, **kwargs)

    def pulse(self, t: float | None = None) -> None:
        """One encoder edge. Called from the GPIO edge-callback thread."""
        now = self._clock() if t is None else t
        with self._lock:
            self._pulses += 1
            self._position_pulses += self._sign
            self._times.append(now)

    def set_sign(self, sign: int) -> None:
        """+1 while the car goes up, -1 while it goes down."""
        with self._lock:
            self._sign = 1 if sign >= 0 else -1

    @property
    def pulses(self) -> int:
        with self._lock:
            return self._pulses

    @property
    def position_mm(self) -> float:
        with self._lock:
            return self._position_pulses * self.mm_per_pulse

    def distance_mm(self, from_pulses: int, to_pulses: int | None = None) -> float:
        """Travel (always >= 0) between two raw pulse counts."""
        end = self.pulses if to_pulses is None else to_pulses
        return max(0, end - from_pulses) * self.mm_per_pulse

    def speed_mps(self) -> float:
        """Average speed over the last speed_window_s (0 when standing)."""
        now = self._clock()
        with self._lock:
            n = 0
            for t in reversed(self._times):
                if now - t > self._window:
                    break
                n += 1
        return n * self.mm_per_pulse / 1000.0 / self._window

    def last_pulse_age_s(self) -> float | None:
        """Seconds since the last pulse; None if none was ever seen."""
        with self._lock:
            last = self._times[-1] if self._times else None
        return None if last is None else self._clock() - last

    def snapshot(self) -> dict:
        age = self.last_pulse_age_s()
        return {
            "pulses": self.pulses,
            "position_mm": round(self.position_mm, 1),
            "speed_mps": round(self.speed_mps(), 3),
            "mm_per_pulse": round(self.mm_per_pulse, 4),
            "last_pulse_age_s": None if age is None else round(age, 2),
        }


class RpiEncoderInput:
    """Feeds EncoderCounter from a GPIO falling-edge callback (RPi.GPIO)."""

    def __init__(self, pin: int, counter: EncoderCounter) -> None:
        import RPi.GPIO as GPIO  # noqa: N814

        self._gpio = GPIO
        self._pin = pin
        GPIO.setmode(GPIO.BCM)
        # The board has a 4.7 kOhm pull-up to 3V3 (R_EP); no internal pull.
        GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_OFF)
        GPIO.add_event_detect(pin, GPIO.FALLING, callback=lambda _ch: counter.pulse())
        logger.info("encoder: counting falling edges on GPIO%d (%.3f mm/pulse)",
                    pin, counter.mm_per_pulse)

    def stop(self) -> None:
        self._gpio.remove_event_detect(self._pin)


def make_encoder(cfg: dict) -> tuple[EncoderCounter | None, object | None]:
    """(counter, input) from the `encoder:` config section; (None, None)
    when disabled. A failing rpi backend is logged and leaves the encoder
    off -- the lift then simply runs without it, as before."""
    merged = {**DEFAULTS, **(cfg or {})}
    if not merged.get("enabled"):
        return None, None
    counter = EncoderCounter.from_config(merged)
    if merged.get("backend") == "mock":
        return counter, None
    try:
        return counter, RpiEncoderInput(int(merged["pin"]), counter)
    except Exception:  # noqa: BLE001
        logger.exception("encoder: GPIO setup failed -- running without encoder")
        return None, None
