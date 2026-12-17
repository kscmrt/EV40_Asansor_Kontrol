"""Kart üst görünümünün üstüne dış bağlantıları (hangi kablo hangi pine) çizer.

Girdi: out/kart_ust.png (run_all.sh üst görünüm) ve
out/terminaller.json (export_terminals.py). Çıktı: out/baglanti_semasi.png

  python wiring_image.py      (matplotlib gerekir)
"""
import json
import pathlib
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.image as mpimg
import matplotlib.pyplot as plt

HERE = pathlib.Path(__file__).resolve().parent
img = mpimg.imread(HERE / "out" / "kart_ust.png")
pads = json.load(open(HERE / "out" / "terminaller.json", encoding="utf-8"))

# Kartın görseldeki yeri ve ölçeği kart_ust.png'den bulunur (arka plan koyu,
# kart kenarı en dış açık renkli dikdörtgen). Kart ölçüsü build_pcb.py'den.
import sys  # noqa: E402
sys.path.insert(0, str(HERE))
import numpy as np  # noqa: E402
_src = (HERE / "build_pcb.py").read_text(encoding="utf-8")
BW, BH = (float(v) for v in re.search(r"^W, H = ([\d.]+), ([\d.]+)", _src, re.M).groups())
_mask = img[:, :, :3].sum(axis=2) > 0.25
_ys, _xs = np.where(_mask)
_bx0, _bx1, _by0, _by1 = _xs.min(), _xs.max(), _ys.min(), _ys.max()
S = (_bx1 - _bx0) / BW                 # px/mm
X0, Y0 = float(_bx0), float(_by0)      # kartın sol üst köşesi (px)
M = 40                                 # kesme payı, px
CROP = (int(_bx0) - M, int(_by0) - M, int(_bx1) + M, int(_by1) + M)
OX, OY = 860, 470                      # kesilen görselin tuval üzerindeki yeri


def px(x, y):
    """kart mm -> tuval px"""
    return X0 + S * x - CROP[0] + OX, Y0 + S * y - CROP[1] + OY


def center(ref):
    xs, ys = zip(*pads[ref].values())
    return px(sum(xs) / len(xs), sum(ys) / len(ys))


