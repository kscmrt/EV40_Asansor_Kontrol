"""netlist.py'den README.md (bağlantı listesi, malzeme listesi, kanal
tabloları) ve tek dosyalık ev40_kart.html (şemalar gömülü) üretir.

Çalıştırma (controller klasöründen, önce draw.py):
    python hardware/ev40_kart/build_docs.py
"""
from __future__ import annotations

import html
import pathlib
import re
import sys
from collections import defaultdict

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
import netlist as nl  # noqa: E402

SHEETS = [
    ("1_guc", "1. Güç girişi ve 5 V regülatör"),
    ("2_opto_giris", "2. Kumanda girişi (6 kanal, n = 1…6)"),
    ("3_role_cikis", "3. Röle çıkışı (6 kanal, n = 1…6)"),
    ("4_rs485", "4. Yalıtımlı RS-485 (her marka Modbus RTU)"),
    ("5_basinc_adc", "5. Basınç sensörü (4-20 mA, Element ELT-PT) ve ADC (2 kanal, n = 1, 2)"),
    ("6_sicaklik_rtc_led", "6. Yağ sıcaklığı, RTC, durum LED'leri, Wi-Fi jumper"),
    ("7_surucu_analog", "7. Sürücü arayüzü: yalıtımlı besleme, I2C, AO 0-10 V, AI1/AI2"),
    ("8_surucu_dijital", "8. Sürücü arayüzü: TCA9555, kuru kontak çıkışlar, durum girişleri"),
]


def ref_key(ref: str):
    m = re.match(r"([A-Z_]+?)(\d*)([A-Z]?)$", ref)
    if not m:
        return (ref, 0, "")
    return (m.group(1), int(m.group(2) or 0), m.group(3))


def bom_rows():
    groups: dict[tuple[str, str], list[str]] = defaultdict(list)
    for ref, (value, package, _pins) in nl.PARTS.items():
        groups[(value, package)].append(ref)
    rows = []
    for (value, package), refs in groups.items():
        refs.sort(key=ref_key)
        rows.append((value, package, len(refs), ", ".join(refs)))
    rows.sort(key=lambda r: ref_key(r[3].split(",")[0]))
    return rows


def net_rows():
    rows = []
    for net, pins in sorted(nl.nets().items(), key=lambda kv: (not kv[0].startswith("GPIO"), kv[0])):
        rows.append((net, len(pins), " ".join(f"{r}.{p}" for r, p in sorted(pins, key=lambda x: ref_key(x[0])))))
    return rows


def pi_rows():
    used = nl.nets()
    rows = []
    for pin in range(1, 41):
        net = nl.PI_HEADER[pin]
        if net in nl.PI_UNUSED:
            use = "boş"
        else:
            others = sorted({r for r, _ in used.get(net, []) if r != "J1"}, key=ref_key)
            use = ", ".join(others) if others else "-"
        rows.append((pin, net, use))
    return rows


def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |")
    return "\n".join(out)


def build_readme():
    parts = [
        "# EV40 taşıyıcı kart — şema paketi",
        "",
        "Bu klasör, [docs/YENI_KART_TASARIMI.md](../../docs/YENI_KART_TASARIMI.md)'deki "
        "tasarımın şema ve bağlantı listesidir. **Henüz üretilmedi, prototipte "
        "denenmedi.** Değerler datasheet uygulama devrelerine göre seçildi.",
        "",
        "| Dosya | İçerik |",
        "|---|---|",
        "| `netlist.py` | Tek kaynak: her parçanın her pini hangi nete bağlı |",
        "| `check.py` | Kontroller: açık uç, kısa devre şüphesi, GPIO eşlemesinin `controller.yaml` ile aynılığı |",
        "| `draw.py` | Blok şemaları `sema/*.svg` olarak çizer (schemdraw) |",
        "| `build_docs.py` | Bu README'yi ve `ev40_kart.html`'i üretir |",
        "",
        "Yeniden üretmek için (controller klasöründen):",
        "",
        "```powershell",
        ".venv/Scripts/python.exe hardware/ev40_kart/check.py",
        "```",
        "",
        "`draw.py` için `pip install schemdraw` gerekir.",
        "",
        "KiCad veya EasyEDA'ya aktarırken: aşağıdaki **bağlantı listesi** "
        "her pinin netini verir; şemayı o programda bu listeye göre çizip "
        "ERC/DRC çalıştırın.",
        "",
        "## Şemalar",
        "",
    ]
    for name, title in SHEETS:
        parts += [f"### {title}", "", f"![{title}](sema/{name}.svg)", ""]
    parts += ["## Kanal tabloları", "", "### Girişler", "",
              md_table(["n", "GPIO", "İşlev", "Klemens (+ / −)"],
                       [(c, g, f, f"{t}-{p} / {t}-{m}") for c, g, f, t, p, m in nl.INPUTS]),
              "", "Giriş direnci R_INnA (+R_INnB), sinyal gerilimine göre:", "",
              md_table(["Sinyal", "Direnç"], list(nl.INPUT_R_BY_VOLTAGE.items())),
              "", "### Röle çıkışları", "",
              md_table(["n", "GPIO", "İşlev", "Klemens (COM / NO / NC)", "ULN2003 IN / OUT pini"],
                       [(c, g, f, f"{t}-1 / {t}-2 / {t}-3", f"{c} / {17 - c}") for c, g, f, t in nl.OUTPUTS]),
              "", "## Raspberry Pi konnektörü (J1)", "",
              md_table(["Pin", "Sinyal", "Kartta bağlı olduğu parçalar"], pi_rows()),
              "", "## Malzeme listesi (netlist'ten)", "",
              "Satın alma bağlantıları ve fiyatlar: tasarım belgesinin 5. bölümü.", "",
              md_table(["Değer", "Kılıf", "Adet", "Referanslar"], bom_rows()),
              "", "## Bağlantı listesi (net → pinler)", "",
              md_table(["Net", "Pin sayısı", "Pinler (parça.pin)"], net_rows()), ""]
    (HERE / "README.md").write_text("\n".join(parts), encoding="utf-8")


