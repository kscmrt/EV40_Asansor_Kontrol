"""SEIM PA/PAVE screw pump catalog data (submerged hydraulic-lift pumps).

Transcribed from the user's "Pompa Katalogu.pdf" (SEIM S.r.l., Cusago,
Italy -- "SEIM Screw Pumps" / "Submersible Elevator Screw Pumps" catalogue)
using pdfplumber table extraction. Per the catalogue's own description,
these PA/PAVE 3-screw pumps are specifically designed for submerged
hydraulic-lift service and meet "low noise, efficiency and low pulsation"
requirements for that application -- see REVERSE_ENGINEERING_NOTES.md
"SB/SEIM catalog cross-check" for how this bears on the project's smooth/
quiet-ride tuning discussion.

Scope: the FULL multi-pressure performance curve is stored here (every
10-80 bar row the catalogue prints per model, both listed drive speeds
[2750/3350 rpm] and both listed oil viscosities [25/50 cSt]) -- extended
from an earlier 10-bar-only version once the project started actually
using the pressure dependence (see "pressure-compensated flow" below)
rather than just showing a reference number in the UI. PA055/060/072 also
list a 4th rpm ("#4D"/"#4C" suffix codes already capture that as separate
rows).

Average noise level from the catalogue (not per-model, catalogue-wide):
PA series 58-68 dB(A) at 2900 rpm; PAVE series 56 dB(A) at 2900 rpm.
Required direction of rotation: clockwise, viewed from the motor-coupling
flange side -- this must match the SB motor's own clockwise wiring (see
sb_motors.py's module docstring / the project's connection diagram notes).

Fields:
  code      SEIM part number, e.g. "PA025#6A"
  series    "PA", "PAP" or "PAVE" (housing/mounting family)
  curve     list of per-pressure rows, sorted by bar ascending. Each row:
              bar                               catalogue test pressure
              lpm_<cst>cst_<rpm>rpm             delivery flow, L/min
              kw_<cst>cst_<rpm>rpm               absorbed power, kW
            for cst in (25, 50) and rpm in (2750, 3350), as printed.

Pressure-compensated flow (why this module exists beyond identification):
a positive-displacement screw pump's real delivery is slightly LESS than
its theoretical (rpm x displacement) flow, by an amount that grows with
pressure (internal slip/leakage) -- the catalogue's own tables show this:
e.g. PA055#4D at 2750rpm/50cSt drops from 389.7 L/dk at 10 bar to 364.6
L/dk at 70 bar, about 6.5%. control/hydraulics.py's speed_to_hz formula
otherwise assumes flow scales purely linearly with drive frequency,
independent of pressure -- flow_at()/pressure_correction_factor() below
let main.py correct for this using the live-measured system pressure,
instead of silently absorbing the error into installation.conversion_factor
(which can only correct for the AVERAGE pressure the site happens to run
at, not for how flow need changes between an empty and a loaded cabin).
"""
from __future__ import annotations

