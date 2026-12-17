"""Telemetry for the web UI charts (control/telemetry.py) and the drive
monitor values behind them (Drive.read_monitor)."""
from __future__ import annotations

import json

import pytest

from ev40ctl.control.telemetry import DriveMonitor, RideTracer
from ev40ctl.drives.yaskawa import YaskawaDrive
from ev40ctl.modbus.yaskawa import YaskawaInverter


# --- Yaskawa monitor registers ---------------------------------------------

def yaskawa(backend, current_unit_a=0.1, on_read_error=None):
    inv = YaskawaInverter(backend, 0x1F, 1, 9, 2, 2, on_read_error=on_read_error)
    return YaskawaDrive(inv, current_unit_a=current_unit_a)


def test_yaskawa_monitor_scales_output_frequency_and_current(fake_backend):
    # Values seen during the 0.3 m/s ride on 2026-11-23: 27.07 Hz, 29.4 A.
    fake_backend.regs.update({0x0024: 2707, 0x0026: 294})
    assert yaskawa(fake_backend).read_monitor() == {"output_hz": 27.07, "current_a": pytest.approx(29.4)}


def test_yaskawa_monitor_current_follows_drive_size(fake_backend):
    fake_backend.regs.update({0x0024: 0, 0x0026: 294})
    assert yaskawa(fake_backend, current_unit_a=0.01).read_monitor()["current_a"] == pytest.approx(2.94)


def test_monitor_read_fails_fast_and_quietly(fake_backend):
    """Polling must not retry (it would hold the bus away from ride
    commands) and must not inflate err.comm.read while the drive is off."""
    errors = []
    fake_backend.fail_reads = 99
    with pytest.raises(IOError):
        yaskawa(fake_backend, on_read_error=lambda: errors.append("r")).read_monitor()
    assert errors == []
    assert len([c for c in fake_backend.calls if c[0] == "read"]) == 1


# --- DriveMonitor ------------------------------------------------------------

class FakeDrive:
    def __init__(self):
        self.values = {"output_hz": 27.0, "current_a": 29.4}
        self.fail = False

    def read_monitor(self):
        if self.fail:
            raise IOError("no response")
        return dict(self.values)


def test_monitor_caches_latest_values():
    mon = DriveMonitor(FakeDrive(), is_fast=lambda: False, clock=lambda: 100.0)
    mon.poll_once()
    assert mon.latest(now=100.5) == {"output_hz": 27.0, "current_a": 29.4, "age_s": 0.5}


def test_monitor_poll_interval_depends_on_ride():
    fast = {"on": False}
    mon = DriveMonitor(FakeDrive(), is_fast=lambda: fast["on"], clock=lambda: 0.0)
    assert mon.poll_once() == DriveMonitor.IDLE_S
    fast["on"] = True
    assert mon.poll_once() == DriveMonitor.RIDE_S


def test_monitor_backs_off_and_clears_values_when_drive_silent():
    drive = FakeDrive()
    mon = DriveMonitor(drive, is_fast=lambda: True, clock=lambda: 0.0)
    mon.poll_once()
    drive.fail = True
    assert mon.poll_once() == DriveMonitor.BACKOFF_S
    assert mon.latest(now=0.0) == {"output_hz": None, "current_a": None, "age_s": None}


class TestReconnect:
    """Startup defaults are applied with a RAM-only ENTER, so a drive that
    powers up after the Pi -- or loses power and comes back -- has none of
    them. The monitor sees that transition and asks for a re-apply."""

    def make(self, results=None):
        drive = FakeDrive()
        calls = []
        outcomes = list(results or [])

        def on_reconnect():
            calls.append(1)
            return outcomes.pop(0) if outcomes else True

        mon = DriveMonitor(drive, is_fast=lambda: False, clock=lambda: 0.0, on_reconnect=on_reconnect)
        return drive, mon, calls

    def test_first_contact_does_not_reapply(self):
        _, mon, calls = self.make()
        mon.poll_once()
        assert calls == []

    def test_drive_coming_back_triggers_reapply_once(self):
        drive, mon, calls = self.make()
        mon.poll_once()
        drive.fail = True
        mon.poll_once()
        drive.fail = False
        mon.poll_once()
        mon.poll_once()
        assert calls == [1]

    def test_drive_unreachable_at_startup_reapplies_on_first_contact(self):
        _, mon, calls = self.make()
        mon.mark_unreachable()
        mon.poll_once()
        assert calls == [1]

    def test_declined_reapply_is_retried_next_poll(self):
        # e.g. a ride is in progress: the callback returns False to defer
        _, mon, calls = self.make(results=[False, True])
        mon.mark_unreachable()
        mon.poll_once()
        mon.poll_once()
        mon.poll_once()
        assert calls == [1, 1]

    def test_failing_reapply_is_retried_and_monitor_survives(self):
        drive = FakeDrive()
        attempts = []

        def boom():
            attempts.append(1)
            if len(attempts) == 1:
                raise IOError("write failed")
            return True

        mon = DriveMonitor(drive, is_fast=lambda: False, clock=lambda: 0.0, on_reconnect=boom)
        mon.mark_unreachable()
        mon.poll_once()
        mon.poll_once()
        assert attempts == [1, 1]
        assert mon.latest(now=0.0)["output_hz"] == 27.0


