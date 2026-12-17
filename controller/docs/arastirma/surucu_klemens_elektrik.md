# Frequency inverter control terminals: electrical specs for a universal hydraulic-lift controller

Date: 2026-12-13. Scope: terminal-mode interface (RUN/FWD, 2-3 speed bits, reset/enable, 0-10 V reference out; FAULT, RUN/READY, analog monitor in) plus RS-485.

## How to read this document (verification status)

Many manufacturer PDFs are over 10 MB or sit behind bot protection, so not every value could be re-read in this session. Every value carries a tag:

- **[V]**: read in this session from the text of the cited primary manufacturer document.
- **[S]**: seen in search-result excerpts of the cited manufacturer document (or a mirror of it). Page not opened in full.
- **[R]**: from the cited manufacturer manual from memory. It was **not re-read** in this session. **Check it against the manual before you freeze the hardware.**

The design conclusions at the end only depend on [V]/[S] values or on worst-case bounds that cover the [R] values with margin.

---

## 1. Yaskawa GA700 (and LA700, which uses the same control board)

Sources:
- GA700 Technical Manual SIEP C710617 05 (Control Circuit Wiring, section 2.14). Manual hub: https://www.yaskawa.eu.com (downloads d5214 = technical manual, >10 MB, not fully read).
- LA700 Quick Setup Procedure TOEP YEU LA70 01A: https://www.yaskawa.eu.com/_downloads/download_d20508 [V]. Same terminal set as GA700.
- GA700 Standards Compliance, TOEP C710617 18B: https://www.yaskawa.eu.com/_downloads/download_d5215 [V] (control circuit is SELV/PELV, separated by reinforced insulation).

| Item | Value |
|---|---|
| Digital inputs | S1-S8 (MFDI), common SC. Photocoupler, 24 V, about 6 mA [S] (GA500 uses the same circuit: 24 V, 6 mA, 4.7 kΩ [V], see section 2). |
| Sink/source | Jumper on the terminal board: SC-SP = sink (internal +24 V), SC-SN = source [S, technical manual]. External 24 V supply is possible. Do not short SP-SN. |
| Internal 24 V | SP (+24 V) / SN (0 V). Max 150 mA on GA500 [V]. GA700 has the same value [R]. |
| ON threshold | Not stated in the excerpts. Photocoupler with about 4.7 kΩ, so it turns ON well below 15 V [R]. |
| Analog voltage input | A1, A2, A3. Range 0-10 V or -10..+10 V, **input impedance 20 kΩ** [V]. A2/A3 can also be set to 4-20 mA (250 Ω) [V]. Resolution about 12 bit + sign [R]. Common: **AC** (0 V). |
| Reference supply | +V = +10.5 V, 20 mA max. -V = -10.5 V, 20 mA max [V]. |
| Analog outputs | FM, AM to AC. Range 0-10 V or -10..+10 V (selected by switch), or 4-20 mA [V]/[R]. Any monitor U1-xx can be assigned: output frequency, current, and so on. |
| Fault relay | MA (NO) / MB (NC) / MC (common). 250 Vac or 30 Vdc, 10 mA to 1 A. **Minimum load 5 V, 10 mA** [V]. |
| Programmable relays | M1-M2, M3-M4, M5-M6: same rating as the fault relay, minimum 5 V, 10 mA [V]. |
| Photocoupler outputs | P1-C1, P2-C2: **48 Vdc, 2-50 mA** [V]. Polarity-sensitive transistor. |
| STO | H1, H2 to HC (Safe Disable, 2 channels). **Factory jumpers H1-HC and H2-HC** must stay fitted for the drive to run. Remove them only when the inputs are wired to a safety circuit [S]. An EDM status output can be assigned to an MFDO (H2-xx = 21) [S]. |
| RS-485 | D+, D-, with **AC as the reference/shield**. MEMOBUS/Modbus, up to 115.2 kbps [V]. The reference is the drive's analog 0 V (AC), so the port is **not isolated from the drive I/O**. Termination: DIP switch S2 on the terminal board [R]. |
| External 24 V | PS / AC: 21.6-26.4 Vdc, 700 mA [V]. |

## 2. Yaskawa GA500

Source: GA500 Quick Setup Procedure (YEU-TOEP C710617 68 series, file d11197): https://www.yaskawa.eu.com/_downloads/download_d11197 [V]. GA500 Technical Manual SIEP C710617 60 [R].

| Item | Value |
|---|---|
| Digital inputs | S1-S7, common SC. Photocoupler, **24 V, 6 mA, internal impedance 4.7 kΩ** [V]. |
| Sink/source | DIP switch S3 (SINK/SOURCE) or SC-SP / SC-SN jumpering, depending on the terminal board [R]. Internal supply SP = +24 V, SN = 0 V, **150 mA max** [V]. |
| Pulse input | RP: 3.5-13.2 V high, 3 kΩ [V]. |
| Analog input | A1: 0-10 V, **20 kΩ**. A2: 0-10 V (20 kΩ) or 4-20 / 0-20 mA (250 Ω) [V]. Common **AC**. |
| Reference supply | +V: 10.5 V, **20 mA max** [V]. |
| Analog output | AM to AC: 0-10 V [V]. Can be assigned to any monitor. |
| Relay | MA/MB/MC: 250 Vac or 30 Vdc, 10 mA to 1 A, **minimum load 5 V / 10 mA** [V]. |
| Photocoupler outputs | P1-C1, P2-C2: **48 Vdc, 2-50 mA** [V]. MP pulse output, 32 kHz [V]. |
| STO | H1, H2, HC with factory jumpers (the GA500 layout labels SN/SC/SP and H1/H2/HC next to each other) [V]/[R]. |
| RS-485 | D+, D-, AC (shield/0 V). 115.2 kbps max [V]. Termination switch on board [R]. Not isolated: the reference is AC. |
| External 24 V | PS/AC: 21.6-26.4 V, 700 mA [V]. |

## 3. ABB ACS580 (standard control unit CCU-23/24)

Sources: ACS580-01 Hardware Manual 3AXD50000044794, section "Control unit connection data": https://library.e.abb.com/public/16c1a57244ef499b8e9a1895982771ac/ACS580_01drivesHW_revC_screen_A5.pdf (HTTP 403 for automated fetch: excerpts only). ACS580-01 Quick Installation Guide: https://library.e.abb.com/public/b91f151b4d2c4f57a8c467bf68e3f568/EN_ACS580-01_QISG_A_B5.pdf.

