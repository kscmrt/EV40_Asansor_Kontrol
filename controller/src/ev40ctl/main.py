from __future__ import annotations

import argparse
import logging
import logging.handlers
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ev40ctl.config import Config
from ev40ctl.io.gpio import GpioManager, MockGpioBackend, make_backend
from ev40ctl.io.adc import make_pressure_sensor
from ev40ctl.io.thermometer import make_thermometer
from ev40ctl.io.signal import SignalManager, resolve_fault_blink_code
from ev40ctl.io.encoder import EncoderCounter, make_encoder
from ev40ctl.drives import SUPPORTED_DRIVERS, make_drive
from ev40ctl.drives import catalog as drive_catalog
from ev40ctl.drives.limit import FrequencyLimitedDrive, max_frequency_hz
from ev40ctl.sd_notify import notify
from ev40ctl import wifi
from ev40ctl.control.state_machine import Direction, ActionExecutor
from ev40ctl.control.jog import ManualJogController
from ev40ctl.control.tracker import PressureTracker
from ev40ctl.control.hydraulics import Installation
from ev40ctl.control.power_limit import limited_speed_ms, decel_compensation_s
from ev40ctl.control import curve as curve_timing
from ev40ctl.control.compensation import LossCompensator
from ev40ctl.control.rides import RideLog
from ev40ctl.control.counters import Counters
from ev40ctl.control.datalog import DataLogger
from ev40ctl.control.learn import LearnTracker
from ev40ctl.control.alarms import AlarmMonitor
from ev40ctl.control.diagnostics import (
    BUZZER_TCA_BIT,
    BuzzerController,
    HydraulicHealthMonitor,
    build_diagnostics_zip,
    read_cpu_temp_c,
)
from ev40ctl.io.oled import OledDisplay
from ev40ctl.control import io_functions
from ev40ctl.io.i2c_devices import Tca9555, open_bus
from ev40ctl.io.y19 import Y19Monitor
from ev40ctl.control.telemetry import DriveMonitor, RideTracer
from ev40ctl.control.shaft import ShaftLearner, wait_for_hold
from ev40ctl.config_store import ConfigStore
from ev40ctl import param_limits
from ev40ctl.api.server import start_server
from ev40ctl.catalog import sb_motors, seim_pumps

logger = logging.getLogger("ev40ctl.main")

START_TIME = time.time()
# Exit code of a restart requested from the web UI (systemd restarts on failure).
RESTART_EXIT_CODE = 3

RAMP_STEP_S = 0.15  # how often an in-progress ramp sends an updated frequency setpoint
RECOVERY_MAX_STEPS = 5  # levelling recovery: at most this many frequency increases per ride

# Per-direction count of frequency commands. Each _ramp_frequency call takes
# the next number; a ramp step whose number is no longer the latest stops,
# so a newer speed command in the same ride (e.g. the second
# speed:re_levelling of "0-1", or "1-3+moving" during a start ramp) replaces
# an in-flight ramp instead of two ramps writing in turn.
_ramp_seq: dict[str, int] = {}
_ramp_seq_lock = threading.Lock()


def _next_ramp_seq(direction: str) -> int:
    with _ramp_seq_lock:
        _ramp_seq[direction] = _ramp_seq.get(direction, 0) + 1
        return _ramp_seq[direction]


def _ramp_frequency(inverter, counters, direction: str, to_hz: float, duration_s: float,
                     iteration_id: int, get_iteration_id, on_done=None,
                     step_s: float = RAMP_STEP_S) -> None:
    """Spread a frequency change over duration_s instead of jumping straight
    to the target in one Modbus write.

    CONFIRMED necessary (see REVERSE_ENGINEERING_NOTES.md): drive_init.py's
    hydro.defaults sequence writes C1-01..C1-11 (the Yaskawa drive's own
    acceleration/deceleration curve parameters) to 0 -- the real pro-hydro
    deliberately disables the drive's own ramp and does the smoothing in its
    own software instead. We were previously sending one instant
    set_frequency_hz(target) call, which -- now that the drive's own ramp is
    zeroed -- would command an abrupt, non-elevator-like speed jump.

    duration_s comes from control/curve.py's ramp_duration_s (curve.acc_time_s
    for the "high" ramp, curve.dec_time_s for "low" -- the fields the web UI
    edits); this function itself (S-curve via curve.s_curve, fixed step
    interval) is our own choice, not a traced copy of the real curve shape,
    which was never fully disassembled. It was linear until 2026-12-11; the
    S-curve softens the start and end of each ramp without changing its
    duration or the distance the car covers during it.

    Non-blocking by design, consistent with state_machine.py's Timer-chain
    architecture: each step is scheduled via threading.Timer and checks
    iteration_id before sending, so a new transition (direction reversal,
    fault, etc.) cancels an in-flight ramp instead of fighting it.

    on_done, if given, runs once the ramp has ended -- after its last step,
    or after a failed step -- but NOT when a newer transition, or a newer
    frequency command for the same direction (_ramp_seq), superseded it.
    """
    def finish() -> None:
        if on_done is not None:
            on_done()

    seq = _next_ramp_seq(direction)
    from_hz = inverter.last_hz
    if duration_s <= 0 or abs(to_hz - from_hz) < 0.01:
        try:
            inverter.set_frequency_hz(to_hz)
        except Exception:  # noqa: BLE001
            counters.increment("err.comm.fail")
        finish()
        return

    steps = max(1, round(duration_s / step_s))

    def step(i: int) -> None:
        if get_iteration_id(direction) != iteration_id or _ramp_seq.get(direction) != seq:
            return  # a newer transition or command superseded this ramp -- abandon silently
        hz = from_hz + (to_hz - from_hz) * curve_timing.s_curve(i / steps)
        try:
            inverter.set_frequency_hz(hz)
        except Exception:  # noqa: BLE001
            counters.increment("err.comm.fail")
            finish()
            return
        if i < steps:
            t = threading.Timer(step_s, lambda: step(i + 1))
            t.daemon = True
            t.start()
        else:
            finish()

    step(1)


class RunCommandGuard:
    """Serializes the drive's RUN command so a deferred stop can never land
    after a newer run decision.

    Every explicit set_running() bumps an epoch under one lock. A soft stop
    remembers the epoch when it starts and, when its ramp ends, drops RUN
    only if no run decision happened in between -- checked and written
    under the same lock, so a ride starting in either direction while the
    stop ramp is in flight can't lose RUN to the stale stop (code-review
    HIGH, 2026-11-23). The lock is held across the Modbus write; RUN changes
    are rare, so the brief blocking is acceptable.
    """

    def __init__(self, drive) -> None:
        self._drive = drive
        self._lock = threading.Lock()
        self._epoch = 0
        self._inhibit = False

    def set_running(self, running: bool) -> None:
        with self._lock:
            self._epoch += 1
            self._drive.set_running(running and not self._inhibit)

    def set_inhibit(self, inhibit: bool) -> None:
        """Programmable "Pompa durdurma" input (control/io_functions.py):
        while active RUN stays off, and a running pump stops at once."""
        with self._lock:
            self._inhibit = inhibit
            if inhibit:
                self._epoch += 1
                self._drive.set_running(False)

    @property
    def inhibited(self) -> bool:
        return self._inhibit

    def snapshot(self) -> int:
        with self._lock:
            return self._epoch

    def stop_if_unchanged(self, epoch: int) -> bool:
        with self._lock:
            if self._epoch != epoch:
                return False
            self._drive.set_running(False)
            return True


