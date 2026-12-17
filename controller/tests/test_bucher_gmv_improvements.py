"""Tests for Bucher/GMV-inspired improvements:
- Live oil viscosity (25..50 cSt) interpolation in SEIM pump slip compensation
- 0.05 s fine-step soft_stop ramp resolution
"""
import time
from unittest.mock import MagicMock

from ev40ctl.catalog import seim_pumps
from ev40ctl.main import RunCommandGuard, _soft_stop


def test_seim_viscosity_interpolation_between_25_and_50_cst():
    q25 = seim_pumps.flow_at("PA025#6A", 2750, 50.0, cst=25.0)
    q50 = seim_pumps.flow_at("PA025#6A", 2750, 50.0, cst=50.0)
    q37 = seim_pumps.flow_at("PA025#6A", 2750, 50.0, cst=37.5)
    assert q25 is not None and q50 is not None and q37 is not None
    assert q25 < q37 < q50
    assert abs(q37 - (q25 + q50) / 2.0) < 1e-6

    # Warmer oil (25 cSt) has more internal slip -> higher correction factor
    f25 = seim_pumps.pressure_correction_factor("PA025#6A", 2750, 50.0, cst=25.0)
    f50 = seim_pumps.pressure_correction_factor("PA025#6A", 2750, 50.0, cst=50.0)
    assert f25 > f50 > 1.0


def test_soft_stop_uses_fine_005s_steps():
    drive = MagicMock()
    drive.last_hz = 12.0
    hz_writes = []
    drive.set_frequency_hz.side_effect = lambda h: hz_writes.append(h)
    counters = MagicMock()
    guard = RunCommandGuard(drive)
    guard.set_running(True)

    _soft_stop(drive, counters, guard, "up", 0.15, 1, lambda _: 1)
    deadline = time.monotonic() + 1.0
    while len(hz_writes) < 3 and time.monotonic() < deadline:
        time.sleep(0.02)

    assert len(hz_writes) == 3
    assert hz_writes[-1] == 0.0
    assert 0.0 < hz_writes[0] < 12.0