| Item | Value |
|---|---|
| Terminal numbering [R] | 1 SCR, 2 AI1, 3 AGND, 4 +10V, 5 AI2, 6 AGND, 7 AO1, 8 AO2, 9 AGND, 10 +24V, 11 DGND, 12 DCOM, 13-18 DI1-DI6, 19-21 RO1 (NC/COM/NO), 22-24 RO2, 25-27 RO3, 29 B+, 30 A-, 31 DGND (BGND), 34-38 STO (OUT1, OUT2, SGND, IN1, IN2). |
| Digital inputs | DI1-DI6 (13-18). **12/24 Vdc logic, Rin = 3 kΩ** [S]. Thresholds are about "0" < 4 V, "1" > 8 V [R]. Max 30 V [R]. |
| Sink/source | PNP by default with internal supply: jumper DCOM-DGND, DIs switched from +24V. NPN: DCOM to +24V, DIs pulled to DGND [R]. |
| Internal 24 V | +24V (10), DGND (11). **Max 250 mA total** [R]. |
| Analog inputs | AI1, AI2. Voltage 0(2)-10 V with **Rin > 200 kΩ**, or current 0(4)-20 mA with Rin 100 Ω [S]. Resolution 11 bit + sign [R]. Common AGND. |
| Reference supply | +10V (4): **max 10 mA** [R]. |
| Analog outputs | AO1: 0-10 V (load > 2 kΩ... 10 kΩ) or 0-20 mA [R]. AO2: 0-20 mA, load < 500 Ω [R]. Assignable to any actual signal (output frequency, current, and so on). |
| Relay outputs | RO1/RO2/RO3: Form C, **250 Vac / 30 Vdc, 2 A** [R]. Default RO3 = Fault(-1) (inverted fault), RO2 = Running, RO1 = Ready [R]. |
| STO | IN1, IN2 must be energised from OUT1 (+24 V). **Factory jumpers OUT1-IN1-IN2** [R]. With no jumper, the drive will not start. |
| RS-485 | Embedded fieldbus EFB: B+ (29), A- (30), BGND (31), shield (32). **Switches S4 TERM and S5 BIAS** [S]. ABB rule: bias on at only one node per link [S]. Isolation: the ABB manual describes EFB as galvanically isolated from the control unit [R]. Check this. |

## 4. Siemens SINAMICS G120C

Source: SINAMICS G120C Operating Instructions, edition 09/2017, A5E34263257B AD (FW 4.7 SP9), "Technical data of inputs and outputs" and "Interfaces": https://cache.industry.siemens.com/dl/files/317/109751317/att_931919/v1/G120C_op_instr_0917_en-US.pdf (over 10 MB, not read in full). Values [R] unless marked.

| Item | Value |
|---|---|
| Digital inputs | DI0 (5), DI1 (6), DI2 (7), DI3 (8), DI4 (16), DI5 (17). Low < 5 V, high > 11 V, **max 30 V**, about 5.5 mA at 24 V [R]. Opto-isolated. |
| Sink/source | By wiring: PNP = DI COM (69, also 34) to GND (28). NPN = DI COM to +24 V (9) [R]. |
| Internal supply | +24 V OUT (9) to GND (28). Max 200 mA [R]. |
| Analog input | AI0, terminals 3 (+) / 4 (-), **differential**. -10..+10 V or 0/4-20 mA (DIP switch). Voltage-mode Ri about 100 kΩ, 12-13 bit [R]. |
| Reference supply | +10 V OUT (1) to GND (2). Max 10 mA [R]. |
| Analog output | AO0 (12/13): 0-10 V (load ≥ 0.5 kΩ) or 0/4-20 mA (≤ 500 Ω) [R]. Any r-parameter can be assigned (r0021 speed, r0027 current, and so on). |
| Relay | DO0: 18 NC / 19 NO / 20 COM. 30 Vdc, 0.5 A, resistive [R]. Default = fault. |
| Transistor out | DO1: 21 (+) / 22 (-). 30 Vdc, 0.5 A [R]. Default = alarm. |
| STO | Basic STO via F-DI0 = DI4 + DI5 (16/17) when enabled by parameter. **No jumper needed when STO is not enabled** [R]. |
| RS-485 (USS/MB variant) | Pluggable 4/5-pin fieldbus connector: 0 V, RS485P, RS485N, shield. Termination DIP switch next to it [R]. Isolation: not isolated from control 0 V [R]. |

## 5. Siemens SINAMICS V20

Sources: SINAMICS V20 Compact Operating Instructions A5E52951737A AB, 12/2024: https://cache.industry.siemens.com/dl/files/915/109977915/att_1309695/v1/V20_cmpct_op_instr_1224_en-US.pdf [V] for macros and logic selection. Full Operating Instructions 05/2022 (A5E34559884): https://support.industry.siemens.com/cs/attachments/109811111/V20_op_instr_0522_en-US.pdf [R].

| Item | Value |
|---|---|
| Digital inputs | DI1-DI4, common DIC. PNP by default. **NPN by connecting DIC to 24 V** [V, p. 12]. Low < 5 V, high > 11 V, max 30 V, opto-isolated, about 4-6 mA [R]. |
| Internal supply | 24 V OUT / 0 V. **Max 50 mA** [R]. |
| Analog input | AI1: 0-10 V, -10..+10 V, 0-20 mA. AI2: 0-10 V, 0-20 mA (P0756 [V]). Ri about 30 kΩ (voltage), 12 bit [R]. Common 0 V. |
| Reference supply | 10 V OUT: max 11 mA [R]. |
| Analog output | AO1: 0-20 mA (0-10 V with an external 500 Ω) [R]/[V p. 17 mentions 0-10 V via terminals 4/5]. |
| Outputs | DO1: transistor, 35 Vdc 50 mA. DO2: relay, 250 Vac 0.5 A / 30 Vdc 0.5 A, NO/NC [R]. Default DO2 = fault. |
| STO | None. |
| RS-485 | P+, N- on the I/O terminal block (USS/Modbus, macro Cn011) [V]. Not isolated. Termination: external 120 Ω, plus bias resistors needed at the bus end [R]. |

