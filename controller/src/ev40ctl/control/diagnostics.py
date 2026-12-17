"""Hydraulic early-warning health monitor and one-click diagnostics ZIP builder."""
from __future__ import annotations

import io
import json
import logging
import subprocess
import zipfile
from pathlib import Path
from typing import Callable

logger = logging.getLogger("ev40ctl.diagnostics")

BUZZER_TCA_BIT = 4  # U13 TCA9555 Port 0 P04 (pin 8)


class BuzzerController:
    """Idempotent controller for the fault buzzer on TCA9555 Port 0 bit 4."""

    def __init__(self, set_pin_fn: Callable[[int, bool], None]) -> None:
        self._set_pin_fn = set_pin_fn
        self._active = False

    @property
    def active(self) -> bool:
        return self._active

    def beep_fault(self, active: bool) -> None:
        state = bool(active)
        if state != self._active:
            self._set_pin_fn(BUZZER_TCA_BIT, state)
            self._active = state


def adc_to_v24(
    raw_counts: int,
    vref: float = 3.3,
    bits: int = 12,
    r_high: float = 100_000.0,
    r_low: float = 10_000.0,
) -> float:
    """Convert raw ADC counts from the 100k/10k divider to 24 V rail voltage."""
    max_counts = (1 << bits) - 1
    if max_counts <= 0 or r_low <= 0:
        return 0.0
    v_adc = (raw_counts / max_counts) * vref
    return v_adc * (r_high + r_low) / r_low


class HydraulicHealthMonitor:
    """Detects early hydraulic anomalies from live direction, Hz, and pressure:

    - ``pump_no_pressure``: up travel is running at >= 25 Hz for >= 4.0 s, yet
      pressure stays < 3.0 bar or rose < 1.5 bar from ride start.
    - ``pressure_leak``: both directions are idle, static pressure started at
      >= 8.0 bar, and dropped >= 4.0 bar within 60.0 s.
    """

    def __init__(self) -> None:
        self._up_start_s: float | None = None
        self._up_start_bar: float = 0.0
        self._idle_start_s: float | None = None
        self._idle_start_bar: float = 0.0
        self._active: dict[str, dict] = {}

    @property
    def warnings(self) -> list[dict]:
        return list(self._active.values())

    def _set_warning(self, code: str, message: str, now_s: float) -> None:
        if code not in self._active:
            logger.warning("hydraulic warning %s: %s", code, message)
            self._active[code] = {"code": code, "message": message, "since_s": round(now_s, 1)}

    def _clear_warning(self, code: str) -> None:
        self._active.pop(code, None)

    def update(
        self,
        now_s: float,
        up_active: bool,
        down_active: bool,
        cmd_hz: float,
        pressure_bar: float,
        supply_24v: float | None = None,
    ) -> list[dict]:
        # 1. Pump running without pressure build-up
        if up_active and cmd_hz >= 25.0:
            if self._up_start_s is None:
                self._up_start_s = now_s
                self._up_start_bar = pressure_bar
            elif now_s - self._up_start_s >= 4.0:
                if pressure_bar < 3.0 or (pressure_bar - self._up_start_bar) < 1.5:
                    self._set_warning(
                        "pump_no_pressure",
                        "Pompa dönüyor ancak basınç yükselmiyor (yağ seviyesi / pompa / by-pass kontrol edin).",
                        now_s,
                    )
                else:
                    self._clear_warning("pump_no_pressure")
        else:
            self._up_start_s = None
            if not up_active:
                self._clear_warning("pump_no_pressure")

        # 2. Static pressure leak while idle
        if not up_active and not down_active:
            if self._idle_start_s is None:
                self._idle_start_s = now_s
                self._idle_start_bar = pressure_bar
            else:
                if self._idle_start_bar >= 8.0 and (now_s - self._idle_start_s) <= 60.0:
                    if (self._idle_start_bar - pressure_bar) >= 4.0:
                        self._set_warning(
                            "pressure_leak",
                            "Kabin dururken basınç hızla düşüyor (iniş valfi veya silindir keçesi kaçağı olabilir).",
                            now_s,
                        )
                elif (now_s - self._idle_start_s) > 60.0:
                    self._idle_start_s = now_s
                    self._idle_start_bar = pressure_bar
        else:
            self._idle_start_s = None
            self._clear_warning("pressure_leak")

        # 3. 24 V supply undervoltage with hysteresis (< 20.0 V trigger, >= 21.0 V clear)
        if supply_24v is not None:
            if supply_24v < 20.0:
                self._set_warning(
                    "low_24v",
                    "24 V besleme gerilimi düşük (< 20 V) — güç kaynağını / aküyü kontrol edin.",
                    now_s,
                )
            elif supply_24v >= 21.0:
                self._clear_warning("low_24v")

        return self.warnings


def _read_journal_tail() -> str:
    try:
        res = subprocess.run(
            ["journalctl", "-u", "ev40-controller", "-n", "200", "--no-pager"],
            capture_output=True, text=True, timeout=3, check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout
        return res.stderr or "journalctl output unavailable"
    except Exception as exc:  # noqa: BLE001
        return f"journalctl unavailable: {exc}"


def build_diagnostics_zip(
    status_fn: Callable[[], dict],
    config_fn: Callable[[], dict],
    rides_fn: Callable[[], dict],
    counters_fn: Callable[[], dict],
    config_path: Path | None = None,
) -> bytes:
    """Create an in-memory ZIP bundle with controller status, config, rides, counters, and logs."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("status.json", json.dumps(status_fn(), indent=2, ensure_ascii=False))
        zf.writestr("config.json", json.dumps(config_fn(), indent=2, ensure_ascii=False))
        zf.writestr("rides.json", json.dumps(rides_fn(), indent=2, ensure_ascii=False))
        zf.writestr("counters.json", json.dumps(counters_fn(), indent=2, ensure_ascii=False))
        if config_path is not None and config_path.is_file():
            zf.writestr("controller.yaml", config_path.read_text(encoding="utf-8", errors="replace"))
        zf.writestr("journal.txt", _read_journal_tail())
    return buf.getvalue()
