"""The Sürücü tab's brand/model catalog stays in step with the adapters."""
from __future__ import annotations

import pytest

from ev40ctl import param_limits
from ev40ctl.drives import SUPPORTED_DRIVERS
from ev40ctl.drives.catalog import CATALOG, validate_selection


def test_every_registered_adapter_has_a_catalog_entry_and_vice_versa():
    assert set(CATALOG) == set(SUPPORTED_DRIVERS)


@pytest.mark.parametrize("brand", sorted(CATALOG))
def test_catalog_entries_are_complete(brand):
    b = CATALOG[brand]
    assert b["name"] and b["label_example"]
    assert b["models"], "at least one model"
    for m in b["models"]:
        assert m["id"] and m["name"] and m["note"]
        assert m["status"] in ("tested", "untested")
    assert b["panel_steps"] and all({"param", "value", "why"} <= set(s) for s in b["panel_steps"])
    assert b["auto_steps"] and b["motor_steps"]
    for p in b["common_params"]:
        assert {"label", "desc", "value"} <= set(p)


def test_only_the_field_proven_model_is_marked_tested():
    tested = [(b, m["id"]) for b, e in CATALOG.items() for m in e["models"] if m["status"] == "tested"]
    assert tested == [("yaskawa", "ga700")]


def test_abb_common_params_are_valid_labels():
    from ev40ctl.drives.abb import AbbDrive
    from types import SimpleNamespace
    d = AbbDrive(SimpleNamespace())
    for p in CATALOG["abb"]["common_params"]:
        d.resolve_param(p["label"], None)   # raises if not "xx.yy" in range


def test_validate_selection():
    validate_selection("yaskawa", "ga700")
    validate_selection("ABB", "acs580")
    validate_selection(None, None)
    with pytest.raises(ValueError, match="Bilinmeyen"):
        validate_selection("lenze", "i550")
    with pytest.raises(ValueError, match="model"):
        validate_selection("abb", "ga700")


def test_inverter_settings_limits():
    lim = param_limits.merge(None)
    param_limits.validate("inverter", {"slave_id": 31, "frequency_scaling_hz": 50.0}, lim)
    with pytest.raises(ValueError):
        param_limits.validate("inverter", {"slave_id": 0}, lim)
    with pytest.raises(ValueError):
        param_limits.validate("inverter", {"slave_id": 31.5}, lim)
    with pytest.raises(ValueError):
        param_limits.validate("inverter", {"frequency_scaling_hz": 5}, lim)
    param_limits.validate("inverter", {"driver": "abb", "model": "acs580"}, lim)  # strings pass through
