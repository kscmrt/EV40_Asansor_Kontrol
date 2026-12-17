# Drive research: INVT, Inovance, LS Electric, Nidec/Control Techniques

Template: `SABLON.md`. Research date: 2026-12-13. Web research only.
Rule used: a value is written as confirmed only if it was read in a
manufacturer document (text extracted from the PDF). Everything else is marked
`UNVERIFIED`. Register addresses computed from a manufacturer formula (not
printed in a table) are marked "computed".

Page numbers: "p.N" = page number printed in the manual footer. "PDF p.N" =
page index in the PDF file when the printed number was not readable.

---

## 0. Recommendation (read first)

Controller pattern assumed: every 50-100 ms write the frequency reference (FC06,
one register), write RUN/STOP only on change, read 3-5 monitor registers (FC03).

| Family | Modbus RTU for 50-100 ms reference updates | Main limits / risks |
|---|---|---|
| INVT GD20 / GD200A | **Realistic.** Reference 2001H is a "communication setting" address, not a function code, so it is not a parameter write. The EEPROM warning in the manual applies to function-code addresses; RAM-only writes use address bit 15 (e.g. 8007H). | **Max baud 57600** (P14.01 = 6). The bus must drop from 115200. Default response delay P14.03 = 5 ms. Max 16 words per FC03 read. Whether 2001H ever goes to EEPROM is not stated: `UNVERIFIED` (very likely RAM). |
| Inovance MD500-PLUS (MD500 class) | **Realistic.** Reference 1000H is a non-parameter "communication reference" (-10000..+10000 = -100.00..+100.00 % of F0-10). 115200 baud available (Fd-00). Default response delay Fd-03 = 2 ms. | RS-485 needs the **MD38TX1 extension card** (not on board). Parameter writes go to EEPROM unless the RAM address form is used (F group: high byte Fx to 0x; A group: Ax to 4x). MD290 itself: not verified from a primary document. |
| LS Electric S100 / iS7 / H100 | **Probably realistic, NOT verified.** LS "common area" frequency/command registers (0x0005 / 0x0006) are the defaults the S100 fieldbus option maps for control. | The S100/iS7/H100 user manuals could not be read (PDF > 10 MB through the fetch tool; ManualsLib/manuals.online blocked). Almost every LS register below is `UNVERIFIED`. Do not wire LS until the manual is checked. |
| Nidec/CT Unidrive M200 (M400 same protocol family) | **Realistic.** Write 01.021 (Preset Reference 1, register 120) with control word 06.042 bit 8 = 1. Parameters have the "US" (user save) attribute: writes stay in RAM until an explicit save (Pr mm.000 = 1000/1001 + reset), so **no EEPROM wear** from continuous writes. 115200 baud available. | M200 needs the **AI-485 adaptor** for RS-485. Drive always transmits 2 stop bits. Hardware enable (terminal 11) must be on. Max slave response time is "quoted in the data sheet" only: `UNVERIFIED`. Control-word watchdog (bit 14) must be toggled at least every 1 s. |

Bus budget check (own calculation, not from a manual): at 57600 8E1 one
character is ~0.19 ms. FC06 request + echo = 16 characters, ~3.1 ms, plus
3.5-character gaps and the drive response delay (INVT default 5 ms) gives
~10 ms. One FC03 read of 5 registers adds ~6 ms + delay. A 100 ms cycle uses
about 20-25 % of the bus. At 115200 (Inovance, CT) about half of that.
50 ms cycles are possible for one drive; reduce reads (for example read
monitors every 2nd cycle) if more drives share the bus.

General advice for all families: keep the drive's own accel/decel time short
but not zero (for example 0.1-0.5 s from 0 to max), so 100 ms reference steps
are smoothed by the drive. Enable the drive's comm-loss timeout so the pump
stops if the Pi dies.

---

## 1. Turkey market check (hydraulic lift VVVF / lift inverters)

Findings (no Turkish source found that ships INVT, Inovance, LS or Nidec for
hydraulic lifts):

- Blain Hydraulics (hydraulic lift valves; has a Turkish-language site; also
  used by Turkish home-lift makers such as Devas) sells the EV4 VVVF valve packaged with **Yaskawa L1000H**; Yaskawa
  says L1000H packages are sold and supported exclusively by Blain.
  Sources: https://www.yaskawa.eu.com/blain-hydraulic-lift-drives_u370 ,
  https://www.blain.de/asansoer-valfi/asansoer-komponenti/?lang=tr