def _soft_stop(inverter, counters, run_guard: RunCommandGuard, direction: str,
               duration_s: float, iteration_id: int, get_iteration_id) -> None:
    """Ramp to 0 Hz, then remove the drive's run command.

    CONFIRMED needed on the real GA700 (2026-11-23): soft stop used to only
    ramp the frequency to 0, leaving the drive in RUN at 0 Hz (status
    0xC005) until the next ride. Run is removed even if the final 0 Hz write
    failed -- dropping RUN is the safe direction -- and a failure to drop it
    is counted rather than raised, like the ramp's own write errors. It is
    skipped if this direction moved on or any newer run decision was made
    (see RunCommandGuard).
    """
    epoch = run_guard.snapshot()

    def stop_run() -> None:
        if get_iteration_id(direction) != iteration_id:
            return
        try:
            run_guard.stop_if_unchanged(epoch)
        except Exception:  # noqa: BLE001
            counters.increment("err.comm.fail")

    _ramp_frequency(inverter, counters, direction, 0.0, duration_s,
                    iteration_id, get_iteration_id, on_done=stop_run,
                    step_s=min(0.05, RAMP_STEP_S))


def emergency_stop(inverter, run_guard: RunCommandGuard, counters) -> None:
    """Drop RUN and command 0 Hz now (fault, pump-stop input, shutdown).
    Each step is tried on its own; a failure is counted, never raised."""
    try:
        run_guard.set_running(False)
    except Exception:  # noqa: BLE001
        counters.increment("err.comm.fail")
    try:
        inverter.set_frequency_hz(0.0)
    except Exception:  # noqa: BLE001
        counters.increment("err.comm.fail")


