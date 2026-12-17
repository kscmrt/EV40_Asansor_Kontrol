# LCSC / JLCPCB part selection – EV40 controller board (Pi Zero 2 W carrier)

Research date: 2026-12-13. Source of part data: JLCPCB parts-library search API (live stock and price, queried
2026-12-13) cross-checked with jlcsearch.tscircuit.com. Prices are JLCPCB assembly prices in USD; `unit_usd` is the
price tier around 10-30 pcs (≈ what a 5-board order pays). Stock changes daily: re-check before ordering.

Type legend: **Basic** = no feeder fee; **Preferred** = "preferred extended", no feeder fee on Economic PCBA;
**Extended** = $3.07 feeder/loading fee per unique part number per order (Economic PCBA).

Input BOM: `mevcut_bom.txt` (57 lines). All 57 lines have an LCSC match (see notes for weak spots).

---

## A. Current BOM → LCSC

| value | footprint | LCSC | MPN | manufacturer | type(Basic/Extended) | unit_usd | notes |
|---|---|---|---|---|---|---|---|
| Raspberry Pi 2x20 female header | PinSocket_2x20_P2.54mm | C132132 | DS1023-2*20SF11 | CONNFLY | Extended | 0.35 | THT, 8.5 mm height, gold; stock ~2.3k. Alt: C25503128 2541FV-2x20P-B (HanElectricity, $0.14, 2.4k), C5124634 BOOMELE ($0.33, 5k). Bottom-side placement: see section C |
| 2-pin pluggable terminal (24 VDC) – PCB header | 2EDG 5.08mm 2P | C3697 | WJ2EDGRC-5.08-02P-14-00A | Ningbo Kangnex | Extended | 0.05 | Right-angle, closed ends, 54k stock. Vertical variant: C8445 WJ2EDGVC-5.08-02P ($0.05). Check KiCad footprint = right-angle vs vertical |
| 2-pin pluggable terminal – plug | 2EDGK 5.08mm 2P | C71370 | WJ2EDGK-5.08-02P-14-00A | Ningbo Kangnex | Extended | 0.19 | Loose part, not assembled; buy on LCSC with the order (88k stock) |
| Fuse T 2 A (5x20 holder) | Fuseholder_5x20 | C3131 | BLX-A 5x20 fuse clip holder XC-7 | Xucheng Elec | Extended | 0.08 | THT clip pair type (2 clips counted as 1 part). Fuse cartridge itself not included: buy separately (e.g. 5x20 T2A glass) |
| SS54 (reverse polarity) | D_SMC | C5204950 | SS54 | TWGMC | Extended | 0.08 | 40 V 5 A SMC, 64k stock. Alt: C908690 SS54-SMC (GOODWORK). Only Basic SS54 (C22452) is SMA package, not SMC |
| SMBJ28A (SMBJ33A with LM2596HV) | D_SMB | C113997 | SMBJ28A | MDD | Extended | 0.06 | 600 W, Vbr 31.1 V. HV option: SMBJ33A C353366 ($0.04, 34k). Bidirectional preferred: SMBJ30CA C19077585 (Preferred, no fee) |
| 470 µF 50 V electrolytic | CP_Radial_D10 | C2916286 | ERJ1HM471G16C35T | AISHI | Extended | 0.12 | D10 x 16 mm, 105 °C, 209k stock, THT. Rubycon/Panasonic alt: C88733 50PX470MEFC10X20 ($0.24, L20 mm) |
| 1 µF 50 V X7R | C_1206 | C1848 | CL31B105KBHNNNE | Samsung | Basic | 0.05 | exact match |
| LM2596S-5.0 (or LM2596HVS-5.0) | TO-263-5 | C347421 | LM2596S-5.0(UMW) | UMW | Extended | 0.39 | 40 V max, 75k stock. HV (60 V): C347445 LM2596HVS-5.0(UMW) $0.82, 6.2k. Genuine TI: C10002 LM2596SX-5.0/NOPB (Preferred, $1.12) |
| 33 µH ≥3 A power inductor | L_12x12 | C2452956 | CDRH127/LDNP-330MC | Sumida | Extended | 0.50 | 12x12 mm, 3.9 A sat, 41 mΩ, shielded, 5.5k stock. 12.5x12.5 alt: C2638508 DR127-330-R (Eaton, 3.23 A) – needs 12.5 mm footprint |
| SS54 (freewheel) | D_SMC | C5204950 | SS54 | TWGMC | Extended | 0.08 | same part as D1 (one feeder fee only) |
| 220 µF 16 V low-ESR | CP_Radial_D8 | C165498 | NXA 25V 220M 8*11.5 | SamYoung | Extended | 0.13 | D8 x 11.5, 130 mΩ, 640 mA ripple, 25 V; 678 stock. Alt: C159828 Rubycon 16YXF220MEFC8X11.5 (250 mΩ, 2.9k stock, $0.10) |
| 10 µF 16 V X7R | C_1206 | C13585 | CL31A106KBHNNNE | Samsung | Basic | 0.06 | 50 V X5R (Basic). X5R at 5 V output is fine; true X7R would be Extended |
| 2.2 kΩ | R_0805 | C17520 | 0805W8F2201T5E | UNI-ROYAL | Basic | 0.003 | |
| Green LED (5 V present) | LED_0805 | C2297 | KT-0805G | Hubei KENTO | Basic | 0.016 | |
| 4.7 kΩ 0.5 W | R_2010 | C513572 | RC2010FK-074K7L | YAGEO | Extended | 0.06 | 750 mW, 200 V. Stock only ~2.9k (need 30 for 5 boards: OK). 2010 is rare at JLC; if stock vanishes use 2x 1206 or 2512 |
| 0 Ω jumper (230 V AC: 47 kΩ) | R_2010 | C144433 | AC2010JK-070RL | YAGEO | Extended | 0.025 | 4.5k stock. Alt C168598 Walsin WR20X000PTL (4k). 47 kΩ 2010 variant: almost no stock (C230912 19 pcs) – order AC variant later or hand-fit |
| Yellow LED (input present) | LED_0805 | C2296 | KT-0805Y | Hubei KENTO | Basic | 0.015 | |
| PC817 | DIP-4 / SOP-4 | C66405 | PC817X2CSP9F | Sharp | Extended | 0.09 | SMD gull-wing DIP-4 (2.54 pitch, "SMDIP-4_W9.53mm"), 80 V, CTR 50-600 %. Cheap clone: C3025164 PC817C GOODWORK $0.04 (35 V – OK on 3.3 V side). Note KiCad "SOP-4 1.27 mm" footprint does NOT fit PC817; for 2.54 mm SOP-4 use EL357N C42379244 |
| 1N4148 (reverse/AC) | SOD-123 | C81598 | 1N4148W | ST(Semtech) | Basic | 0.012 | 75 V 150 mA |
| 10 kΩ | R_0805 | C17414 | 0805W8F1002T5E | UNI-ROYAL | Basic | 0.003 | BOM says qty 7 but lists 6 refs (R_PD1..6): check |
| 4.7 µF 10 V | C_0805 | C1779 | CL21A475KAQNNNE | Samsung | Basic | 0.02 | 25 V X5R |
| 6-pin pluggable terminal (inputs) – PCB header | 2EDG 5.08mm 6P | C8435 | WJ2EDGRC-5.08-06P-14-00A | Ningbo Kangnex | Extended | 0.13 | right-angle closed, 8.7k stock. Vertical: C8449 WJ2EDGVC-5.08-06P |
| 6-pin pluggable terminal – plug | 2EDGK 5.08mm 6P | C71374 | WJ2EDGK-5.08-06P-14-00A | Ningbo Kangnex | Extended | 0.41 | loose part, 11.8k stock |
| 10 kΩ (relay off at boot) | R_0805 | C17414 | 0805W8F1002T5E | UNI-ROYAL | Basic | 0.003 | same as R_PD |
| SRD-05VDC-SL-C | Relay_SRD | C35449 | SRD-05VDC-SL-C | Songle | Extended | 0.44 | THT, 63k stock, 10 A 250 VAC SPDT |
| 1 kΩ | R_0805 | C17513 | 0805W8F1001T5E | UNI-ROYAL | Basic | 0.003 | BOM qty 9 vs 6 refs listed: check |
| Red LED (relay on) | LED_0805 | C84256 | NCD0805R1 | NationStar | Basic | 0.013 | |
| S10K275 varistor (DNP, AC load) | RV_Disc_D10 | C233183 | 10D431K | (generic, LCSC) | Extended | 0.08 | 275 VAC / 430 V = S10K275 equivalent, 7.5 mm pitch, 31k stock. Alt C2974810 RM10D431KD1IE100. DNP: leave out of BOM/CPL |
| 3-pin pluggable terminal (C/NO/NC) – PCB header | 2EDG 5.08mm 3P | C8377 | WJ2EDGRC-5.08-03P-14-00A | Ningbo Kangnex | Extended | 0.07 | right-angle closed, 43.8k stock. Vertical: C8412 WJ2EDGVC-5.08-03P. Same part for J11–J14 |
| 3-pin pluggable terminal – plug | 2EDGK 5.08mm 3P | C71371 | WJ2EDGK-5.08-03P-14-00A | Ningbo Kangnex | Extended | 0.28 | loose part, 62k stock (also for J11–J14) |
| ULN2003A | SOIC-16 / DIP-16 | C7512 | ULN2003ADR | Texas Instruments | Basic | 0.14 | SOIC-16 |
| 100 nF | C_0805 | C49678 | CC0805KRX7R9BB104 | YAGEO | Basic | 0.014 | 50 V X7R |
| 470 Ω | R_0805 | C17710 | 0805W8F4700T5E | UNI-ROYAL | Basic | 0.003 | |
| Green LED (OK) | LED_0805 | C2297 | KT-0805G | Hubei KENTO | Basic | 0.016 | |
| Red LED (ERROR) | LED_0805 | C84256 | NCD0805R1 | NationStar | Basic | 0.013 | |
| Wi-Fi jumper (2-pin 2.54) | PinHeader_1x02 | C2905434 | KH-2.54PH180-1X2P-L11.5 | Kinghelm | Extended | 0.02 | THT, 40k stock. Shunt/jumper cap not included |
| MAX3485 (or SP3485) | SOIC-8 | C8963 | SP3485EN-L/TR | MaxLinear | Basic | 0.17 | Basic! 10 Mbps 3.3 V half duplex, pin-compatible with MAX3485 |
| 74LVC1G04 | SOT-23-5 | C7827 | SN74LVC1G04DBVR | Texas Instruments | Extended | 0.06 | 86k stock. Cheaper: C434067 UMW clone $0.05 |
| 10 kΩ (TX idle high) | R_0805 | C17414 | 0805W8F1002T5E | UNI-ROYAL | Basic | 0.003 | |
| 680 Ω (bias A) | R_0805 | C17798 | 0805W8F6800T5E | UNI-ROYAL | Basic | 0.005 | |
| 680 Ω (bias B) | R_0805 | C17798 | 0805W8F6800T5E | UNI-ROYAL | Basic | 0.005 | |
| 120 Ω 0.5 W (termination) | R_1206 | C723395 | AC1206FR-7W120RL | YAGEO | Extended | 0.026 | 500 mW 1206, 14k stock. Basic 120 Ω 1206 C17909 is 250 mW only (enough for 120 Ω on RS-485: ~ 0.03 W) – use C17909 to save the fee |
| Termination jumper | PinHeader_1x02 | C2905434 | KH-2.54PH180-1X2P-L11.5 | Kinghelm | Extended | 0.02 | same as JP1 |
| SM712 | SOT-23 | C32677 | PSM712-LF-T7 | ProTek Devices | Basic | 0.33 | Basic. Cheaper Preferred: C7420375 SM712 (hongjiacheng, $0.07, no fee) |
| 3-pin terminal (RS-485 A/B/GND) | 2EDG 5.08mm 3P | C8377 | WJ2EDGRC-5.08-03P-14-00A | Ningbo Kangnex | Extended | 0.07 | + plug C71371 |
| PTC 50 mA (sensor loop supply) | Fuse_1206 | C2830235 | JK-nSMD005-60 | Jinrui | Extended | 0.027 | 50 mA hold / 150 mA trip, 60 V, 1.26M stock |
| 150 Ω 0.1 % 25 ppm | R_1206 | C870430 | RT1206BRD07150RL | YAGEO | Extended | 0.075 | thin film 0.1 % 25 ppm. Stock not confirmed in live query – alternates: C2984501 ARG06BTC1500 (Viking), C319867 AR06BTCV1500. Check stock at order time |
| SMAJ5.0A | D_SMA | C19077523 | SMAJ5.0A | hongjiacheng | Preferred | 0.04 | Preferred (no fee), 98k stock |
| 100 nF C0G/X7R | C_0805 | C49678 | CC0805KRX7R9BB104 | YAGEO | Basic | 0.014 | X7R |
| BAT54S | SOT-23 | C8592 | BAT54S KL4 | Changjiang (CJ) | Extended | 0.023 | 240k stock. No Basic BAT54S found |
| 3-pin terminal (+24 V / signal / GND) | 2EDG 5.08mm 3P | C8377 | WJ2EDGRC-5.08-03P-14-00A | Ningbo Kangnex | Extended | 0.07 | + plug C71371 |
| MCP3202 (or MCP3002) | SOIC-8 / DIP-8 | C56997 | MCP3202-CI/SN | Microchip | Extended | 1.49 | stock only ~430: enough for 5 boards. See part B for MCP3204/3208 |
| Ferrite bead 600 Ω | L_0805 | C1017 | GZ2012D601TF | Sunlord | Basic | 0.015 | 500 mA |
| 10 µF | C_0805 | C15850 | CL21A106KAYNNNE | Samsung | Basic | 0.022 | 25 V X5R |
| 3-pin terminal (3V3 / DATA / GND) | 2EDG 5.08mm 3P | C8377 | WJ2EDGRC-5.08-03P-14-00A | Ningbo Kangnex | Extended | 0.07 | + plug C71371 |
| 100 Ω | R_0805 | C17408 | 0805W8F1000T5E | UNI-ROYAL | Basic | 0.003 | |
| 4.7 kΩ (1-Wire pull-up) | R_0805 | C17673 | 0805W8F4701T5E | UNI-ROYAL | Basic | 0.002 | |
| DS3231SN | SOIC-16W | C722469 | DS3231SN# | Analog Devices/Maxim | Extended | 6.25 | Only ~160 in stock and expensive. Alt C9866 DS3231SN#T&R (stock unknown, ~$9). Consider DS3231MZ (SOIC-8) or RV-3028-C7 / PCF85063 if RTC accuracy allows |
| CR2032 holder | BatteryHolder_CR2032 | C70377 | CR2032-BS-6-1 | Q&J | Extended | 0.14 | THT, 108k stock (Keystone 3034-compatible footprint? check). SMD alt: C7498148 XDCR-2032-603 |

