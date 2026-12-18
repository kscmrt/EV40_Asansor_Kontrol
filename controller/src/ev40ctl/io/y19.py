"""Read-only Y19 telemetry. Never use these asynchronous samples for current limiting."""
import threading
import time
from contextlib import closing

from .i2c_devices import Ads1115, open_bus


def read_frame(adc):
    # INA180A1 x20, 50 milliohm => 1 V/A while the low-side MOSFET conducts.
    # PWM duty and freewheel current are not reconstructed.
    pins = [adc.read_volts(i) for i in range(4)]
    if any(not 0 <= v < 3.3 for v in pins):
        raise ValueError("U17 input at or beyond rail")
    return dict(shunt1_a=pins[0], shunt2_a=pins[1],
                hall_v=pins[2] * 147 / 47, supply_v=pins[3] * 11)


class Y19Monitor:
    def __init__(self, enabled, factory=open_bus, clock=time.monotonic):
        self.enabled = enabled
        self.factory = factory
        self.clock = clock
        self._last = (None, {"state": "waiting" if enabled else "disabled"})
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="U17", daemon=True)

    def start(self):
        if self.enabled:
            self._last = (self.clock(), {"state": "waiting"})
            self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=0.5)

    def snapshot(self):
        stamp, frame = self._last
        if stamp is not None and self.clock() - stamp > 2:
            return {"state": "stale"}
        return dict(frame)

    def _run(self):
        while not self._stop.is_set():
            try:
                with closing(self.factory("smbus")) as bus:
                    adc = Ads1115(bus, address=0x49, divider=1)
                    while not self._stop.is_set():
                        start = self.clock()
                        frame = read_frame(adc)
                        self._last = (start, dict(state="ok", **frame))
                        self._stop.wait(0.45)
            except (OSError, ValueError, ImportError):
                self._last = (None, {"state": "error"})
                self._stop.wait(2)

