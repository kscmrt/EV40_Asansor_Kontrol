"""Sensor snapshot logging (own equivalent of DataLogger.cpp).

Distinct from rides.py (which logs one row per completed travel): this is
for longer-term trend/diagnostic review. Own CSV format at data/datalog.csv.

pro-hydro's own `DataLogger::changed(int,int)` (confirmed via disassembly,
see REVERSE_ENGINEERING_NOTES.md) is event-driven -- it logs on GPIO/state
changes, not on a fixed timer. We do both: `log_now()` lets main.py call
this on every input change (matching the real event-driven behaviour) in
addition to keeping the periodic timer below (useful on its own for
long idle stretches where nothing changes but you still want a trend
line) -- a deliberate superset rather than a straight port.
"""
from __future__ import annotations

import csv
import logging
import threading
import time
from pathlib import Path
from typing import Callable

logger = logging.getLogger("ev40ctl.datalog")

FIELDS = ["timestamp", "pressure_bar", "temperature_c", "up_state", "down_state"]


class DataLogger:
    def __init__(self, path: str | Path, interval_s: float,
                 read_status: Callable[[], dict]) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            with self._path.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(FIELDS)
        self._interval = interval_s
        self._read_status = read_status
        self._stop = threading.Event()
        self._wake = threading.Event()       # request_log(): log on the logger's own thread
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        logger.info("data logger started, interval=%ss -> %s", self._interval, self._path)

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        if self._thread:
            self._thread.join(timeout=2)

    def request_log(self) -> None:
        """Non-blocking: ask the logger thread for a snapshot now. Safe to call
        from the GPIO polling thread (no SPI read, no disk write there)."""
        self._wake.set()

    def log_now(self) -> None:
        """Log a snapshot immediately -- call this from a GPIO change
        handler for event-driven logging matching the real product."""
        try:
            st = self._read_status()
            row = [
                time.time(), st.get("pressure_bar"), st.get("temperature_c"),
                st.get("directions", {}).get("up"), st.get("directions", {}).get("down"),
            ]
            with self._path.open("a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(row)
        except Exception as e:  # noqa: BLE001
            logger.warning("data logger snapshot failed: %s", e)

    def _run(self) -> None:
        while not self._stop.is_set():
            self.log_now()
            self._wake.wait(self._interval)
            self._wake.clear()
