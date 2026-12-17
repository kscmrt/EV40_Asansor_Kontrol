"""Which drives the UI offers, and what the installer must do for each.

Text is user-facing (Turkish). `panel_steps` are settings that must be made
on the drive's own keypad BEFORE Modbus can work (they configure the link
itself); `auto_steps` are what the controller writes by itself at startup;
`motor_steps` how motor data / identification is handled. Every value here
comes from the adapter modules (drives/yaskawa.py, drives/abb.py,
drives/profiles.py) and the manuals cited in docs/SURUCU_REGISTERLERI.md and
docs/arastirma/.

frequency_scale_note: present for brands whose speed reference is a
percentage; the UI then shows the inverter.frequency_scaling_hz field.

status: "tested" = run on a real drive in this installation; "untested" =
written from the manufacturer's manual only.
"""
from __future__ import annotations

CATALOG: dict[str, dict] = {
    "yaskawa": {
        "name": "Yaskawa",
        "label_example": "C4-01",
        "models": [
            {"id": "ga700", "name": "GA700", "status": "tested",
             "note": "Bu sistemde sahada denendi."},
            {"id": "ga500", "name": "GA500", "status": "untested",
             "note": "Aynı MEMOBUS haritası bekleniyor, sahada denenmedi."},
            {"id": "l1000h", "name": "L1000H", "status": "untested",
             "note": "Parametre haritasının çoğu aynı; H1 grubu (dijital girişler) adresleri farklı. Sahada denenmedi."},
        ],
        "panel_steps": [
            {"param": "H5-01", "value": "1F (hex) = 31",
             "why": "Modbus slave adresi. Bu sayfadaki 'Modbus adresi' ile aynı olmalı."},
            {"param": "H5-02", "value": "8", "why": "115200 baud."},
            {"param": "H5-03", "value": "0", "why": "Parite yok (8N1)."},
            {"param": "H5-11", "value": "0 (fabrika)",
             "why": "Modbus'tan yazılan parametreler ENTER ile uygulanır; yazılım ENTER'ı kendisi gönderir."},
            {"param": "H5-05", "value": "1 (açık)",
             "why": "Haberleşme hatası algılama. Kontrolcü susarsa sürücünün durması için açık olmalı."},
            {"param": "—", "value": "Enerjiyi kesip verin",
             "why": "H5 ayarları ancak sürücü yeniden enerjilenince geçerli olur."},
        ],
        "auto_steps": [
            "b1-01 = 2, b1-02 = 2: frekans referansı ve RUN komutu Modbus'tan",
            "A1-02 = 2: açık çevrim vektör kontrol",
            "C1-01…C1-11, C2-01…C2-03 = 0: sürücünün kendi rampaları kapalı, rampa yazılımda",
            "C6-01 = 0 (heavy duty), C6-02 = 3 (8 kHz), C4-02 = 20",
            "o1-03 = 0: frekans birimi 0,01 Hz",
            "Her açılışta ve sürücü yeniden cevap verdiğinde RAM'e yazılır (ENTER 0x0910).",
        ],
        "motor_steps": [
            "Motor sekmesinde etiket değerlerini girip 'Sürücüye Şimdi Yaz' (E1/E2, EEPROM'a kaydedilir).",
            "Motor tanıma: 'T1 Alanlarını Sürücüye Yaz', ardından panelden duran tip (stationary) auto-tuning.",
        ],
        "notes": [
            "Motor akımı parametrelerinin birimi sürücü boyutuna göre 0,01 veya 0,1 A'dır (ayar dosyasında current_unit_a).",
        ],
        "common_params": [],  # Yaskawa has its own detailed table in the UI
    },
    "abb": {
        "name": "ABB",
        "label_example": "28.72",
        "frequency_scale_note": "ABB'de hız referansı 20000 değeri bu frekansa karşılık gelir. Açılışta sürücünün 46.02 parametresine de yazılır, iki taraf hep aynı kalır.",
        "models": [
            {"id": "acs580", "name": "ACS580", "status": "untested",
             "note": "ABB'nin firmware kılavuzundan yazıldı (3AXD50000016097 Rev J), sahada denenmedi."},
        ],
        "panel_steps": [
            {"param": "58.01", "value": "1 = Modbus RTU", "why": "Gömülü fieldbus'ı açar."},
            {"param": "58.03", "value": "Modbus adresi",
             "why": "Bu sayfadaki 'Modbus adresi' ile aynı olmalı (1…247)."},
            {"param": "58.04", "value": "7 = 115,2 kbps", "why": "Fabrika ayarı 19,2 kbps."},
            {"param": "58.05", "value": "0 = 8 NONE 1", "why": "Fabrika ayarı çift parite; bizim hat paritesiz."},
            {"param": "58.25", "value": "0 = ABB Drives", "why": "Kontrol profili."},
            {"param": "58.06", "value": "1 = Refresh settings", "why": "58.xx değişikliklerini devreye alır."},
            {"param": "58.14", "value": "1 = Fault",
             "why": "GÜVENLİK: kontrolcü susarsa sürücü arızaya geçip durur (fabrika: işlem yok)."},
            {"param": "58.16", "value": "örn. 3 s",
             "why": "Haberleşme kaybı süresi (fabrika 30 s, asansör için çok uzun)."},
            {"param": "20.12", "value": "1 = Selected",
             "why": "Çalışma izni. Bir dijital girişe bağlıysa o giriş aktif olmalı, yoksa sürücü 'hazır' durumuna geçmez."},
        ],
        "auto_steps": [
            "20.01 = 14, 20.02 = 1: start/stop gömülü fieldbus'tan",
            "28.11 = 8: frekans referansı EFB ref1",
            "46.02: frekans ölçeği (bu sayfadaki değer; referans 20000 = bu frekans)",
            "28.72 = 28.73 = 0: sürücünün kendi rampaları kapalı, rampa yazılımda",
            "21.03 = 1: durma şekli rampalı",
            "Her açılışta yazılır, kalıcı kaydedilmez.",
        ],
        "motor_steps": [
            "Motor sekmesinde 'Sürücüye Şimdi Yaz': 99.06–99.10 yazılır ve 96.07 ile kalıcı kaydedilir. Kutup sayısını sürücü kendisi hesaplar.",
            "99.04 fabrika ayarı Scalar: motor tanıma gerekmez. Vector seçilirse tanıma panelden 99.13 ile yapılır.",
        ],
        "notes": [
            "Tork kompanzasyonu (Kompanzasyon sekmesi) ABB'de uygulanmaz.",
            "Gelişmiş sekmesinde parametreler '28.72' biçiminde okunur/yazılır; değerler 16 bit ölçekle (FbEq16) gider.",
        ],
        "common_params": [
            {"label": "58.01", "desc": "Protokol", "value": "1 = Modbus RTU (panelden)"},
            {"label": "58.04", "desc": "Haberleşme hızı", "value": "7 = 115,2 kbps (panelden)"},
            {"label": "58.05", "desc": "Parite", "value": "0 = 8N1 (panelden)"},
            {"label": "58.14", "desc": "Haberleşme kaybında", "value": "1 = Fault"},
            {"label": "20.01", "desc": "Ext1 komut kaynağı", "value": "14 = Embedded fieldbus"},
            {"label": "20.12", "desc": "Çalışma izni kaynağı", "value": "1 = Selected"},
            {"label": "28.11", "desc": "Frekans referansı kaynağı", "value": "8 = EFB ref1"},
            {"label": "46.02", "desc": "Frekans ölçeği (×10)", "value": "500 = 50 Hz"},
            {"label": "28.72", "desc": "Hızlanma süresi (×10 s)", "value": "0 (rampa yazılımda)"},
            {"label": "28.73", "desc": "Yavaşlama süresi (×10 s)", "value": "0"},
            {"label": "21.03", "desc": "Durma şekli", "value": "1 = Ramp"},
            {"label": "99.04", "desc": "Motor kontrol yöntemi", "value": "1 = Scalar (fabrika)"},
            {"label": "04.01", "desc": "Aktif arıza kodu", "value": "salt okunur"},
        ],
    },
    "terminal": {
        "name": "Klemens bağlantılı (her marka)",
        "label_example": "—",
        "models": [
            {"id": "generic", "name": "Genel (RUN kontağı + 0-10 V referans)", "status": "untested",
             "note": "Yeni kartın J15/J16/J17 klemensleri gerekir. Modbus'u olmayan veya Modbus ile bağlanmak istenmeyen her sürücü."},
            {"id": "delta", "name": "Delta (C2000, MS300, VFD-ED)", "status": "untested",
             "note": "Delta Modbus kılavuzu doğrulanamadı (indirme koşul kabulü istiyor): klemens modu önerilir."},
            {"id": "ls", "name": "LS Electric (S100, iS7, H100)", "status": "untested",
             "note": "LS Modbus haritası doğrulanamadı: klemens modu önerilir."},
            {"id": "frenic_lift", "name": "Fuji FRENIC-Lift (LM2A)", "status": "untested",
             "note": "Asansöre özel sürücü; Modbus haritası doğrulanamadı: klemens modu önerilir."},
            {"id": "arkel", "name": "Arkel ADrive ve diğer asansör sürücüleri", "status": "untested",
             "note": "Asansör sürücüleri genelde klemensle sürülür (RUN + hız seçimi/analog referans)."},
        ],
        "panel_steps": [
            {"param": "Komut kaynağı", "value": "Klemens (dijital giriş)",
             "why": "RUN komutu kartın Ç4 kuru kontağından (J15) gelir. Yaskawa b1-02=1, ABB 20.01=In1, Delta 00-21=1, Siemens p0015 makro 'klemens'."},
            {"param": "İleri (FWD) girişi", "value": "kartın Ç4 kontağının (J15) bağlandığı giriş",
             "why": "Kontak kuru (potansiyelsiz): sürücünün kendi +24 V veya ortak ucuyla, NPN/PNP fark etmez."},
            {"param": "Frekans referansı kaynağı", "value": "Analog gerilim girişi (AI1, 0-10 V)",
             "why": "Kartın J17 AO çıkışı yalıtımlıdır; AO → sürücü AI, SG → sürücü AI ortak ucu (AC/GND/COM)."},
            {"param": "AI ölçeği", "value": "10 V = bu sayfadaki 'max_hz'",
             "why": "İki taraf aynı ölçeği kullanmalı; aksi halde hız oranı kayar."},
            {"param": "Hızlanma/yavaşlama süresi", "value": "En küçük değer (0 veya 0,1 s)",
             "why": "Rampayı kontrolcü yapar (yumuşak kalkış dahil); sürücü rampası ikinci bir gecikme ekler."},
            {"param": "Durma şekli", "value": "Rampalı",
             "why": "Kontrolcü frekansı 0'a indirip sonra RUN'ı bırakır."},
            {"param": "Arıza rölesi", "value": "Arıza (fault) → kartın G2 girişi (J16)",
             "why": "Sürücü arızadayken kontrolcü kalkış vermez ve alarm üretir."},
            {"param": "STO / güvenli tork kapama", "value": "Sürücünün kendi kılavuzuna göre köprülü",
             "why": "STO uçları açıksa sürücü çalışmaz; bu kart STO'ya dokunmaz."},
        ],
        "auto_steps": [
            "Açılışta RUN kontağı açık, AO = 0 V yapılır.",
            "Sürüşte frekans referansı her kontrol adımında 0-10 V olarak güncellenir.",
            "Sürücü parametresi yazılmaz (klemens modunda erişim yok).",
        ],
        "motor_steps": [
            "Motor etiket değerleri ve motor tanıma sürücünün kendi panelinden yapılır.",
        ],
        "notes": [
            "Geri besleme isteğe bağlı: sürücünün analog çıkışları (çıkış frekansı, akım) J17 AI1/AI2'ye bağlanırsa arayüzde gerçek değerler görünür.",
            "AO çıkışı sahada bir multimetreyle kalibre edilir (ao_gain_correction).",
        ],
        "common_params": [],
    },
}