## 6. Schneider Altivar ATV320

Sources: ATV320U30N4C product datasheet: https://iportal.se.com/Contents/docs/SQD-ATV320U30N4C_DATASHEET.PDF [S]. ATV320 Installation Manual NVE41289 and Programming Manual NVE41295 [R]. SE FAQ000280941 (DI impedance measured) [S].

| Item | Value |
|---|---|
| Digital inputs | DI1-DI6. 24 Vdc, max 30 V. Measured impedance **about 4 kΩ (DI1-DI4), 3.6 kΩ (DI5/DI6)** [S, FAQ]. That gives about 6-7 mA at 24 V. State 0 < 5 V, state 1 > 11 V (source) [R]. |
| Sink/source | 3-position switch **SW1**: Source (factory), Sink Int, Sink Ext [R]. Common COM (0 V). |
| Internal supply | +24: about 100 mA, short-circuit protected [R]. |
| Analog input | AI1: **0-10 V, 30 kΩ, 10 bit** [S]. AI2: ±10 V, 30 kΩ. AI3: 0-20 mA, 250 Ω [R]. Common COM. |
| Reference supply | +10: **10.5 V ±5 %, ≤ 10 mA**, short-circuit protected [S]. |
| Analog output | AQ1: 0-10 V (min 470 Ω) or 0-20 mA (max 800 Ω) [R]. Assignable to output frequency, current, and so on. |
| Relays | R1A (NO) / R1B (NC) / R1C: fault relay. 3 A 250 Vac / 4 A 30 Vdc resistive, **min 5 mA at 24 Vdc** [R]. R2A/R2C: NO, assignable. |
| Open collector | DQ+ / DQ-: 30 Vdc, 100 mA (or pulse) [R]. |
| STO | STO terminal, input impedance **1.5 kΩ** [S]. **Factory jumper STO to +24** must be fitted to run [R]. |
| RS-485 | Modbus/CANopen **RJ45**: pin 4 = D1 (B/+), pin 5 = D0 (A/-), pin 8 = 0 V (common), **pin 7 = +10 V supply (VP)** [R]. Not isolated. No termination inside: use an external RC/120 Ω terminator (VW3A8306RC) [R]. |

## 7. Schneider Altivar Process ATV630

Sources: ATV600 Installation Manual EAV64301, ATV600 Programming Manual EAV64318 [R].

| Item | Value |
|---|---|
| Digital inputs | DI1-DI6. 24 Vdc, about 3.5 kΩ, max 30 V, state 0 < 5 V, state 1 > 11 V [R]. DI5/DI6 also act as pulse/PTC inputs. |
| Sink/source | Switch SW1: Source / Sink Int / Sink Ext [R]. |
| Internal supply | +24 V (P24 / 24V), about 200 mA [R]. |
| Analog input | AI1/AI3: 0-10 V, 30 kΩ, or 0/4-20 mA, 250 Ω. AI2: ±10 V. 12 bit [R]. Common COM. |
| Reference supply | +10: 10.5 V, 10 mA [R]. |
| Analog output | AQ1/AQ2: 0-10 V (≥ 470 Ω) or 0-20 mA (≤ 500 Ω) [R]. |
| Relays | R1 (R1A/R1B/R1C) fault relay, 3 A 250 Vac / 3 A 30 Vdc. R2, R3 NO [R]. |
| STO | STOA, STOB, 24V, with **factory jumpers** [R]. |
| RS-485 | Modbus RJ45 (same pinout as ATV320: 4 = D1, 5 = D0, 8 = 0 V). Separate Modbus/HMI ports [R]. Not isolated [R]. |

## 8. Danfoss VLT FC 302 / FC 102 (same MCB control card family)

Source: VLT AutomationDrive FC 301/FC 302 Operating Guide, AQ267037727118en-000101 / 130R0300, 2021.01, section 8.6, pp. 72-75: https://assets.danfoss.com/documents/275726/AQ267037727118en-000101.pdf [V]. FC 102 (VLT HVAC Drive) uses the same control I/O spec. See its operating guide MG16xx, section "Control Input/Output" [R].

| Item | Value |
|---|---|
| Digital inputs | 18, 19, 27, 29, 32, 33. 0-24 V. **PNP: logic 0 < 5 V, logic 1 > 10 V. NPN: logic 0 > 19 V, logic 1 < 14 V. Max 28 V. Ri ≈ 4 kΩ** (so about 6 mA at 24 V) [V, p. 72]. Galvanically isolated from mains (PELV) [V]. |
| Sink/source | Parameter **5-00 Digital I/O Mode** (PNP/NPN). Common terminal 20 [R]. |
| Internal supply | 12, 13: 24 V (+1/-3 V), **max 200 mA**. It "has the same potential as the analog and digital inputs and outputs" [V, p. 74]. |
| Analog input | 53, 54 (switches S201/S202). Voltage -10..+10 V, **Ri ≈ 10 kΩ**, max ±20 V. Current 0/4-20 mA, Ri ≈ 200 Ω. **10 bit + sign** [V, p. 73]. Common 55. |
| Reference supply | 50: 10.5 V ±0.5 V, **max 15 mA** [V]. |
| Analog output | 42: **0/4-20 mA only**, max 500 Ω, 12 bit [V]. For 0-10 V, add a 500 Ω resistor at the receiver. Assignable via par. 6-50 (output frequency, current, and so on). Common 39. |
| Digital outputs | 27, 29 (programmable as output): 0-24 V, **40 mA** [V]. |
| Relays | Relay 01: 1-3 NC, 1-2 NO, 240 Vac 2 A, 60 Vdc 1 A. Relay 02 (FC 302): 4-6 NC, 4-5 NO. **Minimum load 24 Vdc 10 mA / 24 Vac 20 mA** [V, p. 75]. Reinforced isolation. |
| STO | Terminal **37**, fixed PNP. Logic 1 > 20 V, **about 50 mA rms at 24 V**, 400 nF [V]. **Factory jumper 12/13 to 37** must be fitted to run [R]. |
| RS-485 | 68 (P, TX+/RX+), 69 (N, TX-/RX-), 61 (common). "Galvanically isolated from the supply voltage (PELV)" [V]. That is isolation from mains, not from control I/O. Termination switch BUS TER (S801) [V]. |

