"""Physical WiFi jumper watcher -- independent of ev40ctl itself (runs as
its own root systemd service; ev40ctl runs as the unprivileged `lift` user
and has no business touching network config).

Behavior (per explicit user choice -- NOT the original device's own jumper
polarity, which is the opposite: see REVERSE_ENGINEERING_NOTES.md's
"WiFi jumper semantics" entry for the original's jumper-in=off/jumper-
out=on convention; this project intentionally does it the other way
around):

  jumper IN  (pin reads LOW, shorted to GND) -> force the "ev40-ap"
             (ev40m) hotspot up, stop trying to join the "preconfigured"
             (prom) client network.
  jumper OUT (pin reads HIGH, pulled up)     -> bring ev40-ap down and
             retry joining "preconfigured" (prom); NetworkManager's own
             autoconnect-priority/retries (already configured on both
             connections) takes it from there, including falling back to
             ev40-ap on its own if prom can't be reached.

GPIO26 (physical pin 37) is our own choice for the jumper-sense pin -- not
something the original device's own wiring confirmed (we never traced
where its own WiFi jumper's two pins physically land once reused on this
board). Uses the Pi's internal pull-up, so the jumper only needs to short
the pin to any GND pin, nothing else.
"""
from __future__ import annotations

import logging
import logging.handlers
import os
import re
import subprocess
import sys
import time
from pathlib import Path

# Shared with the web API (request/status files, scan parsing): src/ev40ctl/wifi.py
_SRC = Path(__file__).resolve().parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
from ev40ctl import wifi as shared  # noqa: E402