Notes for part A
- Unique Extended part numbers in this BOM (assembled, excluding loose plugs and DNP varistor): about 27. At
  $3.07 each that is ≈ $83 per Economic order – the largest single fee. Easy savings: use Basic 120 Ω C17909,
  Preferred SM712 C7420375 or Basic PSM712, Preferred SMBJ30CA C19077585 instead of SMBJ28A, cheaper PC817 clone.
- THT parts in this BOM (hand/wave soldered): J1, J2, J3, J4–J14 (13 terminal headers), K1–K6, F1, C1, C3, BT1, JP1,
  JP2 (RV DNP) = 28 parts per board, ≈ 125 solder joints per board.
- Plugs (2EDGK) are not assembled. Add them to an LCSC order (same shipment possible via "Parts for PCBA" or a
  separate LCSC cart).

---

## B. New universal drive interface – candidates

### B1. I2C 16-bit GPIO expander (3.3 V)
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C465732 | TCA9555PWR | TI | Extended | 0.52 | TSSOP-24 | 1.65–5.5 V, 400 kHz, INT, 8 addresses, 16.8k stock – **recommended** (cheapest genuine) |
| C47023 | MCP23017-E/SO | Microchip | Extended | 1.22 | SOIC-28W | 1.7 MHz, 2 INT pins, internal pull-ups, easy hand-rework, 3.9k stock |
| C130204 | TCA9535PWR | TI | Extended | 0.96 | TSSOP-24 | same as 9555 without internal pull-ups |
| C128392 | PCA9555PW,118 | NXP | Extended | ~1.4 | TSSOP-24 | 60k stock |