## 9. Delta C2000 / C2000 Plus

Sources: C2000 Series User Manual (DELTA_IA-MDS_C2000_UM_EN), chapter "Control Terminals" [R]. C2000 wiring sheet: https://mep.ca/public/pdf/C2000%20WIRING.pdf [S]. Delta FAQ 2134 (I/O logic change): https://www.deltaww.com/en-us/FAQ/2134 [S].

| Item | Value |
|---|---|
| Digital inputs | FWD, REV, MI1-MI8, common DCM. Factory setting **NPN (SINK)** [S]. ON activation current about 6.5 mA (some editions list 16 mA for MI8 / high-speed) [R]. Max 30 V. Take ≤ 16 mA as the worst case. |
| Sink/source | **SINK/SOURCE switch** (SW) on the control board, plus jumper of +24V/COM [S]/[R]. |
| Internal supply | +24V / COM: 24 V ±5 %, about 200 mA [R]. |
| Analog input | AVI: 0-10 V, about 20 kΩ, 12 bit. ACI: 4-20 mA, 250 Ω. AUI: ±10 V [R]. Common ACM. |
| Reference supply | +10V and -10V: **20 mA** [S] (-10V/20mA confirmed, +10V [R]). |
| Analog output | AFM1: 0-10 V or ±10 V. AFM2: 0-10 V or 0/4-20 mA. 2 mA max in voltage mode [R]. Common ACM. |
| Relays | RA/RB/RC (fault, Form C): 250 Vac / **30 Vdc 5 A** resistive [S]. RA2/RC2 NO [R]. |
| Open collector | MO1, MO2, common MCM: 48 Vdc, 50 mA [R]. |
| STO | C2000 Plus only: S1, S2, SCM with factory jumper to +24 V [R]. The original C2000 has no STO. |
| RS-485 | Terminals SG+, SG-, SGND, and RJ45: **pin 4 SG-, pin 5 SG+, pins 3/6 SGND** [S]. Termination: DIP switch on control board [R]. Not isolated [R]. |

## 10. Fuji FRENIC-Ace (E2/E3)

Sources: FRENIC-Ace Instruction Manual INR-SI47-1733 (cited as page 4-4 reference in the Fuji quick reference) [R]. Fuji FRENIC-Ace Quick Reference Guide: https://zotsupply.com/content/PDFs/Fuji/FRENIC-Ace%20Quick%20Reference%20Guide.pdf (Fuji document hosted by distributor) [V]. OPC-DIO card manual INR-SI47-1793a (same input circuit class): https://www.fujielectric.fr/wp-content/uploads/2025/04/instruction-manual-product-motion-drives-digital-input-output-interface-FRENIC-ACE-E3-SI47-1793a-en.pdf [V].

| Item | Value |
|---|---|
| Digital inputs | FWD, REV, X1-X5, common CM (sink) / PLC (source). **ON level 22-27 V (source) or 0-2 V (sink). Operating current at ON 2.5-5 mA. Allowable leakage at OFF 0.5 mA** [V, quick ref + OPC-DIO]. Max 27 V [R]. |
| Sink/source | Slide switch **SW1** SINK/SOURCE [V, quick ref figure]. |
| Internal supply | PLC: 24 V (22-27 V), **max 100 mA** [V, quick ref: "24VDC max 100mA DC output power"]. |
| Analog input | 12: 0-+10 V (±10 V), about **22 kΩ** [R]. C1: 4(0)-20 mA, 250 Ω. V2: 0-10 V, 22 kΩ [V terminal list, R impedance]. Common **11**. Fuji states [11] is isolated from [CM]/[CMY] [R]. |
| Reference supply | 13: +10 V, max 10 mA [R]. |
| Analog output | FM1 / FM2: 0-10 V or 4(0)-20 mA, or FMP pulse [V]. Assignable (output frequency, current, and so on). |
| Relay | 30A/30B/30C (alarm, Form C): 250 Vac 0.3 A cosφ 0.3, 48 Vdc 0.5 A [R]. |
| Transistor outputs | Y1, Y2, common CMY: **max 27 V, 50 mA ON current, leakage 0.1 mA** [V]. Y1 default = inverter running [V]. |
| STO | **EN1, EN2 with PLC**. Factory jumper. "Remove the jumper ... when using the Enable input function" [V, note *14]. |
| RS-485 | DX+, DX-, SD (shield) terminals (port 2), plus RJ45 keypad port (port 1). Termination switch SW2 [V figure]/[R]. Isolation not stated [R]. |

## 11. Mitsubishi FR-E800 (standard model, and FR-E8TR/FR-E8TE7 terminal options)

Source: Mitsubishi New Product Release No. 23-6E, "FR-E800 Series ... FR-E8AXY and Control Terminal Options (FR-E8TR/FR-E8TE7)": https://www.mitsubishielectric.co.jp/fa/document/nproduct/inv/shin236e/shin236e.pdf [V]. FR-E800 Instruction Manual (Connection) IB-0600865ENG, section 2.6 [R]: https://eu-assets.contentstack.com/v3/assets/blt5412ff9af9aef77f/blt45e2f3922a086c8e/6172b59eb04cff6af9e6a2aa/6442e518-18ed-11eb-901c-b8ca3a62a094_ib0600865engc.pdf