def build(cfg: Config, ride_log: RideLog, counters: Counters, learn_tracker: LearnTracker, pressure, thermometer,
          encoder: EncoderCounter | None = None, shaft: ShaftLearner | None = None,
          exports: dict | None = None):
    gpio_backend = make_backend(cfg.gpio["backend"])
    gpio = GpioManager(gpio_backend, cfg.gpio.get("poll_interval_ms", 50))

    inverter = make_drive(
        cfg.modbus, cfg.inverter,
        on_read_error=lambda: counters.increment("err.comm.read"),
        on_write_error=lambda: counters.increment("err.comm.write"),
    )
    # Frequency ceiling (drive E1-04) in front of every frequency command.
    inverter = FrequencyLimitedDrive(inverter, lambda: max_frequency_hz(cfg))
    # All RUN on/off decisions go through this, never inverter.set_running().
    run_guard = RunCommandGuard(inverter)
    if exports is not None:
        exports["run_guard"] = run_guard   # main(): programmable pump-stop input
    tracker = PressureTracker()
    installation = Installation.from_config(cfg.installation)

    # CONFIRMED feature (official EV40-F User Manual Sections 4.11/6.3.1/6.4,
    # see control/power_limit.py for the full derivation): remembers, per
    # direction, the speed-reduction factor k used for the most recent "high"
    # (nominal) ride -- so the matching "low" (deceleration) transition can
    # apply the deceleration time compensation (tx) that keeps it.
    power_limit_factor: dict[str, float] = {}
    # Speed name last commanded per direction: curve.ramp_duration_s treats
    # "high" after "initial" as a start from standstill (acc_time_s).
    last_speed: dict[str, str] = {}

    def speed_change(direction: str, name: str) -> None:
        if name == "soft_stop":
            duration = cfg.curve.get("soft_stop_time_s", 0.0)
            _soft_stop(inverter, counters, run_guard, direction, duration,
                       executor.get_iteration_id(direction), executor.get_iteration_id)
            return
        speed_ms = cfg.speeds.get(name)
        if speed_ms is None:
            logger.warning("unknown speed name: %s", name)
            return

        # CONFIRMED feature (Section 4.11/6.4): "Power limitation" reduces
        # the nominal ("high") speed when the estimated hydraulic power draw
        # (from current load/pressure) would exceed limits.power_limit_kw.
        # See control/power_limit.py for the formula and its honesty caveat
        # (the manual gives no exact formula, only the qualitative behaviour).
        if name == "high":
            power_limit_kw = cfg.limits.get("power_limit_kw")
            limited_ms, factor_k = limited_speed_ms(
                speed_ms, pressure.read_bar(), installation, power_limit_kw)
            if factor_k < 1.0:
                logger.info("%s: power limitation active -- %.3f -> %.3f m/s "
                            "(factor %.2f, limit %.1fkW)",
                            direction, speed_ms, limited_ms, factor_k, power_limit_kw)
                counters.increment("info.power.limit")
                speed_ms = limited_ms
            power_limit_factor[direction] = factor_k

        # Pressure-compensated flow (see catalog/seim_pumps.py's module
        # docstring): a positive-displacement pump delivers slightly less
        # flow per revolution as pressure rises (internal slip), which the
        # base speed_to_hz formula doesn't know about. Only applies once a
        # pump.model is actually selected (cfg.pump.model, via the UI's
        # "SEIM Pompa modeli" picker) -- otherwise correction stays 1.0 and
        # behaviour is identical to before this was added. Uses the
        # UNCORRECTED hz to estimate pump shaft rpm (motor.rpm scales
        # ~linearly with drive Hz) -- a one-shot approximation, not an
        # iterative solve, which is accurate enough given the correction
        # itself is only a few percent.
        hz_uncorrected = installation.speed_to_hz(speed_ms)
        pressure_correction = 1.0
        pump_code = cfg.pump.get("model")
        motor_rpm = cfg.motor.get("rpm")
        motor_hz = cfg.motor.get("frequency")
        if pump_code and motor_rpm and motor_hz:
            pump_rpm = motor_rpm * hz_uncorrected / motor_hz
            t_oil = thermometer.read()
            cst = (
                viscosity_cst(t_oil, cfg.oil["viscosity_a"], cfg.oil["viscosity_b"])
                if t_oil is not None
                else 50.0
            )
            pressure_correction = seim_pumps.pressure_correction_factor(
                pump_code, pump_rpm, pressure.read_bar(), cst=cst)
        hz = installation.speed_to_hz(speed_ms, pressure_correction)

        info = ride_info.setdefault(direction, {
            "start_torque": 0.0, "start_value": 0.0, "captured_start": False,
            "norm_torque": 0.0, "norm_pressure": 0.0,
            "max_hz": 0.0, "level_start_t": None, "level_value": 0.0,
        })
        info["max_hz"] = max(info["max_hz"], hz)
        if name == "low" and info["level_start_t"] is None:
            info["level_start_t"] = time.monotonic()
            info["level_value"] = hz

        # CONFIRMED message keys (Counter.cpp/Messages_.txt): counts each
        # ride once, by type -- "high" means it reached normal nominal-speed
        # travel, "re_levelling" means it was a re-levelling-only ride (see
        # the "0-1" transition, which calls speed:re_levelling twice --
        # counted_type guards against double-counting that single ride).
        if direction == "up" and not info.get("counted_type") and name in ("high", "re_levelling"):
            counters.increment("up.travel" if name == "high" else "up.relevel")
            info["counted_type"] = True

        # Loss/torque compensation is a SEPARATE channel from frequency --
        # see REVERSE_ENGINEERING_NOTES.md. pro-hydro writes this to its own
        # Yaskawa register (C4-01, confirmed address 0x0215), not as a
        # multiplier on the frequency reference.
        #
        # Gated on build-up tracking phase: confirmed from disassembling
        # Tracker::getLossCompensation that the real product only computes
        # this while its own Tracker.state is 2 or 3 ("raised"/"stabilized"
        # in our PressureTracker's terms) -- never during build-up itself
        # or while idle. executor.get_tracker_phase() mirrors that gate.
        phase = executor.get_tracker_phase(direction)
        if phase in ("raised", "stabilized"):
            temp = thermometer.read()
            if temp is not None:
                live_pressure = pressure.read_bar()
                loss_value = LossCompensator.from_config(cfg.loss, cfg.oil).compute(live_pressure, temp)
                # CONFIRMED fields (Travels-detail popup, Section 4.9): "Torque
                # compensation at start (%)" / "Start frequency (Hz)" are
                # captured once, the first time this ride leaves build-up;
                # "Stabilized pressure" keeps updating to the latest value, so
                # it reflects pressure once build-up has actually settled.
                if not info["captured_start"]:
                    info["start_torque"] = float(loss_value)
                    info["start_value"] = hz
                    info["captured_start"] = True
                info["norm_torque"] = float(loss_value)
                info["norm_pressure"] = live_pressure
                if cfg.loss.get("write_to_hardware", False):
                    if 0 <= loss_value <= 250:
                        try:
                            inverter.set_torque_compensation(loss_value)
                            logger.info("%s: torque compensation (phase=%s): wrote C4-01 = %d",
                                        direction, phase, loss_value)
                        except Exception:  # noqa: BLE001
                            counters.increment("err.comm.fail")
                            raise
                    else:
                        logger.warning("%s: computed C4-01 value %d outside 0-250, not written",
                                        direction, loss_value)
                else:
                    logger.debug("%s: torque compensation (phase=%s, computed, not written -- "
                                "loss.write_to_hardware is false): %d", direction, phase, loss_value)
            else:
                logger.warning("%s: no valid temperature reading, skipping loss computation", direction)
        # Ramp to "high" over curve.acc_time_s (or low_to_high_time_s when
        # already moving) and to "low" over curve.dec_time_s -- the UI's
        # Hız Eğrisi fields; other speed names ramp over curve.start_time_s
        # when speeding up, else jump directly. See control/curve.py.
        ramp_duration = curve_timing.ramp_duration_s(
            name, cfg.curve, from_hz=inverter.last_hz, to_hz=hz,
            from_speed=last_speed.get(direction))
        last_speed[direction] = name

        def _commit() -> None:
            try:
                run_guard.set_running(hz > 0)
                # Also for a direct jump (duration 0): it must replace any
                # ramp still in flight for this direction (_ramp_seq).
                _ramp_frequency(inverter, counters, direction, hz, ramp_duration,
                                 iteration_id, executor.get_iteration_id)
            except Exception:  # noqa: BLE001
                counters.increment("err.comm.fail")
                raise
            logger.info("%s: speed -> %s (%.3f m/s, %.2f Hz%s)", direction, name, speed_ms, hz,
                        f", ramping over {ramp_duration:.2f}s" if ramp_duration > 0 else "")

        iteration_id = executor.get_iteration_id(direction)

        # Distance-based slowdown (control/shaft.py): with a learned shaft
        # and the encoder running, keep high speed for hold_mm past the
        # slowdown point so the creep at low speed stays short. Replaces
        # the time-based tx delay below (the encoder sees the real speed).
        mark = slowdown_mark.get(direction)
        if name == "low" and encoder is not None and shaft is not None and mark is not None:
            v_now = encoder.speed_mps()
            hold = shaft.hold_mm(direction, v_now, speed_ms, ramp_duration)
            if hold is not None:
                shaft.note_hold(direction, hold)
                logger.info("%s: distance slowdown -- holding high speed for %.0f mm "
                            "(%.3f m/s measured)", direction, hold, v_now)
                wait_for_hold(lambda: encoder.distance_mm(mark), hold, v_now,
                              encoder.last_pulse_age_s,
                              lambda: executor.get_iteration_id(direction) == iteration_id,
                              _commit)
                return

        # CONFIRMED feature (Section 6.3.1): when this ride is running under
        # the power-limited (reduced) nominal speed, delay the start of
        # deceleration by tx seconds so the car still covers roughly the
        # expected deceleration distance -- see control/power_limit.py.
        tx = decel_compensation_s(power_limit_factor.get(direction, 1.0), ramp_duration) \
            if name == "low" else 0.0

        if tx > 0.01:
            logger.info("%s: deceleration time compensation -- delaying decel start by %.2fs",
                        direction, tx)

            def _delayed_commit() -> None:
                if executor.get_iteration_id(direction) != iteration_id:
                    return  # superseded by a newer transition while waiting
                _commit()

            t = threading.Timer(tx, _delayed_commit)
            t.daemon = True
            t.start()
        else:
            _commit()

    run_start_pressure: dict[str, float] = {}
    # CONFIRMED field semantics (official EV40-F User Manual, Travels-detail
    # popup, Section 4.9/page 27) -- see control/rides.py's module docstring.
    # Per-direction scratch state populated during a ride, consumed by
    # on_idle() when the ride ends and written into rides.csv.
    ride_info: dict[str, dict] = {}

    # Raw encoder count where B (high request) dropped in this ride.
    slowdown_mark: dict[str, int] = {}

    def on_start(direction: str) -> None:
        d = directions.get(direction)
        if run_guard.inhibited and d is not None and d.drives_pump:
            # "Pompa durdurma" input active: no pump ride may begin (the up
            # valve must not open on a stopped pump). Latched until released.
            d.fault("pump stop input active")
            return
        run_start_pressure[direction] = pressure.read_bar()
        slowdown_mark.pop(direction, None)
        if encoder is not None:
            encoder.set_sign(1 if direction == "up" else -1)
            if shaft is not None:
                shaft.start(direction, encoder.pulses)
        ride_info[direction] = {
            "start_torque": 0.0, "start_value": 0.0, "captured_start": False,
            "norm_torque": 0.0, "norm_pressure": 0.0,
            "max_hz": 0.0, "level_start_t": None, "level_value": 0.0,
        }

    def on_idle(direction: str, duration_s: float) -> None:
        end_pressure = pressure.read_bar()
        temperature = thermometer.read()
        start_pressure = run_start_pressure.get(direction, end_pressure)

        info = ride_info.pop(direction, {})
        tracker = executor.get_tracker(direction)
        build_peak = tracker.peak if tracker and tracker.peak is not None else 0.0
        drop_time = (tracker.stabilized_time - tracker.peak_time
                     if tracker and tracker.stabilized_time and tracker.peak_time else 0.0)
        level_time = (time.monotonic() - info["level_start_t"]
                      if info.get("level_start_t") is not None else 0.0)

        ride_log.record(
            direction, duration_s, start_pressure, end_pressure, temperature,
            start_torque=info.get("start_torque", 0.0), start_value=info.get("start_value", 0.0),
            build_pressure_bar=build_peak, drop_time_s=drop_time,
            norm_pressure_bar=info.get("norm_pressure") or None, norm_torque=info.get("norm_torque", 0.0),
            level_time_s=level_time, level_value=info.get("level_value", 0.0),
            max_value=info.get("max_hz", 0.0),
        )
        executor.note_idle(direction)
        power_limit_factor[direction] = 1.0
        if encoder is not None and shaft is not None:
            record = shaft.stop(direction, encoder.pulses, encoder.mm_per_pulse)
            if record is not None:
                at_stop = encoder.pulses

                def _overrun() -> None:
                    shaft.note_overrun(record, encoder.distance_mm(at_stop))

                t = threading.Timer(2.0, _overrun)
                t.daemon = True
                t.start()

        if direction == "up":
            if temperature is not None and temperature >= cfg.learn.get("min_temp_c", 15):
                # Sürekli adaptif öğrenme (Continuous Adaptation) için tüm "up" sürüşleri takip edilir.
                learn_tracker.record_run(start_pressure, end_pressure, temperature, duration_s)
            else:
                logger.info("up: learn run skipped, oil too cold (%.1f < %.1f)",
                            temperature or -999, cfg.learn.get("min_temp_c", 15))

    def start_levelling_recovery(direction: str) -> None:
        """CONFIRMED (Section 6.3.2, Figure 38): if the car stays at
        levelling speed longer than limits.max_levelling_time_s, frequency
        is increased by limits.frequency_increase_pct every 3s (a weak-pump
        recovery) until the stop switch is reached (i.e. until this ride's
        iteration_id is superseded by the soft-stop/idle transition).
        Disabled (no-op) unless both config values are set -- see
        controller.yaml's caveat on frequency_increase_pct not being a
        disassembly-confirmed default."""
        max_time_s = cfg.limits.get("max_levelling_time_s")
        pct = cfg.limits.get("frequency_increase_pct")
        if not max_time_s or not pct:
            return

        iteration_id = executor.get_iteration_id(direction)
        base_hz = installation.speed_to_hz(cfg.speeds.get("levelling", 0.0))
        if base_hz <= 0:
            return

        def _step(step: int) -> None:
            if executor.get_iteration_id(direction) != iteration_id:
                return  # ride ended (soft stop / fault) before recovery kicked in
            limit_hz = max_frequency_hz(cfg)
            target_hz = min(base_hz * (1.0 + pct / 100.0 * (step + 1)), limit_hz)
            last_step = step + 1 >= RECOVERY_MAX_STEPS or target_hz >= limit_hz
            logger.warning("%s: levelling recovery -- still levelling after %.1fs, "
                            "frequency increase step %d -> %.2f Hz",
                            direction, max_time_s + step * 3.0, step + 1, target_hz)
            _ramp_frequency(inverter, counters, direction, target_hz, 3.0,
                             iteration_id, executor.get_iteration_id)
            if last_step:
                logger.warning("%s: levelling recovery -- last step (%.2f Hz)", direction, target_hz)
                return
            t = threading.Timer(3.0, lambda: _step(step + 1))
            t.daemon = True
            t.start()

        timer = threading.Timer(max_time_s, lambda: _step(0))
        timer.daemon = True
        timer.start()

    def on_fault(direction: str, reason: str) -> None:
        """Latched fault (state_machine): stop the pump at once, no ramp."""
        counters.increment("err.input.fault")
        emergency_stop(inverter, run_guard, counters)

    executor = ActionExecutor(gpio.write, gpio.read, speed_change, cfg.speeds,
                               high_input_timeout_ms=cfg.gpio.get("high_input_timeout_ms", 2000),
                               pressure_read=pressure.read_bar, curve_cfg=cfg.curve,
                               on_recover=start_levelling_recovery, on_fault=on_fault)

    directions: dict[str, Direction] = {}
    for name, dcfg in cfg.directions.items():
        d = Direction(name, dcfg, executor, on_idle=on_idle, on_start=on_start)
        directions[name] = d
        executor.register_direction(d)
        gpio.watch(dcfg.inputs)
        for pin in d.outputs:              # valves off before anything else runs
            gpio.write(pin, False)
        d.sync_initial(gpio.read)          # inputs already high at boot (e.g. inspection)

    def on_input_changed(pin: int, value: bool) -> None:
        for d in directions.values():
            if d.wants(pin):
                if encoder is not None:
                    _note_slowdown(d, pin, value)
                d.changed(pin, value)

    def _note_slowdown(d: Direction, pin: int, value: bool) -> None:
        """B (bit 1) drops while A (bit 0) stays: the slowdown point. Noted
        BEFORE d.changed() schedules the "low" speed command that reads it."""
        bit = 1 << d.inputs.index(pin)
        new_state = (d.state | bit) if value else (d.state & ~bit)
        if d.state & 3 == 3 and new_state & 3 == 1:
            slowdown_mark[d.name] = encoder.pulses
            if shaft is not None:
                shaft.slowdown(d.name, encoder.pulses, encoder.speed_mps())

    if encoder is not None and shaft is not None:
        low_speed = cfg.speeds.get("low", 0.0)

        def _sample_creep() -> None:
            while True:
                for d in directions.values():
                    if d.state != 0:
                        shaft.sample(d.name, encoder.pulses, encoder.speed_mps(),
                                     cfg.speeds.get("low", low_speed))
                time.sleep(0.02)

        threading.Thread(target=_sample_creep, daemon=True, name="shaft-sampler").start()

    gpio.add_listener(on_input_changed)

    return gpio, directions, inverter, tracker, installation


