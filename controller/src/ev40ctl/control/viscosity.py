"""Oil viscosity-vs-temperature model.

This IS a confirmed port, not an approximation: disassembling pro-hydro's
Oil::getViscosity(double) and the taccent() helper it calls showed the
standard ASTM D341 / Walther two-constant viscosity-temperature equation:

    log10(log10(cSt + 0.7)) = A - B * log10(T_celsius + 273.15)
    => cSt = 10^(10^(A - B*log10(T + 273.15))) - 0.7

with the exact constant 0.7 and 273.15 read directly out of the binary's
literal pool, and A/B coming from Oil's own two stored fields (which your
parameters.txt already has: "viscosity = 9.36378 3.66229" -> A=9.36378,
B=3.66229).
"""
from __future__ import annotations

import math


def viscosity_cst(temp_c: float, a: float, b: float) -> float:
    """Kinematic viscosity in cSt at temp_c, via the Walther equation."""
    t_accent = math.log10(temp_c + 273.15)
    exponent = a - b * t_accent
    return 10 ** (10 ** exponent) - 0.7
