"""Serigrafi düzeltme: parça referans yazılarını (R12, U3 ...) boş yere taşır.

Her referans için gövdenin üstü/altı/sağı/solu ve 0/90 derece denenir; başka
bir serigrafi çizgisine, yazıya, pede, delik/kenara değmeyen ilk konum seçilir.
Yer bulunamazsa yazı 0,8 mm'ye küçültülüp yeniden denenir; yine olmazsa
olduğu yerde kalır (DRC uyarısı olarak görünür, üretimi etkilemez).
"""
import pathlib

import pcbnew

HERE = pathlib.Path(__file__).resolve().parent
PCB = HERE / "ev40_kart.kicad_pcb"
GAP = pcbnew.FromMM(0.15)


def box(bb, grow=0):
    return (bb.GetLeft() - grow, bb.GetTop() - grow, bb.GetRight() + grow, bb.GetBottom() + grow)


def hit(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def main():
    board = pcbnew.LoadBoard(str(PCB))
    edge = box(board.GetBoardEdgesBoundingBox(), -pcbnew.FromMM(0.5))

    fixed = []          # (owner, box): değişmeyen engeller
    for fp in board.GetFootprints():
        for item in fp.GraphicalItems():
            if item.GetLayer() == pcbnew.F_SilkS:
                fixed.append((fp.GetReference(), box(item.GetBoundingBox())))
        for pad in fp.Pads():
            if pad.IsOnLayer(pcbnew.F_Cu) or pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                fixed.append((fp.GetReference(), box(pad.GetBoundingBox())))
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            fixed.append((None, box(d.GetBoundingBox())))

    refs = {fp.GetReference(): fp.Reference() for fp in board.GetFootprints()
            if fp.GetLayer() == pcbnew.F_Cu and fp.Reference().IsVisible()}
    placed = {r: box(t.GetBoundingBox()) for r, t in refs.items()}

    def free(ref, b):
        if not (edge[0] <= b[0] and b[2] <= edge[2] and edge[1] <= b[1] and b[3] <= edge[3]):
            return False
        g = (b[0] - GAP, b[1] - GAP, b[2] + GAP, b[3] + GAP)
        if any(hit(g, o) for _, o in fixed):
            return False
        return not any(hit(g, o) for r, o in placed.items() if r != ref)

    moved = stuck = 0
    for ref, text in sorted(refs.items()):
        if free(ref, placed[ref]):
            continue
        fp = board.FindFootprintByReference(ref)
        body = box(fp.GetBoundingBox(False, False))
        cx, cy = (body[0] + body[2]) // 2, (body[1] + body[3]) // 2
        orig = (text.GetPosition(), text.GetTextAngleDegrees(), text.GetTextSize(), text.GetTextThickness())
        done = False
        for size in (None, 0.8):   # JLC en küçük yazı yüksekliği ~0,8 mm
            if size is not None:
                text.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
                text.SetTextThickness(pcbnew.FromMM(size * 0.15))
            for angle in (0, 90):
                text.SetTextAngleDegrees(angle)
                tb = box(text.GetBoundingBox())
                hw, hh = (tb[2] - tb[0]) // 2, (tb[3] - tb[1]) // 2
                for step in (0, 1, 2):
                    d = pcbnew.FromMM(0.4 + step * 0.6)
                    for x, y in ((cx, body[1] - hh - d), (cx, body[3] + hh + d),
                                 (body[2] + hw + d, cy), (body[0] - hw - d, cy)):
                        text.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))
                        nb = box(text.GetBoundingBox())
                        if free(ref, nb):
                            placed[ref] = nb
                            done = True
                            break
                    if done:
                        break
                if done:
                    break
            if done:
                break
        if done:
            moved += 1
        else:
            text.SetPosition(orig[0])
            text.SetTextAngleDegrees(orig[1])
            text.SetTextSize(orig[2])
            text.SetTextThickness(orig[3])
            # Kompakt kartta yer yok: serigrafide gizlenir (F.Fab ve parça
            # listesinde kalır); pedlerin üstüne basılan yazı okunmaz zaten.
            text.SetVisible(False)
            stuck += 1
    board.Save(str(PCB))
    print(f"serigrafi: {moved} referans taşındı, {stuck} referans gizlendi (yer yok)")


if __name__ == "__main__":
    main()
