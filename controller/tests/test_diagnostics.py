"""Tests for HydraulicHealthMonitor and GET /diagnostics.zip."""
import io
import json
import urllib.request
import zipfile
from pathlib import Path

from ev40ctl.api.server import start_server
from ev40ctl.control.diagnostics import HydraulicHealthMonitor, build_diagnostics_zip


def test_hydraulic_normal_up_ride_has_no_warning():
    mon = HydraulicHealthMonitor()
    mon.update(0.0, True, False, 30.0, 10.0)
    w = mon.update(5.0, True, False, 40.0, 22.0)
    assert w == []


def test_hydraulic_pump_no_pressure_warning():
    mon = HydraulicHealthMonitor()
    mon.update(10.0, True, False, 30.0, 1.0)
    w = mon.update(14.5, True, False, 35.0, 1.8)
    assert len(w) == 1
    assert w[0]["code"] == "pump_no_pressure"

    # Clears once pressure builds or direction stops
    w2 = mon.update(15.0, False, False, 0.0, 1.8)
    assert w2 == []


def test_hydraulic_static_pressure_leak_warning():
    mon = HydraulicHealthMonitor()
    mon.update(0.0, False, False, 0.0, 25.0)
    w = mon.update(30.0, False, False, 0.0, 20.5)
    assert len(w) == 1
    assert w[0]["code"] == "pressure_leak"


def test_hydraulic_low_idle_pressure_no_false_leak():
    mon = HydraulicHealthMonitor()
    mon.update(0.0, False, False, 0.0, 5.0)
    w = mon.update(30.0, False, False, 0.0, 0.5)
    assert w == []


def test_diagnostics_zip_endpoint(tmp_path: Path):
    cfg_file = tmp_path / "controller.yaml"
    cfg_file.write_text("speeds:\n  high: 0.3\n", encoding="utf-8")

    srv = start_server(
        "127.0.0.1",
        0,
        status_provider=lambda: {"pressure_bar": 12.3},
        diagnostics_provider=lambda: build_diagnostics_zip(
            lambda: {"pressure_bar": 12.3},
            lambda: {"speeds": {"high": 0.3}},
            lambda: {"rides": []},
            lambda: {"counters": {}},
            cfg_file,
        ),
    )
    try:
        port = srv.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/diagnostics.zip", timeout=5) as resp:
            assert resp.status == 200
            assert resp.headers["Content-Type"] == "application/zip"
            data = resp.read()
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            names = set(zf.namelist())
            assert {"status.json", "config.json", "rides.json", "counters.json", "controller.yaml", "journal.txt"} <= names
            assert json.loads(zf.read("status.json"))["pressure_bar"] == 12.3
    finally:
        srv.shutdown()
        srv.server_close()
