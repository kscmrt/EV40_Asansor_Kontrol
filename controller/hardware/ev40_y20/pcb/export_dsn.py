"""PCB'yi Freerouting için Specctra DSN'e aktarır (net sınıfları .kicad_pro'dan)."""
import pathlib, pcbnew
HERE = pathlib.Path(__file__).resolve().parent
b = pcbnew.LoadBoard(str(HERE / "ev40_kart.kicad_pcb"))
for name in ("VALF_COM", "IN1+", "V24", "GPIO27"):
    n = b.FindNet(name)
    print(name, "->", n.GetNetClass().GetName() if hasattr(n.GetNetClass(), "GetName") else n.GetNetClassName())
ok = pcbnew.ExportSpecctraDSN(b, str(HERE / "out" / "ev40_kart.dsn"))
print("dsn", ok)

# Yalıtım bariyeri: Freerouting .kicad_dru kuralını bilmez. Iso sınıfı ile
# diğer her sınıf arasına 2,5 mm sınıf-sınıf boşluğu eklenir (Specctra class_class).
import build_pcb as _bp
dsn = HERE / "out" / "ev40_kart.dsn"
t = dsn.read_text(encoding="utf-8")
# Şebeke (Input/Contact) ile alçak gerilim sınıfları arasına HV_CLEARANCE_MM.
present = [c for c in ("kicad_default", "Power", "PWMfeed", "PWMbranch", "Input", "Contact", "Iso") if f"(class {c} " in t]
pairs = {}
for c in present:
    if c != "Iso":
        pairs[("Iso", c)] = _bp.ISO_CLEARANCE_MM
for hv in _bp.HV_CLASSES:
    for c in present:
        if c not in _bp.HV_CLASSES and hv in present:
            key = ("Iso", hv) if c == "Iso" else (hv, c)
            pairs[key] = max(pairs.get(key, 0.0), _bp.HV_CLEARANCE_MM)
others = list(pairs)
rules = "".join(f"    (class_class (classes {a} {b}) (rule (clearance {int(mm * 1000)})))\n"
                for (a, b), mm in pairs.items())
anchor = "\n  )\n  (wiring"
assert t.count(anchor) == 1
dsn.write_text(t.replace(anchor, "\n" + rules.rstrip("\n") + anchor), encoding="utf-8")
print("yalıtım kuralları:", len(others))
