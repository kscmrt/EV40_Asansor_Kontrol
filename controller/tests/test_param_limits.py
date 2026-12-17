"""Parameter range table, drive-specific overrides, and their enforcement
in ConfigStore / the HTTP API."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

from ev40ctl import param_limits
from ev40ctl.api.server import start_server
from ev40ctl.config_store import ConfigStore
from ev40ctl.control.hydraulics import Installation
from ev40ctl.drives import SUPPORTED_DRIVERS, make_drive
from ev40ctl.drives.yaskawa import YaskawaDrive
from ev40ctl.param_limits import Limit

LIMITS = param_limits.merge(None)


# --- validate -------------------------------------------------------------

def test_in_range_values_pass():
    param_limits.validate("curve", {"nominal_speed_ms": 0.6, "levelling_speed_ms": 0.15}, LIMITS)


@pytest.mark.parametrize("value", [0.0, 1.21, 5])
def test_out_of_range_rejected_with_range_in_message(value):
    with pytest.raises(ValueError, match="0.05 … 1.2"):
        param_limits.validate("curve", {"nominal_speed_ms": value}, LIMITS)


def test_bounds_are_inclusive():
    param_limits.validate("curve", {"nominal_speed_ms": 0.05}, LIMITS)
    param_limits.validate("curve", {"nominal_speed_ms": 1.2}, LIMITS)


@pytest.mark.parametrize("value", ["0.5", True, float("nan"), float("inf")])
def test_non_numbers_rejected(value):
    with pytest.raises(ValueError):
        param_limits.validate("curve", {"nominal_speed_ms": value}, LIMITS)


def test_null_only_where_allowed():
    param_limits.validate("limits", {"power_limit_kw": None, "frequency_increase_pct": None}, LIMITS)
    with pytest.raises(ValueError, match="boş"):
        param_limits.validate("curve", {"acc_time_s": None}, LIMITS)


def test_whole_number_steps_enforced():
    param_limits.validate("motor", {"pole_count": 4}, LIMITS)
    with pytest.raises(ValueError):
        param_limits.validate("motor", {"pole_count": 3}, LIMITS)
    with pytest.raises(ValueError):
        param_limits.validate("installation", {"number_of_rams": 1.5}, LIMITS)


def test_unknown_keys_and_sections_pass_through():
    # Learning writes min_raise_bar etc.; model codes are strings.
    param_limits.validate("curve", {"min_raise_bar": 999}, LIMITS)
    param_limits.validate("motor", {"model": "SBBL934"}, LIMITS)
    param_limits.validate("pump", {"model": "x"}, LIMITS)


def test_noload_current_must_be_below_rated_current_using_stored_values():
    with pytest.raises(ValueError, match="noload"):
        param_limits.validate("motor", {"noload_current_a": 50}, LIMITS, current={"current_a": 47})
    param_limits.validate("motor", {"noload_current_a": 6}, LIMITS, current={"current_a": 47})


def test_alarm_min_must_be_below_max_but_zero_zero_is_off():
    param_limits.validate("limits", {"alarm1_low_bar": 0, "alarm1_high_bar": 0}, LIMITS)
    with pytest.raises(ValueError, match="alarm1"):
        param_limits.validate("limits", {"alarm1_low_bar": 50}, LIMITS, current={"alarm1_high_bar": 40})


def test_shipped_config_values_are_within_limits():
    """The repo's controller.yaml should load into the UI without red fields
    -- except values known to be outside the manual's range."""
    from ev40ctl.config import Config
    from pathlib import Path
    cfg = Config.load(Path(__file__).resolve().parent.parent / "config" / "controller.yaml")
    known_out = {("curve", "re_levelling_speed_ms"), ("speeds", "re_levelling")}
    for section, values in (("motor", cfg.motor), ("curve", cfg.curve), ("loss", cfg.loss),
                            ("limits", cfg.limits), ("installation", cfg.installation),
                            ("speeds", cfg.speeds)):
        for key, value in values.items():
            if (section, key) in known_out or key not in LIMITS.get(section, {}):
                continue
            param_limits.check_value(section, key, value, LIMITS[section][key])


# --- drive overrides --------------------------------------------------------

def yaskawa(**kw):
    return YaskawaDrive(inverter=SimpleNamespace(last_hz=0.0), **kw)


def test_yaskawa_400v_class_narrows_motor_voltage():
    lim = param_limits.merge(yaskawa().param_limits())
    assert (lim["motor"]["voltage"].min, lim["motor"]["voltage"].max) == (310, 510)
    lim200 = param_limits.merge(yaskawa(voltage_class=200).param_limits())
    assert lim200["motor"]["voltage"].max == 255


def test_yaskawa_motor_current_follows_drive_rating_only_when_known():
    assert param_limits.merge(yaskawa().param_limits())["motor"]["current_a"] == \
        param_limits.GENERIC_LIMITS["motor"]["current_a"]
    cur = param_limits.merge(yaskawa(rated_current_a=45).param_limits())["motor"]["current_a"]
    assert (cur.min, cur.max) == (4.5, 90.0)


