"""Y20, idealized periodic RL load. SI units. No actuator or bus access."""
import argparse
import csv
import math
import sys


def moments(start, final, tau, duration):
    """Return integrals of current and current squared for one interval."""
    delta = start - final
    a = -math.expm1(-duration / tau)
    b = -math.expm1(-2 * duration / tau)
    first = final * duration + delta * tau * a
    second = final**2 * duration + 2 * final * delta * tau * a + delta**2 * tau * b / 2
    return first, max(0., second)


def simulate(v, r, inductance, hz, duty, rds=.025, shunt=.05, vf=.65):
    if not all(math.isfinite(x) and x > 0 for x in (v, r, inductance, hz, rds, shunt, vf)):
        raise ValueError("Expected finite positive circuit parameters")
    if not 0 <= duty <= 1:
        raise ValueError("Duty cycle must be between 0 and 1")
    on, off = duty / hz, (1 - duty) / hz
    ron = r + rds + shunt
    t1, t2 = inductance / ron, inductance / r
    i1, i2 = v / ron, -vf / r
    # Periodic fixed point, clamped at zero when the diode stops conducting.
    a = -math.expm1(-on / t1)
    b = -math.expm1(-off / t2)
    valley = max(0., (i1 * a * (1 - b) + i2 * b) / (a + b - a * b))
    peak = valley + (i1 - valley) * a
    freewheel = min(off, t2 * math.log1p(peak / -i2))
    q1, m1 = moments(valley, i1, t1, on)
    q2, m2 = moments(peak, i2, t2, freewheel)
    return dict(peak_a=peak, valley_a=valley, mean_coil_a=(q1 + q2) * hz,
                mean_shunt_a=q1 * hz, rms_coil_a=math.sqrt((m1 + m2) * hz),
                shunt_w=m1 * hz * shunt, fet_conduction_w=m1 * hz * rds,
                diode_w=q2 * hz * vf, coil_w=(m1 + m2) * hz * r,
                two_channel_supply_w=2 * v * q1 * hz)


def check():
    for d in (0, .01, .25, .5, .9, 1):
        for hz in (50, 180, 1500):
            m = simulate(24, 9.6, .04, hz, d)
            loss = sum(m[k] for k in ("shunt_w", "fet_conduction_w", "diode_w", "coil_w"))
            assert math.isclose(m["two_channel_supply_w"], 2 * loss, abs_tol=1e-8)
            assert m["mean_shunt_a"] <= m["mean_coil_a"] + 1e-9
            assert m["valley_a"] <= m["peak_a"] + 1e-9
    assert math.isclose(simulate(24, 9.6, .04, 180, 1)["peak_a"], 24/9.675)
    assert simulate(24, 9.6, .04, 50, .01)["valley_a"] == 0
    assert simulate(24, 9.6, .04, 180, 0)["peak_a"] == 0


if __name__ == "__main__":
    check()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ohm", type=float, required=True)
    parser.add_argument("--mh", type=float, required=True)
    parser.add_argument("--hz", type=float, default=180.)
    parser.add_argument("--volts", type=float, default=24.)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    for pct in range(0, 101, 5):
        values = simulate(args.volts, args.ohm, args.mh/1000, args.hz, pct/100)
        if not pct:
            writer.writerow(["volts","ohm","mH","Hz","duty_pct",*values])
        writer.writerow([args.volts,args.ohm,args.mh,args.hz,pct,*[round(x, 5) for x in values.values()]])
