"""deploy/wifi_jumper_watch.py -- WiFi mode switching on the Pi.

The Pi has ONE WiFi interface: bringing up one connection drops the other
immediately, so a failed switch must restore the previous mode at once.
And when the Pi fell back to its own hotspot because "prom" wasn't there at
boot, it must return to "prom" later on its own -- but never kick out
someone who is connected to the hotspot right now.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parent.parent / "deploy" / "wifi_jumper_watch.py"


@pytest.fixture
def wj(monkeypatch):
    spec = importlib.util.spec_from_file_location("wifi_jumper_watch", PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # must not need RPi.GPIO at import time
    module.commands = []
    module.fail = set()

    def fake_run(cmd):
        module.commands.append(cmd)
        return not any(name in cmd for name in module.fail)

    monkeypatch.setattr(module, "run", fake_run)
    return module


def ups(module):
    return [c[-1] for c in module.commands if "up" in c]


class TestSwitching:
    def test_jumper_out_joins_prom_and_releases_hotspot(self, wj):
        wj.apply_jumper_out()
        assert ups(wj) == ["preconfigured"]
        assert ["nmcli", "connection", "down", "ev40-ap"] in wj.commands

    def test_failed_prom_join_restores_hotspot(self, wj):
        wj.fail = {"preconfigured"}
        wj.apply_jumper_out()
        assert ups(wj) == ["preconfigured", "ev40-ap"]

    def test_jumper_in_forces_hotspot(self, wj):
        wj.apply_jumper_in()
        assert ups(wj) == ["ev40-ap"]

    def test_failed_hotspot_restores_prom(self, wj):
        wj.fail = {"ev40-ap"}
        wj.apply_jumper_in()
        assert ups(wj) == ["ev40-ap", "preconfigured"]

    def test_client_join_has_bounded_wait(self, wj):
        wj.apply_jumper_out()
        join = next(c for c in wj.commands if c[-1] == "preconfigured")
        assert "--wait" in join


ACTIVE_AP = "ev40-ap:wlan0\nlo:lo\n"
ACTIVE_PROM = "preconfigured:wlan0\nlo:lo\n"


class TestParsing:
    @pytest.mark.parametrize("text,expected", [
        (ACTIVE_AP, "ev40-ap"), (ACTIVE_PROM, "preconfigured"), ("lo:lo\n", None), ("", None)])
    def test_active_wifi_connection(self, wj, text, expected):
        assert wj.parse_active_wifi(text) == expected

    NEIGH = ("10.42.0.23 lladdr aa:bb:cc:dd:ee:ff REACHABLE\n"
             "10.42.0.31 lladdr aa:bb:cc:dd:ee:00 STALE\n"
             "10.42.0.32 lladdr aa:bb:cc:dd:ee:01 router STALE\n"
             "10.42.0.40 FAILED\n"
             "10.42.0.41 INCOMPLETE\n"
             "192.168.137.1 lladdr 11:22:33:44:55:66 REACHABLE\n")

    def test_recently_active_clients_always_count(self, wj):
        assert wj.count_hotspot_clients(self.NEIGH, ping=lambda ip: False) == 1

    def test_stale_entries_count_only_if_they_answer(self, wj):
        # STALE entries can linger for hours after a phone left (code review),
        # so they are probed; an idle-but-connected phone still answers.
        pinged = []

        def ping(ip):
            pinged.append(ip)
            return ip == "10.42.0.31"

        assert wj.count_hotspot_clients(self.NEIGH, ping=ping) == 2
        assert sorted(pinged) == ["10.42.0.31", "10.42.0.32"]

    def test_no_clients(self, wj):
        assert wj.count_hotspot_clients("", ping=lambda ip: True) == 0


class TestBackoff:
    def test_doubles_from_base_up_to_cap(self, wj):
        delays = [wj.retry_delay(n) for n in range(8)]
        assert delays[0] == wj.RETRY_PROM_S
        assert delays[1] == 2 * wj.RETRY_PROM_S
        assert delays[-1] == wj.RETRY_PROM_MAX_S
        assert delays == sorted(delays)


class TestStartup:
    def test_already_on_prom_is_left_alone(self, wj, monkeypatch):
        # a service restart must not bounce a working prom connection
        monkeypatch.setattr(wj, "current_wifi", lambda: "preconfigured")
        wj.apply_jumper_out(skip_if_active=True)
        assert wj.commands == []

    def test_on_hotspot_at_startup_still_joins(self, wj, monkeypatch):
        monkeypatch.setattr(wj, "current_wifi", lambda: "ev40-ap")
        wj.apply_jumper_out(skip_if_active=True)
        assert ups(wj) == ["preconfigured"]


class TestRetryDecision:
    def decide(self, wj, **kw):
        args = dict(jumper_in=False, active="ev40-ap", clients=0, now=1000.0, last_try=0.0)
        args.update(kw)
        return wj.should_retry_prom(**args)

    def test_waits_longer_after_failures(self, wj):
        assert self.decide(wj, now=wj.RETRY_PROM_S + 1, failures=0) is True
        assert self.decide(wj, now=wj.RETRY_PROM_S + 1, failures=1) is False

    def test_idle_fallback_hotspot_retries_prom(self, wj):
        assert self.decide(wj) is True

    def test_not_while_someone_uses_the_hotspot(self, wj):
        assert self.decide(wj, clients=1) is False

    def test_not_when_jumper_forces_hotspot(self, wj):
        assert self.decide(wj, jumper_in=True) is False

    def test_not_when_already_on_prom(self, wj):
        assert self.decide(wj, active="preconfigured") is False

    def test_rate_limited(self, wj):
        assert self.decide(wj, now=100.0, last_try=50.0) is False
        assert self.decide(wj, now=50.0 + wj.RETRY_PROM_S, last_try=50.0) is True


class TestServiceHotspotButton:
    def test_short_press_classified_as_service_hotspot(self, wj):
        assert wj.classify_press(0.2) == "service_hotspot"
        assert wj.classify_press(1.5) == "service_hotspot"
        assert wj.classify_press(2.9) == "service_hotspot"

    def test_long_or_dip_classified_as_local_ap(self, wj):
        assert wj.classify_press(3.0) == "local_ap"
        assert wj.classify_press(5.0) == "local_ap"

    def test_service_hotspot_joins_nearby_and_drops_ap(self, wj, monkeypatch):
        monkeypatch.setattr(wj, "join_nearby", lambda: True)
        assert wj.apply_service_hotspot() is True

    def test_service_hotspot_failure_falls_back_to_ap(self, wj, monkeypatch):
        monkeypatch.setattr(wj, "join_nearby", lambda: False)
        monkeypatch.setattr(wj, "current_wifi", lambda: None)
        assert wj.apply_service_hotspot() is False
        assert ups(wj) == ["ev40-ap"]


class TestTwoPositionWifiDip:
    def test_desired_wifi_mode_truth_table(self, wj):
        assert wj.desired_wifi_mode(False, False) == "off"
        assert wj.desired_wifi_mode(True, False) == "ap"
        assert wj.desired_wifi_mode(False, True) == "tel"
        assert wj.desired_wifi_mode(True, True) == "ap"

    def test_apply_wifi_off_turns_radio_off(self, wj):
        assert wj.apply_wifi_mode("off") is True
        assert ["nmcli", "connection", "down", "ev40-ap"] in wj.commands
        assert ["nmcli", "connection", "down", "ev40-servis"] in wj.commands
        assert ["nmcli", "radio", "wifi", "off"] in wj.commands

    def test_tel_mode_stays_on_working_client_network(self, wj, monkeypatch):
        monkeypatch.setattr(wj, "current_wifi", lambda: "preconfigured")
        assert wj.apply_wifi_mode("tel") is True
        assert ups(wj) == []                       # no scan, no reconnect

    def test_tel_mode_without_any_network_raises_own_hotspot(self, wj, monkeypatch):
        monkeypatch.setattr(wj, "current_wifi", lambda: None)
        monkeypatch.setattr(wj, "join_nearby", lambda: False)
        assert wj.apply_wifi_mode("tel") is False
        assert ups(wj) == ["ev40-ap"]

    def test_parse_scan_handles_escaped_colon_hidden_and_duplicates(self, wj):
        text = "prom:WPA2:70\nev40m::90\n:WPA2:80\nA\\:B:WPA1 WPA2:40\nprom:WPA2:85\nCafe::60\n"
        nets = dict((s, (sec, lvl)) for s, sec, lvl in wj.parse_scan(text))
        assert nets == {"prom": ("WPA2", 85), "ev40m": ("", 90), "A:B": ("WPA1 WPA2", 40),
                        "Cafe": ("", 60)}

    def test_candidates_order_and_skips(self, wj):
        nets = [("Weak", "WPA2", 20), ("prom", "WPA2", 30), ("Strong", "WPA2", 90),
                ("Cafe", "", 95), ("ev40m", "WPA2", 99), ("Refused", "WPA2", 80)]
        known = {"prom": "preconfigured", "Cafe": "ev40-ag-Cafe"}
        got = wj.candidates(nets, known, {"Refused": 200.0}, now=100.0)
        # saved networks first (open "Cafe" too: its profile is saved), then WPA by signal
        assert got == ["Cafe", "prom", "Strong", "Weak"]
        assert "Refused" in wj.candidates(nets, known, {"Refused": 50.0}, now=100.0)

    def test_join_nearby_uses_password_profile_and_remembers_failures(self, wj, monkeypatch):
        monkeypatch.setattr(wj, "saved_networks", lambda: {"prom": "preconfigured"})
        monkeypatch.setattr(wj, "scan_networks", lambda: [("A", "WPA2", 90), ("B", "WPA2", 50)])
        wj._failed_until.clear()
        wj.fail = {"ev40-servis"}                  # every password join fails
        assert wj.join_nearby(now=0.0) is False
        modifies = [c for c in wj.commands if c[:3] == ["nmcli", "connection", "modify"]]
        assert [c[5] for c in modifies] == ["A", "B"]
        assert all("12345678" in c for c in modifies)
        assert set(wj._failed_until) == {"A", "B"}

    def test_board_without_tel_switch_uses_phone_when_jumper_out(self, wj):
        # Old board: no SW_CFG switch, ev40ctl never writes the flag file.
        assert wj.desired_wifi_mode(False, None) == "tel"
        assert wj.desired_wifi_mode(True, None) == "ap"

    def test_read_tel_switch_from_file(self, wj, tmp_path):
        f = tmp_path / "tel"
        assert wj.read_tel_switch(str(f)) is None
        f.write_text("1", encoding="utf-8")
        assert wj.read_tel_switch(str(f)) is True
        f.write_text("0", encoding="utf-8")
        assert wj.read_tel_switch(str(f)) is False


class TestWebUiRequest:
    def test_saved_networks_from_profiles(self, wj, monkeypatch):
        outputs = {"802-11-wireless.ssid": "prom\n",
                   "NAME": "preconfigured\nev40-ap\nev40-ag-Santiye\nev40-servis\n"}
        monkeypatch.setattr(wj, "capture", lambda cmd: outputs[cmd[2]])
        assert wj.saved_networks() == {"prom": "preconfigured", "Santiye": "ev40-ag-Santiye"}

    def test_request_joins_and_saves_profile(self, wj, monkeypatch, tmp_path):
        monkeypatch.setattr(wj, "_profile_exists", lambda name: False)
        monkeypatch.setattr(wj, "current_wifi", lambda: "preconfigured")
        wj.shared.write_request(tmp_path, "Santiye", "sifre1234")
        assert wj.handle_request(tmp_path) is True
        add = next(c for c in wj.commands if c[:3] == ["nmcli", "connection", "add"])
        assert add[add.index("con-name") + 1] == "ev40-ag-Santiye"
        assert add[add.index("wifi-sec.psk") + 1] == "sifre1234"
        assert ups(wj) == ["ev40-ag-Santiye"]
        status = wj.shared.read_status(tmp_path)
        assert status["state"] == "ok" and status["ssid"] == "Santiye"
        assert "sifre1234" not in (tmp_path / "wifi_status.json").read_text(encoding="utf-8")
        assert wj.handle_request(tmp_path) is False          # request consumed

    def test_failed_request_restores_previous_and_drops_new_profile(self, wj, monkeypatch, tmp_path):
        monkeypatch.setattr(wj, "_profile_exists", lambda name: False)
        monkeypatch.setattr(wj, "current_wifi", lambda: "preconfigured")
        joins = []
        monkeypatch.setattr(wj, "_join", lambda name: joins.append(name) or name != "ev40-ag-Santiye")
        wj.shared.write_request(tmp_path, "Santiye", "yanlis123")
        wj.handle_request(tmp_path)
        assert ["nmcli", "connection", "delete", "ev40-ag-Santiye"] in wj.commands
        assert joins == ["ev40-ag-Santiye", "preconfigured"]
        assert wj.shared.read_status(tmp_path)["state"] == "failed"

    def test_tampered_request_is_rejected(self, wj, tmp_path):
        (tmp_path / "wifi_request.json").write_text(
            '{"id": "x", "ssid": "a", "password": "short"}', encoding="utf-8")
        assert wj.handle_request(tmp_path) is True
        assert wj.commands == []                               # nmcli never ran
        assert wj.shared.read_status(tmp_path)["state"] == "failed"


class TestTwoPositionWifiDip:
    def test_desired_wifi_mode_truth_table(self, wj):
        assert wj.desired_wifi_mode(False, False) == "off"
        assert wj.desired_wifi_mode(True, False) == "ap"
        assert wj.desired_wifi_mode(False, True) == "tel"
        assert wj.desired_wifi_mode(True, True) == "ap"

    def test_apply_wifi_off_turns_radio_off(self, wj, monkeypatch):
        monkeypatch.setattr(wj, "current_wifi", lambda: None)
        assert wj.apply_wifi_mode("off") is True
        assert ["nmcli", "connection", "down", "ev40-ap"] in wj.commands
        assert ["nmcli", "radio", "wifi", "off"] in wj.commands

    def test_apply_wifi_mode_tel_does_not_open_ap_on_failure(self, wj, monkeypatch):
        monkeypatch.setattr(wj, "current_wifi", lambda: None)
        monkeypatch.setattr(wj, "join_nearby", lambda: False)
        assert wj.apply_wifi_mode("tel") is False
        assert ["nmcli", "radio", "wifi", "on"] in wj.commands
        assert "ev40-ap" not in ups(wj)

    def test_read_tel_switch_from_file(self, wj, tmp_path):
        f = tmp_path / "tel"
        assert not wj.read_tel_switch(str(f))
        f.write_text("1", encoding="utf-8")
        assert wj.read_tel_switch(str(f)) is True
        f.write_text("0", encoding="utf-8")
        assert wj.read_tel_switch(str(f)) is False
