"""Tests for SignalManager N-flash fault blink codes and API service_pin guard."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

from ev40ctl.api.server import start_server
from ev40ctl.io.signal import (
    BLINK_DRIVE_FAULT,
    BLINK_LOW_24V,
    BLINK_OK,
    BLINK_PRESSURE_SENSOR,
    BLINK_SYSTEM_LOCK,
    BLINK_TEMP_SENSOR,
    SignalManager,
    blink_pattern_bits,
    resolve_fault_blink_code,
)


def test_blink_pattern_bits_counts_pulses_and_pause() -> None:
    assert blink_pattern_bits(0) == ()
    for code in (1, 2, 3, 4, 5):
        bits = blink_pattern_bits(code, pause_ticks=6)
        assert len(bits) == code * 2 + 6
        assert bits[: code * 2] == (True, False) * code
        assert bits[code * 2 :] == (False,) * 6


def test_resolve_fault_blink_code_priority() -> None:
    assert resolve_fault_blink_code(temp_c=35.0, pressure_bar=40.0) == BLINK_OK
    assert resolve_fault_blink_code(temp_c=None, pressure_bar=40.0) == BLINK_TEMP_SENSOR
    assert resolve_fault_blink_code(temp_c=None, pressure_bar=None) == BLINK_PRESSURE_SENSOR
    assert (
        resolve_fault_blink_code(
            temp_c=35.0,
            pressure_bar=40.0,
            hw_warnings=[{"code": "pump_no_pressure"}],
        )
        == BLINK_PRESSURE_SENSOR
    )
    assert (
        resolve_fault_blink_code(
            temp_c=35.0,
            pressure_bar=40.0,
            hw_warnings=[{"code": "low_24v"}],
        )
        == BLINK_LOW_24V
    )
    assert (
        resolve_fault_blink_code(
            temp_c=None,
            pressure_bar=None,
            has_drive_fault=True,
        )
        == BLINK_DRIVE_FAULT
    )
    assert (
        resolve_fault_blink_code(
            temp_c=None,
            pressure_bar=None,
            has_drive_fault=True,
            has_system_fault=True,
        )
        == BLINK_SYSTEM_LOCK
    )


def test_signal_manager_flashes_exact_code_and_clears() -> None:
    events: list[tuple[int, bool]] = []
    mgr = SignalManager(lambda p, v: events.append((p, v)), ok_pin=6, error_pin=5, interval_ms=10)
    mgr.set_error_code(2)
    mgr.start()
    time.sleep(0.18)
    mgr.set_error_code(0)
    time.sleep(0.05)
    mgr.stop()

    err_writes = [v for p, v in events if p == 5]
    assert any(err_writes), "expected red error LED flashes"
    # After clearing, the last writes on pin 5 must be False and pin 6 must be True
    last_5 = [v for p, v in events[-6:] if p == 5]
    last_6 = [v for p, v in events[-6:] if p == 6]
    assert last_5 and not last_5[-1]
    assert last_6 and last_6[-1]


def test_api_service_pin_protection() -> None:
    updated: list[dict] = []
    srv = start_server(
        "127.0.0.1",
        0,
        lambda: {"ok": True},
        config_update_handler=updated.append,
        service_pin="4829",
    )
    port = srv.server_address[1]
    url = f"http://127.0.0.1:{port}/config"
    try:
        # Missing PIN -> 401
        req = urllib.request.Request(
            url,
            data=json.dumps({"limits": {"max_frequency_hz": 45.0}}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req, timeout=3)
            raise AssertionError("expected 401 without PIN")
        except urllib.error.HTTPError as e:
            assert e.code == 401

        # Wrong PIN -> 401
        req_bad = urllib.request.Request(
            url,
            data=json.dumps({"limits": {"max_frequency_hz": 45.0}}).encode(),
            headers={"Content-Type": "application/json", "X-Service-Pin": "0000"},
            method="POST",
        )
        try:
            urllib.request.urlopen(req_bad, timeout=3)
            raise AssertionError("expected 401 with wrong PIN")
        except urllib.error.HTTPError as e:
            assert e.code == 401

        # Correct PIN -> 200
        req_ok = urllib.request.Request(
            url,
            data=json.dumps({"limits": {"max_frequency_hz": 45.0}}).encode(),
            headers={"Content-Type": "application/json", "X-Service-Pin": "4829"},
            method="POST",
        )
        with urllib.request.urlopen(req_ok, timeout=3) as resp:
            assert resp.status == 200
        assert updated == [{"limits": {"max_frequency_hz": 45.0}}]
    finally:
        srv.shutdown()
        srv.server_close()