| Item | Value |
|---|---|
| Digital inputs | STF, STR, RH, RM, RL, MRS, RES. **Input resistance 4.7 kΩ. Open-contact voltage 21-26 V. Short-circuit current 4-6 mA** [V]. Commons: SD (sink, negative) or PC (source, positive) [V]. |
| Sink/source | Sink/source jumper or switch on the terminal block (SINK/SOURCE marked) [V]. Factory = sink (Japan) or source (EU models) [R]. |
| Internal supply | PC-SD: 24 V, 100 mA [R]. |
| Analog input | Terminal 2: **0-5 V default** (Pr.73 sets 0-10 V). **Input resistance 10-11 kΩ, max 20 Vdc** [V]. Terminal 4: 4-20 mA (245 Ω) or V by switch [V]. Common **5**. |
| Reference supply | Terminal **10: 5 V ±0.5 V**, 10 mA [V]. Note: 5 V, not 10 V. |
| Analog output | AM: 0-10 V (standard model, option shows AM1 0-±10 V) [V]. FM pulse 1440 pulses/s on FR-E8TE7 [V]. |
| Relay | A/B/C: **230 Vac 0.3 A, 30 Vdc 0.3 A**. Basic isolation from internal circuit [V]. Fault: B-C open, A-C closed. |
| Open collector | RUN, FU to SE: **24 Vdc (27 V max), 0.1 A. 3.4 V drop when ON** [V]. |
| STO | S1, S2, PC (safety stop inputs, 4.7 kΩ) with factory jumpers. SO/SOC monitor output [S]/[R]. |
| RS-485 | Standard model: PU connector (RJ45): pin 1 SG, **pins 2/8 = 5 V supply (P5S)**, 3 RDA, 4 SDB, 5 SDA, 6 RDB, 7 SG [R]. FR-E8TR option: SDA/SDB/RDA/RDB terminals, 4-wire or 2-wire, **100 Ω terminating resistor switch**, Modbus RTU up to 115.2 kbps [V]. Isolation: not isolated [R]. |

## 12. INVT Goodrive20 (GD20) and Goodrive200A (GD200A)

Sources: Goodrive20 Series VFD Manual V2.1, section 3.2.5, pp. 19-21: https://www.invt.com/uploads/file1/20250902/GD20%20VFD%20Manual_V2.1.pdf [V]. Goodrive200A Series VFD Manual EN V2.9, section 4.3.5, pp. 32-33: https://www.invt.com/uploads/file1/20260415/GD200A-Manual_EN_V2.9.pdf [V].

| Item | GD20 | GD200A |
|---|---|---|
| Digital inputs | S1-S4 (+HDI). **3.3 kΩ, 12-30 V, bidirectional (NPN or PNP)**, 1 kHz [V] | S1-S8 (+HDI). **3.3 kΩ, 12-30 V, NPN and PNP** [V] |
| Input current at 24 V | about 7.3 mA (24 V / 3.3 kΩ) | same |
| Sink/source | **U-jumper**: +24V-PW = NPN internal (default). COM-PW = PNP internal [V] | same, plus COM-CME jumper [V] |
| Internal supply | +24V / COM: **200 mA** [V]. PW = external DI supply, 12-30 V [V] | 24V: 200 mA [V] |
| Analog input | AI2: 0-10 V / 0-20 mA. AI3: -10..+10 V. **20 kΩ (V), 500 Ω (I)**. 10/20 mV resolution [V] | AI2 0(2)-10 V / 0(4)-20 mA, AI3 ±10 V, **20 kΩ / 500 Ω**, 5 mV [V] |
| Reference supply | +10V: **50 mA**, pot ≥ 5 kΩ [V]. Common GND | +10V [V] |
| Analog output | AO1, AO2: 0-10 V or 0-20 mA (DIP), ±1 % [V] | AO1, AO2: 0(2)-10 V / 0(4)-20 mA [V] |
| Relays | RO1A/B/C, RO2A/B/C: **3 A/250 Vac, 1 A/30 Vdc** [V] | same [V] |
| Open collector | Y1: **50 mA / 30 V**, common COM [V] | Y1, HDO: 50 mA / 30 V, common CME [V] |
| STO | none [V: no STO in manual] | none [V] |
| RS-485 | **485+, 485-** on terminal block, Modbus. 120 Ω termination recommended at bus ends. Termination switch on ≥ 4 kW units (DIP "485" in Fig. 3-11) [V]. Not isolated, referenced to GND [R] | 485+, 485- [V] |

## 13. LS Electric LSLV S100

Source: LSLV S100 User Manual (10310000xxx), chapter 3 "Control terminal specifications" [R]. S100 Extension I/O Manual 1.10 (NPN/PNP wiring) [S].

| Item | Value |
|---|---|
| Digital inputs | P1-P7 (P5-P7 on standard I/O), common CM. 24 V, about 5 mA, max 26.4 V [R]. |
| Sink/source | **NPN/PNP switch** SW1 [R]/[S]. |
| Internal supply | 24: 24 V, **max 100 mA** [R]. |
| Analog input | V1: 0-10 V or -10..+10 V (switch), about 20 kΩ. I2: 0-20 mA, 249 Ω (or V by switch) [R]. Common CM. |
| Reference supply | **VR: +12 V (and -12 V on VR-), 100 mA** [R]. Note: 12 V, not 10 V. |
| Analog output | AO: 0-10 V or 0-20 mA (switch), 10 mA max [R]. |
| Relays | A1/B1/C1 (fault, Form C): **250 Vac 1 A / 30 Vdc 1 A**. A2/C2: NO [R]. |
| Open collector | Q1 / EG: 26 Vdc, 100 mA [R]. |
| STO | **SA, SB, SC** with factory jumper [R]. |
| RS-485 | S+, S-, SG terminals. **Termination switch** (120 Ω) [R]. Not isolated [R]. |

## 14. Inovance MD500 / MD290

Sources: MD500 User Guide 19010xxx, chapter "Control Circuit Terminals" [R]. MD500 manual, MD38IO2 section (same DI circuit, 2.4 kΩ, 9-30 V) [S]. MD500-PLUS Quick Installation and Commissioning Guide 19011581 A04, section 2.3: https://inovance.eu/fileadmin/downloads/Manuals/EN/MD500-PLUS/MD500-PLUS_Quick_Installation_and_Commissioning_Guide_EN_A04_19011581.PDF (over 10 MB, not read). MD290 uses the same control board family.

| Item | Value |
|---|---|
| Digital inputs | DI1-DI5 (DI5 also pulse up to 100 kHz). Opto-isolated, bipolar. **Input impedance 2.4 kΩ, 9-30 V** [S for the same circuit on MD38IO2, R for main board]. That gives about 10 mA at 24 V. Common COM / OP. |
| Sink/source | Jumper **OP to +24V** (NPN, default) or **OP to COM** (PNP) [R]. |
| Internal supply | +24V / COM: **200 mA** [R]. |
| Analog input | AI1: 0-10 V, **22 kΩ**. AI2: 0-10 V (22 kΩ) or 0/4-20 mA (500 Ω), jumper J9. 12 bit [R]. Common GND. |
| Reference supply | +10V / GND: **10 mA** [R]. |
| Analog output | AO1: 0-10 V or 0-20 mA (jumper J5) [R]. |
| Relay | T/A-T/B-T/C (fault): **250 Vac 3 A, 30 Vdc 1 A** [R]. |
| Open collector | DO1 / CME: 0-24 V, 0-50 mA. FM / CME: 0-100 kHz (CME-COM jumpered by default) [R]. |
| STO | Standard MD500: none. MD500-PLUS / some MD520: STO1, STO2, with jumpers [R]. |
| RS-485 | Not on the base board. Needs the **MD38TX1** card (485+, 485-, CGND, **isolated**, termination jumper). MD290 has 485+/485- on board [R]. |