def test_monitor_without_support_reports_none():
    class Bare:
        pass
    mon = DriveMonitor(Bare(), is_fast=lambda: False, clock=lambda: 0.0)
    mon.poll_once()
    assert mon.latest(now=0.0)["output_hz"] is None


# --- RideTracer --------------------------------------------------------------

class Car:
    """Mutable stand-in for the controller state the tracer samples."""

    def __init__(self):
        self.direction = None  # "up" / "down" / None
        self.pressure = 12.0
        self.ref_hz = 0.0

    def sample(self):
        return {"pressure_bar": self.pressure, "reference_hz": self.ref_hz,
                "output_hz": self.ref_hz, "current_a": 25.0 if self.ref_hz else 0.0}


def tracer_for(car, tmp_path, keep=50):
    return RideTracer(sample_fn=car.sample, direction_fn=lambda: car.direction,
                      store_dir=tmp_path, keep=keep)


def ride(tracer, car, start, seconds, direction="up", hz=27.0):
    """Drive the tracer through one ride with 0.2 s ticks + the idle tail."""
    car.direction, car.ref_hz = direction, hz
    t = start
    while t < start + seconds:
        tracer.tick(t)
        t = round(t + 0.2, 3)
    car.direction, car.ref_hz = None, 0.0
    while t < start + seconds + RideTracer.TAIL_S + 0.5:
        tracer.tick(t)
        t = round(t + 0.2, 3)
    return t


def test_idle_car_records_nothing(tmp_path):
    car = Car()
    tr = tracer_for(car, tmp_path)
    for i in range(20):
        tr.tick(i * 0.2)
    assert tr.list_traces() == []


def test_ride_is_saved_with_samples_and_tail(tmp_path):
    car = Car()
    tr = tracer_for(car, tmp_path)
    ride(tr, car, start=1000.0, seconds=3.0)
    traces = tr.list_traces()
    assert len(traces) == 1
    meta = traces[0]
    assert meta["direction"] == "up"
    assert meta["duration_s"] == pytest.approx(3.0 + RideTracer.TAIL_S, abs=0.3)
    trace = tr.load_trace(meta["id"])
    t0, p0, ref0, out0, cur0 = trace["samples"][0]
    assert (t0, ref0, cur0) == (0.0, 27.0, 25.0)
    assert trace["columns"] == ["t_s", "pressure_bar", "reference_hz", "output_hz", "current_a"]
    # the tail after the signal drops is kept, so the stop is visible
    assert trace["samples"][-1][2] == 0.0


def test_traces_listed_newest_first_and_pruned(tmp_path):
    car = Car()
    tr = tracer_for(car, tmp_path, keep=3)
    t = 0.0
    for _ in range(5):
        t = ride(tr, car, start=t + 1, seconds=1.0)
    ids = [m["id"] for m in tr.list_traces()]
    assert len(ids) == 3
    assert ids == sorted(ids, reverse=True)
    assert len(list(tmp_path.glob("*.json"))) == 3


def test_runaway_ride_is_capped(tmp_path):
    car = Car()
    tr = tracer_for(car, tmp_path)
    ride(tr, car, start=0.0, seconds=RideTracer.MAX_SAMPLES * 0.2 + 10)
    trace = tr.load_trace(tr.list_traces()[0]["id"])
    assert len(trace["samples"]) <= RideTracer.MAX_SAMPLES


def test_stale_tmp_files_are_swept(tmp_path):
    (tmp_path / "999.json.tmp").write_text("partial")
    car = Car()
    tr = tracer_for(car, tmp_path)
    ride(tr, car, start=5.0, seconds=1.0)
    assert list(tmp_path.glob("*.tmp")) == []


@pytest.mark.parametrize("bad", ["../counters", "abc", "", "1/2", None, "123\n"])
def test_load_rejects_unsafe_ids(tmp_path, bad):
    assert tracer_for(Car(), tmp_path).load_trace(bad) is None


def test_corrupt_trace_file_is_skipped(tmp_path):
    (tmp_path / "123.json").write_text("{not json")
    car = Car()
    tr = tracer_for(car, tmp_path)
    ride(tr, car, start=5.0, seconds=1.0)
    assert len(tr.list_traces()) == 1


def test_sample_failure_does_not_stop_tracing(tmp_path):
    car = Car()
    calls = {"n": 0}

    def flaky():
        calls["n"] += 1
        if calls["n"] == 2:
            raise IOError("sensor glitch")
        return car.sample()

    tr = RideTracer(sample_fn=flaky, direction_fn=lambda: car.direction, store_dir=tmp_path)
    ride(tr, car, start=0.0, seconds=1.0)
    saved = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert len(saved["samples"]) >= 4
