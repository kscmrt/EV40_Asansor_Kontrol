"""Y20-B local corrections tied to the reviewed router geometry, KiCad 10."""
from pathlib import Path
import math
import pcbnew as k

pcb = Path(__file__).with_name("ev40_kart.kicad_pcb")
board = k.LoadBoard(str(pcb))
mm = k.ToMM


def point(x, y):
    return k.VECTOR2I(round(x*1e6), round(y*1e6))


def track(net, layer, width, points):
    for a, b in zip(points, points[1:]):
        t = k.PCB_TRACK(board)
        t.SetNet(board.FindNet(net))
        t.SetLayer(layer)
        t.SetWidth(k.FromMM(width))
        t.SetStart(point(*a))
        t.SetEnd(point(*b))
        board.Add(t)


def via(x, y, diameter=.65):
    v = k.PCB_VIA(board)
    v.SetPosition(point(x, y))
    v.SetWidth(k.F_Cu, k.FromMM(diameter))
    v.SetDrill(k.FromMM(.30))
    v.SetViaType(k.VIATYPE_THROUGH)
    v.SetNet(board.FindNet("GND"))
    board.Add(v)


def offset_pair(net, start, bend, end, transition, diagonal):
    # Move the corner NW to keep In2 clear of the new U17 via.
    for a, b in [(start, bend), (bend, end)]:
        items = [t for t in board.GetTracks() if t.GetLayer() == k.In2_Cu and
                 t.GetNetname() == net and t.GetStart() == point(*a) and t.GetEnd() == point(*b)]
        if len(items) != 1:
            raise ValueError(f"Unexpected routing on {net}. Recheck U17 manually.")
        board.Delete(items[0])
    track(net, k.In2_Cu, .25, [start, (transition, sum(start)-transition),
          (transition, diagonal-transition), (diagonal-end[1], end[1]), end])


def repack_u1():
    tab = max((p for p in board.FindFootprintByReference("U1").Pads() if p.GetNetname() == "GND"),
              key=lambda p: p.GetBoundingBox().GetWidth())
    bb = tab.GetBoundingBox()
    # Replace the sparse first-pass grid. No trace or keepout clearance is reduced.
    for t in list(board.GetTracks()):
        if t.Type() == k.PCB_VIA_T and t.GetNetname() == "GND" and bb.Contains(t.GetPosition()):
            board.Delete(t)
    obstacles = []
    for t in board.GetTracks():
        if t.GetNetname() == "GND":
            continue
        is_via = t.Type() == k.PCB_VIA_T
        w = mm(t.GetWidth(k.F_Cu) if is_via else t.GetWidth())/2 + .75
        x, y, u, v = [mm(a) for a in (*t.GetStart(), *t.GetEnd())]
        if min(x,u)-w > mm(bb.GetRight()) or max(x,u)+w < mm(bb.GetLeft()):
            continue
        if min(y,v)-w > mm(bb.GetBottom()) or max(y,v)+w < mm(bb.GetTop()):
            continue
        obstacles.append((x,y,u-x,v-y,w))

    def free(px,py):
        for x,y,a,b,r in obstacles:
            s = min(1.,max(0.,((px-x)*a+(py-y)*b)/max(a*a+b*b,1e-12)))
            if math.hypot(px-x-s*a,py-y-s*b) < r:
                return False
        return True

    # Try staggered grid origins and pitches. Prefer the largest spacing
    # satisfying the existing 20-hole requirement within the same pad inset.
    for pitch in [1.30,1.25,1.20,1.15,1.10,1.05,1.00]:
        def axis(low,high,offset):
            x = mm(low)+.85+offset
            while x <= mm(high)-.85:
                yield x
                x += pitch
        best = []
        for i in range(26):
            xs = list(axis(bb.GetLeft(),bb.GetRight(),i*.05))
            for j in range(26):
                ys = list(axis(bb.GetTop(),bb.GetBottom(),j*.05))
                grid = [(x,y) for x in xs for y in ys if free(x,y)]
                if len(grid)>len(best):
                    best = grid
        if len(best)>=20:
            for x,y in best:
                via(x,y)
            print("U1 thermal vias", len(best), "pitch", pitch)
            return
    raise RuntimeError(f"U1 requires rerouting, only {len(best)} sites")


offset_pair("3V3", (157.953,97.5081),(162.3798,93.0813),(162.6698,93.0813),159.,254.57)
offset_pair("GPIO3",(157.9333,98.1667),(162.367,93.733),(162.9398,93.733),159.85,255.32)
# Keep the two contiguous ground pads on U17 tied to a nearby through via.
track("GND", k.F_Cu, .25, [(159.9,93.5),(159.9,94.),(160.9,94.),(161.28,94.38),(161.28,95.04)])
via(161.28,95.04,.60)
# Keep U3's return on the logic side of the isolation keepout. Move the
# adjacent 3V3 fanout junction east to make room for a dedicated return.
old = point(56.8293,34.218)
new = point(57.4368,34.218)
changed = 0
for t in board.GetTracks():
    if t.GetNetname() != "3V3":
        continue
    if t.Type() == k.PCB_VIA_T:
        if t.GetPosition() == old:
            t.SetPosition(new)
            changed += 1
    elif t.GetStart() == old:
        t.SetStart(new)
        changed += 1
    elif t.GetEnd() == old:
        t.SetEnd(new)
        changed += 1
        if t.GetLayer() == k.F_Cu:
            t.SetStart(point(56.2098,35.445))
            track("3V3", k.F_Cu, .25, [(55.6023,35.445),(56.2098,35.445)])
if changed != 6:
    raise ValueError("U3 fanout changed. Review the new geometry.")
track("GND", k.F_Cu, .30, [(55.05,34.175),(56.20,34.175),(56.52,33.855)])
via(56.52,33.855,.60)
track("GND", k.B_Cu, .45, [(56.52,33.855),(55.3256,33.855)])
repack_u1()
k.ZONE_FILLER(board).Fill(board.Zones())
board.BuildConnectivity()
k.SaveBoard(str(pcb),board)
