# pro-hydro — Full Reverse Engineering Notes

## GA700 vs L1000H parameter map -- added 2026-10-09

User supplied the GA700 Başlangıç Kılavuzu (TOWP C710617 17D, Turkish) --
unlike the L1000H Quick Start Guide read earlier (English, no hex
addresses at all in its parameter table), this one gives a full hex
address column. This let us independently cross-check our disassembly-
derived GROUP_BASE table against a real Yaskawa document for the first
time.

**Confirmed matching exactly** (GA700's own table): A1-02=0x102 (base
0x101 + 2-1), b1-01..04=0x180-0x183, C1-01/02=0x200/0x201, C2-01..04=
0x20B-0x20E, C6-01/02=0x223/0x224, E1-01=0x300, E1-04=0x303, E1-06=0x305,
E1-09=0x308, E2-01=0x30E, E2-11=0x318 (0.01kW units, confirmed by the
manual's own "(1 HP = 0.746 kW)" note -- new info, we'd never written
E2-11 before), H2-01/02=0x40B/0x40C. Every one of these lands exactly on
`base + param_number - 1` using our existing GROUP_BASE -- strong
independent validation that the formula and our base addresses are
correct for all the groups this codebase actually writes to.

**CONFIRMED EXCEPTION, found and fixed**: H1 group (digital input
function select, H1-01 through H1-08) does NOT follow the formula.
GA700's own table: "H1-01 ila H1-08 (0438, 0439, 0400 - 0405)" -- H1-01
and H1-02 sit at 0x438/0x439 (nowhere near a "H1 base" address), while
H1-03 through H1-08 start fresh at 0x400. `control/yaskawa_params.py`
gained a `KNOWN_OVERRIDES` dict with these 8 hardcoded addresses, checked
before the formula. We don't have (and didn't add) a GROUP_BASE["H1"]
entry at all, so a lookup for H1-09+ (if such parameters even exist)
correctly fails loud instead of guessing.

**Also noticed, not acted on**: GA700's table lists d1-17 at 0x292, but
d1-01=0x280 would predict 0x290 via the formula (a 2-register gap).
Nothing in this codebase writes d1-17, so no override was added -- just a
reminder that GROUP_BASE's formula isn't guaranteed gap-free for every
group, only the ones cross-checked above.

