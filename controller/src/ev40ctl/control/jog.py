"""Manual hold-to-run (deadman) jog controller for commissioning and service.

Allows moving the elevator UP (K1 + VFD) or DOWN (K2/K3 coils, VFD off) from
the web UI while a button is held. Requires a periodic heartbeat within
`timeout_s` (default 0.70 s); if the browser/Wi-Fi drops, `tick()` cuts all
outputs and stops the drive automatically.
"""
from __future__ import annotations

import logging
import threading
import time

logger = logging.getLogger("ev40ctl.jog")


class ManualJogController:
    def __init__(
        self,
        gpio,
        inverter,
        run_guard=None,
        up_pins: list[int] | None = None,
        down_pins: list[int] | None = None,
        timeout_s: float = 0.70,
        max_hz: float = 25.0,
        min_hz: float = 3.0,
        default_hz: float = 15.0,
    ) -> None:
        self._gpio = gpio
        self._inverter = inverter
        self._run_ctrl = run_guard if run_guard is not None else inverter
        self._up_pins = list(up_pins or [])
        self._down_pins = list(down_pins or [])
        self._timeout_s = float(timeout_s)
        self._max_hz = float(max_hz)
        self._min_hz = float(min_hz)
        self._default_hz = float(default_hz)
        self._lock = threading.Lock()
        self._active_dir: str | None = None
        self._hz: float = 0.0
        self._last_heartbeat: float = 0.0
        self._last_reason: str = "idle"

    def _clamp_hz(self, hz: float | None) -> float:
        if hz is None:
            val = self._default_hz
        else:
            try:
                val = float(hz)
            except (TypeError, ValueError):
                val = self._default_hz
        return max(self._min_hz, min(self._max_hz, val))

    def _safe_write_pins(self, pins: list[int], state: bool) -> None:
        for pin in pins:
            try:
                self._gpio.write(pin, state)
            except Exception:  # noqa: BLE001
                logger.exception("jog gpio write failed: pin=%s state=%s", pin, state)

    def _apply_stop_unlocked(self) -> None:
        self._safe_write_pins(self._up_pins, False)
        self._safe_write_pins(self._down_pins, False)
        try:
            self._run_ctrl.set_running(False)
        except Exception:  # noqa: BLE001
            logger.exception("jog set_running(False) failed")
        try:
            self._inverter.set_frequency_hz(0.0)
        except Exception:  # noqa: BLE001
            logger.exception("jog set_frequency_hz(0.0) failed")
        self._active_dir = None
        self._hz = 0.0

    def _snapshot_unlocked(self) -> dict:
        return {
            "active": self._active_dir is not None,
            "direction": self._active_dir,
            "hz": self._hz,
            "last_reason": self._last_reason,
        }

    def command(
        self,
        direction: str,
        hz: float | None = None,
        panel_active: bool = False,
        now: float | None = None,
    ) -> dict:
        t = time.monotonic() if now is None else float(now)
        req = str(direction or "").strip().lower()
        with self._lock:
            if req == "stop":
                if self._active_dir is not None:
                    logger.info("manual jog stopped by command (was %s)", self._active_dir)
                self._apply_stop_unlocked()
                self._last_reason = "stop"
                return {"ok": True, **self._snapshot_unlocked()}

            if req not in ("up", "down"):
                return {"ok": False, "error": "Geçersiz yön.", **self._snapshot_unlocked()}

            if panel_active:
                if self._active_dir is not None:
                    logger.warning("manual jog aborted: panel signal active")
                self._apply_stop_unlocked()
                self._last_reason = "panel_active"
                return {
                    "ok": False,
                    "error": "Pano sinyali aktifken manuel sürüş yapılamaz.",
                    **self._snapshot_unlocked(),
                }

            if self._active_dir is not None and self._active_dir != req:
                logger.warning("manual jog direction conflict (%s -> %s); stopping", self._active_dir, req)
                self._apply_stop_unlocked()
                self._last_reason = "interlock"
                return {
                    "ok": False,
                    "error": "Yön değiştirmek için önce durdurun.",
                    **self._snapshot_unlocked(),
                }

            if req == "up":
                target_hz = self._clamp_hz(hz)
                self._safe_write_pins(self._down_pins, False)
                self._safe_write_pins(self._up_pins, True)
                self._inverter.set_frequency_hz(target_hz)
                self._run_ctrl.set_running(True)
                if self._active_dir != "up":
                    logger.info("manual jog UP started at %.1f Hz", target_hz)
                self._active_dir = "up"
                self._hz = target_hz
                self._last_heartbeat = t
                self._last_reason = "running"
            else:
                self._safe_write_pins(self._up_pins, False)
                try:
                    self._run_ctrl.set_running(False)
                except Exception:  # noqa: BLE001
                    logger.exception("jog down set_running(False) failed")
                try:
                    self._inverter.set_frequency_hz(0.0)
                except Exception:  # noqa: BLE001
                    logger.exception("jog down set_frequency_hz(0.0) failed")
                self._safe_write_pins(self._down_pins, True)
                if self._active_dir != "down":
                    logger.info("manual jog DOWN started")
                self._active_dir = "down"
                self._hz = 0.0
                self._last_heartbeat = t
                self._last_reason = "running"

            return {"ok": True, **self._snapshot_unlocked()}

    def tick(self, now: float | None = None, panel_active: bool = False) -> None:
        t = time.monotonic() if now is None else float(now)
        with self._lock:
            if self._active_dir is None:
                return
            if panel_active:
                logger.warning("manual jog cut off: panel signal became active")
                self._apply_stop_unlocked()
                self._last_reason = "panel_active"
                return
            if (t - self._last_heartbeat) >= self._timeout_s:
                logger.warning("manual jog deadman timeout (%.2fs); stopping", t - self._last_heartbeat)
                self._apply_stop_unlocked()
                self._last_reason = "timeout"

    def set_pins(self, up_pins: list[int], down_pins: list[int]) -> None:
        with self._lock:
            self._up_pins = list(up_pins)
            self._down_pins = list(down_pins)

    def stop(self) -> None:
        with self._lock:
            if self._active_dir is not None:
                logger.info("manual jog stopped")
            self._apply_stop_unlocked()
            self._last_reason = "stop"

    def snapshot(self) -> dict:
        with self._lock:
            return self._snapshot_unlocked()
