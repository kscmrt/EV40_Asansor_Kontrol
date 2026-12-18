"""Y20 is engineering-only. Never reuse Y19 supplier selections on this board.
Generate a design review delta instead of order files with --review.
"""
import argparse
import csv
import runpy
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", action="store_true")
    if not parser.parse_args().review:
        parser.error("Y20 üretim onayı yok. Yalnız --review ile tasarım farkları oluşturulur.")
    base = Path(__file__).resolve().parents[1]
    old = runpy.run_path(str(base.parent / "ev40_kart/netlist.py"))["PARTS"]
    new = runpy.run_path(str(base / "netlist.py"))["PARTS"]
    target = base.parents[2] / "docs/Y20/CHANGES.csv"
    with target.open("w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp, delimiter=";")
        writer.writerow(["Referans", "Durum", "Y19 değeri", "Y20 taslağı",
                         "Y20 kılıfı", "Pin veya ağ değişimi"])
        for ref in sorted(set(old) | set(new)):
            if old.get(ref) == new.get(ref):
                continue
            ova, _, op = old.get(ref, ("", "", {}))
            nva, pkg, np = new.get(ref, ("", "", {}))
            change = "Yeni" if ref not in old else "Kaldırıldı" if ref not in new else "Değişti"
            diff = [f"{pin}: {op.get(pin, '-')} → {np.get(pin, '-')}"
                    for pin in sorted(set(op) | set(np), key=str) if op.get(pin) != np.get(pin)]
            writer.writerow([ref, change, ova, nva, pkg, " | ".join(diff)])


if __name__ == "__main__":
    main()
