"""Basitleştirilmiş Raspberry Pi Zero 2 W 3B modeli (yalnızca görsel/kutu ölçüsü).

Çıktı: pcb/3d/pi_zero2w.wrl (renkli, KiCad görüntü için) ve
pcb/3d/pi_zero2w.step (STEP/GLB dışa aktarımı için, `--subst-models` ile).

Model, J1 (2x20 dişi soket) ayak izinin kütüphane koordinatlarında
çizilir: pin 1 (0, 0), pin 2 (-2.54, 0), pin 3 (0, +2.54); z = karttan
uzaklık. J1 kartın ALT yüzünde olduğu için KiCad modeli aşağı çevirir:
Pi kartın altında, bileşen yüzü yukarı (karta dönük) durur.

Pi'nin kendi koordinatları (mm): x pin sırası boyunca (65), y başlık
kenarından port kenarına (30), z Pi PCB altından yukarı. Pin 1 (8.37, 4.77).
Dönüşüm: fx = py - 4.77, fy = px - 8.37, fz = Z_TOP - pz.

Ölçüler Pi Zero mekanik çiziminden yaklaşık alınmıştır; bileşen yerleri
temsilidir.

  python pi_model.py   -> 3d/pi_zero2w.wrl ve 3d/pi_zero2w.step
  (aynı çalıştırma .step de yazar; CAD çekirdeği gerekmez)
"""
import pathlib
import sys

OUT = pathlib.Path(__file__).resolve().parent / "3d"
SOCKET_H = 8.5      # PinSocket_2x20 yüksekliği
HEADER_H = 2.5      # Pi üstündeki erkek başlığın plastik gövdesi
PCB_T = 1.4
Z_TOP = SOCKET_H + HEADER_H + PCB_T   # Pi PCB alt yüzünün karttan uzaklığı

GREEN = (0.05, 0.45, 0.15)
METAL = (0.75, 0.75, 0.78)
BLACK = (0.08, 0.08, 0.08)
GOLD = (0.85, 0.65, 0.2)
WHITE = (0.9, 0.9, 0.85)

# (ad, x0, y0, z0, dx, dy, dz, renk) -- Pi koordinatlarında, z0 Pi PCB altından
BOXES = [
    ("pcb", 0, 0, 0, 65, 30, PCB_T, GREEN),
    ("soc_RP3A0", 26, 9, PCB_T, 14, 14, 1.2, BLACK),
    ("hdmi_mini", 6.8, 23, PCB_T, 11.2, 7.5, 3.3, METAL),
    ("usb_data", 37.4, 24.6, PCB_T, 8.0, 5.6, 2.6, METAL),
    ("usb_pwr", 50.0, 24.6, PCB_T, 8.0, 5.6, 2.6, METAL),
    ("microsd", -1.5, 10.5, -1.4, 13.0, 12.0, 1.4, METAL),   # alt yüzde
    ("camera", 61.0, 6.5, PCB_T, 4.5, 17.0, 1.2, WHITE),
    ("wifi_shield", 44, 10, PCB_T, 10, 8, 1.4, METAL),
    ("header_body", 8.37 - 1.27, 2.23 - 1.27, PCB_T, 50.8, 5.08, HEADER_H, BLACK),
]
# başlık pinleri (sokete giren kısım)
for i in range(20):
    for py in (4.77, 2.23):
        BOXES.append((f"pin", 8.37 + i * 2.54 - 0.32, py - 0.32, PCB_T + HEADER_H,
                      0.64, 0.64, 6.0, GOLD))


def to_fp(px, py, pz):
    return py - 4.77, px - 8.37, Z_TOP - pz


def fp_box(b):
    _n, x0, y0, z0, dx, dy, dz, col = b
    xs = sorted(to_fp(x, 0, 0)[1] for x in (x0, x0 + dx))     # fy
    ys = sorted(to_fp(0, y, 0)[0] for y in (y0, y0 + dy))     # fx
    zs = sorted(to_fp(0, 0, z)[2] for z in (z0, z0 + dz))
    # (fx aralığı, fy aralığı, fz aralığı)
    return (ys, xs, zs, col)


