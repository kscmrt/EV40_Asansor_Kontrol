"""Yerleşim kontrolü: yalıtımlı (SG) parçalar yalıtımlı bölgede, diğerleri
dışında mı? Yalıtkanlar (U3, U9, PS1) şeridin üstünde durur."""
import pathlib, sys, pcbnew
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import netlist as nl  # noqa: E402
from build_pcb import ISO_X1, ISO_Y1, BAR_X2, BAR_Y2
b = pcbnew.LoadBoard(str(HERE / "ev40_kart.kicad_pcb"))
iso = nl.iso_nets()
bad = []
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref in nl.ISOLATORS or ref.startswith("H"):
        continue
    nets = {p.GetNetname() for p in fp.Pads() if p.GetNetname()}
    if not nets:
        continue
    bb = fp.GetBoundingBox(False, False)
    x1, y1, x2, y2 = (pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                      pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
    inside = x2 <= ISO_X1 and y2 <= ISO_Y1
    outside = x1 >= BAR_X2 or y1 >= BAR_Y2
    if nets <= iso and not inside:
        bad.append(f"{ref}: yalıtımlı parça bölge dışında ({x1:.1f},{y1:.1f})-({x2:.1f},{y2:.1f})")
    if not nets & iso and not outside:
        bad.append(f"{ref}: Pi tarafı parçası yalıtımlı bölgede/şeritte ({x1:.1f},{y1:.1f})-({x2:.1f},{y2:.1f})")
print("\n".join(bad) or "yerleşim yalıtım kontrolü OK")
sys.exit(1 if bad else 0)