---

## Summary matrix (for the board designer)

| Drive | DI current @24 V | DI sink+source | AI (V) min impedance | Ref. supply | Fault relay min load | STO jumper needed | RS-485 isolated in drive |
|---|---|---|---|---|---|---|---|
| GA700 / GA500 | 6 mA [V GA500] | yes (jumper/switch) | 20 kΩ [V] | 10.5 V 20 mA | **5 V 10 mA** [V] | yes (H1/H2-HC) | no (AC ref) |
| ACS580 | 8 mA (3 kΩ) [S] | yes (wiring) | > 200 kΩ [S] | 10 V 10 mA | ? [R] | yes (OUT1-IN1/IN2) | yes? [R] |
| G120C | ~5.5 mA [R] | yes (DI COM) | ~100 kΩ [R] | 10 V 10 mA | - | only if STO enabled | no [R] |
| V20 | ~5 mA [R] | yes (DIC) | ~30 kΩ [R] | 10 V 11 mA | - | no STO | no |
| ATV320 | 6-7 mA [S] | yes (SW1) | 30 kΩ [S] | 10.5 V 10 mA [S] | 5 mA 24 V [R] | yes | no |
| ATV630 | ~7 mA [R] | yes (SW1) | 30 kΩ [R] | 10.5 V 10 mA | - | yes | no |
| FC 302 / FC 102 | ~6 mA (4 kΩ) [V] | yes (par 5-00) | **10 kΩ** [V] | 10.5 V 15 mA [V] | **24 V 10 mA** [V] | yes (12-37), **37 draws 50 mA** [V] | from mains only [V] |
| C2000 | 6.5-16 mA [R] | yes (switch) | 20 kΩ [R] | 10 V 20 mA | - | C2000 Plus only | no |
| FRENIC-Ace | 2.5-5 mA [V] | yes (SW1) | 22 kΩ [R] | 10 V 10 mA | - | yes (EN1/EN2-PLC) | ? |
| FR-E800 | 4-6 mA [V] | yes (jumper) | **10 kΩ** [V], **0-5 V default** | **5 V** 10 mA [V] | - | yes (S1/S2-PC) | no |
| GD20 / GD200A | 7.3 mA (3.3 kΩ) [V] | yes (U-jumper) | 20 kΩ [V] | 10 V 50 mA [V] | - | no STO | no |
| S100 | ~5 mA [R] | yes (switch) | 20 kΩ [R] | **12 V** 100 mA | - | yes (SA/SB-SC) | no |
| MD500 / MD290 | ~10 mA (2.4 kΩ) [S/R] | yes (OP jumper) | 22 kΩ [R] | 10 V 10 mA | - | PLUS only | card MD38TX1 isolated [R] |

---

## Design implications

### 1. One floating opto transistor per command output (collector and emitter on terminals)

**Yes, this works for the normal DIs of every drive listed, in both sink and source mode.** The opto acts as a polarity-sensitive "dry contact":

- Sink/NPN wiring: collector to the drive DI terminal, emitter to the drive common (SC/DCM/SD/COM/CM, or the drive 0 V).
- Source/PNP wiring: collector to the drive +24 V (SP/+24V/PC/PLC/12-13), emitter to the DI.
- The drive's own supply powers the loop. Our board stays galvanically separate from the drive's 24 V.

Current and voltage needs (worst case over the list):
- **Load current: 2.5-10 mA at 24 V** for the normal DIs. 2.4 kΩ (Inovance) gives about 10 mA. 3.3 kΩ (INVT) gives 7.3 mA. Delta might reach 16 mA if the 16 mA figure applies. **Design for 20 mA guaranteed sink capability per channel.**
- **Voltage: ≤ 30 V** (G120C/V20/ATV max 30 V; FC 302 max 28 V; INVT PW 12-30 V). A 35 V part is the bare minimum. **Prefer an 80 V CEO part** for surge margin on long cabinet runs.
- **ON thresholds are easy to meet.** The strictest are Danfoss NPN "logic 1 < 14 V" and Fuji sink "ON 0-2 V". An opto at saturation (≤ 0.4 V) meets both.
- **OFF leakage:** Fuji allows 0.5 mA and Danfoss PNP needs < 5 V. Opto dark current (µA) is far below these limits.

The real pitfall is **CTR, not ratings**. A PC817 (CTR min 50 %, falling with age and temperature) needs IF ≥ 20-40 mA to sink 10-20 mA reliably. That is impractical from a 3.3 V GPIO.

Options:
- (a) A high-CTR grade: TLP291 GB (100-600 %), or PC817 C/D rank. Size IF ≈ 10 mA, and add a transistor driver from the Pi GPIO.
- (b) **Better: a PhotoMOS / SSR output**, for example TLP241A, AQY212, or G3VM-61. These are 60 V, ≥ 0.4 A, bidirectional, and polarity-free. Each behaves like a true dry contact, so the installer cannot wire it backwards. They are also fine for 24 Vac or "dry-contact only" inputs.

Recommendation: PhotoMOS with on-board reverse/overvoltage protection (TVS 36-40 V across the output). Fit a status LED on the input side, not in series with the output.

Where a plain opto/PhotoMOS **is not appropriate**:
- **STO / Safe Disable / Enable inputs** (H1/H2, IN1/IN2, 37, STOA/B, EN1/EN2, S1/S2, SA/SB). They are safety inputs. Danfoss terminal 37 also draws about 50 mA rms at 24 V [V], which is above a PC817-class rating. Do not drive them from the Pi (see point 4).
- Pulse inputs (HDI, RP, X7). Not needed.
- No normal DI in the list requires a mechanical dry contact.