### B2. Phototransistor optocoupler, CTR ≥ 50 %, VCEO ≥ 70 V
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C60900 | TLP291-4(GB-TP,E) | Toshiba | Extended | 0.48 | SOP-16 (4.4 mm, quad) | VCEO 80 V, CTR 100–600 % (GB), 2.5 kV, 59k stock – **recommended quad** |
| C42379244 | EL357N(C)(TA)-G | Everlight | Extended | 0.054 | SOP-4 2.54 mm | VCEO 80 V, CTR 200–400 %, 3.75 kV, 544k stock – **recommended single** |
| C55144 | TLP291(GB-TP,SE | Toshiba | Extended | 0.12 | SOP-4 1.27 mm | VCEO 80 V, CTR 100–400 % |
| – | LTV-847 / LTV-357T | Lite-On | – | – | – | **reject**: VCEO only 35 V. PC847 not stocked at JLC |

### B3. Isolated I2C
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C528661 | CA-IS3020S | Chipanalog | Extended | 0.62 | SOIC-8 | 5 kVrms(*), 150 kV/µs CMTI, bidirectional SDA+SCL, 13k stock – **recommended** |
| C179739 | ISO1540DR | TI | Extended | 0.65 | SOIC-8 | 2.5 kVrms, 1 MHz, 12k stock – genuine-TI choice |
| C189760 | ADUM1251ARZ-RL7 | ADI | Extended | 5.25 | SOIC-8 | too expensive; ADUM1250 C579378 $4.3 |
| C399511 | NSI8100N | Novosense | Extended | 1.10 | SOIC-8 | 0 stock at time of check |
(*) narrow SOIC-8 – check datasheet for the creepage you need on a 24 V system; it's more than enough.

### B4. 12-bit I2C DAC
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C144198 | MCP4725A0T-E/CH | Microchip | Extended | 0.74 | SOT-23-6 | 1 ch, VDD reference, EEPROM, 23.7k stock – **recommended single** |
| C108207 | MCP4728-E/UN | Microchip | Extended | 1.85 | MSOP-10 | 4 ch, internal 2.048 V ref, EEPROM, 4.2k stock – **recommended if ≥2 outputs** |
| C118112 | DAC7571IDBVR | TI | Extended | 3.36 | SOT-23-6 | 1 ch, pricier |
Note: only A0 address variant of MCP4725 is in good stock (A1–A3 low).

### B5. Op-amp for 0–10 V output from 12–15 V single supply
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C40904 | OPA2171AIDR | TI | Extended | 0.34 | SOIC-8 | dual, 2.7–36 V, RRO, input to V−, 3 MHz, 1.8 mV Vos, 32k stock – **recommended** |
| C27204 | TLV2372IDR | TI | Extended | 0.34 | SOIC-8 | dual, 2.7–16 V RRIO; OK on 12 V, marginal on 15 V (no headroom for transients) |
| C2764356 | LM2904A-SR | 3PEAK | Extended | 0.10 | SOIC-8 | dual, 3–36 V, RRO per LCSC description; budget option, verify datasheet |
| C18229 | LM2904DR2G | onsemi | Preferred | 0.06 | SOIC-8 | NOT rail-to-rail: Voh ≈ V+ −1.5 V → 10 V needs ≥ 12 V supply; low end ok to ~20 mV with pull-down. Free (Preferred) |
| C882649 | TLV9152IDR | TI | Extended | 1.18 | SOIC-8 | 16 V RRIO, precision; same 16 V limit as TLV2372 |

### B6. Isolated DC-DC modules (SIP-4, THT)
Genuine Mornsun parts are not in the JLC library; listed parts are pin-compatible B-series clones.
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C5369469 | B2412S-1WR3 | YLPTEC | Extended | 0.97 | SIP-4 11.6x6 | 24→12 V 1 W 84 mA, 1.5 kV, 4.4k stock – **recommended 12 V 1 W** |
| C7500911 | B2412S-1WR3 | EVISUN | Extended | 0.90 | SIP-4 | 729 stock |
| C5369470 | B2415S-1WR3 | YLPTEC | Extended | 1.28 | SIP-4 | 24→15 V 1 W 67 mA, 987 stock |
| C7500912 | B2415S-1WR3 | EVISUN | Extended | 0.98 | SIP-4 | 300 stock |
| C2992384 | B2412S-2WR3 | YLPTEC | Extended | 1.74 | SIP-4 19.5x7 | 24→12 V 2 W 166 mA, 1.2k stock – **recommended 2 W** |
| C20622646 | B2412S-2WR3L | HENIPER | Extended | 1.37 | SIP 19.6x7 | 2 W, 330 stock |
| C5369486 | B2415S-2WR3 | YLPTEC | Extended | 1.78 | SIP-4 19.5x7 | 24→15 V 2 W |
| C7465178 | B0505S-1WR3 | EVISUN | Extended | 0.65 | SIP-4 11.7x6 | 5→5 V 1 W unregulated, 51k stock – **recommended** |
| C5183119 | B0505S-1WR3 | HI-LINK | Extended | 0.69 | SIP-4 | 47k stock |
All are unregulated: at light load the output rises 10–20 %; add min. load or LDO if critical.

### B7. Isolated RS-485 (3.3 V, half duplex, ≥ 500 kbps)
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C970942 | CA-IS3082WX | Chipanalog | Extended | 0.79 | SOIC-16W | 500 kbps, 5 kVrms, 2.375–5.5 V logic, bus 3–5.5 V (feed from B0505S), 11.8k stock |
| C2671333 | ISO1500DBQR | TI | Extended | 0.95 | SSOP-16 | 1 Mbps, 3 kVrms basic, bus side 3–5.5 V, 19k stock |
| C21710 | ISO3082DWR | TI | Extended | 0.54 | SOIC-16W | **only 200 kbps – reject** (ISO3088 is the fast one) |
| C386280 | ADM2483BRWZ | ADI | Extended | 4.67 | SOIC-16W | 500 kbps, expensive, 466 stock |
| C5121950 | CA-IS2092W | Chipanalog | Extended | 2.12 | SOIC-16W | **integrated isolated power**, 500 kbps, 3.3/5 V, 7.8k stock – **recommended** |
| C12081 | ADM2587EBRWZ-REEL7 | ADI | Extended | 6.59 | SOIC-20W | integrated power, 500 kbps, 10.8k stock |
| C5216547 | ISOW1412BDFMR | TI | Extended | 5.86 | DFM-20 | integrated power, 0 stock |

Cost comparison per board (5-board order, Economic PCBA):
- Discrete: CA-IS3082WX $0.79 + B0505S-1WR3 $0.65 + ~3 caps ≈ $1.50/board, plus 2 extended fees ($6.14 per
  order) and 4 THT joints. → 5 boards ≈ $13.6.
- Integrated: CA-IS2092W $2.12/board + 1 extended fee ($3.07). → 5 boards ≈ $13.7.
- Same money at 5 pcs; integrated wins on board area, no THT, simpler layout. At ≥ 50 pcs discrete is ~30 % cheaper.
  Note: B0505S is unregulated (5 V ±10 %+), CA-IS3082W bus side tolerates 3–5.5 V – check light-load overshoot.

### B8. SPI ADC upgrade of MCP3202 (same protocol family)
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C16939 | MCP3208-CI/SL | Microchip | Extended | 2.84 | SOIC-16 | 8 ch 12-bit, 100 ksps, 2.7–5.5 V, 1.2k stock – **recommended** |
| C2669887 | MCP3204T-CI/SL | Microchip | Extended | 2.45 | SOIC-14 | 4 ch, 2.6k stock |
| C32816 | MCP3204-CI/SL | Microchip | Extended | 2.78 | SOIC-14 | 494 stock |
MCP3204/3208 use a 5-bit command (start, SGL/DIFF, D2..D0) vs MCP3202's 4-bit: small driver change only.

### B9. Protection
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C113965 | SMAJ30A | MDD | Extended | 0.04 | SMA | 400 W, Vrwm 30 V uni, Vc 48.4 V – per 24 V I/O line |
| C113998 | SMBJ30A | MDD | Extended | 0.05 | SMB | 600 W uni, 131k stock – 24 V supply input |
| C19077585 | SMBJ30CA | hongjiacheng | Preferred | 0.05 | SMB | bidirectional, no feeder fee – good default for 24 V lines |
| C85104 | SMAJ30CA | (LCSC) | Extended | 0.05 | SMA | bidirectional 400 W |
| C7420375 | SM712 | hongjiacheng | Preferred | 0.07 | SOT-23 | RS-485 asymmetric −7/+12 V, no fee, 672k stock – **recommended** |
| C32677 | PSM712-LF-T7 | ProTek | Basic | 0.33 | SOT-23 | Basic, genuine |
| C284094 | PESD1CAN | (LCSC) | Extended | 0.04 | SOT-23 | 24 V bidirectional dual ESD – good for 24 V digital lines, 0–10 V analog lines |

### B10. Coordinator additions
**PhotoMOS / SSR (dry-contact drive command outputs, SOP-4, 60 V, AC/DC)**
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C7435107 | GAQY212GS | SUPSiC | Extended | 0.46 | SOP-4 | 60 V, 800 mA, 0.24 Ω, AC/DC, 2.5 kV, 94k stock – **recommended budget** (AQY212GS clone; check IFT in datasheet) |
| C415471 | AQY212GSX | Panasonic | Extended | 1.21 | SOP-4 2.54 | 60 V 1 A 0.34 Ω AC/DC, IFT max 3 mA, 10k stock – **recommended genuine** |
| C250827 | AQY282SX | Panasonic | Extended | 0.66 | SOP-4 2.54 | 60 V 500 mA 0.85 Ω AC/DC, 30k stock – cheapest genuine |
| C2152276 | TLP172AM(TPL,E | Toshiba | Extended | 0.60 | SOP-4 2.54 | 60 V 500 mA 1 Ω, 3.75 kV, 110 °C, 22k stock |
| C81521 | CPC1017NTR | IXYS/Littelfuse | Extended | 1.35 | SOP-4 2.54 | 60 V 100 mA 16 Ω, IF 1 mA max trigger – most sensitive LED |
| C141522 | TLP175A(TPL,E | Toshiba | Extended | 0.81 | SMD-4 | 60 V 100 mA 25 Ω, 18k stock |
| C1525233 | G3VM-61A1 | Omron | Extended | 3.93 | DIP-4 | 30 stock – not recommended |
Size the LED resistor for ≥ 2× max IFT (e.g. 5 mA from 3.3 V via the expander/ULN).

**Voltage reference LM4040x50 (5.000 V shunt, SOT-23)**
| LCSC | MPN | mfr | type | unit_usd | key spec |
|---|---|---|---|---|---|
| C529567 | LM4040AIM3X-5.0/NOPB | TI | Extended | 0.81 | 0.1 %, 1.9k stock – **recommended** |
| C140239 | LM4040AIM3-5.0/NOPB | TI | Extended | 1.50 | 0.1 %, 2.6k stock |
| C460606 | LM4040B50FTA | Diodes | Extended | 0.90 | 0.2 %, −40…125 °C, 4k stock |
| C42370292 | LM4040BIM3-5.0/TR | HGSEMI | Extended | 0.40 | 0.2 % clone, 746 stock |

**16-bit I2C ADC**
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C37593 | ADS1115IDGSR | TI | Extended | 0.90 | VSSOP/MSOP-10 | 16-bit, 4 SE/2 diff, PGA, 860 SPS, 61.6k stock – **recommended** |
| C193969 | ADS1015IDGSR | TI | Extended | 1.36 | VSSOP-10 | 12-bit 3.3 ksps – more expensive than ADS1115 here |
| C20606814 | CM1103-SOPTA | CIMO | Extended | 1.39 | MSOP-10 | ADS1115 pin-compatible clone |

**5 V LDO from 12 V, ~150 mA**
| LCSC | MPN | mfr | type | unit_usd | package | key spec |
|---|---|---|---|---|---|---|
| C16106 | HT7550-1 | Holtek | Preferred | 0.13 | SOT-89-3 | Vin max 30 V (spec ≤ 24 V operating), 150 mA, 2.5 µA Iq – **recommended** (no fee). 12 V→5 V at 150 mA = 1.05 W: too hot for SOT-89; fine ≤ ~60 mA |
| C6187 | AMS1117-5.0 | AMS | Basic | 0.27 | SOT-223 | Vin max 15 V, 1 A, SOT-223 handles ~1 W – OK for 12 V (not for 15 V rails + spikes) |
| C489392 | LM78L05 | KEXIN | Extended | 0.05 | SOT-89 | 100 mA only, 20 V max |

**Isolated DC-DC 24 V → 12 V 2 W**: C2992384 B2412S-2WR3 (YLPTEC, $1.74, 1.2k stock) or C20622646 B2412S-2WR3L
(HENIPER, $1.37). See B6.

---

## C. JLCPCB assembly practicals

### C1. File formats (checked 2026-12)
- **BOM** (.csv/.xls/.xlsx): columns `Comment`, `Designator`, `Footprint`, `LCSC Part #` (header "LCSC" or
  "JLCPCB Part #" is also auto-mapped in the upload dialog). One line per unique part, designators comma-separated.
  DNP parts: remove from BOM (and CPL) or leave the LCSC field empty and mark "do not place" in the upload dialog.
- **CPL** (.csv recommended): columns `Designator`, `Mid X`, `Mid Y`, `Layer` (`Top`/`Bottom`), `Rotation`.
  Units mm; positive rotation = counter-clockwise.
- KiCad 7/8/9 "Fabrication → Component Placement" CSV gives `Ref,Val,Package,PosX,PosY,Rot,Side` – rename headers to
  `Designator,Comment,Footprint,Mid X,Mid Y,Rotation,Layer` and values `top/bottom` → `Top/Bottom`. Use
  "Use drill/place file origin" consistently with the Gerbers.
- Easiest: KiCad plugin **Bouni/kicad-jlcpcb-tools** (Plugin & Content Manager) or **bennymeg/Fabrication-Toolkit**.
  Both generate Gerbers + BOM + CPL in JLC format, read an `LCSC` symbol field, and apply a rotation-correction
  database. Put the LCSC number into a symbol field named `LCSC` now.
- **Rotation offsets**: KiCad footprints use IPC-7351 zero orientation (pin 1 top-left); JLC's library uses the
  tape orientation, so several packages come out wrong. Typical corrections seen with KiCad exports: SOT-23/SOT-23-5/
  SOT-89 (+180°), SOIC/SOP/TSSOP/SSOP (−90° / 270° for some parts), SOT-223 / TO-263 (+180°), SMA/SMB/SMC diodes and
  polarised parts (+180° for some MPNs), LEDs (+180° for some). Corrections are part-specific, not package-specific:
  always check JLC's online "parts placement" preview after upload, where each part can be rotated by 90° steps before
  payment. Optional "Confirm parts placement" service: $0.45 (JLC engineer checks and sends a photo for approval).
- Bottom-side parts: KiCad exports bottom X mirrored-view coordinates correctly; the JLC viewer shows bottom parts
  flipped – check the Pi header pin-1 position in the preview.

### C2. THT, double-sided, Economic vs Standard
- Economic PCBA: 2–50 pcs, 2/4/6 layers, 0.8–1.6 mm, board ≤ 470x500 mm (170x145 OK), **single-sided placement only
  (SMT + THT on the same side)**, setup $8.18, stencil $1.53, extended-part fee $3.07 per unique part.
- Standard PCBA: 2–80 000 pcs, single and double sided; setup $25.56 per side ($51.12 double), stencil $8.21 / $16.42,
  feeder loading $1.53 per unique part (basic and extended), handling fee ≥ $14.93, fixtures 2 × $8.21 for 1–29 pcs.
- THT: supported on both; soldered by wave/selective or by hand. Manual assembly $0.0164 per joint + $3.58
  hand-soldering labor per order. Unused THT holes are masked and remain open for later hand fitting.
- **Pi 2x20 header on the BOTTOM side**: THT on the opposite side from the SMT means "double-sided placement" in JLC's
  rules → quoter will normally force Standard PCBA (≈ +$80 for 5 boards). Not explicitly documented for Economic; try
  the quote with it marked `Bottom`. Cheaper options: (a) leave J1 out of the JLC BOM and hand-solder it (40 joints ×
  5 boards), or (b) put the header on top and mount the Pi upside-down/stacked from above.
- 2010/0.1 % resistors, DS3231, MCP3202 have low stock: JLC lets you pre-order ("pre-order parts / parts library")
  into your private library before ordering PCBA.

### C3. Cost estimate – 5 boards, 170x145 mm, ~140 parts (~115 SMT, ~25–28 THT)
| item | Economic (all on top, J1 hand-fit or top) | Standard (J1 on bottom) |
|---|---|---|
| PCB 2-layer FR4 1.6 mm, 1 oz, HASL, green, 5 pcs | ≈ $15–20 | same |
| extra for 2 oz copper (outer) | ≈ +$20–35 (estimate; 2 oz also needs ≥ 8 mil track/space and adds ~2 days) | same |
| setup + stencil | $8.18 + $1.53 | $51.12 + $16.42 (double) |
| SMT joints (~420/board × 5 × $0.0016) | ≈ $3.4 | ≈ $3.4 |
| THT manual joints (~125/board × 5 × $0.0164) + labor | ≈ $10.3 + $3.58 | ≈ $10.3 + $3.58 |
| extended-part fees (~27 × $3.07) / feeder loading (~40 × $1.53) | ≈ $83 (≈ $60 after the Basic/Preferred swaps above) | ≈ $61 |
| handling, fixtures (Standard only) | – | ≈ $15 + $16.4 |
| components for 5 boards (+ attrition, min-buy) | ≈ $90–100 (DS3231 ≈ $31, relays $13, MCP3202 $7.5, terminal headers $6, rest) | same |
| loose plugs 2EDGK (5 × [1×2P + 2×6P + 10×3P]) | ≈ $19 (LCSC) | same |
| **subtotal (ex. shipping/VAT)** | **≈ $230–250** (≈ $47/board) with 1 oz | **≈ $320–340** |
| DHL/FedEx to Turkey | ≈ $20–40 + import VAT/customs | same |

2 oz copper: worth it only if the 24 V / relay-contact traces cannot be made wide enough on 1 oz; 1 oz with
2–3 mm traces carries the relay currents. PCBWay comparison: similar PCB price, PCBA quoted per order (typically
$30–88 assembly fee + parts at cost); usually more expensive than JLC Economic for 5 pcs but handles THT/double-side
without a tier jump.

---

## Sources
- JLCPCB parts library API (jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList),
  queried 2026-12-13; jlcsearch.tscircuit.com
- [JLCPCB PCB assembly price (updated 2026-10-22)](https://jlcpcb.com/help/article/pcb-assembly-price)
- [JLCPCB PCB assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)
- [JLCPCB BOM for PCB assembly](https://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly)
- [JLCPCB Pick & place file for PCB assembly](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly)
- [JLCPCB PCB Assembly FAQs](https://jlcpcb.com/help/article/PCB-Assembly-FAQs)
- [JLCPCB copper weight](https://jlcpcb.com/help/article/jlcpcb-copper-weight)
- [Raspberry Pi magazine – KiCad + PCB assembly service](https://magazine.raspberrypi.com/articles/kicad-using-a-pcb-assembly-service)

## Ek B: 2026-12 doğrulaması (jlcpcb.com/partdetail sayfalarında MPN ile birlikte görüldü)

Stok sipariş anında kontrol edilmeli. Basic olanlar: C17379, C17557, C4410, C13585.

| Parça | LCSC | MPN | Sınıf | Not |
|---|---|---|---|---|
| LTV-814S (AC opto, SMD) | C125118 | LTV-814S-TA1 | Ext | CTR 20–300 % |
| PC817 SMD | C66405 | PC817X2CSP9F | Ext | SMD doğrulandı (Basic değil) |
| AQY212GS | C719745 | AQY212GS (Panasonic) | Ext | eş C415471 AQY212GSX; klon C7435107 GAQY212GS (akım değeri tutarsız) |
| 22 µF 16 V tantal B | C8020 | TAJB226K016RNJ | Ext | ESR 2,3 Ω |
| SMAJ12A | C113957 | SMAJ12A (MDD) | Ext | |
| SMAJ33CA | C115251 | SMAJ33CA (MDD) | Ext | |
| PTC 200 mA 1206 | C69680 | nSMD020-30V | Ext | 30 V |
| Mavi LED 0805 | C84259 | NCD0805B2 | Ext | |
| 1,2 kΩ 0805 | C17379 | 0805W8F1201T5E | Basic | |
| 220 Ω 0805 | C17557 | 0805W8F2200T5E | Basic | |
| 100 k / 47 k / 10 k 0,1 % 0805 | C478884 / C865515 (YAGEO RT0805BRD0747KL; eski C479101 stokta yok) / C478887 | PTFR0805B… (RESI) | Ext | 25 ppm |
| 499 Ω 0,1 % 1206 | C351462 | PTFR1206B499RP9 | Ext | |
| 2,2 kΩ 2010 | C877306 | RC2010FK-072K2L | Ext | 750 mW |
| 1 kΩ 1206 | C4410 | 1206W4F1001T5E | Basic | |
| 1 µF 0805 50 V | C28323 | CL21B105KBFNNNE | ? | |
| 4,7 µF 1206 50 V | C51205 | CL31B475KBHNNNE | Ext | |
| 10 µF 1206 | C13585 | CL31A106KBHNNNE | Basic | 50 V X5R |
| 5P / 8P klemens | C8457 / C27587 | WJ2EDGRC-5.08-05P/08P | Ext | fiş C71373 / C71376 |
| 2×2 pin başlık | C66690 | 2.54-2*2P | Ext | |
| CR2032 yuvası | C238099 | Keystone 3002TR | Ext | **Düzeltme:** kartın footprint'i Keystone 3002 (SMD). Yukarıdaki C70377 bu footprint'e uymaz |

AQY212GS kılıfı (Panasonic ASCTB133E): gövde 4,4 × 4,3 mm, bacak uçtan uca
6,8 mm, adım 2,54 mm. KiCad `SOP-4_3.8x4.1mm_P2.54mm` (ped merkezi ±2,75,
1,45 × 0,55 mm) bacak ayaklarını kapsar. Önceki `SOP-4_4.4x2.6mm_P1.27mm`
yanlıştı ve düzeltildi.