- Turkish symposium paper (EMO) names Blain EV4-vvvf as one of the energy
  efficient hydraulic solutions on the market:
  https://www.emo.org.tr/ekler/17d2a49f851c443_ek.pdf
- KLEEMANN HYDRO VVVF Kit (retrofit/new, 2.2-55 kW power units, GENIUS20 panel,
  only for BLAIN EV100 valve). Inverter brand is not named in the brochure.
  https://kleemannlifts.com/system/files/2026-03/products-vvvfkit-en-20260306.pdf
- Turkish lift integrator article listing the inverters used in Turkish lift
  panels: Arkel ADrive, Hedefsan HD Driver, Mik-El MD-STO, Fuji FRENIC-Lift
  (LM2C, LM3), Yaskawa L1000A / LA500, Ziehl-Abegg ZAdyn, KEB COMBIVERT
  F5/F6/S6, integrated drives in Arkel ARCODE/ARCUBE and Aybey AE-MAESTRO.
  Hydraulic panels are mentioned (Mik-El) without naming a drive.
  https://mersinteknikasansor.com/haber-asansorde-hangi-pano-secilmeli-79.html
- Nigtek 2021 catalogue (Turkish lift maker): panel section next to "Hidrolik
  Pano" lists "Arkel A-drive & Fuji Frenic-lift & Ziehl-Abegg Zetadyn inverter
  options" (it is not fully clear if this line belongs to the hydraulic panel).
  https://www.nigtekasansor.com/nigtek-asansor-2021-e-katalog.pdf
- Mik-El (Turkish controller maker) lists Yaskawa L1000A with its control
  systems, including hydraulic panels: https://www.mik-el.com/?page_id=163
- Arkel ADrive: Turkish lift VVVF drive; Arkel says it is EN81-20 compatible
  for hydraulic and roped systems: https://www.arkel.com.tr/en/products/adrive-vvvf-inverter/adrive-vvvf-inverter
- Hidroteknik (Denizli) makes hydraulic lift power units and speed-controlled
  valves; drive brand not stated:
  https://www.hidroteknik.com.tr/hizmetler/hidrolik-guc-unitesi-imalati

Conclusion: in Turkey, hydraulic VVVF is mostly Blain EV4 + Yaskawa L1000H,
or a lift-specific inverter (Arkel ADrive, Fuji FRENIC-Lift, Yaskawa L1000A)
in the controller maker's panel. General-purpose drives (INVT, Inovance, LS,
Nidec) were not found in Turkish hydraulic-lift catalogues. Confidence:
medium (vendor pages, no market statistics).

---

## 2. Drive families

### INVT Goodrive20 (GD20) and Goodrive200A (GD200A)

Manual(s):
- [GD20] "Goodrive20 Series VFD" operation manual, doc no. 66001-00430,
  V2.1 (upload 2025-09-02),
  https://www.invt.com/uploads/file1/20250902/GD20%20VFD%20Manual_V2.1.pdf
  (Chapter 7 Communication protocol, p.117-143; P14 group p.99-102).