### 2. 0-10 V analog reference from our board

**Electrically safe for all, with three caveats:**

- **Load.** Voltage-mode input impedance ranges from **10 kΩ (Danfoss, Mitsubishi)** to > 200 kΩ (ABB). At 10 V into 10 kΩ the load is 1 mA. "About 2 mA into 20 kΩ+" is the wrong assumption: design the output for **≥ 5 mA into ≥ 2 kΩ**, short-circuit protected, with ≤ 0.1 % drive impedance error. Fit a series 100 Ω plus TVS at the connector.
- **Range.** FR-E800 terminal 2 defaults to **0-5 V** (Pr.73 sets 0-10 V) and has only a 5 V pot supply. Scale in software or document the parameter. Max input voltage is 20 V (FR-E800) and ±20 V (Danfoss), so a 0-10 V output is safe.
- **Ground reference.** On every listed drive the AI common (AC, AGND, 55, ACM, 11, 5, GND, COM, CM) is the **control-board 0 V**. It is shared with the RS-485 reference (Yaskawa D+/D- use AC [V]) and the drive's 24 V return (Danfoss: "same potential as the analog and digital inputs" [V]). It is often tied to PE through the shield clamp or an RC network. Only a few drives isolate AI from DI common (Fuji 11 vs CM [R]; G120C differential AI0 [R]). A single-ended 0-10 V output referenced to our board GND therefore creates a **ground loop through PE**, carrying VFD common-mode noise. A few hundred mV of offset or ripple means a speed error at low speed. Levelling at about 0.1-0.3 Hz is critical for a hydraulic lift.

**Recommendation:**
- **Galvanically isolate the analog output.** Use an isolated DC-DC converter plus an isolated DAC or isolation amplifier (for example AMC1311, ISO224, or an isolated SPI to DAC). Wire the isolated AO-common to the drive's AI common terminal only.
- Provide **both 0-10 V and 4-20 mA**, selected by jumper or software. A chip such as AD5422/AD5753/DAC8760 does both. Every listed drive accepts 0/4-20 mA: Yaskawa A2 250 Ω, ABB 100 Ω, Danfoss 200 Ω, FR-E800 terminal 4 245 Ω, INVT 500 Ω, Inovance 500 Ω.
- 4-20 mA gives noise immunity and **wire-break detection** (most drives have a "reference loss" function). Use 0-10 V for quick commissioning.
- **Analog read-back** (drive AO to our ADC) also needs an isolated or differential input. Danfoss AO 42 is **current only** (0/4-20 mA, ≤ 500 Ω) [V], so our input must accept 0-20 mA (switchable 250 Ω burden) as well as 0-10 V.

### 3. Drive FAULT / RUN outputs into our 24 V opto inputs

- **Contact wetting / minimum load.** Yaskawa relays specify a **minimum 5 V, 10 mA** [V]. Danfoss specifies a **minimum 24 Vdc, 10 mA** [V]. If our opto input draws only 2-5 mA, the relay is used below its rated minimum and may become unreliable over years. **Design the inputs for about 10-12 mA at 24 V**: for example 2.2 kΩ plus opto, or a current-limited input at 10 mA. Alternatively add a switchable wetting load.
- **Use fail-safe contacts.** Wire FAULT so that "healthy" = closed and fault or drive power-off = open. Use the NC contact of a "fault" relay, or set the relay function inverted: Yaskawa MB-MC, FR-E800 B-C, ABB RO3 "Fault(-1)", Fuji 30B-30C. A missing drive supply or a broken wire then reads as a fault.
- **Open-collector outputs** (Yaskawa P1-C1 48 V 2-50 mA; FR-E800 RUN-SE 0.1 A with **3.4 V drop** [V]; INVT Y1 50 mA/30 V; Fuji Y1 50 mA; MD500 DO1 50 mA) are polarity-sensitive and need the external supply in the loop. Our 24 V input must accept about 20 V across it when ON. **Bring both input terminals out floating**, or use bidirectional (AC-input) optos such as PC814, TLP290, or LTV-814, so the installer can wire sink or source. Add a reverse-polarity diode if unidirectional parts are used.
- Relay ratings are all ≥ 30 Vdc 0.3 A, so a 24 V supply is fine for every listed drive. Our input must not exceed 50 mA (Yaskawa P1/P2) or 0.1 A (FR-E800).

### 4. STO handling on our board

- **Every listed drive except INVT GD20/GD200A, Siemens V20, base MD500 and original C2000 has STO terminals that must be energised (factory jumper) for the drive to run.** Out of the box they are jumpered, so terminal-mode operation works without our board.
- **Our board must not drive STO from Pi GPIO or software.** STO is a safety function (SIL/PL rated). For a lift it belongs to the **safety chain** (EN 81-20 / EN 81-50 contactor or STO arrangements). A software-controlled opto is not a qualified safety channel. Danfoss terminal 37 also draws about 50 mA [V].
- **What the board should offer:**
  - (a) Clear documentation: STO jumpered, or fed from the safety-chain or contactor-monitored 24 V per the lift's certified circuit.
  - (b) **One spare 24 V input for STO feedback / EDM**: Yaskawa MFDO set to H2-xx = 21, FR-E800 SO/SOC, ABB STO diagnostics on RO. The controller can then detect "STO active" versus "drive fault" and block start attempts.
  - (c) If the lift design uses STO instead of a second motor contactor, that path must be hardwired and certified. Treat it as outside the Pi.
- For a hydraulic lift, the motor drives the pump. Up travel needs pump plus valve, and down travel is valve-controlled. Existing site notes say the down coils are fed directly, outside the card. STO, where used, only removes pump torque.

### 5. RS-485