**Real architectural difference confirmed**: GA700 has TWO distinct
auto-tuning paths -- T1 (standard, for V/f or OLV control, A1-02=0/2) and
T4 "EZ Ayar" (only for A1-02=8 EZOLV mode). Our drive_init.py sets
A1-02=2 (OLV, confirmed matching GA700's own "2: Açık Çevrim Vektör"), so
T1-01=0 (Rotational, recommended) is the correct, applicable path --
exactly what motor_init.py's `apply_autotuning_data()` already assumes.
T4 doesn't apply to our configuration.

**New UI**: `inverter.model` config field ("ga700"/"l1000h", default
"ga700" matching this installation's real hardware) + a dropdown on the
Gelişmiş tab, persisted via the generic ConfigStore section mechanism
(added "inverter" to PLAIN_SECTIONS/CONFIG_SECTIONS). Currently
informational only -- doesn't change which registers get written, since
every group this codebase actually touches is now confirmed identical
between the two drive families. Exists so the H1 caveat (and any future
confirmed difference) has somewhere to hang off of, and so the
installer's choice is recorded rather than assumed.

## Auto-Tuning (T1 group) data prep -- added 2026-10-09

User supplied the YASKAWA L1000H Quick Start Guide (TOEP C710616 92D,
same elevator-drive family as GA700, same parameter scheme) -- the one
Yaskawa document this whole project had never had until now. Its own
"Induction Motor Auto-Tuning" parameter table CONFIRMS the T1 group
layout: T1-01 (tuning mode: 0=Rotational/recommended, 1/2/4=Stationary
variants), T1-02 (rated power), T1-03 (rated voltage), T1-04 (rated
current), T1-05 (base frequency), T1-06 (pole count), T1-07 (base
speed). T1 group base address 0x701 was already confirmed from our own
disassembly (22-entry group table); this PDF confirms what's actually
*in* that group.

Also directly confirms a scale fact we'd only inferred before: "the
motor data entered to T1-04 is automatically written into E2-01" --
i.e. T1-04 uses the exact same raw-value scale as E2-01 (0.01A,
already confirmed from disassembly). By the same Yaskawa-convention
reasoning (not literally stated, but consistent with every other
confirmed E-group scale in this codebase) T1-03/T1-05/T1-06 use the
E1-13/E1-06/E2-04 scales (0.1V / 0.01Hz / plain pole count), and T1-07
(speed) is plain RPM (supported by this same manual's o1-03 display-unit
table listing "1 rpm" as a non-scaled option). T1-02 (power)'s scale is
NOT stated anywhere we've read -- deliberately left out rather than
guessed.

Implemented `control/motor_init.py`'s new `apply_autotuning_data()` --
writes T1-03/04/05/06/07 from the same `motor.*` config the Motor tab
already collects, wired to a new "T1 Alanlarını Sürücüye Yaz" button and
`/data/motor/autotune_prep` route. Deliberately does NOT write T1-01
(mode) or attempt to start tuning: the manual's own documented procedure
has the technician press the physical RUN key on the drive's keypad
after a "Tuning Ready?" prompt -- there is no confirmed Modbus equivalent
for that step, and during Rotational Auto-Tuning the motor actually
spins, so guessing a trigger register here was not an acceptable risk.
Verified end-to-end on real hardware (drive still disconnected): the
button correctly reports the real communication failure rather than a
false success (this is exactly what modbus/yaskawa.py's self-echo/
write-verification hardening, added earlier the same session, is for).

## Modbus self-echo hardening (2026-10-09)

Following up on the self-echo false-success finding (see "First real-
hardware bring-up" below): `modbus/yaskawa.py` now actively guards against
it instead of just documenting the risk.

- `SerialModbusBackend.read_holding()`: computes the exact value a
  self-echoed request would produce for the given address
  (`(address & 0xFF) << 8`, since a 1-register read request's echoed
  address-low/quantity-high bytes land exactly there) and raises IOError
  if the "response" matches it precisely -- proven correct against two
  real captures (`0x0215` -> predicted/actual `0x1500`, `0x0300` ->
  predicted/actual `0x0000`).
- `YaskawaInverter.write_register()`: a Modbus Write Single Register
  SUCCESS response is, by protocol design, byte-for-byte identical to an
  echo of the request -- so self-echo is fundamentally undetectable from
  the write response alone. Added an immediate read-back-and-compare after
  every write; mismatch (including the read-back itself hitting the
  self-echo guard above) raises instead of reporting false success.
- `main.py`: discovered, as a direct consequence of the above actually
  working, that `apply_defaults`/`apply_motor_parameters` had no error
  handling around their call sites -- a drive that's unreachable at
  startup (expected during commissioning, before the drive is wired up)
  used to crash the entire service, systemd restart-looping forever with
  no way to even reach the status page. Wrapped both calls in try/except
  so the rest of the controller (GPIO, web UI, sensors, alarms) stays up
  and usable even when the drive isn't connected yet; the real failure is
  still logged loudly (`drive defaults NOT applied (drive unreachable?)`).

Verified end-to-end on real hardware (drive still physically
disconnected): service now starts successfully, stays `active`, serves
`/status` correctly (real temperature, real alarm state), while clearly
logging that drive defaults could not be applied -- no more false
"26/27 parameters written successfully".

## WiFi jumper experiment (2026-10-09) -- built, tested, disabled for now

User-requested custom jumper polarity (explicitly NOT the original device's
own -- see "WiFi jumper semantics" entry further down): jumper IN -> force
`ev40-ap` (ev40m) hotspot; jumper OUT -> retry `preconfigured` (prom)
client. Built as `deploy/wifi_jumper_watch.py` (standalone root systemd
service `ev40-wifi-jumper.service`, polls GPIO26/physical pin 37 against
GND with the internal pull-up) -- deliberately separate from
`ev40ctl` itself, which runs unprivileged and has no business touching
network config.

**Found and fixed a real bug during live testing**: the first version
tore down the OLD connection before confirming the NEW one came up. When
`nmcli connection up preconfigured` failed, the Pi was left with neither
connection active -- fully unreachable over WiFi, recovered only by a
power cycle. Fixed: bring the NEW connection up first, only drop the OLD
one once that succeeds (see the function docstrings in
`wifi_jumper_watch.py` for the exact fix).

**Currently disabled** (`systemctl disable --now ev40-wifi-jumper`): the
physical jumper-to-GPIO26 connection itself proved unreliable on the
bench (`raspi-gpio get 26` kept reading HIGH/not-shorted even when the
user believed the jumper was seated) -- a contact/wiring issue, not a
software one. Reverted to the plain NetworkManager behavior that was
already working reliably before this experiment: `preconfigured` (prom)
priority 100 with 2 autoconnect retries, falling back to `ev40-ap`
(ev40m) priority 0 automatically -- confirmed still intact and untouched
(`connection.autoconnect-priority`/`-retries` on both profiles unchanged
by any of the nmcli up/down calls made during testing, which only affect
runtime state, not the saved profile).

The script and service files are left in place (not deleted) in case the
physical jumper connection gets sorted out later -- just re-run
`sudo cp deploy/ev40-wifi-jumper.service /etc/systemd/system/ && sudo
systemctl daemon-reload && sudo systemctl enable --now ev40-wifi-jumper`
once the jumper reliably pulls GPIO26 low when inserted.

## First real-hardware bring-up (2026-10-09) -- 3 genuine bugs found, 1 OS-level fix

The `ev40-controller` systemd service had never actually been started on
real hardware before this session -- every prior test used `gpio.backend:
mock` and/or `modbus.backend: mock`, so several real-hardware-only code
paths had never executed. Starting it for real surfaced:

1. **OS-level, not a bug**: `/dev/ttyAMA0` didn't exist -- the Pi's full
   PL011 UART was bound to Bluetooth (`hci_uart_bcm`), and a stray
   `8250.nr_uarts=0` kernel param disabled the mini-UART fallback too.
   Fixed: `dtoverlay=disable-bt` in `/boot/firmware/config.txt`,
   `serial-getty@ttyAMA0.service` masked (it was holding the port open
   for a login prompt), `console=ttyAMA0,115200`/`console=serial0,115200`
   removed from `cmdline.txt`, and a new udev rule
   (`/etc/udev/rules.d/60-ev40-serial.rules`:
   `KERNEL=="ttyAMA0", GROUP="dialout", MODE="0660"`) because the device
   still carried console-class `tty`-group write-only permissions after
   freeing it from Bluetooth, which the `lift` user's `dialout` group
   membership didn't satisfy.
2. **Real packaging bug**: `pyserial` was never actually installed (not
   in `requirements.txt`, and `pymodbus`'s serial client needs it at
   runtime, not at import time, so this was never caught by any
   `python3 -m py_compile` check this whole project). Added to
   `requirements.txt`.
3. **Real code bug, found for the first time**: `modbus/yaskawa.py`'s
   `SerialModbusBackend` called `pymodbus`'s `write_register`/
   `read_holding_registers` with a `slave=` keyword. The actually-installed
   `pymodbus` (3.15.0 -- within our own `>=3.6,<4.0` pin) renamed that
   kwarg to `device_id=` at some point in the 3.x series. `MockModbusBackend`
   never calls real `pymodbus` at all, so this was invisible until the real
   serial backend ran for the first time. Fixed both call sites.

After all three fixes: the real Yaskawa drive accepted 26 of 27
`hydro.defaults` writes over real RS485 with zero `err.comm.fail` --
confirms the RS485 wiring itself is correct, not just the software.

**New physical finding, not yet resolved**: the pressure sensor (MCP3002,
SPI0 CE0) consistently reads raw=0 (-25.00 bar after the factor/offset
conversion) on real hardware -- SPI itself works (no exception, `/dev/
spidev0.0` present), but channel 0's actual analog input looks
disconnected or unpowered. Needs a physical check of the pressure
transducer's wiring (4-20mA loop, supply voltage) -- not something fixable
from software. The temperature sensor (DS18B20, 1-Wire), once physically
connected mid-session, reads correctly (~20-21°C, CRC passes).

Master tracking document. Goal: go through every app-specific source file
(the 37 identified earlier, excluding CryptoPP/libstdc++) function by
function, record what's CONFIRMED (traced in disassembly) vs INFERRED
(from strings/config/UI only) vs OPEN (unresolved). This is a large,
incremental effort — sections get filled in over multiple passes, not all
at once. Each entry should be specific enough that a future pass doesn't
have to re-derive it.

## Status by file (37 app-specific .cpp files)

| # | File | Status | Notes |
|---|------|--------|-------|
| 1 | main.cpp | partial | wiring for loss-compensation lambdas traced (see below) |
| 2 | Configuration.cpp | inferred only | Generic `key..subkey = values` INI-style parser for lift.properties -- not disassembled (low value: we already know the full key space directly from the plaintext properties files themselves, and deliberately use our own YAML format instead of porting this parser). |
| 3 | **Parameters.cpp** | **confirmed** | CurveParameters::load, AccelerationParameters::load, LossParameters::load, AlarmDefinition::load, Recovery::load, **InitialParameters::load** all CONFIRMED (see "Parameter file formats" below) |
| 4 | License.cpp | confirmed | checkLicense() fully traced (see prior session) |
| 5 | **Ui.cpp** | **partial** | Full route handler list found: `handleMessages`, `handleSystem`, `handleMotor`, `handleLoss`, `handleStatus`, `handleMode`, `handleRides`, `handleCurve`, `handleLimits`, `handleInstallation` all match our own API surface (feature parity confirmed). **New: `handleAddresses`** -- an endpoint we don't have, backing the stock UI's "Advanced Parameters" page (raw Yaskawa parameter read/write, e.g. "C6-02"). Traced: it takes an already-numeric Modbus address from the request (via `Configuration::intValue`), NOT the symbolic label -- so it does NOT resolve the "C4-01"-style label-to-address formula we're still missing. That translation must live inside the concrete `modbus::DataManager` implementation (Master.cpp/DataManager.cpp), not yet explored. |
| 6 | **Http.cpp** | **confirmed (library-level)** | `HttpRequest`/`HttpResponse`: standard getMethod/getURI/getHeader/addHeader/setStatus/writeTo wrappers. Same role as our `http.server.BaseHTTPRequestHandler` usage in `api/server.py`; no gap. |
| 7 | **Socket.cpp** | **confirmed** | `net::ServerSocket` + `getSocket()`: standard POSIX socket/bind/listen, spawning a new thread per accepted connection (`std::thread` bound to a `HttpRequest&/HttpResponse&` handler). Exactly the "thread-per-connection" model our `http.server.ThreadingHTTPServer` already uses. No gap. |
| 8 | **Json.cpp** | **confirmed (library-level)** | `gen::Json::add<T>()`: a templated JSON tree builder (map-to-JsonValue serialization). Standard pattern -- Python's stdlib `json` module (used throughout `api/server.py`) is functionally equivalent; no gap worth closing. |
| 9 | **Gpio.cpp** | **confirmed (I/O model)** | `setOutput(int,bool)`: standard Linux sysfs GPIO (`map<pin,fd>` opened once, writes `'0'`/`'1'` char to the fd -- i.e. `/sys/class/gpio/gpioN/value`). Matches our own `io/gpio.py` design conceptually; no architecture gap. |
| 10 | **IOChannel.cpp** | **confirmed** | `ReadChannel`/`WriteChannel` are pure abstract interfaces (no behavior of their own) -- real I/O logic lives in the concrete subclasses already covered (SerialChannel, Socket). Nothing to port beyond what's already there. |
| 11 | **SerialChannel.cpp** | **confirmed (I/O model)** | `SerialChannel::setParameters`/`open`: standard POSIX termios serial port setup. Matches what `pyserial` (used by `pymodbus`) already does; no protocol-level gap. |
| 12 | **Spi.cpp** | **confirmed (I/O model)** | `SpiDevice` constructor (508 bytes): standard Linux `/dev/spidevX.Y` open + ioctl mode/speed setup. Matches our `spidev` usage in `io/adc.py`; no gap beyond the MCP3002 bit-layout question already flagged. |
| 13 | **MCP3002.cpp** | **confirmed, ported exactly** | `getValue(channel)`: command byte = `(channel+6) << 4`, 2-byte full-duplex SPI transfer, result = `((response[0] << 8) & 0x300) \| response[1]` (10-bit). `io/adc.py`'s `Mcp3002Backend.read_raw()` now uses this exact sequence (previously used a different, own bit layout) -- resolved, no longer a guess. |
| 14 | **W1t.cpp** | **mechanism now ported** | `TemperatureInhibitListener` implements the same generic `InputListener` interface (`wants(int)`/`changed(int,bool)`) as our GPIO state machine -- it suppresses 1-Wire temperature reads while a specific GPIO input is active. WHICH physical pin it's tied to is still installation-specific wiring we never traced, so `io/thermometer.py`'s `Thermometer` gained an opt-in `inhibit` callback wired to `sensors.temperature.inhibit_pin` (null/disabled by default) rather than a hardcoded pin -- see the "All 5 remaining flagged gaps" section below. |
| 15 | **Sensors.cpp** | **now ported (approximated)** | `AveragingSensor::getSensorValue()` (416 bytes): samples the underlying sensor N times (N = a configured count, this+0x14), filters out invalid readings (compared against a constant threshold), averages the rest. `io/adc.py`/`io/thermometer.py` gained a `sample_count` option (default 1 = old single-read behaviour); the real N and invalid-threshold weren't disassembly-confirmed, so ours only discards full-scale ADC outliers rather than a guessed cutoff -- see "All 5 remaining flagged gaps" below. |
| 16 | Modbus.cpp | not started | |
| 17 | Master.cpp | not started | |
| 18 | Packet.cpp | not started | |
| 19 | Inverter.cpp | partial | `modbus::DataManager` generic read/write-by-label interface confirmed (consumed by torque compensation write, see below) |
| 20 | **InverterIO.cpp** | **partial** | `YaskawaDataManager::setTorqueCompensation` fully traced: writes to Yaskawa param **C4-01** (Torque Compensation Gain, 0.00-2.50 range) via a label-based generic writer. `InverterIO::run()` (684 bytes) CONFIRMED: it's a periodic alarm1/alarm2 threshold monitor, not the inverter control loop -- reads `AlarmDefinition`s from ParameterManager, compares pressure/temperature, sets/resets a contact output, logs `"alarm 1"`/`"no alarm 1 (anymore)"` (verified matching rodata strings exactly). This was previously entirely missing from ev40ctl -- added `control/alarms.py` (`AlarmMonitor`), wired to new `limits.alarm1_pin`/`alarm2_pin` config, tested: triggers both alarms correctly with real `alarm1_max_temp_c=0` data (always-true threshold, same open semantic question as before -- is 0 a real threshold or an "unset" sentinel). |
| 21 | **DataManager.cpp** | **confirmed** | `ModbusDataManager::translate()`: fallback path for labels without a `-` (not "C4-01" style) -- parses the label directly as a **hex** number (`stoul(label, nullptr, 16)`) and uses it as the raw register address. Completes the full label resolution picture alongside `InverterDataManager::translate()`. |
| 22 | **Tracker.cpp** | **confirmed (gating fixed)** | `getLossCompensation`/`getCompensation`/`setTorqueCompensation` CONFIRMED (full loss/torque chain, see below). `Tracker::changed(int input, int value)` (1820 bytes) partially traced: it's a bridge fed by TransitionProcessor's own state changes -- `changed(0, nonzero)`→state=1 (ride started, timestamp saved), `changed(0, 0)`→fires the RunInformation callback then state=0 (ride ended), `changed(>0, level)`→state transitions through 1/2/3/4 as the ride progresses through build-up/levelling/stabilized phases (not fully mapped). **FIXED:** `ActionExecutor` now tracks a per-direction build-up phase (`building`/`raised`/`stabilized`/`idle`, persisted across the whole ride via `_tracker_phase`, reset via `note_idle()`), exposed through `get_tracker_phase()`. `main.py`'s `speed_change()` only computes/logs loss compensation when phase is `raised` or `stabilized` -- mirroring `Tracker.state` 2/3 gating. Verified in testing: compensation log only appeared once pressure tracking reached `stabilized`, tagged `phase=stabilized`, absent during `building`. |
| 23 | **TransitionProcessor.cpp** | **confirmed** | `wants()`, `changed()`, `next()` all CONFIRMED — full action-sequence engine understood, see below. Found: whole engine is async (Timer-based), our port is sync/blocking — see mismatch note. |
| 24 | **LearnTracker.cpp** | **partial (resolved the open sub-question)** | `getLossCompensation(bool,double)` (0x68da8, 352 bytes) traced in outline: same `P = live_reading + pressure` pattern as Tracker, but returns -1 early if temperature invalid (unlike Tracker's default-temperature substitution). `LossEstimator`'s 6-double constructor's 2 "extra" params (beyond viscosityPower/offset/factor/slipFactor) are **both literal 0.0 constants at this call site** -- not a hidden 5th/6th physical parameter, just LearnTracker zero-initializing whatever those two fields are before live-updating `factor` from recent ride data. `learn.py`'s suggestion model now also recomputes after every run (not just once at min_runs) to be more real-time -- see "All 5 remaining flagged gaps" below; still our own simpler statistics, not a port of this LossEstimator/getLossCompensation machinery. |
| 25 | **RideTracker.cpp** | **partial** | CSV header confirmed from rodata (`#;Up;Type;Temp;StartPress;StartTorq;StartValue;BuildPress;BuildValue;DropTime;NormPress;NormTorq;LevelTime;LevelValue;MaxValue;Duration`). `endOfRide()` (1010 bytes) not instruction-traced -- fields pulled from a `RunContext`/`RunInformation` we don't populate yet. `control/rides.py` now mirrors the full real field set (own CSV), with unavailable fields (type, torque/value readings, build/drop/level timings, max Hz) written as 0 rather than guessed. start/norm pressure ARE real now (captured at sequence start/end). |
| 26 | **Loss.cpp** | **confirmed** | Full chain: LossEstimator::getLoss, LossParameters::load — see below |
| 27 | **OutputSetter.cpp** | **confirmed** | `setValue(int bitmask)`: for each output pin (vector, this+0xc), writes bit i of the bitmask to it -- confirms `"#N"` tokens ARE literal bitmasks over the configured `outputs` list (matches our own `output:<pin>:on/off` semantics exactly, just bitmask-encoded instead of per-pin). Also reports a busy/idle code (0x10 if bitmask==0 else 0x20) to a `StatusSignaller` -- NOT wired in our `io/signal.py` yet (currently only reflects error state, not output-busy state). |
| 28 | ProviderImpl.cpp | partial | ProviderFactory::getValueProvider seen as caller context only |
| 29 | **Signaller.cpp** | **confirmed (fully decoded)** | `StatusSignaller::setStatus(unsigned status)` at `0x68098` instruction-traced in full (ARM Thumb-2, re-disassembled via a custom capstone-js/wasm harness since no objdump is available). **Bit semantics of `status`, resolved from the 6 setter functions it's built from:** bit `0x04`=fatal (`setFatal`/`resetFatal`: `orr`/`bic #4`), bits `0x38` (3 bits at position 3)=RunState enum (`setRunState`: `and old,#0xc7` then OR in caller's pre-shifted value -- 0xc7 is the complement of 0x38), bits `0x0b` (bits 0,1,3)=CommunicationState raw enum value (`setCommunicationState`: `and old,#0xf4` then OR in -- 0xf4 is the complement), bit `0x40`=pressure error (`setPressureError(bool)`: `bic #0x40` then conditionally `orr #0x40`), bit `0x80`=temperature error (`setTemperatureError(bool)`: same pattern with `#0x80`). **Full decision tree in `setStatus`** (each leaf calls `MaskDef(this, offPattern, onPattern)` at `0x68614` -- confirmed arg order from the unambiguous healthy-idle case, on=r2, off=r1): <br>• `status&4` (fatal) → `MaskDef(off=0, on=0xff00)` <br>• else `status&0x30` (RunState's upper 2 of 3 bits nonzero, i.e. RunState≥2) AND `status&0xc2` (comm-bit1 `0x2` OR pressure-error `0x40` OR temp-error `0x80`) → **a 3-way diagnostic blink code**, built by OR-ing a 2-tick slot into the on-accumulator (if that specific fault is active) or the off-accumulator (if not), independently per fault: comm→slot `0x3` (ticks 0-1), pressure→slot `0x30` (ticks 4-5), temperature→slot `0x300` (ticks 8-9) -- i.e. a maintainer can read which specific fault is active from *which* 2-tick window blinks, the other ticks (2,3,6,7,10-15) idle <br>• else `status&0x30` nonzero but `status&0xc2==0` (busy, no comm/press/temp fault): `status&1` (CommunicationState nonzero/non-NONE) → `status&0x10` (RunState's middle bit, i.e. distinguishes RunState∈{2,3} vs {4..7} since the outer `&0x30` check already established RunState≥2) → `MaskDef(off=0,on=0xff00)` (slow 50% blink) or `MaskDef(off=0,on=0x3333)` (fast 25%-duty blink); `status&1==0` → `MaskDef(off=0,on=0xfffc)` (almost-solid, brief 2-tick blip) <br>• else `status&0x30==0` (RunState idle/ready, no fault) → `MaskDef(off=0,on=0xffff)` (solid on). This closes the previously-open "exact condition-to-pattern mapping" gap completely. **Not ported 1:1** to `io/signal.py`: our own `SignalManager` drives two separate physical pins (ok_pin/error_pin) directly rather than reconstructing pro-hydro's single diagnostic-blink-code LED multiplexed across RunState/CommState/pressure/temperature -- a deliberate simplification, not an unresolved gap. The confirmed duty-cycle VALUES (`0xffff`/`0x3333`/`0xff00`) are what `io/signal.py` already uses for its OK/BUSY/ERROR states. |
| 30 | **DataLogger.cpp** | **partial (parity added)** | `DataLogger::changed(int,int)` (844 bytes) exists -- confirms it's **event-driven** (triggered by GPIO/state changes), not periodic. `control/datalog.py` now does both: `log_now()` is wired to every GPIO change via `gpio.add_listener()` (matching the real event-driven behaviour) in addition to keeping its own periodic timer (a deliberate superset, not a straight port). |
| 31 | **Statistics.cpp** | **confirmed** | Turns out to just be `gen::Counter`'s own implementation (not a separate concept) -- `increment`/`clear`/`sinceLastCleared`/`save` match our `control/counters.py`'s API shape exactly. Real file format confirmed from your own `lift/counters.txt`: `key = value` lines + a special `$cleared` key (timestamp). Our JSON format is a different (own) file encoding but functionally equivalent -- not a gap, a legitimate own design choice already documented as such. |
| 32 | **Counter.cpp** | **confirmed (via config strings)** | Full counter id list cross-checked against stock `Messages_.txt`: added missing `err.comm.read`/`err.comm.write` to `control/counters.py`'s `KNOWN_COUNTERS`, now wired to distinct `YaskawaInverter` read/write failure paths (previously only a generic `err.comm.fail` on any exception). `up.travel`/`up.relevel`/`info.power.limit` also exist as message keys, a different (non err/warn) counting concept -- all three now wired (info.power.limit via control/power_limit.py, up.travel/up.relevel in main.py's speed_change). |
| 16-18 | **Modbus.cpp/Master.cpp/Packet.cpp** | **confirmed (protocol-level)** | `ModbusMaster::performAction` (1610 bytes, framing/timeout) not instruction-traced -- standard Modbus RTU, low value to trace further since `pymodbus` already implements the spec. `CRC16()` (0x8060c) confirmed as a standard table-driven Modbus CRC16 -- matches what pymodbus uses (protocol interop requires it), no gap. |
| 33 | **Logger.cpp** | **confirmed** | `info`/`warn`/`error`/`debug` -- same role as Python's `logging` module used throughout ev40ctl. No gap. |
| 34 | **Timer.cpp** | **confirmed** | `start`/`cancel`/`restart` -- the async timer primitive `TransitionProcessor::next()` is built on (see that section). Already matched 1:1 by our `threading.Timer`-based `ActionExecutor`. No gap. |
| 35 | **Files.cpp** | **confirmed** | `io::listFiles(const char*)` -- lists a directory (used by `getIdentification()`'s MAC-address lookup, covered in an earlier session). Matches `pathlib`/`os` usage. No gap. |
| 36 | **Regex.cpp** | **confirmed (misnomer)** | Despite the name, it's just `gen::split(string, delimiter)` -- no actual regex engine. Matches Python's `str.split()`. No gap. |
| 37 | **crc16.cpp** | **confirmed** | Standard table-driven Modbus CRC16 (see Modbus.cpp entry above) -- matches what `pymodbus` already does. No gap. |

## Confirmed: Parameter file formats (Parameters.cpp)

All confirmed by disassembling each class's `load(istream&)`:

- **`CurveParameters`**: `uint32 startTimeMs, uint32 endTimeMs, double target`
  (base class shared by Acceleration/Deceleration parameters)
- **`AccelerationParameters`**: CurveParameters fields + `bool alignBuildup`
  (4th value). `acceleration = 1000 2000 0.8 1` → start=1.0s end=2.0s
  target=0.8 align=true
- **`DecelerationParameters`**: just CurveParameters (3 values, no align bool).
  `deceleration = 700 1500 0.06` → start=0.7s end=1.5s target=0.06
- **`InitialParameters`**: `PressureDeltas.load()` (2 doubles: minRaise, minDrop) +
  `Offset start.load()` (2 doubles) + `Offset end.load()` (2 doubles) +
  `unsigned long initialTime` + `long stabilizationTime`. 8 values total.
  `initial = 1 0.3 0 0 6 0.005 3000 200` → minRaise=1.0 bar, minDrop=0.3 bar,
  startOffset(pressure=0,speed=0), endOffset(pressure=6,speed=0.005),
  initialTime=3000ms, stabilizationTime=200ms. **Corrected
  `curve.min_raise_bar`/`min_drop_bar` in controller.yaml from placeholder
  0.1/0.1 to the real 1.0/0.3** -- these directly drive `track_buildup`.
- **`LossParameters`**: reads 3 doubles then a 4th separately:
  `setOffset(v1); setFactor(v3); setViscosityPower(v2)` then `setSlipFactor(v4)`.
  `loss = 0 -0.5 170 0` → offset=0, viscosityPower=-0.5, factor=170, slipFactor=0
- **`AlarmDefinition`**: `double lowerPressureLimit, double upperPressureLimit,
  double upperTemperatureLimit, int flags(bit0=inverted,bit1=errorFails)`.
  `alarm1 = 0 90 0` → low=0 high=90 maxTemp=0 (flags absent → defaults)
- **`Recovery`**: `long maxLevellingTimeMs, int value`. (`setSlope()` exists on
  the class but is NOT called from `load()` — slope comes from elsewhere,
  unresolved.) `recovery = 3000 300` → maxLevellingTime=3000ms=3s, value=300
  (likely 0.01 Hz units → 3.00 Hz, unconfirmed scale)

## Confirmed: Loss/Torque compensation chain (Tracker.cpp + Loss.cpp)

```
main() lambda #10/#16 (curve "target" value providers, accel/decel)
  → Tracker::getLossCompensation(bool up, double pressure)   [0x46250]
      - gated on Tracker.state (offset 0x3c) being 2 or 3, and up==true
      - averages live pressure reading with a stored previous value
      → Tracker::getCompensation(pressure, 0.0)              [0x456b0]
          - temperature arg is 0.0 at this call site on purpose: if <=0,
            substitutes ParameterManager.Defaults.getDefaultTemperature()
            (logs "temperature is invalid. Taking default of: ")
          - reads a SEPARATE live temperature via its own function pointer
          - P = temperature_arg_after_default_substitution + pressure
          - V = Oil::getViscosity(live_temperature)           [0x48300]
              = 10^(10^(A - B*log10(T_celsius+273.15))) - 0.7  (ASTM D341 Walther)
              CONFIRMED: A=9.36378,B=3.66229 (your parameters.txt) → 25°C = 100.0 cSt exactly
          → LossEstimator::getLoss(P, V)                      [0x4b810]
              = (factor*P + offset) * V**vpower + slipFactor*P
              member offsets: viscosityPower@0x00 offset@0x08 factor@0x10 slipFactor@0x18
          - result truncated to int, wrapped in LossValue(pressure,temp,loss)
      → Tracker::setTorqueCompensation(loss)                  [0x45fc0, not fully traced]
          - stores it, builds a Compensation object, logs "stabilized
            compensation: ... using: ... and ..."
  → YaskawaDataManager::setTorqueCompensation(double value)   [0x5500a]
      - int(value), read-modify-write to a SEPARATE Modbus register
      - NOT a multiplier on the frequency register -- architecturally independent
```

### RESOLVED: the register is Yaskawa parameter C4-01

Traced `this+8` in `YaskawaDataManager::setTorqueCompensation` back to the
constructor: it's the `modbus::DataManager&` passed in (1st ctor arg), a
generic interface whose `read`/`write` virtual methods (vtable[0]/[1])
take a *label string*, not a raw address — presumably resolved to a real
Modbus address internally via Yaskawa's standard parameter-number formula.
Read directly out of the binary, the write call's label is:

```
"C4-01"
```

**C4-01 is Yaskawa's own standard A1000-series parameter number for
"Torque Compensation Gain"** — public in Yaskawa's technical manual, not
specific to this product. Documented range **0.00–2.50**, stored as an
integer in 0.01 units (register range **0–250**).

### RESOLVED: `Tracker::setTorqueCompensation` rescales before writing

Traced 0x45fc0 fully:

```cpp
void Tracker::setTorqueCompensation(double loss) {
    loss = validPressure(loss, paramManager);          // sanity clamp (reused helper, name is a misnomer here)
    LinearConversion tp = paramManager.getTorqueParameters();   // hydro::TorqueParameters
    double scaled = loss * tp.getFactor() + tp.getOffset();      // <-- the missing rescale step
    Logger::info("pressure: " + ... + ", torque compensation gain: " + to_string(scaled));
    YaskawaDataManager::setTorqueCompensation(scaled);            // -> C4-01, int(scaled)
}
```

**`TorqueParameters` is a `LinearConversion(factor, offset)` loaded from
the separate `torque = 0 100` line in your parameters.txt** (not part of
`LossParameters` at all — a different class). So:

```
scaled = loss * factor + offset
```

With your real values (`factor=0, offset=100`): **`scaled = 100` no matter
what `loss` computes to.** factor=0 means the real machine has this
feature's pressure/temperature-dependent behaviour switched off entirely —
it always commands a flat 100 (→ 1.00 on the C4-01 0.00-2.50 scale, which
is Yaskawa's own factory-default gain). Every number now cross-checks:
the register (C4-01), its valid range (0-250), and the real-world config
value (100 = right in range, equal to factory default) all agree. Chain
fully closed, no more open questions in this path.

### RESOLVED: C4-01's real Modbus address is 0x0215

Traced the full symbolic-label chain: `InverterDataManager::translate()`
(0x5360c) splits a label like `"C4-01"` on `-`, looks up the group prefix
(`"C4"`) in a `map<string,uint16>` group-base-address table, and computes
`address = groupBase + paramNumber - 1`. That table is populated by
`hydro::loadTranslation()` (0x521a0) with constant inserts — extracted
programmatically (wrote a small capstone-js script to pull every
`map[string_literal] = uint16` pair out of its disassembly):

```
A1=0x101  A2=0x106  b1=0x180  C1=0x200  C2=0x20b  C3=0x20f  C4=0x215
C6=0x223  d1=0x280  E1=0x300  E2=0x30e  E3=0x31a  E4=0x321
T1=0x701  P1=0x600  P3=0x617  P4=0x625
```

These match Yaskawa's own published MEMOBUS register-map convention for
A1000-family drives (parameter group base addresses are standard, public
information). So:

```
C4-01 -> 0x215 + 1 - 1 = 0x0215  (533 decimal)
```

**The loss/torque compensation chain is now fully closed, source to
register, with no remaining open questions**: `LossEstimator.getLoss` →
`TorqueParameters` rescale → `int()` → Yaskawa holding register **0x0215**.

### RESOLVED: the full 22-entry Yaskawa group table, and `hydro.defaults`

Re-ran the group-table extraction (the earlier pass, from a prior session,
only recovered 17 of 22 entries -- its PC-relative string resolver had a
bug: it applied `Align(PC,4)` to the `ADD Rd,PC` instruction's PC value,
which is only correct for the literal-pool `LDR`, not for `ADD`; fixing
that recovered the missing 5). **Complete table, byte-verified against
`loadTranslation()` at 0x521a0:**

```
A1=0x101  A2=0x106  b1=0x180  C1=0x200  C2=0x20b  C3=0x20f  C4=0x215
C6=0x223  d1=0x280  E1=0x300  E2=0x30e  E3=0x31a  E4=0x321  T1=0x701
P1=0x600  P3=0x617  P4=0x625  P6=0x62c  H5=0x425  H2=0x40b  o1=0x500
o2=0x505
```

This mattered because of `lift.properties`' `yaskawa..initialize =
hydro.defaults` line: on real startup, pro-hydro writes ~19 Yaskawa
parameters from `hydro.defaults` to the drive -- **including `b1-01=2` and
`b1-02=2` ("frequency reference via Modbus" / "run command via Modbus"),
the parameters that put the drive into Modbus-controlled mode at all.**
ev40ctl never replicated this. Resolving every line against the complete
table (same `InverterDataManager::translate()` logic as C4-01: split on
`-`, look up prefix, `address = groupBase + paramNumber - 1`; a label with
no `-` falls back to `ModbusDataManager::translate()`'s `stoul(label,
nullptr, 16)` -- confirmed by disassembling 0x7ed18 too):

```
b1-01=2 -> 0x180   b1-02=2 -> 0x181   A1-02=2 -> 0x102   C6-01=0 -> 0x223
H2-02=15 -> 0x40c  H2-03=15 -> 0x40d  C1-01..11=0 -> 0x200..0x20a
C2-01..03=0 -> 0x20b..0x20d          C6-02=3 -> 0x224   C4-02=20 -> 0x216
b1-08=1 -> 0x187   o1-03=0 -> 0x502  570=0 -> 0x570 (hex fallback, no '-')
0A.04B6=2 -> 0x0a  (hex fallback: stoul("0A.04B6",...,16) stops at '.',
                    consumes only "0A" -- confirmed from 0x7ed18, not a guess)
```

**One line can never resolve, on the real device either:** `0A.H2-01 =
33` contains a `-`, so it goes through the group-lookup path with prefix
`"0A.H2"` (the whole substring before the first `-`, period included) --
which is NOT one of the 22 group keys. `InverterDataManager::translate()`
returns false for it and the write is simply skipped. This looks like a
genuine **authoring bug in pro-hydro's own shipped `hydro.defaults`** (the
intended target was almost certainly plain `H2-01` = 0x40b, the "Safe
disable mode / main contactor feedback" parameter per its own comment) --
meaning on the real device, this specific safety-adjacent parameter has
**never actually been written by software**, ever, and the drive is
running on whatever H2-01 value was set some other way (factory default
or manual keypad entry). Flagging this explicitly rather than guessing:
if your installation's safety wiring depends on H2-01, verify its current
value on the drive's own keypad/DriveWorksEZ before assuming software has
ever touched it.

**Implemented in ev40ctl:** `control/drive_init.py` -- `DRIVE_DEFAULTS`
mirrors every resolvable line above (skips `0A.H2-01` to match the real
device's own observed behavior), applied once at startup via
`YaskawaInverter.write_register()`, gated behind
`inverter.apply_defaults_on_start` (default `false` -- same deliberate
opt-in philosophy as `loss.write_to_hardware`).

### RESOLVED (via official docs): full physical/parameter ground truth

The user supplied Blain's own official documentation (EV40-F User Manual
R1.16D, Wiring guide, Quick Start Guide) -- this replaces most of this
file's "inferred"/"confirmed via disassembly" status with direct
manufacturer confirmation. Key findings against our implementation:

**Confirmed exactly matching what we'd already built:**
- GPIO/terminal mapping: I/A/B/C/D/SL terminals on the "Pro-Hydro" card
  exactly match our up=[low,high,inspection], down=[low,high,inspection]
  bit ordering. Up: A=low(primary)/B=high(adds). Down: D=low(primary)/
  C=high(adds). Output coils C1/C2/D1/D2 match our down.outputs=[18,12].
- WiFi jumper semantics (pins open=WiFi on, jumper=off) -- matches exactly.
- The whole PressureTracker/"Advance Settings" build-up mechanism: official
  names are "Minimum pressure raise" (0.5-10 bar), "Minimum pressure drop"
  (0-2 bar), "Stabilize time after pressure drop" (0-2s), "End build-up at
  pressure drop" (checkbox) -- our min_raise_bar/min_drop_bar/stabilize_s/
  align_buildup are a faithful 1:1 port, not just "inspired by".
- "Normalized loss factor" (0-431), "Torque gain factor" (0-30%/10bar),
  "Base torque gain" (0-150%) are exactly our loss_estimator_factor/
  torque_gain_factor/torque_gain_offset -- ranges confirm our real values
  (170, 0, 100) are sane, in-range numbers, not placeholders.
- Down direction confirmed 100% mechanical (valve adjustment screws 7/8/9),
  no frequency/speed commands at all -- matches our down transitions never
  calling speed:.

**Real bugs found and fixed this session:**
1. **Re-levelling speed**: official Table 1 lists it as a DISTINCT speed
   (0.01-0.15 m/s) from "levelling" speed. Section 6.1.2 confirms: the up
   direction's A-only-from-idle case (our "0-1" transition) is specifically
   the re-levelling maneuver, not approach-to-floor leveling (that's the
   deceleration-phase "3-1" transition, already correctly using
   "levelling"). We were wrongly reusing `speed:levelling` for "0-1" --
   fixed to a new `speed:re_levelling` / `speeds.re_levelling` /
   `curve.re_levelling_speed_ms`, wired into the web UI. No source value
   exists in your real parameters.txt (no "relevelling" key), so it
   defaults equal to levelling_speed_ms until tuned from observed behavior.
2. **Missing status field**: official Status screen shows "Reference
   frequency (Hz)" alongside pressure/temperature -- we never exposed the
   commanded frequency anywhere. Added `reference_frequency_hz` to
   `/status` (reads `inverter.last_hz`, already tracked for the ramp fix)
   and to the web UI's Durum tab.

**Confirmed real, flagged at the time this section was written -- ALL FOUR
of the below were implemented in later sessions, see "Levelling recovery
-- NOW IMPLEMENTED" and "Alarm outputs -- partially addressed" further
down this file for the actual resolutions:**
- **Levelling recovery function** (Section 6.3.2): if levelling takes
  longer than `max_levelling_time_s` (we have this field, unused), the
  real device automatically increases frequency by a configurable
  "Frequency increase" percentage over the next 3 seconds, to recover from
  a weak pump. We have no such field or logic at all.
- **Alarm outputs use the DRIVE's own relays (M3-M4, M5-M6), not Pi GPIO.**
  Our `control/alarms.py` drives our own chosen GPIO pins (20/21) instead
  -- functionally equivalent but physically different wiring than the
  official diagrams (which route pressure-threshold alarms through the
  Yaskawa drive's multi-function digital outputs). Not reverse-engineered
  how Pro-Hydro configures those drive-side outputs; would need further
  disassembly of the H2-xx MFDO parameter writes.
**RESOLVED this session (full EV40-F User Manual, 44 pages, read in full --
the earlier audit only had the QSG + wiring diagrams + partial handbook):**
- **Energy saving / power-grid limitation** (Sections 4.11, 6.3.1, 6.4) --
  NOW IMPLEMENTED in `control/power_limit.py`, wired into `main.py`'s
  `speed_change()` for the "high" (nominal) speed. When `limits.power_limit_kw`
  is set, the estimated hydraulic power at nominal speed and current load
  (`pressure_bar * flow_lpm / 600`, standard formula) is compared against
  the limit; if it would be exceeded, nominal speed is scaled down by the
  same ratio. Honesty note: the manual states only that "the system is able
  to calculate the expected power ... and can decrease the speed" -- it
  does NOT publish the exact formula. Our power estimate (hydraulic power
  from pressure x flow) is standard physics, not a disassembly-confirmed
  match; worth cross-checking against real travel-log data once on site.
  Counter `info.power.limit` increments whenever a ride is actually
  limited (this counter id was already confirmed to exist in the stock
  product's Messages_.txt from the disassembly, but was unwired until now).
- **Deceleration time compensation** (Section 6.3.1) -- NOW IMPLEMENTED,
  same file. When a ride ran under power-limited (reduced) speed, starting
  the deceleration ramp is delayed by `tx` seconds so the car still covers
  roughly the expected deceleration distance before dropping to levelling
  speed, keeping total travel+levelling time close to the non-limited case
  (matches the manual's Figure 37 qualitatively). The manual gives no tx
  formula either ("calculated by the Pro-Hydro system automatically") --
  ours is derived from first-principles geometry of our own linear-ramp
  model (see the large docstring in control/power_limit.py for the exact
  derivation). tx -> 0 whenever power limiting isn't actively reducing
  speed, so this is a no-op for all normal (non-power-limited) rides.
  Verified in mock mode on the Pi: forcing `power_limit_kw: 1` produced
  "power limitation active -- 0.800 -> 0.058 m/s (factor 0.07)" followed by
  "deceleration time compensation -- delaying decel start by 5.09s"; with
  `power_limit_kw: 50` (not binding) neither log line appears and full
  0.8 m/s / 208.74 Hz is used, confirming the feature is correctly inert
  when no limiting is needed.
- Confirmed (Figure 1, Section 1.2, page 4): down travel is **always**
  mechanical/valve-only, never drive-controlled -- matches our
  `directions.down` transitions in controller.yaml, which already only use
  `output:18/12` (solenoid on/off), never a `speed:`/frequency command. No
  bug found here, just independent confirmation.
- Confirmed drive commissioning steps (Section 3.4.3) match exactly what
  we already had recorded: A1-01=2, H5-01="1F", H5-02="8", SC-SP bridge
  removed, HC-H1-H2 bridge kept.
- Confirmed default UI password is 1111 (setup level), 4252 (technician/
  advanced level) -- not something we need to replicate (our own web UI
  has no password gate at all currently), but worth knowing for parity if
  that's ever wanted.

**Levelling recovery -- NOW IMPLEMENTED** (Section 6.3.2, "Levelling speed
control", Figure 38): the "recover" action in controller.yaml's up
"3-1" transition now actually does something -- `ActionExecutor` gained
an `on_recover` hook (state_machine.py), wired in main.py's
`start_levelling_recovery()`. If the car is still at levelling speed
`limits.max_levelling_time_s` after decel starts, frequency is increased
by `limits.frequency_increase_pct` every 3 seconds (repeating) until the
ride ends (A removed -> soft stop, guarded the same `iteration_id` way as
every other async sequence in this codebase). Disabled by default
(`frequency_increase_pct: null`) since the % value isn't disassembly-
confirmed (see controller.yaml's comment on `parameters.txt`'s
`recovery = 3000 300` line -- only the first number, 3000ms, maps
cleanly to max_levelling_time_s; the second number's scale to the
manual's 1-50% range is a guess we chose not to make). The dead
`recovery_slope`/`recovery_value_hz` placeholders (unused anywhere in
code) were removed. Verified in mock mode on the Pi: with
`max_levelling_time_s: 2` and `frequency_increase_pct: 20`, staying at
levelling speed produced 3 correctly-spaced, correctly-scaled frequency
steps (10.44 -> 12.52 -> 14.61 -> 16.70 Hz, i.e. +20% of base per step),
and removing A (soft stop) cleanly stopped further steps immediately.

**Alarm outputs -- partially addressed.** Our `control/alarms.py` still
drives our own chosen Pi GPIO pins (20/21) rather than the stock
product's drive relays (M3-M4/M5-M6 on the Yaskawa drive). We did NOT
replicate the drive-relay routing: that would require writing Yaskawa
H2-01/H2-02 (MFDO function select) to a "communications output" mode and
then driving the actual relay state over Modbus, and we do not have the
GA700 Technical Manual's H2 parameter table to confirm the correct
values -- guessing here risks misconfiguring a real relay output, so
per this project's standing rule (never present a guess as fact) we
left it alone rather than fabricate register values. What we DID add
(CONFIRMED, Section 4.11): NO/NC polarity support -- `limits.alarm1_nc`/
`alarm2_nc` (default false = NO, matching the manual's own default
convention). When NC, the GPIO output is inverted (pin high = contact
closed = no alarm), matching how a real NC dry contact should behave
regardless of which hardware carries the signal. If the installation
genuinely needs the signal to physically originate from the drive's
own M3-M4/M5-M6 terminals (e.g. because of existing lift-controller
wiring expecting it there), the practical fix is wiring our Pi GPIO
alarm output into whatever the drive relay would have fed, rather than
a software change -- functionally identical, just not literally the
same silicon driving the contact.

**All 5 remaining flagged gaps -- NOW IMPLEMENTED this session:**
- **Advanced Parameters (raw register access)**: new `control/yaskawa_params.py`
  implements the confirmed 22-entry group table + label->address formula
  (`base + param_number - 1`) as a reusable `translate_label()`/`resolve()`,
  plus `YaskawaInverter.read_register()` (new -- we only had `write_register`
  before). New API routes `/data/params/read` and `/data/params/write`,
  new "Gelişmiş" UI tab (label OR raw hex address, read populates the value
  field, write requires a confirm() dialog). Verified end-to-end in the
  browser against the mock drive: read "C4-01" -> resolved to 0x0215,
  wrote a value, read it back correctly.
- **Sensor averaging** (`io/adc.py` PressureSensor, `io/thermometer.py`
  Thermometer): both gained `sample_count` (default 1 = old single-read
  behaviour, unchanged). The real device's exact N and invalid-reading
  threshold were never disassembly-confirmed, so ours only discards
  full-scale (1023) ADC outliers rather than a guessed cutoff -- a
  deliberately more conservative noise filter than claiming full parity.
- **RideTracker CSV fields**: `start_torque`/`start_value`/
  `build_pressure_bar`/`drop_time_s`/`norm_torque`/`level_time_s`/
  `level_value`/`max_value` are now real, populated from state already
  tracked elsewhere (PressureTracker's peak/peak_time/stabilized_time,
  gained a public `.peak` property and now exposed per-direction via
  `ActionExecutor.get_tracker()`; the existing loss/torque-compensation
  computation in main.py's speed_change now also captures the first and
  latest values into the ride). **Found and fixed a real semantic bug
  along the way**: `norm_pressure_bar` was previously just "end-of-ride
  pressure" (an unconfirmed guess) -- the official manual's Travels-detail
  popup (Section 4.9, page 27) independently confirms it actually means
  "Stabilized pressure" (pressure once the build-up phase settles, which
  is what speed/torque compensation is computed against for the rest of
  the ride). Fixed to match, with end-of-ride pressure kept only as a
  fallback for rides that never reach "raised"/"stabilized" (e.g. a short
  inspection move). Verified in mock mode: a ride that reached
  "stabilized" produced `start_torque=100.0, start_value=208.74,
  build_pressure_bar=22.86, drop_time_s=0.225, norm_pressure_bar=22.41,
  norm_torque=100.0, level_time_s=4.27, level_value=15.66,
  max_value=208.74` -- all non-zero and plausible, versus all-zero before.
- **LearnTracker real-time updates**: `control/learn.py`'s `suggestion`
  now recomputes after every single learning run instead of only once
  `min_runs` is reached -- `learned` (the "completed" flag) still only
  flips true at `min_runs`, matching the manual's own "Learning completed"
  checkbox behaviour, but the live numbers now actually refine
  progressively as the manual's Operation Mode screen describes.
- **TemperatureInhibitListener**: `io/thermometer.py`'s `Thermometer`
  gained an optional `inhibit` callback; when it returns true, `read()`
  returns the last valid cached value without touching the backend or
  incrementing error counters (intentional suppression, not a fault) --
  wired to a new `sensors.temperature.inhibit_pin` config (null/disabled
  by default, since which real GPIO pin the stock device ties this to was
  never disassembly-confirmed -- installation-specific wiring).

**Two more tiny gaps closed this session:**
- `up.travel`/`up.relevel` counters now wired (see Counter.cpp entry above)
  -- incremented once per "up" ride in main.py's speed_change, guarded by a
  `counted_type` flag in `ride_info` so the "0-1" transition's duplicated
  `speed:re_levelling` action (fires twice, see controller.yaml) doesn't
  double-count.
- Confirmed official setting ranges now enforced as HTML `min`/`max` on the
  matching input fields (motor voltage/power/current/rpm, ram diameter,
  number of rams, suspension ratio, pump flow, all curve speeds/times,
  alarm pressure ranges, max levelling time, frequency increase %, power
  limit). Browser-level hint only, not a server-side clamp. Note: the
  Speeds&Curves screen's own nominal-speed field range (0.05-1.2 m/s, from
  its screenshot) is wider than Table 1's general "setting range" text
  (0.05-1.00 m/s) -- used the field's own stated range since that's the
  directly analogous value for an HTML min/max.

**FOUND AND FIXED this session: spurious re_levelling glitch on fast A/B
arrival.** A ride where A and B arrive only ~10ms apart (two
near-simultaneous input changes, very plausible on real hardware too)
previously caused the "0-1" transition to fire `speed:re_levelling`
before the "3" transition's `speed:initial`/`speed:high` took over --
confirmed in mock-mode testing: `input 27 (A) -> True (0->1)`, 8ms later
`input 22 (B) -> True (1->3)`, but `speed -> re_levelling` logged 1ms
after THAT. Root cause: `wait:high`'s poll only ever delayed which
actions ran next, it never branched between "B arrived in time" (normal
ride) vs. "timed out" (genuine re-levelling) -- both cases fell through
to the exact same `output:19:on`/`speed:re_levelling` actions.

Fixed in `state_machine.py`'s `_poll_high_input`: when the high (B) input
is found already active, the function now returns immediately WITHOUT
running the rest of the "0-1" action list -- the separately-firing
transition triggered by B's own input change (already fired, or about to
fire within the same GPIO poll tick, per `GpioManager._run`'s single pass
over all watched pins) handles the real ride. Only the timeout path still
runs `output:19:on`/`speed:re_levelling` (genuine re-levelling). Verified
in mock mode: fast A/B (8ms apart) now goes straight `speed -> initial` ->
`speed -> high` with no re_levelling log line at all; A-alone-then-timeout
(2s, no B) still correctly logs "timed out... proceeding as re-levelling"
followed by `speed -> re_levelling` exactly as before -- confirming the
genuine re-levelling path is untouched by the fix.

**Confirmed official parameter ranges** (NOW added as HTML min/max, see
above): motor voltage 200-600V, current
1-36.75A, power 1-100kW, rated speed 1000-3000rpm; ram diameter 20-300mm,
rams 1-10, suspension ratio 1-4, pump flow 10-1500 l/min, empty car
pressure 6-50 bar; nominal speed 0.05-1.00 m/s, inspection 0.05-0.30 m/s,
levelling/re-levelling 0.01-0.15 m/s, accel/decel 0.2-10s, soft-stop
0-1.5s, max levelling time 1-20s, frequency increase 1-50%/3s, power
limit 1-100kW.

**Confirmed drive-side physical/commissioning steps** (not software, but
needed before our system can work at all): H1-H2-HC bridge must remain
intact unless using Safe Disable wiring (this is the "H2-01 / main
contactor feedback" safety circuit we flagged earlier as never-written by
software -- confirmed it's a physical bridge/jumper requirement on the
drive terminals, not a software-settable parameter at all); SC-SP bridge
must be REMOVED; A1-01=2, H5-01="1F", H5-02="8" must be set by hand on the
drive's own keypad before any Modbus communication can start (chicken-and-
egg: these settings ARE the Modbus config, can't be set over Modbus);
EMC filter screw B->A while powered off; motor contactors should be
deenergized ~1s after the car reaches the stop switch (this is the
EXTERNAL lift controller / contactor relay's own timing requirement, not
something ev40ctl's GPIO needs to implement -- our `soft_stop_time_s`
default of 0.15s is actually the CORRECT, confirmed-matching value for
the Pro-Hydro-internal ramp-to-zero, a separate concept from the ~1s
external contactor delay).

### RESOLVED: motor nameplate data was never written to the drive

Found while investigating a real-world question (the motor is an SB-brand
2-pole asynchronous motor): `hydro::setMotor(DataManager&, const Motor&)`
(0x54168, 2616 bytes) writes the Motor struct to **19 separate Yaskawa
parameters** -- confirmed by extracting every embedded label string in its
range: `E1-01/04/05/06/07/08/09/10/13` (V/f curve) and `E2-01/02/03/04/05/
06/07/08/10` (motor parameters), plus `C3-01` (slip compensation gain).
ev40ctl's `motor:` config existed and was editable from the web UI, but
was **never actually written to the drive anywhere** -- a real gap, not
cosmetic: wrong/default motor tuning on the drive directly affects torque
and efficiency, and `E2-04` (pole count) wrong would badly mistune the V/f
curve.

**Implemented in ev40ctl:** `control/motor_init.py`, but NOT a 1:1 port --
only the 7 of 19 parameters safely derivable from plain nameplate data:
`E1-01` (input voltage), `E1-04`/`E1-06` (max/base frequency -- E1-04 set
to exactly `motor.frequency`, not higher, which doubles as a safety
ceiling given our `speed_to_hz()` calibration isn't yet verified against a
real measured car speed), `E1-13` (base voltage), `E2-01` (rated current),
`E2-03` (no-load current), `E2-05` (resistance), `E2-04` (pole count, new
`motor.pole_count` config field -- confirmed 2 for this installation).
Deliberately skipped: `E1-05/07/08/09/10` (V/f curve mid/min points --
describe curve *shape*, not derivable from two endpoints) and `E2-02/06/
07/08/10` (slip, leak inductance, iron saturation, mechanical loss --
motor-construction-specific, meant to come from running the drive's own
Auto-Tuning procedure, not manual entry) and `C3-01` (no source value,
drive's factory default is reasonable). Gated behind
`inverter.apply_motor_params_on_start` (default `false`, same opt-in
philosophy) -- the `motor:` config values are still placeholders except
`pole_count`; fill in real nameplate data before enabling. Tested against
`MockModbusBackend`: all 7 registers/scalings verified correct.

### RESOLVED: speed changes must ramp in software, not jump instantly

Found while auditing ev40ctl against the original for behavioral fidelity.
`hydro.defaults` (see above) writes Yaskawa parameters **C1-01 through
C1-11 to 0** -- these are the drive's own acceleration/deceleration curve
registers. Zeroing them means the drive itself applies essentially no
ramp: it will jump to whatever frequency it's told as fast as physically
possible. Combined with the confirmed `CurveParameters` struct (`uint32
startTimeMs, uint32 endTimeMs, double target` -- see "Confirmed: Parameter
file formats" above) and your real `acceleration = 1000 2000 0.8 1` /
`deceleration = 700 1500 0.06` data, this only makes sense if **pro-hydro
itself ramps the frequency reference in software**, sending a sequence of
intermediate setpoints between startTimeMs and endTimeMs rather than one
jump -- deliberately taking that responsibility away from the drive.

ev40ctl's `speed_change()` was previously doing exactly the single-jump
`set_frequency_hz(target)` this setup can't tolerate gracefully. Fixed:
`_ramp_frequency()` in `main.py` spreads the change from `inverter.last_hz`
to the target over the confirmed window (`curve.acc_end_s - acc_start_s`
for "high", `dec_end_s - dec_start_s` for "low"; `soft_stop_time_s` for
`soft_stop`, though that duration itself isn't independently confirmed --
only the ramp-vs-jump behavior is). Implementation is our own (linear
interpolation, fixed 150ms step), not a traced copy of the real curve
shape -- `CurveParameters::load()`'s actual interpolation function (and
whether `align` does anything beyond a flag) was never disassembled.
Non-blocking, Timer-chain based like the rest of `state_machine.py`: each
step checks the direction's `iteration_id` first, so a new transition
(reversal, fault, inspection) cancels an in-flight ramp instead of
fighting it -- verified in testing: an inspection signal mid-ramp stopped
the frequency climb immediately rather than continuing to target.

**Implemented in ev40ctl:** `control/viscosity.py` (Walther equation),
`control/compensation.py` ports the full chain (`LossEstimator.getLoss` →
`TorqueParameters` linear rescale → int). The real register address
(0x0215) is now WIRED to an actual Modbus write: `YaskawaInverter.
write_register()` in `modbus/yaskawa.py`, called from `main.py`'s
`speed_change()` right after computing the value, gated behind
`loss.write_to_hardware` in controller.yaml (default `false` -- this is a
deliberate opt-in switch, not automatic just because the code path
exists). With a value outside the drive's documented 0-250 range the
write is skipped and a warning logged instead.

**Also open:** `LearnTracker::getLossCompensation` (0x68da9) partially
traced (see its own table entry) -- not required to close this chain.

---

## TransitionProcessor::next() — action-list executor — CONFIRMED

Address `0x4151c`, size 1680 bytes. Signature:
`next(unsigned long iterationId, vector<string> actions, unsigned index)`.
Interprets the space-split action tokens from a transition's config line
(e.g. `waitHigh #1 levelingSpeed levelingSpeed`), called from
`TransitionProcessor::changed()` after a transition is found.

```cpp
void TransitionProcessor::next(unsigned long iterationId,
                                vector<string> actions, unsigned index) {
    lock_guard<recursive_mutex> lock(mutex);

    if (iterationId != this->iterationCount)    // this+0x8c
        return;   // a newer sequence superseded this one -- silently abandon

    if (index >= actions.size()) {
        this->timer.cancel();                   // this+4
        Logger::info("end of sequence " + to_string(index));
        return;
    }

    string action = actions[index];

    if (isdigit(action[0])) {
        int ms = stoi(action);
        Logger::info("waiting for " + to_string(ms));
        Timer::start(ms, 0, [=]{ next(iterationId, actions, index+1); });
        //  ^^^ ASYNC -- a real timer callback, NOT a blocking sleep.
    }
    else if (action[0] == '+') {
        vector<string> rest(actions.begin()+index+1, actions.end());
        next(iterationId, rest, 0);   // restart with the remainder, from index 0 -- the loop construct
    }
    else {
        // named action (also covers "#N" valve/output tokens -- the '#'
        // prefix is handled INSIDE this generic dispatcher, not as its
        // own branch here)
        this->valueSetterGetter.getValue();         // this+0x38
        this->actionDispatcher(buffer, action);     // this+0x48, function pointer -- the actual GPIO/valve/speed effect
        if (this->runInfoCallback != nullptr) {     // this+0x4c
            double target = this->valueProvider.getTarget();   // this+0x10
            this->runInfoCallback(action, target);  // reports "action X executed, target Y" outward (UI/logging)
        }
        timestamp = getTimeStamp();
        Timer::start(0, 0, [=]{ next(iterationId, actions, index+1); });
        //  ^^^ ALSO async -- even a zero-delay step goes through the timer/event
        //      loop, never a direct synchronous call.
    }
}
```

### Architecture mismatch vs. our ev40ctl implementation — IMPORTANT

The real product's entire action sequence runs on an **async timer/event
loop** — nothing ever blocks a thread, not even the zero-delay "named
action" step. Our `control/state_machine.py` `ActionExecutor` instead runs
the whole action list **synchronously inside the GPIO polling thread**
(`time.sleep()` for `wait:<ms>`, a blocking poll loop for `wait:high`,
confirmed in testing: the GPIO poll thread visibly stalls for the full
2-second `wait:high` timeout, and a second input change during that window
isn't picked up until the stall ends).

This is a real behavioural difference, not just a style one: on the real
product, a safety-relevant input (e.g. inspection mode engaging, or the
opposite-direction input) can interrupt a sequence immediately because the
polling loop is never blocked. In ev40ctl today, it can't — it has to wait
out whatever `wait:` step is currently running. Worth fixing (move action
execution onto Python's own timer/event mechanism, e.g.
`threading.Timer`-chained callbacks instead of a blocking loop) before
this runs anything safety-relevant. Not fixed yet — flagging it here
rather than quietly leaving it.

The `"+"` loop-restart token is confirmed to explain
`control.learn..1 = learn #0 1000 +` — it's a real, deliberate repeat
construct, not a leftover/typo.

### FIXED: ev40ctl now matches this architecture

`control/state_machine.py` was rewritten: `Direction` now carries an
`iteration_id` bumped on every transition; `ActionExecutor` runs entirely
via `threading.Timer` callbacks (`_run`/`_poll_high_input`/
`_poll_track_buildup`), checking `iteration_id` at every step exactly like
the real `next()`. No step blocks the GPIO polling thread anymore.

Verified in testing: triggered `up`'s `0-1` transition (enters a 2s
`wait:high`), then 150ms later sent an unrelated input change (pin 17).
The new input was processed essentially immediately (within one poll
tick), starting a *new* sequence (`1->5`) that ran to completion
(`"end of sequence 3"`, matching the real product's own log line format)
while the old `wait:high` sequence's pending timer silently fired-and-
no-op'd ~2s later with no log output at all -- exactly the real binary's
`if (iterationId != this->iterationCount) return;` behaviour, confirmed
by absence of any `wait:high`/timeout log around the expected time.

## SB/SEIM catalog cross-check + motor/pump model selectors

User supplied the real equipment's official catalogs: `Motor Katalogu.pdf`
(SB S.r.l. -- submerged 3-phase lift motors) and `Pompa Katalogu.pdf`
(SEIM S.r.l. -- PA/PAVE submerged screw pumps). Both were extracted with
`pdfplumber` table extraction (far more reliable for these multi-column
tables than raw text extraction, which scrambles column order) and
programmatically converted into `src/ev40ctl/catalog/sb_motors.py` (262
confirmed 3-phase, 2-pole motor variants, 1.5-73.5kW) and
`src/ev40ctl/catalog/seim_pumps.py` (33 confirmed PA/PAP/PAVE pump
variants with a 10-bar reference flow/power point each). Every row is
copied straight from the PDF's own tables, not interpolated or guessed --
see each module's docstring for scope and field definitions.

### Found: motor.rpm and motor.current_a don't match any catalog entry

Cross-checking `config/controller.yaml`'s `motor:` section against the
full catalog surfaced a real, previously-unflagged discrepancy:

- **`pole_count: 2` is corroborated** -- every single 3-phase motor in the
  SB catalog (all 262 variants, across every power class 1.5-73.5kW) is
  2-pole. The catalog has no 3-phase 4-pole lift motor at all.
- **But `rpm: 1450` contradicts that.** A 2-pole motor's 50Hz sync speed
  is 3000rpm; with slip, real running speed is ~2850-2950rpm -- matching
  SEIM's own pump performance tables, which are tabulated at 2750/3350rpm
  drive speeds. 1450rpm is a classic 4-pole speed (1500 sync minus slip).
  This value currently only feeds `motor_init.py`'s `apply_autotuning_data`
  (T1-07, Auto-Tuning base speed) -- not yet anything that runs the drive,
  but it would silently corrupt an Auto-Tuning run if left uncorrected.
- **`current_a: 22` doesn't match any catalog entry either.** For 11kW
  (the configured `power_kw`), every catalog variant's delta-connection
  rated current is 26-27A (400/415V) or 46A (230V) -- nothing close to
  22A at any voltage/power combination in the whole catalog.

Neither value has been changed -- the real nameplate on site is the only
trustworthy source, and it hasn't been read yet. Flagged in `controller.yaml`
next to `motor:` and surfaced in the UI's catalog-picker explanation text
so it isn't missed again.

### Added: SB Motor / SEIM Pompa model selectors (web UI)

Motor tab now has a "SB Motor modeli" dropdown, populated client-side from
a new `GET /data/catalog/motors` endpoint (backed by `sb_motors.MOTORS`).
Picking a code autofills voltage/frequency/power_kw/current_a (from the
catalog's delta-connection figures -- the VFD drives the motor at a single
fixed winding connection) and pole_count=2; `noload_current_a` and
`resistance_ohm` are deliberately left untouched since the catalog doesn't
publish them. Nothing is saved until the existing "Kaydet" button is
clicked -- the picker only pre-fills the same fields a human would type.

A "SEIM Pompa modeli" dropdown (same tab, `GET /data/catalog/pumps` /
`seim_pumps.PUMPS`) is informational only -- the pump has no Modbus
connection (driven mechanically off the motor shaft), so selecting one
just displays its catalog reference flow/power figures (10 bar, both
listed drive speeds and viscosities) and persists the choice to a new
`pump.model` config field for record-keeping. New `pump:` config section
added to `config.py`/`config_store.py`/`api/server.py`/`controller.yaml`
mirroring how `inverter.model` was wired in the earlier GA700/L1000H work.

`readPrefixed()` (index.html) was extended to pass `<select>` values
through as strings instead of `parseFloat`-ing them, since `motor_model`
now lives inside `#tab-motor` and is swept up by the generic
`saveSection('motor')` call along with the numeric fields.

Also confirmed from the SEIM catalog (bears on the smooth/quiet-ride
tuning discussion): PA/PAVE pumps are explicitly designed for "low noise,
efficiency and low pulsation" submerged lift service (56-68 dB(A) at
2900rpm depending on model), and both catalogs agree the required
direction of rotation is clockwise viewed from the motor-coupling flange
side -- a real wiring requirement (not a software concern) worth
double-checking once the motor is physically connected.

## Pressure-compensated pump flow (completes the earlier catalog work)

Finished the item flagged as incomplete in the system review: `catalog/seim_pumps.py`
now stores each SEIM pump's **full** 10-80 bar performance curve (not just
the single 10-bar reference point from the first pass), extracted the same
way via `pdfplumber` (one PDF table row had its 8 numeric columns merged
into a single wrapped cell for most PA/PAP models at the 40-bar row --
fixed by tokenizing the whole row's text on whitespace instead of trusting
pdfplumber's own cell boundaries there).

New `flow_at(code, rpm, pressure_bar, cst)`: two-stage linear interpolation
(along rpm within the two bracketing pressure rows, then along pressure
between those two results), clamped to the catalog's own tabulated
pressure range per model. New `pressure_correction_factor(code, rpm,
pressure_bar, reference_bar=10)`: ratio of flow-at-reference to
flow-at-actual-pressure -- how much a Hz command needs scaling up (pump
delivers less per revolution as pressure rises, confirmed from the
catalog's own numbers: PA055#4D drops ~6.5% from 10 to 70 bar) to still
deliver the same real flow. Falls back to 1.0 (no correction) whenever
pressure is missing/non-positive -- a disconnected sensor (`io/adc.py`'s
own `bar <= 0` invalid check) must never distort the speed command.

`control/hydraulics.py`'s `Installation.speed_to_hz`/`hz_to_speed` gained
an optional `pressure_correction: float = 1.0` multiplier -- deliberately
kept catalog-agnostic (generic first-principles hydraulics module, no
pump-brand coupling), so the actual correction factor is computed at the
call site. `main.py`'s `speed_change()` now computes it right where
`pressure.read_bar()` was already being called for power-limiting: pump
shaft rpm is estimated from the (uncorrected) commanded Hz via
`motor.rpm * hz / motor.frequency` (a one-shot approximation, not an
iterative solve -- the correction itself is only a few percent, doesn't
need one), then looked up against `cfg.pump.model`'s curve. Only engages
once a pump model is actually selected in the UI (`cfg.pump.model` set) --
otherwise correction stays 1.0 and behaviour is byte-identical to before
this change. Deliberately NOT applied to `start_levelling_recovery()`'s
reference `base_hz` (a secondary, already-approximate weak-pump-recovery
feature) -- adding it there isn't worth the inconsistency it would
introduce between two different interpretations of "pressure-corrected".

UI's pump reference panel and flow-suggestion calculator were updated for
the new nested `curve` shape (`pumpRow10()` picks the 10-bar row for
display) and now show which pressure points are loaded, with a note that
the live speed command is now pressure-compensated automatically.
