"""Soft stop must end with the drive's RUN command removed.

Seen on the real GA700 (2026-11-23): after every up ride the frequency went
to 0 Hz but the run command stayed set (status 0xC005), leaving the drive in
RUN at 0 Hz until the next ride.
"""
from __future__ import annotations

import threading

import pytest

from ev40ctl import main


class FakeDrive:
    def __init__(self, fail_frequency=False):
        self.last_hz = 0.0
        self.events: list[tuple[str, object]] = []
        self.fail_frequency = fail_frequency
        self.stopped = threading.Event()

    def set_frequency_hz(self, hz):
        if self.fail_frequency:
            raise IOError("simulated")
        self.events.append(("hz", round(hz, 3)))
        self.last_hz = hz

    def set_running(self, running):
        self.events.append(("run", running))
        if not running:
            self.stopped.set()


class FakeCounters:
    def __init__(self):
        self.counts: dict[str, int] = {}

    def increment(self, key):
        self.counts[key] = self.counts.get(key, 0) + 1


@pytest.fixture(autouse=True)
def fast_ramp(monkeypatch):
    monkeypatch.setattr(main, "RAMP_STEP_S", 0.01)


def current_iteration(value):
    return lambda _direction: value


def soft_stop(drive, counters, duration, iteration_now=1, guard=None):
    guard = guard or main.RunCommandGuard(drive)
    main._soft_stop(drive, counters, guard, "up", duration, 1, current_iteration(iteration_now))
    return guard


def test_immediate_soft_stop_zeroes_then_stops():
    drive, counters = FakeDrive(), FakeCounters()
    drive.last_hz = 27.0
    soft_stop(drive, counters, 0.0)
    assert drive.events == [("hz", 0.0), ("run", False)]


def test_ramped_soft_stop_stops_after_last_step():
    drive, counters = FakeDrive(), FakeCounters()
    drive.last_hz = 20.0
    soft_stop(drive, counters, 0.05)
    assert drive.stopped.wait(2)
    assert drive.events[-2:] == [("hz", 0.0), ("run", False)]
    assert all(kind == "hz" for kind, _ in drive.events[:-1])


def test_superseded_soft_stop_leaves_run_alone():
    drive, counters = FakeDrive(), FakeCounters()
    drive.last_hz = 20.0
    soft_stop(drive, counters, 0.05, iteration_now=2)
    assert not drive.stopped.wait(0.3)
    assert ("run", False) not in drive.events


def test_new_run_command_during_ramp_cancels_the_stop():
    """Code-review HIGH: a ride starting while the stop ramp is still in
    flight (same or other direction) must not lose RUN to the stale stop."""
    drive, counters = FakeDrive(), FakeCounters()
    drive.last_hz = 20.0
    guard = main.RunCommandGuard(drive)
    soft_stop(drive, counters, 0.1, guard=guard)
    guard.set_running(True)  # new ride, e.g. the down direction
    assert not drive.stopped.wait(0.4)
    assert drive.events[-1] != ("run", False)
    assert ("run", True) in drive.events


def test_run_removed_even_if_zero_frequency_write_fails():
    drive, counters = FakeDrive(fail_frequency=True), FakeCounters()
    drive.last_hz = 20.0
    soft_stop(drive, counters, 0.0)
    assert drive.events == [("run", False)]
    assert counters.counts["err.comm.fail"] == 1


def test_failed_run_removal_is_counted_not_raised():
    class NoStop(FakeDrive):
        def set_running(self, running):
            raise IOError("simulated")

    drive, counters = NoStop(), FakeCounters()
    soft_stop(drive, counters, 0.0)
    assert counters.counts["err.comm.fail"] == 1


def test_guard_passes_explicit_commands_through():
    drive = FakeDrive()
    guard = main.RunCommandGuard(drive)
    guard.set_running(True)
    guard.set_running(False)
    assert drive.events == [("run", True), ("run", False)]
