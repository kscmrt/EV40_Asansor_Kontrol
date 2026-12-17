"""Live-editable configuration store.

Lets the web UI (or any API client) read and update config sections without
restarting the controller, and persists changes back to controller.yaml --
using ruamel.yaml's round-trip mode so the file's comments and layout
survive the edit, instead of being clobbered by a from-scratch dump.

Sections are plain dicts of scalars (motor, curve, limits, loss, mode,
system) plus the two typed ones (installation, speeds) that existed before.
"""
from __future__ import annotations

import io

import logging
import threading
from pathlib import Path
from typing import Callable

from ruamel.yaml import YAML

from ev40ctl.control.hydraulics import Installation
from ev40ctl.fsutil import atomic_write_text

logger = logging.getLogger("ev40ctl.config_store")

_yaml = YAML()
_yaml.preserve_quotes = True

INSTALLATION_FIELDS = (
    "ram_diameter_mm", "number_of_rams", "suspension_ratio",
    "rated_flow_lpm", "rated_frequency_hz", "conversion_factor", "conversion_offset",
)

PLAIN_SECTIONS = ("motor", "curve", "limits", "loss", "mode", "inverter", "pump", "learn", "encoder", "io")


class ConfigStore:
    def __init__(self, path: str | Path, installation: Installation, speeds: dict[str, float],
                 sections: dict[str, dict], on_change: Callable[[], None] | None = None,
                 validator: Callable[[str, dict, dict], None] | None = None) -> None:
        self._path = Path(path)
        # validator(section, new_values, current_section): raises ValueError
        # to reject an update (see param_limits.validate). Nothing is
        # changed or persisted when any section of an update is rejected.
        self._validator = validator
        self._lock = threading.Lock()
        self.installation = installation
        self.speeds = speeds
        self.sections = sections  # {"motor": {...}, "curve": {...}, "limits": {...}, "loss": {...}, "mode": {...}}
        self._on_change = on_change

    def snapshot(self) -> dict:
        with self._lock:
            out = {
                "installation": {k: getattr(self.installation, k) for k in INSTALLATION_FIELDS},
                "speeds": dict(self.speeds),
            }
            out.update({name: dict(data) for name, data in self.sections.items()})
            return out

    def get_section(self, name: str) -> dict:
        with self._lock:
            return self._section_unlocked(name)

    def _section_unlocked(self, name: str) -> dict:
        if name == "installation":
            return {k: getattr(self.installation, k) for k in INSTALLATION_FIELDS}
        if name == "speeds":
            return dict(self.speeds)
        return dict(self.sections.get(name, {}))

    def update(self, data: dict) -> None:
        with self._lock:
            if self._validator is not None:
                for name, values in data.items():
                    if isinstance(values, dict):
                        self._validator(name, values, self._section_unlocked(name))
            if "installation" in data:
                for key in INSTALLATION_FIELDS:
                    if key in data["installation"]:
                        setattr(self.installation, key, data["installation"][key])

            if "speeds" in data:
                self.speeds.update(data["speeds"])

            for name in PLAIN_SECTIONS:
                if name in data:
                    self.sections.setdefault(name, {}).update(data[name])

            self._persist()

        if self._on_change:
            self._on_change()

    def update_section(self, name: str, data: dict) -> None:
        self.update({name: data})

    def _persist(self) -> None:
        doc = _yaml.load(self._path.read_text(encoding="utf-8"))

        for key in INSTALLATION_FIELDS:
            doc["installation"][key] = getattr(self.installation, key)

        for key, value in self.speeds.items():
            doc["speeds"][key] = value

        for name in PLAIN_SECTIONS:
            if name in self.sections:
                doc.setdefault(name, {})
                for key, value in self.sections[name].items():
                    doc[name][key] = value

        buf = io.StringIO()
        _yaml.dump(doc, buf)
        atomic_write_text(self._path, buf.getvalue())
        logger.info("persisted config to %s", self._path)
