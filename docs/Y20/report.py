"""Build the review note from the example sweep with PyMuPDF."""
import csv
from pathlib import Path
import pymupdf as f

base = Path(__file__).resolve().parent
out = base.parents[1] / "output/pdf"
out.mkdir(exist_ok=True, parents=True)
data = list(csv.DictReader((base / "EXAMPLE.csv").open(encoding="ascii")))
doc = f.open()
navy = (.07, .16, .25)
teal = (.0, .45, .43)
orange = (.79, .34, .07)
grey = (.84, .89, .91)
toc = []


def block(x, y, w, h, text, size=11, color="#163046", bold=False, center=False):
    weight = "bold" if bold else "normal"
    align = "center" if center else "left"
    style = f"body{{font-family:sans-serif;color:{color};font-size:{size}pt;font-weight:{weight};line-height:1.25;text-align:{align}}}"
    space, scale = page.insert_htmlbox((x, y, x+w, y+h), text, css=style)
    assert scale >= .94, (text, scale)


def start(title):
    global page
    page = doc.new_page(width=595, height=842)
    toc.append([1, title, len(doc)])
    page.draw_rect((0, 0, 595, 48), fill=navy, color=None)
    block(34, 14, 470, 27, "EV40-PRO   /   Y20      •      TASARIM İNCELEMESİ", 11, "white", True)
    block(505, 14, 70, 24, f"0{len(doc)} / 04", 11, "white")
    block(34, 68, 531, 50, title, 23, bold=True)
    page.draw_line((35, 793), (560, 793), color=teal)
    block(35, 802, 525, 26, "17.12.2026    /    MÜHENDİSLİK TASLAĞI    •    ÜRETİM VE SAHA ONAYI YOK", 9, "#546c78", True)


def row(y, left, right, h=58):
    page.draw_line((35, y), (560, y), color=grey)
    block(35, y+8, 132, h-9, left, 11, "#006e68", True)
    block(170, y+8, 389, h-9, right)


def warning(text):
    page.draw_rect((35, 710, 559, 777), fill=(1, .94, .85), color=None)
    block(46, 719, 501, 54, text, 11, "#70390d")


start("İki kanallı PWM güç katı")
block(35, 115, 525, 64, "Y20’de kontrol elektroniği ile oransal valfler ayrı pozitif besleme yolları kullanır. Her kanal için 2,5 A tasarım hedefi, iki bobinde toplam 120 W nominal yük anlamına gelir.", 12)
block(35, 184, 525, 26, "01    /    GÜÇ DAĞILIMI", 11, "#006e68", True)
for y, x, x2 in [(238, 175, 218), (238, 343, 383), (323, 175, 218), (391, 198, 218), (323, 343, 383), (391, 343, 383)]:
    page.draw_line((x, y), (x2, y), color=teal, width=1.6)
    page.draw_polyline([(x2-6,y-4),(x2,y),(x2-6,y+4)], color=teal, width=1.6)
page.draw_line((198, 323), (198, 391), color=teal, width=1.6)
for y, texts in [(238, ["J10 • Kart", "F1 / D1", "V24 → U17 izleme"]),
                 (323, ["J25 • PWM", "F6 / Kanal 1", "J22 • Pin 1 ve 2"]),
                 (391, ["", "F7 / Kanal 2", "J22 • Pin 3 ve 4"])]:
    for x, w, t in zip([35, 218, 383], [140,125,176], texts):
        if not t:
            continue
        page.draw_rect((x,y-22,x+w,y+22),fill=navy if x==35 else (.89,.95,.95),color=None)
        block(x+2,y-9,w-4,25,t,11,"white" if x==35 else "#133549",True,True)
block(35, 427, 522, 46, "Şema işlevsel akışı gösterir. GND ortaktır. J20 röle bobini devresi burada gösterilmemiştir. J22’nin iki pozitif ucu sigorta sonrasında ayrılır.", 10)
row(479,"Sürücü","U14 komutları U18 üzerinden iki MOSFET’e gider. J26 regüle 12 V ve 3,3 V seviyesinde OE_N mantık hattı taşır.",72)
row(551,"Akım algılama","50 mΩ şöntte 2,5 A için 125 mV ve 0,3125 W hesaplanır. INA180A1 kazancı ile ideal çıkış 2,50 V olur.",72)
row(623,"Kart ölçüsü","230 × 115 mm, dört katman. Y19’a göre genişlik 30 mm arttı. Kutu ve sabitleme delikleri tekrar doğrulanmalıdır.",72)
warning("U17 yalnızca J10’dan türeyen V24 hattını izler. J25 kesilse bile ekranda 24 V görülebilir. Yazılım kilidi kartta enerjinin kesildiğini göstermez.")

start("Şönt ölçümü ve bobin akımı")
block(35,115,522,67,"Örnek hesap    /    24 V, 9,6 Ω, 40 mH, 180 Hz<br>Değerler örnek bir doğrusal yük içindir. Gerçek valfin elektriksel özellikleri henüz bilinmiyor.",12)
block(35,197,258,25,"●    Ortalama bobin akımı",11,"#00736e",True)
block(280,197,260,25,"●    Ortalama şönt akımı",11,"#b94f0c",True)
for v in range(6):
    y=440-v*40
    page.draw_line((76,y),(542,y),color=grey)
    block(30,y-8,45,18,("%.1f"%(v/2)).replace(".",",")+" A",9)
