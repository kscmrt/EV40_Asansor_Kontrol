import hashlib
from pathlib import Path
import runpy
import subprocess
import sys

import pytest


DEPLOY = Path(__file__).resolve().parents[1] / "deploy"
SCRIPT = DEPLOY / "prepare_ap.py"
render = runpy.run_path(str(SCRIPT))["render"]


def test_wpa2_config_has_no_plaintext_passphrase():
    password = "sample-secret-42"
    config = render(password, password)
    settings = dict(line.split("=", 1) for line in config.splitlines() if "=" in line and not line.startswith("#"))
    assert settings["ssid"] == "ev40m"
    assert settings["wpa"] == "2"
    assert settings["wpa_key_mgmt"] == "WPA-PSK"
    assert settings["rsn_pairwise"] == "CCMP"
    assert settings["wpa_psk"] == hashlib.pbkdf2_hmac("sha1", password.encode(), b"ev40m", 4096, 32).hex()
    assert password not in config


@pytest.mark.parametrize("bad", ["", "short", " " * 12, "a" * 64, "BURAYA-SIFRE-YAZIN", "abcdefghijklm\nwpa=0"])
def test_invalid_passphrase_is_rejected(bad):
    with pytest.raises(ValueError):
        render(bad, bad)


def test_confirmation_is_required():
    with pytest.raises(ValueError):
        render("unique-example", "different-example")


def test_noninteractive_install_stops_before_changes(tmp_path):
    stage = tmp_path / "stage"
    stage.write_bytes(b"untouched")
    result = subprocess.run([sys.executable, str(SCRIPT), str(stage)], input=b"", capture_output=True)
    assert result.returncode != 0
    assert stage.read_bytes() == b"untouched"
    script = (DEPLOY / "install-wifi-ap.sh").read_text(encoding="utf-8")
    assert script.index("prepare_ap.py") < script.index("apt-get update")
    assert 'install -o root -g root -m 600 "$staged"' in script
