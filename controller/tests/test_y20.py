"""Electrical design regression checks. No connection to a live controller."""
from pathlib import Path
import runpy

import pytest


HW = Path(__file__).resolve().parents[1] / "hardware"
Y20 = HW / "ev40_y20"
parts = runpy.run_path(str(Y20 / "netlist.py"))["PARTS"]
simulate = runpy.run_path(str(Y20 / "load_model.py"))["simulate"]


def test_card_and_pwm_feeds_are_separate():
    for name, expected in {
        "V_PWM_RAW": {"J25", "F6", "F7"},
        "V_PWM1": {"J22", "F6", "D_TV1", "D_PWM1", "R_LPWM1"},
        "V_PWM2": {"J22", "F7", "D_TV2", "D_PWM2", "R_LPWM2"},
        "PWM_OE_N": {"J26", "R_OE", "U14"},
        "V12_GATE": {"J26", "U18", "C27", "C28"},
    }.items():
        assert {ref for ref, (_, _, pins) in parts.items() if name in pins.values()} == expected
    assert parts["J25"][2][2] == parts["J10"][2][2] == "GND"


def test_legacy_signals_preserved():
    old = runpy.run_path(str(HW / "ev40_kart" / "netlist.py"))["PARTS"]
    changed = {ref for ref in old if old[ref][2] != parts[ref][2]}
    expected = {"U14", "F6", "J22"}
    for prefix in ("R_PG", "R_PDM", "U_IS", "D_PWM", "R_LPWM"):
        expected.update({prefix + "1", prefix + "2"})
    assert changed == expected
    assert parts["U17"][2][7] == "V24_MON"
    assert parts["R_VMH"][2][1] == "V24"


@pytest.mark.parametrize("hz", [50, 180, 1500])
def test_periodic_energy_balance(hz):
    for d in (0., .01, .25, .5, .75, 1.):
        result = simulate(24, 9.6, .04, hz, d)
        losses = sum(result[k] for k in ("coil_w", "shunt_w", "diode_w", "fet_conduction_w"))
        assert result["two_channel_supply_w"] == pytest.approx(2 * losses)
        assert result["valley_a"] <= result["peak_a"] + 1e-9
        assert result["mean_shunt_a"] <= result["mean_coil_a"] + 1e-9


def test_unpowered_continuous_and_freewheeling():
    assert simulate(24, 9.6, .04, 50, 0)["peak_a"] == 0
    assert simulate(24, 9.6, .04, 50, .01)["valley_a"] == 0
    assert simulate(24, 9.6, .04, 180, 1)["mean_coil_a"] == pytest.approx(24/9.675)
    partial = simulate(24, 9.6, .04, 180, .5)
    assert partial["mean_shunt_a"] < .6 * partial["mean_coil_a"]


def test_invalid_model_inputs():
    for bad in [0, -1, float("inf"), float("nan")]:
        with pytest.raises(ValueError):
            simulate(24, bad, .04, 180, .5)
    with pytest.raises(ValueError):
        simulate(24, 9.6, .04, 180, 1.1)