PUMPS: list[dict] = [
    {"code": 'PA025#6A', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 23.8, "kw_25cst_2750rpm": 0.6, "lpm_25cst_3350rpm": 29.6, "kw_25cst_3350rpm": 0.8, "lpm_50cst_2750rpm": 24.6, "kw_50cst_2750rpm": 0.7, "lpm_50cst_3350rpm": 30.3, "kw_50cst_3350rpm": 0.9},
        {"bar": 20.0, "lpm_25cst_2750rpm": 22.8, "kw_25cst_2750rpm": 1.1, "lpm_25cst_3350rpm": 28.6, "kw_25cst_3350rpm": 1.4, "lpm_50cst_2750rpm": 23.8, "kw_50cst_2750rpm": 1.2, "lpm_50cst_3350rpm": 29.6, "kw_50cst_3350rpm": 1.5},
        {"bar": 30.0, "lpm_25cst_2750rpm": 21.9, "kw_25cst_2750rpm": 1.5, "lpm_25cst_3350rpm": 27.7, "kw_25cst_3350rpm": 1.9, "lpm_50cst_2750rpm": 23.2, "kw_50cst_2750rpm": 1.6, "lpm_50cst_3350rpm": 29.0, "kw_50cst_3350rpm": 2.0},
        {"bar": 40.0, "lpm_25cst_2750rpm": 21.1, "kw_25cst_2750rpm": 2.0, "lpm_25cst_3350rpm": 26.8, "kw_25cst_3350rpm": 2.5, "lpm_50cst_2750rpm": 22.6, "kw_50cst_2750rpm": 2.1, "lpm_50cst_3350rpm": 28.3, "kw_50cst_3350rpm": 2.6},
        {"bar": 50.0, "lpm_25cst_2750rpm": 20.2, "kw_25cst_2750rpm": 2.4, "lpm_25cst_3350rpm": 25.9, "kw_25cst_3350rpm": 3.0, "lpm_50cst_2750rpm": 22.0, "kw_50cst_2750rpm": 2.5, "lpm_50cst_3350rpm": 27.7, "kw_50cst_3350rpm": 3.1},
        {"bar": 60.0, "lpm_25cst_2750rpm": 19.3, "kw_25cst_2750rpm": 2.9, "lpm_25cst_3350rpm": 25.0, "kw_25cst_3350rpm": 3.6, "lpm_50cst_2750rpm": 21.4, "kw_50cst_2750rpm": 3.0, "lpm_50cst_3350rpm": 27.1, "kw_50cst_3350rpm": 3.7},
        {"bar": 70.0, "lpm_25cst_2750rpm": 18.4, "kw_25cst_2750rpm": 3.3, "lpm_25cst_3350rpm": 24.2, "kw_25cst_3350rpm": 4.1, "lpm_50cst_2750rpm": 20.7, "kw_50cst_2750rpm": 3.4, "lpm_50cst_3350rpm": 26.5, "kw_50cst_3350rpm": 4.2},
    ]},
    {"code": 'PA025#6B', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 29.5, "kw_25cst_2750rpm": 0.8, "lpm_25cst_3350rpm": 36.6, "kw_25cst_3350rpm": 1.0, "lpm_50cst_2750rpm": 30.4, "kw_50cst_2750rpm": 0.9, "lpm_50cst_3350rpm": 37.5, "kw_50cst_3350rpm": 1.1},
        {"bar": 20.0, "lpm_25cst_2750rpm": 28.3, "kw_25cst_2750rpm": 1.4, "lpm_25cst_3350rpm": 35.4, "kw_25cst_3350rpm": 1.7, "lpm_50cst_2750rpm": 29.5, "kw_50cst_2750rpm": 1.4, "lpm_50cst_3350rpm": 36.6, "kw_50cst_3350rpm": 1.8},
        {"bar": 30.0, "lpm_25cst_2750rpm": 27.2, "kw_25cst_2750rpm": 1.9, "lpm_25cst_3350rpm": 34.3, "kw_25cst_3350rpm": 2.4, "lpm_50cst_2750rpm": 28.8, "kw_50cst_2750rpm": 2.0, "lpm_50cst_3350rpm": 35.9, "kw_50cst_3350rpm": 2.5},
        {"bar": 40.0, "lpm_25cst_2750rpm": 26.1, "kw_25cst_2750rpm": 2.5, "lpm_25cst_3350rpm": 33.2, "kw_25cst_3350rpm": 3.0, "lpm_50cst_2750rpm": 28.0, "kw_50cst_2750rpm": 2.6, "lpm_50cst_3350rpm": 35.1, "kw_50cst_3350rpm": 3.2},
        {"bar": 50.0, "lpm_25cst_2750rpm": 25.1, "kw_25cst_2750rpm": 3.0, "lpm_25cst_3350rpm": 32.2, "kw_25cst_3350rpm": 3.7, "lpm_50cst_2750rpm": 27.2, "kw_50cst_2750rpm": 3.1, "lpm_50cst_3350rpm": 34.3, "kw_50cst_3350rpm": 3.8},
        {"bar": 60.0, "lpm_25cst_2750rpm": 24.0, "kw_25cst_2750rpm": 3.6, "lpm_25cst_3350rpm": 31.1, "kw_25cst_3350rpm": 4.4, "lpm_50cst_2750rpm": 26.5, "kw_50cst_2750rpm": 3.7, "lpm_50cst_3350rpm": 33.6, "kw_50cst_3350rpm": 4.5},
        {"bar": 70.0, "lpm_25cst_2750rpm": 22.9, "kw_25cst_2750rpm": 4.1, "lpm_25cst_3350rpm": 30.0, "kw_25cst_3350rpm": 5.1, "lpm_50cst_2750rpm": 25.7, "kw_50cst_2750rpm": 4.2, "lpm_50cst_3350rpm": 32.8, "kw_50cst_3350rpm": 5.2},
    ]},
    {"code": 'PA025#6C', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 35.2, "kw_25cst_2750rpm": 0.9, "lpm_25cst_3350rpm": 43.6, "kw_25cst_3350rpm": 1.2, "lpm_50cst_2750rpm": 36.2, "kw_50cst_2750rpm": 1.0, "lpm_50cst_3350rpm": 44.7, "kw_50cst_3350rpm": 1.3},
        {"bar": 20.0, "lpm_25cst_2750rpm": 33.7, "kw_25cst_2750rpm": 1.6, "lpm_25cst_3350rpm": 42.2, "kw_25cst_3350rpm": 2.0, "lpm_50cst_2750rpm": 35.2, "kw_50cst_2750rpm": 1.7, "lpm_50cst_3350rpm": 43.6, "kw_50cst_3350rpm": 2.1},
        {"bar": 30.0, "lpm_25cst_2750rpm": 32.4, "kw_25cst_2750rpm": 2.3, "lpm_25cst_3350rpm": 40.9, "kw_25cst_3350rpm": 2.8, "lpm_50cst_2750rpm": 34.3, "kw_50cst_2750rpm": 2.4, "lpm_50cst_3350rpm": 42.7, "kw_50cst_3350rpm": 3.0},
        {"bar": 40.0, "lpm_25cst_2750rpm": 31.2, "kw_25cst_2750rpm": 2.9, "lpm_25cst_3350rpm": 39.6, "kw_25cst_3350rpm": 3.6, "lpm_50cst_2750rpm": 33.4, "kw_50cst_2750rpm": 3.0, "lpm_50cst_3350rpm": 41.9, "kw_50cst_3350rpm": 3.8},
        {"bar": 50.0, "lpm_25cst_2750rpm": 29.9, "kw_25cst_2750rpm": 3.6, "lpm_25cst_3350rpm": 38.4, "kw_25cst_3350rpm": 4.4, "lpm_50cst_2750rpm": 32.5, "kw_50cst_2750rpm": 3.7, "lpm_50cst_3350rpm": 41.0, "kw_50cst_3350rpm": 4.6},
        {"bar": 60.0, "lpm_25cst_2750rpm": 28.7, "kw_25cst_2750rpm": 4.3, "lpm_25cst_3350rpm": 37.1, "kw_25cst_3350rpm": 5.2, "lpm_50cst_2750rpm": 31.6, "kw_50cst_2750rpm": 4.4, "lpm_50cst_3350rpm": 40.1, "kw_50cst_3350rpm": 5.4},
        {"bar": 70.0, "lpm_25cst_2750rpm": 27.4, "kw_25cst_2750rpm": 4.9, "lpm_25cst_3350rpm": 35.9, "kw_25cst_3350rpm": 6.0, "lpm_50cst_2750rpm": 30.7, "kw_50cst_2750rpm": 5.0, "lpm_50cst_3350rpm": 39.2, "kw_50cst_3350rpm": 6.2},
    ]},
    {"code": 'PA029#6A', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 39.9, "kw_25cst_2750rpm": 1.0, "lpm_25cst_3350rpm": 49.5, "kw_25cst_3350rpm": 1.3, "lpm_50cst_2750rpm": 41.1, "kw_50cst_2750rpm": 1.1, "lpm_50cst_3350rpm": 50.6, "kw_50cst_3350rpm": 1.4},
        {"bar": 20.0, "lpm_25cst_2750rpm": 38.3, "kw_25cst_2750rpm": 1.8, "lpm_25cst_3350rpm": 47.9, "kw_25cst_3350rpm": 2.2, "lpm_50cst_2750rpm": 39.9, "kw_50cst_2750rpm": 1.9, "lpm_50cst_3350rpm": 49.5, "kw_50cst_3350rpm": 2.4},
        {"bar": 30.0, "lpm_25cst_2750rpm": 37.0, "kw_25cst_2750rpm": 2.5, "lpm_25cst_3350rpm": 46.5, "kw_25cst_3350rpm": 3.1, "lpm_50cst_2750rpm": 39.0, "kw_50cst_2750rpm": 2.7, "lpm_50cst_3350rpm": 48.5, "kw_50cst_3350rpm": 3.3},
        {"bar": 40.0, "lpm_25cst_2750rpm": 35.6, "kw_25cst_2750rpm": 3.3, "lpm_25cst_3350rpm": 45.2, "kw_25cst_3350rpm": 4.0, "lpm_50cst_2750rpm": 38.0, "kw_50cst_2750rpm": 3.4, "lpm_50cst_3350rpm": 47.6, "kw_50cst_3350rpm": 4.2},
        {"bar": 50.0, "lpm_25cst_2750rpm": 34.2, "kw_25cst_2750rpm": 4.0, "lpm_25cst_3350rpm": 43.8, "kw_25cst_3350rpm": 5.0, "lpm_50cst_2750rpm": 37.0, "kw_50cst_2750rpm": 4.2, "lpm_50cst_3350rpm": 46.6, "kw_50cst_3350rpm": 5.1},
        {"bar": 60.0, "lpm_25cst_2750rpm": 32.9, "kw_25cst_2750rpm": 4.8, "lpm_25cst_3350rpm": 42.4, "kw_25cst_3350rpm": 5.9, "lpm_50cst_2750rpm": 36.1, "kw_50cst_2750rpm": 4.9, "lpm_50cst_3350rpm": 45.6, "kw_50cst_3350rpm": 6.0},
        {"bar": 70.0, "lpm_25cst_2750rpm": 31.5, "kw_25cst_2750rpm": 5.5, "lpm_25cst_3350rpm": 41.1, "kw_25cst_3350rpm": 6.8, "lpm_50cst_2750rpm": 35.1, "kw_50cst_2750rpm": 5.7, "lpm_50cst_3350rpm": 44.7, "kw_50cst_3350rpm": 7.0},
    ]},
    {"code": 'PA029#6B', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 47.8, "kw_25cst_2750rpm": 1.2, "lpm_25cst_3350rpm": 59.1, "kw_25cst_3350rpm": 1.6, "lpm_50cst_2750rpm": 49.0, "kw_50cst_2750rpm": 1.4, "lpm_50cst_3350rpm": 60.4, "kw_50cst_3350rpm": 1.7},
        {"bar": 20.0, "lpm_25cst_2750rpm": 46.0, "kw_25cst_2750rpm": 2.1, "lpm_25cst_3350rpm": 57.3, "kw_25cst_3350rpm": 2.6, "lpm_50cst_2750rpm": 47.8, "kw_50cst_2750rpm": 2.3, "lpm_50cst_3350rpm": 59.1, "kw_50cst_3350rpm": 2.8},
        {"bar": 30.0, "lpm_25cst_2750rpm": 44.4, "kw_25cst_2750rpm": 3.0, "lpm_25cst_3350rpm": 55.8, "kw_25cst_3350rpm": 3.7, "lpm_50cst_2750rpm": 46.7, "kw_50cst_2750rpm": 3.2, "lpm_50cst_3350rpm": 58.1, "kw_50cst_3350rpm": 3.9},
        {"bar": 40.0, "lpm_25cst_2750rpm": 42.9, "kw_25cst_2750rpm": 3.9, "lpm_25cst_3350rpm": 54.3, "kw_25cst_3350rpm": 4.8, "lpm_50cst_2750rpm": 45.6, "kw_50cst_2750rpm": 4.1, "lpm_50cst_3350rpm": 57.0, "kw_50cst_3350rpm": 5.0},
        {"bar": 50.0, "lpm_25cst_2750rpm": 41.4, "kw_25cst_2750rpm": 4.8, "lpm_25cst_3350rpm": 52.7, "kw_25cst_3350rpm": 5.9, "lpm_50cst_2750rpm": 44.5, "kw_50cst_2750rpm": 4.9, "lpm_50cst_3350rpm": 55.9, "kw_50cst_3350rpm": 6.1},
        {"bar": 60.0, "lpm_25cst_2750rpm": 39.8, "kw_25cst_2750rpm": 5.7, "lpm_25cst_3350rpm": 51.2, "kw_25cst_3350rpm": 7.0, "lpm_50cst_2750rpm": 43.4, "kw_50cst_2750rpm": 5.8, "lpm_50cst_3350rpm": 54.8, "kw_50cst_3350rpm": 7.2},
        {"bar": 70.0, "lpm_25cst_2750rpm": 38.3, "kw_25cst_2750rpm": 6.6, "lpm_25cst_3350rpm": 49.7, "kw_25cst_3350rpm": 8.1, "lpm_50cst_2750rpm": 42.3, "kw_50cst_2750rpm": 6.7, "lpm_50cst_3350rpm": 53.7, "kw_50cst_3350rpm": 8.3},
    ]},
    {"code": 'PA032#4A', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 56.1, "kw_25cst_2750rpm": 1.4, "lpm_25cst_3350rpm": 69.4, "kw_25cst_3350rpm": 1.8, "lpm_50cst_2750rpm": 57.5, "kw_50cst_2750rpm": 1.6, "lpm_50cst_3350rpm": 70.8, "kw_50cst_3350rpm": 2.0},
        {"bar": 20.0, "lpm_25cst_2750rpm": 54.1, "kw_25cst_2750rpm": 2.5, "lpm_25cst_3350rpm": 67.4, "kw_25cst_3350rpm": 3.1, "lpm_50cst_2750rpm": 56.1, "kw_50cst_2750rpm": 2.6, "lpm_50cst_3350rpm": 69.4, "kw_50cst_3350rpm": 3.2},
        {"bar": 30.0, "lpm_25cst_2750rpm": 52.4, "kw_25cst_2750rpm": 3.5, "lpm_25cst_3350rpm": 65.7, "kw_25cst_3350rpm": 4.3, "lpm_50cst_2750rpm": 54.9, "kw_50cst_2750rpm": 3.7, "lpm_50cst_3350rpm": 68.2, "kw_50cst_3350rpm": 4.5},
        {"bar": 40.0, "lpm_25cst_2750rpm": 50.7, "kw_25cst_2750rpm": 4.5, "lpm_25cst_3350rpm": 64.0, "kw_25cst_3350rpm": 5.6, "lpm_50cst_2750rpm": 53.7, "kw_50cst_2750rpm": 4.7, "lpm_50cst_3350rpm": 67.0, "kw_50cst_3350rpm": 5.8},
        {"bar": 50.0, "lpm_25cst_2750rpm": 49.0, "kw_25cst_2750rpm": 5.6, "lpm_25cst_3350rpm": 62.3, "kw_25cst_3350rpm": 6.9, "lpm_50cst_2750rpm": 52.5, "kw_50cst_2750rpm": 5.8, "lpm_50cst_3350rpm": 65.8, "kw_50cst_3350rpm": 7.1},
        {"bar": 60.0, "lpm_25cst_2750rpm": 47.3, "kw_25cst_2750rpm": 6.6, "lpm_25cst_3350rpm": 60.6, "kw_25cst_3350rpm": 8.1, "lpm_50cst_2750rpm": 51.3, "kw_50cst_2750rpm": 6.8, "lpm_50cst_3350rpm": 64.6, "kw_50cst_3350rpm": 8.4},
        {"bar": 70.0, "lpm_25cst_2750rpm": 45.6, "kw_25cst_2750rpm": 7.7, "lpm_25cst_3350rpm": 58.9, "kw_25cst_3350rpm": 9.4, "lpm_50cst_2750rpm": 50.1, "kw_50cst_2750rpm": 7.8, "lpm_50cst_3350rpm": 63.4, "kw_50cst_3350rpm": 9.7},
    ]},
    {"code": 'PA032#4B', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 74.8, "kw_25cst_2750rpm": 1.9, "lpm_25cst_3350rpm": 92.5, "kw_25cst_3350rpm": 2.4, "lpm_50cst_2750rpm": 76.7, "kw_50cst_2750rpm": 2.1, "lpm_50cst_3350rpm": 94.4, "kw_50cst_3350rpm": 2.6},
        {"bar": 20.0, "lpm_25cst_2750rpm": 72.1, "kw_25cst_2750rpm": 3.3, "lpm_25cst_3350rpm": 89.9, "kw_25cst_3350rpm": 4.1, "lpm_50cst_2750rpm": 74.8, "kw_50cst_2750rpm": 3.5, "lpm_50cst_3350rpm": 92.5, "kw_50cst_3350rpm": 4.3},
        {"bar": 30.0, "lpm_25cst_2750rpm": 69.9, "kw_25cst_2750rpm": 4.7, "lpm_25cst_3350rpm": 87.6, "kw_25cst_3350rpm": 5.8, "lpm_50cst_2750rpm": 73.2, "kw_50cst_2750rpm": 4.9, "lpm_50cst_3350rpm": 90.9, "kw_50cst_3350rpm": 6.0},
        {"bar": 40.0, "lpm_25cst_2750rpm": 67.6, "kw_25cst_2750rpm": 6.1, "lpm_25cst_3350rpm": 85.3, "kw_25cst_3350rpm": 7.5, "lpm_50cst_2750rpm": 71.6, "kw_50cst_2750rpm": 6.3, "lpm_50cst_3350rpm": 89.3, "kw_50cst_3350rpm": 7.7},
        {"bar": 50.0, "lpm_25cst_2750rpm": 65.3, "kw_25cst_2750rpm": 7.5, "lpm_25cst_3350rpm": 83.1, "kw_25cst_3350rpm": 9.2, "lpm_50cst_2750rpm": 70.0, "kw_50cst_2750rpm": 7.7, "lpm_50cst_3350rpm": 87.7, "kw_50cst_3350rpm": 9.5},
        {"bar": 60.0, "lpm_25cst_2750rpm": 63.1, "kw_25cst_2750rpm": 8.8, "lpm_25cst_3350rpm": 80.8, "kw_25cst_3350rpm": 10.9, "lpm_50cst_2750rpm": 68.4, "kw_50cst_2750rpm": 9.1, "lpm_50cst_3350rpm": 86.1, "kw_50cst_3350rpm": 11.2},
        {"bar": 70.0, "lpm_25cst_2750rpm": 60.8, "kw_25cst_2750rpm": 10.2, "lpm_25cst_3350rpm": 78.5, "kw_25cst_3350rpm": 12.6, "lpm_50cst_2750rpm": 66.8, "kw_50cst_2750rpm": 10.5, "lpm_50cst_3350rpm": 84.5, "kw_50cst_3350rpm": 12.9},
    ]},
    {"code": 'PA055#4A', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 258.4, "kw_25cst_2750rpm": 5.9, "lpm_25cst_3350rpm": 317.3, "kw_25cst_3350rpm": 7.4, "lpm_50cst_2750rpm": 261.8, "kw_50cst_2750rpm": 6.3, "lpm_50cst_3350rpm": 320.7, "kw_50cst_3350rpm": 8.0},
        {"bar": 20.0, "lpm_25cst_2750rpm": 253.6, "kw_25cst_2750rpm": 10.5, "lpm_25cst_3350rpm": 312.5, "kw_25cst_3350rpm": 13.0, "lpm_50cst_2750rpm": 258.4, "kw_50cst_2750rpm": 11.0, "lpm_50cst_3350rpm": 317.3, "kw_50cst_3350rpm": 13.6},
        {"bar": 30.0, "lpm_25cst_2750rpm": 249.5, "kw_25cst_2750rpm": 15.1, "lpm_25cst_3350rpm": 308.4, "kw_25cst_3350rpm": 18.6, "lpm_50cst_2750rpm": 255.5, "kw_50cst_2750rpm": 15.6, "lpm_50cst_3350rpm": 314.4, "kw_50cst_3350rpm": 19.3},
        {"bar": 40.0, "lpm_25cst_2750rpm": 245.4, "kw_25cst_2750rpm": 19.7, "lpm_25cst_3350rpm": 304.3, "kw_25cst_3350rpm": 24.2, "lpm_50cst_2750rpm": 252.6, "kw_50cst_2750rpm": 20.3, "lpm_50cst_3350rpm": 311.5, "kw_50cst_3350rpm": 25.0},
        {"bar": 50.0, "lpm_25cst_2750rpm": 241.3, "kw_25cst_2750rpm": 24.3, "lpm_25cst_3350rpm": 300.2, "kw_25cst_3350rpm": 29.9, "lpm_50cst_2750rpm": 249.7, "kw_50cst_2750rpm": 24.9, "lpm_50cst_3350rpm": 308.6, "kw_50cst_3350rpm": 30.7},
        {"bar": 60.0, "lpm_25cst_2750rpm": 237.3, "kw_25cst_2750rpm": 28.9, "lpm_25cst_3350rpm": 296.2, "kw_25cst_3350rpm": 35.5, "lpm_50cst_2750rpm": 246.8, "kw_50cst_2750rpm": 29.6, "lpm_50cst_3350rpm": 305.7, "kw_50cst_3350rpm": 36.3},
        {"bar": 70.0, "lpm_25cst_2750rpm": 233.2, "kw_25cst_2750rpm": 33.5, "lpm_25cst_3350rpm": 292.1, "kw_25cst_3350rpm": 41.1, "lpm_50cst_2750rpm": 243.9, "kw_50cst_2750rpm": 34.2, "lpm_50cst_3350rpm": 302.8, "kw_50cst_3350rpm": 42.0},
    ]},
    {"code": 'PA055#4B', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 308.9, "kw_25cst_2750rpm": 7.0, "lpm_25cst_3350rpm": 379.2, "kw_25cst_3350rpm": 8.8, "lpm_50cst_2750rpm": 312.8, "kw_50cst_2750rpm": 7.6, "lpm_50cst_3350rpm": 382.2, "kw_50cst_3350rpm": 9.5},
        {"bar": 20.0, "lpm_25cst_2750rpm": 303.3, "kw_25cst_2750rpm": 12.5, "lpm_25cst_3350rpm": 375.6, "kw_25cst_3350rpm": 15.5, "lpm_50cst_2750rpm": 308.9, "kw_50cst_2750rpm": 13.1, "lpm_50cst_3350rpm": 379.2, "kw_50cst_3350rpm": 16.3},
        {"bar": 30.0, "lpm_25cst_2750rpm": 298.5, "kw_25cst_2750rpm": 18.1, "lpm_25cst_3350rpm": 378.8, "kw_25cst_3350rpm": 22.2, "lpm_50cst_2750rpm": 305.5, "kw_50cst_2750rpm": 18.7, "lpm_50cst_3350rpm": 375.8, "kw_50cst_3350rpm": 23.1},
        {"bar": 40.0, "lpm_25cst_2750rpm": 293.7, "kw_25cst_2750rpm": 23.6, "lpm_25cst_3350rpm": 364.0, "kw_25cst_3350rpm": 29.0, "lpm_50cst_2750rpm": 302.1, "kw_50cst_2750rpm": 24.2, "lpm_50cst_3350rpm": 372.5, "kw_50cst_3350rpm": 29.8},
        {"bar": 50.0, "lpm_25cst_2750rpm": 288.9, "kw_25cst_2750rpm": 29.1, "lpm_25cst_3350rpm": 359.3, "kw_25cst_3350rpm": 35.7, "lpm_50cst_2750rpm": 298.7, "kw_50cst_2750rpm": 29.8, "lpm_50cst_3350rpm": 369.1, "kw_50cst_3350rpm": 36.6},
        {"bar": 60.0, "lpm_25cst_2750rpm": 284.1, "kw_25cst_2750rpm": 34.6, "lpm_25cst_3350rpm": 354.5, "kw_25cst_3350rpm": 42.4, "lpm_50cst_2750rpm": 295.3, "kw_50cst_2750rpm": 35.3, "lpm_50cst_3350rpm": 365.7, "kw_50cst_3350rpm": 43.4},
        {"bar": 70.0, "lpm_25cst_2750rpm": 279.3, "kw_25cst_2750rpm": 40.1, "lpm_25cst_3350rpm": 349.7, "kw_25cst_3350rpm": 49.1, "lpm_50cst_2750rpm": 292.0, "kw_50cst_2750rpm": 40.9, "lpm_50cst_3350rpm": 362.3, "kw_50cst_3350rpm": 50.2},
    ]},
    {"code": 'PA055#4C', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 366.7, "kw_25cst_2750rpm": 8.4, "lpm_25cst_3350rpm": 450.2, "kw_25cst_3350rpm": 10.4, "lpm_50cst_2750rpm": 371.3, "kw_50cst_2750rpm": 9.0, "lpm_50cst_3350rpm": 454.8, "kw_50cst_3350rpm": 11.3},
        {"bar": 20.0, "lpm_25cst_2750rpm": 360.2, "kw_25cst_2750rpm": 14.9, "lpm_25cst_3350rpm": 443.7, "kw_25cst_3350rpm": 18.4, "lpm_50cst_2750rpm": 366.7, "kw_50cst_2750rpm": 15.6, "lpm_50cst_3350rpm": 450.2, "kw_50cst_3350rpm": 19.3},
        {"bar": 30.0, "lpm_25cst_2750rpm": 354.7, "kw_25cst_2750rpm": 21.4, "lpm_25cst_3350rpm": 438.1, "kw_25cst_3350rpm": 26.4, "lpm_50cst_2750rpm": 362.8, "kw_50cst_2750rpm": 22.1, "lpm_50cst_3350rpm": 446.2, "kw_50cst_3350rpm": 27.4},
        {"bar": 40.0, "lpm_25cst_2750rpm": 349.2, "kw_25cst_2750rpm": 27.9, "lpm_25cst_3350rpm": 432.6, "kw_25cst_3350rpm": 34.3, "lpm_50cst_2750rpm": 358.9, "kw_50cst_2750rpm": 28.7, "lpm_50cst_3350rpm": 442.3, "kw_50cst_3350rpm": 35.4},
        {"bar": 50.0, "lpm_25cst_2750rpm": 343.6, "kw_25cst_2750rpm": 34.5, "lpm_25cst_3350rpm": 427.0, "kw_25cst_3350rpm": 42.3, "lpm_50cst_2750rpm": 355.0, "kw_50cst_2750rpm": 35.3, "lpm_50cst_3350rpm": 438.4, "kw_50cst_3350rpm": 43.4},
        {"bar": 60.0, "lpm_25cst_2750rpm": 338.1, "kw_25cst_2750rpm": 41.0, "lpm_25cst_3350rpm": 421.5, "kw_25cst_3350rpm": 50.3, "lpm_50cst_2750rpm": 351.1, "kw_50cst_2750rpm": 41.9, "lpm_50cst_3350rpm": 434.5, "kw_50cst_3350rpm": 51.5},
        {"bar": 70.0, "lpm_25cst_2750rpm": 332.5, "kw_25cst_2750rpm": 47.5, "lpm_25cst_3350rpm": 146.0, "kw_25cst_3350rpm": 58.3, "lpm_50cst_2750rpm": 347.1, "kw_50cst_2750rpm": 48.5, "lpm_50cst_3350rpm": 430.6, "kw_50cst_3350rpm": 59.5},
    ]},
    {"code": 'PA055#4D', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 384.9, "kw_25cst_2750rpm": 8.8, "lpm_25cst_3350rpm": 472.4, "kw_25cst_3350rpm": 10.9, "lpm_50cst_2750rpm": 389.7, "kw_50cst_2750rpm": 9.4, "lpm_50cst_3350rpm": 477.2, "kw_50cst_3350rpm": 11.8},
        {"bar": 20.0, "lpm_25cst_2750rpm": 378.2, "kw_25cst_2750rpm": 15.6, "lpm_25cst_3350rpm": 465.7, "kw_25cst_3350rpm": 19.3, "lpm_50cst_2750rpm": 384.9, "kw_50cst_2750rpm": 16.3, "lpm_50cst_3350rpm": 472.4, "kw_50cst_3350rpm": 20.3},
        {"bar": 30.0, "lpm_25cst_2750rpm": 372.5, "kw_25cst_2750rpm": 22.5, "lpm_25cst_3350rpm": 460.0, "kw_25cst_3350rpm": 27.7, "lpm_50cst_2750rpm": 380.9, "kw_50cst_2750rpm": 23.2, "lpm_50cst_3350rpm": 468.4, "kw_50cst_3350rpm": 28.7},
        {"bar": 40.0, "lpm_25cst_2750rpm": 366.7, "kw_25cst_2750rpm": 29.3, "lpm_25cst_3350rpm": 454.2, "kw_25cst_3350rpm": 36.0, "lpm_50cst_2750rpm": 376.8, "kw_50cst_2750rpm": 30.1, "lpm_50cst_3350rpm": 464.3, "kw_50cst_3350rpm": 37.1},
        {"bar": 50.0, "lpm_25cst_2750rpm": 361.0, "kw_25cst_2750rpm": 36.2, "lpm_25cst_3350rpm": 448.5, "kw_25cst_3350rpm": 44.4, "lpm_50cst_2750rpm": 372.7, "kw_50cst_2750rpm": 37.0, "lpm_50cst_3350rpm": 460.3, "kw_50cst_3350rpm": 45.6},
        {"bar": 60.0, "lpm_25cst_2750rpm": 355.2, "kw_25cst_2750rpm": 43.0, "lpm_25cst_3350rpm": 442.8, "kw_25cst_3350rpm": 52.8, "lpm_50cst_2750rpm": 368.7, "kw_50cst_2750rpm": 43.9, "lpm_50cst_3350rpm": 456.2, "kw_50cst_3350rpm": 54.0},
        {"bar": 70.0, "lpm_25cst_2750rpm": 349.5, "kw_25cst_2750rpm": 49.9, "lpm_25cst_3350rpm": 437.0, "kw_25cst_3350rpm": 61.1, "lpm_50cst_2750rpm": 364.6, "kw_50cst_2750rpm": 50.8, "lpm_50cst_3350rpm": 452.2, "kw_50cst_3350rpm": 62.4},
    ]},
    {"code": 'PA060#4A', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 438.0, "kw_25cst_2750rpm": 9.9, "lpm_25cst_3350rpm": 537.3, "kw_25cst_3350rpm": 12.3, "lpm_50cst_2750rpm": 443.0, "kw_50cst_2750rpm": 10.6, "lpm_50cst_3350rpm": 542.3, "kw_50cst_3350rpm": 13.3},
        {"bar": 20.0, "lpm_25cst_2750rpm": 431.0, "kw_25cst_2750rpm": 17.6, "lpm_25cst_3350rpm": 530.3, "kw_25cst_3350rpm": 21.8, "lpm_50cst_2750rpm": 438.0, "kw_50cst_2750rpm": 18.4, "lpm_50cst_3350rpm": 537.3, "kw_50cst_3350rpm": 22.8},
        {"bar": 30.0, "lpm_25cst_2750rpm": 424.9, "kw_25cst_2750rpm": 25.4, "lpm_25cst_3350rpm": 524.2, "kw_25cst_3350rpm": 31.3, "lpm_50cst_2750rpm": 433.8, "kw_50cst_2750rpm": 26.2, "lpm_50cst_3350rpm": 533.1, "kw_50cst_3350rpm": 32.4},
        {"bar": 40.0, "lpm_25cst_2750rpm": 418.9, "kw_25cst_2750rpm": 33.2, "lpm_25cst_3350rpm": 518.2, "kw_25cst_3350rpm": 40.8, "lpm_50cst_2750rpm": 429.5, "kw_50cst_2750rpm": 34.1, "lpm_50cst_3350rpm": 528.8, "kw_50cst_3350rpm": 42.0},
        {"bar": 50.0, "lpm_25cst_2750rpm": 412.9, "kw_25cst_2750rpm": 40.9, "lpm_25cst_3350rpm": 512.2, "kw_25cst_3350rpm": 50.2, "lpm_50cst_2750rpm": 425.2, "kw_50cst_2750rpm": 41.9, "lpm_50cst_3350rpm": 524.5, "kw_50cst_3350rpm": 51.5},
        {"bar": 60.0, "lpm_25cst_2750rpm": 406.8, "kw_25cst_2750rpm": 48.7, "lpm_25cst_3350rpm": 506.1, "kw_25cst_3350rpm": 59.7, "lpm_50cst_2750rpm": 421.0, "kw_50cst_2750rpm": 49.7, "lpm_50cst_3350rpm": 520.3, "kw_50cst_3350rpm": 61.1},
        {"bar": 70.0, "lpm_25cst_2750rpm": 400.8, "kw_25cst_2750rpm": 56.5, "lpm_25cst_3350rpm": 500.1, "kw_25cst_3350rpm": 69.2, "lpm_50cst_2750rpm": 416.7, "kw_50cst_2750rpm": 57.6, "lpm_50cst_3350rpm": 516.0, "kw_50cst_3350rpm": 70.7},
    ]},
    {"code": 'PA060#4B', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 515.3, "kw_25cst_2750rpm": 11.6, "lpm_25cst_3350rpm": 632.1, "kw_25cst_3350rpm": 14.5, "lpm_50cst_2750rpm": 521.2, "kw_50cst_2750rpm": 12.4, "lpm_50cst_3350rpm": 638.0, "kw_50cst_3350rpm": 15.6},
        {"bar": 20.0, "lpm_25cst_2750rpm": 507.0, "kw_25cst_2750rpm": 20.7, "lpm_25cst_3350rpm": 623.8, "kw_25cst_3350rpm": 25.6, "lpm_50cst_2750rpm": 515.3, "kw_50cst_2750rpm": 21.7, "lpm_50cst_3350rpm": 632.1, "kw_50cst_3350rpm": 26.9},
        {"bar": 30.0, "lpm_25cst_2750rpm": 499.9, "kw_25cst_2750rpm": 29.9, "lpm_25cst_3350rpm": 616.7, "kw_25cst_3350rpm": 36.8, "lpm_50cst_2750rpm": 510.3, "kw_50cst_2750rpm": 30.9, "lpm_50cst_3350rpm": 627.1, "kw_50cst_3350rpm": 38.1},
        {"bar": 40.0, "lpm_25cst_2750rpm": 492.8, "kw_25cst_2750rpm": 39.0, "lpm_25cst_3350rpm": 609.6, "kw_25cst_3350rpm": 48.0, "lpm_50cst_2750rpm": 505.3, "kw_50cst_2750rpm": 40.1, "lpm_50cst_3350rpm": 622.1, "kw_50cst_3350rpm": 49.4},
        {"bar": 50.0, "lpm_25cst_2750rpm": 485.7, "kw_25cst_2750rpm": 48.2, "lpm_25cst_3350rpm": 602.5, "kw_25cst_3350rpm": 59.1, "lpm_50cst_2750rpm": 500.3, "kw_50cst_2750rpm": 49.3, "lpm_50cst_3350rpm": 617.1, "kw_50cst_3350rpm": 60.6},
        {"bar": 60.0, "lpm_25cst_2750rpm": 478.6, "kw_25cst_2750rpm": 57.3, "lpm_25cst_3350rpm": 595.4, "kw_25cst_3350rpm": 70.3, "lpm_50cst_2750rpm": 495.3, "kw_50cst_2750rpm": 58.5, "lpm_50cst_3350rpm": 612.1, "kw_50cst_3350rpm": 71.9},
        {"bar": 70.0, "lpm_25cst_2750rpm": 471.5, "kw_25cst_2750rpm": 66.4, "lpm_25cst_3350rpm": 588.4, "kw_25cst_3350rpm": 81.4, "lpm_50cst_2750rpm": 490.2, "kw_50cst_2750rpm": 67.7, "lpm_50cst_3350rpm": 607.1, "kw_50cst_3350rpm": 83.2},
    ]},
    {"code": 'PA072#4A', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 621.1, "kw_25cst_2750rpm": 13.7, "lpm_25cst_3350rpm": 761.3, "kw_25cst_3350rpm": 17.1, "lpm_50cst_2750rpm": 627.4, "kw_50cst_2750rpm": 14.6, "lpm_50cst_3350rpm": 767.6, "kw_50cst_3350rpm": 18.3},
        {"bar": 20.0, "lpm_25cst_2750rpm": 612.3, "kw_25cst_2750rpm": 24.7, "lpm_25cst_3350rpm": 752.5, "kw_25cst_3350rpm": 30.5, "lpm_50cst_2750rpm": 621.1, "kw_50cst_2750rpm": 25.7, "lpm_50cst_3350rpm": 761.3, "kw_50cst_3350rpm": 31.8},
        {"bar": 30.0, "lpm_25cst_2750rpm": 604.7, "kw_25cst_2750rpm": 35.6, "lpm_25cst_3350rpm": 744.9, "kw_25cst_3350rpm": 43.9, "lpm_50cst_2750rpm": 615.8, "kw_50cst_2750rpm": 36.8, "lpm_50cst_3350rpm": 756.0, "kw_50cst_3350rpm": 45.4},
        {"bar": 40.0, "lpm_25cst_2750rpm": 597.2, "kw_25cst_2750rpm": 46.6, "lpm_25cst_3350rpm": 737.4, "kw_25cst_3350rpm": 57.2, "lpm_50cst_2750rpm": 610.5, "kw_50cst_2750rpm": 47.8, "lpm_50cst_3350rpm": 750.6, "kw_50cst_3350rpm": 58.9},
        {"bar": 50.0, "lpm_25cst_2750rpm": 589.6, "kw_25cst_2750rpm": 57.6, "lpm_25cst_3350rpm": 729.8, "kw_25cst_3350rpm": 70.6, "lpm_50cst_2750rpm": 605.1, "kw_50cst_2750rpm": 58.9, "lpm_50cst_3350rpm": 745.3, "kw_50cst_3350rpm": 72.4},
        {"bar": 60.0, "lpm_25cst_2750rpm": 582.1, "kw_25cst_2750rpm": 68.5, "lpm_25cst_3350rpm": 722.3, "kw_25cst_3350rpm": 84.0, "lpm_50cst_2750rpm": 599.8, "kw_50cst_2750rpm": 69.9, "lpm_50cst_3350rpm": 740.0, "kw_50cst_3350rpm": 85.9},
        {"bar": 70.0, "lpm_25cst_2750rpm": 574.6, "kw_25cst_2750rpm": 79.5, "lpm_25cst_3350rpm": 714.7, "kw_25cst_3350rpm": 97.4, "lpm_50cst_2750rpm": 594.4, "kw_50cst_2750rpm": 81.0, "lpm_50cst_3350rpm": 734.6, "kw_50cst_3350rpm": 99.4},
    ]},
    {"code": 'PA072#4B', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 736.1, "kw_25cst_2750rpm": 16.4, "lpm_25cst_3350rpm": 904.3, "kw_25cst_3350rpm": 20.5, "lpm_50cst_2750rpm": 746.3, "kw_50cst_2750rpm": 17.6, "lpm_50cst_3350rpm": 914.5, "kw_50cst_3350rpm": 22.0},
        {"bar": 20.0, "lpm_25cst_2750rpm": 721.7, "kw_25cst_2750rpm": 29.6, "lpm_25cst_3350rpm": 889.9, "kw_25cst_3350rpm": 36.5, "lpm_50cst_2750rpm": 736.1, "kw_50cst_2750rpm": 30.8, "lpm_50cst_3350rpm": 904.3, "kw_50cst_3350rpm": 38.2},
        {"bar": 30.0, "lpm_25cst_2750rpm": 709.3, "kw_25cst_2750rpm": 42.8, "lpm_25cst_3350rpm": 877.5, "kw_25cst_3350rpm": 52.6, "lpm_50cst_2750rpm": 727.4, "kw_50cst_2750rpm": 44.1, "lpm_50cst_3350rpm": 895.6, "kw_50cst_3350rpm": 54.4},
        {"bar": 40.0, "lpm_25cst_2750rpm": 697.0, "kw_25cst_2750rpm": 55.9, "lpm_25cst_3350rpm": 865.2, "kw_25cst_3350rpm": 68.7, "lpm_50cst_2750rpm": 718.7, "kw_50cst_2750rpm": 57.4, "lpm_50cst_3350rpm": 886.9, "kw_50cst_3350rpm": 70.6},
        {"bar": 50.0, "lpm_25cst_2750rpm": 684.7, "kw_25cst_2750rpm": 69.1, "lpm_25cst_3350rpm": 852.9, "kw_25cst_3350rpm": 84.8, "lpm_50cst_2750rpm": 710.0, "kw_50cst_2750rpm": 70.6, "lpm_50cst_3350rpm": 878.2, "kw_50cst_3350rpm": 86.9},
        {"bar": 60.0, "lpm_25cst_2750rpm": 672.3, "kw_25cst_2750rpm": 82.3, "lpm_25cst_3350rpm": 840.6, "kw_25cst_3350rpm": 100.9, "lpm_50cst_2750rpm": 701.2, "kw_50cst_2750rpm": 83.9, "lpm_50cst_3350rpm": 869.4, "kw_50cst_3350rpm": 103.1},
        {"bar": 70.0, "lpm_25cst_2750rpm": 660.0, "kw_25cst_2750rpm": 95.4, "lpm_25cst_3350rpm": 828.2, "kw_25cst_3350rpm": 116.9, "lpm_50cst_2750rpm": 692.5, "kw_50cst_2750rpm": 97.2, "lpm_50cst_3350rpm": 860.7, "kw_50cst_3350rpm": 119.3},
    ]},
    {"code": 'PA072#4C', "series": 'PA', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 883.1, "kw_25cst_2750rpm": 19.7, "lpm_25cst_3350rpm": 1085.0, "kw_25cst_3350rpm": 24.6, "lpm_50cst_2750rpm": 895.4, "kw_50cst_2750rpm": 21.1, "lpm_50cst_3350rpm": 1097.3, "kw_50cst_3350rpm": 26.4},
        {"bar": 20.0, "lpm_25cst_2750rpm": 865.7, "kw_25cst_2750rpm": 35.5, "lpm_25cst_3350rpm": 1067.6, "kw_25cst_3350rpm": 43.9, "lpm_50cst_2750rpm": 883.1, "kw_50cst_2750rpm": 37.0, "lpm_50cst_3350rpm": 1085.0, "kw_50cst_3350rpm": 45.9},
        {"bar": 30.0, "lpm_25cst_2750rpm": 850.8, "kw_25cst_2750rpm": 51.3, "lpm_25cst_3350rpm": 1052.7, "kw_25cst_3350rpm": 63.1, "lpm_50cst_2750rpm": 872.6, "kw_50cst_2750rpm": 52.9, "lpm_50cst_3350rpm": 1074.5, "kw_50cst_3350rpm": 65.3},
        {"bar": 40.0, "lpm_25cst_2750rpm": 836.0, "kw_25cst_2750rpm": 67.1, "lpm_25cst_3350rpm": 1037.8, "kw_25cst_3350rpm": 82.4, "lpm_50cst_2750rpm": 862.1, "kw_50cst_2750rpm": 68.8, "lpm_50cst_3350rpm": 1063.9, "kw_50cst_3350rpm": 84.8},
        {"bar": 50.0, "lpm_25cst_2750rpm": 821.1, "kw_25cst_2750rpm": 82.9, "lpm_25cst_3350rpm": 1023.0, "kw_25cst_3350rpm": 101.7, "lpm_50cst_2750rpm": 851.6, "kw_50cst_2750rpm": 84.8, "lpm_50cst_3350rpm": 1053.4, "kw_50cst_3350rpm": 104.2},
        {"bar": 60.0, "lpm_25cst_2750rpm": 806.2, "kw_25cst_2750rpm": 98.7, "lpm_25cst_3350rpm": 1008.1, "kw_25cst_3350rpm": 121.0, "lpm_50cst_2750rpm": 841.1, "kw_50cst_2750rpm": 100.7, "lpm_50cst_3350rpm": 1042.9, "kw_50cst_3350rpm": 123.7},
        {"bar": 70.0, "lpm_25cst_2750rpm": 791.4, "kw_25cst_2750rpm": 114.5, "lpm_25cst_3350rpm": 993.2, "kw_25cst_3350rpm": 140.3, "lpm_50cst_2750rpm": 830.6, "kw_50cst_2750rpm": 116.6, "lpm_50cst_3350rpm": 1032.4, "kw_50cst_3350rpm": 143.1},
    ]},
    {"code": 'PAP040#4A', "series": 'PAP', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 102.9, "kw_25cst_2750rpm": 2.5, "lpm_25cst_3350rpm": 127.2, "kw_25cst_3350rpm": 3.2, "lpm_50cst_2750rpm": 105.3, "kw_50cst_2750rpm": 2.7, "lpm_50cst_3350rpm": 129.5, "kw_50cst_3350rpm": 3.4},
        {"bar": 20.0, "lpm_25cst_2750rpm": 99.6, "kw_25cst_2750rpm": 4.4, "lpm_25cst_3350rpm": 123.8, "kw_25cst_3350rpm": 5.5, "lpm_50cst_2750rpm": 102.9, "kw_50cst_2750rpm": 4.6, "lpm_50cst_3350rpm": 127.2, "kw_50cst_3350rpm": 5.8},
        {"bar": 30.0, "lpm_25cst_2750rpm": 96.7, "kw_25cst_2750rpm": 6.3, "lpm_25cst_3350rpm": 121.0, "kw_25cst_3350rpm": 7.8, "lpm_50cst_2750rpm": 100.9, "kw_50cst_2750rpm": 6.6, "lpm_50cst_3350rpm": 125.2, "kw_50cst_3350rpm": 8.1},
        {"bar": 40.0, "lpm_25cst_2750rpm": 93.9, "kw_25cst_2750rpm": 8.2, "lpm_25cst_3350rpm": 118.1, "kw_25cst_3350rpm": 10.1, "lpm_50cst_2750rpm": 98.9, "kw_50cst_2750rpm": 8.5, "lpm_50cst_3350rpm": 123.1, "kw_50cst_3350rpm": 10.4},
        {"bar": 50.0, "lpm_25cst_2750rpm": 91.0, "kw_25cst_2750rpm": 10.1, "lpm_25cst_3350rpm": 115.2, "kw_25cst_3350rpm": 12.4, "lpm_50cst_2750rpm": 96.9, "kw_50cst_2750rpm": 10.4, "lpm_50cst_3350rpm": 121.1, "kw_50cst_3350rpm": 12.8},
        {"bar": 60.0, "lpm_25cst_2750rpm": 88.1, "kw_25cst_2750rpm": 12.0, "lpm_25cst_3350rpm": 112.4, "kw_25cst_3350rpm": 14.7, "lpm_50cst_2750rpm": 94.9, "kw_50cst_2750rpm": 12.3, "lpm_50cst_3350rpm": 119.1, "kw_50cst_3350rpm": 15.1},
        {"bar": 70.0, "lpm_25cst_2750rpm": 85.3, "kw_25cst_2750rpm": 13.9, "lpm_25cst_3350rpm": 109.5, "kw_25cst_3350rpm": 17.0, "lpm_50cst_2750rpm": 92.8, "kw_50cst_2750rpm": 14.2, "lpm_50cst_3350rpm": 117.1, "kw_50cst_3350rpm": 17.4},
    ]},
    {"code": 'PAP040#4B', "series": 'PAP', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 125.6, "kw_25cst_2750rpm": 3.1, "lpm_25cst_3350rpm": 155.0, "kw_25cst_3350rpm": 3.8, "lpm_50cst_2750rpm": 128.3, "kw_50cst_2750rpm": 3.3, "lpm_50cst_3350rpm": 157.7, "kw_50cst_3350rpm": 4.2},
        {"bar": 20.0, "lpm_25cst_2750rpm": 121.8, "kw_25cst_2750rpm": 5.4, "lpm_25cst_3350rpm": 151.2, "kw_25cst_3350rpm": 6.6, "lpm_50cst_2750rpm": 125.6, "kw_50cst_2750rpm": 5.6, "lpm_50cst_3350rpm": 155.0, "kw_50cst_3350rpm": 7.0},
        {"bar": 30.0, "lpm_25cst_2750rpm": 118.5, "kw_25cst_2750rpm": 7.7, "lpm_25cst_3350rpm": 147.9, "kw_25cst_3350rpm": 9.5, "lpm_50cst_2750rpm": 123.3, "kw_50cst_2750rpm": 8.0, "lpm_50cst_3350rpm": 152.7, "kw_50cst_3350rpm": 9.8},
        {"bar": 40.0, "lpm_25cst_2750rpm": 115.3, "kw_25cst_2750rpm": 10.0, "lpm_25cst_3350rpm": 144.7, "kw_25cst_3350rpm": 12.3, "lpm_50cst_2750rpm": 121.0, "kw_50cst_2750rpm": 10.3, "lpm_50cst_3350rpm": 150.4, "kw_50cst_3350rpm": 12.7},
        {"bar": 50.0, "lpm_25cst_2750rpm": 112.0, "kw_25cst_2750rpm": 12.3, "lpm_25cst_3350rpm": 141.4, "kw_25cst_3350rpm": 15.1, "lpm_50cst_2750rpm": 118.7, "kw_50cst_2750rpm": 12.6, "lpm_50cst_3350rpm": 148.1, "kw_50cst_3350rpm": 15.5},
        {"bar": 60.0, "lpm_25cst_2750rpm": 108.7, "kw_25cst_2750rpm": 14.6, "lpm_25cst_3350rpm": 138.2, "kw_25cst_3350rpm": 17.9, "lpm_50cst_2750rpm": 116.4, "kw_50cst_2750rpm": 14.9, "lpm_50cst_3350rpm": 145.8, "kw_50cst_3350rpm": 18.4},
        {"bar": 70.0, "lpm_25cst_2750rpm": 105.5, "kw_25cst_2750rpm": 16.9, "lpm_25cst_3350rpm": 134.9, "kw_25cst_3350rpm": 20.7, "lpm_50cst_2750rpm": 114.1, "kw_50cst_2750rpm": 17.2, "lpm_50cst_3350rpm": 143.5, "kw_50cst_3350rpm": 21.2},
    ]},
    {"code": 'PAP040#4C', "series": 'PAP', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 149.7, "kw_25cst_2750rpm": 3.6, "lpm_25cst_3350rpm": 184.4, "kw_25cst_3350rpm": 4.5, "lpm_50cst_2750rpm": 152.4, "kw_50cst_2750rpm": 3.9, "lpm_50cst_3350rpm": 187.0, "kw_50cst_3350rpm": 4.9},
        {"bar": 20.0, "lpm_25cst_2750rpm": 146.1, "kw_25cst_2750rpm": 6.3, "lpm_25cst_3350rpm": 180.7, "kw_25cst_3350rpm": 7.8, "lpm_50cst_2750rpm": 149.7, "kw_50cst_2750rpm": 6.6, "lpm_50cst_3350rpm": 184.4, "kw_50cst_3350rpm": 8.2},
        {"bar": 30.0, "lpm_25cst_2750rpm": 142.9, "kw_25cst_2750rpm": 9.0, "lpm_25cst_3350rpm": 177.5, "kw_25cst_3350rpm": 11.1, "lpm_50cst_2750rpm": 147.5, "kw_50cst_2750rpm": 9.4, "lpm_50cst_3350rpm": 182.1, "kw_50cst_3350rpm": 11.6},
        {"bar": 40.0, "lpm_25cst_2750rpm": 139.8, "kw_25cst_2750rpm": 11.7, "lpm_25cst_3350rpm": 174.4, "kw_25cst_3350rpm": 14.4, "lpm_50cst_2750rpm": 145.3, "kw_50cst_2750rpm": 12.1, "lpm_50cst_3350rpm": 179.9, "kw_50cst_3350rpm": 14.9},
        {"bar": 50.0, "lpm_25cst_2750rpm": 136.6, "kw_25cst_2750rpm": 14.4, "lpm_25cst_3350rpm": 171.2, "kw_25cst_3350rpm": 17.7, "lpm_50cst_2750rpm": 143.1, "kw_50cst_2750rpm": 14.8, "lpm_50cst_3350rpm": 177.7, "kw_50cst_3350rpm": 18.3},
        {"bar": 60.0, "lpm_25cst_2750rpm": 133.5, "kw_25cst_2750rpm": 17.1, "lpm_25cst_3350rpm": 168.1, "kw_25cst_3350rpm": 21.0, "lpm_50cst_2750rpm": 140.9, "kw_50cst_2750rpm": 17.5, "lpm_50cst_3350rpm": 175.5, "kw_50cst_3350rpm": 21.6},
        {"bar": 70.0, "lpm_25cst_2750rpm": 130.4, "kw_25cst_2750rpm": 19.8, "lpm_25cst_3350rpm": 165.0, "kw_25cst_3350rpm": 24.4, "lpm_50cst_2750rpm": 138.6, "kw_50cst_2750rpm": 20.3, "lpm_50cst_3350rpm": 173.2, "kw_50cst_3350rpm": 24.9},
    ]},
    {"code": 'PAP045#4A', "series": 'PAP', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 182.2, "kw_25cst_2750rpm": 4.3, "lpm_25cst_3350rpm": 223.8, "kw_25cst_3350rpm": 5.3, "lpm_50cst_2750rpm": 184.7, "kw_50cst_2750rpm": 4.6, "lpm_50cst_3350rpm": 226.3, "kw_50cst_3350rpm": 5.8},
        {"bar": 20.0, "lpm_25cst_2750rpm": 178.6, "kw_25cst_2750rpm": 7.5, "lpm_25cst_3350rpm": 220.2, "kw_25cst_3350rpm": 9.3, "lpm_50cst_2750rpm": 182.2, "kw_50cst_2750rpm": 7.9, "lpm_50cst_3350rpm": 223.8, "kw_50cst_3350rpm": 9.8},
        {"bar": 30.0, "lpm_25cst_2750rpm": 175.6, "kw_25cst_2750rpm": 10.8, "lpm_25cst_3350rpm": 217.2, "kw_25cst_3350rpm": 13.3, "lpm_50cst_2750rpm": 180.0, "kw_50cst_2750rpm": 11.2, "lpm_50cst_3350rpm": 221.7, "kw_50cst_3350rpm": 13.8},
        {"bar": 40.0, "lpm_25cst_2750rpm": 172.6, "kw_25cst_2750rpm": 14.0, "lpm_25cst_3350rpm": 214.2, "kw_25cst_3350rpm": 17.3, "lpm_50cst_2750rpm": 177.9, "kw_50cst_2750rpm": 14.5, "lpm_50cst_3350rpm": 219.5, "kw_50cst_3350rpm": 17.8},
        {"bar": 50.0, "lpm_25cst_2750rpm": 169.6, "kw_25cst_2750rpm": 17.3, "lpm_25cst_3350rpm": 211.2, "kw_25cst_3350rpm": 21.2, "lpm_50cst_2750rpm": 175.8, "kw_50cst_2750rpm": 17.7, "lpm_50cst_3350rpm": 217.4, "kw_50cst_3350rpm": 21.8},
        {"bar": 60.0, "lpm_25cst_2750rpm": 166.5, "kw_25cst_2750rpm": 20.5, "lpm_25cst_3350rpm": 208.1, "kw_25cst_3350rpm": 25.2, "lpm_50cst_2750rpm": 173.6, "kw_50cst_2750rpm": 21.0, "lpm_50cst_3350rpm": 215.2, "kw_50cst_3350rpm": 25.8},
        {"bar": 70.0, "lpm_25cst_2750rpm": 163.5, "kw_25cst_2750rpm": 23.8, "lpm_25cst_3350rpm": 205.1, "kw_25cst_3350rpm": 29.2, "lpm_50cst_2750rpm": 171.5, "kw_50cst_2750rpm": 24.3, "lpm_50cst_3350rpm": 213.1, "kw_50cst_3350rpm": 29.9},
    ]},
    {"code": 'PAP045#4B', "series": 'PAP', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 215.6, "kw_25cst_2750rpm": 5.0, "lpm_25cst_3350rpm": 264.9, "kw_25cst_3350rpm": 6.3, "lpm_50cst_2750rpm": 218.6, "kw_50cst_2750rpm": 5.5, "lpm_50cst_3350rpm": 267.9, "kw_50cst_3350rpm": 6.9},
        {"bar": 20.0, "lpm_25cst_2750rpm": 211.4, "kw_25cst_2750rpm": 8.9, "lpm_25cst_3350rpm": 260.7, "kw_25cst_3350rpm": 11.0, "lpm_50cst_2750rpm": 215.6, "kw_50cst_2750rpm": 9.3, "lpm_50cst_3350rpm": 264.9, "kw_50cst_3350rpm": 11.6},
        {"bar": 30.0, "lpm_25cst_2750rpm": 207.7, "kw_25cst_2750rpm": 12.8, "lpm_25cst_3350rpm": 257.0, "kw_25cst_3350rpm": 15.7, "lpm_50cst_2750rpm": 213.1, "kw_50cst_2750rpm": 13.2, "lpm_50cst_3350rpm": 262.3, "kw_50cst_3350rpm": 16.4},
        {"bar": 40.0, "lpm_25cst_2750rpm": 204.1, "kw_25cst_2750rpm": 16.6, "lpm_25cst_3350rpm": 253.4, "kw_25cst_3350rpm": 20.4, "lpm_50cst_2750rpm": 210.5, "kw_50cst_2750rpm": 17.1, "lpm_50cst_3350rpm": 259.8, "kw_50cst_3350rpm": 21.1},
        {"bar": 50.0, "lpm_25cst_2750rpm": 200.5, "kw_25cst_2750rpm": 20.5, "lpm_25cst_3350rpm": 249.8, "kw_25cst_3350rpm": 25.1, "lpm_50cst_2750rpm": 207.9, "kw_50cst_2750rpm": 21.0, "lpm_50cst_3350rpm": 257.2, "kw_50cst_3350rpm": 25.9},
        {"bar": 60.0, "lpm_25cst_2750rpm": 196.9, "kw_25cst_2750rpm": 24.3, "lpm_25cst_3350rpm": 246.2, "kw_25cst_3350rpm": 29.9, "lpm_50cst_2750rpm": 205.4, "kw_50cst_2750rpm": 24.9, "lpm_50cst_3350rpm": 254.6, "kw_50cst_3350rpm": 30.6},
        {"bar": 70.0, "lpm_25cst_2750rpm": 193.2, "kw_25cst_2750rpm": 28.2, "lpm_25cst_3350rpm": 242.5, "kw_25cst_3350rpm": 34.6, "lpm_50cst_2750rpm": 202.8, "kw_50cst_2750rpm": 28.8, "lpm_50cst_3350rpm": 252.1, "kw_50cst_3350rpm": 35.4},
    ]},
    {"code": 'PAP045#4C', "series": 'PAP', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 254.4, "kw_25cst_2750rpm": 6.0, "lpm_25cst_3350rpm": 313.0, "kw_25cst_3350rpm": 7.5, "lpm_50cst_2750rpm": 258.6, "kw_50cst_2750rpm": 6.5, "lpm_50cst_3350rpm": 317.2, "kw_50cst_3350rpm": 8.2},
        {"bar": 20.0, "lpm_25cst_2750rpm": 248.6, "kw_25cst_2750rpm": 10.6, "lpm_25cst_3350rpm": 307.2, "kw_25cst_3350rpm": 13.1, "lpm_50cst_2750rpm": 254.4, "kw_50cst_2750rpm": 11.1, "lpm_50cst_3350rpm": 313.0, "kw_50cst_3350rpm": 13.8},
        {"bar": 30.0, "lpm_25cst_2750rpm": 243.6, "kw_25cst_2750rpm": 15.2, "lpm_25cst_3350rpm": 303.2, "kw_25cst_3350rpm": 18.7, "lpm_50cst_2750rpm": 250.9, "kw_50cst_2750rpm": 15.7, "lpm_50cst_3350rpm": 309.5, "kw_50cst_3350rpm": 19.4},
        {"bar": 40.0, "lpm_25cst_2750rpm": 238.6, "kw_25cst_2750rpm": 19.8, "lpm_25cst_3350rpm": 297.2, "kw_25cst_3350rpm": 24.3, "lpm_50cst_2750rpm": 247.4, "kw_50cst_2750rpm": 20.3, "lpm_50cst_3350rpm": 306.0, "kw_50cst_3350rpm": 25.1},
        {"bar": 50.0, "lpm_25cst_2750rpm": 233.7, "kw_25cst_2750rpm": 24.3, "lpm_25cst_3350rpm": 292.2, "kw_25cst_3350rpm": 29.9, "lpm_50cst_2750rpm": 243.9, "kw_50cst_2750rpm": 25.0, "lpm_50cst_3350rpm": 302.5, "kw_50cst_3350rpm": 30.7},
        {"bar": 60.0, "lpm_25cst_2750rpm": 228.7, "kw_25cst_2750rpm": 28.9, "lpm_25cst_3350rpm": 287.3, "kw_25cst_3350rpm": 35.5, "lpm_50cst_2750rpm": 240.3, "kw_50cst_2750rpm": 29.6, "lpm_50cst_3350rpm": 298.9, "kw_50cst_3350rpm": 36.4},
        {"bar": 70.0, "lpm_25cst_2750rpm": 223.7, "kw_25cst_2750rpm": 33.5, "lpm_25cst_3350rpm": 282.3, "kw_25cst_3350rpm": 41.1, "lpm_50cst_2750rpm": 236.8, "kw_50cst_2750rpm": 34.2, "lpm_50cst_3350rpm": 295.4, "kw_50cst_3350rpm": 42.0},
    ]},
    {"code": 'PAVE020#4B', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 13.3, "kw_25cst_2750rpm": 0.4, "lpm_25cst_3350rpm": 16.9, "kw_25cst_3350rpm": 0.5, "lpm_50cst_2750rpm": 14.2, "kw_50cst_2750rpm": 0.5, "lpm_50cst_3350rpm": 17.7, "kw_50cst_3350rpm": 0.6},
        {"bar": 20.0, "lpm_25cst_2750rpm": 12.1, "kw_25cst_2750rpm": 0.7, "lpm_25cst_3350rpm": 15.7, "kw_25cst_3350rpm": 0.9, "lpm_50cst_2750rpm": 13.3, "kw_50cst_2750rpm": 0.7, "lpm_50cst_3350rpm": 16.9, "kw_50cst_3350rpm": 0.9},
        {"bar": 30.0, "lpm_25cst_2750rpm": 11.1, "kw_25cst_2750rpm": 1.0, "lpm_25cst_3350rpm": 14.6, "kw_25cst_3350rpm": 1.2, "lpm_50cst_2750rpm": 12.6, "kw_50cst_2750rpm": 1.0, "lpm_50cst_3350rpm": 16.1, "kw_50cst_3350rpm": 1.3},
        {"bar": 40.0, "lpm_25cst_2750rpm": 10.0, "kw_25cst_2750rpm": 1.3, "lpm_25cst_3350rpm": 13.6, "kw_25cst_3350rpm": 1.5, "lpm_50cst_2750rpm": 11.9, "kw_50cst_2750rpm": 1.3, "lpm_50cst_3350rpm": 15.4, "kw_50cst_3350rpm": 1.6},
        {"bar": 50.0, "lpm_25cst_2750rpm": 9.0, "kw_25cst_2750rpm": 1.5, "lpm_25cst_3350rpm": 12.5, "kw_25cst_3350rpm": 1.9, "lpm_50cst_2750rpm": 11.1, "kw_50cst_2750rpm": 1.6, "lpm_50cst_3350rpm": 14.7, "kw_50cst_3350rpm": 2.0},
        {"bar": 60.0, "lpm_25cst_2750rpm": 8.0, "kw_25cst_2750rpm": 1.8, "lpm_25cst_3350rpm": 11.5, "kw_25cst_3350rpm": 2.2, "lpm_50cst_2750rpm": 10.4, "kw_50cst_2750rpm": 1.9, "lpm_50cst_3350rpm": 13.9, "kw_50cst_3350rpm": 2.3},
        {"bar": 70.0, "lpm_25cst_2750rpm": 6.9, "kw_25cst_2750rpm": 2.1, "lpm_25cst_3350rpm": 10.5, "kw_25cst_3350rpm": 2.6, "lpm_50cst_2750rpm": 9.7, "kw_50cst_2750rpm": 2.1, "lpm_50cst_3350rpm": 13.2, "kw_50cst_3350rpm": 2.6},
        {"bar": 80.0, "lpm_25cst_2750rpm": 5.9, "kw_25cst_2750rpm": 2.4, "lpm_25cst_3350rpm": 9.4, "kw_25cst_3350rpm": 2.9, "lpm_50cst_2750rpm": 8.9, "kw_50cst_2750rpm": 2.4, "lpm_50cst_3350rpm": 12.5, "kw_50cst_3350rpm": 3.0},
    ]},
    {"code": 'PAVE020#4J', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 8.8, "kw_25cst_2750rpm": 0.3, "lpm_25cst_3350rpm": 11.2, "kw_25cst_3350rpm": 0.4, "lpm_50cst_2750rpm": 9.4, "kw_50cst_2750rpm": 0.3, "lpm_50cst_3350rpm": 11.8, "kw_50cst_3350rpm": 0.4},
        {"bar": 20.0, "lpm_25cst_2750rpm": 8.0, "kw_25cst_2750rpm": 0.5, "lpm_25cst_3350rpm": 10.3, "kw_25cst_3350rpm": 0.6, "lpm_50cst_2750rpm": 8.8, "kw_50cst_2750rpm": 0.5, "lpm_50cst_3350rpm": 11.2, "kw_50cst_3350rpm": 0.6},
        {"bar": 30.0, "lpm_25cst_2750rpm": 7.3, "kw_25cst_2750rpm": 0.6, "lpm_25cst_3350rpm": 9.6, "kw_25cst_3350rpm": 0.8, "lpm_50cst_2750rpm": 8.3, "kw_50cst_2750rpm": 0.7, "lpm_50cst_3350rpm": 10.7, "kw_50cst_3350rpm": 0.9},
        {"bar": 40.0, "lpm_25cst_2750rpm": 6.5, "kw_25cst_2750rpm": 0.8, "lpm_25cst_3350rpm": 8.9, "kw_25cst_3350rpm": 1.0, "lpm_50cst_2750rpm": 7.8, "kw_50cst_2750rpm": 0.9, "lpm_50cst_3350rpm": 10.2, "kw_50cst_3350rpm": 1.1},
        {"bar": 50.0, "lpm_25cst_2750rpm": 5.8, "kw_25cst_2750rpm": 1.0, "lpm_25cst_3350rpm": 8.2, "kw_25cst_3350rpm": 1.3, "lpm_50cst_2750rpm": 7.3, "kw_50cst_2750rpm": 1.1, "lpm_50cst_3350rpm": 9.7, "kw_50cst_3350rpm": 1.3},
        {"bar": 60.0, "lpm_25cst_2750rpm": 5.1, "kw_25cst_2750rpm": 1.2, "lpm_25cst_3350rpm": 7.5, "kw_25cst_3350rpm": 1.5, "lpm_50cst_2750rpm": 6.8, "kw_50cst_2750rpm": 1.2, "lpm_50cst_3350rpm": 9.1, "kw_50cst_3350rpm": 1.5},
        {"bar": 70.0, "lpm_25cst_2750rpm": 4.4, "kw_25cst_2750rpm": 1.4, "lpm_25cst_3350rpm": 6.7, "kw_25cst_3350rpm": 1.7, "lpm_50cst_2750rpm": 6.3, "kw_50cst_2750rpm": 1.4, "lpm_50cst_3350rpm": 8.6, "kw_50cst_3350rpm": 1.8},
        {"bar": 80.0, "lpm_25cst_2750rpm": 3.7, "kw_25cst_2750rpm": 1.6, "lpm_25cst_3350rpm": 6.0, "kw_25cst_3350rpm": 1.9, "lpm_50cst_2750rpm": 5.8, "kw_50cst_2750rpm": 1.6, "lpm_50cst_3350rpm": 8.1, "kw_50cst_3350rpm": 2.0},
    ]},
    {"code": 'PAVE025#4A', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 23.3, "kw_25cst_2750rpm": 0.6, "lpm_25cst_3350rpm": 29.6, "kw_25cst_3350rpm": 0.8, "lpm_50cst_2750rpm": 24.2, "kw_50cst_2750rpm": 0.7, "lpm_50cst_3350rpm": 29.9, "kw_50cst_3350rpm": 0.9},
        {"bar": 20.0, "lpm_25cst_2750rpm": 22.0, "kw_25cst_2750rpm": 1.1, "lpm_25cst_3350rpm": 27.7, "kw_25cst_3350rpm": 1.4, "lpm_50cst_2750rpm": 23.3, "kw_50cst_2750rpm": 1.2, "lpm_50cst_3350rpm": 29.0, "kw_50cst_3350rpm": 1.5},
        {"bar": 30.0, "lpm_25cst_2750rpm": 20.9, "kw_25cst_2750rpm": 1.5, "lpm_25cst_3350rpm": 26.7, "kw_25cst_3350rpm": 1.9, "lpm_50cst_2750rpm": 22.5, "kw_50cst_2750rpm": 1.6, "lpm_50cst_3350rpm": 28.3, "kw_50cst_3350rpm": 2.0},
        {"bar": 40.0, "lpm_25cst_2750rpm": 19.8, "kw_25cst_2750rpm": 2.0, "lpm_25cst_3350rpm": 25.6, "kw_25cst_3350rpm": 2.5, "lpm_50cst_2750rpm": 21.7, "kw_50cst_2750rpm": 2.1, "lpm_50cst_3350rpm": 27.5, "kw_50cst_3350rpm": 2.6},
        {"bar": 50.0, "lpm_25cst_2750rpm": 18.8, "kw_25cst_2750rpm": 2.4, "lpm_25cst_3350rpm": 24.5, "kw_25cst_3350rpm": 3.0, "lpm_50cst_2750rpm": 21.0, "kw_50cst_2750rpm": 2.5, "lpm_50cst_3350rpm": 26.7, "kw_50cst_3350rpm": 3.1},
        {"bar": 60.0, "lpm_25cst_2750rpm": 17.7, "kw_25cst_2750rpm": 2.9, "lpm_25cst_3350rpm": 23.4, "kw_25cst_3350rpm": 3.6, "lpm_50cst_2750rpm": 20.2, "kw_50cst_2750rpm": 3.0, "lpm_50cst_3350rpm": 26.0, "kw_50cst_3350rpm": 3.7},
        {"bar": 70.0, "lpm_25cst_2750rpm": 16.6, "kw_25cst_2750rpm": 3.3, "lpm_25cst_3350rpm": 22.3, "kw_25cst_3350rpm": 4.1, "lpm_50cst_2750rpm": 19.4, "kw_50cst_2750rpm": 3.4, "lpm_50cst_3350rpm": 25.2, "kw_50cst_3350rpm": 4.2},
        {"bar": 80.0, "lpm_25cst_2750rpm": 15.5, "kw_25cst_2750rpm": 3.8, "lpm_25cst_3350rpm": 21.2, "kw_25cst_3350rpm": 4.7, "lpm_50cst_2750rpm": 18.7, "kw_50cst_2750rpm": 3.9, "lpm_50cst_3350rpm": 24.4, "kw_50cst_3350rpm": 4.8},
    ]},
    {"code": 'PAVE025#4B', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 28.2, "kw_25cst_2750rpm": 0.8, "lpm_25cst_3350rpm": 35.2, "kw_25cst_3350rpm": 1.0, "lpm_50cst_2750rpm": 29.4, "kw_50cst_2750rpm": 0.9, "lpm_50cst_3350rpm": 36.5, "kw_50cst_3350rpm": 1.1},
        {"bar": 20.0, "lpm_25cst_2750rpm": 26.3, "kw_25cst_2750rpm": 1.4, "lpm_25cst_3350rpm": 33.4, "kw_25cst_3350rpm": 1.7, "lpm_50cst_2750rpm": 28.2, "kw_50cst_2750rpm": 1.4, "lpm_50cst_3350rpm": 35.2, "kw_50cst_3350rpm": 1.8},
        {"bar": 30.0, "lpm_25cst_2750rpm": 24.8, "kw_25cst_2750rpm": 1.9, "lpm_25cst_3350rpm": 31.9, "kw_25cst_3350rpm": 2.4, "lpm_50cst_2750rpm": 27.1, "kw_50cst_2750rpm": 2.0, "lpm_50cst_3350rpm": 34.2, "kw_50cst_3350rpm": 2.5},
        {"bar": 40.0, "lpm_25cst_2750rpm": 23.2, "kw_25cst_2750rpm": 2.5, "lpm_25cst_3350rpm": 30.3, "kw_25cst_3350rpm": 3.0, "lpm_50cst_2750rpm": 26.0, "kw_50cst_2750rpm": 2.6, "lpm_50cst_3350rpm": 33.1, "kw_50cst_3350rpm": 3.2},
        {"bar": 50.0, "lpm_25cst_2750rpm": 21.7, "kw_25cst_2750rpm": 3.0, "lpm_25cst_3350rpm": 28.8, "kw_25cst_3350rpm": 3.7, "lpm_50cst_2750rpm": 24.9, "kw_50cst_2750rpm": 3.1, "lpm_50cst_3350rpm": 32.0, "kw_50cst_3350rpm": 3.8},
        {"bar": 60.0, "lpm_25cst_2750rpm": 20.1, "kw_25cst_2750rpm": 3.6, "lpm_25cst_3350rpm": 27.2, "kw_25cst_3350rpm": 4.4, "lpm_50cst_2750rpm": 23.8, "kw_50cst_2750rpm": 3.7, "lpm_50cst_3350rpm": 30.9, "kw_50cst_3350rpm": 4.5},
        {"bar": 70.0, "lpm_25cst_2750rpm": 18.6, "kw_25cst_2750rpm": 4.1, "lpm_25cst_3350rpm": 25.7, "kw_25cst_3350rpm": 5.1, "lpm_50cst_2750rpm": 22.7, "kw_50cst_2750rpm": 4.2, "lpm_50cst_3350rpm": 29.8, "kw_50cst_3350rpm": 5.2},
        {"bar": 80.0, "lpm_25cst_2750rpm": 17.0, "kw_25cst_2750rpm": 4.7, "lpm_25cst_3350rpm": 24.1, "kw_25cst_3350rpm": 5.8, "lpm_50cst_2750rpm": 21.6, "kw_50cst_2750rpm": 4.8, "lpm_50cst_3350rpm": 28.7, "kw_50cst_3350rpm": 5.9},
    ]},
    {"code": 'PAVE025#4J', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 19.3, "kw_25cst_2750rpm": 0.5, "lpm_25cst_3350rpm": 24.0, "kw_25cst_3350rpm": 0.7, "lpm_50cst_2750rpm": 20.0, "kw_50cst_2750rpm": 0.6, "lpm_50cst_3350rpm": 24.7, "kw_50cst_3350rpm": 0.7},
        {"bar": 20.0, "lpm_25cst_2750rpm": 18.3, "kw_25cst_2750rpm": 0.9, "lpm_25cst_3350rpm": 23.0, "kw_25cst_3350rpm": 1.0, "lpm_50cst_2750rpm": 19.3, "kw_50cst_2750rpm": 1.1, "lpm_50cst_3350rpm": 24.0, "kw_50cst_3350rpm": 1.2},
        {"bar": 30.0, "lpm_25cst_2750rpm": 17.5, "kw_25cst_2750rpm": 1.3, "lpm_25cst_3350rpm": 22.2, "kw_25cst_3350rpm": 1.6, "lpm_50cst_2750rpm": 18.7, "kw_50cst_2750rpm": 1.3, "lpm_50cst_3350rpm": 23.4, "kw_50cst_3350rpm": 1.7},
        {"bar": 40.0, "lpm_25cst_2750rpm": 16.6, "kw_25cst_2750rpm": 1.6, "lpm_25cst_3350rpm": 21.3, "kw_25cst_3350rpm": 2.0, "lpm_50cst_2750rpm": 18.1, "kw_50cst_2750rpm": 1.7, "lpm_50cst_3350rpm": 22.8, "kw_50cst_3350rpm": 2.1},
        {"bar": 50.0, "lpm_25cst_2750rpm": 15.8, "kw_25cst_2750rpm": 2.0, "lpm_25cst_3350rpm": 20.5, "kw_25cst_3350rpm": 2.5, "lpm_50cst_2750rpm": 17.5, "kw_50cst_2750rpm": 2.1, "lpm_50cst_3350rpm": 22.2, "kw_50cst_3350rpm": 2.6},
        {"bar": 60.0, "lpm_25cst_2750rpm": 14.9, "kw_25cst_2750rpm": 2.4, "lpm_25cst_3350rpm": 19.7, "kw_25cst_3350rpm": 2.9, "lpm_50cst_2750rpm": 16.9, "kw_50cst_2750rpm": 2.5, "lpm_50cst_3350rpm": 21.6, "kw_50cst_3350rpm": 3.0},
        {"bar": 70.0, "lpm_25cst_2750rpm": 14.1, "kw_25cst_2750rpm": 2.8, "lpm_25cst_3350rpm": 18.8, "kw_25cst_3350rpm": 3.4, "lpm_50cst_2750rpm": 16.3, "kw_50cst_2750rpm": 2.8, "lpm_50cst_3350rpm": 21.0, "kw_50cst_3350rpm": 3.5},
        {"bar": 80.0, "lpm_25cst_2750rpm": 13.2, "kw_25cst_2750rpm": 3.1, "lpm_25cst_3350rpm": 18.0, "kw_25cst_3350rpm": 3.8, "lpm_50cst_2750rpm": 15.7, "kw_50cst_2750rpm": 3.2, "lpm_50cst_3350rpm": 20.4, "kw_50cst_3350rpm": 3.9},
    ]},
    {"code": 'PAVE025#4K', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 16.9, "kw_25cst_2750rpm": 0.5, "lpm_25cst_3350rpm": 21.2, "kw_25cst_3350rpm": 0.6, "lpm_50cst_2750rpm": 17.6, "kw_50cst_2750rpm": 0.5, "lpm_50cst_3350rpm": 21.9, "kw_50cst_3350rpm": 0.7},
        {"bar": 20.0, "lpm_25cst_2750rpm": 15.9, "kw_25cst_2750rpm": 0.8, "lpm_25cst_3350rpm": 20.2, "kw_25cst_3350rpm": 1.0, "lpm_50cst_2750rpm": 16.9, "kw_50cst_2750rpm": 0.9, "lpm_50cst_3350rpm": 21.2, "kw_50cst_3350rpm": 1.1},
        {"bar": 30.0, "lpm_25cst_2750rpm": 15.1, "kw_25cst_2750rpm": 1.1, "lpm_25cst_3350rpm": 19.3, "kw_25cst_3350rpm": 1.4, "lpm_50cst_2750rpm": 16.3, "kw_50cst_2750rpm": 1.2, "lpm_50cst_3350rpm": 20.6, "kw_50cst_3350rpm": 1.5},
        {"bar": 40.0, "lpm_25cst_2750rpm": 14.2, "kw_25cst_2750rpm": 1.5, "lpm_25cst_3350rpm": 18.4, "kw_25cst_3350rpm": 1.8, "lpm_50cst_2750rpm": 15.7, "kw_50cst_2750rpm": 1.5, "lpm_50cst_3350rpm": 19.9, "kw_50cst_3350rpm": 1.9},
        {"bar": 50.0, "lpm_25cst_2750rpm": 13.3, "kw_25cst_2750rpm": 1.8, "lpm_25cst_3350rpm": 17.6, "kw_25cst_3350rpm": 2.2, "lpm_50cst_2750rpm": 15.1, "kw_50cst_2750rpm": 1.9, "lpm_50cst_3350rpm": 19.3, "kw_50cst_3350rpm": 2.3},
        {"bar": 60.0, "lpm_25cst_2750rpm": 12.5, "kw_25cst_2750rpm": 2.1, "lpm_25cst_3350rpm": 16.7, "kw_25cst_3350rpm": 2.6, "lpm_50cst_2750rpm": 14.5, "kw_50cst_2750rpm": 2.2, "lpm_50cst_3350rpm": 18.7, "kw_50cst_3350rpm": 2.7},
        {"bar": 70.0, "lpm_25cst_2750rpm": 11.6, "kw_25cst_2750rpm": 2.5, "lpm_25cst_3350rpm": 15.9, "kw_25cst_3350rpm": 3.0, "lpm_50cst_2750rpm": 13.9, "kw_50cst_2750rpm": 2.5, "lpm_50cst_3350rpm": 18.1, "kw_50cst_3350rpm": 3.1},
        {"bar": 80.0, "lpm_25cst_2750rpm": 10.8, "kw_25cst_2750rpm": 2.8, "lpm_25cst_3350rpm": 15.0, "kw_25cst_3350rpm": 3.4, "lpm_50cst_2750rpm": 13.3, "kw_50cst_2750rpm": 2.9, "lpm_50cst_3350rpm": 17.5, "kw_50cst_3350rpm": 3.5},
    ]},
    {"code": 'PAVE025#6C', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 35.2, "kw_25cst_2750rpm": 0.9, "lpm_25cst_3350rpm": 43.6, "kw_25cst_3350rpm": 1.2, "lpm_50cst_2750rpm": 36.2, "kw_50cst_2750rpm": 1.0, "lpm_50cst_3350rpm": 44.7, "kw_50cst_3350rpm": 1.3},
        {"bar": 20.0, "lpm_25cst_2750rpm": 33.7, "kw_25cst_2750rpm": 1.6, "lpm_25cst_3350rpm": 42.2, "kw_25cst_3350rpm": 2.0, "lpm_50cst_2750rpm": 35.2, "kw_50cst_2750rpm": 1.7, "lpm_50cst_3350rpm": 43.6, "kw_50cst_3350rpm": 2.1},
        {"bar": 30.0, "lpm_25cst_2750rpm": 32.4, "kw_25cst_2750rpm": 2.3, "lpm_25cst_3350rpm": 40.9, "kw_25cst_3350rpm": 2.8, "lpm_50cst_2750rpm": 34.3, "kw_50cst_2750rpm": 2.4, "lpm_50cst_3350rpm": 42.7, "kw_50cst_3350rpm": 3.0},
        {"bar": 40.0, "lpm_25cst_2750rpm": 31.2, "kw_25cst_2750rpm": 2.9, "lpm_25cst_3350rpm": 39.6, "kw_25cst_3350rpm": 3.6, "lpm_50cst_2750rpm": 33.4, "kw_50cst_2750rpm": 3.0, "lpm_50cst_3350rpm": 41.9, "kw_50cst_3350rpm": 3.8},
        {"bar": 50.0, "lpm_25cst_2750rpm": 29.9, "kw_25cst_2750rpm": 3.6, "lpm_25cst_3350rpm": 38.4, "kw_25cst_3350rpm": 4.4, "lpm_50cst_2750rpm": 32.5, "kw_50cst_2750rpm": 3.7, "lpm_50cst_3350rpm": 41.0, "kw_50cst_3350rpm": 4.6},
        {"bar": 60.0, "lpm_25cst_2750rpm": 28.7, "kw_25cst_2750rpm": 4.3, "lpm_25cst_3350rpm": 37.1, "kw_25cst_3350rpm": 5.2, "lpm_50cst_2750rpm": 31.6, "kw_50cst_2750rpm": 4.4, "lpm_50cst_3350rpm": 40.1, "kw_50cst_3350rpm": 5.4},
        {"bar": 70.0, "lpm_25cst_2750rpm": 27.4, "kw_25cst_2750rpm": 4.9, "lpm_25cst_3350rpm": 35.9, "kw_25cst_3350rpm": 6.0, "lpm_50cst_2750rpm": 30.7, "kw_50cst_2750rpm": 5.0, "lpm_50cst_3350rpm": 39.2, "kw_50cst_3350rpm": 6.2},
    ]},
    {"code": 'PAVE029#6A', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 39.9, "kw_25cst_2750rpm": 1.0, "lpm_25cst_3350rpm": 49.5, "kw_25cst_3350rpm": 1.3, "lpm_50cst_2750rpm": 41.1, "kw_50cst_2750rpm": 1.1, "lpm_50cst_3350rpm": 50.6, "kw_50cst_3350rpm": 1.4},
        {"bar": 20.0, "lpm_25cst_2750rpm": 38.3, "kw_25cst_2750rpm": 1.8, "lpm_25cst_3350rpm": 47.9, "kw_25cst_3350rpm": 2.2, "lpm_50cst_2750rpm": 39.9, "kw_50cst_2750rpm": 1.9, "lpm_50cst_3350rpm": 49.5, "kw_50cst_3350rpm": 2.4},
        {"bar": 30.0, "lpm_25cst_2750rpm": 37.0, "kw_25cst_2750rpm": 2.5, "lpm_25cst_3350rpm": 46.5, "kw_25cst_3350rpm": 3.1, "lpm_50cst_2750rpm": 39.0, "kw_50cst_2750rpm": 2.7, "lpm_50cst_3350rpm": 48.5, "kw_50cst_3350rpm": 3.3},
        {"bar": 40.0, "lpm_25cst_2750rpm": 35.6, "kw_25cst_2750rpm": 3.3, "lpm_25cst_3350rpm": 45.2, "kw_25cst_3350rpm": 4.0, "lpm_50cst_2750rpm": 38.0, "kw_50cst_2750rpm": 3.4, "lpm_50cst_3350rpm": 47.6, "kw_50cst_3350rpm": 4.2},
        {"bar": 50.0, "lpm_25cst_2750rpm": 34.2, "kw_25cst_2750rpm": 4.0, "lpm_25cst_3350rpm": 43.8, "kw_25cst_3350rpm": 5.0, "lpm_50cst_2750rpm": 37.0, "kw_50cst_2750rpm": 4.2, "lpm_50cst_3350rpm": 46.6, "kw_50cst_3350rpm": 5.1},
        {"bar": 60.0, "lpm_25cst_2750rpm": 32.9, "kw_25cst_2750rpm": 4.8, "lpm_25cst_3350rpm": 42.4, "kw_25cst_3350rpm": 5.9, "lpm_50cst_2750rpm": 36.1, "kw_50cst_2750rpm": 4.9, "lpm_50cst_3350rpm": 45.6, "kw_50cst_3350rpm": 6.0},
        {"bar": 70.0, "lpm_25cst_2750rpm": 31.5, "kw_25cst_2750rpm": 5.5, "lpm_25cst_3350rpm": 41.1, "kw_25cst_3350rpm": 6.8, "lpm_50cst_2750rpm": 35.1, "kw_50cst_2750rpm": 5.7, "lpm_50cst_3350rpm": 44.7, "kw_50cst_3350rpm": 7.0},
    ]},
    {"code": 'PAVE029#6B', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 47.8, "kw_25cst_2750rpm": 1.2, "lpm_25cst_3350rpm": 59.1, "kw_25cst_3350rpm": 1.6, "lpm_50cst_2750rpm": 49.0, "kw_50cst_2750rpm": 1.4, "lpm_50cst_3350rpm": 60.4, "kw_50cst_3350rpm": 1.7},
        {"bar": 20.0, "lpm_25cst_2750rpm": 46.0, "kw_25cst_2750rpm": 2.1, "lpm_25cst_3350rpm": 57.3, "kw_25cst_3350rpm": 2.6, "lpm_50cst_2750rpm": 47.8, "kw_50cst_2750rpm": 2.3, "lpm_50cst_3350rpm": 59.1, "kw_50cst_3350rpm": 2.8},
        {"bar": 30.0, "lpm_25cst_2750rpm": 44.4, "kw_25cst_2750rpm": 3.0, "lpm_25cst_3350rpm": 55.8, "kw_25cst_3350rpm": 3.7, "lpm_50cst_2750rpm": 46.7, "kw_50cst_2750rpm": 3.2, "lpm_50cst_3350rpm": 58.1, "kw_50cst_3350rpm": 3.9},
        {"bar": 40.0, "lpm_25cst_2750rpm": 42.9, "kw_25cst_2750rpm": 3.9, "lpm_25cst_3350rpm": 54.3, "kw_25cst_3350rpm": 4.8, "lpm_50cst_2750rpm": 45.6, "kw_50cst_2750rpm": 4.1, "lpm_50cst_3350rpm": 57.0, "kw_50cst_3350rpm": 5.0},
        {"bar": 50.0, "lpm_25cst_2750rpm": 41.4, "kw_25cst_2750rpm": 4.8, "lpm_25cst_3350rpm": 52.7, "kw_25cst_3350rpm": 5.9, "lpm_50cst_2750rpm": 44.5, "kw_50cst_2750rpm": 4.9, "lpm_50cst_3350rpm": 55.9, "kw_50cst_3350rpm": 6.1},
        {"bar": 60.0, "lpm_25cst_2750rpm": 39.8, "kw_25cst_2750rpm": 5.7, "lpm_25cst_3350rpm": 51.2, "kw_25cst_3350rpm": 7.0, "lpm_50cst_2750rpm": 43.4, "kw_50cst_2750rpm": 5.8, "lpm_50cst_3350rpm": 54.8, "kw_50cst_3350rpm": 7.2},
        {"bar": 70.0, "lpm_25cst_2750rpm": 38.3, "kw_25cst_2750rpm": 6.6, "lpm_25cst_3350rpm": 49.7, "kw_25cst_3350rpm": 8.1, "lpm_50cst_2750rpm": 42.3, "kw_50cst_2750rpm": 6.7, "lpm_50cst_3350rpm": 53.7, "kw_50cst_3350rpm": 8.3},
    ]},
    {"code": 'PAVE032#4A', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 56.1, "kw_25cst_2750rpm": 1.4, "lpm_25cst_3350rpm": 69.4, "kw_25cst_3350rpm": 1.8, "lpm_50cst_2750rpm": 57.5, "kw_50cst_2750rpm": 1.6, "lpm_50cst_3350rpm": 70.8, "kw_50cst_3350rpm": 2.0},
        {"bar": 20.0, "lpm_25cst_2750rpm": 54.1, "kw_25cst_2750rpm": 2.5, "lpm_25cst_3350rpm": 67.4, "kw_25cst_3350rpm": 3.1, "lpm_50cst_2750rpm": 56.1, "kw_50cst_2750rpm": 2.6, "lpm_50cst_3350rpm": 69.4, "kw_50cst_3350rpm": 3.2},
        {"bar": 30.0, "lpm_25cst_2750rpm": 52.4, "kw_25cst_2750rpm": 3.5, "lpm_25cst_3350rpm": 65.7, "kw_25cst_3350rpm": 4.3, "lpm_50cst_2750rpm": 54.9, "kw_50cst_2750rpm": 3.7, "lpm_50cst_3350rpm": 68.2, "kw_50cst_3350rpm": 4.5},
        {"bar": 40.0, "lpm_25cst_2750rpm": 50.7, "kw_25cst_2750rpm": 4.5, "lpm_25cst_3350rpm": 64.0, "kw_25cst_3350rpm": 5.6, "lpm_50cst_2750rpm": 53.7, "kw_50cst_2750rpm": 4.7, "lpm_50cst_3350rpm": 67.0, "kw_50cst_3350rpm": 5.8},
        {"bar": 50.0, "lpm_25cst_2750rpm": 49.0, "kw_25cst_2750rpm": 5.6, "lpm_25cst_3350rpm": 62.3, "kw_25cst_3350rpm": 6.9, "lpm_50cst_2750rpm": 52.5, "kw_50cst_2750rpm": 5.8, "lpm_50cst_3350rpm": 65.8, "kw_50cst_3350rpm": 7.1},
        {"bar": 60.0, "lpm_25cst_2750rpm": 47.3, "kw_25cst_2750rpm": 6.6, "lpm_25cst_3350rpm": 60.6, "kw_25cst_3350rpm": 8.1, "lpm_50cst_2750rpm": 51.3, "kw_50cst_2750rpm": 6.8, "lpm_50cst_3350rpm": 64.6, "kw_50cst_3350rpm": 8.4},
        {"bar": 70.0, "lpm_25cst_2750rpm": 45.6, "kw_25cst_2750rpm": 7.7, "lpm_25cst_3350rpm": 58.9, "kw_25cst_3350rpm": 9.4, "lpm_50cst_2750rpm": 50.1, "kw_50cst_2750rpm": 7.8, "lpm_50cst_3350rpm": 63.4, "kw_50cst_3350rpm": 9.7},
    ]},
    {"code": 'PAVE032#4B', "series": 'PAVE', "curve": [
        {"bar": 10.0, "lpm_25cst_2750rpm": 74.8, "kw_25cst_2750rpm": 1.9, "lpm_25cst_3350rpm": 92.5, "kw_25cst_3350rpm": 2.4, "lpm_50cst_2750rpm": 76.7, "kw_50cst_2750rpm": 2.1, "lpm_50cst_3350rpm": 94.4, "kw_50cst_3350rpm": 2.6},
        {"bar": 20.0, "lpm_25cst_2750rpm": 72.1, "kw_25cst_2750rpm": 3.3, "lpm_25cst_3350rpm": 89.9, "kw_25cst_3350rpm": 4.1, "lpm_50cst_2750rpm": 74.8, "kw_50cst_2750rpm": 3.5, "lpm_50cst_3350rpm": 92.5, "kw_50cst_3350rpm": 4.3},
        {"bar": 30.0, "lpm_25cst_2750rpm": 69.9, "kw_25cst_2750rpm": 4.7, "lpm_25cst_3350rpm": 87.6, "kw_25cst_3350rpm": 5.8, "lpm_50cst_2750rpm": 73.2, "kw_50cst_2750rpm": 4.9, "lpm_50cst_3350rpm": 90.9, "kw_50cst_3350rpm": 6.0},
        {"bar": 40.0, "lpm_25cst_2750rpm": 67.6, "kw_25cst_2750rpm": 6.1, "lpm_25cst_3350rpm": 85.3, "kw_25cst_3350rpm": 7.5, "lpm_50cst_2750rpm": 71.6, "kw_50cst_2750rpm": 6.3, "lpm_50cst_3350rpm": 89.3, "kw_50cst_3350rpm": 7.7},
        {"bar": 50.0, "lpm_25cst_2750rpm": 65.3, "kw_25cst_2750rpm": 7.5, "lpm_25cst_3350rpm": 83.1, "kw_25cst_3350rpm": 9.2, "lpm_50cst_2750rpm": 70.0, "kw_50cst_2750rpm": 7.7, "lpm_50cst_3350rpm": 87.7, "kw_50cst_3350rpm": 9.5},
        {"bar": 60.0, "lpm_25cst_2750rpm": 63.1, "kw_25cst_2750rpm": 8.8, "lpm_25cst_3350rpm": 80.8, "kw_25cst_3350rpm": 10.9, "lpm_50cst_2750rpm": 68.4, "kw_50cst_2750rpm": 9.1, "lpm_50cst_3350rpm": 86.1, "kw_50cst_3350rpm": 11.2},
        {"bar": 70.0, "lpm_25cst_2750rpm": 60.8, "kw_25cst_2750rpm": 10.2, "lpm_25cst_3350rpm": 78.5, "kw_25cst_3350rpm": 12.6, "lpm_50cst_2750rpm": 66.8, "kw_50cst_2750rpm": 10.5, "lpm_50cst_3350rpm": 84.5, "kw_50cst_3350rpm": 12.9},
    ]},
]


