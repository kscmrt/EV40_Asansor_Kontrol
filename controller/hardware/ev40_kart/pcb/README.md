# EV40 kart — PCB (KiCad 10), revizyon Y9

`../netlist.py`'deki bağlantı listesinden otomatik üretilir. Elle çizilmiş
bir şema (.kicad_sch) yok; şema çizimleri `../sema/`'da (`../draw.py` üretir).

| Dosya | İş |
|---|---|
| `pi_model.py` | Pi Zero 2 W basit 3B modeli (yalnız görsel/kutu ölçüsü) |
| `dcdc_footprint.py` | B2412S-2WR3 DC-DC modülün footprint ve 3B modeli |
| `build_pcb.py` | Footprint atama, net atama, yerleşim, kart kenarı, delikler, yalıtım şeridi, net sınıfları (`.kicad_pro`, `.kicad_dru`) |
| `export_dsn.py` | Freerouting için Specctra DSN |
| `finish_pcb.py` | Freerouting sonucunu (SES) alır, dört katmana GND/SG dökümü |
| `silk_fix.py` | Parça referans yazılarını boş yere taşır |
| `drc_summary.py` | KiCad DRC özeti; hata varsa çıkış kodu 1 |
| `check_iso_placement.py` | Yalıtımlı (SG) parçalar yalıtımlı bölgede mi |
| `run_all.sh` | Yukarıdakileri sırayla çalıştırır; Gerber/delik/dizgi dosyalarını, görselleri ve 3B modeli üretir |
| `export_terminals.py` | Klemens/jumper konumları → `out/terminaller.json` |
| `jlc_export.py` | JLCPCB BOM + CPL ve okunur parça listesi → `out/jlc/` |
| `wiring_image.py` | Müşteri bağlantı şeması → `out/baglanti_semasi.png` |

Çalıştırma (controller klasöründen, Git Bash):

```
bash hardware/ev40_kart/pcb/run_all.sh
```

`ROTA_ATLA=1` verilirse yönlendirme atlanır, önceki `out/ev40_kart.ses`
kullanılır (yalnız yerleşim değişmediyse).

`run_all.sh` bitince ayrıca çalıştırılır: `export_terminals.py` ve
`jlc_export.py` (KiCad python), sonra `wiring_image.py` (matplotlib'li python).

Gerekli: KiCad 10 (`C:\Program Files\KiCad\10.0`), Freerouting CLI 2.6.0
(`C:\Users\Asus\tools\freerouting\cli\freerouting-cli.exe`).

## Kart

- 180 × 110 mm, **4 katman**, 1,6 mm FR-4, 1 oz dış bakır.
  İç katmanlar çoğunlukla GND / SG dökümü, kalan izler için de kullanılır.
- Delikler: 4 köşede M3, Pi Zero için 4 adet M2.5. **Pi vidaları ve aralık
  parçaları NAYLON olmalı** (metal vida 230 V bakıra 5 mm kuralının içine girer).
- **Pi Zero 2 WH** (başlığı lehimli, pinler yukarı) kartın **altında** durur;
  bu kart HAT gibi üstüne oturur. 2×20 dişi soket (J1) kartın **alt** yüzündedir
  ve elle lehimlenir. Diğer bütün parçalar üst yüzde.
- Sürücü tarafı (RS-485, analog, SG) yalıtımlı bölgededir; yalıtım şeridi
  boyunca en az 2,5 mm bakır aralığı (`.kicad_dru` "yalitim" kuralı).
- Net sınıfları (iz / aralık, mm): Default 0,25/0,2; Power 1,0/0,2;
  Contact (röle kontakları) 2,0/1,5; Input (kumanda girişleri) 0,4/0,8;
  Iso 0,3/0,15.
- **230 V AC yalıtımı (Y9):** Input ve Contact sınıfı (şebeke) bakır ile diğer
  her bakır (GND/SG dökümü, düşük gerilim izleri, Pi) arasında her katmanda en
  az **5,0 mm** (`.kicad_dru` "sebeke_230V" kuralı; Freerouting'e de aynı
  aralık verilir). Hedef: IEC 60664-1 / EN 62368-1, 250 V, aşırı gerilim
  kategorisi II, kirlilik derecesi 2, güçlendirilmiş yalıtım (hava aralığı
  ≥ 3,0 mm, yüzey kaçağı ≥ 5,0 mm; yarık yok, bu yüzden 5,0 mm her yerde).
  Aynı şebeke ağları arasındaki aralık (ör. röle COM–NO) sınıf kuralıyla kalır.
  Yerleşim de bu kurala göre yapılır (`build_pcb.py` `hv_ok`); 230 V
  parçalar kenar şeritlerinde toplanır, röle kontakları klemens tarafına bakar.
- Saat: PCF8523T (U6) + 32,768 kHz kristal (Y1, U6'nın pin 1-2 dibinde) +
  CR1220 pil (BT1).
- Sensör soketleri ayrı: J14 sıcaklık (DS18B20), J18 enkoder (24 V push-pull).
- RV1–RV6 (varistör) takılmaz (DNP); yalnız röleyle AC yük sürülürse takılır.

## Son çalıştırma (2026-12-15, Y9)

- Freerouting: 0 yönlendirilmemiş.
- KiCad DRC: 0 hata, 0 bağlantısız; 54 uyarı (27 bakır üstü yazı,
  27 yazı çakışması; üretimi etkilemez).
- 230 V ölçümü (bağımsız betik): şebeke bakırı → GND dökümü 5,0 mm (4 katman),
  şebeke iz → düşük gerilim iz 5,0 mm, şebeke ped → başka parçanın düşük
  gerilim pedi 5,69 mm. (Y8'de GND dökümü 0,8 mm idi: üretilmemeli.)
- `jlc_export.py`: 75 BOM satırı, 218 dizilecek parça, eksik LCSC kodu yok.

## Üretimden önce

1. Pi Zero 2 WH'yi 1:1 çıktı üzerine koyup soket ve delik konumlarını doğrulayın.
2. 230 V AC: şebeke ile düşük gerilim arası her katmanda ≥ 5,0 mm (yukarıda).
   Kartta yarık (slot) yok. 230 V kumanda girişleri 2 × 47 kΩ seri dirençle
   bağlanır (bkz. `../README.md`). Pi'yi naylon M2.5 vida ve aralık
   parçasıyla bağlayın; kart topraklı metal kutuda, kapağı kapalı çalışmalı.
3. `out/ev40_kart_gerber.zip` üreticiye yüklenir; dizgi için
   `out/jlc/ev40_kart_BOM_JLC.csv` + `ev40_kart_CPL_JLC.csv`
   (veya `out/dizgi_konumlari.csv`).
4. Klemens soketlerinin kablo tarafı fişleri dizgiye dahil değil; ayrıca alınır
   (LCSC kodları `out/jlc/ev40_kart_parca_listesi.csv` "Not" sütununda).

Eski sürümler: `arsiv_215x155/` (215 × 155 mm, 2 katman), `arsiv_Y7/`,
`arsiv_Y8_ilk/` (180 × 100 mm; 230 V aralığı yetersiz, üretmeyin).
