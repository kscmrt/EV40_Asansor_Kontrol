"""Minimal status/debug HTTP API, stdlib only (no Flask dependency).

Own design, own endpoints -- a fresh, small surface for your own controller,
not an attempt to mimic any other product's API shape.

  GET  /status                        -> current readings + direction states
  GET  /config                        -> full config snapshot (installation, speeds, motor, curve, limits, loss, mode)
  POST /config                        -> merge-update any of the above sections, persists to controller.yaml
  GET  /data/<section>                 -> single section (motor|curve|limits|loss|mode|installation|speeds|inverter|pump|learn|encoder|io)
  GET  /data/catalog/motors            -> SB Lift Motor catalog (see catalog/sb_motors.py)
  GET  /data/catalog/pumps             -> SEIM PA/PAVE pump catalog (see catalog/seim_pumps.py)
  POST /data/<section>                 -> update a single section
  POST /mock/input  {pin, value}       -> (mock gpio backend only) simulate an input
  + whatever is passed in `extra_routes`
"""
from __future__ import annotations

import hmac
import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

logger = logging.getLogger("ev40ctl.api")

STATIC_DIR = Path(__file__).resolve().parent / "static"

MAX_BODY_BYTES = 256 * 1024

CONFIG_SECTIONS = ("installation", "speeds", "motor", "curve", "limits", "loss", "mode", "inverter", "pump", "learn", "encoder", "io")


class Handler(BaseHTTPRequestHandler):
    status_provider: Callable[[], dict]
    mock_input_handler: Callable[[int, bool], None] | None = None
    config_provider: Callable[[], dict] | None = None
    config_update_handler: Callable[[dict], None] | None = None
    section_getter: Callable[[str], dict] | None = None
    section_updater: Callable[[str, dict], None] | None = None
    extra_get: dict[str, Callable[[], dict]] = {}
    extra_post: dict[str, Callable[[dict], dict | None]] = {}
    diagnostics_provider: Callable[[], bytes] | None = None
    # write_guard(path) -> error text, or None if the POST may run now
    # (main.py: settings and drive writes only while the car stands still).
    write_guard: Callable[[str], str | None] | None = None
    service_pin: str = ""

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        logger.debug(format, *args)

    def _send_json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path, content_type: str) -> None:
        try:
            body = path.read_bytes()
        except OSError:
            self._send_json(404, {"error": "not found"})
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/status":
            self._send_json(200, self.status_provider())
        elif self.path == "/config" and self.config_provider:
            self._send_json(200, self.config_provider())
        elif self.path.startswith("/data/") and self.section_getter:
            name = self.path[len("/data/"):]
            if name in CONFIG_SECTIONS:
                self._send_json(200, self.section_getter(name))
            elif name in self.extra_get:
                self._send_json(200, self.extra_get[name]())
            else:
                self._send_json(404, {"error": "unknown section"})
        elif self.path in ("/", "/index.html"):
            self._send_file(STATIC_DIR / "index.html", "text/html; charset=utf-8")
        elif self.path == "/diagnostics.zip" and self.diagnostics_provider:
            body = self.diagnostics_provider()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="ev40-teshis.zip"')
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "invalid Content-Length"})
            return
        if length < 0 or length > MAX_BODY_BYTES:
            self._send_json(413, {"error": "request too large"})
            return
        body = self.rfile.read(length) if length else b"{}"
        try:
            data = json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json(400, {"error": "invalid json"})
            return
        if self.service_pin and self.path != "/mock/input":
            provided = str(self.headers.get("X-Service-Pin", ""))
            if not hmac.compare_digest(provided, self.service_pin):
                self._send_json(401, {"ok": False, "error": "Servis PIN gerekli veya hatalı"})
                return
        if self.write_guard is not None:
            refusal = self.write_guard(self.path)
            if refusal:
                self._send_json(409, {"ok": False, "error": refusal})
                return

        if self.path == "/mock/input" and self.mock_input_handler:
            self.mock_input_handler(int(data["pin"]), bool(data["value"]))
            self._send_json(200, {"ok": True})
        elif self.path == "/config" and self.config_update_handler:
            try:
                self.config_update_handler(data)
            except ValueError as e:  # out-of-range setting (param_limits)
                self._send_json(400, {"ok": False, "error": str(e)})
                return
            self._send_json(200, {"ok": True})
        elif self.path.startswith("/data/") and self.path.endswith("/clear"):
            key = self.path[len("/data/"):]
            if key in self.extra_post:
                result = self.extra_post[key](data)
                self._send_json(200, result or {"ok": True})
            else:
                self._send_json(404, {"error": "not found"})
        elif self.path.startswith("/data/") and self.section_updater:
            name = self.path[len("/data/"):]
            if name in CONFIG_SECTIONS:
                try:
                    self.section_updater(name, data)
                except ValueError as e:  # out-of-range setting (param_limits)
                    self._send_json(400, {"ok": False, "error": str(e)})
                    return
                self._send_json(200, {"ok": True})
            elif name in self.extra_post:
                result = self.extra_post[name](data)
                self._send_json(200, result or {"ok": True})
            else:
                self._send_json(404, {"error": "unknown section"})
        else:
            self._send_json(404, {"error": "not found"})


def start_server(host: str, port: int, status_provider: Callable[[], dict],
                  mock_input_handler: Callable[[int, bool], None] | None = None,
                  config_provider: Callable[[], dict] | None = None,
                  config_update_handler: Callable[[dict], None] | None = None,
                  section_getter: Callable[[str], dict] | None = None,
                  section_updater: Callable[[str, dict], None] | None = None,
                  extra_routes: dict[str, dict[str, Callable]] | None = None,
                  write_guard: Callable[[str], str | None] | None = None,
                  diagnostics_provider: Callable[[], bytes] | None = None,
                  service_pin: str = "") -> ThreadingHTTPServer:
    Handler.status_provider = staticmethod(status_provider)
    Handler.mock_input_handler = staticmethod(mock_input_handler) if mock_input_handler else None
    Handler.config_provider = staticmethod(config_provider) if config_provider else None
    Handler.config_update_handler = staticmethod(config_update_handler) if config_update_handler else None
    Handler.section_getter = staticmethod(section_getter) if section_getter else None
    Handler.section_updater = staticmethod(section_updater) if section_updater else None
    Handler.write_guard = staticmethod(write_guard) if write_guard else None
    Handler.diagnostics_provider = staticmethod(diagnostics_provider) if diagnostics_provider else None
    Handler.service_pin = str(service_pin or "")

    extra_routes = extra_routes or {}
    extra_get = {}
    for path, fn in extra_routes.get("GET", {}).items():
        extra_get[path[len("/data/"):] if path.startswith("/data/") else path] = fn
    extra_post = {}
    for path, fn in extra_routes.get("POST", {}).items():
        extra_post[path[len("/data/"):] if path.startswith("/data/") else path] = fn
    Handler.extra_get = extra_get
    Handler.extra_post = extra_post

    server = ThreadingHTTPServer((host, port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    logger.info("api listening on http://%s:%d", host, port)
    return server
