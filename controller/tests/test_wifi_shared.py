"""src/ev40ctl/wifi.py: request/status files between the web API and the
root WiFi watcher, and input checks on SSID/password."""
from __future__ import annotations

import pytest

from ev40ctl import wifi


@pytest.mark.parametrize("ssid,password", [
    ("Santiye", "12345678"), ("Murat iPhone’u", ""), ("x" * 32, "a" * 63), ("Ofis", "ab" * 32),
])
def test_valid_credentials(ssid, password):
    assert wifi.validate(ssid, password) == (ssid, password)


@pytest.mark.parametrize("ssid,password", [
    ("", "12345678"), ("x" * 33, "12345678"), ("a\nb", "12345678"), ("Ofis", "1234567"),
    ("Ofis", "g" * 64), ("Ofis", "şifreşifre"), (None, "12345678"), ("Ofis", 12345678),
])
def test_invalid_credentials(ssid, password):
    with pytest.raises(ValueError):
        wifi.validate(ssid, password)


def test_request_roundtrip_and_status(tmp_path):
    request_id = wifi.write_request(tmp_path, "Santiye", "12345678")
    assert wifi.read_status(tmp_path)["state"] == "waiting"
    req = wifi.take_request(tmp_path)
    assert req["id"] == request_id and req["password"] == "12345678"
    assert wifi.take_request(tmp_path) is None
    wifi.write_status(tmp_path, request_id, "ok", "Santiye", "bağlandı")
    assert wifi.read_status(tmp_path)["message"] == "bağlandı"


def test_invalid_request_is_not_written(tmp_path):
    with pytest.raises(ValueError):
        wifi.write_request(tmp_path, "Santiye", "kisa")
    assert not (tmp_path / wifi.REQUEST_FILE).exists()


def test_tail(tmp_path):
    f = tmp_path / "x.log"
    f.write_text("\n".join(str(i) for i in range(10)), encoding="utf-8")
    assert wifi.tail(f, 3) == ["7", "8", "9"]
    assert wifi.tail(tmp_path / "yok.log", 3) == []
