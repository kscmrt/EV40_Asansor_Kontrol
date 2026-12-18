"""out/drc.json özeti: hata ve uyarı sayıları, hataların ayrıntısı."""
import collections, json, pathlib, sys
d = json.load(open(pathlib.Path(__file__).parent / "out" / "drc.json", encoding="utf-8"))
v, u = d.get("violations", []), d.get("unconnected_items", [])
errs = [x for x in v if x["severity"] == "error"]
print(f"DRC: {len(errs)} hata, {len(v) - len(errs)} uyarı, {len(u)} bağlantısız")
print(collections.Counter((x["type"], x["severity"]) for x in v))
for x in errs[:30]:
    print(" ", x["type"], "|", x["description"][:90], "|", " ; ".join(i["description"][:60] for i in x["items"]))
sys.exit(1 if errs or u else 0)
