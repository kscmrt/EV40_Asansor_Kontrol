"""Minimal systemd notify client (READY / WATCHDOG), stdlib only.

With `Type=notify` and `WatchdogSec=` in ev40-controller.service, systemd
restarts the service if the main loop stops sending WATCHDOG=1 (hang or
deadlock). Without $NOTIFY_SOCKET (tests, manual start) every call is a
no-op.
"""
from __future__ import annotations

import os
import socket


def notify(message: str) -> bool:
    address = os.environ.get("NOTIFY_SOCKET")
    if not address:
        return False
    if address.startswith("@"):
        address = "\0" + address[1:]          # abstract namespace socket
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.connect(address)
            sock.sendall(message.encode("utf-8"))
        return True
    except OSError:
        return False