def sensor_handlers(cfg, config_store, pressure, health_monitor):
    """Bind the three sensor endpoints to the same devices and configuration."""
    def sensors_ext_data() -> dict:
        settings = dict(getattr(cfg, "sensors_ext", {}) or {
            "j13_mode": "none", "j13_max_value": 200.0,
            "j18_mode": "encoder", "flow_pulses_per_liter": 100.0,
            "pwm_enabled": False, "pwm_freq_hz": 180,
            "can_enabled": False, "can_bitrate": 250000,
        })
        return {**settings, "pwm_enabled": False, "pwm_locked": True}

    def sensors_ext_set(data: dict) -> dict:
        if data.get("pwm_enabled", False) is not False:
            return {"ok": False, "error": "J22 kilitli. PWM güç katı yük altında doğrulanmadı."}
        j13_mode = str(data.get("j13_mode") or "none").strip().lower()
        j18_mode = str(data.get("j18_mode") or "encoder").strip().lower()
        if j13_mode not in ("none", "flow_4_20ma", "pressure2_4_20ma", "temp_4_20ma"):
            return {"ok": False, "error": "Geçersiz J13 modu."}
        if j18_mode not in ("encoder", "flow_pulse", "quadrature_flow"):
            return {"ok": False, "error": "Geçersiz J18 modu."}
        try:
            j13_max = float(data.get("j13_max_value", 200.0))
            ppl = float(data.get("flow_pulses_per_liter", 100.0))
            pwm_freq = int(data.get("pwm_freq_hz", 180))
            can_br = int(data.get("can_bitrate", 250000))
        except (TypeError, ValueError):
            return {"ok": False, "error": "Sayısal değer hatası."}
        payload = {
            "j13_mode": j13_mode,
            "j13_max_value": j13_max,
            "j18_mode": j18_mode,
            "flow_pulses_per_liter": ppl,
            "pwm_enabled": False,
            "pwm_freq_hz": max(50, min(1500, pwm_freq)),
            "can_enabled": bool(data.get("can_enabled", False)),
            "can_bitrate": can_br,
        }
        config_store.update_section("sensors_ext", payload)
        return {"ok": True, **payload}

    def sensors_ext_zero(_: dict) -> dict:
        try:
            p_bar = pressure.reference_bar()
        except OSError:
            p_bar = None
        if p_bar is None:
            return {"ok": False, "error": "Basınç ölçümü geçersiz. Sapma referansı değiştirilmedi."}
        offset = health_monitor.calibrate_zero(p_bar)
        return {"ok": True, "zero_offset_bar": round(offset, 2)}

    return sensors_ext_data, sensors_ext_set, sensors_ext_zero