- [GD200A] "Goodrive200A Series VFD" manual, doc no. 66001-00342, V2.9
  (upload 2026-04-15),
  https://www.invt.com/uploads/file1/20260415/GD200A-Manual_EN_V2.9.pdf
  (Chapter 9 Communication protocol, 9.5 p.151-153; P14 p.106-107).
  A V3.1 exists (https://www.invt.com/uploads/file1/20260805/GD200A_Manual_EN_V3.1.pdf)
  but was too large to read; values below are from V2.9.
- GD350: not researched (time). `UNVERIFIED`.

RS-485 physical: terminals 485+ and 485-; "485+ corresponds to A, and 485-
corresponds to B" [GD20 sec. 7.2, p.117-118]. Built-in termination: not
stated; manual recommends a 120 ohm terminal resistor on long lines
[GD20 sec. 7.2] (`UNVERIFIED` whether there is a switchable on-board resistor).
Isolation: `UNVERIFIED`.

Protocol: Modbus RTU and ASCII. Function codes 03H (read N words, max 16
continuous), 06H (write one word), 10H (write continuous) [GD20 sec. 7.3,
7.3.1.1, 7.5.1-7.5.3, p.125-141].

Addressing: function code PXX.YY -> high byte = group in hex, low byte =
index in hex. Examples from the manual: P05.05 -> 0505H, P10.01 -> 0A01H
[GD20 sec. 7.4.1, p.131]; P05.06 -> 0506H, P10.01 -> 0A01H [GD200A 9.5.1,
p.151]. So P00.06 -> 0006H, P14.04 -> 0E04H (computed). Addresses are the PDU
address directly (no 4xxxx offset, no -1).
RAM-only write: set the MSB of the address from 0 to 1, example P00.07 ->
8007H; write-only, invalid for reading [GD20 p.131-132; GD200A p.151].

Comm settings (P14 group) [GD20 p.99-102; GD200A p.106-107]:
- P14.00 local address 1-247, default 1 (0 = broadcast).
- P14.01 baud: 0=1200, 1=2400, 2=4800, 3=9600, 4=19200, 5=38400,
  6=57600. Default 4 (19200). **Max 57600; 115200 not available.**
- P14.02 data format: 0 = N,8,1 RTU; 1 = E,8,1 RTU (default 1); 2 = O,8,1;
  3 = N,8,2; 4 = E,8,2; 5 = O,8,2 RTU; 6-17 ASCII.
- P14.03 response delay 0-200 ms, default 5 ms.
- P14.04 RS485 timeout 0.0 (invalid)-60.0 s, default 0.0; fault "CE".
- P14.05 transmission error processing: 0 alarm + coast to stop (default),
  1 keep running, 2 stop in stop mode without alarm (comm mode only),
  3 stop in stop mode without alarm (any mode).
- P14.06 ones: 0 respond to writes / 1 no response to writes (faster);
  tens: comm password; hundreds: user-defined command/frequency addresses
  P14.07 (default 0x2000) / P14.08 (default 0x2001) valid.
- Power cycle needed after change: `UNVERIFIED` (not stated).

Panel steps before Modbus works:
- P14.00 = node address; P14.01 = 6 (57600) or lower; P14.02 = 1 (8E1) or
  0 (8N1) to match the Pi.
- P00.01 = 2 (run command channel = communication) [GD20 p.31-32].
- P00.06 = 8 (A frequency = Modbus communication) [GD20 p.33-34;
  GD200A P00.06 option "8: Modbus communication", PDF p.56].
- P14.04 / P14.05 comm-loss settings (see below).

Command source = Modbus: P00.01 = 2.
Reference source = Modbus: P00.06 = 8.

Control word: 2000H (R/W) values: 0001H forward run, 0002H reverse run,
0003H forward jog, 0004H reverse jog, 0005H stop (ramp), 0006H coast to stop,
0007H fault reset, 0008H jog stop [GD20 7.4.2, p.132; GD200A 9.5.2, p.152].
No state machine; one value per command. RUN FWD = 0001H, STOP = 0005H,
RESET = 0007H.

Frequency reference: 2001H, 0-Fmax, unit 0.01 Hz (10 Hz = 03E8H in the
manual example) [GD20 p.132, p.141; GD200A p.152]. Fmax = P00.03.

Status word: 2100H: 0001H forward running, 0002H reverse running (GD20 table
prints "forward running" twice, typo), 0003H stop, 0004H fault, 0005H POFF,
0006H pre-exciting (GD20 only). 2101H: bit0 bus voltage established
(GD20) / ready to run (GD200A); bit4 overload pre-alarm; bit5-6 command
channel (00 keypad, 01 terminal, 10 communication) [GD20 p.133-134; GD200A
p.153]. No dedicated at-speed bit: compare 3000H with 3001H.

Monitors [GD20 p.134; GD200A p.153]:
- 3000H running frequency, 0.01 Hz.
- 3001H set frequency, 0.01 Hz.
- 3002H bus voltage, 0.1 V (GD20). GD200A table only gives range 0-1200 V:
  unit `UNVERIFIED`.
- 3004H output current, 0.1 A (GD20). GD200A unit `UNVERIFIED` (range
  0.0-5000.0 A suggests 0.1 A).
- 2102H fault code; list = fault type table in Chapter "Fault tracking"
  (GD20 p.~110-116) [GD20 p.134].
- 2103H identification code: GD20 = 0x0106, GD200A = 0x0107.

Fault reset method: write 0007H to 2000H.

Comm-loss protection: P14.04 = 0.5 s (recommended for 50-100 ms polling;
own value) and P14.05 = 0 (alarm "CE" + coast) or 2 (ramp stop without
alarm). For a hydraulic up-run, coast stop is acceptable (car held by the
check valve) - project decision.

Ramps: P00.11 ACC time 1, P00.12 DEC time 1, 0.0-3600.0 s, time from 0 Hz to
P00.03 [GD20 p.36]. MIN = 0.0 s. Unit 0.1 s (so Modbus value 10 = 1.0 s;
scaling `UNVERIFIED`, follows "Fieldbus ratio values" sec. 7.4.3 p.135).

Stop mode: P01.08: 0 decelerate to stop (default), 1 coast [GD20 p.~40].

Control mode: P00.00: 0 SVC 0, 1 SVC 1, 2 SVPWM (V/f) - manual says 2 suits
"fan and pump" [GD20 p.31]. Recommended for pump: 2 (V/f). Default 2.

Motor nameplate (P02 group, motor 1) [GD20 p.45]:
- P02.01 rated power 0.1-3000.0 kW (0.1 kW).
- P02.02 rated frequency 0.01 Hz-P00.03, default 50.00 Hz.
- P02.03 rated speed 1-60000 rpm.
- P02.04 rated voltage 0-1200 V.
- P02.05 rated current 0.8-6000.0 A (0.1 A).
- Poles: no separate parameter found (derived from P02.02/P02.03):
  `UNVERIFIED`.
- Writing P02.01 initializes P02.02-P02.10 [GD20 p.45].
- Auto-tune: P00.15 = 2 static autotuning 1 (full), 3 static 2 (partial),
  1 rotating [GD20 p.37].

Parameter save: function-code writes go to EEPROM; manual warns frequent
storage shortens EEPROM life and gives the RAM address (MSB = 1). 2000H/2001H
are not function codes; their storage behaviour is not stated (`UNVERIFIED`,
expected RAM). Never write P00.10 (keypad frequency) cyclically without the
8xxxH form.

Quirks:
- Max 16 registers per FC03.
- Broadcast (address 0) accepted, no response.
- P14.06 ones = 1 suppresses write responses (faster, but no confirmation;
  not recommended for a lift).
- GD20 baud max 57600 -> the shared bus must run at 57600 or less.

Confidence: high for GD20 register map and P14 (read in V2.1); high for
GD200A map (V2.9). Check on site: real response time at 57600, whether
2001H survives power loss (it should not matter), 3002H/3004H units on
GD200A, termination resistor on board.

---

### Inovance MD500-PLUS (MD500 class); MD290 not verified

Manual(s):
- "MD500-PLUS Series General-Purpose AC Drive Software Guide", data code
  19011580, version A04,
  https://inovance.eu/fileadmin/downloads/Manuals/EN/MD500-PLUS/MD500-PLUS_Software_Guide_EN_A04_19011580.pdf
  (Appendix "Communication", printed p.692-705 = PDF p.693-706; parameter list
  PDF p.7-12; Parameter groups).
- MD290 user guide (data code 19010376, A05 2020-07) was found only as
  distributor copies larger than the fetch limit; **not read**. Everything
  below is MD500-PLUS; applying it to MD290 / classic MD500 is `UNVERIFIED`
  (the classic MD380/MD500 protocol is widely reported as the same, but not
  confirmed here).

RS-485 physical: "The RS485 extension card MD38TX1 must be inserted into the
AC drive" [printed p.~696, PDF p.697]. Terminal names, termination and
isolation: on the card, see card manual - `UNVERIFIED`.

Protocol: Modbus RTU (drive is slave). FC 03 / 06 used in the manual
examples (example frame `01 06 20 00 00 02 03 CB` = reverse run, PDF p.495).
FC16 support: `UNVERIFIED`.

Addressing [printed p.692-693, p.700-701]:
- Read/write with EEPROM: high byte = group (F0-FF, A0-AF), low byte =
  index in hex. F0-16 -> F010H; AC-08 -> AC08H; F3-12 -> F30CH.
- RAM-only write: F group high nibble F -> 0 (F0-16 -> 0010H, F3-12 ->
  030CH); A group A -> 4 (AC-08 -> 4C08H, A0-05 -> 4005H). RAM addresses
  are write-only.
- U group (monitors) high byte 70-7F: U0-11 -> 700BH.
- No 4xxxx offset; address used as PDU address.

Comm settings (Fd group) [printed p.704-705]:
- Fd-00 baud (ones digit, Modbus): 0=300, 1=600, 2=1200, 3=2400, 4=4800,
  5=9600, 6=19200, 7=38400, 8=57600, 9=115200. Default 5005 (ones = 5 =
  9600).
- Fd-01 data format: 0 = 8N2 (default), 1 = 8E1, 2 = 8O1, 3 = 8N1.
- Fd-02 local address 1-247, default 1, 0 = broadcast.
- Fd-03 response delay 0-20 ms, default 2 ms.
- Fd-04 comm timeout 0.0 s (invalid) / 0.1-60.0 s, default 0.0; fault
  Err16 (E16).
- Power cycle needed after change: `UNVERIFIED`.
- F0-28 "communication protocol selection" is mentioned in the text
  (PDF p.495) but the MD500-PLUS parameter list shows F0-28 as auxiliary
  frequency coefficient: protocol selection parameter `UNVERIFIED`.

Panel steps before Modbus works:
- Fit MD38TX1. Fd-00 = 9 (115200) or match Pi; Fd-01 = 3 (8N1) or 1
  (8E1); Fd-02 = address.
- F0-02 = 2 (command source = communication) [PDF p.8].
- F0-03 = 9 (main frequency source X = communication) [PDF p.9].
- F0-10 maximum frequency (defines 100 % of 1000H) [PDF p.~10].
- Fd-04 + F9-49 comm-loss.

Command source = Modbus: F0-02 = 2. Reference source = Modbus: F0-03 = 9.

Control word: 2000H (write-only): 0001 forward run, 0002 reverse run, 0003
forward jog, 0004 reverse jog, 0005 coast to stop, 0006 decelerate to stop,
0007 fault reset [printed p.694 and p.702]. Note: STOP (ramp) = 0006, not
0005. RUN FWD = 0001, RESET = 0007.

Frequency reference: 1000H, -10000..+10000 = -100.00..+100.00 % of F0-10
(maximum frequency) [printed p.694, p.701-702]. Example: F0-10 = 50.00 Hz,
35 Hz -> 7000.

Status word: 3000H (read-only): 0001 forward running, 0002 reverse running,
0003 stop [printed p.693, p.702]. Fault: read 8000H (0000 = no fault). No
ready / at-speed bits: compare 1001H with reference.

Monitors [printed p.701, U0 list PDF p.470]:
- 1001H running frequency; U0-00 (7000H) unit 0.01 Hz.
- 1002H bus voltage; U0-02 (7002H) unit 0.1 V (table alignment poor:
  `UNVERIFIED` resolution).
- 1004H output current; U0-04 (7004H) unit A, resolution `UNVERIFIED`
  (0.1 A or 0.01 A depending on power).
- 8000H fault code, list on printed p.703 (0x10 = communication fault,
  etc.); full list chapter 5 "Fault Codes".

Fault reset method: write 0007 to 2000H.

Comm-loss protection: Fd-04 = 0.5 s (own value) -> E16. Action: F9-49 ones
digit (E16): 0 coast, 1 decelerate to stop, 4 warning, 5 canceled; default
0 [PDF p.257].

Ramps: F0-17 accel time 1, F0-18 decel time 1, 0.0-6500.0 s, default 20 s,
change in real time [PDF p.11]; F0-19 time unit 0 = 1 s, 1 = 0.1 s
(default 1); value 2 = 0.01 s `UNVERIFIED`. MIN = 0.0.

Stop mode: F6-10 (0xF60A): 0 decelerate to stop (default), 1 coast
[PDF p.212].

Control mode: F0-01: 0 SVC (default), 1 FVC, 2 V/f, 5 PMVVC [PDF p.8].
Recommended for pump: 2 (V/f). F0-00 G/P type: 2 = P type (fan and pump).

Motor nameplate [PDF p.12]: F1-00 motor type (0xF100), F1-01 rated power
0.1-1000.0 kW (0xF101), F1-02 rated voltage 1-2000 V (0xF102), F1-03 rated
current 0.1-6553.5 A (0xF103), F1-04 rated frequency (0xF104), F1-05 rated
speed rpm (0xF105). Poles: not a separate parameter (`UNVERIFIED`).
Auto-tune: F1-37 (0xF125) = 1 static partial (Rs, Rr, L0), 2 dynamic full,
3 with-load full [PDF p.116].

Parameter save: F/A-group writes at Fxxx/Axxx go to EEPROM; manual warns
"Frequent storage to the EEPROM reduces its service life" and gives RAM
addresses (0xxx/4xxx). 1000H/2000H are non-parameter data, no EEPROM.
EEPROM fault E21 exists for comm writes [printed p.~705+].

Quirks:
- MD38TX1 card is mandatory.
- Default data format 8N2 (not 8N1).
- Max registers per read: `UNVERIFIED`.
- 2000H codes differ from INVT (0005 = coast here).

Confidence: high for MD500-PLUS; low for MD290 and classic MD500 (manual not
read). Check on site: exact model, MD38TX1 present, firmware, unit of 1004H.

---

### LS Electric S100 (and iS7 / H100)

Manual(s) actually read:
- "S100 Ethernet Module Manual" (option card), EN, file
  S100_EtherNet_User Manual_EN_211122 (revision history shows 2nd edition
  2015.07, S/W V2.0),
  https://sol.ls-electric.com/uploads/document/16411970216160/S100_EtherNet_User%20Manual_EN_211122.pdf
- S100 user manual, iS7 and H100 user manuals: **not readable** with the
  tools here (official copies > 10 MB, mirror sites blocked). Candidates:
  https://www.famcocorp.com/uploads/product/Electricity/LS/Inverter/LS-Inverter-S100-Manual.pdf ,
  https://www.tme.eu/Document/573eac1cc90e34ffc342cafb52e5f781/LS-LV-S100-0-4-22kW-Manual.pdf ,
  https://www.wolfautomation.com/media/pdf/ac-drives/lsis/s100/ls-s100-userman-21.pdf ,
  H100 V3.5: https://www.scribd.com/document/513943008/H100-User-Manual-EN-V3-5-210507

What the official option manual confirms:
- S100 communication group is "CM" (not COM): CM-52 Para Control-1 default
  0x0005, CM-53 Para Control-2 default 0x0006 (the two inverter addresses a
  fieldbus master writes), CM-31 Para Status-1 default 0x000A, CM-32
  Para Status-2 default 0x000D [Ethernet manual p.11-12].
- Fieldbus reference/command requires DRV-07 (Freq Ref Src) = FieldBus and
  the run source set to FieldBus [Ethernet manual p.~39-40]. (This is for
  the option card, not for the built-in RS-485.)

All template fields for the built-in RS-485 - `UNVERIFIED`:
- RS-485 physical: terminals S+ / S- / SG (search snippet from S100 manual,
  not read) `UNVERIFIED`. Termination switch `UNVERIFIED`.
- Protocol: Modbus RTU and "LS INV 485" via CM-02 Int485 Proto (0 = Modbus
  RTU, 2 = LS Inv 485) `UNVERIFIED`. CM-01 Int485 St ID 1-250
  `UNVERIFIED`. CM-03 Int485 BaudR, default 3 = 9600 `UNVERIFIED`; max
  baud `UNVERIFIED`. CM-04 parity/stop `UNVERIFIED`.
- Command source: DRV-06 (Cmd Source) = 3 "Int 485" `UNVERIFIED`.
- Reference source: DRV-07 (Freq Ref Src) = 6 "Int 485" `UNVERIFIED`.
- Common area: 0x0005 frequency reference 0.01 Hz, 0x0006 run command
  (bit0 stop, bit1 forward, bit2 reverse, bit3 fault reset per older LS
  drive manuals) `UNVERIFIED` for S100. 0x0004 meaning `UNVERIFIED`.
- S100 expansion common area 0x0380 frequency command (0.01 Hz), 0x0381 RPM
  command, 0x0382 operation command (search snippet from manual p.163, not
  read) `UNVERIFIED`.
- Parameter address formula (e.g. 0x1000 + group offset + code)
  `UNVERIFIED`. Parameter save command (0x03E0 or similar) `UNVERIFIED`.
- Comm-loss: PRT-12 Lost Cmd Mode / PRT-13 Lost Cmd Time `UNVERIFIED`.
- Ramps DRV-03 Acc Time / DRV-04 Dec Time (seen in an official S100 web
  winder manual: https://www.ls-electric.com/upload/customer/download/a13969d3-fce2-4251-8e46-fde02a9da37f/S100_Manual_Web_150623.pdf );
  ranges and min `UNVERIFIED`.
- Stop mode (ADV-08), control mode (DRV-09), motor params (BAS group),
  auto-tune (BAS-20) `UNVERIFIED`.
- EEPROM behaviour of common-area writes `UNVERIFIED`.

Confidence: low. Action: download the official S100 (and/or H100, iS7)
user manual from LS Solution Square (https://sol.ls-electric.com) by hand
and fill this section before using an LS drive.

---

### Nidec / Control Techniques Unidrive M200 (M201); M400 not read

Manual(s):
- "Unidrive M200 / M201 Control User Guide", part number 0478-0351-02,
  Issue 2 (distributor-hosted copy of the CT PDF),
  https://backend.inverterdrive.com/file/CT-M200-M201-Control-Guide
  (5.12 communications p.28; Menu 0 table p.29-30; Pr 00 functions p.34;
  8.6 CT Modbus RTU specification p.56-60; parameter attributes p.67).
- Control Techniques Application Note AN0027 "Using the Drives Control
  Word", Unidrive M series (date in PDF garbled, appears 3/15/17),
  https://controltechniquesfaqhelp.zendesk.com/hc/en-us/article_attachments/360069932034
- M400 Control User Guide (0478-0349-03) not read: M400 values
  `UNVERIFIED` (same CT Modbus RTU and mm.ppp scheme expected).
- Parameter Reference Guide (10.040 bit list) not read.

RS-485 physical: needs the **AI-485 adaptor**: 2-wire EIA-485, RJ45 or screw
terminals in parallel, 1.25 unit load [p.28]. Termination on the adaptor:
`UNVERIFIED`. Isolation: `UNVERIFIED` (manual recommends an isolated
USB converter).

Protocol: Modbus RTU only, always slave [p.28]. Function codes 3, 6, 16, 23
[p.57]. 32-bit access by setting bit 14 of the register address [p.59].

Addressing [p.57]: standard mode register = mm x 100 + ppp - 1; modified
mode (Serial Mode, for ppp > 99) = mm x 256 + ppp - 1. "The Modbus slave
device increments the register address by 1". Examples printed:
01.021 -> 120 (0x0078), 01.000 -> 99 (0x0063); modified 03.161 -> 928
(0x03A0). Computed (standard): 06.042 -> 641, 10.040 -> 1039, 05.001 ->
500, 04.001 -> 400, 05.005 -> 504, 10.020 -> 1019, 10.038 -> 1037,
02.011 -> 210, 02.021 -> 220.

Comm settings [p.28-30]:
- Serial Mode 11.024: 8 2 NP (0), 8 1 NP (1), 8 1 EP (2), 8 1 OP (3), M
  variants (4-7, modified addressing), 7-bit (8-11). Default `UNVERIFIED`.
- Pr 43 Serial Baud Rate 11.025: 600 (1) ... 19200 (6) default ... 57600
  (8), 76800 (9), 115200 (10).
- Pr 44 Serial Address 11.023: 1-247, default 1.
- Pr 45 Reset Serial Communications 11.020: changes take effect after power
  up or after setting this to On (1). If changed via comms, reply uses old
  baud; master waits >= 20 ms.
- Drive accepts 1 or 2 stop bits but always transmits 2 [p.56].

Panel steps before Modbus works:
- Fit AI-485; set Pr 43, Pr 44, 11.024; Pr 45 = On.
- Hardware enable on terminal 11 (drive enable) must be active.
- 06.040 sequence latching = Off; 06.043 control word enable = On [AN0027].
- 01.014 reference selector = 0 (default) so that control word bit 8
  selects Preset Reference 1 (01.021) [AN0027].

Command source = Modbus: 06.043 = 1 and control word bit 7 = 1 [AN0027].
Reference source = Modbus: write 01.021 with control word bit 8 = 1
[AN0027].

Control word 06.042 (register 641) [AN0027]:
- bit0 enable, bit1 run forward, bit2 jog forward `UNVERIFIED`, bit4/bit5
  direction (examples), bit7 auto/manual (must be 1), bit8 analog(0)/preset
  (1) reference, bit12 trip drive, bit13 reset (0->1 edge), bit14 watchdog
  (0->1 edge at least every 1 s, else trip).
- Values: enable, no run = 0x0081 (129); RUN FWD with preset ref =
  0x0183 (387, binary 110000011); disable = 0x0080 (128). Derived from the bit
  table, not printed in AN0027 (`UNVERIFIED`): STOP (ramp) = 0x0181 (385,
  run bit off, enable on, stop per 06.001); RESET = set bit13 (0x2181 then
  back to 0x0181).
- No CiA402 state machine.

Frequency reference: 01.021 Preset Reference 1, 0.00 Hz to Pr 02, RW, "US"
attribute [p.29]. Modbus integer scaling (value x 100 for 2 decimals):
`UNVERIFIED` (not stated in the pages read). Max = Pr 02 (01.006).

Status word: 10.040 (register 1039) bit layout `UNVERIFIED` (Parameter
Reference Guide not read). Alternatives: 10.001 and 10.002 (listed in
the M200 feature index p.~68; names "Drive OK" / "Drive Active"
`UNVERIFIED`), 10.020 Trip 0 (confirmed, p.30).

Monitors [p.30]: 05.001 output frequency ±550.00 Hz (reg 500); 04.001
current magnitude A (reg 400); 05.005 DC bus voltage 0-1190 V (reg 504);
10.020 Trip 0 (last trip code, 0-255, reg 1019). Units/scaling as integer
`UNVERIFIED`. Trip list: "Diagnostics" chapter of the M200 guide.

Fault reset method: control word bit 13 edge, or 10.038 = 100 (drive reset
through serial comms) [p.26].

Comm-loss protection: control word watchdog bit 14 (1 s) [AN0027]. A
separate serial timeout parameter: `UNVERIFIED`.

Ramps: Pr 03 02.011 Acceleration Rate 1, Pr 04 02.021 Deceleration Rate 1,
0.0-32000.0 s/100 Hz, defaults 5.0 and 10.0 s/100 Hz [p.29]. MIN 0.0.
Ramp Mode 02.004 Fast (0) / Std (1, default) / Std.bst / Fst.bst; Ramp
Enable 02.002 [p.29]. Use Fast (0) for a pump (no DC bus hold-off); own
recommendation.

Stop mode: Pr 31 06.001: Coast (0), rp (1, default), rp.dc I (2), dc I
(3), td.dc I (4), dis (5), No.rp (6) [p.29].

Control mode: Pr 41 05.014: Ur.S (0), Ur (1), Fd (2, fixed boost = V/f),
Ur.Auto (3), Ur.I (4, default), SrE (5, square law), Fd.tAP (6) [p.29].
Pump: SrE (5) or Fd (2); own recommendation.

Motor nameplate [p.29-30]: Pr 06 05.007 rated current A; Pr 07 05.008
rated speed rpm (0.0-33000.0); Pr 08 05.009 rated voltage V; Pr 09 05.010
power factor; Pr 39 05.006 rated frequency (0.0-550.00 Hz); Pr 40 05.011
poles (Auto (0) to 32). No rated power parameter in Menu 0.
Auto-tune: Pr 38 05.012 = 1 stationary, 2 rotating (needs enable + run)
[p.~45].

Parameter save: parameters with "US" are saved in EEPROM only when the user
starts a save [p.67]. Save: 1000 (only if no undervoltage) or 1001 in Pr
00 / Pr mm.000 (e.g. 01.000 = register 99), then reset (10.038 = 100)
[p.26, p.34]. Continuous writes to 01.021 do not wear EEPROM.

Quirks:
- Max registers per read: "slave imposes an upper limit", exceed ->
  exception 2; value in data sheet `UNVERIFIED` [p.57].
- Min/max slave response time "quoted in the data sheet" `UNVERIFIED`
  [p.56].
- FC16 with a bad value stops the block without exception [p.60].
- 2 stop bits always transmitted.

Confidence: medium-high for addressing, comm params, save, menu 0;
medium for control word (application note); low for 10.040 bits, M400.
Check on site: AI-485 fitted, terminal 11 enable wiring, integer scaling of
01.021 (write 3500 and read display), response time at 115200.
