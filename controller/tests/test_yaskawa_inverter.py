"""Characterization tests for modbus/yaskawa.py as it ran on the real GA700
on 2026-11-23. They pin today's behaviour so the drive-layer refactor can't
change it silently."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from ev40ctl.modbus import yaskawa
from ev40ctl.modbus.yaskawa import SerialModbusBackend, YaskawaInverter, make_inverter

SLAVE = 0x1F
ON_ADDR = 0x0001
ON_VALUE = 9
FREQ_ADDR = 0x0002


def make(backend, retries=2, **kw) -> YaskawaInverter:
    return YaskawaInverter(backend, SLAVE, ON_ADDR, ON_VALUE, FREQ_ADDR, retries, **kw)


class TestRunAndFrequency:
    def test_set_running_true_writes_on_value(self, fake_backend):
        make(fake_backend).set_running(True)
        assert fake_backend.writes() == [(ON_ADDR, ON_VALUE)]

    def test_set_running_false_writes_zero(self, fake_backend):
        make(fake_backend).set_running(False)
        assert fake_backend.writes() == [(ON_ADDR, 0)]

    def test_frequency_written_in_hundredths_of_hz(self, fake_backend):
        inv = make(fake_backend)
        inv.set_frequency_hz(27.063)
        assert fake_backend.writes() == [(FREQ_ADDR, 2706)]
        assert inv.last_hz == pytest.approx(27.063)

    def test_last_hz_starts_at_zero(self, fake_backend):
        assert make(fake_backend).last_hz == 0.0

    def test_all_requests_use_configured_slave(self, fake_backend):
        inv = make(fake_backend)
        inv.set_running(True)
        inv.set_frequency_hz(10)
        inv.read_register(0x20)
        assert {slave for _, slave, _, _ in fake_backend.calls} == {SLAVE}

    def test_status_word_reads_run_register(self, fake_backend):
        fake_backend.regs[ON_ADDR] = 9
        assert make(fake_backend).get_status_word() == 9


class TestRetries:
    def test_transient_write_failure_is_retried(self, fake_backend):
        fake_backend.fail_writes = 2  # retries=2 -> 3 attempts total
        make(fake_backend).set_frequency_hz(5)
        assert fake_backend.regs[FREQ_ADDR] == 500

    def test_persistent_write_failure_raises_and_counts(self, fake_backend):
        errors = []
        fake_backend.fail_writes = 3
        inv = make(fake_backend, on_write_error=lambda: errors.append("w"))
        with pytest.raises(IOError):
            inv.set_running(True)
        assert errors == ["w"]

    def test_failed_frequency_write_keeps_previous_last_hz(self, fake_backend):
        inv = make(fake_backend)
        inv.set_frequency_hz(12)
        fake_backend.fail_writes = 3
        with pytest.raises(IOError):
            inv.set_frequency_hz(30)
        assert inv.last_hz == 12

    def test_persistent_read_failure_raises_and_counts(self, fake_backend):
        errors = []
        fake_backend.fail_reads = 3
        inv = make(fake_backend, on_read_error=lambda: errors.append("r"))
        with pytest.raises(IOError):
            inv.read_register(0x20)
        assert errors == ["r"]


class TestVerifiedParameterWrite:
    def test_write_register_reads_back(self, fake_backend):
        make(fake_backend).write_register(0x030F, 400)
        assert fake_backend.calls[-1] == ("read", SLAVE, 0x030F, None)

    def test_write_register_raises_when_drive_clamps(self, fake_backend):
        fake_backend.clamp[0x0215] = 250
        with pytest.raises(IOError, match="did not verify"):
            make(fake_backend).write_register(0x0215, 300)


class _FakeResult:
    def __init__(self, registers=None, error=False):
        self.registers = registers or []
        self._error = error

    def isError(self):
        return self._error


class _FakeClient:
    """Stands in for pymodbus.client.ModbusSerialClient."""
    last = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.next_read = _FakeResult([0])
        self.transaction = SimpleNamespace(retries=3)  # pymodbus default
        self.retries_seen: list[int] = []
        self.raise_on_read = False
        _FakeClient.last = self

    def connect(self):
        return True

    def read_holding_registers(self, address, count, device_id):
        self.retries_seen.append(self.transaction.retries)
        if self.raise_on_read:
            raise IOError("no response")
        return self.next_read

    def write_register(self, address, value, device_id):
        return _FakeResult()


@pytest.fixture
def fake_client(monkeypatch):
    import pymodbus.client
    monkeypatch.setattr(pymodbus.client, "ModbusSerialClient", _FakeClient)
    return _FakeClient


def serial(local_echo=False) -> SerialModbusBackend:
    return SerialModbusBackend("/dev/ttyAMA0", 115200, "N", 1, 200, local_echo=local_echo)


class TestSerialBackend:
    def test_local_echo_passed_to_pymodbus(self, fake_client):
        serial(local_echo=True)
        assert fake_client.last.kwargs["handle_local_echo"] is True

    def test_timeout_converted_to_seconds(self, fake_client):
        serial()
        assert fake_client.last.kwargs["timeout"] == pytest.approx(0.2)

    def test_echo_guard_rejects_self_echo_without_local_echo(self, fake_client):
        backend = serial(local_echo=False)
        fake_client.last.next_read = _FakeResult([0x1500])  # echo of a 0x0215 read
        with pytest.raises(IOError, match="self-echo"):
            backend.read_holding(SLAVE, 0x0215)

    def test_echo_guard_off_with_local_echo(self, fake_client):
        # C1-01 @0x200 legitimately reads 0, which equals its predicted echo.
        backend = serial(local_echo=True)
        fake_client.last.next_read = _FakeResult([0])
        assert backend.read_holding(SLAVE, 0x0200) == 0

    def test_read_once_disables_pymodbus_retries(self, fake_client):
        """Code-review HIGH: pymodbus retries 3x internally by default; a
        background monitor read must not hold the bus that long."""
        backend = serial(local_echo=True)
        fake_client.last.next_read = _FakeResult([2707])
        assert backend.read_holding_once(SLAVE, 0x0024) == 2707
        assert fake_client.last.retries_seen == [0]
        assert fake_client.last.transaction.retries == 3  # restored

    def test_read_once_restores_retries_after_failure(self, fake_client):
        backend = serial(local_echo=True)
        fake_client.last.raise_on_read = True
        with pytest.raises(IOError):
            backend.read_holding_once(SLAVE, 0x0024)
        assert fake_client.last.transaction.retries == 3

    def test_normal_reads_keep_pymodbus_retries(self, fake_client):
        backend = serial(local_echo=True)
        backend.read_holding(SLAVE, 0x0020)
        assert fake_client.last.retries_seen == [3]

    def test_quiet_inverter_read_uses_single_attempt_path(self, fake_client):
        inv = YaskawaInverter(serial(local_echo=True), SLAVE, ON_ADDR, ON_VALUE, FREQ_ADDR, 2)
        inv.read_register_quiet(0x0024)
        assert fake_client.last.retries_seen == [0]

    def test_error_response_raises(self, fake_client):
        backend = serial()
        fake_client.last.next_read = _FakeResult(error=True)
        with pytest.raises(IOError, match="read failed"):
            backend.read_holding(SLAVE, 0x0020)


class TestFactory:
    def _cfgs(self, backend="mock"):
        modbus = SimpleNamespace(backend=backend, port="/dev/ttyAMA0", baudrate=115200,
                                 parity="N", stopbits=1, timeout_ms=200, local_echo=True)
        inverter = SimpleNamespace(slave_id=SLAVE, on_address=ON_ADDR, on_value=ON_VALUE,
                                   value_address=FREQ_ADDR, retries=2)
        return modbus, inverter

    def test_mock_backend(self):
        inv = make_inverter(*self._cfgs("mock"))
        assert isinstance(inv, YaskawaInverter)
        assert isinstance(inv._backend, yaskawa.MockModbusBackend)

    def test_unknown_backend_rejected(self):
        with pytest.raises(ValueError, match="unknown modbus backend"):
            make_inverter(*self._cfgs("can"))
