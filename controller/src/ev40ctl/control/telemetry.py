"""Background telemetry for the web UI charts.

DriveMonitor -- polls the drive's measured output frequency and motor
current in its own thread and caches them, so /status (called every second
by the UI) never waits on Modbus. Lesson from 2026-11-23: a slow sensor read
inside /status made the whole UI time out.

RideTracer -- records one high-rate trace per ride (5 samples/s: pressure,
commanded and actual frequency, current) from the first direction signal
until TAIL_S after the last one, and keeps the newest `keep` rides as small
JSON files for the Rides tab chart. The 15 s datalog is far too coarse to
see a ride's start, deceleration or stop.
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from pathlib import Path
from typing import Callable

logger = logging.getLogger("ev40ctl.telemetry")

_EMPTY = {"output_hz": None, "current_a": None, "age_s": None}


class DriveMonitor:
    IDLE_S = 2.0      # poll interval while the car is idle
    RIDE_S = 0.25     # ... while a ride is in progress
    BACKOFF_S = 10.0  # after a failed read (drive off / unplugged)

    def __init__(self, drive, is_fast: Callable[[], bool],
                 clock: Callable[[], float] = time.monotonic,
                 on_reconnect: Callable[[], bool] | None = None) -> None:
        """on_reconnect runs (in this thread) when the drive answers again
        after being unreachable -- e.g. to re-apply startup parameters that
        only live in the drive's RAM. It returns True when done; False or an
        exception means "try again on the next successful poll"."""
        self._drive = drive
        self._is_fast = is_fast
        self._clock = clock
        self._on_reconnect = on_reconnect
        self._lock = threading.Lock()
        self._values: dict | None = None
        self._stamp: float | None = None
        self._failing = False
        self._reconnect_pending = False
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    @property
    def reachable(self) -> bool:
        """False while the drive does not answer (and after a failed start)."""
        return not self._failing

    def mark_unreachable(self) -> None:
        """Treat the next successful read as a reconnect (used when the
        drive did not answer at controller startup)."""
        self._failing = True

    def poll_once(self) -> float:
        """Read once; returns the delay until the next read."""
        read = getattr(self._drive, "read_monitor", None)
        if read is None:
            return self.IDLE_S
        try:
            values = read()
        except Exception as e:  # noqa: BLE001 -- drive off is a normal state here
            with self._lock:
                self._values, self._stamp = None, None
            if not self._failing:
                logger.info("drive monitor: no response (%s), retrying every %.0fs", e, self.BACKOFF_S)
                self._failing = True
            return self.BACKOFF_S
        with self._lock:
            self._values = {"output_hz": values.get("output_hz"), "current_a": values.get("current_a")}
            self._stamp = self._clock()
        if self._failing:
            logger.info("drive monitor: drive responding again")
            self._failing = False
            self._reconnect_pending = self._on_reconnect is not None
        if self._reconnect_pending:
            self._run_reconnect()
        return self.RIDE_S if self._is_fast() else self.IDLE_S

    def _run_reconnect(self) -> None:
        try:
            done = bool(self._on_reconnect())
        except Exception:  # noqa: BLE001 -- retried on the next good poll
            logger.exception("drive monitor: reconnect action failed, will retry")
            done = False
        self._reconnect_pending = not done

    def latest(self, now: float | None = None) -> dict:
        with self._lock:
            if self._values is None or self._stamp is None:
                return dict(_EMPTY)
            now = self._clock() if now is None else now
            return {**self._values, "age_s": round(now - self._stamp, 2)}

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="drive-monitor", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                delay = self.poll_once()
            except Exception:  # noqa: BLE001 -- never let the poller die
                logger.exception("drive monitor poll failed")
                delay = self.BACKOFF_S
            self._stop.wait(delay)


_TRACE_ID = re.compile(r"\d{1,20}")  # used with fullmatch (no "\n" slip)


class RideTracer:
    SAMPLE_S = 0.2
    TAIL_S = 2.0         # keep recording this long after the last signal
    MAX_SAMPLES = 600    # 2 min at 5 Hz -- caps a stuck input
    KEEP = 50
    COLUMNS = ["t_s", "pressure_bar", "reference_hz", "output_hz", "current_a"]

    def __init__(self, sample_fn: Callable[[], dict], direction_fn: Callable[[], str | None],
                 store_dir: Path, keep: int = KEEP,
                 clock: Callable[[], float] = time.time) -> None:
        self._sample_fn = sample_fn
        self._direction_fn = direction_fn
        self._dir = Path(store_dir)
        self._keep = keep
        self._clock = clock
        self._trace: dict | None = None
        self._last_active = 0.0
        self._io_lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    # --- recording -------------------------------------------------------
    def tick(self, now: float) -> None:
        direction = self._direction_fn()
        if self._trace is None:
            if direction is None:
                return
            self._trace = {"started": now, "direction": direction, "samples": []}
            self._last_active = now
        if direction is not None:
            self._last_active = now
        elif now - self._last_active >= self.TAIL_S:
            self._finish(now)
            return
        samples = self._trace["samples"]
        if len(samples) >= self.MAX_SAMPLES:
            return
        try:
            s = self._sample_fn()
        except Exception:  # noqa: BLE001 -- one bad sample must not end the trace
            return
        samples.append([round(now - self._trace["started"], 2), _r(s.get("pressure_bar")),
                        _r(s.get("reference_hz")), _r(s.get("output_hz")), _r(s.get("current_a"))])

    def _finish(self, now: float) -> None:
        trace, self._trace = self._trace, None
        if not trace or not trace["samples"]:
            return
        trace_id = f"{int(trace['started'] * 1000):013d}"
        payload = {"id": trace_id, "started": trace["started"], "direction": trace["direction"],
                   "duration_s": round(now - trace["started"], 2), "columns": self.COLUMNS,
                   "samples": trace["samples"]}
        try:
            with self._io_lock:
                self._dir.mkdir(parents=True, exist_ok=True)
                tmp = self._dir / f"{trace_id}.json.tmp"
                tmp.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
                os.replace(tmp, self._dir / f"{trace_id}.json")
                self._prune()
            logger.info("ride trace saved: %s (%s, %d samples)", trace_id,
                        trace["direction"], len(trace["samples"]))
        except OSError as e:
            logger.error("could not save ride trace %s: %s", trace_id, e)

    def _prune(self) -> None:
        files = sorted(self._dir.glob("*.json"), key=lambda p: p.stem, reverse=True)
        # *.json.tmp left behind by a power cut mid-write never match *.json
        stale = list(self._dir.glob("*.json.tmp"))
        for old in files[self._keep:] + stale:
            try:
                old.unlink()
            except OSError:
                pass

    # --- reading (API) ---------------------------------------------------
    def list_traces(self) -> list[dict]:
        out = []
        with self._io_lock:
            files = sorted(self._dir.glob("*.json"), key=lambda p: p.stem, reverse=True) \
                if self._dir.is_dir() else []
            for path in files:
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    out.append({"id": data["id"], "started": data["started"],
                                "direction": data["direction"], "duration_s": data["duration_s"],
                                "samples": len(data["samples"])})
                except (OSError, ValueError, KeyError, TypeError):
                    continue
        return out

    def load_trace(self, trace_id) -> dict | None:
        if not isinstance(trace_id, str) or not _TRACE_ID.fullmatch(trace_id):
            return None
        path = self._dir / f"{trace_id}.json"
        with self._io_lock:
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None

    # --- thread ----------------------------------------------------------
    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, name="ride-tracer", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.tick(self._clock())
            except Exception:  # noqa: BLE001 -- never let the tracer die
                logger.exception("ride tracer tick failed")
            self._stop.wait(self.SAMPLE_S)


def _r(value):
    return None if value is None else round(float(value), 2)
