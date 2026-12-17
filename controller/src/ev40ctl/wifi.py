"""WiFi pieces shared by the web API (runs as `lift`) and the WiFi watcher
(deploy/wifi_jumper_watch.py, runs as root).

Only root may change the network, so the API never calls nmcli to connect.
It writes a request file into the data folder. The watcher picks it up,
connects, and writes the result into a status file the API reads back:

    data/wifi_request.json   {"id", "ssid", "password"}    API -> watcher
    data/wifi_status.json    {"id", "state", "ssid", ...}  watcher -> API
    data/wifi.log            the watcher's own log         watcher -> API

The watcher runs as root and reads a file the web user wrote, so it checks
the request again with `validate` and passes SSID and password to nmcli
only as separate arguments, never through a shell.
"""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from ev40ctl.fsutil import atomic_write_text

REQUEST_FILE = "wifi_request.json"
STATUS_FILE = "wifi_status.json"
LOG_FILE = "wifi.log"
USER_PROFILE_PREFIX = "ev40-ag-"   # NetworkManager profiles saved from the web UI


def parse_scan(text: str) -> list[tuple[str, str, int]]:
    """(ssid, security, signal) from `nmcli -t -f SSID,SECURITY,SIGNAL device
    wifi list`; ':' inside an SSID is escaped as '\\:'. Hidden (empty) SSIDs
    are dropped, duplicates keep the strongest signal."""
    best: dict[str, tuple[str, int]] = {}
    for line in text.splitlines():
        parts = line.replace("\\:", "\0").rsplit(":", 2)
        if len(parts) != 3:
            continue
        ssid, security, signal = (x.replace("\0", ":") for x in parts)
        if not ssid:
            continue
        try:
            level = int(signal)
        except ValueError:
            level = 0
        if ssid not in best or level > best[ssid][1]:
            best[ssid] = (security, level)
    return [(ssid, sec, lvl) for ssid, (sec, lvl) in best.items()]


def validate(ssid, password) -> tuple[str, str]:
    """Return (ssid, password) or raise ValueError with a Turkish message.
    Empty password = open network. WPA needs 8-63 printable ASCII
    characters (or 64 hex digits)."""
    if not isinstance(ssid, str) or not isinstance(password, str):
        raise ValueError("Ağ adı ve şifre metin olmalı")
    if not ssid or len(ssid.encode("utf-8")) > 32:
        raise ValueError("Ağ adı 1-32 bayt olmalı")
    if any(ord(c) < 32 or ord(c) == 127 for c in ssid):
        raise ValueError("Ağ adında kontrol karakteri olamaz")
    if password:
        is_hex_key = len(password) == 64 and all(c in "0123456789abcdefABCDEF" for c in password)
        if not is_hex_key and not (8 <= len(password) <= 63):
            raise ValueError("Şifre 8-63 karakter olmalı (şifresiz ağ için boş bırakın)")
        if any(not (32 <= ord(c) < 127) for c in password):
            raise ValueError("Şifrede Türkçe harf veya özel karakter olamaz (WPA kuralı)")
    return ssid, password


def write_request(data_dir: str | Path, ssid: str, password: str) -> str:
    """Queue a connect request for the watcher; returns its id."""
    ssid, password = validate(ssid, password)
    request_id = uuid.uuid4().hex[:12]
    path = Path(data_dir) / REQUEST_FILE
    atomic_write_text(path, json.dumps({"id": request_id, "ssid": ssid, "password": password,
                                        "time": time.time()}))
    path.chmod(0o600)        # the password stays readable only by lift (and root)
    write_status(data_dir, request_id, "waiting", ssid, "Wi-Fi servisine iletildi")
    return request_id


def take_request(data_dir: str | Path) -> dict | None:
    """Read and delete a pending request (watcher side)."""
    path = Path(data_dir) / REQUEST_FILE
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return None
    try:
        path.unlink()
    except OSError:
        pass
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {"id": "", "error": "istek dosyası okunamadı"}
    return data if isinstance(data, dict) else {"id": "", "error": "istek biçimi hatalı"}


def write_status(data_dir: str | Path, request_id: str, state: str, ssid: str,
                 message: str) -> None:
    """state: waiting | connecting | ok | failed."""
    atomic_write_text(Path(data_dir) / STATUS_FILE, json.dumps({
        "id": request_id, "state": state, "ssid": ssid, "message": message,
        "time": time.time()}, ensure_ascii=False))


def read_status(data_dir: str | Path) -> dict | None:
    try:
        data = json.loads((Path(data_dir) / STATUS_FILE).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def tail(path: str | Path, lines: int) -> list[str]:
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return text.splitlines()[-lines:]
