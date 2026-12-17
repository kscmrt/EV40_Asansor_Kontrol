"""Şema çizimleri (SVG), blok blok. Değerler ve pin numaraları netlist.py
ile aynıdır; bağlantının kesin kaynağı netlist.py'dir (check.py onu
kontrol eder). Tekrarlanan kanallar (6 giriş, 6 röle, 2 analog) bir kez
çizilir; "n" kanal numarasıdır, kanal tablosu README.md'de.

Gerekli: pip install schemdraw
Çalıştırma: python hardware/ev40_kart/draw.py   (çıktı: sema/*.svg)
"""
from __future__ import annotations

import pathlib

import schemdraw
import schemdraw.elements as elm
from schemdraw import logic

OUT = pathlib.Path(__file__).parent / "sema"
OUT.mkdir(exist_ok=True)
schemdraw.config(fontsize=11, lw=1.3)


def save(d: schemdraw.Drawing, name: str) -> None:
    d.save(str(OUT / f"{name}.svg"))


def terminal(d, xy, pins, title):
    """Klemens: pins = [(pin no, ad)] yukarıdan aşağı. Her pinin bağlantı
    noktasını döndürür (sağ uç)."""
    x, y = xy
    h = 1.0 * len(pins) + 0.4
    elm.Rect(corner1=(x - 1.4, y + 0.7), corner2=(x, y + 0.7 - h))
    elm.Label().at((x - 0.7, y + 1.1)).label(title)
    out = {}
    for i, (no, name) in enumerate(pins):
        py = y - i * 1.0
        elm.Label().at((x - 0.7, py)).label(f"{no}: {name}", fontsize=10)
        elm.Line().at((x, py)).right(0.5)
        out[name] = (x + 0.5, py)
        elm.Dot(open=True).at((x + 0.5, py))
    return out


def tag(d, xy, text, side="right", length=0.8):
    """Net etiketi: kısa çizgi + yazı."""
    if side == "right":
        elm.Line().at(xy).right(length).label(text, loc="right")
    else:
        elm.Line().at(xy).left(length).label(text, loc="left")


