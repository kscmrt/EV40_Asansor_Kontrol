"""Shared test fixtures.

Tests run on a dev machine (no Pi, no drive): `src/` is put on sys.path so
`import ev40ctl...` works without installing the package, and drives are
exercised through an in-memory Modbus backend that records every call.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


class FakeBackend:
    """In-memory Modbus backend: holds registers, records calls, and can be
    told to fail the next N reads/writes to exercise retry handling."""

    def __init__(self) -> None:
        self.regs: dict[int, int] = {}
        self.calls: list[tuple[str, int, int, int | None]] = []
        self.fail_reads = 0
        self.fail_writes = 0
        # address -> value the "drive" stores instead of what was written,
        # to simulate a drive clamping/rejecting a value.
        self.clamp: dict[int, int] = {}

    def read_holding(self, slave: int, address: int) -> int:
        self.calls.append(("read", slave, address, None))
        if self.fail_reads > 0:
            self.fail_reads -= 1
            raise IOError("simulated read failure")
        return self.regs.get(address, 0)

    def write_holding(self, slave: int, address: int, value: int) -> None:
        self.calls.append(("write", slave, address, value))
        if self.fail_writes > 0:
            self.fail_writes -= 1
            raise IOError("simulated write failure")
        self.regs[address] = self.clamp.get(address, value)

    def writes(self) -> list[tuple[int, int]]:
        """(address, value) of every write call, in order."""
        return [(a, v) for kind, _, a, v in self.calls if kind == "write"]


@pytest.fixture
def fake_backend() -> FakeBackend:
    return FakeBackend()