for i in range(5):
    block(53+i*116.5,446,46,22,"%"+str(i*25),10,center=True)
for name, color in [("mean_coil_a",teal),("mean_shunt_a",orange)]:
    page.draw_polyline([(76+float(r["duty_pct"])*4.66,440-float(r[name])*80) for r in data],color=color,width=2.5)
block(35,472,525,22,"PWM görev oranı",10,center=True)
row(505,"Yüzde 50","Modelde bobin ortalaması 1,211 A, şönt ortalaması 0,628 A. MOSFET kapandığında bobin akımı diyot üzerinden sürer.",65)
row(570,"Yüzde 100","Kanal başına 2,481 A hesaplanır. Şönt kaybı 0,308 W, MOSFET iletim kaybı 0,154 W olur.",65)
row(635,"Varsayımlar","MOSFET 25 mΩ, diyot 0,65 V. Isınma, doyum, kablo ve anahtarlama kayıpları hesaba dahil edilmedi.",65)
warning("Asenkron ADC örnekleri grafikteki ortalamalara eşit olmayabilir. J22 akım sınırlaması veya kısa devre koruması için bu ölçüme güvenilmemelidir.")

start("Doğrulama ve açık konular")
block(35,113,520,62,"Aşağıdaki kayıtlar tasarım incelemesinde kullanılacak kanıtları tanımlar. Her bir sonuç, denenen kart ve bobin kimliğiyle birlikte kaydedilmelidir.",12)
items=[
("01   Güç kaynağı","J25 ön koruması, ters kutup engeli, kaynağın kısa devre akımı ve F6/F7 kesme eğrisi birlikte doğrulanmalı."),
("02   Yerleşim","Güç yollarının nihai genişliği, geçiş delikleri, şönt ölçüm dalları, sürücü besleme çevrimi ve ortak dönüş yolu incelenmeli."),
("03   Bobin","Model, izin verilen akım, soğuk ve sıcak direnç, endüktans ve bırakma süresi üretici belgesine bağlanmalı."),
("04   Koruma","İzin kaybı, açılış, I²C kesintisi ve MOSFET kısa devresi için bağımsız enerji kesme yolu doğrulanmalı."),
("05   Sıcaklık","Hareketli sistemden ayrılmış deney düzeneğinde, iki kanalın eşzamanlı sürekli ve kısmi yük ölçümleri kaydedilmeli."),
("06   Ölçüm","Şönt, akım probu, kapı ve dren gerilimleri zaman eşlemeli karşılaştırılmalı. U17 kanal ölçekleri doğrulanmalı."),
("07   Sürüm","Nihai PCB, DRC raporu, parça kodları, üretici çizimleri ve deney tutanakları aynı sürüm kimliğiyle arşivlenmeli.")]
for i,(a,b) in enumerate(items):
    row(184+74*i,a,b,74)
warning("Bu inceleme bir bağlantı talimatı değildir. Parça adayları ve kaynak bağlantıları docs/Y20/README.md içinde yer alır. J22 yazılım kilidi korunmuştur.")
start("Y20-B kartının kontrol sonuçları")
block(35,114,525,29,"17 Aralık 2026    /    230 × 115 mm    /    Dört katman    /    290 parça    /    218 ağ",11)
page.insert_image(f.Rect(35,145,560,422),filename=str(base/"Y20_B.png"))
block(35,425,524,32,"KiCad üst görünüşü. Görsel, kartın sayısal modelinden oluşturuldu.",10,"#546c78")
row(461,"Bağlantı","U3 pin 2 ve U17 pin 2–3 için GND sürekliliği doğrulandı. Etkin KiCad kurallarında 0 hata, 0 uyarı ve 0 bağlantısız öğe.",60)
row(521,"Bakır geometrisi","U1 altında 1,1 mm aralıkta 21 termal via var. PWM besleme yolu en az 2,50 mm, kanal ve şönt yolları en az 1,25 mm.",60)
row(581,"Tekrarlanabilirlik","Kayıtlı B rotasından geçici klasörde yeniden oluşturulan PCB de geçti. Yazılım paketinde 563 test geçti ve 2 test atlandı.",60)
row(641,"Kontrol kapsamı","Yedi devre dışı denetim ile ayrıntılı iz ve via ölçümleri DOGRULAMA.txt dosyasında listelenmiştir.",60)
warning("Bu değerler CAD ve yazılım kontrollerinden alınmıştır. Bobin etiket verisi bulunamadı. Eşzamanlı akım, sıcaklık ve koruma deneyleri fiziksel kart üzerinde yapılmadı.")
doc.set_toc(toc)
doc.set_metadata({"title":"EV40-PRO Y20 • PWM tasarım incelemesi"})
pdf=out/"EV40_Y20_inceleme.pdf"
doc.save(pdf,garbage=4,deflate=True)
with f.open(pdf) as check:
    for i,p in enumerate(check):
        assert toc[i][1] in p.get_text()
        p.get_pixmap(matrix=f.Matrix(.55,.55)).save(base.parents[1]/f"tmp/pdfs/r{i}.png")