# ------------------------------------------------------------------ 1. güç
def power() -> None:
    with schemdraw.Drawing(show=False) as d:
        t = terminal(d, (0, 0), [(1, "+24V"), (2, "0V")], "J10 24 VDC")
        elm.Line().at(t["0V"]).right(0.6)
        elm.Ground()
        elm.Line().at(t["+24V"]).right(0.5)
        elm.Fuse().right().label("F1 T 2 A")
        elm.Schottky().right().label("D1 SS54")
        a = d.here
        elm.Dot()
        elm.DiodeTVS().down(2.4).reverse().label("D2 SMBJ28A", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(a).right(3.4)
        b = d.here
        elm.Dot().label("V24", loc="top")
        elm.Capacitor(polar=True).down(2.4).label("C1 470µ/50V", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(b).right(3.4)
        c = d.here
        elm.Dot()
        elm.Capacitor().down(2.4).label("C2 1µ/50V", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(c).right(3.0)
        u = elm.Ic(pins=[elm.IcPin(name="ON/OFF", pin="5", side="left", anchorname="on"),
                         elm.IcPin(name="VIN", pin="1", side="left", anchorname="vin"),
                         elm.IcPin(name="FB", pin="4", side="right", anchorname="fb"),
                         elm.IcPin(name="OUT", pin="2", side="right", anchorname="out"),
                         elm.IcPin(name="GND", pin="3", side="bottom", anchorname="gnd")],
                   size=(3.4, 2.8)).anchor("vin").label("U1 LM2596S-5.0", loc="top")
        d.add(u)
        elm.Line().at(u.on).left(0.6)
        elm.Ground()
        elm.Ground().at(u.gnd)
        elm.Line().at(u.out).right(2.0)
        sw = d.here
        elm.Dot().label("SW", loc="top")
        elm.Schottky().down(2.4).reverse().label("D3 SS54", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Inductor2(loops=3).at(sw).right(3).label("L1 33µH ≥3A")
        v = d.here
        elm.Dot().label("5V", loc="top")
        elm.Capacitor(polar=True).down(2.4).label("C3 220µ/16V", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(u.fb).right(0.6)
        elm.Line().down(1.2).label("FB → 5V", loc="bottom")
        elm.Line().at(v).right(3.4)
        e = d.here
        elm.Dot()
        elm.Capacitor().down(2.4).label("C4 10µ", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(e).right(3.0)
        f = d.here
        elm.Dot()
        elm.Resistor().down(1.6).label("R1 2.2k", loc="bottom", ofst=0.25)
        elm.LED().down(1.2).label("LED1 güç", loc="bottom", ofst=0.25)
        elm.Ground()
        tag(d, f, "5V → J1 pin 2, 4 (Pi)", length=1.0)
    save(d, "1_guc")


# ------------------------------------------------------------------ 2. opto giriş
def opto_input() -> None:
    with schemdraw.Drawing(show=False) as d:
        t = terminal(d, (0, 0), [("+", "INn+"), ("−", "INn−")], "J2/J3 kanal n")
        elm.Line().at(t["INn+"]).right(0.5)
        elm.Resistor().right().label("R_INnA 47k 0.5W")
        elm.Resistor().right().label("R_INnB 47k 0.5W")
        a = d.here
        elm.Dot().label("INn_A", loc="top")
        elm.LED().right(3).label("LED_INn sarı")
        o = elm.Optocoupler().anchor("anode").label("U_INn PC817", loc="top", ofst=0.3)
        d.add(o)
        # dönüş: katot -> alt hat -> INn−
        bot_y = t["INn−"][1] - 1.4
        elm.Line().at(o.cathode).left(0.5)
        elm.Line().toy((0, bot_y))
        elm.Line().tox(a)
        k = d.here
        elm.Dot()
        elm.Line().tox(t["INn−"][0] + 0.6)
        elm.Line().toy(t["INn−"])
        elm.Line().tox(t["INn−"])
        elm.Diode().at(k).toy(a).label("D_INn 1N4148", loc="bottom", ofst=0.25)
        # çıkış
        elm.Line().at(o.collector).right(1.0)
        elm.Vdd().label("3V3")
        elm.Line().at(o.emitter).right(1.0)
        g = d.here
        elm.Dot()
        elm.Resistor().down(2.2).label("R_PDn 10k", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(g).right(3.2)
        h = d.here
        elm.Dot()
        elm.Capacitor().down(2.2).label("C_INn 4.7µ", loc="bottom", ofst=0.25)
        elm.Ground()
        tag(d, h, "GPIOn (27, 22, 24, 23, 17, 16)", length=1.2)
    save(d, "2_opto_giris")


# ------------------------------------------------------------------ 3. röle çıkış
def relay_output() -> None:
    with schemdraw.Drawing(show=False) as d:
        elm.Line().at((0, 0)).right(1.5).label("GPIOn (19, 18, 12, 20, 21, 13)", loc="left")
        g = d.here
        elm.Dot()
        elm.Resistor().down(2.2).label("R_GDn 10k", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(g).right(1.0)
        u = elm.Ic(pins=[elm.IcPin(name="INn", pin="n", side="left", anchorname="i"),
                         elm.IcPin(name="OUTn", pin="17−n", side="right", anchorname="o"),
                         elm.IcPin(name="COM", pin="9", side="top", anchorname="com"),
                         elm.IcPin(name="GND", pin="8", side="bottom", anchorname="gnd")],
                   size=(2.4, 2.0)).anchor("i").label("U2 ULN2003A", loc="bottom", ofst=0.9)
        d.add(u)
        elm.Ground().at(u.gnd)
        elm.Line().at(u.com).up(0.6)
        elm.Vdd().label("5V")
        elm.Line().at(u.o).right(1.5)
        drv = d.here
        elm.Dot().label("Kn_DRV", loc="bottom")
        elm.LED().up(1.6).reverse().label("LED_Kn", loc="bottom", ofst=0.3)
        elm.Resistor().up(1.6).label("R_LKn 1k", loc="top", ofst=0.3)
        elm.Vdd().label("5V")
        elm.Line().at(drv).right(2.0)
        elm.Inductor2(loops=3).up(2.4).label("Kn bobin", loc="top", ofst=0.25)
        elm.Vdd().label("5V")
        coil_x = d.here.x
        # kontak (aynı rölenin kontağı, bobinden yalıtılmış)
        sw = elm.SwitchSpdt2().at((coil_x + 2.4, drv.y + 1.2)).right()
        d.add(sw)
        elm.Line().at((coil_x + 0.5, drv.y + 1.2)).tox((coil_x + 2.1, 0)).linestyle("--")
        elm.Label().at((coil_x + 3.3, drv.y + 2.4)).label("Kn HF41F/5-ZS")
        elm.Line().at(sw.a).left(0.01)
        elm.Line().at(sw.a).down(1.4)
        elm.Line().tox((coil_x + 7.0, 0)).label("Jn-1 COM", loc="right")
        elm.Line().at(sw.b).tox((coil_x + 7.0, 0)).label("Jn-3 NC", loc="right")
        elm.Line().at(sw.c).tox((coil_x + 7.0, 0)).label("Jn-2 NO", loc="right")
        elm.Label().at((coil_x + 4.6, drv.y - 0.9)).label("RVn S07K275: COM–NO arası (DNP, AC yük)", fontsize=9)
    save(d, "3_role_cikis")


# ------------------------------------------------------------------ 4. RS-485
def ic(d, name, pins, size, at, label):
    """IC kutusu; pins = [(ad, pin, taraf)]. Anchor adı = pin adı (küçük harf, sembolsüz)."""
    def anchor(n):
        return "p_" + "".join(ch for ch in n.lower() if ch.isalnum())
    u = elm.Ic(pins=[elm.IcPin(name=n if side in ("left", "right") else "", pin=str(no), side=side,
                               anchorname=anchor(n))
                     for n, no, side in pins], size=size).at(at).theta(0).label(label, loc="bottom", ofst=0.9)
    d.add(u)
    return u, (lambda n: getattr(u, anchor(n)))


def rs485() -> None:
    """Yalıtımlı RS-485: CA-IS3082WX. Pi tarafı 3V3/GND, hat tarafı V5I/SG."""
    with schemdraw.Drawing(show=False) as d:
        u, pin = ic(d, "U3", [("DI", 6, "left"), ("DE", 5, "left"), ("/RE", 4, "left"),
                              ("RO", 3, "left"), ("VDDA", 1, "top"), ("GNDA", "2,7,8", "bottom"),
                              ("B", 13, "right"), ("A", 12, "right"), ("VDDB", 16, "top"),
                              ("GNDB", "9,10,15", "bottom")],
                    (3.2, 4.2), (0, 0), "U3 CA-IS3082WX (5 kVrms)")
        elm.Line().at(pin("VDDA")).up(0.4)
        elm.Vdd().label("3V3 (C6 100n)")
        elm.Ground().at(pin("GNDA"))
        elm.Line().at(pin("VDDB")).up(0.4)
        elm.Vdd().label("V5I (C7 100n)")
        elm.Line().at(pin("GNDB")).down(0.4)
        elm.Label().label("SG", loc="bottom")
        elm.Resistor().at(pin("RO")).left(3).label("R5 1k")
        tag(d, d.here, "GPIO15 RX (J1-10)", side="left", length=2.6)
        tag(d, pin("/RE"), "GND (alıcı hep açık: yerel eko)", side="left", length=0.7)
        tag(d, pin("DI"), "GND", side="left", length=0.7)
        x_tx = pin("DI").x - 7.0
        tx = (x_tx, pin("DI").y)
        elm.Line().at(tx).tox((x_tx + 3.4, 0))
        elm.Dot().at(tx)
        tag(d, tx, "GPIO14 TX (J1-8)", side="left", length=2.6)
        elm.Resistor().at(tx).down(2.2).label("R6 10k", loc="bottom", ofst=0.25)
        elm.Vss().label("3V3 (pull-up)", loc="bottom")
        elm.Dot().at((x_tx + 3.4, pin("DI").y))
        elm.Line().at((x_tx + 3.4, pin("DI").y)).toy((0, pin("DE").y))
        logic.Not().right().label("U4", loc="bottom", ofst=0.05)
        elm.Line().tox(pin("DE"))
        # hat tarafı (SG)
        xa = pin("A").x + 1.2
        elm.Line().at(pin("A")).tox((xa, 0))
        pa = d.here
        elm.Dot()
        xb = pin("A").x + 2.4
        elm.Line().at(pin("B")).tox((xb, 0))
        pb = d.here
        elm.Dot()
        # bias: JP5 (iki köprü takılı = açık)
        elm.Line().at(pa).up(1.2)
        elm.Switch().up(1.0).label("JP5 1-2", loc="left", ofst=0.1)
        elm.Resistor().up(1.6).label("R7 680", loc="left", ofst=0.1)
        elm.Vdd().label("V5I")
        elm.Line().at(pb).down(1.2)
        elm.Switch().down(1.0).label("JP5 3-4", loc="right", ofst=0.1)
        elm.Resistor().down(1.6).label("R8 680", loc="right", ofst=0.1)
        elm.Label().label("SG", loc="bottom")
        # sonlandırma
        elm.Line().at(pa).tox((pin("A").x + 4.6, 0))
        ta = d.here
        elm.Dot()
        elm.Resistor().down((pa.y - pb.y) / 2).label("R9 120", loc="bottom", ofst=0.25)
        elm.Switch().toy(pb).label("JP2", loc="bottom", ofst=0.25)
        elm.Dot()
        elm.Line().at(pb).tox((pin("A").x + 4.6, 0))
        elm.Line().at(ta).tox((pin("A").x + 6.6, 0))
        tva = d.here
        elm.Dot()
        elm.Line().right(1.5).label("J11-1  A", loc="right")
        elm.Line().at((pin("A").x + 4.6, pb.y)).tox((pin("A").x + 6.6, 0))
        tvb = d.here
        elm.Dot()
        elm.Line().right(1.5).label("J11-2  B", loc="right")
        elm.Label().at((pin("A").x + 9.0, pb.y - 1.6)).label("J11-3  SG", halign="left")
        elm.DiodeTVS().at(tvb).down(1.6).label("D4 SM712", loc="bottom", ofst=0.25)
        elm.Label().label("SG", loc="bottom")
        elm.Label().at((x_tx + 7.5, pin("DI").y - 4.6)).label(
            "DI = GND, U4 = 74LVC1G04: TX=0 iken sürücü açık ve 0 basar,\nTX=1 iken kapalı, hat bias ile 1 (otomatik yön)", fontsize=9)
        elm.Label().at((pin("A").x + 2.0, -6.6)).label(
            "SG/V5I yalıtımlı taraf: PS1 + U7 (sayfa 7). Bias yalnız hattın bir noktasında açık olmalı.",
            fontsize=9)
    save(d, "4_rs485")


# ------------------------------------------------------------------ 5. basınç + ADC
def analog() -> None:
    with schemdraw.Drawing(show=False) as d:
        t = terminal(d, (0, 0), [(1, "+24V"), (2, "SIG"), (3, "GND")], "J12/J13 4-20 mA")
        elm.Line().at(t["GND"]).right(0.6)
        elm.Ground()
        elm.Line().at(t["+24V"]).right(0.5)
        elm.Fuse().right().label("F2 PTC 50mA")
        elm.Line().right(0.8).label("V24", loc="right")
        elm.Line().at(t["SIG"]).right(1.5)
        s = d.here
        elm.Dot().label("Pn_SIG", loc="bottom", ofst=0.1)
        elm.Resistor().down(2.6).label("R_SHn 150Ω %0.1", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(s).right(4.0)
        s2 = d.here
        elm.Dot()
        elm.DiodeTVS().down(2.6).reverse().label("D_Pn SMAJ5.0A", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(s2).right(1.4)
        elm.Resistor().right().label("R_Fn 1k")
        c = d.here
        elm.Dot().label("ADC_CHn", loc="top")
        elm.Capacitor().down(2.6).label("C_Fn 100n", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(c).right(2.6)
        k = d.here
        elm.Dot()
        elm.Schottky().up(1.6).label("D_CLn", loc="bottom", ofst=0.25)
        elm.Vdd().label("3V3")
        elm.Schottky().at(k).down(1.6).reverse().label("BAT54S", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Line().at(k).right(1.6)
        u = elm.Ic(pins=[elm.IcPin(name="CH1", pin="3", side="left", anchorname="ch1"),
                         elm.IcPin(name="CH0", pin="2", side="left", anchorname="ch0"),
                         elm.IcPin(name="VDD", pin="8", side="top", anchorname="vdd"),
                         elm.IcPin(name="VSS", pin="4", side="bottom", anchorname="vss"),
                         elm.IcPin(name="DOUT", pin="6", side="right", anchorname="dout"),
                         elm.IcPin(name="DIN", pin="5", side="right", anchorname="din"),
                         elm.IcPin(name="CLK", pin="7", side="right", anchorname="clk"),
                         elm.IcPin(name="CS", pin="1", side="right", anchorname="cs")],
                   size=(3.8, 4.2)).anchor("ch0").label("U5 MCP3202", loc="bottom", ofst=0.9)
        d.add(u)
        elm.Line().at(u.ch1).left(0.8)
        elm.Line().down(1.6)
        elm.Label().at((u.ch1.x - 1.0, u.ch1.y - 2.0)).label("ADC_CH1: 2. kanal, aynı devre (J13)", halign="right")
        elm.Ground().at(u.vss)
        elm.Line().at(u.vdd).up(0.6)
        vr = d.here
        elm.Dot().label("VREF33", loc="right")
        elm.Inductor().left(2.4).label("FB1 ferrit")
        elm.Vdd().label("3V3")
        elm.Label().at((vr.x + 0.4, vr.y + 0.8)).label("C8 10µ + C9 100n → GND", halign="left")
        for anchor, txt in (("cs", "GPIO8 CE0 (J1-24)"), ("clk", "GPIO11 SCLK (J1-23)"),
                            ("din", "GPIO10 MOSI (J1-19)"), ("dout", "GPIO9 MISO (J1-21)")):
            tag(d, getattr(u, anchor), txt, length=1.0)
    save(d, "5_basinc_adc")


# ------------------------------------------------------------------ 6. sıcaklık, RTC, LED, jumper
def misc() -> None:
    with schemdraw.Drawing(show=False) as d:
        # DS18B20
        t = terminal(d, (0, 0), [(1, "3V3"), (2, "DATA"), (3, "GND")], "J14 SICAKLIK DS18B20")
        elm.Line().at(t["3V3"]).right(0.6)
        elm.Vdd().label("3V3")
        elm.Line().at(t["GND"]).right(0.6)
        elm.Ground()
        elm.Line().at(t["DATA"]).right(2.0).label("OW_BUS", loc="bottom")
        ow = d.here
        elm.Dot()
        elm.Schottky().up(1.6).label("D5", loc="bottom", ofst=0.25)
        elm.Vdd().label("3V3")
        elm.Schottky().at(ow).down(1.6).reverse().label("BAT54S", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Resistor().at(ow).right(3).label("R10 100")
        g4 = d.here
        elm.Dot()
        elm.Resistor().up(1.8).label("R11 4.7k", loc="bottom", ofst=0.25)
        elm.Vdd().label("3V3")
        tag(d, g4, "GPIO4 1-Wire (J1-7)", length=1.4)

        # RTC (PCF8523T, SO-8)
        u = elm.Ic(pins=[elm.IcPin(name="OSCI", pin="1", side="left", anchorname="osci"),
                         elm.IcPin(name="OSCO", pin="2", side="left", anchorname="osco"),
                         elm.IcPin(name="VBAT", pin="3", side="left", anchorname="vbat"),
                         elm.IcPin(name="SCL", pin="6", side="right", anchorname="scl"),
                         elm.IcPin(name="SDA", pin="5", side="right", anchorname="sda"),
                         elm.IcPin(name="VDD", pin="8", side="top", anchorname="vcc"),
                         elm.IcPin(name="VSS", pin="4", side="bottom", anchorname="gnd")],
                   size=(3.2, 3.6)).at((2.0, -9.0)).label("U6 PCF8523T", loc="bottom", ofst=0.9)
        d.add(u)
        elm.Line().at(u.vcc).up(0.4)
        elm.Vdd().label("3V3  (C10 100n)")
        elm.Ground().at(u.gnd)
        elm.Label().at((u.gnd.x + 2.4, u.gnd.y - 0.3)).label("pin 7 boş", fontsize=9)
        elm.Line().at(u.osco).left(1.0)
        elm.Crystal().down().toy(u.osci).label("Y1 32.768 kHz", loc="bottom", ofst=0.3)
        elm.Line().right().tox(u.osci)
        elm.Line().at(u.vbat).left(4.0)
        elm.Battery().down(1.8).label("BT1 CR1220", loc="bottom", ofst=0.25)
        elm.Ground()
        tag(d, u.sda, "GPIO2 SDA (J1-3)", length=1.0)
        tag(d, u.scl, "GPIO3 SCL (J1-5)", length=1.0)

        # Kuyu enkoderi (24 V push-pull, kanal A)
        e = terminal(d, (0, -16.0), [(1, "0V"), (2, "+24V"), (3, "A")], "J18 ENKODER")
        tag(d, e["0V"], "GND", length=0.8)
        tag(d, e["+24V"], "+24V, F4 PTC 200 mA üzerinden", length=0.8)
        elm.Line().at(e["A"]).right(0.6)
        elm.Resistor().right(2.4).label("R_EN 3.3k", loc="top")
        la = d.here
        elm.Dot()
        elm.Diode().down(1.6).reverse().label("D_EN\n1N4148", loc="top", ofst=0.25)
        elm.Ground()
        uo, op = ic(d, "U_EN", [("K", 3, "left"), ("A", 2, "left"), ("VO", 6, "right"),
                                ("VCC", 8, "top"), ("GND", 5, "bottom")],
                    (3.0, 2.4), (la[0] + 2.0, la[1] - 1.6), "U_EN HCPL-0601")
        elm.Wire("-|").at(la).to(op("A"))
        elm.Line().at(op("K")).left(0.5)
        elm.Ground()
        elm.Line().at(op("VCC")).up(0.4)
        elm.Vdd().label("5V (C_EN 100n)")
        elm.Ground().at(op("GND"))
        elm.Line().at(op("VO")).right(0.8)
        go = d.here
        elm.Dot()
        elm.Resistor().up(1.6).label("R_EP 4.7k", loc="bottom", ofst=0.25)
        elm.Vdd().label("3V3")
        tag(d, go, "GPIO7 (J1-26)", length=1.2)

        # LED'ler + jumper
        x0 = 15.0
        for i, (gpio, r, led) in enumerate((("GPIO6 (J1-31)", "R2 470", "LED2 yeşil OK"),
                                            ("GPIO5 (J1-29)", "R3 470", "LED3 kırmızı HATA"))):
            y = -i * 3.4
            elm.Line().at((x0, y)).right(0.4).label(gpio, loc="left")
            elm.Resistor().right().label(r)
            elm.LED().down(1.6).label(led, loc="bottom", ofst=0.25)
            elm.Ground()
        elm.Line().at((x0, -8.0)).right(0.6).label("GPIO26 (J1-37)", loc="left")
        j = d.here
        elm.Dot()
        elm.Switch().down(1.6).label("JP1 Wi-Fi jumper\ntakılı = sadece ev40m", loc="bottom", ofst=0.25)
        elm.Ground()
        elm.Resistor().at(j).up(1.6).label("R4 10k", loc="top", ofst=0.25)
        elm.Vdd().label("3V3")
    save(d, "6_sicaklik_rtc_led")


# ------------------------------------------------------------------ 7. sürücü arayüzü: besleme + analog
def drive_analog() -> None:
    with schemdraw.Drawing(show=False) as d:
        # yalıtımlı besleme
        ps, pp = ic(d, "PS1", [("Vin", 1, "left"), ("GND", 2, "left"), ("+Vo", 6, "right"),
                               ("0V", 4, "right")], (2.6, 2.0), (0, 0), "PS1 B2412S-2WR3 (1,5 kV)")
        tag(d, pp("Vin"), "V24 (C11 4µ7 50V)", side="left", length=1.2)
        tag(d, pp("GND"), "GND", side="left", length=1.2)
        elm.Line().at(pp("+Vo")).right(1.0)
        v12 = d.here
        elm.Dot()
        elm.Line().at(pp("0V")).right(1.0).label("SG", loc="right")
        elm.Resistor().at(v12).down(2.6).label("R12 1k\n(min. yük)", loc="bottom", ofst=0.1)
        elm.Label().label("SG", loc="bottom")
        elm.Line().at(v12).right(2.4).label("V12I (C12 10µ)", loc="top")
        ldo = d.here
        elm.Dot()
        u7, p7 = ic(d, "U7", [("IN", 3, "left"), ("OUT", 2, "right"), ("GND", 1, "bottom")],
                    (2.0, 1.4), (ldo.x + 1.8, ldo.y - 0.2), "U7 AMS1117-5.0")
        elm.Line().at(ldo).tox(p7("IN"))
        elm.Label().at(p7("GND")).label("SG", loc="bottom")
        tag(d, p7("OUT"), "V5I (C13 22µ tantal)", length=1.0)
        elm.Resistor().at(ldo).down(2.6).label("R13 1k2", loc="bottom", ofst=0.2)
        ref = d.here
        elm.Dot()
        elm.Zener().at(ref).down(1.6).reverse().label("U8 LM4040 5,000 V", loc="bottom", ofst=0.25)
        elm.Label().label("SG", loc="bottom")
        tag(d, ref, "V5REF (C14 1µ)", length=1.2)

        # yalıtımlı I2C
        y0 = -7.0
        u9, p9 = ic(d, "U9", [("SDA1", 2, "left"), ("SCL1", 3, "left"), ("VCC1", 1, "top"),
                              ("GND1", 4, "bottom"), ("SDA2", 7, "right"), ("SCL2", 6, "right"),
                              ("VCC2", 8, "top"), ("GND2", 5, "bottom")],
                    (2.8, 2.4), (0, y0), "U9 ISO1540")
        tag(d, p9("SDA1"), "GPIO2 SDA", side="left", length=1.0)
        tag(d, p9("SCL1"), "GPIO3 SCL", side="left", length=1.0)
        elm.Line().at(p9("VCC1")).up(0.3).label("3V3", loc="top")
        elm.Line().at(p9("GND1")).down(0.3).label("GND", loc="bottom")
        elm.Line().at(p9("VCC2")).up(0.3).label("V5I", loc="top")
        elm.Line().at(p9("GND2")).down(0.3).label("SG", loc="bottom")
        tag(d, p9("SDA2"), "SDA_I (R14 4k7→V5I)", length=1.0)
        tag(d, p9("SCL2"), "SCL_I (R15 4k7→V5I)", length=1.0)

        # DAC + op-amp
        y1 = -12.5
        u10, p10 = ic(d, "U10", [("SDA", 4, "left"), ("SCL", 5, "left"), ("VDD", 3, "top"),
                                 ("VSS", 2, "bottom"), ("VOUT", 1, "right")],
                      (2.2, 2.0), (0, y1), "U10 MCP4725 (0x60)")
        tag(d, p10("SDA"), "SDA_I", side="left", length=0.8)
        tag(d, p10("SCL"), "SCL_I", side="left", length=0.8)
        elm.Line().at(p10("VDD")).up(0.3).label("V5REF (DAC referansı)", loc="top")
        elm.Line().at(p10("VSS")).down(0.3).label("SG", loc="bottom")
        elm.Line().at(p10("VOUT")).right(1.4).label("0-5 V", loc="top")
        op = elm.Opamp(leads=True).flip().anchor("in2").label("U11A OPA2171\nV12I/SG", loc="center", ofst=(-0.3, 0))
        d.add(op)
        elm.Line().at(op.out).right(0.6)
        aob = d.here
        elm.Dot()
        elm.Resistor().right(2.0).label("R18 100")
        ao = d.here
        elm.Dot()
        elm.Line().right(1.2).label("J17-1  AO (0-10 V)", loc="right")
        elm.DiodeTVS().at(ao).down(1.6).label("D6 SMAJ12A", loc="bottom", ofst=0.2)
        elm.Label().label("SG", loc="bottom")
        elm.Resistor().at(aob).down(2.0).label("R16 10k %0,1", loc="right", ofst=0.1)
        fb = d.here
        elm.Dot()
        elm.Resistor().down(1.6).label("R17 10k %0,1", loc="right", ofst=0.1)
        elm.Label().label("SG", loc="bottom")
        elm.Line().at(fb).tox(op.in1.x - 0.4)
        elm.Line().toy(op.in1)
        elm.Line().tox(op.in1)
        elm.Label().at((op.out.x + 0.8, op.out.y + 1.3)).label("kazanç ×2 → 0-10 V", fontsize=9)

        # ADC
        y2 = -21.5
        u12, p12 = ic(d, "U12", [("SDA", 9, "left"), ("SCL", 10, "left"), ("VDD", 8, "top"),
                                 ("GND/ADDR", "1,2,3", "bottom"), ("AIN0", 4, "right"),
                                 ("AIN1", 5, "right"), ("AIN2", 6, "right"), ("AIN3", 7, "right")],
                      (2.6, 5.0), (0, y2), "U12 ADS1115 (0x48)")
        tag(d, p12("SDA"), "SDA_I", side="left", length=0.8)
        tag(d, p12("SCL"), "SCL_I", side="left", length=0.8)
        elm.Line().at(p12("VDD")).up(0.3).label("V5I", loc="top")
        elm.Line().at(p12("GND/ADDR")).down(0.3).label("SG", loc="bottom")
        tag(d, p12("AIN3"), "SG", length=0.6)
        for name, src, nr in (("AIN0", "J17-3  AI1", 1), ("AIN1", "J17-4  AI2", 2), ("AIN2", "AO geri okuma", 3)):
            elm.Line().at(p12(name)).right(0.6 + (3 - nr) * 0.0)
            elm.Resistor().right(2.6).label(f"R_A{nr}H 100k", loc="top", fontsize=9)
            elm.Line().right(0.6).label(src, loc="right")
        elm.Label().at((p12("AIN0").x - 4.0, y2 - 4.9)).label(
            "Her girişte: R_AnL 47k %0,1 ve C_An 100n → SG (10 V → 3,2 V); AI1/AI2'de D_An SMAJ12A.\n"
            "JP3/JP4 takılı: R_B1/R_B2 499 Ω → 0-20 mA = 0-10 V.  J17-2/5 = SG.", fontsize=9, halign="left")
    save(d, "7_surucu_analog")


# ------------------------------------------------------------------ 8. sürücü arayüzü: dijital
def drive_digital() -> None:
    with schemdraw.Drawing(show=False) as d:
        u, p = ic(d, "U13", [("SDA", 23, "left"), ("SCL", 22, "left"), ("INT", 1, "left"),
                             ("A0-A2", "21,2,3", "left"), ("VCC", 24, "top"), ("GND", 12, "bottom"),
                             ("P0.0", 4, "right"), ("P0.1", 5, "right"), ("P0.2", 6, "right"),
                             ("P0.3", 7, "right"), ("P1.0", 13, "right"), ("P1.1", 14, "right"),
                             ("P1.2", 15, "right")],
                  (3.0, 7.6), (0, 0), "U13 TCA9555 (0x20); P1.3-P1.7 → GND")
        tag(d, p("SDA"), "GPIO2 SDA", side="left", length=1.0)
        tag(d, p("SCL"), "GPIO3 SCL", side="left", length=1.0)
        tag(d, p("INT"), "GPIO25 (R19 10k → 3V3)", side="left", length=1.0)
        tag(d, p("A0-A2"), "GND", side="left", length=1.0)
        elm.Line().at(p("VCC")).up(0.4).label("3V3 (C20 100n)", loc="top")
        elm.Ground().at(p("GND"))
        for i in range(4):
            tag(d, p(f"P0.{i}"), f"DO{i + 1}_G", length=1.0)
        for i in range(3):
            tag(d, p(f"P1.{i}"), f"DI{i + 1}_G", length=1.0)

        # DOn: photoMOS kuru kontak (n = 1..4, DO1 = RUN, DO4 = RST)
        x0, y0 = 11.0, 2.0
        elm.Label().at((x0, y0 + 2.4)).label("Çıkış kanalı n = 1…4 (aynı devre)", halign="left")
        elm.Line().at((x0, y0)).right(0.8).label("DOn_G", loc="left")
        g = d.here
        elm.Dot()
        elm.Resistor().right(2.2).label("R_DOn 220")
        r_end = d.here
        k, pk = ic(d, "K_DOn", [("LED+", 1, "left"), ("LED−", 2, "left"), ("S1", 4, "right"),
                                ("S2", 3, "right")], (2.2, 1.8), (r_end.x + 1.0, r_end.y + 0.45), "K_DOn AQY212GS")
        elm.Wire("-|").at(r_end).to(pk("LED+"))
        elm.Line().at(pk("LED−")).left(0.4)
        elm.Ground()
        elm.Line().at(pk("S1")).right(1.2)
        c1 = d.here
        elm.Dot()
        elm.Line().right(1.6).label("J15 DOnA", loc="right")
        elm.Line().at(pk("S2")).right(1.2)
        c2 = d.here
        elm.Dot()
        elm.Line().right(1.6).label("J15 DOnB", loc="right")
        elm.DiodeTVS().at(c1).toy(c2).label("RV_DOn\nSMAJ33CA", loc="bottom", ofst=0.1)
        elm.Resistor().at(g).down(1.8).label("R_LDn 1k", loc="bottom", ofst=0.1)
        elm.LED().down(1.6).label("LED_DOn mavi", loc="bottom", ofst=0.1)
        elm.Ground()

        # DIn: AC girişli opto (n = 1..3; IN1 = arıza, IN2 = hazır, IN3 = STO/yedek)
        x1, y1 = 11.0, -6.0
        elm.Label().at((x1, y1 + 2.8)).label("Giriş kanalı n = 1…3 (aynı devre)", halign="left")
        o, po = ic(d, "U_DIn", [("C", 4, "left"), ("E", 3, "left"), ("A1", 1, "right"),
                                ("A2", 2, "right")], (2.2, 1.8), (x1 + 3.0, y1), "U_DIn LTV-814S (AC)")
        tag(d, po("C"), "3V3", side="left", length=0.6)
        elm.Line().at(po("E")).left(2.6)
        e = d.here
        elm.Dot()
        elm.Line().left(0.8).label("DIn_G", loc="left")
        elm.Resistor().at(e).down(2.2).label("R_DPn 10k ∥ C_DIn 100n", loc="bottom", ofst=0.1)
        elm.Ground()
        elm.Resistor().at(po("A1")).right(2.6).label("R_DIn 2k2 0,5 W")
        elm.Line().right(0.6).label("J16 DIn+", loc="right")
        elm.Line().at(po("A2")).right(3.2)
        elm.Line().right(0.0).label("J16 DIn−", loc="right")

        elm.Label().at((-3.0, -11.5)).label(
            "J15: 1-2 DO1 RUN, 3-4 DO2, 5-6 DO3, 7-8 DO4 RST — potansiyelsiz kontak, 60 V / 0,5 A AC/DC (NPN/PNP fark etmez).\n"
            "J16: 1 +24V (F3 PTC 200 mA), 2 0V, 3-4 F± arıza (sağlıklıyken kapalı = 1), 5-6 R± hazır, 7-8 S± STO geri bildirimi/yedek.\n"
            "Giriş akımı 24 V'ta ~10 mA (sürücü rölelerinin min. kontak yükü). Kutup fark etmez (AC opto).",
            fontsize=9, halign="left")
    save(d, "8_surucu_dijital")


if __name__ == "__main__":
    for fn in (power, opto_input, relay_output, rs485, analog, misc, drive_analog, drive_digital):
        fn()
        print("ok", fn.__name__)
