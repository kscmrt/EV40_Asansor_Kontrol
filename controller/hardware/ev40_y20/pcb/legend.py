"""Y20-B silkscreen only. Keep pin identifiers aligned with actual pads."""
from pathlib import Path
import pcbnew as k

path = Path(__file__).with_name("ev40_kart.kicad_pcb")
b = k.LoadBoard(str(path))
mm, iu = k.ToMM, k.FromMM
fixed = []


def box(obj, gap=0):
    a = obj.GetBoundingBox()
    return (mm(a.GetLeft())-gap, mm(a.GetTop())-gap,
            mm(a.GetRight())+gap, mm(a.GetBottom())+gap)


def free(a):
    x,y,u,v=a
    return (x>.35 and y>.35 and u<229.65 and v<114.65
            and all(x>=c or y>=d or u<=i or v<=j for i,j,c,d in fixed))


for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.IsOnLayer(k.F_Cu):
            fixed.append(box(p,.13))
    for g in fp.GraphicalItems():
        if g.GetLayer()==k.F_SilkS:
            fixed.append(box(g,.10))
    if fp.Reference().IsVisible() and fp.Reference().GetLayer()==k.F_SilkS:
        fixed.append(box(fp.Reference(),.09))

labels=[]
for item in b.GetDrawings():
    if item.GetLayer()!=k.F_SilkS:
        continue
    if hasattr(item,'GetText'):
        labels.append(item)
    else:
        # Leave a break at the two isolator outlines on the dashed separator.
        if (round(mm(item.GetPosition().x),2),round(mm(item.GetPosition().y),2)) in [(50.4,25.5),(50.4,37.75)]:
            item.SetLayer(k.F_Fab)
        else:
            fixed.append(box(item,.10))
oled = {"G":1,"3V":2,"SC":3,"SD":4}
short = {"SURUCU ANALOG (SG)":"J17 SG", "J1: Pi Zero 2 W ALTA TAKILIR":"J1 PI ALT",
         "YAG SICAKLIK":"J14 YAG", "ENKODER/DEBI":"J18", "OLED I2C":"J19"}
queue=[]
for item in sorted(labels, key=lambda t:(t.GetPosition().y,t.GetPosition().x,t.GetText())):
    x,y=map(mm,item.GetPosition())
    s=item.GetText()
    if item.GetTextHeight()<iu(.8):
        item.SetTextSize(k.VECTOR2I(iu(.8),iu(.8)))
        item.SetTextThickness(iu(.12))
    if s in short:
        item.SetText(short[s])
    anchors={"1:AP":(117.8,95.15),"2:TEL":(122.7,95.15),"ENKODER/DEBI":(144.0,99.6),
             "OLED I2C":(141.6,87.5),"OK":(93.5,40.5)}
    if s in anchors:
        x,y=anchors[s]
        item.SetPosition(k.VECTOR2I(iu(x),iu(y)))
    if s in oled and abs(x-141.6)<.1:
        pin=b.FindFootprintByReference("J19").FindPadByNumber(str(oled[s]))
        y=mm(pin.GetPosition().y)
        x=144.35
        item.SetPosition(k.VECTOR2I(iu(x),iu(y)))
    if free(box(item)):
        fixed.append(box(item,.1))
    else:
        queue.append((item,x,y))
for item,x,y in queue:
    s=item.GetText()
    best=None
    for i in range(31):
        for dx in range(-i,i+1):
            for dy in set((i-abs(dx),abs(dx)-i)):
                if max(abs(dx),abs(dy))>22:continue
                if s in oled and abs(y-90)<9:
                    if abs(dy)>2:continue
                if s in ("-/N","+/L","NO","NC","C") and abs(dx)>3:continue
                item.SetPosition(k.VECTOR2I(iu(x+dx*.2),iu(y+dy*.2)))
                if free(box(item)):
                    best=box(item,.1)
                    break
            if best:break
        if best:break
    if not best:
        item.SetPosition(k.VECTOR2I(iu(x),iu(y)))
        print("UNRESOLVED",s,x,y)
    else:
        print("moved",s,round(x,2),round(y,2),"->",*[round(mm(i),2) for i in item.GetPosition()])
    fixed.append(box(item,.1))
k.SaveBoard(str(path),b)
