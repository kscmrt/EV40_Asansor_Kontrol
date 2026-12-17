# Sürücü Modbus Register Listesi

Yeni bir marka adaptörü yazılırken kullanılacak kaynak tablo. Her satırın **durumu** belirtilmiştir:

- ✅ **Sahada doğrulandı:** bizim sürücümüzde okunup yazılarak denendi.
- 📘 **Üretici kılavuzundan:** kaynak ve sayfa numarası yazılı, sahada denenmedi.
- ⚠️ **Doğrulanmadı:** kılavuz alıntısı, benzer model veya üçüncü taraf kaynak. Adaptöre konmadan önce kılavuzdan teyit edilmeli.

> Adres yazımı: Yaskawa satırlarında Modbus PDU adresi (0 tabanlı, hex) kullanılır.
> ABB ve Siemens kılavuzları "4xxxxx" register numarası kullanır; bunun PDU adresi
> genelde *register − 400001* (ABB) veya *register − 40001* (Siemens) olur. Bu
> dönüşüm her kılavuzda ayrıca kontrol edilmeli.

---

## 1. Yaskawa GA700 (GA500 için de büyük ihtimalle aynı) — MEMOBUS/Modbus

| İşlev | Adres | Ölçek / değer | Durum |
|---|---|---|---|
| Çalıştır komutu | `0x0001` | 9 = çalış, 0 = dur (bu sistemde) | ✅ |
| Frekans referansı | `0x0002` | 0,01 Hz (o1-03 = 0) | ✅ |
| Durum | `0x0020` | `0xC004` hazır, `0xC005` çalışıyor (gözlenen) | ✅ |
| Arıza içeriği | `0x0021` | | ✅ |
| Çıkış frekansı | `0x0024` | 0,01 Hz | ✅ |
| Çıkış akımı | `0x0026` | 0,1 A bu boyutta (küçük sürücülerde 0,01 A) | ✅ |
| ENTER (RAM'e uygula) | `0x0910` | Sadece yazılır, değer 0 | ✅ |
| ENTER (EEPROM'a kaydet) | `0x0900` | Sadece yazılır, değer 0 | ✅ |
| H5-01 slave adresi | `0x0425` | 0x1F | ✅ |
| H5-02 haberleşme hızı | `0x0426` | 8 = 115200 | ✅ |
| Parametre adresleri | grup tablosu | b1-01 `0x0180`, C4-01 `0x0215`, E2-01 `0x030E` … (`control/yaskawa_params.py`) | ✅ |

Notlar:
- H5-11 = 0 (fabrika ayarı) iken Modbus'tan yazılan parametreler ENTER gelene kadar bekler.
- E1/T1 frekans parametreleri 0,1 Hz biriminde.
- MAX485 kendi gönderdiğini geri okur, bu yüzden `local_echo: true` ayarı gerekir.

---

## 2. Siemens SINAMICS G120C (USS/MB sürümü)

Kaynak: *SINAMICS G120C Operating Instructions, 09/2017, FW V4.7 SP9, A5E34263257B AF*, bölüm 6.6 "Drive control via Modbus RTU", s. 194–196.

### Ayar parametreleri 📘

| Parametre | Anlamı | Değer |
|---|---|---|
| p2030 | Fieldbus protokolü | **2 = Modbus RTU** |
| p2020 | Haberleşme hızı | 12 = 115200 (fabrika 7 = 19200) |
| p2021 | Slave adresi | 1…247. Sadece kart üzerindeki adres anahtarı 0'dayken geçerli. Enerji kesip verince devreye girer |
| p2031 | Parite | 0 yok, 1 tek, **2 çift (fabrika)** |
| p2024[0] / [2] | Telegram işleme süresi / iki telegram arası bekleme | 1000 ms / 0 ms (fabrika) |
| p2040 | Haberleşme izleme süresi | 100 ms (fabrika), 0 = kapalı |
| r2029[0…7] | Haberleşme hata istatistikleri | hatasız / reddedilen / çerçeve / taşma / parite / başlangıç / checksum / uzunluk |
| p0015 = 21 | Makro "USS fieldbus" | Hız setpoint'i p1070 = r2050[1]. Modbus için ayrı makro numarası bu kılavuzda yok (s. 99) |
| p0971 = 1 | Parametreleri kalıcı kaydet (RAM → ROM) | Bitince sürücü 0'a çeker (s. 229) |

> Bizim MAX485 hattımız şu an **8N1** (parite yok). G120C'de fabrika ayarı **çift parite**
> olduğu için p2031 = 0 yapılmalı, ya da bizim tarafta parite değiştirilmeli.

### Kontrol kelimesi 1 (STW1) 📘

| Bit | 0 | 1 |
|---|---|---|
| 0 | OFF1 (rampayla dur) | ON (0→1 geçişi) |
| 1 | OFF2 (serbest duruş) | OFF2 yok |
| 2 | Hızlı stop (OFF3) | Hızlı stop yok |
| 3 | Çalışma engelli | Çalışma serbest |
| 4 | Rampa üreteci sıfırlanır | Rampa üreteci serbest |
| 5 | Rampa durdurulur | Rampa devam |
| 6 | Setpoint engelli | Setpoint serbest |
| 7 | — | 0→1: arıza resetle |
| 10 | Fieldbus'tan kontrol yok | **Fieldbus'tan kontrol** |
| 11 | — | Yön ters |

Bu bitlerden çıkan tipik değerler (⚠️ bit tablosundan hesaplandı, kılavuzda hazır değer olarak yazmıyor):

| Komut | Değer |
|---|---|
| Çalış | `0x047F` |
| Rampayla dur (OFF1) | `0x047E` |
| Arıza resetle | bit 7 = 1, örneğin `0x04FE`, sonra `0x047E` |

### Durum kelimesi 1 (ZSW1) 📘

| Bit | Anlamı (1 ise) |
|---|---|
| 0 | Açılmaya hazır |
| 1 | Hazır |
| 2 | Çalışma serbest (motor setpoint'i takip ediyor) |
| 3 | **Arıza var** |
| 4 / 5 | OFF2 / OFF3 aktif değil |
| 6 | Açma engeli aktif (önce OFF1, sonra ON gerekir) |
| 7 | Uyarı var |
| 8 | Hız sapması tolerans içinde |
| 9 | Kontrol talep ediliyor |
| 10 | Karşılaştırma hızına ulaşıldı |
| 14 | Motor saat yönünde (1) / tersine (0) |

### Register adresleri 📘

Kaynak: *SINAMICS G120, G120P, G120C, G120D, G110M — Fieldbuses Function Manual, 04/2014, FW V4.7, A5E34229197B AA*, bölüm 5.4, Tablo 5-11 (s. 99–100) ve 5.4.4–5.4.5 (s. 101–104).

**PDU adresi = register − 40001.** Kılavuzdaki örnekler bunu doğruluyor: 40100 → `0x0063`, 40110 → `0x006D`.

Okuma FC03, yazma **sadece FC06** (tek register) ile yapılıyor.

| İşlev | Register | PDU adresi | Erişim | Ölçek | Parametre |
|---|---|---|---|---|---|
| Kontrol kelimesi (STW1) | 40100 | `0x0063` | R/W | — | Proses verisi 1 |
| Ana setpoint | 40101 | `0x0064` | R/W | — | Proses verisi 2 |
| Durum kelimesi (ZSW1) | 40110 | `0x006D` | R | — | Proses verisi 1 |
| Ana gerçek değer | 40111 | `0x006E` | R | — | Proses verisi 2 |
| Akım limiti | 40321 | `0x0140` | R/W | %, ×10 | p0640 |
| Rampa yukarı süresi | 40322 | `0x0141` | R/W | s, ×100 | p1120 |
| Rampa aşağı süresi | 40323 | `0x0142` | R/W | s, ×100 | p1121 |
| Referans hız | 40324 | `0x0143` | R/W | rpm, ×1 | p2000 |
| Hız setpoint'i | 40340 | `0x0153` | R | rpm | r0020 |
| Gerçek hız | 40341 | `0x0154` | R | rpm | r0022 |
| **Çıkış frekansı** | 40342 | `0x0155` | R | Hz, ×100 | r0024 |
| Çıkış voltajı | 40343 | `0x0156` | R | V | r0025 |
| DC bara voltajı | 40344 | `0x0157` | R | V | r0026 |
| **Motor akımı** | 40345 | `0x0158` | R | A, ×100 | r0027 |
| Tork | 40346 | `0x0159` | R | Nm, ×100 | r0031 |
| Aktif güç | 40347 | `0x015A` | R | kW, ×100 | r0032 |
| **Arıza numarası** (son 8) | 40400…40407 | `0x018F`… | R | — | r0947[0…7] |
| Uyarı numarası | 40408 | `0x0197` | R | — | r2110[0] |
| Son parametre erişim hatası | 40499 | `0x01F2` | R | 0…99 | — |
| Güç ünitesi anma gücü | 40320 | `0x013F` | R | kW, ×100 | r0206 |
| Firmware sürümü | 40301 | `0x012C` | R | ×0,0001 | r0018 |

### Hidrolik asansör için önemli sonuçlar

1. **Keyfi parametre yazılamıyor.**
   - Bu firmware'de (V4.7) Modbus ile erişilebilen alan 40001–40065 (MM436 uyumlu) ve 40100–40522. Bunların dışı "exception" döndürüyor (s. 98).
   - Yani motor verileri, taşıyıcı frekans, kontrol yöntemi gibi ayarlar Modbus'tan yazılamaz. Bunlar sürücü panelinden (BOP-2) veya STARTER yazılımıyla bir kez girilip p0971 ile kaydedilmeli.
   - Yalnızca rampa süreleri, akım limiti ve referans hız Modbus'tan değişebilir.
   - Yaskawa'daki gibi "arayüzden her parametreyi değiştirme" G120C'de bu sürümle **mümkün değil**. Daha yeni firmware'de bir parametre kanalı olup olmadığı bu kılavuzdan anlaşılmıyor ⚠️.
2. **Haberleşme izleme süresi.**
   - p2040 (fabrika 100 ms) süresince proses verisi (40100/40101/40110/40111) okunmazsa sürücü **F01910** arızasına geçer (s. 104).
   - Bizim izleme döngümüz boştayken 2 s aralıkla okuyor. Ya p2040 büyütülmeli (örneğin 1000 ms) ya da adaptör bu register'ları daha sık sorgulamalı.
   - Parametre register'larına (40200+) erişim bu zamanlayıcıyı sıfırlamaz.
3. **Parite.**
   - Bu kılavuz (2014) "sadece çift parite" diyor (s. 94).
   - Daha yeni G120C kullanım kılavuzunda (2017) p2031 ile parite yok, tek ve çift seçilebiliyor.
   - Sürücünün firmware sürümüne göre ya p2031 = 0 yapılmalı ya da bizim taraf çift pariteye (8E1) alınmalı.
4. **Setpoint ölçeği** ⚠️: Tabloda ana setpoint için ölçek yazmıyor. PROFIdrive'daki genel kural `0x4000` = p2000 (referans hız) değerinin %100'ü. Bu, sahada okunarak teyit edilmeli.
5. **Çıkış frekansı ve akımı** doğrudan okunabiliyor (40342, 40345), canlı grafik için yeterli.
6. **Hata ayıklama:** Hatalı bir yazmada sürücü exception 04 döndürür; ayrıntılı neden 40499'dan okunur.

---

## 3. ABB ACS580 (gömülü fieldbus, EFB) 📘

> **Adaptör:** `src/ev40ctl/drives/abb.py`. Ayar dosyasında `inverter.driver: abb` ile seçilir.
> Gerçek sürücüde henüz denenmedi.
>
> Sürücü panelinden önceden yapılması gerekenler:
> - 58.01 = Modbus RTU
> - 58.03 adres
> - 58.04 = 115,2 kbps
> - 58.05 = 8N1
> - 58.25 = ABB Drives
> - 58.06 = Refresh
>
> Güvenlik için ayrıca 58.14 = Fault ve kısa bir 58.16 süresi önerilir, böylece kontrolcü sustuğunda sürücü durur.

Kaynak: *ACS580 standard control program Firmware manual, 3AXD50000016097 Rev J* (ABB library).

- Bölüm "Fieldbus control through the embedded fieldbus interface (EFB)", s. 576–598.
- Parametreler grup 58 (s. 436–442), 46.02 (s. 422), 96.07.
- Sayfa numaraları kılavuzun basılı numaralarıdır.

**PDU adresi = register − 400001.** Kılavuz 6 haneli adresleme kullanıyor (s. 577).

Desteklenen fonksiyon kodları: 03, 06, **10 (çoklu yazma)**, 17 ve diğerleri (s. 592).

### Proses verisi (varsayılan eşleme, ABB Drives profili, s. 591)

| İşlev | Register | PDU adresi | Not |
|---|---|---|---|
| Kontrol kelimesi | 400001 | `0x0000` | 58.101 ile değiştirilebilir |
| Referans 1 | 400002 | `0x0001` | Frekans modunda **20000 = 46.02** (varsayılan 50 Hz) |
| Referans 2 | 400003 | `0x0002` | |
| Durum kelimesi | 400004 | `0x0003` | |
| Gerçek değer 1 | 400005 | `0x0004` | Frekans modunda 20000 = 46.02 |
| Gerçek değer 2 | 400006 | `0x0005` | |
| Veri giriş/çıkış 7…14 | 400007…400014 | | 58.107…58.114 ile seçilir |
| Hata kayıtları | 400090…400100 | `0x0059`… | Son başarısız isteğin kodu ve register'ı (s. 598) |
| **Her parametre** | 400101…465535 | | 58.33 kuralıyla, aşağıda |

Not: Bu register'lardan 32 bitlik kontrol/durum kelimesinin sadece alt 16 biti erişilebilir.

### Parametre adresleme — 58.33 Mode 0 (varsayılan, s. 442)

| Tür | Register | Örnek |
|---|---|---|
| 16 bit | `400000 + 100·grup + indeks` | 22.80 → 402280 |
| 32 bit (2 register) | `420000 + 200·grup + 2·indeks` | 22.80 → 424560 |

- 32 bitlik değerlerde kelime sırası 58.34 ile seçilir (varsayılan LO-HI).
- 16 bitlik ölçekler parametre listesindeki "FbEq16" sütununda, 32 bitlik ölçekler "Additional parameter data" bölümünde ("FbEq32").

| Okunacak değer | 16 bit register | 32 bit register | 32 bit ölçek |
|---|---|---|---|
| 01.06 Çıkış frekansı | 400106 (20000 = 46.02) | 420212–420213 | 100 = 1 Hz |
| 01.07 Motor akımı | 400107 (10000 = 46.05) | 420214–420215 | 100 = 1 A |
| 04.01 Aktif arıza kodu | 400401 | — | 1 = 1 (hex kod) |

### Kontrol kelimesi — ABB Drives profili (s. 579–580)

| Bit | Ad | 1 | 0 |
|---|---|---|---|
| 0 | OFF1 | Çalışmaya hazır | Rampayla dur |
| 1 | OFF2 | Devam | Serbest duruş |
| 2 | OFF3 | Devam | Acil stop |
| 3 | INHIBIT_OPERATION | Çalışma serbest | Çalışma engelli |
| 4 | RAMP_OUT_ZERO | Normal | Rampa çıkışı 0 |
| 5 | RAMP_HOLD | Rampa serbest | Rampa durdurulur |
| 6 | RAMP_IN_ZERO | Normal | Rampa girişi 0 |
| 7 | RESET | 0→1: arıza reset | |
| 10 | REMOTE_CMD | **Fieldbus kontrolü** | |

Durum makinesine göre başlatma sırası (s. 587):

| Komut | Değer |
|---|---|
| Hazırla | `0x0476` |
| Açmaya hazır | `0x0477` |
| **Çalış** | `0x047F` |

Dur için bit 0 = 0, örneğin `0x047E`.

### Durum kelimesi — ABB Drives profili (s. 583)

| Bit | Anlamı (1 ise) |
|---|---|
| 0 | Açmaya hazır |
| 1 | Çalışmaya hazır |
| 2 | Çalışma serbest |
| 3 | **Arıza** |
| 6 | Açma engeli |
| 7 | Uyarı |
| 8 | Referansa ulaşıldı |
| 9 | Uzaktan kontrol (EXT1/EXT2) |
| 10 | Limit üstünde |

### Ayarlar (s. 436–442)

| Parametre | Değer |
|---|---|
| 58.01 Protokol | 1 = Modbus RTU |
| 58.03 Adres | 1…247 |
| 58.04 Hız | 7 = 115,2 kbps (fabrika 19,2) |
| 58.05 Parite | **0 = 8N1** (fabrika 2 = 8E1) |
| 58.06 | 1 = Ayarları uygula. 58.01–58.05 vb. değişiklikler bununla ya da yeniden başlatmayla geçerli olur |
| 58.14 / 58.16 | Haberleşme kaybında yapılacak iş / süre (fabrika: yok / 30 s) |
| 58.25 Kontrol profili | 0 = ABB Drives, 5 = DCU |
| 58.26 Ref1 tipi | Hız/frekans (otomatik) veya 5 = Frekans |
| 20.01 Ext1 komutları | Embedded fieldbus |
| 28.11 Ext1 frekans ref1 | EFB ref1 |
| 46.02 Frekans ölçeği | 20000'e karşılık gelen Hz (fabrika 50 Hz) |
| **96.07 Parametre kaydet** | 1 = kaydet |

> **Kalıcı kayıt:** Fieldbus'tan yazılan parametreler kendiliğinden kalıcı belleğe
> kaydedilmez. 96.07 ile kaydetmek gerekir (96.07 parametre açıklaması). Bu, Yaskawa'daki
> ENTER-EEPROM'un karşılığı.

### Hidrolik asansör için sonuç

- **Her parametre Modbus'tan okunup yazılabiliyor** (400101…). "Arayüzden her ayarı değiştirme" hedefi için G120C'den çok daha uygun, Yaskawa'ya benzer.
- Haberleşme izleme süresi 58.16 ile ayarlanabiliyor ve fabrika değeri 30 s. Bizim 2 s'lik sorgulamamızla sorun çıkarmaz.
- Çıkış frekansı ve akım 32 bitlik register'lardan 0,01 hassasiyetle okunabiliyor.

---

## 4. Danfoss VLT Midi Drive FC 280 📘

Kaynaklar:
- *VLT Midi Drive FC 280 Design Guide, MG07B302 (05/2017)*, bölüm 5.8–5.10 "RS485 / Modbus RTU", s. 61–66.
- *FC 280 Programming Guide, MG07C302 (07/2016)*, parametre grubu 8 ve 16.

**PDU adresi = register − 1.** Örnek: 40108 → `0x006B` (s. 61).

Desteklenen fonksiyon kodları: 01, 03, 05, 06, 0F, 10, 0B, 11, 08 (s. 63).

### Kontrol ve durum: coil'ler üzerinden (s. 61–62)

FC 280'de kontrol kelimesi, referans ve durum **holding register'da değil, coil'lerde** tanımlı. Bizim Modbus katmanına coil yazma/okuma (FC05/0F, FC01) eklenmesi gerekir.

| Coil | İçerik | Yön |
|---|---|---|
| 1–16 | Kontrol kelimesi (FC profili) | Master → sürücü |
| 17–32 | Hız referansı, 0x0000–0xFFFF (−%200 … ~%200) | Master → sürücü |
| 33–48 | Durum kelimesi (FC profili) | Sürücü → master |
| 49–64 | Açık çevrimde çıkış frekansı | Sürücü → master |
| **65** | **0 = parametre yazımı sadece RAM'e, 1 = RAM + EEPROM** | Master → sürücü |

Kontrol kelimesi (FC profili, coil 1–16, Tablo 5.16):

| Coil | 0 | 1 |
|---|---|---|
| 01–02 | Sabit referans seçimi (lsb/msb) | |
| 03 | DC fren | DC fren yok |
| 04 | Serbest duruş | Serbest duruş yok |
| 05 | Hızlı stop | Hızlı stop yok |
| 06 | Frekansı dondur | Dondurma yok |
| 07 | Rampa stop | **Start** |
| 08 | — | **Reset** |
| 10 | Rampa 1 | Rampa 2 |
| 11 | Veri geçersiz | **Veri geçerli** |
| 16 | — | Yön ters |

Durum kelimesi (coil 33–48, Tablo 5.17):

| Coil | Anlamı (1 ise) |
|---|---|
| 33 | Kontrol hazır |
| 34 | Sürücü hazır |
| 36 | **Alarm** |
| 40 | Uyarı |
| 41 | Referansa ulaşıldı |
| 42 | Otomatik mod |
| 44 | **Çalışıyor** |
| 47 | Akım limitinde |
| 48 | Termik uyarı |

### Parametre adresleme (s. 63)

- **Register = 10 × parametre numarası.** Örnek: 3-12 → register 3120, yani PDU adresi 3119.
- 32 bitlik parametreler 2 register kaplar (örnek: 3-14 → 3410–3411).
- Ölçek "conversion index" ile belirlenir; değerler tam sayı olarak gider.
- Dizi parametrelerde indeks önce holding register 9'a yazılır.
- Yazma için 16 bit FC06, 32 bit FC10 kullanılır.

| Okunacak değer | Parametre | Register | Tür / ölçek |
|---|---|---|---|
| Çıkış frekansı | 16-13 | 16130–16131 | Uint32, ×0,1 Hz |
| Motor akımı | 16-14 | 16140 | Uint16, ×0,01 A |
| Durum kelimesi | 16-03 | 16030 | Uint16 |
| Alarm kelimesi | 16-90 | 16900–16901 | Uint32 |
| Uyarı kelimesi | 16-92 | 16920–16921 | Uint32 |
| Son Modbus parametre erişim hatası | — | 40007 (hatalı register: 40008) | Salt okunur (s. 62). Sürücü arızası değil, son başarısız erişimin kodu |

### Ayarlar (Programming Guide)

| Parametre | Değer |
|---|---|
| 8-30 Protokol | **[2] Modbus RTU** (fabrika [0] FC) |
| 8-31 Adres | 1…247 |
| 8-32 Hız | [7] 115200 (fabrika 9600) |
| 8-33 Parite/stop | **[2] parite yok, 1 stop** |
| 8-01 Kontrol yeri | [2] Sadece kontrol kelimesi (ya da [0] dijital + kontrol kelimesi) |
| 8-02 Kontrol kaynağı | [1] FC Port |
| 8-03 / 8-04 | Zaman aşımı süresi (fabrika 1 s) / zaman aşımında yapılacak iş ([2] Dur önerilir) |
| 8-10 Kontrol profili | [0] FC profili |
| 3-15 Referans 1 kaynağı | [11] Local bus |
| 3-03 Maksimum referans | Referansın %100'ü |
| 8-35 / 8-36 | Minimum / maksimum cevap gecikmesi |

### Hidrolik asansör için sonuç

- **Her parametre Modbus'tan okunup yazılabiliyor** (10 × parametre no.), RAM/EEPROM seçimi coil 65 ile yapılıyor. Bu açıdan ABB ve Yaskawa gibi uygun.
- Fark: start/stop ve referans **coil** ile gönderiliyor, bu yüzden adaptör için Modbus katmanına coil desteği eklenmeli.
- Referans ölçeği ⚠️: Kılavuz −%200…%200 aralığını veriyor. FC profilindeki genel kural `0x4000` = %100 (3-03 maksimum referans); sahada teyit edilmeli.
- 8-03 zaman aşımı fabrikada 1 s. Boşta 2 s'lik sorgulamamızla 8-04 açıksa arızaya düşer. Ya süre uzatılmalı ya da adaptör daha sık sorgulamalı.

---

## 5. Veriye dayalı Modbus profilleri (drives/profiles.py)

Aşağıdaki markalar tek bir genel sürücü sınıfıyla (`drives/profile.py`) ve bir
tabloyla (`drives/profiles.py`) sürülür. Kaynaklar, sayfa numaraları ve
doğrulanmamış (UNVERIFIED) noktalar `docs/arastirma/` altındaki araştırma
dosyalarındadır. **Hiçbiri gerçek sürücüde denenmedi.** Değerler `tests/test_profiles.py`
ile kılavuz örneklerine karşı sabitlenmiştir.

Adresler kabloya giden 0 tabanlı PDU adresidir.

| Marka (`driver`) | Kontrol registeri: RUN / STOP / reset | Referans | Arıza algılama | Çıkış Hz / akım | Üst baud | Güven |
|---|---|---|---|---|---|---|
| `danfoss` FC 302/102 | 2809: 0x047C / 0x043C / 0x04BC→0x043C | 2810, 0x4000 = 3-03 | 2909 bit 3 | 16129 ×0,1 / 16139 Int32 ×0,01 | 115200 | yüksek |
| `siemens` G120/V20 | 99: 0x047E→0x047F / 0x047E / 0x04FE→0x047E | 100, 0x4000 = p2000 | 109 bit 3 | 341 ×0,01 / 344 ×0,01 | 187,5k / 115,2k | orta-yüksek |
| `schneider` ATV320/340/630 | 8501: 1 / 0 / 0x0080 (rSF = Cd07) | 8502, 0,1 Hz | 3201 bit 3 | 3202 ×0,1 / 3204 ×0,1 | **38400** | orta-yüksek |
| `invt` GD20/GD200A | 0x2000: 1 / 5 / 7 | 0x2001, 0,01 Hz | 0x2102 ≠ 0 | 0x3000 ×0,01 / 0x3004 ×0,1 | **57600** | yüksek |
| `inovance` MD500-PLUS | 0x2000: 1 / **6** / 7 | 0x1000, 10000 = F0-10 | 0x8000 ≠ 0 | 0x1001 ×0,01 / 0x1004 ×0,01 (?) | 115200 | yüksek |
| `mitsubishi` FR-E800/A800 | 8 (40009): 2 / 0 / — (panelden) | 13 (40014 RAM), 0,01 Hz | 8 bit 15 | 200 ×0,01 / 201 ×0,01 | 115200 | yüksek / orta |
| `fuji` FRENIC-Ace | 0x0706 (S06): 1 / 0 / 0→S14=1 | 0x0705 (S05), 0,01 Hz | 0x080E bit 11 | 0x0809 ×0,01 / 0x080B %0,01 × sürücü akımı | **38400** | orta |

Ortak kurallar:

- Açılışta parametre yazılmaz, yalnızca STOP gönderilir. Haberleşme, komut ve
  referans kaynağı, rampalar ve haberleşme kaybı arızası sürücü panelinden bir
  kez ayarlanır. Kontrol listesi Sürücü sekmesinde (`drives/catalog.py`).
- Kalkıştan önce arıza biti ya da arıza kodu okunur. Sürücü arızadaysa RUN verilmez.
- INVT ve Fuji, Modbus'tan yazılan parametreleri EEPROM'a kaydeder. Gelişmiş
  sekmesinden sık yazılmamalı.
- Delta, LS ve FRENIC-Lift için Modbus haritası doğrulanamadı. Bunlar ve diğer
  asansör sürücüleri **klemens modu** (`driver: terminal`) ile kullanılır.

## 6. Klemens modu (`driver: terminal`, yeni kartın J15/J16/J17'si)

| İşlev | Kart ucu | Donanım | Not |
|---|---|---|---|
| RUN (ileri) | J15 DO1 | AQY212GS photoMOS kuru kontak (TCA9555 P0.0) | NPN/PNP fark etmez |
| Arıza reset | J15 DO4 | photoMOS (P0.3) | darbe |
| Arıza girişi | J16 IN1 | LTV-814 AC opto (P1.0) | fail-safe: kapalı = sağlıklı |
| Frekans referansı | J17 AO/SG | MCP4725 + OPA2171, 0-10 V, yalıtımlı | 10 V = `max_hz` |
| Geri besleme (isteğe bağlı) | J17 AI1/AI2 | ADS1115, 0-10 V veya 0-20 mA (JP3/JP4) | çıkış Hz, akım |

Sürücünün STO girişi karttan sürülmez. STO'yu sürücünün kendi kılavuzuna göre bağlayın.

## Yeni marka eklerken kontrol listesi

Her marka için şu bilgiler kılavuzdan çıkarılmalı:

1. Çalıştır/durdur komutu, frekans referansı ve ölçeği, durum ve arıza register'ları.
2. Çıkış frekansı ve akımı register'ları ile ölçekleri.
3. Parametre numarasından Modbus adresine dönüşüm kuralı ve değer ölçekleri.
4. Yazılan parametre ne zaman geçerli olur, kalıcı kayıt nasıl yapılır (Yaskawa'daki ENTER'ın karşılığı).
5. Sürücüyü Modbus'tan kontrole alan ayarlar (hız, adres, parite, komut ve referans kaynağı).
6. Hidrolik için başlangıç ayarları (Yaskawa'daki `hydro.defaults` karşılığı): sürücünün kendi rampaları kapalı, kontrol yöntemi, taşıyıcı frekans.

Sahada önce **sadece okuma** yapılmalı: paneldeki bilinen birkaç parametre Modbus'tan okunup karşılaştırılmalı. Sonra tek tek yazma denemeleri, en son düşük hızda sefer.