TOP, LEFT, RIGHT, BOTTOM, ISO = "#1f6fb2", "#b26a00", "#a3262a", "#2c7a3f", "#6a3fa0"
# Kutular tuval koordinatında; kartın kenarlarına göre: üst (röleler, J11),
# sol (J17, J15), sağ (J10, Pi), alt (J16, J2, J3, J14, J18, J13, J12).
_W = CROP[2] - CROP[0]
_H = CROP[3] - CROP[1]
RX, BY = OX + _W + 40, OY + _H + 60    # sağ sütun x, alt sıra y
CALLOUTS = {
    "J11": ("J11  SÜRÜCÜ RS-485 / Modbus  (yalıtımlı)\nA → sürücü A / D+    B → sürücü B / D−\n"
            "SG → sürücü haberleşme ortak ucu\nJP2: hat sonu 120 Ω   JP5: bias", (30, 150), ISO),
    "J17": ("J17  SÜRÜCÜ ANALOG  (yalıtımlı)\nAO → sürücü analog giriş (0-10 V = max Hz)\n"
            "SG → sürücü analog ortak (AC/GND/COM)\nAI1, AI2 ← sürücü analog çıkışları\n"
            "(isteğe bağlı; JP3/JP4 takılı = 0-20 mA)", (30, 520), ISO),
    "J15": ("J15  ÇIKIŞ Ç4-Ç7  (kuru kontak, 60 V 0,5 A)\nişlevi web arayüzünde seçilir\n"
            "Klemens modlu sürücüde:\nÇ4 → sürücü ileri çalış + ortak, Ç7 → arıza reset", (30, 900), LEFT),
    "J16": ("J16  GİRİŞ G2-G4  (24 V DC, opto)\nkuru kontak: +24V → kontak → G2+,  G2− → 0V\n"
            "işlevi web arayüzünde seçilir\nKlemens modlu sürücüde G2 = arıza kontağı\n"
            "(sağlıklıyken KAPALI)", (30, BY), BOTTOM),
    "J2": ("J2  KUMANDA GİRİŞLERİ 1-3 (opto)\nA±  yukarı yavaş\nB±  yukarı hızlı\nD±  aşağı yavaş",
           (780, BY + 120), BOTTOM),
    "J3": ("J3  KUMANDA GİRİŞLERİ 4-6\nC±  aşağı hızlı\nI±  revizyon\nG1±  programlanabilir (230 V AC)",
           (1260, BY + 120), BOTTOM),
    "J14": ("J14  YAĞ SICAKLIĞI DS18B20\n1 3V3  ← kırmızı\n2 DATA ← sarı\n3 0V   ← siyah",
            (1640, BY + 120), BOTTOM),
    "J18": ("J18  KUYU ENKODERİ\n1 0V   ← enkoder 0V\n2 +24V → enkoder +V\n3 A    ← enkoder A\n"
            "(ayrıntı: aşağıdaki çizim)", (1990, BY + 120), BOTTOM),
    "J13": ("J13  YEDEK 4-20 mA girişi", (2330, BY + 270), BOTTOM),
    "J12": ("J12  BASINÇ SENSÖRÜ  Element ELT-PT\n(4-20 mA)  sensör (+) → +24V\nsensör (−) → SIG\n"
            "GND: boş (ekran)", (2560, BY + 40), BOTTOM),
    "J10": ("J10  BESLEME 24 VDC (panodan)\n+ → +24V    − → 0V\n(F1 2 A sigorta kartta)", (RX, 520), LEFT),
    "J1": ("J1  Raspberry Pi Zero 2 W\nkartın ALTINA takılır\n(bileşen yüzü karta dönük, 4× M2.5)",
           (RX, 900), TOP),
}
RELAY_TEXT = {
    "J4": "K1  YUKARI VALF",
    "J5": "K2  AŞAĞI VALF 1",
    "J6": "K3  AŞAĞI VALF 2",
    "J7": "K4  ALARM 1",
    "J8": "K5  ALARM 2",
    "J9": "K6  YEDEK ÇIKIŞ",
}
RELAY_TEXT.update({"J7": "Ç1  RÖLE K4", "J8": "Ç2  RÖLE K5", "J9": "Ç3  RÖLE K6"})
for i, (ref, name) in enumerate(RELAY_TEXT.items()):
    extra = ("C → valf hattı\nNO → valf bobini" if "VALF" in name else
             "C / NO / NC\nişlevi arayüzde\n" + {"J7": "(varsayılan alarm 1)", "J8": "(varsayılan alarm 2)",
                                                  "J9": "(varsayılan boş)"}[ref])
    CALLOUTS[ref] = (f"{ref}  {name}\n{extra}", (860 + i * 400, 150 + (i % 2) * 150), RIGHT)

fig_w, fig_h = RX + 620, BY + 1180
EY = BY + 440                          # enkoder çiziminin üst kenarı
fig = plt.figure(figsize=(fig_w / 100, fig_h / 100), dpi=100)
ax = fig.add_axes([0, 0, 1, 1])
x0, y0, x1, y1 = CROP
ax.imshow(img[y0:y1, x0:x1], extent=(OX, OX + x1 - x0, OY + y1 - y0, OY), zorder=1)
ax.set_xlim(0, fig_w)
ax.set_ylim(fig_h, 0)
ax.axis("off")
fig.patch.set_facecolor("white")
ax.text(fig_w / 2, 20, "EV40 kart — dış bağlantılar (üstten görünüm)", ha="center", va="top",
        fontsize=30, weight="bold")
ax.text(fig_w / 2, 80, "Mor: yalıtımlı sürücü tarafı (SG). Klemens pin adları kart üstünde de yazılı. "
        "Röle: C = ortak, NO = normalde açık.", ha="center", va="top", fontsize=16, color="#444")

for ref, (text, (bx, by), col) in CALLOUTS.items():
    tx, ty = center(ref)
    ax.annotate(text, xy=(tx, ty), xytext=(bx, by), fontsize=15, color="#111",
                va="top", ha="left", zorder=5,
                bbox=dict(boxstyle="round,pad=0.5", fc="white", ec=col, lw=2.5),
                arrowprops=dict(arrowstyle="-|>", color=col, lw=2.5, shrinkA=0, shrinkB=4,
                                connectionstyle="arc3,rad=0.0"))
    ax.plot([tx], [ty], "o", ms=12, mfc="none", mec=col, mew=3, zorder=6)

