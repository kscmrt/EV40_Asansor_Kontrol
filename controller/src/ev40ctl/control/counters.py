"""Persistent error/warning counters (own equivalent of Counter.cpp /
Statistics.cpp + the stock UI's status.counters list).

Own JSON format at data/counters.json: {"err.comm.fail": 3, "warn.press.inv": 0, ...}.
Call increment(name) wherever something notable happens; the counters
persist across restarts and are exposed on /status for the UI's "Counters"
section, with a clear() to reset them (mirrors the stock product's "last
cleared" + refresh button).
"""
from __future__ import annotations

import json
import logging
import threading
import time
from pathlib import Path

from ev40ctl.fsutil import atomic_write_text

logger = logging.getLogger("ev40ctl.counters")

KNOWN_COUNTERS = [
    # confirmed complete against the stock product's Messages_.txt translation keys
    "err.comm.fail", "warn.comm.tmo", "warn.comm.crc", "err.comm.read", "err.comm.write",
    "warn.press.inv", "err.press.inv", "err.temp.inv", "warn.temp.read",
    "warn.learn.unsuccessful", "err.inspection",
    # CONFIRMED to exist as a message key in the stock product's Messages_.txt
    # (see REVERSE_ENGINEERING_NOTES.md); counts rides where power limitation
    # (control/power_limit.py) reduced the nominal speed below configured.
    "info.power.limit",
    # CONFIRMED message keys (Messages_.txt), same "informational, not err/
    # warn" category as info.power.limit above -- counts normal up travels
    # (speed:high reached) vs. re-levelling-only rides (speed:re_levelling),
    # incremented once per ride in main.py's speed_change.
    "up.travel", "up.relevel",
    # Own: a programmable input set to "Harici alarm" became active
    # (control/io_functions.py).
    "warn.ext.alarm",
    # Own: latched input fault -- invalid input combination (state 7), up and
    # down requested together, a request already active at start-up, or the
    # pump-stop input during a ride (control/state_machine.py).
    "err.input.fault",
]


class Counters:
    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._counts: dict[str, int] = {name: 0 for name in KNOWN_COUNTERS}
        self._last_cleared = time.time()
        self._load()

    def _load(self) -> None:
        if self._path.exists():
            try:
                data = json.loads(self._path.read_text(encoding="utf-8"))
                self._counts.update(data.get("counts", {}))
                self._last_cleared = data.get("last_cleared", self._last_cleared)
            except (json.JSONDecodeError, OSError):
                logger.warning("could not read %s, starting fresh", self._path)

    def _save(self) -> None:
        atomic_write_text(self._path, json.dumps({
            "counts": self._counts, "last_cleared": self._last_cleared,
        }))

    def increment(self, name: str, by: int = 1) -> None:
        with self._lock:
            self._counts[name] = self._counts.get(name, 0) + by
            self._save()
        logger.debug("counter %s -> %d", name, self._counts[name])

    def snapshot(self) -> dict:
        with self._lock:
            up_s = int(time.time() - self._last_cleared)
            days, rem = divmod(up_s, 86400)
            hours, rem = divmod(rem, 3600)
            minutes = rem // 60
            return {
                "counters": [{"id": k, "count": v} for k, v in self._counts.items()],
                "last_cleared": f"{days} {hours:02d}:{minutes:02d}",
            }

    def has_errors(self) -> bool:
        with self._lock:
            return any(v > 0 for k, v in self._counts.items() if k.startswith("err."))

    def clear(self) -> None:
        with self._lock:
            self._counts = {name: 0 for name in KNOWN_COUNTERS}
            self._last_cleared = time.time()
            self._save()
