"""Klemens ve jumper pad konumlarını out/terminaller.json'a yazar (bağlantı görseli için)."""
import json, pathlib, pcbnew
HERE = pathlib.Path(__file__).resolve().parent
b = pcbnew.LoadBoard(str(HERE / "ev40_kart.kicad_pcb"))
out = {}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref.startswith("J") or ref.startswith("JP"):
        out[ref] = {p.GetNumber(): [pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)]
                    for p in fp.Pads() if p.GetNumber()}
json.dump(out, open(HERE / "out" / "terminaller.json", "w"), indent=1)
print(len(out), "parça")