# ---------------------------------------------------------------- Modbus profiles
# Brands driven by drives/profiles.py. Values from docs/arastirma/*.md
# (manufacturer manuals); none run on a real drive yet. Shared rules for all
# of them, repeated per brand where the parameter differs:
#   - the controller writes only the control word and the frequency reference;
#     everything else is set once on the drive's keypad;
#   - the drive's own ramps at their minimum (the controller ramps);
#   - comm-loss must STOP/TRIP the drive (never "keep running").
_PROFILE_COMMON_AUTO = [
    "Açılışta sürücüye hiçbir parametre yazılmaz (EEPROM aşınmasın diye).",
    "Sürüşte yalnızca kontrol kelimesi (RUN/STOP) ve frekans referansı yazılır; bunlar RAM/proses verisidir.",
    "Kalkıştan önce durum/arıza registeri okunur; sürücü arızadaysa RUN verilmez.",
]
_PROFILE_COMMON_MOTOR = [
    "Motor etiket değerleri ve motor tanıma (auto-tuning) sürücünün kendi panelinden yapılır.",
]
_SPEED_NOTE = ("Kontrolcünün haberleşme hızı (controller.yaml modbus.baudrate / parity) "
               "sürücüde seçilen değerle aynı olmalıdır.")

CATALOG.update({
    "danfoss": {
        "name": "Danfoss VLT",
        "label_example": "3-41",
        "frequency_scale_note": "Referans 0x4000 (%100) bu frekans demektir. Sürücüde 3-03 Maksimum Referans aynı değere panelden ayarlanmalı.",
        "models": [
            {"id": "fc302", "name": "FC 302 / FC 301 AutomationDrive", "status": "untested",
             "note": "Danfoss Modbus RTU kılavuzu MG92B102 ve FC 301/302 Programming Guide'dan yazıldı, sahada denenmedi."},
            {"id": "fc102", "name": "FC 102 HVAC", "status": "untested",
             "note": "Aynı FC register modeli. Rampa en az 1 s (3-41/3-42 alt sınırı)."},
        ],
        "panel_steps": [
            {"param": "8-30", "value": "[2] Modbus RTU", "why": "Protokol. Enerji kesilip verilince geçerli olur."},
            {"param": "8-31", "value": "Modbus adresi", "why": "Bu sayfadaki 'Modbus adresi' ile aynı (1…247)."},
            {"param": "8-32", "value": "[7] 115200", "why": "Haberleşme hızı."},
            {"param": "8-33", "value": "[2] parite yok, 1 stop", "why": "8N1. (Fabrika: çift parite.)"},
            {"param": "8-35", "value": "1 ms", "why": "Cevap gecikmesi; fabrika 10 ms her sorguya gecikme ekler."},
            {"param": "8-01 / 8-02", "value": "[2] Yalnız kontrol kelimesi / [1] FC RS485",
             "why": "RUN/STOP komutu Modbus'tan."},
            {"param": "8-10", "value": "[0] FC profili", "why": "Yazılım FC profili kontrol kelimesini kullanır."},
            {"param": "3-03", "value": "frequency_scaling_hz (örn. 50 Hz)",
             "why": "Referans 0x4000 = %100 = 3-03. Bu sayfadaki frekans ölçeğiyle aynı olmalı."},
            {"param": "3-15/3-16/3-17", "value": "[0] Fonksiyon yok", "why": "Analog referanslar bus referansına eklenmesin."},
            {"param": "3-41 / 3-42", "value": "0,01 s (FC 102: 1 s)", "why": "Rampa yazılımda."},
            {"param": "8-03 / 8-04", "value": "0,5 s / [5] Dur ve arıza",
             "why": "GÜVENLİK: kontrolcü susarsa sürücü durup arızaya geçer."},
            {"param": "Klemens 27 / 37", "value": "27: 5-12 = [0] veya 12-27 köprü; 37 (STO): 24 V",
             "why": "Fabrikada 27 'serbest duruş (ters)'; açıksa motor dönmez."},
            {"param": "—", "value": "Enerjiyi kesip verin", "why": "8-30 ancak yeniden enerjilenince geçerli olur."},
        ],
        "auto_steps": _PROFILE_COMMON_AUTO + [
            "RUN = 0x047C, STOP (rampalı) = 0x043C → register 2810; referans → 2811; durum ← 2910.",
            "Arıza sıfırlama: kontrol kelimesi bit 7 yükselen kenar.",
        ],
        "motor_steps": _PROFILE_COMMON_MOTOR + [
            "Danfoss: 1-20…1-25, 1-39 motor etiketi; 1-29 = [2] azaltılmış (duran) AMA.",
        ],
        "notes": [
            "Gelişmiş sekmesinde parametreler '3-41' biçiminde okunur/yazılır (register = parametre × 10 − 1).",
            "Modbus'tan yazılan parametreler RAM'de kalır (coil 65 kapalı); kalıcı ayarlar panelden yapılmalı.",
            "Trip-lock arızaları yalnızca enerji kesilerek sıfırlanır.",
            _SPEED_NOTE,
        ],
        "common_params": [
            {"label": "8-30", "desc": "Protokol", "value": "[2] Modbus RTU (panelden)"},
            {"label": "8-04", "desc": "Haberleşme kaybında", "value": "[5] Dur ve arıza"},
            {"label": "3-03", "desc": "Maksimum referans", "value": "= frekans ölçeği"},
            {"label": "3-41", "desc": "Rampa 1 hızlanma", "value": "en küçük"},
            {"label": "3-42", "desc": "Rampa 1 yavaşlama", "value": "en küçük"},
            {"label": "1-01", "desc": "Motor kontrol prensibi", "value": "[1] VVC+"},
            {"label": "16-90", "desc": "Alarm kelimesi", "value": "salt okunur"},
        ],
    },
    "siemens": {
        "name": "Siemens SINAMICS",
        "label_example": "—",
        "frequency_scale_note": "Referans 0x4000 (%100) bu frekans demektir. Sürücüde p2000 bu frekansa karşılık gelen değere panelden ayarlanmalı (G120: devir, örn. 4 kutup 50 Hz = 1500 rpm; V20: Hz).",
        "models": [
            {"id": "g120", "name": "G120 / G120C (CU240E-2, G120C USS/MB)", "status": "untested",
             "note": "Fieldbuses Function Manual A5E34229197B'den yazıldı, sahada denenmedi. G120X doğrulanmadı."},
            {"id": "v20", "name": "V20", "status": "untested",
             "note": "V20 Operating Instructions A5E34559884'ten yazıldı, sahada denenmedi."},
        ],
        "panel_steps": [
            {"param": "G120: p0015 / V20: Cn011", "value": "G120: 21 / V20: Cn011 'MODBUS RTU control'",
             "why": "Komut ve referans kaynağını RS485 fieldbus yapar (V20: P0700 = 5, P1000 = 5)."},
            {"param": "G120: p2030 / V20: P2023", "value": "2 = Modbus", "why": "Protokol seçimi."},
            {"param": "G120: p2021 / V20: P2021", "value": "Modbus adresi",
             "why": "G120'de adres anahtarları 0 (kapalı) olmalı, yoksa anahtarlar geçerlidir."},
            {"param": "G120: p2020 / V20: P2010", "value": "12 = 115200", "why": "Haberleşme hızı."},
            {"param": "G120: p2031 / V20: P2034+P2035", "value": "0 = parite yok (V20: P2035 = 1 stop)",
             "why": "8N1. Fabrika: çift parite."},
            {"param": "p2000 (V20: P2000)", "value": "G120: frekans ölçeğine karşılık gelen devir (4 kutup 50 Hz → 1500 rpm); V20: frekans ölçeği (Hz)",
             "why": "Referans 0x4000 = %100 = p2000. Bu sayfadaki frekans ölçeğiyle aynı hızı göstermeli."},
            {"param": "p1120 / p1121", "value": "en küçük (örn. 0,1 s)", "why": "Rampa yazılımda."},
            {"param": "G120: p2040 / V20: P2014", "value": "300–500 ms",
             "why": "GÜVENLİK: haberleşme kesilirse F01910 / F72 arızası (0 = kapalı, kullanmayın)."},
            {"param": "V20: P0014", "value": "0 (RAM)", "why": "Modbus yazmaları EEPROM'u aşındırmasın."},
            {"param": "p0971", "value": "1", "why": "Ayarları kalıcı kaydet."},
            {"param": "—", "value": "Enerjiyi kesip verin", "why": "Adres/protokol değişikliği ancak yeniden enerjilenince geçerli."},
        ],
        "auto_steps": _PROFILE_COMMON_AUTO + [
            "RUN: 0x047E sonra 0x047F; STOP (OFF1 rampalı) = 0x047E → 40100; referans → 40101; durum ← 40110.",
            "Arıza sıfırlama: 0x04FE sonra 0x047E (bit 7 kenarı).",
        ],
        "motor_steps": _PROFILE_COMMON_MOTOR + [
            "Siemens: p0304/p0305/p0307/p0310/p0311 motor etiketi; p1900 = 2 duran tanıma (sonraki ON komutunda çalışır).",
        ],
        "notes": [
            "Bu sürücülerde Modbus haritası motor parametrelerini içermez; Gelişmiş sekmesinden parametre yazma yoktur.",
            "Kontrol kelimesinin bit 10'u (PLC kontrolü) yazılımda hep 1'dir; 0 olsa sürücü bus verisini yok sayar.",
            _SPEED_NOTE,
        ],
        "common_params": [],
    },
    "schneider": {
        "name": "Schneider Altivar",
        "label_example": "—",
        "models": [
            {"id": "atv320", "name": "ATV320", "status": "untested",
             "note": "Modbus Serial Link Manual NVE41308 ve iletişim parametreleri NVE41316'dan, sahada denenmedi."},
            {"id": "atv340", "name": "ATV340", "status": "untested", "note": "ATV320 ile aynı register modeli (NVE61654)."},
            {"id": "atv630", "name": "ATV630 (Altivar Process)", "status": "untested",
             "note": "Aynı register modeli (EAV64325). Fabrika Ctt 'karesel' — pompa için 3 = Standard yapın."},
        ],
        "panel_steps": [
            {"param": "Add (Haberleşme > Modbus)", "value": "Modbus adresi", "why": "Fabrika: kapalı."},
            {"param": "tbr", "value": "38.4 kbps", "why": "Bu sürücülerin üst sınırı 38400. Kontrolcü de 38400'e ayarlanmalı."},
            {"param": "tFO", "value": "8N1", "why": "Fabrika 8E1."},
            {"param": "CHCF", "value": "I/O profili", "why": "En basit profil: CMD bit 0 = ileri çalış."},
            {"param": "Cd1 / Fr1", "value": "Modbus / Modbus", "why": "Komut ve referans kaynağı."},
            {"param": "rSF", "value": "CD07", "why": "Arıza sıfırlama CMD bit 7'den (yazılım 0x0080 gönderir)."},
            {"param": "ACC / dEC", "value": "en küçük (0,1 s)", "why": "Rampa yazılımda."},
            {"param": "Stt", "value": "Rampalı (fabrika)", "why": "Durma şekli."},
            {"param": "tto / SLL", "value": "0,5 s / serbest duruş veya rampalı duruş",
             "why": "GÜVENLİK: kontrolcü susarsa SLF1 arızası. 'Yok say' seçmeyin."},
            {"param": "—", "value": "Enerjiyi kesip verin", "why": "Haberleşme ayarları yeniden enerjilenince geçerli."},
        ],
        "auto_steps": _PROFILE_COMMON_AUTO + [
            "RUN = 0x0001, STOP = 0x0000 → CMD 8501; referans LFR 8502 (0,1 Hz); durum ← ETA 3201.",
        ],
        "motor_steps": _PROFILE_COMMON_MOTOR + [
            "Schneider: UnS, FrS, nCr, nSP, COS motor etiketi; tUn = Yap (tanıma).",
        ],
        "notes": [
            "RJ45: pin 4 = D1, pin 5 = D0, pin 8 = ortak. Cevap yoksa A/B'yi ters çevirin.",
            "Parametreler Modbus'tan RAM'e yazılır; kalıcı kayıt EEPROM'u aşındırdığı için yalnızca panelden.",
            _SPEED_NOTE,
        ],
        "common_params": [],
    },
    "invt": {
        "name": "INVT Goodrive",
        "label_example": "P00.11",
        "models": [
            {"id": "gd20", "name": "GD20", "status": "untested", "note": "GD20 kılavuzu V2.1 bölüm 7'den, sahada denenmedi."},
            {"id": "gd200a", "name": "GD200A", "status": "untested", "note": "GD200A kılavuzu V2.9 bölüm 9'dan, sahada denenmedi."},
        ],
        "panel_steps": [
            {"param": "P14.00", "value": "Modbus adresi", "why": "1…247."},
            {"param": "P14.01", "value": "6 = 57600", "why": "Üst sınır 57600 (115200 yok). Kontrolcü de 57600'e ayarlanmalı."},
            {"param": "P14.02", "value": "0 = N,8,1 RTU", "why": "Fabrika E,8,1."},
            {"param": "P00.01", "value": "2 = Haberleşme", "why": "RUN komutu Modbus'tan."},
            {"param": "P00.06", "value": "8 = Modbus", "why": "Frekans referansı Modbus'tan (0,01 Hz)."},
            {"param": "P00.11 / P00.12", "value": "0,0 s", "why": "Rampa yazılımda."},
            {"param": "P01.08", "value": "0 = Rampalı durma", "why": "Durma şekli."},
            {"param": "P14.04 / P14.05", "value": "0,5 s / 0 = alarm + serbest duruş",
             "why": "GÜVENLİK: haberleşme kaybında CE arızası. 1 (çalışmaya devam) seçmeyin."},
        ],
        "auto_steps": _PROFILE_COMMON_AUTO + [
            "RUN = 0001H, STOP = 0005H, sıfırlama = 0007H → 2000H; referans → 2001H; arıza kodu ← 2102H.",
        ],
        "motor_steps": _PROFILE_COMMON_MOTOR + [
            "INVT: P02.01…P02.05 motor etiketi; P00.15 = 2 duran tanıma.",
        ],
        "notes": [
            "Gelişmiş sekmesinde 'P00.11' biçimi. DİKKAT: INVT Modbus'tan yazılan parametreleri EEPROM'a kaydeder; sık yazmayın.",
            "Durum registerinde arıza biti yok; kalkıştan önce arıza kodu (2102H) okunur.",
            _SPEED_NOTE,
        ],
        "common_params": [
            {"label": "P00.01", "desc": "Komut kaynağı", "value": "2 = Haberleşme"},
            {"label": "P00.06", "desc": "Frekans kaynağı", "value": "8 = Modbus"},
            {"label": "P00.11", "desc": "Hızlanma süresi (×0,1 s)", "value": "0"},
            {"label": "P00.12", "desc": "Yavaşlama süresi (×0,1 s)", "value": "0"},
            {"label": "P14.04", "desc": "Haberleşme zaman aşımı (×0,1 s)", "value": "5 = 0,5 s"},
        ],
    },
    "inovance": {
        "name": "Inovance",
        "label_example": "F0-17",
        "frequency_scale_note": "Referans 10000 (%100) bu frekans demektir. Sürücüde F0-10 Maksimum frekans aynı değere panelden ayarlanmalı.",
        "models": [
            {"id": "md500plus", "name": "MD500-PLUS (+ MD38TX1 kartı)", "status": "untested",
             "note": "MD500-PLUS Software Guide 19011580 A04'ten, sahada denenmedi. MD290 ve klasik MD500 doğrulanmadı."},
        ],
        "panel_steps": [
            {"param": "MD38TX1", "value": "RS-485 kartını takın", "why": "Sürücüde gömülü RS-485 yok."},
            {"param": "Fd-00", "value": "…9 (birler hanesi) = 115200", "why": "Haberleşme hızı."},
            {"param": "Fd-01", "value": "3 = 8N1", "why": "Fabrika 8N2."},
            {"param": "Fd-02", "value": "Modbus adresi", "why": "1…247."},
            {"param": "F0-02", "value": "2 = Haberleşme", "why": "RUN komutu Modbus'tan."},
            {"param": "F0-03", "value": "9 = Haberleşme", "why": "Frekans referansı Modbus'tan."},
            {"param": "F0-10", "value": "frequency_scaling_hz", "why": "Referans 10000 = %100 = F0-10."},
            {"param": "F0-17 / F0-18", "value": "0,0 s", "why": "Rampa yazılımda."},
            {"param": "Fd-04 / F9-49", "value": "0,5 s / birler hanesi 0 (serbest duruş)",
             "why": "GÜVENLİK: haberleşme kaybında E16 arızası."},
        ],
        "auto_steps": _PROFILE_COMMON_AUTO + [
            "RUN = 0001, STOP (rampalı) = 0006, sıfırlama = 0007 → 2000H; referans → 1000H; arıza kodu ← 8000H.",
        ],
        "motor_steps": _PROFILE_COMMON_MOTOR + [
            "Inovance: F1-01…F1-05 motor etiketi; F1-37 = 1 duran tanıma.",
        ],
        "notes": [
            "Gelişmiş sekmesinde 'F0-17' biçimi (EEPROM adresi). Sık yazmayın.",
            "1004H akım biriminin (0,01/0,1 A) sürücü gücüne bağlı olduğu bildiriliyor; ilk devreye almada paneldeki akımla karşılaştırın.",
            _SPEED_NOTE,
        ],
        "common_params": [
            {"label": "F0-02", "desc": "Komut kaynağı", "value": "2 = Haberleşme"},
            {"label": "F0-03", "desc": "Ana frekans kaynağı", "value": "9 = Haberleşme"},
            {"label": "F0-10", "desc": "Maksimum frekans (×0,01 Hz)", "value": "5000 = 50 Hz"},
            {"label": "F0-17", "desc": "Hızlanma süresi", "value": "0"},
            {"label": "F0-18", "desc": "Yavaşlama süresi", "value": "0"},
        ],
    },
    "mitsubishi": {
        "name": "Mitsubishi",
        "label_example": "Pr.7",
        "models": [
            {"id": "fre800", "name": "FR-E800 (standart model)", "status": "untested",
             "note": "IB(NA)-0600871ENG-Q haberleşme kılavuzundan, sahada denenmedi. -E ve SCE modellerinde RS-485 yok."},
            {"id": "fra800", "name": "FR-A800", "status": "untested",
             "note": "Register haritası aynı; seri port parametreleri (Pr.331…) doğrulanmadı."},
        ],
        "panel_steps": [
            {"param": "Pr.549", "value": "1 = MODBUS RTU", "why": "Protokol. Bağlantı PU (RJ45) soketinden; pin 2 ve 8'i kullanmayın (panel beslemesi)."},
            {"param": "Pr.117", "value": "Modbus adresi (1…247)", "why": "0 = yayın; sürücü cevap vermez."},
            {"param": "Pr.118", "value": "1152 = 115200", "why": "Haberleşme hızı."},
            {"param": "Pr.120 / Pr.119", "value": "0 / 0", "why": "Parite yok, 1 stop (8N1)."},
            {"param": "Pr.122", "value": "0,5 s",
             "why": "GÜVENLİK: haberleşme kontrol süresi. Fabrika 0 NET modunda hemen E.PUE arızası verir."},
            {"param": "Pr.502", "value": "1", "why": "Haberleşme hatasında yavaşlayıp dur."},
            {"param": "Pr.340 / Pr.79", "value": "1 / 0", "why": "Açılışta NET modunda başla."},
            {"param": "Pr.550 / Pr.338 / Pr.339", "value": "2 / 0 / 0", "why": "Komut ve frekans haberleşmeden (PU soketi)."},
            {"param": "Pr.342", "value": "1", "why": "Modbus yazmaları yalnızca RAM'e (EEPROM aşınmasın)."},
            {"param": "Pr.7 / Pr.8", "value": "0 s", "why": "Rampa yazılımda."},
            {"param": "—", "value": "Enerjiyi kesip verin", "why": "Haberleşme ayarları sürücü resetlenince geçerli."},
        ],
        "auto_steps": _PROFILE_COMMON_AUTO + [
            "RUN = H0002 (STF), STOP = H0000 → 40009; frekans → 40014 (RAM, 0,01 Hz); durum ← 40009 (bit 15 arıza).",
        ],
        "motor_steps": _PROFILE_COMMON_MOTOR + [
            "Mitsubishi: Pr.9 (motor akımı), Pr.80/81/83/84 motor verisi; Pr.96 otomatik ayar.",
        ],
        "notes": [
            "Arıza sıfırlama Modbus'tan yapılmaz (40002 reset komutuna sürücü cevap vermez): sürücü panelinden STOP/RESET.",
            "Gelişmiş sekmesinde 'Pr.7' biçimi (register 41000 + Pr).",
            "PU soketi 2 telli: RDA+SDA (3+5) ve RDB+SDB (6+4) birleştirilir; hat sonuna 100 Ω.",
            _SPEED_NOTE,
        ],
        "common_params": [
            {"label": "Pr.7", "desc": "Hızlanma süresi", "value": "0"},
            {"label": "Pr.8", "desc": "Yavaşlama süresi", "value": "0"},
            {"label": "Pr.122", "desc": "Haberleşme kontrol süresi (×0,1 s)", "value": "5"},
            {"label": "Pr.502", "desc": "Haberleşme hatasında", "value": "1 = yavaşla ve dur"},
        ],
    },
    "fuji": {
        "name": "Fuji FRENIC",
        "label_example": "F07",
        "models": [
            {"id": "ace", "name": "FRENIC-Ace (E2)", "status": "untested",
             "note": "Fuji FECA-AN-183 ve RS-485 kılavuzu 24A7-E-0082'den, sahada denenmedi."},
        ],
        "panel_steps": [
            {"param": "y11", "value": "Modbus adresi", "why": "Port 2 (DX+/DX− klemensleri)."},
            {"param": "y14", "value": "4 = 38400", "why": "Üst sınır 38400. Kontrolcü de 38400'e ayarlanmalı."},
            {"param": "y16", "value": "3 = parite yok, 1 stop", "why": "Fabrika: parite yok, 2 stop."},
            {"param": "y20", "value": "0 = Modbus RTU", "why": "Protokol."},
            {"param": "H30", "value": "8", "why": "Frekans ve RUN komutu RS-485 port 2'den."},
            {"param": "y18 / y12", "value": "1 s / 0 = hemen arıza",
             "why": "GÜVENLİK: haberleşme kaybında Er8 arızası."},
            {"param": "y19", "value": "0,00", "why": "En kısa cevap aralığı."},
            {"param": "F07 / F08", "value": "0,00 s", "why": "Rampa yazılımda (Fuji: 0,00 = rampa iptal)."},
            {"param": "LE klemens fonksiyonu", "value": "atanmamış", "why": "Atanmış ve kapalıysa link devre dışı kalır."},
        ],
        "auto_steps": _PROFILE_COMMON_AUTO + [
            "RUN = 0001h, STOP = 0000h → S06 (0706h); frekans → S05 (0705h, 0,01 Hz); durum ← M14 (bit 11 alarm).",
            "Arıza sıfırlama: önce RUN kaldırılır, sonra S14 = 1.",
        ],
        "motor_steps": _PROFILE_COMMON_MOTOR + [
            "Fuji: F04/F05, P02/P03 motor verisi; P04 = 1 duran tanıma.",
        ],
        "notes": [
            "Akım monitörü M11 sürücü nominal akımının yüzdesidir: ayar dosyasında inverter.rated_current_a olarak SÜRÜCÜNÜN nominal akımını girin.",
            "DİKKAT: Fuji Modbus'tan yazılan fonksiyon kodlarını kalıcı belleğe kaydeder (100 bin–1 milyon yazma). Gelişmiş sekmesinden sık yazmayın.",
            "FRENIC-Lift (LM2A) için Modbus haritası doğrulanamadı: klemens modu önerilir.",
            _SPEED_NOTE,
        ],
        "common_params": [
            {"label": "H30", "desc": "Link fonksiyonu", "value": "8"},
            {"label": "F07", "desc": "Hızlanma süresi", "value": "0"},
            {"label": "F08", "desc": "Yavaşlama süresi", "value": "0"},
            {"label": "M09", "desc": "Çıkış frekansı", "value": "salt okunur"},
        ],
    },
    "delta": {
        "name": "Delta (C2000 Plus / C2000 / MS300)",
        "label_example": "01-00",
        "models": [
            {"id": "c2000_plus", "name": "C2000 Plus", "status": "untested",
             "note": "Delta C2000 Plus Modbus RTU kılavuzundan (2000H/2001H/2100H..2104H), sahada denenmedi."},
            {"id": "c2000", "name": "C2000", "status": "untested",
             "note": "C2000 Plus ile aynı Modbus register haritası, sahada denenmedi."},
            {"id": "ms300", "name": "MS300", "status": "untested",
             "note": "Aynı Delta 2000H/2100H Modbus haritası, sahada denenmedi."},
        ],
        "panel_steps": [
            {"param": "00-20", "value": "1 = RS-485", "why": "Ana frekans komutu kaynağı Modbus RTU."},
            {"param": "00-21", "value": "2 = RS-485", "why": "Çalıştırma (RUN/STOP) komutu Modbus RTU."},
            {"param": "09-00", "value": "31 (1F hex)", "why": "Modbus istasyon adresi (inverter.slave_id ile aynı)."},
            {"param": "09-01", "value": "115.2 kbps", "why": "Haberleşme hızı (115200 baud)."},
            {"param": "09-04", "value": "13 = RTU 8N1 (veya 6: 8N2)", "why": "Kontrolcü varsayılanı 8N1 Modbus RTU."},
            {"param": "09-02", "value": "1 = Uyar ve dur",
             "why": "GÜVENLİK: haberleşme kesilirse motoru durdur."},
            {"param": "01-00", "value": "50.00 Hz", "why": "Maksimum çalışma frekansı (limits.max_frequency_hz ile aynı)."},
            {"param": "01-12 / 01-13", "value": "0.00 s", "why": "Hızlanma/yavaşlama rampası yazılımdan verilir."},
        ],
        "auto_steps": _PROFILE_COMMON_AUTO + [
            "RUN = 0012h, STOP = 0001h → 2000H; frekans → 2001H (0,01 Hz); reset → 2002H bit 1 (0002h); durum ← 2100H.",
        ],
        "motor_steps": _PROFILE_COMMON_MOTOR + [
            "Delta: 01-01/01-02 (motor V/Hz), 05-01..05-05 (motor etiket ve tanıma).",
        ],
        "notes": [
            "Kablo (J11): Kart A+ → Delta SG+, B− → SG−, SG → SGND. Sonlandırma jumper'ı (JP2) takılı olsun.",
            "Hidrolik dalgıç motorlar yüksek basınçta yüksek akım çeker: C2000 Plus'ta Ağır Hizmet (HD) akım değerini motor etiketinden %10–20 büyük seçin.",
            _SPEED_NOTE,
        ],
        "common_params": [
            {"label": "01-00", "desc": "Maksimum frekans", "value": "50.00 Hz"},
            {"label": "01-12", "desc": "Hızlanma süresi 1", "value": "0.00 s"},
            {"label": "01-13", "desc": "Yavaşlama süresi 1", "value": "0.00 s"},
            {"label": "09-02", "desc": "Haberleşme kesilince", "value": "1 = dur"},
        ],
    },
})


def validate_selection(driver: str | None, model: str | None) -> None:
    """Raise ValueError (Turkish, shown in the UI) for an unknown brand/model."""
    if driver is None:
        return
    brand = CATALOG.get(str(driver).lower())
    if brand is None:
        raise ValueError(f"Bilinmeyen sürücü markası: {driver!r} (seçenekler: {', '.join(CATALOG)})")
    if model is not None and model not in {m["id"] for m in brand["models"]}:
        names = ", ".join(m["id"] for m in brand["models"])
        raise ValueError(f"{brand['name']} için bilinmeyen model: {model!r} (seçenekler: {names})")