def main() -> None:
    parser = argparse.ArgumentParser(description="ev40-controller")
    default_config = Path(__file__).resolve().parent.parent.parent / "config" / "controller.yaml"
    default_data = Path(__file__).resolve().parent.parent.parent / "data"
    parser.add_argument("--config", default=str(default_config))
    parser.add_argument("--data-dir", default=str(default_data))
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    log_format = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"
    log_level = logging.DEBUG if args.verbose else logging.INFO
    # Own rotating file, independent of systemd/journald retention -- pro-hydro
    # relies on syslog+logrotate (confirmed via its openlog/syslog imports) for
    # the same "never fills the SD card" guarantee; this is our equivalent,
    # self-contained rather than depending on an external syslog daemon.
    file_handler = logging.handlers.RotatingFileHandler(
        data_dir / "app.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    file_handler.setFormatter(logging.Formatter(log_format))
    logging.basicConfig(level=log_level, format=log_format, handlers=[
        logging.StreamHandler(), file_handler,
    ])

    cfg = Config.load(args.config)
    counters = Counters(Path(args.data_dir) / "counters.json")
    pressure = make_pressure_sensor(
        cfg.sensors.pressure,
        on_overflow=lambda: counters.increment("warn.press.inv"),
        on_invalid=lambda: counters.increment("err.press.inv"),
    )
    # CONFIRMED gap ("W1t.cpp"/TemperatureInhibitListener -- see
    # io/thermometer.py): suppresses temperature reads while a configured
    # GPIO input is active. `gpio` doesn't exist until build() runs (it's
    # constructed inside build(), not here), so this closure reads it via
    # a holder populated right after build() returns -- temp_inhibit itself
    # is only ever CALLED later, from the main loop, by which point it's set.
    gpio_holder: dict[str, object] = {}
    inhibit_pin = cfg.sensors.temperature.get("inhibit_pin")

    def temp_inhibit() -> bool:
        gpio_obj = gpio_holder.get("gpio")
        if inhibit_pin is None or gpio_obj is None:
            return False
        return bool(gpio_obj.read(inhibit_pin))  # type: ignore[attr-defined]

    thermometer = make_thermometer(
        cfg.sensors.temperature,
        on_read_error=lambda: counters.increment("warn.temp.read"),
        on_max_errors_exceeded=lambda: counters.increment("err.temp.inv"),
        inhibit=temp_inhibit if inhibit_pin is not None else None,
    )
    ride_log = RideLog(Path(args.data_dir) / "rides.csv")
    learn_tracker = LearnTracker(cfg.learn.get("min_runs", 3))

    # Shaft encoder (new board J18 / GPIO7). Off unless encoder.enabled.
    encoder, _encoder_input = make_encoder(cfg.encoder)
    shaft = ShaftLearner(cfg.encoder, Path(args.data_dir) / "shaft.json")
    exports: dict = {}
    gpio, directions, inverter, tracker, installation = build(
        cfg, ride_log, counters, learn_tracker, pressure, thermometer,
        encoder=encoder, shaft=shaft, exports=exports)
    run_guard = exports["run_guard"]
    gpio_holder["gpio"] = gpio
    jog_ctrl = ManualJogController(
        gpio=gpio,
        inverter=inverter,
        run_guard=run_guard,
        up_pins=directions["up"].outputs,
        down_pins=directions["down"].outputs,
    )

    def apply_valve_config(valves_cfg: dict | None) -> dict:
        vcfg = dict(valves_cfg or {})
        profile = str(vcfg.get("profile") or "gmv_blain_bucher").strip().lower()
        k1_mode = str(vcfg.get("k1_mode") or "up_valve").strip().lower()
        if k1_mode not in ("up_valve", "a3_safety", "disabled"):
            k1_mode = "up_valve"
        if k1_mode == "up_valve":
            up_pins, down_pins = [19], [18, 12]
        elif k1_mode == "a3_safety":
            up_pins, down_pins = [19], [19, 18, 12]
        else:
            up_pins, down_pins = [], [18, 12]
        directions["up"].outputs = up_pins
        directions["down"].outputs = down_pins
        jog_ctrl.set_pins(up_pins, down_pins)
        return {"profile": profile, "k1_mode": k1_mode, "up_pins": up_pins, "down_pins": down_pins}

    apply_valve_config(getattr(cfg, "valves", None))

    # Web UI charts: drive measurements polled in the background (never
    # inside /status) and one high-rate trace per ride.
    def active_direction() -> str | None:
        for name in ("up", "down"):
            if directions[name].state != 0:
                return name
        return None

    def reapply_drive_defaults() -> bool:
        """Drive answered again after being unreachable (powered up after
        the Pi, or power-cycled): the startup defaults only live in its RAM
        (ENTER 0x0910), so write them again -- never during a ride."""
        if not cfg.inverter.apply_defaults_on_start:
            return True
        if not car_idle():
            return False  # retried on the next poll once the car is idle
        # Re-checked before every register: a ride starting mid-sequence
        # aborts it (RuntimeError -> retried later), no partial ENTER.
        inverter.apply_defaults(abort=lambda: not car_idle())
        logger.info("drive reachable again: startup defaults re-applied")
        return True

    def car_idle() -> bool:
        """No direction signal, no frequency commanded, and the drive's own
        output at ~0 Hz -- the direction state drops to 0 as soon as the
        inputs do, while the stop ramp may still be running (code review)."""
        if active_direction() is not None or inverter.last_hz > 0.01:
            return False
        measured = drive_monitor.latest()["output_hz"]
        return measured is None or measured < 0.5

    drive_monitor = DriveMonitor(inverter, is_fast=lambda: active_direction() is not None,
                                 on_reconnect=reapply_drive_defaults)

    def trace_sample() -> dict:
        measured = drive_monitor.latest()
        return {"pressure_bar": pressure.read_bar(), "reference_hz": inverter.last_hz,
                "output_hz": measured["output_hz"], "current_a": measured["current_a"]}

    ride_tracer = RideTracer(trace_sample, active_direction, Path(args.data_dir) / "traces")

    # CONFIRMED real failure mode this session: once modbus/yaskawa.py's
    # write-verification (read back and compare, see its docstring) was
    # added, a disconnected/unreachable drive at startup now correctly
    # raises instead of silently "succeeding" -- but apply_defaults/
    # apply_motor_parameters previously had nothing catching that, so the
    # whole service (GPIO, web UI, sensors, everything) crashed and
    # systemd just restart-looped forever, with no way to even reach the
    # status page to see what was wrong. Catch here so a drive that isn't
    # connected yet (e.g. mid-commissioning) still leaves the rest of the
    # controller usable; the real error is still logged loudly.
    if cfg.inverter.apply_defaults_on_start:
        try:
            inverter.apply_defaults()
        except Exception as e:  # noqa: BLE001
            logger.error("drive defaults NOT applied (drive unreachable?) -- "
                         "continuing without them, will retry when it answers: %s", e)
            drive_monitor.mark_unreachable()
    if cfg.inverter.apply_motor_params_on_start:
        try:
            inverter.apply_motor_parameters(cfg.motor)
        except Exception as e:  # noqa: BLE001
            logger.error("motor parameters NOT applied (drive unreachable?) -- "
                         "continuing without them: %s", e)

    # Allowed range of every UI-editable number: generic table + whatever the
    # installed drive restricts further (motor current vs. drive rating ...).
    active_limits = param_limits.merge(inverter.param_limits())

    def validate_update(name: str, values: dict, current: dict) -> None:
        param_limits.validate(name, values, active_limits, current)
        if name == "io":
            io_functions.validate(values, cfg.limits)
        if name == "inverter":
            merged = {**current, **values}
            if "driver" in values:
                values["driver"] = str(values["driver"]).strip().lower()
                merged["driver"] = values["driver"]
                if merged["driver"] not in SUPPORTED_DRIVERS:
                    raise ValueError(f"Bu yazılımda '{merged['driver']}' adaptörü yok")
            drive_catalog.validate_selection(merged.get("driver"), merged.get("model"))

    config_store = ConfigStore(
        args.config, installation, cfg.speeds,
        sections={"motor": cfg.motor, "curve": cfg.curve, "limits": cfg.limits,
                  "loss": cfg.loss, "mode": cfg.mode, "learn": cfg.learn,
                  # Drive selection (Sürücü tab). Saved to controller.yaml;
                  # the running adapter only changes after a restart
                  # (POST /data/system/restart) -- see drive_selection().
                  "inverter": {"driver": str(cfg.inverter.driver).lower(),
                               "model": cfg.inverter.model,
                               "slave_id": cfg.inverter.slave_id,
                               "frequency_scaling_hz": cfg.inverter.frequency_scaling_hz},
                  # SEIM pump model -- informational only, see catalog/seim_pumps.py.
                  "pump": cfg.pump,
                  # Shaft encoder + distance slowdown (encoder.enabled/pin/
                  # pulses_per_rev/pulley_diameter_mm need a restart).
                  "encoder": cfg.encoder,
                  # Programmable inputs/outputs (Giriş / Çıkış page).
                  "io": cfg.io},
        validator=validate_update,
    )

    def on_continuous_suggestion(sugg: dict) -> None:
        # Manuel "Öğrenme Modu" (1) dışında sürekli öğrenme aktifse güncellemeyi kaydet.
        if cfg.mode.get("value") != 1 and cfg.learn.get("continuous", True):
            config_store.update_section("curve", {
                "min_raise_bar": sugg["min_raise_bar"],
                "min_drop_bar": sugg["min_drop_bar"],
            })
            logger.info("Continuous learning: auto-applied new curve parameters.")

    learn_tracker.on_suggestion = on_continuous_suggestion

    signal_mgr = SignalManager(gpio.write, cfg.signal.get("ok_pin", 6),
                                cfg.signal.get("error_pin", 5), cfg.signal.get("interval_ms", 200))
    # Alarm contacts are now driven by the programmable outputs (k4/k5 default
    # to alarm1/alarm2, the old fixed behaviour); the monitor only decides.
    alarm_monitor = AlarmMonitor(gpio.write, None, None)
    health_monitor = HydraulicHealthMonitor()
    u17 = Y19Monitor(cfg.system.get("y19_u17") is True and cfg.gpio["backend"] == "rpi")

    # Programmable inputs/outputs. The TCA9555 expander (new board, J15/J16)
    # is shared with the terminal drive adapter when that one is in use.
    expander = getattr(inverter, "_io", None)
    reserved: dict[str, str] = {}
    if expander is not None:
        s = inverter.s  # TerminalSettings
        names = {"run_output": ("do", "sürücü çalıştırma (RUN)"), "reset_output": ("do", "sürücü arıza reset"),
                 "fault_input": ("di", "sürücü arıza kontağı"), "ready_input": ("di", "sürücü hazır kontağı")}
        for attr, (prefix, label) in names.items():
            bit = getattr(s, attr, None)
            if bit is not None:
                reserved[f"{prefix}{bit + 1}"] = label
    else:
        # Always try: the page must offer G2-G4 / Ç4-Ç7 on the new board even
        # before any of them has a function. On the old board (no TCA9555)
        # this fails once and those channels are shown as not present.
        try:
            expander = Tca9555(open_bus("mock" if cfg.modbus.backend == "mock" else "smbus"))
        except Exception as e:  # noqa: BLE001
            logger.info("G/Ç genişletici (TCA9555) yok veya cevap vermiyor -- G2-G4, Ç4-Ç7 devre dışı: %s", e)
            expander = None
    for key, value in io_functions.defaults(cfg.limits).items():
        cfg.io.setdefault(key, value)

    buzzer: BuzzerController | None = None
    if expander is not None:
        buzzer = BuzzerController(lambda bit, on: expander.set_output(bit, on))
    try:
        oled_bus = open_bus("mock" if cfg.modbus.backend == "mock" else "smbus")
        oled: OledDisplay | None = OledDisplay(oled_bus)
    except Exception:  # noqa: BLE001
        oled = None

    def drive_reset() -> None:
        if not car_idle():
            logger.warning("sürücü arıza reset: kabin hareket halinde, yapılmadı")
            return
        if not hasattr(inverter, "reset_fault"):
            logger.warning("sürücü arıza reset: bu sürücü adaptöründe desteklenmiyor")
            return
        try:
            inverter.reset_fault()
            logger.info("sürücü arıza reset gönderildi")
        except Exception as e:  # noqa: BLE001
            logger.error("sürücü arıza reset başarısız: %s", e)

    def drive_fault() -> bool:
        if not drive_monitor.reachable:
            return True
        try:
            return bool(getattr(inverter, "fault_active", lambda: False)())
        except Exception:  # noqa: BLE001
            return True

    def pump_stop(active: bool) -> None:
        """Programmable "Pompa durdurma" input (thermal, oil thermostat): RUN
        is inhibited and an active pump ride is faulted (valve off, ramp
        cancelled, latched until the lift controller releases the request)."""
        try:
            run_guard.set_inhibit(active)
        except Exception:  # noqa: BLE001
            counters.increment("err.comm.fail")
        if active:
            for d in directions.values():
                if d.drives_pump and d.state != 0 and not d.faulted:
                    d.fault("pump stop input")

    io_engine = io_functions.IoFunctions(
        cfg.io, cfg.limits, gpio.read, gpio.write, expander,
        state={
            "alarm1": lambda: alarm_monitor.levels[1],
            "alarm2": lambda: alarm_monitor.levels[2],
            "moving": lambda: active_direction() is not None,
            "up": lambda: directions["up"].state != 0,
            "down": lambda: directions["down"].state != 0,
            "pump": lambda: inverter.last_hz > 0.01,
            "drive_fault": drive_fault,
            "error": counters.has_errors,
            "ready": lambda: not (counters.has_errors() or drive_fault() or io_engine.pump_stop_active),
        },
        on_pump_stop=pump_stop,
        on_drive_reset=drive_reset,
        on_ext_alarm=lambda: counters.increment("warn.ext.alarm"),
        reserved=reserved,
    )

    def io_status() -> dict:
        return {**io_engine.snapshot(), "car_idle": car_idle()}

    def io_test(data: dict) -> dict:
        if not car_idle():
            return {"ok": False, "error": "Kabin hareket halinde: çıkış testi yalnız kabin dururken yapılır."}
        try:
            io_engine.test_output(str(data.get("channel", "")))
        except ValueError as e:
            return {"ok": False, "error": str(e)}
        return {"ok": True}

    current_blink_code = 0

    def status() -> dict:
        snap = counters.snapshot()
        return {
            "directions": {name: d.state for name, d in directions.items()},
            "pressure_bar": pressure.read_bar(),
            "temperature_c": thermometer.read(),
            # CONFIRMED field from the official EV40-F Status menu ("Reference
            # frequency (Hz)") -- the last frequency actually commanded to the
            # drive; 0 when idle.
            "reference_frequency_hz": inverter.last_hz,
            # Measured by the drive (cached, see DriveMonitor): output_hz,
            # current_a, age_s -- all None while the drive isn't answering.
            "drive": drive_monitor.latest(),
            "counters": snap["counters"],
            "last_cleared": snap["last_cleared"],
            "encoder": encoder.snapshot() if encoder is not None else None,
            "io": io_engine.snapshot()["channels"],
            "pump_stop_active": io_engine.pump_stop_active,
            "hydraulic_warnings": health_monitor.warnings,
            "u17": u17.snapshot(),
            "error_blink_code": current_blink_code,
            "jog": jog_ctrl.snapshot(),
        }

    def shaft_data() -> dict:
        return {"encoder_active": encoder is not None,
                "encoder": encoder.snapshot() if encoder is not None else None,
                **shaft.snapshot()}

    def shaft_reset(_: dict) -> dict:
        shaft.reset()
        return {"ok": True}

    def mock_input(pin: int, value: bool) -> None:
        backend = gpio._backend  # type: ignore[attr-defined]
        if isinstance(backend, MockGpioBackend):
            backend.set_input(pin, value)
        else:
            logger.warning("mock_input called but gpio backend is not mock")

    def rides_data() -> dict:
        return {"rides": [r.__dict__ for r in ride_log.read_all()]}

    def rides_clear(_: dict) -> None:
        ride_log.clear()

    def counters_clear(_: dict) -> None:
        counters.clear()

    def modes_data() -> dict:
        snap = learn_tracker.snapshot(
            valid_learn=(thermometer.read() or -999) >= cfg.learn.get("min_temp_c", 15),
            min_temp_c=cfg.learn.get("min_temp_c", 15),
        )
        snap["value"] = cfg.mode.get("value", 0)
        return snap

    def modes_set(data: dict) -> dict:
        new_value = int(data.get("value", cfg.mode.get("value", 0)))
        old_value = cfg.mode.get("value", 0)
        if new_value == 1 and old_value != 1:
            learn_tracker.reset()
        config_store.update_section("mode", {"value": new_value})
        return {"ok": True}

    def modes_apply_suggestion(_: dict) -> dict:
        if not learn_tracker.suggestion:
            return {"ok": False, "error": "no suggestion available yet"}
        config_store.update_section("curve", {
            "min_raise_bar": learn_tracker.suggestion["min_raise_bar"],
            "min_drop_bar": learn_tracker.suggestion["min_drop_bar"],
        })
        return {"ok": True, "applied": learn_tracker.suggestion}

    def motor_apply(_: dict) -> dict:
        try:
            inverter.apply_motor_parameters(cfg.motor)
            return {"ok": True}
        except Exception as e:  # noqa: BLE001
            counters.increment("err.comm.fail")
            return {"ok": False, "error": str(e)}

    def motor_autotune_prep(_: dict) -> dict:
        try:
            inverter.apply_autotuning_data(cfg.motor)
            return {"ok": True}
        except Exception as e:  # noqa: BLE001
            counters.increment("err.comm.fail")
            return {"ok": False, "error": str(e)}

    def params_read(data: dict) -> dict:
        """Backs the Advanced Parameters page -- raw Yaskawa register read,
        by symbolic label ("C4-01") or numeric address ("0x215"). Mirrors
        the stock product's own Advanced Parameters menu (see
        control/yaskawa_params.py)."""
        try:
            address = inverter.resolve_param(data.get("label"), data.get("address"))
            value = inverter.read_register(address)
            return {"ok": True, "address": f"0x{address:04x}", "value": value}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": str(e)}

    def params_write(data: dict) -> dict:
        try:
            address = inverter.resolve_param(data.get("label"), data.get("address"))
            value = int(data["value"])
            inverter.write_parameter(address, value)  # verify + ENTER + save
            logger.warning("advanced params: manual write %s (0x%04x) <- %d",
                            data.get("label") or data.get("address"), address, value)
            return {"ok": True, "address": f"0x{address:04x}"}
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "error": str(e)}

    def valves_data() -> dict:
        return apply_valve_config(getattr(cfg, "valves", None))

    VALVE_PROFILES = {
        "ev40", "gmv_blain_bucher", "blain_ev40", "blain_ev4",
        "blain_sev", "gmv_3010_vvvf", "bucher_lrv", "bucher_ivalve",
        "moris_algi", "custom",
    }

    def valves_set(data: dict) -> dict:
        profile = str(data.get("profile") or "custom").strip().lower()
        k1_mode = str(data.get("k1_mode") or "up_valve").strip().lower()
        if profile not in VALVE_PROFILES:
            return {"ok": False, "error": "Geçersiz valf profili."}
        if k1_mode not in ("up_valve", "a3_safety", "disabled"):
            return {"ok": False, "error": "Geçersiz K1 modu."}
        config_store.update_section("valves", {"profile": profile, "k1_mode": k1_mode})
        applied = apply_valve_config({"profile": profile, "k1_mode": k1_mode})
        return {"ok": True, **applied}

    sensors_ext_data, sensors_ext_set, sensors_ext_zero = sensor_handlers(
        cfg, config_store, pressure, health_monitor
    )

    def logs_data() -> dict:
        log_path = Path(args.data_dir) / "app.log"
        try:
            lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            lines = []
        return {"lines": lines[-300:]}

    def logs_full() -> dict:
        """Whole app.log (<= 2 MB) and the WiFi watcher's log, for the
        "Logları indir" button."""
        data_dir = Path(args.data_dir)
        return {"app": wifi.tail(data_dir / "app.log", 100_000),
                "wifi": wifi.tail(data_dir / wifi.LOG_FILE, 100_000)}

    def _nmcli(*argv: str) -> str:
        try:
            return subprocess.run(["nmcli", *argv], capture_output=True, text=True,
                                  timeout=5).stdout
        except (OSError, subprocess.SubprocessError):
            return ""

    def wifi_data() -> dict:
        """Current WiFi link, visible networks (last scan, no rescan: read
        only) and the state of the last connect request from the UI."""
        dev = dict(line.split(":", 1) for line in _nmcli(
            "-t", "-f", "GENERAL.CONNECTION,IP4.ADDRESS", "device", "show", "wlan0").splitlines()
            if ":" in line)
        connection = dev.get("GENERAL.CONNECTION", "")
        ssid = _nmcli("-g", "802-11-wireless.ssid", "connection", "show", connection).strip() \
            if connection else ""
        networks = sorted(wifi.parse_scan(_nmcli("-t", "-f", "SSID,SECURITY,SIGNAL",
                                                  "device", "wifi", "list")),
                          key=lambda n: -n[2])
        return {
            "connection": connection, "ssid": ssid,
            "ip": dev.get("IP4.ADDRESS[1]", "").split("/")[0],
            "hotspot": connection == "ev40-ap",
            "networks": [{"ssid": n, "security": sec or "açık", "signal": lvl}
                         for n, sec, lvl in networks],
            "request": wifi.read_status(args.data_dir),
            "log": wifi.tail(Path(args.data_dir) / wifi.LOG_FILE, 40),
        }

    def wifi_connect(data: dict) -> dict:
        try:
            request_id = wifi.write_request(args.data_dir, data.get("ssid"),
                                            data.get("password") or "")
        except ValueError as e:
            return {"ok": False, "error": str(e)}
        logger.warning("web UI: WiFi connect requested to %r", data.get("ssid"))
        return {"ok": True, "id": request_id}

    def system_data() -> dict:
        up_s = int(time.time() - START_TIME)
        days, rem = divmod(up_s, 86400)
        hours, rem = divmod(rem, 3600)
        minutes = rem // 60
        return {
            **cfg.system,
            "up_time": f"{days} {hours:02d}:{minutes:02d}",
        }

    def catalog_motors() -> dict:
        return {"motors": sb_motors.MOTORS}

    def catalog_pumps() -> dict:
        return {"pumps": seim_pumps.PUMPS}

    def traces_data() -> dict:
        return {"traces": ride_tracer.list_traces()}

    def trace_get(data: dict) -> dict:
        trace = ride_tracer.load_trace(data.get("id"))
        return {"ok": True, "trace": trace} if trace else {"ok": False, "error": "trace not found"}

    # What is running now vs. what is saved for the next start.
    active_selection = {"driver": inverter.brand, "model": inverter.model,
                        "slave_id": cfg.inverter.slave_id,
                        "frequency_scaling_hz": cfg.inverter.frequency_scaling_hz}

    def drive_selection() -> dict:
        saved = config_store.get_section("inverter")
        restart_needed = any(saved.get(k) != v for k, v in active_selection.items()
                             if not (k == "frequency_scaling_hz" and not drive_catalog.CATALOG.get(
                                 active_selection["driver"], {}).get("frequency_scale_note")))
        return {"catalog": drive_catalog.CATALOG, "supported": list(SUPPORTED_DRIVERS),
                "active": active_selection, "saved": saved, "restart_needed": restart_needed}

    restart_requested = threading.Event()

    def system_restart(_: dict) -> dict:
        """Exit with a non-zero code; systemd (Restart=on-failure) starts
        the controller again with the saved settings. Refused mid-ride."""
        if not car_idle():
            return {"ok": False, "error": "Asansör hareket halindeyken yeniden başlatılamaz."}
        logger.warning("restart requested from the web UI")
        restart_requested.set()
        return {"ok": True}

    def jog_command(data: dict) -> dict:
        panel_active = active_direction() is not None
        return jog_ctrl.command(
            direction=str(data.get("direction", "stop")),
            hz=data.get("hz"),
            panel_active=panel_active,
        )

    # POSTs that may run while the car moves (read-only or log/counter
    # housekeeping). Everything else -- settings, drive parameters, motor
    # data, mode changes -- waits until the car stands still.
    moving_ok = {"/mock/input", "/data/params/read", "/data/traces/get",
                 "/data/rides/clear", "/data/status/clear", "/data/jog"}

    def write_guard(path: str) -> str | None:
        if path in moving_ok or car_idle():
            return None
        return "Asansör hareket halindeyken ayar ve sürücü yazılamaz; kabin durunca tekrar deneyin."

    start_server(
        cfg.api.host, cfg.api.port, status, mock_input,
        config_store.snapshot, config_store.update,
        config_store.get_section, config_store.update_section,
        extra_routes={
            "GET": {
                "/data/rides": rides_data,
                "/data/system": system_data,
                "/data/modes": modes_data,
                "/data/logs": logs_data,
                "/data/logs_full": logs_full,
                "/data/wifi": wifi_data,
                "/data/catalog/motors": catalog_motors,
                "/data/catalog/pumps": catalog_pumps,
                "/data/traces": traces_data,
                "/data/param_limits": lambda: param_limits.to_json(active_limits),
                "/data/drive_selection": drive_selection,
                "/data/shaft": shaft_data,
                "/data/io_status": io_status,
                "/data/valves": valves_data,
                "/data/sensors_ext": sensors_ext_data,
            },
            "POST": {
                "/data/rides/clear": rides_clear,
                "/data/status/clear": counters_clear,
                "/data/modes/set": modes_set,
                "/data/modes/apply_suggestion": modes_apply_suggestion,
                "/data/motor/apply": motor_apply,
                "/data/motor/autotune_prep": motor_autotune_prep,
                "/data/params/read": params_read,
                "/data/params/write": params_write,
                "/data/traces/get": trace_get,
                "/data/system/restart": system_restart,
                "/data/shaft/reset": shaft_reset,
                "/data/io/test": io_test,
                "/data/wifi/connect": wifi_connect,
                "/data/jog": jog_command,
                "/data/valves/set": valves_set,
                "/data/sensors_ext/set": sensors_ext_set,
                "/data/sensors_ext/zero": sensors_ext_zero,
            },
        },
        write_guard=write_guard,
        diagnostics_provider=lambda: build_diagnostics_zip(
            status, config_store.snapshot, rides_data, counters.snapshot, Path(args.config)
        ),
        service_pin=str(getattr(cfg.api, "service_pin", "") or ""),
    )
    gpio.start()
    signal_mgr.start()
    drive_monitor.start()
    ride_tracer.start()

    datalogger = DataLogger(
        Path(args.data_dir) / "datalog.csv",
        cfg.sensors.pressure.get("datalog_interval_s", 15),
        status,
    )
    datalogger.start()
    # Event-driven logging too, matching pro-hydro's DataLogger::changed()
    # (confirmed via disassembly) -- on top of the periodic timer above.
    gpio.add_listener(lambda pin, value: datalogger.request_log())

    logger.info("ev40-controller started (gpio backend=%s, modbus backend=%s)",
                cfg.gpio["backend"], cfg.modbus.backend)

    stop = False

    def handle_sigint(signum, frame):
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, handle_sigint)
    signal.signal(signal.SIGTERM, handle_sigint)

    u17.start()
    notify("READY=1")
    loop_errors = 0
    last_oled_s = 0.0
    try:
        while not stop and not restart_requested.is_set():
            try:
                now_m = time.monotonic()
                up_active = directions["up"].state != 0
                down_active = directions["down"].state != 0
                p_bar = pressure.read_bar()
                t_c = thermometer.read()
                alarm_monitor.check(cfg.limits, p_bar, t_c)
                frame = u17.snapshot()
                hw_list = health_monitor.update(
                    now_m, up_active, down_active, inverter.last_hz, p_bar,
                    out_hz=drive_monitor.latest().get("output_hz"),
                    board_temp_c=read_cpu_temp_c(),
                    supply_24v=frame.get("supply_v"),
                    u17_fault=frame["state"] in ("error", "stale"),
                )
                cnt_map = {c["id"]: c["count"] for c in counters.snapshot()["counters"]}
                has_comm = (not drive_monitor.reachable) or bool(cnt_map.get("err.comm.fail", 0))
                has_drv = bool(drive_fault())
                has_sys = any(getattr(d, "fault_latched", False) for d in directions.values()) or bool(io_engine.pump_stop_active)
                if not (has_comm or has_drv or has_sys) and counters.has_errors():
                    other_errs = [
                        k for k, v in cnt_map.items()
                        if v and k.startswith("err.") and k not in ("err.comm.fail", "err.pressure.sensor", "err.temp.sensor")
                    ]
                    has_sys = bool(other_errs)
                current_blink_code = resolve_fault_blink_code(
                    temp_c=t_c,
                    pressure_bar=p_bar,
                    hw_warnings=hw_list,
                    has_drive_fault=has_drv,
                    has_comm_fault=has_comm,
                    has_system_fault=has_sys,
                )
                signal_mgr.set_error_code(current_blink_code)
                signal_mgr.set_busy(up_active or down_active)
                if buzzer is not None:
                    try:
                        buzzer.beep_fault(bool(hw_list) or counters.has_errors())
                    except Exception:  # noqa: BLE001
                        pass
                if oled is not None and now_m - last_oled_s >= 1.0:
                    last_oled_s = now_m
                    dir_lbl = "YUKARI" if up_active else ("ASAGI" if down_active else "DUR")
                    warn_lbl = hw_list[0]["code"] if hw_list else ""
                    oled.render_status(inverter.last_hz, p_bar, t_c, dir_lbl, warn_lbl)
                io_engine.tick()
                jog_ctrl.tick(now=now_m, panel_active=(up_active or down_active))
                if expander is not None:
                    try:
                        tel_on = not expander.read_input(11)   # U13 P1.3: SW_CFG-2 (TEL)
                        Path("/run/ev40-wifi-tel").write_text("1" if tel_on else "0", encoding="utf-8")
                    except OSError:
                        pass
                loop_errors = 0
            except Exception:  # noqa: BLE001
                # One failed sensor/bus read must not kill the controller
                # (valves would keep their last state). Logged and counted;
                # the loop -- and the watchdog ping -- keep running.
                loop_errors += 1
                if loop_errors <= 3 or loop_errors % 100 == 0:
                    logger.exception("main loop error (%d in a row)", loop_errors)
                if loop_errors == 1:
                    counters.increment("err.comm.fail")
            notify("WATCHDOG=1")
            time.sleep(0.2)
    finally:
        # Safe state on every exit path: valves off, RUN off, 0 Hz.
        notify("STOPPING=1")
        jog_ctrl.stop()
        for d in directions.values():
            d.iteration_id += 1            # cancel running sequences and ramps
            for pin in d.outputs:
                try:
                    gpio.write(pin, False)
                except Exception:  # noqa: BLE001
                    logger.exception("output %d could not be switched off", pin)
        emergency_stop(inverter, run_guard, counters)
        for part in (u17, datalogger, signal_mgr, drive_monitor, ride_tracer, gpio):
            try:
                part.stop()
            except Exception:  # noqa: BLE001
                logger.exception("stop failed: %s", type(part).__name__)
        logger.info("stopped")
    if restart_requested.is_set():
        # Non-zero on purpose: the systemd unit has Restart=on-failure.
        sys.exit(RESTART_EXIT_CODE)


if __name__ == "__main__":
    main()