def svg_inline(name: str) -> str:
    s = (HERE / "sema" / f"{name}.svg").read_text(encoding="utf-8")
    s = re.sub(r"<\?xml[^>]*>", "", s)
    s = re.sub(r"<!DOCTYPE[^>]*>", "", s)
    return s


def html_table(head, rows, cls=""):
    th = "".join(f"<th>{html.escape(str(h))}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="tw"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>'


def build_html():
    sheets = "".join(
        f'<section id="{n}"><h3>{html.escape(t)}</h3><div class="sheet">{svg_inline(n)}</div></section>'
        for n, t in SHEETS)
    nav = "".join(f'<a href="#{n}">{html.escape(t.split(" ", 1)[1].split("(")[0])}</a>' for n, t in SHEETS)
    inputs = html_table(["n", "GPIO", "İşlev", "Klemens + / −"],
                        [(c, g, f, f"{t}-{p} / {t}-{m}") for c, g, f, t, p, m in nl.INPUTS])
    rin = html_table(["Kumanda sinyali", "R_INnA (+R_INnB)"], list(nl.INPUT_R_BY_VOLTAGE.items()))
    outputs = html_table(["n", "GPIO", "İşlev", "Klemens COM / NO / NC", "ULN2003 IN / OUT"],
                         [(c, g, f, f"{t}-1 / {t}-2 / {t}-3", f"{c} / {17 - c}") for c, g, f, t in nl.OUTPUTS])
    pi = html_table(["Pin", "Sinyal", "Kartta"], pi_rows(), "compact")
    bom = html_table(["Değer", "Kılıf", "Adet", "Referanslar"], bom_rows())
    nets = html_table(["Net", "Pin", "Pinler (parça.pin)"], net_rows(), "compact")
    n_parts, n_nets = len(nl.PARTS), len(nl.nets())
    page = f"""<!DOCTYPE html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>EV40 taşıyıcı kart — şema</title>
<meta name="claude:search" content="Elektrik şeması ve bağlantı listesi: Raspberry Pi üstüne takılan hidrolik asansör kontrol kartı. Blok şemalar (güç, opto girişler, röle çıkışları, RS-485, 4-20 mA ADC, RTC), Pi pin tablosu, malzeme listesi ve net listesi tek sayfada. Devre şeması, PCB öncesi tasarım dokümanı, HAT kartı.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600&display=swap">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#e9eaec,#141517);--card:light-dark(#fff,#1d1e21);--fg:light-dark(#111,#ecedef);--mut:light-dark(#55585e,#a3a6ad);--line:light-dark(#d3d5d9,#2e3034);--acc:#ff4f00;--warnbg:light-dark(#fff1e8,#2a1c14)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
:root[data-theme=dark] .sheet svg{{filter:invert(.92) hue-rotate(180deg)}}
@media (prefers-color-scheme:dark){{:root:not([data-theme=light]) .sheet svg{{filter:invert(.92) hue-rotate(180deg)}}}}
*{{box-sizing:border-box;min-width:0}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 Geist,system-ui,"Segoe UI",sans-serif;overflow-x:clip}}
main{{max-width:1240px;margin:0 auto;padding:28px 16px 80px}}
h1{{font-size:clamp(30px,5vw,48px);line-height:1.05;font-weight:500;margin:0 0 10px}}
h2{{font-size:22px;font-weight:600;margin:44px 0 12px;padding-top:10px;border-top:2px solid var(--fg)}}
h3{{font-size:17px;font-weight:600;margin:26px 0 8px}}p,li{{max-width:75ch}}.mut{{color:var(--mut)}}
.warn{{background:var(--warnbg);border-left:4px solid var(--acc);padding:10px 14px;max-width:none}}
nav{{display:flex;flex-wrap:wrap;gap:6px;margin:16px 0}}nav a{{color:var(--fg);text-decoration:none;border:1px solid var(--line);padding:6px 12px;font-size:14px;background:var(--card)}}nav a:hover,nav a:focus-visible{{border-color:var(--acc);outline:none}}
.sheet{{background:#fff;border:1px solid var(--line);padding:12px;overflow-x:auto}}.sheet svg{{max-width:100%;height:auto;display:block}}
.tw{{overflow-x:auto;border:1px solid var(--line);background:var(--card)}}
table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-weight:600}}tr:last-child td{{border-bottom:0}}
table.compact td{{padding:3px 10px;font-family:ui-monospace,Consolas,monospace;font-size:13px}}
.grid{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px}}@media(max-width:820px){{.grid{{grid-template-columns:minmax(0,1fr)}}}}
code{{font-family:ui-monospace,Consolas,monospace;font-size:.92em;overflow-wrap:anywhere}}
b.acc{{color:var(--acc)}}
</style></head><body><main>
<h1>EV40 taşıyıcı kart — şema</h1>
<p class="mut">Raspberry Pi Zero 2 W üstüne takılan kart: 6 opto giriş, 6 röle çıkış, RS-485 (Yaskawa), 2 × 4-20 mA, DS18B20, PCF8523 RTC. {n_parts} parça, {n_nets} net.</p>
<p class="warn"><b>Durum:</b> tasarım taslağı, üretilmedi ve denenmedi. Değerler datasheet uygulama devrelerinden. Kesin bağlantılar alttaki bağlantı listesindedir; bir otomatik kontrol (açık uç, kısa devre şüphesi, GPIO eşlemesinin yazılımla aynılığı) bu listeden geçti. KiCad/EasyEDA'da çizip ERC/DRC çalıştırmadan üretime vermeyin.</p>
<nav>{nav}<a href="#kanallar">Kanallar</a><a href="#pi">Pi pinleri</a><a href="#bom">Malzeme</a><a href="#netler">Bağlantı listesi</a></nav>
<h2>Yazılım uyumu</h2>
<p>GPIO numaraları mevcut <code>controller.yaml</code> ile aynı: girişler 27/22/24/23/17, valfler 19/18/12, alarmlar 20/21, LED 6/5, Wi-Fi jumper 26, UART 14/15, SPI0 CE0, 1-Wire GPIO4. Girişler sinyal varken yüksek okunur (yazılımdaki <code>PUD_DOWN</code> ile aynı). RS-485 otomatik yönlü, alıcı hep açık: <code>local_echo: true</code> aynen çalışır. Eklenenler: GPIO16 yedek giriş, GPIO13 yedek çıkış, I2C RTC (<code>dtoverlay=i2c-rtc,ds3231</code>).</p>
<h2>Şemalar</h2>
<p class="mut">Tekrarlanan kanallar bir kez çizildi; <i>n</i> kanal numarasıdır.</p>
{sheets}
<h2 id="kanallar">Kanal tabloları</h2>
<div class="grid"><div><h3>Girişler</h3>{inputs}</div><div><h3>Giriş direnci</h3>{rin}<p class="mut">Sinyal gerilimini sahada ölçün. 110/230 V'ta giriş ile Pi tarafı arasında ≥ 6 mm mesafe ve PCB yarığı.</p></div></div>
<h3>Röle çıkışları</h3>{outputs}
<p class="mut">HF41F röle kontakları DC'de 30 V'a kadar anma değerli (6 A). Valf bobinleri 48/110 V DC ise başka röle ya da ara kontaktör gerekir.</p>
<h2 id="pi">Raspberry Pi konnektörü (J1)</h2>{pi}
<h2 id="bom">Malzeme listesi</h2>
<p class="mut">Bağlantı listesinden otomatik. Satın alma bağlantıları ve görülen fiyatlar tasarım belgesinde (<code>docs/YENI_KART_TASARIMI.md</code>, bölüm 5).</p>{bom}
<h2 id="netler">Bağlantı listesi (net → pinler)</h2>{nets}
</main></body></html>"""
    (HERE / "ev40_kart.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    build_readme()
    build_html()
    print("README.md ve ev40_kart.html yazıldı")