def find(code: str) -> dict | None:
    code = code.strip().upper()
    for p in PUMPS:
        if p["code"].upper() == code:
            return p
    return None


def _flow_in_row(row: dict, rpm: float, cst: float) -> float:
    c = max(25.0, min(50.0, float(cst)))
    f25_2750, f25_3350 = row["lpm_25cst_2750rpm"], row["lpm_25cst_3350rpm"]
    f50_2750, f50_3350 = row["lpm_50cst_2750rpm"], row["lpm_50cst_3350rpm"]
    q25 = f25_2750 + (f25_3350 - f25_2750) * (rpm - 2750) / (3350 - 2750)
    q50 = f50_2750 + (f50_3350 - f50_2750) * (rpm - 2750) / (3350 - 2750)
    if c <= 25.0:
        return q25
    if c >= 50.0:
        return q50
    return q25 + (q50 - q25) * (c - 25.0) / 25.0


def flow_at_rpm(code: str, rpm: float, cst: int = 50) -> float | None:
    """Flow (L/min) at `rpm`, at the catalogue's 10 bar reference row.

    Kept for backward compatibility with the UI's "suggest installation
    flow" calculator, which deliberately stays anchored at 10 bar (see its
    own explain text) -- actual runtime pressure compensation uses
    flow_at() / pressure_correction_factor() below instead, against the
    live-measured pressure.
    """
    return flow_at(code, rpm, 10.0, cst)


