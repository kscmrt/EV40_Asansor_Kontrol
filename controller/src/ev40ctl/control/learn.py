"""Learning mode (own equivalent of LearnTracker.cpp).

While mode.value == 1 ("learning"), each completed "up" ride is recorded
(start pressure, end pressure, temperature). A suggestion for
curve.min_raise_bar / curve.min_drop_bar (the thresholds track_buildup
uses) is recomputed from the observed pressure rise after EVERY run --
CONFIRMED real-time behaviour (official EV40-F User Manual Section 4.8
"Learning mode": the live Operation Mode screen shows updating "Loss
factor / Pressures / Torque comp. / Temp." values while learning runs
happen, not just a single result at the end). mode.learned only flips
true once `min_runs` rides are in (matching the manual's "Learning
completed" checkbox), but `suggestion` itself now refines after each run
rather than staying empty until the threshold is hit -- previously we
only computed it once, exactly at min_runs, which is what
REVERSE_ENGINEERING_NOTES.md flagged as "less real-time than the real
device". Still our own (much simpler) statistics: just the mean and
spread of observed pressure rise, not a full loss/torque model -- the
real device's live numbers (loss factor, torque comp. %) come from its
LossEstimator/getLossCompensation machinery, which control/compensation.py
already approximates separately for actual ride control; not duplicated
here.
"""
from __future__ import annotations

import logging
import statistics

logger = logging.getLogger("ev40ctl.learn")


class LearnTracker:
    def __init__(self, min_runs: int = 3, max_runs: int = 50) -> None:
        self.min_runs = min_runs
        self.max_runs = max_runs
        self.runs: list[dict] = []
        self.learned = False
        self.suggestion: dict | None = None
        self.on_suggestion = None

    def reset(self) -> None:
        self.runs = []
        self.learned = False
        self.suggestion = None
        logger.info("learn: reset")

    def record_run(self, start_pressure: float, end_pressure: float, temperature: float | None,
                    duration_s: float) -> None:
        rise = end_pressure - start_pressure
        run = {
            "speedCompensation": 0.0,  # not modeled yet (would need loss.vpower/slip_factor work)
            "speedDeviation": 0.0,
            "startPressure": start_pressure,
            "topPressure": max(start_pressure, end_pressure),
            "endPressure": end_pressure,
            "temperature": temperature,
            "duration_s": duration_s,
        }
        self.runs.append(run)
        
        # Keep sliding window for continuous learning
        if len(self.runs) > self.max_runs:
            self.runs = self.runs[-self.max_runs:]

        logger.info("learn run at temperature: %s, pressure rise: %.2f bar (run %d)",
                    temperature, rise, len(self.runs))

        # Recompute after every run (see module docstring) -- previously
        # this only ran once len(runs) reached min_runs.
        self._compute_suggestion()
        if len(self.runs) >= self.min_runs:
            self.learned = True
            logger.info("learn: completed (%d/%d runs)", len(self.runs), self.min_runs)

    def _compute_suggestion(self) -> None:
        rises = [r["topPressure"] - r["startPressure"] for r in self.runs]
        drops = [r["topPressure"] - r["endPressure"] for r in self.runs]

        min_raise = max(0.1, round(statistics.mean(rises) * 0.5, 2))
        min_drop = max(0.05, round(statistics.mean(drops) * 0.5, 2)) if any(drops) else 0.1

        self.suggestion = {
            "min_raise_bar": min_raise,
            "min_drop_bar": min_drop,
            "sample_count": len(self.runs),
            "mean_rise_bar": round(statistics.mean(rises), 3),
            "stdev_rise_bar": round(statistics.pstdev(rises), 3) if len(rises) > 1 else 0.0,
        }
        logger.info("learn suggestion updated: min_raise=%.2f min_drop=%.2f (from %d runs)",
                    min_raise, min_drop, len(self.runs))
        
        if self.on_suggestion:
            self.on_suggestion(self.suggestion)

    def snapshot(self, valid_learn: bool, min_temp_c: float) -> dict:
        return {
            "value": None,  # filled in by caller from cfg.mode
            "validLearn": valid_learn,
            "minTemp": min_temp_c,
            "learned": self.learned,
            "learn": self.runs,
            "suggestion": self.suggestion,
        }