parse_scan = shared.parse_scan
DATA_DIR = Path(os.environ.get("EV40_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))

logger = logging.getLogger("ev40.wifi_jumper")

JUMPER_PIN = 26          # BCM numbering, physical pin 37 -- our own choice
POLL_INTERVAL_S = 0.5
DEBOUNCE_READS = 3        # consecutive same-state reads required before acting
AP_CONNECTION = "ev40-ap"
CLIENT_CONNECTION = "preconfigured"
# Jumper OUT (user's choice, 2026-12-16): no fixed network -- scan and try
# the known client network ("preconfigured"), then every visible WPA network
# with this one password, strongest signal first. One reusable NetworkManager
# profile is re-pointed at each SSID tried.
SERVICE_CONNECTION = "ev40-servis"
SERVICE_PSK = "12345678"
AP_SSID = "ev40m"                 # our own hotspot -- never tried as a client
FAILED_COOLDOWN_S = 600           # an SSID that refused the password is skipped this long
BUTTON_SHORT_MAX_S = 3.0
TEL_FLAG_PATH = os.environ.get("EV40_WIFI_TEL_FILE", "/run/ev40-wifi-tel")
WIFI_DEVICE = "wlan0"
JOIN_WAIT_S = 30          # bound "nmcli connection up" (its default is 90 s)
# When the Pi fell back to its own hotspot (prom absent at boot) it retries
# prom this often -- but only while nobody is connected to the hotspot.
RETRY_PROM_S = 180
# Each failed retry doubles the wait (prom visible but wrong password, out of
# range, ...) so the hotspot isn't dropped every 3 min forever.
RETRY_PROM_MAX_S = 1800
RETRY_CHECK_S = 10        # how often that condition is evaluated
HOTSPOT_PREFIX = "10.42.0."  # NetworkManager "shared" mode subnet
COMMAND_TIMEOUT_S = JOIN_WAIT_S + 15  # a hung nmcli must not stop jumper watching


def run(cmd: list[str]) -> bool:
    logger.info("$ %s", " ".join(cmd))
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=COMMAND_TIMEOUT_S)
    except (OSError, subprocess.SubprocessError) as e:
        logger.warning("command failed: %s", e)
        return False
    if result.returncode != 0:
        logger.warning("command failed (%d): %s", result.returncode, result.stderr.strip())
        return False
    return True


def capture(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError) as e:
        logger.warning("%s failed: %s", cmd[0], e)
        return ""


# The Pi has a single WiFi interface, so "nmcli connection up X" drops the
# currently active connection the moment it starts -- "bring the new one up
# first" (the 2026-10-09 fix) cannot keep the old one alive. If the switch
# fails, the previous mode is brought straight back instead of waiting for
# NetworkManager's own autoconnect, so the Pi is reachable again in seconds.

def _join(name: str) -> bool:
    return run(["nmcli", "--wait", str(JOIN_WAIT_S), "connection", "up", name])


def read_tel_switch(path: str | None = None) -> bool | None:
    """SW_CFG 2. anahtarı (U13 P1.3) durumunu /run/ev40-wifi-tel dosyasından okur.
    None: dosya yok -- kartta bu anahtar yok (eski kart, yalnız jumper) ya da
    ev40ctl henüz yazmadı."""
    target = path or os.environ.get("EV40_WIFI_TEL_FILE", TEL_FLAG_PATH)
    try:
        with open(target, encoding="utf-8") as f:
            return f.read().strip() == "1"
    except OSError:
        return None


def desired_wifi_mode(ap_on: bool, tel_on: bool | None) -> str:
    """2'li Wi-Fi DIP anahtarından hedef modu döndürür: 'ap', 'tel' veya 'off'.
    TEL anahtarı olmayan kartta (tel_on None) jumper takılı değilse 'tel':
    telefonun Ev40-servis hotspot'una bağlanılır (kullanıcı kararı 2026-12-16)."""
    if ap_on:
        return "ap"
    if tel_on is None or tel_on:
        return "tel"
    return "off"


def scan_networks() -> list[tuple[str, str, int]]:
    return parse_scan(capture(["nmcli", "-t", "-f", "SSID,SECURITY,SIGNAL", "device", "wifi",
                               "list", "--rescan", "yes", "ifname", WIFI_DEVICE]))


def saved_networks() -> dict[str, str]:
    """SSID -> NetworkManager profile for networks with a known password:
    the "preconfigured" site network and the ones saved from the web UI."""
    out: dict[str, str] = {}
    site = capture(["nmcli", "-g", "802-11-wireless.ssid", "connection", "show",
                    CLIENT_CONNECTION]).strip()
    if site:
        out[site] = CLIENT_CONNECTION
    for name in capture(["nmcli", "-g", "NAME", "connection", "show"]).splitlines():
        if name.startswith(shared.USER_PROFILE_PREFIX):
            out.setdefault(name[len(shared.USER_PROFILE_PREFIX):], name)
    return out


def candidates(networks: list[tuple[str, str, int]], known: dict[str, str],
               failed_until: dict[str, float], now: float) -> list[str]:
    """Order to try: visible networks with a saved password first, then WPA
    networks with SERVICE_PSK -- each group by signal. Open networks without
    a saved profile, our own hotspot and SSIDs that recently refused the
    password are skipped."""
    order = sorted(networks, key=lambda n: -n[2])
    saved = [ssid for ssid, _, _ in order if ssid in known and ssid != AP_SSID]
    guess = [ssid for ssid, security, _ in order
             if ssid not in known and ssid != AP_SSID and "WPA" in security]
    return [ssid for ssid in saved + guess if failed_until.get(ssid, 0.0) <= now]


def _join_with_password(ssid: str) -> bool:
    settings = ["802-11-wireless.ssid", ssid, "wifi-sec.key-mgmt", "wpa-psk",
                "wifi-sec.psk", SERVICE_PSK]
    if not run(["nmcli", "connection", "modify", SERVICE_CONNECTION, *settings]):
        run(["nmcli", "connection", "add", "type", "wifi", "ifname", WIFI_DEVICE,
             "con-name", SERVICE_CONNECTION, "connection.autoconnect-priority", "50",
             *[x for pair in zip(["ssid"] + settings[2::2], [ssid] + settings[3::2]) for x in pair]])
    return _join(SERVICE_CONNECTION)


_failed_until: dict[str, float] = {}


def join_nearby(now: float | None = None) -> bool:
    """Try the nearby networks in `candidates` order; True once one works."""
    now = time.monotonic() if now is None else now
    known = saved_networks()
    for ssid in candidates(scan_networks(), known, _failed_until, now):
        logger.info("trying WiFi network %r", ssid)
        ok = _join(known[ssid]) if ssid in known else _join_with_password(ssid)
        if ok:
            run(["nmcli", "connection", "down", AP_CONNECTION])
            return True
        _failed_until[ssid] = now + FAILED_COOLDOWN_S
    return False


def apply_wifi_off() -> None:
    """İki Wi-Fi DIP anahtarı da OFF iken tüm Wi-Fi yayın ve bağlantılarını kapatır."""
    logger.info("WiFi DIP OFF/OFF -- closing active WiFi and turning radio off")
    active = current_wifi()
    if active and active not in (AP_CONNECTION, SERVICE_CONNECTION):
        run(["nmcli", "connection", "down", active])
    run(["nmcli", "connection", "down", AP_CONNECTION])
    run(["nmcli", "connection", "down", SERVICE_CONNECTION])
    run(["nmcli", "radio", "wifi", "off"])


def apply_wifi_mode(mode: str) -> bool:
    """Hedef Wi-Fi modunu uygular ('ap', 'tel', 'off')."""
    if mode == "off":
        apply_wifi_off()
        return True
    run(["nmcli", "radio", "wifi", "on"])
    if mode == "ap":
        apply_jumper_in()
        return True
    if mode == "tel":
        active = current_wifi()
        if active is not None and active != AP_CONNECTION:
            return True                      # already on a client network: stay
        if join_nearby():
            return True
        logger.info("no nearby network accepted 12345678 -- will retry while TEL DIP stays ON")
        return False
    return False


def classify_press(duration_s: float) -> str:
    """SW1 kısa basma (< 3 s) -> telefon servis hotspot'u; uzun/DIP (>= 3 s) -> yerel AP."""
    return "service_hotspot" if duration_s < BUTTON_SHORT_MAX_S else "local_ap"


def apply_service_hotspot() -> bool:
    """SW1 kısa basma: çevredeki ağları tarar, sırayla dener; olmazsa kendi yayını."""
    logger.info("SW1 short press -- scanning nearby networks")
    if join_nearby():
        return True
    if current_wifi() is None:
        _join(AP_CONNECTION)
    return False


def apply_jumper_in() -> None:
    logger.info("jumper IN -- forcing %s hotspot, stopping %s", AP_CONNECTION, CLIENT_CONNECTION)
    if _join(AP_CONNECTION):
        run(["nmcli", "connection", "down", CLIENT_CONNECTION])
    else:
        logger.error("failed to bring up %s -- restoring %s", AP_CONNECTION, CLIENT_CONNECTION)
        _join(CLIENT_CONNECTION)


def current_wifi() -> str | None:
    return parse_active_wifi(capture(["nmcli", "-t", "-f", "NAME,DEVICE", "connection", "show", "--active"]))


def apply_jumper_out(skip_if_active: bool = False) -> bool:
    """Join prom; True on success. skip_if_active: leave an already-working
    prom connection alone (service restart must not bounce WiFi)."""
    if skip_if_active and current_wifi() == CLIENT_CONNECTION:
        logger.info("jumper OUT -- already on %s, nothing to do", CLIENT_CONNECTION)
        return True
    logger.info("jumper OUT -- joining %s, releasing %s", CLIENT_CONNECTION, AP_CONNECTION)
    if _join(CLIENT_CONNECTION):
        run(["nmcli", "connection", "down", AP_CONNECTION])
        return True
    logger.error("failed to join %s -- restoring %s hotspot", CLIENT_CONNECTION, AP_CONNECTION)
    _join(AP_CONNECTION)
    return False


def parse_active_wifi(nmcli_active: str) -> str | None:
    """Name of the active connection on the WiFi device, from
    `nmcli -t -f NAME,DEVICE connection show --active`."""
    for line in nmcli_active.splitlines():
        name, _, device = line.rpartition(":")
        if device == WIFI_DEVICE and name:
            return name
    return None


_NEIGH_STATE = re.compile(r"\b(REACHABLE|STALE|DELAY|PROBE|PERMANENT|NOARP)\s*$")


def ping_once(ip: str) -> bool:
    return run(["ping", "-c", "1", "-W", "1", ip])


def count_hotspot_clients(ip_neigh: str, ping=ping_once) -> int:
    """Devices on the hotspot subnet, from `ip -4 neigh`. Entries with
    recent traffic (REACHABLE/DELAY/PROBE/...) count as connected. STALE
    entries can linger for hours after a phone has left (code review), so
    they only count if they answer a ping -- a connected but idle phone does.
    (`iw station dump` would be authoritative, but iw isn't installed.)"""
    count = 0
    for line in ip_neigh.splitlines():
        if not line.startswith(HOTSPOT_PREFIX):
            continue
        state = _NEIGH_STATE.search(line)
        if not state:
            continue
        if state.group(1) == "STALE" and not ping(line.split()[0]):
            continue
        count += 1
    return count


def retry_delay(failures: int) -> float:
    return min(RETRY_PROM_S * (2 ** failures), RETRY_PROM_MAX_S)


def should_retry_prom(jumper_in: bool, active: str | None, clients: int,
                      now: float, last_try: float, failures: int = 0) -> bool:
    return (not jumper_in and active == AP_CONNECTION and clients == 0
            and now - last_try >= retry_delay(failures))


def _profile_exists(name: str) -> bool:
    return name in capture(["nmcli", "-g", "NAME", "connection", "show"]).splitlines()


def connect_requested(ssid: str, password: str) -> tuple[bool, str]:
    """Join a network chosen in the web UI and keep it as a saved profile
    (tried first from now on). On failure the previous link is restored and
    a profile created for this attempt is removed again."""
    name = shared.USER_PROFILE_PREFIX + ssid
    security = (["wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", password] if password
                else ["remove", "802-11-wireless-security"])
    existed = _profile_exists(name)
    if existed:
        ok = run(["nmcli", "connection", "modify", name, "802-11-wireless.ssid", ssid, *security])
    else:
        add = ["nmcli", "connection", "add", "type", "wifi", "ifname", WIFI_DEVICE,
               "con-name", name, "ssid", ssid, "connection.autoconnect", "yes",
               "connection.autoconnect-priority", "80"]
        if password:
            add += ["wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", password]
        ok = run(add)
    if not ok:
        return False, "ağ ayarı kaydedilemedi"
    previous = current_wifi()
    if _join(name):
        if previous != AP_CONNECTION:
            run(["nmcli", "connection", "down", AP_CONNECTION])
        _failed_until.pop(ssid, None)
        return True, "bağlandı"
    if not existed:
        run(["nmcli", "connection", "delete", name])
    if previous:
        _join(previous)
    elif not join_nearby():
        _join(AP_CONNECTION)
    return False, "bağlanamadı (şifre yanlış ya da ağ menzil dışında)"


def handle_request(data_dir: Path = DATA_DIR) -> bool:
    """Run a pending web UI connect request, if any. True if one was handled."""
    request = shared.take_request(data_dir)
    if request is None:
        return False
    request_id = str(request.get("id", ""))
    try:
        if "error" in request:
            raise ValueError(request["error"])
        ssid, password = shared.validate(request.get("ssid"), request.get("password", ""))
    except ValueError as e:
        shared.write_status(data_dir, request_id, "failed", "", str(e))
        return True
    logger.info("web UI request: connect to %r", ssid)
    shared.write_status(data_dir, request_id, "connecting", ssid, "bağlanıyor")
    ok, message = connect_requested(ssid, password)
    logger.info("web UI request %r: %s", ssid, message)
    shared.write_status(data_dir, request_id, "ok" if ok else "failed", ssid, message)
    return True


def main() -> None:
    import RPi.GPIO as GPIO  # imported here so the logic above is testable off-Pi

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s")
    try:   # also into data/wifi.log, shown and downloadable in the web UI ("Loglar")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        handler = logging.handlers.RotatingFileHandler(
            DATA_DIR / shared.LOG_FILE, maxBytes=200_000, backupCount=1, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s"))
        logging.getLogger().addHandler(handler)
        os.chmod(DATA_DIR / shared.LOG_FILE, 0o644)
    except OSError as e:
        logger.warning("wifi.log not writable: %s", e)
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(JUMPER_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    current_state = False  # placeholder until the first real read below

    def read_stable() -> bool:
        """True = jumper IN (LOW/shorted). Debounced against bounce/noise."""
        reads = [GPIO.input(JUMPER_PIN) for _ in range(DEBOUNCE_READS)]
        if len(set(reads)) != 1:
            return current_state  # noisy read, keep previous state
        return reads[0] == GPIO.LOW

    current_state = read_stable()
    current_tel = read_tel_switch()
    current_mode = desired_wifi_mode(current_state, current_tel)
    logger.info("startup WiFi DIP state: ap=%s tel=%s -> mode=%s", current_state, current_tel, current_mode)
    apply_wifi_mode(current_mode)
    last_tel_try = time.monotonic()
    failures = 0

    try:
        while True:
            time.sleep(POLL_INTERVAL_S)
            try:
                handle_request()
            except Exception:  # noqa: BLE001 -- a bad request must not stop jumper watching
                logger.exception("web UI WiFi request failed")
            new_ap = read_stable()
            new_tel = read_tel_switch()
            new_mode = desired_wifi_mode(new_ap, new_tel)
            if new_mode != current_mode:
                logger.info("WiFi DIP changed: %s -> %s (ap=%s tel=%s)", current_mode, new_mode, new_ap, new_tel)
                current_state = new_ap
                current_tel = new_tel
                current_mode = new_mode
                ok = apply_wifi_mode(current_mode)
                last_tel_try = time.monotonic()
                failures = 0 if ok else 1
                continue
            now = time.monotonic()
            # Not on a client network yet: retry -- but never while someone
            # uses our hotspot (a join attempt drops it at once).
            if current_mode == "tel" and current_wifi() in (None, AP_CONNECTION):
                if (now - last_tel_try >= min(30.0 * (2 ** min(failures, 3)), 300.0)
                        and count_hotspot_clients(capture(["ip", "-4", "neigh"])) == 0):
                    ok = apply_wifi_mode("tel")
                    last_tel_try = time.monotonic()
                    failures = 0 if ok else failures + 1
    finally:
        GPIO.cleanup()


if __name__ == "__main__":
    main()
