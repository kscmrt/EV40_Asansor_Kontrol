"""Mornsun B_S-2WR3 (B2412S-2WR3) SIP footprint + simple 3D model.

Datasheet: mornsun-power.com B_S-2WR3.pdf (rev 2026.09.01-A/8):
  pins 1 Vin, 2 GND, 4 0V, 6 +Vo on a 2.54 mm grid (positions 3 and 5 not
  fitted) -> x = 0, 2.54, 7.62, 12.70 mm; hole 1.0 mm; pin 1 is 2.21 mm from
  the body end; body 19.65 x 7.05 x 10.16 mm. The 5.08 mm gap between pins 2
  and 4 is where the board's isolation strip passes.
The pin row's position across the 7.05 mm body width is not dimensioned in
the text we have; it is drawn centred (check against the part before the
enclosure is final).

  python dcdc_footprint.py   (any Python 3; no KiCad needed)
"""
from __future__ import annotations

import pathlib

from pi_model import _Step

HERE = pathlib.Path(__file__).resolve().parent
NAME = "Mornsun_B_S-2WR3_SIP"
PINS = {1: 0.0, 2: 2.54, 4: 7.62, 6: 12.70}
X0, X1 = -2.21, -2.21 + 19.65
Y0, Y1 = -7.05 / 2, 7.05 / 2
HGT = 10.16
BLACK = (0.08, 0.08, 0.08)
METAL = (0.75, 0.75, 0.78)


def footprint() -> str:
    def rect(layer, x0, y0, x1, y1, w):
        return (f'  (fp_rect (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) '
                f'(stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))\n')
    out = [f'(footprint "{NAME}" (version 20240108) (generator "dcdc_footprint.py")\n',
           '  (layer "F.Cu")\n',
           '  (descr "Mornsun B_S-2WR3 2 W isolated DC-DC, SIP, pins 1,2,4,6")\n',
           '  (attr through_hole)\n',
           f'  (property "Reference" "PS1" (at {X0:.2f} {Y0 - 1.2:.2f} 0) (layer "F.SilkS") '
           '(effects (font (size 0.8 0.8) (thickness 0.12)) (justify left)))\n',
           f'  (property "Value" "{NAME}" (at 5 {Y1 + 1.2:.2f} 0) (layer "F.Fab") '
           '(effects (font (size 0.8 0.8) (thickness 0.12))))\n',
           rect("F.SilkS", X0 - 0.12, Y0 - 0.12, X1 + 0.12, Y1 + 0.12, 0.12),
           rect("F.Fab", X0, Y0, X1, Y1, 0.1),
           rect("F.CrtYd", X0 - 0.5, Y0 - 0.5, X1 + 0.5, Y1 + 0.5, 0.05)]
    for num, x in PINS.items():
        shape = "rect" if num == 1 else "circle"
        out.append(f'  (pad "{num}" thru_hole {shape} (at {x:.2f} 0) (size 1.8 1.8) (drill 1.0) '
                   '(layers "*.Cu" "*.Mask"))\n')
    out.append(f'  (model "${{KIPRJMOD}}/3d/{NAME}.wrl" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) '
               '(rotate (xyz 0 0 0)))\n)\n')
    return "".join(out)


def boxes():
    yield (X0, X1, Y0, Y1, 0.5, HGT, BLACK)                     # body (0.5 mm standoff)
    for x in PINS.values():
        yield (x - 0.25, x + 0.25, -0.25, 0.25, -3.0, 0.5, METAL)


def write_models(out_dir: pathlib.Path) -> None:
    s = 1 / 2.54
    wrl = ["#VRML V2.0 utf8"]
    for x0, x1, y0, y1, z0, z1, c in boxes():
        wrl.append(
            f"Transform {{ translation {(x0 + x1) / 2 * s:.4f} {-(y0 + y1) / 2 * s:.4f} {(z0 + z1) / 2 * s:.4f} "
            f"children [ Shape {{ appearance Appearance {{ material Material {{ diffuseColor {c[0]} {c[1]} {c[2]} }} }} "
            f"geometry Box {{ size {(x1 - x0) * s:.4f} {(y1 - y0) * s:.4f} {(z1 - z0) * s:.4f} }} }} ] }}")
    (out_dir / f"{NAME}.wrl").write_text("\n".join(wrl) + "\n", encoding="utf-8")
    w = _Step()
    solids = [(w.box((x0, -y1, z0), (x1, -y0, z1)), c) for x0, x1, y0, y1, z0, z1, c in boxes()]
    w.write(out_dir / f"{NAME}.step", solids, NAME)


if __name__ == "__main__":
    lib = HERE / "ev40.pretty"
    lib.mkdir(exist_ok=True)
    (lib / f"{NAME}.kicad_mod").write_text(footprint(), encoding="utf-8")
    (HERE / "3d").mkdir(exist_ok=True)
    write_models(HERE / "3d")
    print("yazıldı:", lib / f"{NAME}.kicad_mod", "ve 3d/" + NAME + ".wrl/.step")
