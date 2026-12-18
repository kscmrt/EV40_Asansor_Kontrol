"""Prepare the legacy access point configuration before touching services."""
import getpass
import hashlib
from pathlib import Path
import sys
import warnings


def render(password: str, confirmation: str) -> str:
    if not (12 <= len(password) <= 63 and password.isascii() and password.isprintable()
            and password.strip() and password != "BURAYA-SIFRE-YAZIN"):
        raise ValueError("Use a unique passphrase of 12-63 printable ASCII characters.")
    if password != confirmation:
        raise ValueError("Passphrases do not match.")
    template = Path(__file__).with_name("hostapd.conf").read_text(encoding="ascii")
    lines = [line.strip() for line in template.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    for required in ("ssid=ev40m", "wpa=2", "wpa_key_mgmt=WPA-PSK", "rsn_pairwise=CCMP"):
        prefix = required.split("=")[0] + "="
        if [line for line in lines if line.startswith(prefix)] != [required]:
            raise ValueError("Invalid WPA2 template.")
    if any(line.startswith(("wpa_psk=", "wpa_passphrase=", "bss=")) for line in lines):
        raise ValueError("Unexpected key or secondary BSS in template.")
    psk = hashlib.pbkdf2_hmac("sha1", password.encode("ascii"), b"ev40m", 4096, 32)
    return template.rstrip() + "\nwpa_psk=" + psk.hex() + "\n"


if __name__ == "__main__":
    if not sys.stdin.isatty():
        sys.exit("A terminal is required. No AP configured.")
    warnings.simplefilter("error", getpass.GetPassWarning)
    try:
        config = render(getpass.getpass("New ev40m passphrase (12-63 ASCII): "),
                        getpass.getpass("Confirm passphrase: "))
    except (ValueError, EOFError, getpass.GetPassWarning) as exc:
        sys.exit(f"No AP configured. {exc}")
    # The caller created this root-only temporary file with mktemp.
    with Path(sys.argv[1]).open("r+", encoding="ascii") as staged:
        staged.write(config)
        staged.truncate()