def test_yaskawa_torque_gain_offset_is_c4_01_range():
    lim = param_limits.merge(yaskawa().param_limits())["loss"]["torque_gain_offset"]
    assert (lim.min, lim.max) == (0, 250)


def test_yaskawa_rejects_bad_voltage_class_and_rating():
    with pytest.raises(ValueError):
        yaskawa(voltage_class=230)
    with pytest.raises(ValueError):
        yaskawa(rated_current_a=0)


@pytest.mark.parametrize("driver", SUPPORTED_DRIVERS)
def test_every_drive_returns_mergeable_limits(driver):
    modbus = SimpleNamespace(backend="mock", port="", baudrate=115200, parity="N",
                             stopbits=1, timeout_ms=200, local_echo=False)
    inverter = SimpleNamespace(driver=driver, model="test", slave_id=1, on_address=1,
                               on_value=9, value_address=2, retries=0)
    overrides = make_drive(modbus, inverter).param_limits()
    for keys in overrides.values():
        for lim in keys.values():
            assert isinstance(lim, Limit) and lim.min < lim.max and lim.step > 0
    json.dumps(param_limits.to_json(param_limits.merge(overrides)))


# --- enforcement: ConfigStore + HTTP ----------------------------------------

YAML = """\
installation:
  ram_diameter_mm: 110
  number_of_rams: 1
  suspension_ratio: 2
  rated_flow_lpm: 180
  rated_frequency_hz: 50.0
  conversion_factor: 1.13
  conversion_offset: 0
speeds:
  high: 0.6
curve:
  nominal_speed_ms: 0.6  # keep me
motor:
  current_a: 47
"""


@pytest.fixture
def store(tmp_path):
    path = tmp_path / "controller.yaml"
    path.write_text(YAML, encoding="utf-8")
    inst = Installation(ram_diameter_mm=110, number_of_rams=1, suspension_ratio=2,
                        rated_flow_lpm=180, rated_frequency_hz=50.0,
                        conversion_factor=1.13, conversion_offset=0)
    s = ConfigStore(path, inst, {"high": 0.6},
                    sections={"curve": {"nominal_speed_ms": 0.6}, "motor": {"current_a": 47}},
                    validator=lambda n, v, c: param_limits.validate(n, v, LIMITS, c))
    return s, path


def test_store_rejects_and_changes_nothing(store):
    s, path = store
    before = path.read_text(encoding="utf-8")
    # One good section + one bad: the whole update is refused.
    with pytest.raises(ValueError):
        s.update({"motor": {"rpm": 2900}, "curve": {"nominal_speed_ms": 9}})
    assert s.get_section("curve")["nominal_speed_ms"] == 0.6
    assert "rpm" not in s.get_section("motor")
    assert path.read_text(encoding="utf-8") == before


def test_store_accepts_valid_update_and_keeps_comments(store):
    s, path = store
    s.update_section("curve", {"nominal_speed_ms": 0.8})
    assert s.get_section("curve")["nominal_speed_ms"] == 0.8
    assert "# keep me" in path.read_text(encoding="utf-8")


def test_store_validates_installation_and_speeds(store):
    s, _ = store
    with pytest.raises(ValueError):
        s.update_section("installation", {"ram_diameter_mm": 5})
    with pytest.raises(ValueError):
        s.update({"speeds": {"high": 3}})


def test_http_returns_400_with_reason(store):
    s, _ = store
    server = start_server("127.0.0.1", 0, lambda: {}, None, s.snapshot, s.update,
                          s.get_section, s.update_section,
                          extra_routes={"GET": {"/data/param_limits": lambda: param_limits.to_json(LIMITS)}})
    port = server.server_address[1]
    try:
        def post(path, body):
            req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                return e.code, json.loads(e.read())

        code, body = post("/data/curve", {"nominal_speed_ms": 2})
        assert code == 400 and body["ok"] is False and "1.2" in body["error"]
        code, body = post("/config", {"speeds": {"high": 2}})
        assert code == 400 and body["ok"] is False
        code, body = post("/data/curve", {"nominal_speed_ms": 0.7})
        assert code == 200 and body["ok"] is True

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/data/param_limits", timeout=5) as r:
            limits = json.loads(r.read())
        assert limits["curve"]["nominal_speed_ms"] == {"min": 0.05, "max": 1.2, "step": 0.01, "nullable": False}
    finally:
        server.shutdown()
        server.server_close()


def test_motor_values_measured_by_autotuning_may_be_empty():
    # The Pi's own config has resistance_ohm: null; motor_init skips None.
    lim = param_limits.merge(yaskawa().param_limits())
    param_limits.validate("motor", {"resistance_ohm": None, "noload_current_a": None}, lim)
    with pytest.raises(ValueError):
        param_limits.validate("motor", {"current_a": None}, lim)