def flow_at(code: str, rpm: float, pressure_bar: float, cst: float = 50.0) -> float | None:
    """Estimate flow (L/min) at a given pump shaft speed, pressure, and viscosity (cSt).

    Interpolates along rpm (2750/3350), viscosity (25..50 cSt), and pressure.
    """
    p = find(code)
    if p is None:
        return None
    curve = p["curve"]
    bar = max(curve[0]["bar"], min(curve[-1]["bar"], pressure_bar))

    lo, hi = curve[0], curve[-1]
    for a, b in zip(curve, curve[1:]):
        if a["bar"] <= bar <= b["bar"]:
            lo, hi = a, b
            break

    flow_lo = _flow_in_row(lo, rpm, cst)
    if hi["bar"] == lo["bar"]:
        return flow_lo
    flow_hi = _flow_in_row(hi, rpm, cst)
    frac = (bar - lo["bar"]) / (hi["bar"] - lo["bar"])
    return flow_lo + (flow_hi - flow_lo) * frac


def pressure_correction_factor(code: str, rpm: float, pressure_bar: float,
                                cst: float = 50.0, reference_bar: float = 10.0) -> float:
    """How much to scale up a Hz command computed at `reference_bar` (the
    bar the UI's flow suggestion is anchored to) to still deliver the same
    flow at the real, live `pressure_bar`.

    >1.0 at higher-than-reference pressure (pump delivers less per
    revolution, so needs to spin faster for the same flow); <1.0 below it.
    Falls back to 1.0 (no correction) on any missing/invalid data -- e.g.
    `pressure_bar` from a disconnected sensor (io/adc.py's own `bar <= 0`
    check flags that same condition as "invalid", logging a warning; a
    disconnected sensor on this installation currently reads around -25
    bar from raw=0, but that's this site's calibration offset, not a
    fixed sentinel) must never be allowed to silently distort the speed
    command.
    """
    if pressure_bar is None or pressure_bar <= 0:
        return 1.0
    f_ref = flow_at(code, rpm, reference_bar, cst)
    f_now = flow_at(code, rpm, pressure_bar, cst)
    if not f_ref or not f_now or f_now <= 0:
        return 1.0
    return f_ref / f_now