def write_wrl():
    # KiCad VRML birimi: 1 birim = 0.1 inç = 2.54 mm
    s = 1 / 2.54
    out = ["#VRML V2.0 utf8"]
    for b in BOXES:
        (x0, x1), (y0, y1), (z0, z1), c = fp_box(b)
        out.append(
            f"Transform {{ translation {(x0 + x1) / 2 * s:.4f} {-(y0 + y1) / 2 * s:.4f} {(z0 + z1) / 2 * s:.4f} "
            f"children [ Shape {{ appearance Appearance {{ material Material {{ diffuseColor {c[0]} {c[1]} {c[2]} "
            f"shininess 0.3 }} }} geometry Box {{ size {(x1 - x0) * s:.4f} {(y1 - y0) * s:.4f} {(z1 - z0) * s:.4f} }} }} ] }}")
    OUT.mkdir(exist_ok=True)
    (OUT / "pi_zero2w.wrl").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("yazıldı:", OUT / "pi_zero2w.wrl")


class _Step:
    """Kutu katılarından renkli AP214 STEP yazan küçük yazıcı (CAD çekirdeği gerekmez)."""

    # Her yüz: köşe sırası (dışarıdan bakınca saat yönünün tersi), bit = (x, y, z)
    FACES = [((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)),
             ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)),
             ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
             ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
             ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
             ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1))]

    def __init__(self):
        self.lines: list[str] = []

    def add(self, text: str) -> int:
        self.lines.append(text)
        return len(self.lines)

    def pt(self, p):
        return self.add(f"CARTESIAN_POINT('',({p[0]:.4f},{p[1]:.4f},{p[2]:.4f}))")

    def dir(self, d):
        return self.add(f"DIRECTION('',({d[0]:.6f},{d[1]:.6f},{d[2]:.6f}))")

    def box(self, lo, hi) -> int:
        def corner(b):
            return tuple(hi[i] if b[i] else lo[i] for i in range(3))
        verts = {}
        for bx in (0, 1):
            for by in (0, 1):
                for bz in (0, 1):
                    b = (bx, by, bz)
                    verts[b] = self.add(f"VERTEX_POINT('',#{self.pt(corner(b))})")
        edges = {}

        def edge(a, b):
            key = tuple(sorted((a, b)))
            if key not in edges:
                pa, pb = corner(key[0]), corner(key[1])
                d = [pb[i] - pa[i] for i in range(3)]
                ln = max(abs(x) for x in d)
                vec = self.add(f"VECTOR('',#{self.dir([x / ln for x in d])},{ln:.4f})")
                line = self.add(f"LINE('',#{self.pt(pa)},#{vec})")
                edges[key] = self.add(f"EDGE_CURVE('',#{verts[key[0]]},#{verts[key[1]]},#{line},.T.)")
            sense = ".T." if (a, b) == key else ".F."
            return self.add(f"ORIENTED_EDGE('',*,*,#{edges[key]},{sense})")
        faces = []
        for f in self.FACES:
            oes = [edge(f[i], f[(i + 1) % 4]) for i in range(4)]
            loop = self.add("EDGE_LOOP('',({}))".format(",".join(f"#{o}" for o in oes)))
            bound = self.add(f"FACE_OUTER_BOUND('',#{loop},.T.)")
            p0, p1, p3 = corner(f[0]), corner(f[1]), corner(f[3])
            e1 = [p1[i] - p0[i] for i in range(3)]
            e2 = [p3[i] - p0[i] for i in range(3)]
            n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2],
                 e1[0] * e2[1] - e1[1] * e2[0]]
            nl = max(abs(x) for x in n)
            el = max(abs(x) for x in e1)
            ax = self.add(f"AXIS2_PLACEMENT_3D('',#{self.pt(p0)},#{self.dir([x / nl for x in n])},"
                          f"#{self.dir([x / el for x in e1])})")
            plane = self.add(f"PLANE('',#{ax})")
            faces.append(self.add(f"ADVANCED_FACE('',(#{bound}),#{plane},.T.)"))
        shell = self.add("CLOSED_SHELL('',({}))".format(",".join(f"#{x}" for x in faces)))
        return self.add(f"MANIFOLD_SOLID_BREP('',#{shell})")

    def write(self, path, solids_with_colors, name):
        a = self.add
        ctx_app = a("APPLICATION_CONTEXT('core data for automotive mechanical design processes')")
        a(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#{ctx_app})")
        pctx = a(f"PRODUCT_CONTEXT('',#{ctx_app},'mechanical')")
        prod = a(f"PRODUCT('{name}','{name}','',(#{pctx}))")
        pdf = a(f"PRODUCT_DEFINITION_FORMATION('','',#{prod})")
        pdctx = a(f"PRODUCT_DEFINITION_CONTEXT('part definition',#{ctx_app},'design')")
        pd = a(f"PRODUCT_DEFINITION('design','',#{pdf},#{pdctx})")
        pds = a(f"PRODUCT_DEFINITION_SHAPE('','',#{pd})")
        mm = a("( LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.) )")
        rad = a("( NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.) )")
        sr = a("( NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT() )")
        unc = a(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-07),#{mm},'distance_accuracy_value','')")
        ctx = a(f"( GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{unc})) "
                f"GLOBAL_UNIT_ASSIGNED_CONTEXT((#{mm},#{rad},#{sr})) REPRESENTATION_CONTEXT('','') )")
        origin = a(f"AXIS2_PLACEMENT_3D('',#{self.pt((0, 0, 0))},#{self.dir((0, 0, 1))},#{self.dir((1, 0, 0))})")
        solids = [s for s, _c in solids_with_colors]
        rep = a("ADVANCED_BREP_SHAPE_REPRESENTATION('',(#{}),#{})".format(
            ",".join(f"#{x}" for x in [origin] + solids)[1:], ctx))
        a(f"SHAPE_DEFINITION_REPRESENTATION(#{pds},#{rep})")
        styled = []
        cols = {}
        for s, c in solids_with_colors:
            if c not in cols:
                col = a(f"COLOUR_RGB('',{c[0]},{c[1]},{c[2]})")
                fasc = a(f"FILL_AREA_STYLE_COLOUR('',#{col})")
                fas = a(f"FILL_AREA_STYLE('',(#{fasc}))")
                ssfa = a(f"SURFACE_STYLE_FILL_AREA(#{fas})")
                sss = a(f"SURFACE_SIDE_STYLE('',(#{ssfa}))")
                ssu = a(f"SURFACE_STYLE_USAGE(.BOTH.,#{sss})")
                cols[c] = a(f"PRESENTATION_STYLE_ASSIGNMENT((#{ssu}))")
            styled.append(a(f"STYLED_ITEM('color',(#{cols[c]}),#{s})"))
        a("MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({}),#{})".format(
            ",".join(f"#{x}" for x in styled), ctx))
        head = ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('simplified model'),'2;1');\n"
                f"FILE_NAME('{name}.step','2026-01-01T00:00:00',(''),(''),'pi_model.py','pi_model.py','');\n"
                "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n")
        body = "".join(f"#{i}={t};\n" for i, t in enumerate(self.lines, 1))
        pathlib.Path(path).write_text(head + body + "ENDSEC;\nEND-ISO-10303-21;\n", encoding="ascii")


def write_step():
    # KiCad ayak izinde y aşağı pozitif; STEP/VRML'de y yukarı: y'yi çevir.
    w = _Step()
    solids = []
    for b in BOXES:
        (x0, x1), (y0, y1), (z0, z1), c = fp_box(b)
        solids.append((w.box((x0, -y1, z0), (x1, -y0, z1)), c))
    OUT.mkdir(exist_ok=True)
    w.write(OUT / "pi_zero2w.step", solids, "pi_zero2w")
    print("yazıldı:", OUT / "pi_zero2w.step")


if __name__ == "__main__":
    write_wrl()
    write_step()
