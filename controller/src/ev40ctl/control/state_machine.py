"""Generic transition-table state machine.

Each direction (up/down/...) watches a fixed list of GPIO input pins. The
set of currently-active pins forms a bitmask "state" (bit i == pins[i] is
high). Every time state changes, we look up the action list to run for this
transition:

  1. try the exact transition key "<old>-<new>" (e.g. "3-1")
  2. fall back to the plain "<new>" key (state-only rule)
  3. if neither exists, log and do nothing further

This mirrors a common "table-driven FSM" shape used in lift/elevator
controllers generally; the specific action vocabulary and config syntax
here are our own (see config/controller.yaml), not copied from any other
implementation.

Sequence execution is async by design, confirmed to match pro-hydro's own
TransitionProcessor::next() (see REVERSE_ENGINEERING_NOTES.md): every step
-- including zero-delay ones -- is scheduled via a timer callback, never
run inline on whatever thread triggered the transition. A new transition
simply bumps `iteration_id`; any in-flight timer callback for an older
iteration checks the id and silently no-ops instead of continuing, exactly
like the real `if (iterationId != this->iterationCount) return;` guard.
This means the GPIO polling thread is never blocked by a `wait:` step or a
`track_buildup` poll, so a safety-relevant input change (e.g. inspection
engaging) is picked up immediately instead of queuing behind whatever
sequence is currently running.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Callable

from ev40ctl.config import DirectionConfig
from ev40ctl.control import curve as curve_timing
from ev40ctl.control.tracker import PressureTracker

logger = logging.getLogger("ev40ctl.state_machine")

ActionHandler = Callable[[str, list[str]], None]

POLL_INTERVAL_S = 0.02  # granularity for the async wait:high / track_buildup pollers


class Direction:
    """Runs the transition table for a single direction (up/down/...)."""

    def __init__(self, name: str, cfg: DirectionConfig, executor: "ActionExecutor",
                 on_idle: Callable[[str, float], None] | None = None,
                 on_start: Callable[[str], None] | None = None) -> None:
        self.name = name
        self.inputs = cfg.inputs
        self.outputs = cfg.outputs
        self.transitions = cfg.transitions
        self._executor = executor
        self._on_idle = on_idle
        self._on_start = on_start
        self.state = 0
        self.iteration_id = 0
        # True once this ride has commanded a real speed (anything but
        # speed:initial) and until it stops. Selects "<old>-<new>+moving"
        # transitions, e.g. up "1-3+moving": the high request arrives while
        # the car already moves at low/re-levelling speed -> ramp straight
        # to high. When both requests arrive together from standstill the
        # state passes through 1 for a few ms without moving, and the
        # normal "3" start (0 Hz + pressure build-up) must still run
        # (site test 2026-12-11).
        self.moving = False
        self._active_since: float | None = None
        # Directions whose table commands pump speeds (up) must never leave
        # an active state without stopping the drive -- see _ensure_stop().
        self.drives_pump = any(a.startswith("speed:") or a == "soft_stop"
                               for acts in self.transitions.values() for a in acts)
        # Latched fault: set by the "fault" action (invalid input combination,
        # up+down requested together, or a motion request already active at
        # start-up). While latched, input changes run no table actions -- the
        # outputs stay off and the pump stays stopped -- until every input of
        # this direction is released (state 0); that release only switches the
        # outputs off, it does not replay the table's "0" sequence.
        self.faulted = False

    def motion_bits(self) -> int:
        """Low/high request bits (inputs[0], inputs[1]); the inspection input
        (inputs[2]) is a mode bit, not a motion request."""
        return self.state & 0b11

    def sync_initial(self, read: Callable[[int], bool]) -> None:
        """Load the inputs' current levels at start-up WITHOUT running any
        transition. Otherwise an input already high at boot (e.g. inspection)
        is unknown to the table and the first press is treated as a normal
        ride. A motion request already active at boot latches a fault: no
        movement until the lift controller releases it."""
        state = 0
        for bit, pin in enumerate(self.inputs):
            if read(pin):
                state |= 1 << bit
        self.state = state
        if self.motion_bits():
            self.faulted = True
            logger.error("%s: motion request active at start-up (state %d) -- "
                         "blocked until all inputs are released", self.name, state)
        elif state:
            logger.info("%s: start-up input state %d", self.name, state)

    def wants(self, pin: int) -> bool:
        return pin in self.inputs

    def changed(self, pin: int, value: bool) -> bool:
        """Called from the GPIO polling thread. Must never block -- it only
        updates state and *schedules* the action sequence; the sequence
        itself runs via timer callbacks, off this thread."""
        if pin not in self.inputs:
            return False

        bit = self.inputs.index(pin)
        old_state = self.state
        new_state = (self.state | (1 << bit)) if value else (self.state & ~(1 << bit))

        if new_state == old_state:
            return False

        logger.info("%s: input %d changed to %s (state %d -> %d)",
                    self.name, pin, value, old_state, new_state)
        self.state = new_state

        if old_state == 0 and new_state != 0:
            self._active_since = time.monotonic()
            if self._on_start:
                self._on_start(self.name)
        elif new_state == 0 and old_state != 0 and self._active_since is not None:
            duration = time.monotonic() - self._active_since
            self._active_since = None
            if self._on_idle:
                self._on_idle(self.name, duration)

        if new_state == 0:
            self.moving = False

        if self.faulted:
            self.iteration_id += 1
            if new_state == 0:
                self.faulted = False
                logger.info("%s: inputs released -- fault latch cleared", self.name)
                self._executor.start_sequence(self, self.iteration_id, self.all_off_actions())
            else:
                logger.warning("%s: fault latched -- ignoring state %d", self.name, new_state)
            return True

        if self.motion_bits() and self._executor.conflicting(self):
            logger.error("%s: requested while another direction is moving -- fault", self.name)
            self._executor.fault_all("up/down requested together")
            return True

        actions = None
        if self.moving:
            key = f"{old_state}-{new_state}+moving"
            actions = self.transitions.get(key)
        if actions is None:
            key = f"{old_state}-{new_state}"
            actions = self.transitions.get(key)
        if actions is None:
            key = str(new_state)
            actions = self.transitions.get(key)

        actions = self._ensure_stop(old_state, new_state, actions)
        if actions is None:
            logger.warning("%s: no transition found for %s-%s, halting", self.name, old_state, new_state)
            return False

        self.iteration_id += 1
        self._executor.start_sequence(self, self.iteration_id, actions)
        return True

    def fault(self, reason: str) -> None:
        """Latch a fault from outside the table (e.g. the pump-stop input)."""
        self._executor.fault(self, reason)

    def all_off_actions(self) -> list[str]:
        return [f"output:{pin}:off" for pin in self.outputs]

    def _ensure_stop(self, old_state: int, new_state: int,
                     actions: list[str] | None) -> list[str] | None:
        """Safety net over the transition table (found 2026-11-24 in mock
        testing): the table only stops the pump on the orderly "1-0" path
        (B drops, then A). Both request inputs dropping in the same poll
        ("3" -> "0", e.g. the lift controller's safety chain opening), a
        fault ("7"), inspection-only ("4") or an unlisted state like "2"
        would close the valve but leave the drive in RUN at full speed.

        Rule: in a pump-driving direction, a transition OUT of an active
        state whose actions command neither a speed nor a soft stop gets a
        soft stop first. Transitions from idle (old_state 0) are untouched.
        """
        if not self.drives_pump or old_state == 0:
            return actions
        if actions and "fault" in actions:
            return actions               # fault() stops the pump itself, at once
        if actions and any(a.startswith("speed:") or a == "soft_stop" for a in actions):
            return actions
        logger.warning("%s: %d -> %d has no speed/stop action -- stopping the pump first",
                       self.name, old_state, new_state)
        return ["soft_stop", *(actions or [])]


class ActionExecutor:
    """Dispatches the string actions used in controller.yaml transition
    lists onto GPIO outputs / speed changes / control hooks -- entirely
    via scheduled timer callbacks, never a blocking loop. See the module
    docstring for why."""

    def __init__(self, gpio_write: Callable[[int, bool], None],
                 gpio_read: Callable[[int], bool],
                 speed_change: Callable[[str, str], None],
                 speeds: dict[str, float],
                 high_input_timeout_ms: int = 2000,
                 pressure_read: Callable[[], float] | None = None,
                 curve_cfg: dict | None = None,
                 on_recover: Callable[[str], None] | None = None,
                 on_fault: Callable[[str, str], None] | None = None) -> None:
        self._gpio_write = gpio_write
        # on_fault(direction, reason): stop the pump at once (no ramp) and
        # count the error -- wired in main.py.
        self._on_fault = on_fault
        self._gpio_read = gpio_read
        self._speed_change = speed_change
        self._speeds = speeds
        self._high_timeout_s = high_input_timeout_ms / 1000.0
        self._directions: dict[str, Direction] = {}
        self._pressure_read = pressure_read
        self._curve_cfg = curve_cfg or {}
        # CONFIRMED (official EV40-F User Manual Section 6.3.2, "Levelling
        # speed control"): the "recover" action in controller.yaml's "3-1"
        # transition is where the real product's levelling-recovery timer
        # starts -- see main.py's start_levelling_recovery for the actual
        # frequency-increase logic; this class only dispatches the hook.
        self._on_recover = on_recover
        # Per-direction build-up tracking state, confirmed to mirror
        # pro-hydro's own Tracker.state gating (see REVERSE_ENGINEERING_NOTES.md
        # "Tracker.cpp" entry): getLossCompensation only acts while state is
        # "raised" or "stabilized" (their 2/3), never during "building" (1)
        # or "idle" (0/4). Exposed via get_tracker_phase() so main.py's loss
        # compensation can gate on it the same way.
        self._tracker_phase: dict[str, str] = {}
        # Last PressureTracker instance used for this direction's build-up --
        # exposed so main.py can read its .peak/.peak_time/.stabilized_time
        # for rides.csv's build_pressure_bar/drop_time_s (see control/rides.py).
        self._tracker_obj: dict[str, PressureTracker] = {}

    def register_direction(self, direction: Direction) -> None:
        self._directions[direction.name] = direction
        self._tracker_phase[direction.name] = "idle"

    def conflicting(self, direction: Direction) -> bool:
        """True if another direction already has a motion request active."""
        return any(d is not direction and d.motion_bits()
                   for d in self._directions.values())

    def fault(self, direction: Direction, reason: str) -> None:
        """Latch a fault on one direction: cancel its sequence, switch all its
        outputs off now (on this thread, not via a timer) and stop the pump."""
        direction.iteration_id += 1          # cancels any running sequence / ramp
        direction.faulted = True
        direction.moving = False
        for pin in direction.outputs:
            try:
                self._gpio_write(pin, False)
            except Exception:  # noqa: BLE001
                logger.exception("%s: output %d could not be switched off", direction.name, pin)
        self._tracker_phase[direction.name] = "idle"
        logger.error("%s: FAULT (%s) -- outputs off, pump stopped", direction.name, reason)
        if self._on_fault is not None:
            self._on_fault(direction.name, reason)

    def fault_all(self, reason: str) -> None:
        for d in self._directions.values():
            self.fault(d, reason)

    def get_tracker_phase(self, direction_name: str) -> str:
        return self._tracker_phase.get(direction_name, "idle")

    def get_tracker(self, direction_name: str) -> PressureTracker | None:
        return self._tracker_obj.get(direction_name)

    def get_iteration_id(self, direction_name: str) -> int:
        """Current iteration id for a direction -- lets an async ramp (see
        main.py's speed_change) check it's still the live transition before
        sending each step, the same cancellation check used everywhere else
        in this module."""
        d = self._directions.get(direction_name)
        return d.iteration_id if d else -1

    def note_idle(self, direction_name: str) -> None:
        """Call when a direction returns to state 0 (ride ended) to reset
        its build-up tracking phase back to idle."""
        self._tracker_phase[direction_name] = "idle"

    # ---- sequence scheduling (the async "next()" equivalent) ----

    def start_sequence(self, direction: Direction, iteration_id: int, actions: list[str]) -> None:
        self._run(direction, iteration_id, actions, 0)

    def _schedule(self, delay_s: float, callback: Callable[[], None]) -> None:
        timer = threading.Timer(delay_s, callback)
        timer.daemon = True
        timer.start()

    def _run(self, direction: Direction, iteration_id: int, actions: list[str], index: int) -> None:
        if iteration_id != direction.iteration_id:
            return  # a newer transition superseded this sequence -- abandon silently

        if index >= len(actions):
            logger.info("%s: end of sequence %d", direction.name, index)
            return

        action = actions[index]
        logger.debug("%s: executing action %s (step %d)", direction.name, action, index)

        if action.isdigit():
            ms = int(action)
            logger.info("%s: waiting for %dms", direction.name, ms)
            self._schedule(ms / 1000.0, lambda: self._run(direction, iteration_id, actions, index + 1))
            return

        if action == "+":
            rest = actions[index + 1:]
            self._run(direction, iteration_id, rest, 0)  # immediate restart with the remainder -- the loop construct
            return

        if action.startswith("wait:") and action != "wait:high":
            # Numeric wait spelled as "wait:500" rather than bare "500" --
            # same async handling as the digit-token case above.
            ms = int(action.split(":")[1])
            logger.info("%s: waiting for %dms", direction.name, ms)
            self._schedule(ms / 1000.0, lambda: self._run(direction, iteration_id, actions, index + 1))
            return

        if action == "wait:high":
            self._poll_high_input(direction, iteration_id, actions, index, deadline=time.monotonic() + self._high_timeout_s)
            return

        if action == "track_buildup":
            self._start_track_buildup(direction, iteration_id, actions, index)
            return

        # Instant actions (output/speed/soft_stop/recover/fault): dispatch
        # now, then -- matching the real product -- still go through a
        # (zero-delay) timer for the next step rather than recursing inline.
        if action.startswith("speed:"):
            direction.moving = action != "speed:initial"
        elif action == "soft_stop":
            direction.moving = False
        if action == "fault":
            self.fault(direction, "invalid input combination")
            return                       # latched: nothing after a fault runs
        self._dispatch_instant(direction.name, action)
        self._schedule(0.0, lambda: self._run(direction, iteration_id, actions, index + 1))

    def _dispatch_instant(self, direction: str, action: str) -> None:
        if action.startswith("output:"):
            _, pin, state = action.split(":")
            self._gpio_write(int(pin), state == "on")
        elif action.startswith("speed:"):
            _, name = action.split(":")
            self._speed_change(direction, name)
        elif action == "soft_stop":
            logger.info("%s: soft stop", direction)
            self._speed_change(direction, "soft_stop")
        elif action == "recover":
            logger.info("%s: recovery", direction)
            if self._on_recover:
                self._on_recover(direction)
        else:
            logger.warning("unknown action: %s", action)

    # ---- async "wait:high" -- polls via short-interval timers, never blocks a thread ----

    def _poll_high_input(self, direction: Direction, iteration_id: int, actions: list[str],
                          index: int, deadline: float) -> None:
        if iteration_id != direction.iteration_id:
            return

        if len(direction.inputs) < 2:
            logger.warning("%s: wait:high requested but no 'high' input configured", direction.name)
            self._run(direction, iteration_id, actions, index + 1)
            return

        high_pin = direction.inputs[1]
        if self._gpio_read(high_pin):
            # CONFIRMED semantics (official EV40-F User Manual, Section 6.1.2):
            # "wait:high" exists specifically to tell apart a genuine
            # re-levelling-only ride (A alone, B never follows) from a normal
            # ride where A simply arrived a few ms before B. If B shows up
            # before the timeout, this is a NORMAL ride -- the actions that
            # follow wait:high in this transition's own list (output:.../
            # speed:re_levelling) must NOT run; the separate transition
            # triggered by B's own input change (already fired, or about to
            # fire within this same GPIO poll tick -- see GpioManager._run's
            # single-pass-over-all-watched-pins loop) handles the real ride.
            # Previously this branch fell through to the same actions as the
            # timeout case, so a normal ride would briefly get commanded to
            # re-levelling speed before the real acceleration ramp overrode
            # it moments later -- confirmed via mock-mode testing (A and B
            # ~8ms apart still produced a spurious "speed -> re_levelling"
            # log line before "speed -> high").
            logger.info("%s: high input arrived during wait:high -- normal ride, "
                        "skipping the re-levelling-only actions that follow", direction.name)
            return

        if time.monotonic() >= deadline:
            logger.warning("%s: timed out waiting for high input (pin %d) -- "
                            "proceeding as re-levelling", direction.name, high_pin)
            self._run(direction, iteration_id, actions, index + 1)
            return

        self._schedule(POLL_INTERVAL_S,
                        lambda: self._poll_high_input(direction, iteration_id, actions, index, deadline))

    # ---- async "track_buildup" -- same polling pattern, driving a PressureTracker ----

    def _start_track_buildup(self, direction: Direction, iteration_id: int, actions: list[str], index: int) -> None:
        if not self._curve_cfg.get("align_buildup") or self._pressure_read is None:
            self._run(direction, iteration_id, actions, index + 1)
            return

        tracker = PressureTracker(
            min_raise_bar=self._curve_cfg.get("min_raise_bar", 0.5),
            min_drop_bar=self._curve_cfg.get("min_drop_bar", 0.1),
            stabilize_s=self._curve_cfg.get("stabilize_s", 0.2),
        )
        tracker.reset(self._pressure_read())
        self._tracker_phase[direction.name] = "building"
        self._tracker_obj[direction.name] = tracker
        deadline = time.monotonic() + curve_timing.buildup_timeout_s(self._curve_cfg)
        self._poll_track_buildup(direction, iteration_id, actions, index, tracker, deadline)

    def _poll_track_buildup(self, direction: Direction, iteration_id: int, actions: list[str],
                             index: int, tracker: PressureTracker, deadline: float) -> None:
        if iteration_id != direction.iteration_id:
            return

        state = tracker.update(self._pressure_read())
        self._tracker_phase[direction.name] = state
        if state == "stabilized":
            logger.info("%s: build-up pressure stabilized early, proceeding", direction.name)
            self._run(direction, iteration_id, actions, index + 1)
            return

        if time.monotonic() >= deadline:
            logger.info("%s: build-up timed out, proceeding anyway", direction.name)
            self._run(direction, iteration_id, actions, index + 1)
            return

        self._schedule(POLL_INTERVAL_S,
                        lambda: self._poll_track_buildup(direction, iteration_id, actions, index, tracker, deadline))