# ---- Kuyu enkoderi kablolama çizimi (J18) ----
ax.add_patch(plt.Rectangle((30, EY), fig_w - 60, 700, fill=False, ec=BOTTOM, lw=2.5, zorder=2))
ax.text(60, EY + 25, "KUYU ENKODERİ BAĞLANTISI  (J18)", fontsize=24, weight="bold", va="top",
        color=BOTTOM)
# Enkoder kutusu
ex, ey = 120, EY + 120
ax.add_patch(plt.Rectangle((ex, ey), 420, 470, fc="#f4f4f4", ec="#333", lw=2.5, zorder=3))
ax.text(ex + 210, ey + 30, "ARTIMLI ENKODER", ha="center", va="top", fontsize=18, weight="bold")
ax.text(ex + 210, ey + 70, "24 V HTL, 360-1024 darbe/tur\nçıkış: PUSH-PULL veya PNP\n"
        "(NPN açık kollektör ÇALIŞMAZ)", ha="center", va="top", fontsize=14, linespacing=1.4)
# Kart klemensi
jx, jy = 1500, EY + 120
ax.add_patch(plt.Rectangle((jx, jy), 300, 470, fc="#e8f2ea", ec=BOTTOM, lw=2.5, zorder=3))
ax.text(jx + 150, jy + 30, "J18 (kartta)", ha="center", va="top", fontsize=18, weight="bold")
pins = [("1  0V", "0V"), ("2  +24V", "+V"), ("3  A", "A")]
wires = {"+V": ("#b03020", "+V  (genelde kahverengi)"), "0V": ("#1f4fb2", "0V  (genelde mavi / beyaz)"),
         "A": ("#111111", "A çıkışı  (genelde siyah)")}
src_y = {"0V": ey + 200, "+V": ey + 290, "A": ey + 380}   # klemens sırası: çapraz yok
for i, (label, w) in enumerate(pins):
    py = jy + 110 + i * 75
    ax.plot([jx, jx + 22], [py, py], color="#333", lw=3, zorder=4)
    ax.text(jx + 35, py, label, va="center", fontsize=15, color="#111", zorder=5)
    if w:
        col, name = wires[w]
        sy = src_y[w]
        ax.plot([ex + 420, ex + 420 + 60], [sy, sy], color=col, lw=4, zorder=4)
        mid = ex + 420 + 60 + i * 30 + 300
        ax.plot([ex + 480, mid, mid, jx], [sy, sy, py, py], color=col, lw=4, zorder=4)
        ax.text(ex + 400, sy, name, ha="right", va="center", fontsize=14, color=col, zorder=5)
ax.text(ex + 210, ey + 440, "B, Z, Ā, B̄ uçları: BAĞLANMAZ\n(her biri ayrı yalıtılır)", ha="center",
        va="center", fontsize=13, color="#a3262a")
# Ekran
ax.plot([ex + 210, ex + 210], [ey + 470, ey + 530], color="#777", lw=2, ls="--", zorder=4)
ax.plot([ex + 210, jx - 60, jx - 60], [ey + 530, ey + 530, jy + 110], color="#777", lw=2,
        ls="--", zorder=4)
ax.text(ex + 260, ey + 545, "kablo ekranı: yalnız kart tarafında 0V'a", fontsize=13, color="#555", va="top")
notes = ("• +24V ucu kartta 200 mA PTC (F4) ile sigortalı.\n"
         "• A = 24 V iken opto LED'i ~6,8 mA çeker (R_EN 3,3 kΩ).\n"
         "• Enkoder regülatör kasnağının miline bağlanır\n   (esnek kaplin veya delik mil + tork kolu).\n"
         "• Kasnak çapını halat ortasından ölçün; web arayüzü\n   Kuyu sekmesine girin.\n"
         "• Ekranlı kablo; motor ve kontaktör kablolarından\n   ayrı götürün.\n"
         "• Yön enkoderden değil kumanda sinyalinden alınır:\n   yalnız A kanalı kullanılır.")
ax.text(2000, EY + 120, notes, fontsize=16, va="top", linespacing=1.5)

out = HERE / "out" / "baglanti_semasi.png"
fig.savefig(out, dpi=100, facecolor="white")
print("yazıldı:", out)