- **Drive side:** most drives reference RS-485 to the **control-board 0 V**, which is often bonded to PE: Yaskawa D+/D- to AC [V], INVT 485+/- to GND, Delta SGND, ATV RJ45 pin 8 0 V, LS SG, FR-E800 SG. Danfoss isolates 68/69/61 from **mains** only [V]. ABB EFB and Inovance MD38TX1 are reported as isolated [R]. **You cannot rely on the drive to provide isolation.**
- **Our board: isolate the RS-485** with an isolated transceiver plus isolated supply (ISO3082/ISO1410, ADM2587E, or MAX14855). Isolate it on the same domain as the isolated AO, or separately. This removes the ground loop between the Pi 0 V / lift PE and the drive 0 V, and protects the Pi from VFD common-mode transients.
- **Wiring:** connect the isolated GND to the drive's RS-485 common as a **third wire**: Yaskawa AC, Danfoss 61, ABB BGND, Delta SGND (RJ45 pins 3/6), ATV pin 8, INVT GND, LS SG, FR-E800 SG. Use shielded twisted pair, with the shield at the drive/cabinet PE.
- **Termination:** 120 Ω at both ends. Fit a **jumper or switch-selectable 120 Ω** on our board (we are one end). Turn on the drive's own termination switch at the far end: Yaskawa S2, ABB S4 TERM, Danfoss BUS TER, Delta/LS/INVT DIP, FR-E8TR 100 Ω. ATV320 needs an external RJ45 terminator. V20 needs external resistors.
- **Bias / fail-safe:** use a transceiver with true fail-safe receivers, plus switchable bias (about 560 Ω-1 kΩ to the isolated 5 V and GND) on our board. ABB rule: bias on **only one node** [S]. Leave the drive's bias (ABB S5 BIAS) off when our board provides it.
- **RJ45 hazards:** ATV320/630 Modbus RJ45 **pin 7 carries +10 V**. Mitsubishi PU connector **pins 2/8 carry 5 V**. If our board offers an RJ45, use only pins 4/5 (data) and 8 or 3/6 (common) as required. **Never wire it 1:1 to an Ethernet-style pinout.** Prefer screw terminals plus per-brand adapter cables.

---

## Source list (primary documents)

- Yaskawa GA700 Technical Manual SIEP C710617 05: https://www.yaskawa.eu.com (download d5214)
- Yaskawa GA700 Standards Compliance TOEP C710617 18B: https://www.yaskawa.eu.com/_downloads/download_d5215
- Yaskawa LA700 Quick Setup TOEP YEU LA70 01A: https://www.yaskawa.eu.com/_downloads/download_d20508
- Yaskawa GA500 Quick Setup: https://www.yaskawa.eu.com/_downloads/download_d11197
- ABB ACS580-01 Hardware Manual: https://library.e.abb.com/public/16c1a57244ef499b8e9a1895982771ac/ACS580_01drivesHW_revC_screen_A5.pdf
- ABB ACS580-01 Quick Installation Guide: https://library.e.abb.com/public/b91f151b4d2c4f57a8c467bf68e3f568/EN_ACS580-01_QISG_A_B5.pdf
- Siemens G120C Operating Instructions 09/2017: https://cache.industry.siemens.com/dl/files/317/109751317/att_931919/v1/G120C_op_instr_0917_en-US.pdf
- Siemens V20 Compact OI A5E52951737A AB: https://cache.industry.siemens.com/dl/files/915/109977915/att_1309695/v1/V20_cmpct_op_instr_1224_en-US.pdf
- Siemens V20 Operating Instructions 05/2022: https://support.industry.siemens.com/cs/attachments/109811111/V20_op_instr_0522_en-US.pdf
- Schneider ATV320U30N4C datasheet: https://iportal.se.com/Contents/docs/SQD-ATV320U30N4C_DATASHEET.PDF
- Schneider FAQ000280941 (ATV320 DI impedance): https://www.se.com/us/en/faqs/FAQ000280941/
- Danfoss FC 301/302 Operating Guide AQ267037727118en-000101: https://assets.danfoss.com/documents/275726/AQ267037727118en-000101.pdf
- Delta C2000 wiring sheet: https://mep.ca/public/pdf/C2000%20WIRING.pdf ; Delta FAQ 2134: https://www.deltaww.com/en-us/FAQ/2134
- Fuji FRENIC-Ace Quick Reference Guide: https://zotsupply.com/content/PDFs/Fuji/FRENIC-Ace%20Quick%20Reference%20Guide.pdf
- Fuji OPC-DIO INR-SI47-1793a: https://www.fujielectric.fr/wp-content/uploads/2025/04/instruction-manual-product-motion-drives-digital-input-output-interface-FRENIC-ACE-E3-SI47-1793a-en.pdf
- Mitsubishi FR-E800 New Product Release 23-6E: https://www.mitsubishielectric.co.jp/fa/document/nproduct/inv/shin236e/shin236e.pdf
- Mitsubishi FR-E800 Instruction Manual (Connection) IB-0600865ENG: https://eu-assets.contentstack.com/v3/assets/blt5412ff9af9aef77f/blt45e2f3922a086c8e/6172b59eb04cff6af9e6a2aa/6442e518-18ed-11eb-901c-b8ca3a62a094_ib0600865engc.pdf
- INVT GD20 Manual V2.1: https://www.invt.com/uploads/file1/20250902/GD20%20VFD%20Manual_V2.1.pdf
- INVT GD200A Manual V2.9: https://www.invt.com/uploads/file1/20260415/GD200A-Manual_EN_V2.9.pdf
- Inovance MD500-PLUS Quick Guide 19011581: https://inovance.eu/fileadmin/downloads/Manuals/EN/MD500-PLUS/MD500-PLUS_Quick_Installation_and_Commissioning_Guide_EN_A04_19011581.PDF
- LS Electric S100 Extension I/O Manual 1.10 (S100 main user manual not retrieved): https://s3.us-east-1.amazonaws.com/aws-vfdsdirect.com/ls+electric/S100+Extension+IO_User+Manual_EN_1.10+(1).pdf

### Open verification items (before hardware freeze)
1. ABB ACS580: +24 V max current, AO load, relay minimum load, EFB isolation (read the hardware manual "Control unit connection data").
2. Siemens G120C: DI current, AI0 Ri, RS-485 connector pinout and isolation.
3. Delta C2000: MI ON current (6.5 vs 16 mA), AVI impedance, termination switch.
4. LS S100 and Inovance MD500: all values are [R]. Get the official user manuals.
5. Schneider ATV320/630: SW1 positions, RJ45 pin 7 +10 V, relay minimum current (installation manuals NVE41289 / EAV64301).
6. Yaskawa GA700: exact S1-S8 current and the RS-485 termination switch name (technical manual section 2.14).
