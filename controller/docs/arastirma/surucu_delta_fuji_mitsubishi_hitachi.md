# Drive research: Delta, Fuji Electric, Mitsubishi Electric, Hitachi

Template: `SABLON.md`. Research date: 2026-12-13. Method: web research. PDFs were fetched
and their text layer was extracted. Every value below cites the manual and the page.
`UNVERIFIED` means no primary manufacturer document in hand confirms the value. Do
not use an UNVERIFIED register address on site without reading it back first.

## Sources used

| Tag | Document | Doc no. / rev | URL | Notes |
|---|---|---|---|---|
| [ME-COM] | Mitsubishi FR-E800 Instruction Manual (Communication) | IB(NA)-0600871ENG-Q, Jul 2025 | https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600871eng/ib0600871engq.pdf | Primary. Page numbers below are the printed page numbers (printed = PDF page − 1). |
| [ME-FN] | Mitsubishi FR-E800 Instruction Manual (Function) | IB(NA)-0600868ENG-S, Jul 2025 | https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600868eng/ib0600868engs.pdf | Primary. Printed page numbers. |
| [MA-ETH] | Mitsubishi A800-E / F800-E Ethernet Function Manual | IB(NA)-0600628ENG-D | https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600628eng/ib0600628engd.pdf | Primary. Contains the FR-A800 MODBUS register map (for MODBUS/TCP). PDF pages 79-81. |
| [MA-DET] | Mitsubishi FR-A800 Instruction Manual (Detailed) | IB(NA)-0600503ENG-P | https://dl.mitsubishielectric.com/dl/fa/document/manual/inv/ib0600503eng/ib0600503engp.pdf | Primary, but 23.5 MB. Too large for the fetch tool, so NOT read. Every A800 RS-485-specific item is therefore UNVERIFIED. |
| [FJ-AN183] | Fuji Electric Corp. of America application note "FRENIC-Ace Modbus Communications" | FECA-AN-183, 2021-02-09, rev "None" | https://americas.fujielectric.com/wp-content/uploads/2021/03/FRENIC-Ace-Modbus-Communications-FECA-AN-183.pdf | Primary (Fuji). Pages 1-5. |
| [FJ-485] | Fuji "User's Manual for RS-485 Communications Card" (FRENIC-Mini/Eco/Multi/MEGA) | 24A7-E-0082 (MEH448), © 2002-2009 | https://americas.fujielectric.com/files/RS-485_Users_Manual_24A7-E-0082.pdf | Primary. This revision does NOT name FRENIC-Ace. Fuji's Ace supplement [FJ-0099] refers to it, so the protocol chapters apply. Values that are only in this book are marked "(FRENIC common)". |
| [FJ-0099] | Fuji "FRENIC-Ace (C2) Supplement to RS-485 User's Manual, Chapter 5.2 Data Formats" | 24A7-E-0099 | https://americas.fujielectric.com/files/24A7-E-0099.pdf | Primary. Has a FRENIC-Ace support column. |
| [FJ-IM] | FRENIC-Ace (E2) Instruction Manual | INR-SI47-2364 | https://fujielectric.fr/wp-content/uploads/2024/04/instruction-manual-product-motion-drives-comes-in-the-box-FRENIC-ACE-E2-INR-SI47-2364-en.pdf | Primary (Fuji Electric France). Has the quick set-up function code table. |
| [HI-WJ] | Hitachi WJ200 Series Inverter Instruction Manual | NT326AX (rev 2, 2011/08) | https://www.wolfautomation.com/content/hitachi-wj200m-instructman-22.pdf | Hitachi-authored PDF. Hosted by a distributor (Wolf Automation), NOT by hitachi-iesa / hitachi-ies. Page refs use the appendix label (B-n = PDF page − 316). |
| [DL-MS300x] | Delta MS300 User Manual, Chapter 12 excerpt (parameter group 09, "Address list") | unknown rev | https://www.forum.linuxcnc.org/media/kunena/attachments/33560/MS300-Manual1.pdf | NOT primary hosting: a 1-page printout on a forum. Page label 12.1-09-8. |

Not obtained (reasons):
- **Delta** (C2000 / C2000 Plus / MS300 / ME300 / VFD-ED): every deltaww.com /
  filecenter.deltaww.com PDF redirects to
  `deltaww.com/service-support/download-center/terms-of-use/verify`. A user must accept
  Delta's terms of use before downloading. I did not accept terms on the user's
  behalf. The user should download the manuals from the Delta Download Center by hand.
- **FRENIC-Ace User's Manual 24A7-E-0043** and the **FRENIC-Lift LM2 Reference Manual
  INR-SI47-1909**: no fetchable primary copy found. Fuji's felib.fujielectric.co.jp
  download links loop on redirects.
- **FR-A800 Instruction Manual (Detailed)**: 23 MB, over the fetch limit. See [MA-DET].
- **Hitachi SJ-P1**: not researched (out of time).

---

## Recommendation (Modbus RTU with continuous 50-100 ms reference updates)

Background on EEPROM wear: 10 writes/s to an EEPROM-backed register reaches 100,000
writes in about 2.8 hours. Cyclic writes must always go to a RAM-only register.

| Family | Realistic? | Why |
|---|---|---|
| **Mitsubishi FR-E800** | **Yes, best documented.** | 115200 bps supported [ME-COM p.258]. The manual states the data check time: "Monitoring, operation command, frequency setting (RAM) < 20 ms", "Frequency setting (EEPROM) < 50 ms", parameters about 50 ms [ME-COM p.258]. Write the reference to **40014 (RAM)**. Never write cyclically to 40015 (EEPROM). One FC06 to 40014 plus one FC03 read of 40201-40203 and one of 40009 fits in 50 ms at 115200. Set Pr.342 = 1 if parameters (for example accel time) are written at run time [ME-COM p.322]. Gotcha: Pr.122 initial value 0 trips E.PUE as soon as NET mode is entered. Set it [ME-COM p.257, p.268]. |
| **Mitsubishi FR-A800** | Yes (same register map), medium confidence. | Same MODBUS register map: 40009 / 40010 / 40014 (RAM) / 40015 (EEPROM) / 41000+Pr [MA-ETH PDF p.79-80]. The RS-485 terminal parameters (Pr.331-Pr.343, Pr.539) and the A800 response time are UNVERIFIED. The Detailed manual was not read. |
| **Fuji FRENIC-Ace (E2)** | Yes at about 100 ms. Marginal at 50 ms. | Max baud **38400** per [FJ-AN183 p.3], so the bus must leave 115200. FRENIC common processing times: 1-register write takes 25-30 ms, 1-7-register read takes 5-10 ms. The default response interval y09 is 0.01 s on top [FJ-485 §3.2.1 p.3-12/3-13]. Ace-specific timing is UNVERIFIED. Reference register S05 (0705h). Whether S codes are RAM-only is UNVERIFIED. The comm-loss timer y08 has 1 s resolution (1-60 s) [FJ-485 p.2-24]. |
| **Fuji FRENIC-Lift (LM2)** | Not recommended / UNVERIFIED. | A lift drive with its own speed-profile logic. No primary RS-485 or Modbus documentation was obtained. |
| **Hitachi WJ200** | Yes, likely. Measure the timing on site. | 115200 supported (C071 = 10) [HI-WJ B-4]. Modbus writes are **RAM-only** until the ENTER command (register 0900h) is written. The manual warns the EEPROM is good for about 100,000 writes [HI-WJ B-19]. **Never write 0900h cyclically.** The drive's processing time is not documented: response = 3.5-char silence + C078 wait [HI-WJ B-7/B-8]. Max 16 registers per read or write [HI-WJ B-6]. F001 is a 32-bit pair, so write 2 registers with FC16. |
| **Delta C2000/C2000+/MS300/ME300/VFD-ED** | Probably yes. Everything UNVERIFIED. | The 2000H/2001H command registers exist (MS300 excerpt [DL-MS300x]). Response time, EEPROM behaviour of 2001H, and the 09-xx parameters are not confirmed from a primary source. Get the manuals by hand (see "Not obtained"). |

Bottom line: **FR-E800 (or FR-A800) is the safest choice for a controller-owned ramp
over Modbus RTU.** It has a documented RAM frequency register, a documented response
time under 20 ms, 115200 bps, and a RAM-only parameter write mode. WJ200 is second.
Fuji Ace works only at 38400 bps with a slower write turnaround.

---

### Mitsubishi Electric FR-E800 (standard model; FR-E8xx-xxx)

**Manual(s):** [ME-COM] IB(NA)-0600871ENG-Q (Jul 2025). [ME-FN] IB(NA)-0600868ENG-S (Jul 2025). URLs in the Sources table.

**RS-485 physical:**
- RS-485 is available "for the standard model or the standard model with the FR-E8TR or the FR-E8TE7 installed". The interface is the **PU connector (RJ-45)** or the RS-485 terminals on the FR-E8TR option [ME-COM p.240 §3.1].
- PU connector pin-out [ME-COM p.242]: 1 SG (earth, connected to terminal 5), 2 operation-panel power, 3 RDA (inverter receive +), 4 SDB (inverter send −), 5 SDA (inverter send +), 6 RDB (inverter receive −), 7 SG, 8 operation-panel power.
- **Pins 2 and 8 carry panel power. Do not use them for RS-485** [ME-COM p.242].
- Two-wire connection: shown at [ME-COM p.243]. RDA and SDA are joined (pins 3+5), and RDB and SDB are joined (pins 6+4). UNVERIFIED exact jumpering: read the drawing on p.243.
- Termination: there is no built-in terminator. Fit an external 100 Ω 1/2 W resistor between pin 3 (RDA) and pin 6 (RDB), at the last inverter only [ME-COM p.241].
- Isolation: UNVERIFIED (not stated in the pages read).
- The Ethernet (-E) and safety (SCE) models are UNVERIFIED for RS-485 without an option.

**Protocol:**
- MODBUS RTU only (no ASCII). Holding registers 40001-49999 [ME-COM p.258].
- Function codes: H03 read holding registers (max 125 registers), H06 write single, H08 diagnostics (sub 00), H10 write multiple, H46 read access log [ME-COM p.260].
- Broadcast to address 0 is supported for H06 and H10 (no reply) [ME-COM p.260, p.257].

**Addressing:**
- The PDU address is `register − 40001` [ME-COM p.260, p.261].
  - Example 1: 40014 (set frequency RAM) gives PDU 13 = 0x000D.
  - Example 2: 40009 (control input command) gives PDU 0x0008.
  - Parameter Pr.n uses register 41000 + n [ME-COM p.266]. So Pr.7 = 41007, PDU 1006 = 0x03EE.
- Manual example: "Write 60 Hz (H1770) to 40014 (set frequency RAM) of server address 5" [ME-COM p.261].

**Comm settings** [ME-COM p.257-258]:
- Pr.549 protocol selection: 0 = Mitsubishi inverter protocol (initial), **1 = MODBUS RTU**, 2 = BACnet MS/TP.
- Pr.117 station: 0-247 (initial 0). 0 = broadcast, and the inverter then sends no reply, so set 1-247.
- Pr.118 speed: value × 100 bps. Choices 48, 96, 192 (initial), 384, 576, 768, **1152** (= 115200).
- Pr.119 stop bit: 0 = 1 bit, 1 = 2 bits (initial 1). Valid only when Pr.120 = 0.
- Pr.120 parity: 0 = none (stop bits per Pr.119), 1 = odd (1 stop bit), 2 = even (1 stop bit, initial).
- Character format is fixed at 8 bits.
- **"After changing the communication-related parameters, communication cannot be made until the inverter is reset"** [ME-COM p.257]. Power-cycle, or write 40002, after setting.
- With Pr.549 = 1 and Pr.118 = 384, the parameter unit is unavailable (footnote) [ME-COM p.257].

**Panel steps BEFORE Modbus works:**

| Param | Value | Why |
|---|---|---|
| Pr.549 | 1 | MODBUS RTU [ME-COM p.257] |
| Pr.117 | 1 (any 1-247) | Station address. 0 = broadcast, no replies [ME-COM p.257] |
| Pr.118 | 1152 | 115200 bps [ME-COM p.257] |
| Pr.120 | 0 | No parity [ME-COM p.257] |
| Pr.119 | 0 | 1 stop bit, which gives 8N1 [ME-COM p.257] |
| Pr.122 | 0.5 (s), for example | Signal-loss watchdog. **Initial 0 trips E.PUE instantly in NET mode** [ME-COM p.257, p.268]. 9999 disables the check (not recommended). |
| Pr.502 | 1 | Decelerate and stop on a comm error (0 = output shut-off, initial) [ME-COM p.322-323] |
| Pr.340 | 1 or 10 | Start up in Network (NET) operation mode at power-on [ME-FN p.330] |
| Pr.79 | 0 (initial) | Required with Pr.340 = 1 to start in NET mode [ME-FN p.330] |
| Pr.550 | 2 (or 9999 when no comm option is fitted) | PU connector is the NET-mode command source [ME-FN p.332] |
| Pr.551 | 9999 (leave) | Pr.551 = 2 together with Pr.550 = 2 blocks NET mode when no option is fitted [ME-FN p.332-333] |
| Pr.338 / Pr.339 | 0 / 0 (initial) | Start and frequency commands from communication [ME-FN p.332] |
| Pr.342 | 1 | Parameter writes go to RAM only (EEPROM wear) [ME-COM p.322] |

After these, reset the inverter (power-cycle).

**Command source = Modbus:** Pr.338 = 0 (start command source = communication) with the drive in NET mode. Get NET mode from Pr.340 = 1, or by writing **H0014 to 40010** [ME-COM p.266] [ME-FN p.330-332].

**Reference source = Modbus:** Pr.339 = 0 (frequency command source = communication) [ME-FN p.332].

**Control word: 40009 "Control input command / inverter status" (write)** [ME-COM p.265]
- Bits: b0 Stop command, b1 forward rotation (STF), b2 reverse rotation (STR), b3 RH, b4 RM, b5 RL, b6 JOG operation selection 2, b7 second function (RT), b8 terminal 4 input selection (AU), b10 MRS, b12 RES. Other bits are unused.
- Bits 3-12 follow the Pr.180-Pr.189 assignments.
- RUN FWD = **H0002**. STOP (ramp, per the stop selection) = **H0000**.
- Fault reset: write any value to **40002** (inverter reset). The manual says "Reset command: No reply" [ME-COM p.258, p.265].
- Operation mode register 40010: write H0010 = EXT, H0011 = PU, H0014 = NET. Read values: H0000 EXT, H0001 PU, H0002 EXT JOG, H0003 PU JOG, H0004 NET, H0005 PU+EXT [ME-COM p.266].
- No CiA402-style state machine.

**Frequency reference:**
- **40014 = set frequency, RAM value (read/write)**. **40015 = set frequency, EEPROM value (write only)** [ME-COM p.265].
- Unit: 0.01 Hz, absolute (H1770 = 6000 = 60.00 Hz) [ME-COM p.261 example].
- The value is absolute Hz, so there is no "100 %" parameter. It is limited by Pr.1 maximum frequency (initial 120 Hz) [ME-FN p.37 table].
- Pr.37 / Pr.53 can change the display to rpm or machine speed. Keep them at their defaults [ME-COM p.265].
- Data check time: RAM < 20 ms, EEPROM < 50 ms [ME-COM p.258].

**Status word: 40009 read = inverter status** [ME-COM p.265]
- b0 RUN (inverter running), b1 forward running, b2 reverse running, b3 SU up to frequency, b4 overload warning, b6 FU, b7 ABC fault, b8 ABC2, b9 safety monitor output 2, b11-b14 positioning bits, **b15 fault occurrence**.
- Bits 0-9 follow the Pr.190-Pr.197 assignments.
- There is no explicit "ready" bit.

**Monitors:** register = 40200 + monitor code [ME-FN p.395 table, "Monitor code 2" column]
- Output frequency **40201**, 0.01 Hz.
- Output current **40202**, 0.01 A.
- Output voltage 40203, 0.1 V.
- Converter output voltage (DC bus) **40208**, 0.1 V. (Code H08. UNVERIFIED alignment: the PDF table columns are offset. Read it back once and compare with the panel.)
- Fault: **40501-40510** fault records 1-10. The low byte holds the error code. Writing 40501 clears the history. The error-code list is in the FR-E800 Instruction Manual (Maintenance) [ME-COM p.267].

**Fault reset method:** write any value to 40002 [ME-COM p.265]. Pr.349 (error reset selection) is only available with a comm option on the standard model [ME-COM p.322].

**Comm-loss protection:**
- Pr.122: 0.1-999.8 s is the watchdog. 0 = trip E.PUE as soon as NET mode starts. 9999 = off [ME-COM p.268].
- Pr.502: 0 = output shut-off, 1 = decelerate and stop then fault, 2 = decelerate then restart, 6 = continue at Pr.779 [ME-COM p.323].
- Recommended: Pr.122 = 0.3-0.5 s (at a 50-100 ms poll rate) and Pr.502 = 1.

**Ramps:**
- Pr.7 accel (initial 5/10/15 s by capacity) and Pr.8 decel: range **0-3600 s** [ME-FN p.302].
- Pr.21 increment selection: 0 or 1 [ME-FN p.67 table]. UNVERIFIED which value gives 0.01 s.
- Pr.20 accel/decel reference frequency [ME-FN p.302].
- Minimum 0 s.

**Stop mode param:** Pr.250. UNVERIFIED (not read).

**Control mode param:** Pr.800 control method selection exists [ME-FN p.129, p.141]. The values (V/f vs Advanced Magnetic Flux Vector) are UNVERIFIED. V/f is suggested for a pump. UNVERIFIED.

**Motor nameplate params:**
- Pr.9 electronic thermal = motor rated current, 0.01 A [ME-FN p.37].
- Pr.80 capacity, Pr.81 poles, Pr.83 rated voltage, Pr.84 rated frequency, Pr.71 applied motor, Pr.96 auto-tuning: the parameters exist [ME-FN p.70, p.129, p.278]. The units and the stationary-tune value are UNVERIFIED.
- Register = 41000 + Pr.

**Parameter save:**
- 40014 = RAM. 40015 = EEPROM.
- Parameter writes (41xxx) go to EEPROM + RAM when Pr.342 = 0 (initial) and to RAM only when Pr.342 = 1. The manual warns: "The life of the EEPROM will be shorter if parameter write is performed frequently" with Pr.342 = 0 [ME-COM p.322].
- RAM-written values are lost at power-off and are not shown on the panel [ME-COM p.322].

**Quirks:**
- Max 125 registers per read [ME-COM p.260].
- An H03/H10 call that spans nonexistent registers returns no error. Those registers read as 0, and writes to them are ignored [ME-COM p.264].
- A comm error increments Pr.343 (RAM only) and raises the LF signal [ME-COM p.268].
- Parameter clear and all-clear take < 5 s [ME-COM p.258].
- Pr.550 = 9999 with an option fitted makes PU-connector writes invalid [ME-COM p.257].

**Confidence: HIGH** (primary documents, current revision).
Check on site:
- The 2-wire jumpering on the RJ-45.
- The 40208 DC-bus code.
- The Pr.21 and Pr.800 values.
- That the E800 sub-model has RS-485 at all (standard model, not -E or SCE).

---

### Mitsubishi Electric FR-A800 (FR-A820/A840/A842/A846)

**Manual(s):** [MA-ETH] IB(NA)-0600628ENG-D (register map, MODBUS/TCP chapter, PDF p.73-81). [MA-DET] IB(NA)-0600503ENG-P, not read.

**RS-485 physical:** the RS-485 terminal block on the control board, plus the PU connector. Terminal names, termination switch, and isolation are UNVERIFIED.

**Protocol:** MODBUS RTU over the RS-485 terminals with Pr.549 = 1 (Mitsubishi pages surfaced in search). UNVERIFIED in a primary document I read.

**Addressing:**
- PDU address = register − 40001 [MA-ETH PDF p.73-74, MODBUS/TCP chapter, same convention].
- Register map [MA-ETH PDF p.79-80]:
  - 40002 inverter reset (any value)
  - 40003 parameter clear (H965A), 40004 all parameter clear (H99AA), 40006 / 40007 the variants that keep communication parameters (H5A96 / HAA99)
  - **40009 inverter status / control input command**
  - **40010 operation mode / inverter setting**
  - **40014 running frequency (RAM value)**, read/write
  - **40015 running frequency (EEPROM value)**, write only
  - 41000 + Pr = parameters
  - 40501 and up = fault history
- Applying this MODBUS/TCP map to RTU on A800 RS-485 is UNVERIFIED (very likely, because E800 uses the identical map for RTU).

**Comm settings:** Pr.331 station, Pr.332 speed, Pr.333 stop bit/data length, Pr.334 parity, Pr.539 MODBUS-RTU communication check time (0.1-999.8 s, 9999 = off, 0 = trip in NET). All UNVERIFIED: from search snippets of a ManualsLib mirror, not the primary PDF.

**Control word 40009** [MA-ETH PDF p.79]:
- b0 stop command, b1 forward (STF), b2 reverse (STR), b3 RH, b4 RM, b5 RL, b6 JOG, b7 RT, b8 AU, b9 CS, b10 MRS, b11 STP, b12 RES.
- RUN FWD = H0002. STOP = H0000.
- Status read: b0 RUN, b1 forward, b2 reverse, b3 SU, b4 OL, b5 IPF, b6 FU, b7 ABC1, b8 ABC2, b9 safety monitor, **b15 fault occurrence**.
- Mode write: H0010 EXT, H0011 PU, **H0014 NET** [MA-ETH PDF p.79-80].
- Note: bits 6, 9, 11 and 12 are invalid over the network in the initial status (JOG / CS / STP / RES). Reassign them with Pr.185-Pr.189 if needed [MA-ETH PDF p.79].

**Monitors:** "refer to Pr.52 in the Detailed manual" [MA-ETH]. Register numbers are UNVERIFIED for A800. E800 uses 40201 / 40202 / 40203 / 40208.

**Fault reset:** 40002 [MA-ETH].

**Parameter save:** 40014 RAM vs 40015 EEPROM [MA-ETH]. Pr.342 is UNVERIFIED for A800.

**Everything else:** UNVERIFIED.

**Confidence: MEDIUM.** The register map is confirmed. The serial-port parameters are not.

---

### Fuji Electric FRENIC-Ace (E2) (FRN....E2x-x)

**Manual(s):** [FJ-AN183] FECA-AN-183. [FJ-485] 24A7-E-0082 (FRENIC common chapters 2, 3 and 5). [FJ-0099] 24A7-E-0099 (Ace data-format supplement). [FJ-IM] INR-SI47-2364.

**RS-485 physical:**
- Port 1 = RJ-45 keypad connector. Port 2 = **DX+ / DX− control terminals** (recommended for Modbus) [FJ-AN183 p.1].
- Termination switch and isolation: UNVERIFIED (the User's Manual 24A7-E-0043 was not obtained).

**Protocol:**
- Modbus RTU is standard.
- FCs: 1 read coils (80 max), **3 read holding (100 registers max)**, 5 force coil, **6 preset single**, 8 diagnostics, 15 force coils (16 max), **16 preset multiple (100 max)** [FJ-AN183 p.4].
- Code 04 is not listed.

**Addressing:**
- The register address is used directly (no −1): **high byte = function-code group, low byte = code number** [FJ-AN183 p.4] [FJ-485 Table 3.2].
- Group bytes: F 00h, E 01h, C 02h, P 03h, H 04h, A 05h, o 06h, **S 07h**, **M 08h**, r 0Ah, J 0Dh, **y 0Eh**, W 0Fh, X 10h, Z 11h, b 12h, d 13h [FJ-AN183 p.4].
- Example 1: **S05 gives 0705h** (1797 decimal), the manual's own example [FJ-AN183 p.4].
- Example 2: E15 gives 010Fh [FJ-485 §3.1]. Derived by the formula: M09 gives 0809h, F07 gives 0007h.

**Comm settings** [FJ-AN183 p.3] [FJ-485 p.2-21…2-24]. Port 1 uses y01-y10. Port 2 (DX terminals) uses **y11-y20**.
- y11 station 1-247 (Modbus).
- y14 baud: 0 = 2400, 1 = 4800, 2 = 9600, 3 = 19200 (default), **4 = 38400 (max)**.
- y15 data length (Modbus forces 8 bit).
- y16 parity: 0 = none with 2 stop bits (default), 1 = even with 1 stop bit, 2 = odd with 1 stop bit, **3 = none with 1 stop bit** (this gives 8N1).
- y20 protocol: 0 = Modbus RTU (default 0 for port 2; y10 defaults to 1 = Loader).
- y19 response interval: 0.00-1.00 s, default 0.01 s [FJ-485 p.3-12].
- **115200 is not available.**
- Whether a change needs a reset is UNVERIFIED for Ace.

**Panel steps:**

| Code | Value | Why |
|---|---|---|
| y11 | 1 | Station address |
| y14 | 4 | 38400 bps |
| y16 | 3 | No parity, 1 stop bit |
| y20 | 0 | Modbus RTU |
| y18 | 1 | 1 s no-response detection |
| y12 | 0 or 1 | Trip on comm error |
| H30 | **8** | Frequency AND run command from RS-485 port 2 [FJ-AN183 p.2] |
| y19 | 0.00 | Shortest response interval (FRENIC common) |

Also check that no "LE" (link enable) terminal function is assigned and OFF. y98/y99 also gate the link [FJ-485 p.2-21, p.5-4].

**Command source = Modbus:** H30 = 8 (port 2) or 3 (port 1) [FJ-AN183 p.2].

**Reference source = Modbus:** the same H30 setting [FJ-AN183 p.2].

**Control word: S06 operation command, 0706h** (data format [14]) [FJ-AN183 p.5] [FJ-485 p.5-4]
- Bits: b0 FWD, b1 REV, b2-b10 X1-X9, b13 XF, b14 XR, **b15 RST**.
- RUN FWD = **0001h**. STOP (ramp) = **0000h**.
- Reset option A: S06 b15 = 1, then 0. Requires the link to be enabled by H30 / y98 / y99 / LE.
- Reset option B: **S14 (070Eh) = 1**. Always valid, self-clearing [FJ-485 p.5-4].
- Warning from the manual: clear the run command before the reset, or the drive restarts at once [FJ-485 p.5-4].

**Frequency reference** [FJ-485 Table 5.3 p.5-3]:
- **S05 (0705h)**: 0.00-655.35 Hz, step 0.01 Hz. Write 3000 for 30.00 Hz [FJ-AN183 p.5].
- Alternative S01 (0701h): p.u., ±20000 = maximum frequency F03.
- If S01 ≠ 0 it takes priority over S05 [FJ-485 p.5-3].
- Reading S05 returns the last commanded value, not the actual value. Read the M codes for actual values.

**Status word: M14 (080Eh)** operation status, data format [16] [FJ-485 p.5-9, format [16] p.5-51]
- b0 FWD, b1 REV, b2 EXT (DC brake), b3 INT (inverter shut down), b4 BRK, **b5 NUV** (DC link established = ready-ish), b6 TL, b7 VL, b8 IL, b9 ACC, b10 DEC, **b11 ALM** (alarm relay), b12 RL (comms effective), b15 BUSY (function-code write in progress).
- No dedicated "at speed" bit in M14.
- Ace support for each bit is UNVERIFIED: [FJ-485] tabulates Mini/Eco/Multi/MEGA only.

**Monitors** [FJ-485 p.5-9/5-10]:
- **M09 (0809h)** output frequency, 0.01 Hz.
- **M11 (080Bh)** output current, 0.01 % of inverter rated current (100 % = rated). This is not amps.
- **M21 (0815h)** DC link voltage, 1 V.
- **M16 (0810h)** latest alarm, data format [10] alarm codes. The code table is in [FJ-485] Data format [10] / [FJ-0099].
- Ace support per [FJ-0099] lists M09/M11/M14/M16/M21 rows (garbled layout). Per-item Ace support is UNVERIFIED.

**Fault reset:** S14 = 1 (preferred), or S06 b15 pulse [FJ-485 p.5-4].

**Comm-loss protection** [FJ-485 p.2-22…2-24]:
- y12 / y02: 0 = immediate Er8 / ErP trip, 1 = run for y03 then trip, 2 = run for y03 and continue if comms recover, 3 = ignore.
- y13 / y03 timer: 0.0-60.0 s.
- y18 / y08 no-response detection: 0 = off, **1-60 s** (1 s minimum).
- Errors are detected only while running in link operation.
- Recommended: y18 = 1, y12 = 0.

**Ramps:**
- F07 / F08: **0.00-6000 s**. "0.00 is for acceleration and deceleration time cancel (when performing soft-start and stop externally)" [FJ-IM quick set-up table]. This suits a controller-owned ramp.
- Over comms the value uses data format [12], a float: 20.0 s = 04C8H [FJ-485 p.5-50].
- [FJ-0099] lists S08 / S09 "acceleration / deceleration time via communication". UNVERIFIED semantics.

**Stop mode param:** H11 (deceleration mode). UNVERIFIED for Ace.

**Control mode param:** F42. UNVERIFIED (not in the pages read).

**Motor nameplate** [FJ-IM quick set-up table]:
- F04 base frequency 1 (25.0-500.0 Hz). F05 rated voltage at base frequency 1 (80-240 V for 200 V class, 160-500 V for 400 V class). F03 maximum frequency (25.0-500.0 Hz).
- P02 rated capacity (0.01-1000 kW). P03 rated current (0.00-2000 A).
- **P04 auto-tuning: 0 disable, 1 stop (stationary) tuning, 2 rotation tuning, 5 stop tuning (%R1, %X).**
- P99 motor 1 selection.
- P01 poles: UNVERIFIED.
- Registers by formula: P04 = 0304h. Data formats are in [FJ-0099].

**Parameter save:**
- Function codes written via RS-485 are stored in non-volatile memory, limited to **100 thousand to 1 million writes**. The RAM-only option y97 exists only on FRENIC-MEGA [FJ-485 §2.5 p.2-25].
- Whether S codes (S01 / S05 / S06) are volatile is UNVERIFIED (believed RAM, not confirmed).
- **Never write F-codes cyclically.**

**Quirks:**
- A write takes the drive 25-30 ms for 1 register and n×20+10 ms for n registers. A read takes 5-10 ms for 1-7 words (FRENIC common, Ace UNVERIFIED) [FJ-485 p.3-12/3-13].
- Broadcast is allowed only for S01 / S05 / S06 / S13 / S14 / S19 [FJ-485 §3.1, p.3-1].
- Read the BUSY flag (M14 b15) before more function-code writes [FJ-485 §4, p.4-3/4-4].

**Confidence: MEDIUM.**
Check on site:
- Ace max baud (may be higher on newer ROM).
- The termination switch.
- That S05 is not EEPROM-backed.
- The actual write turnaround with a logic analyser.

---

### Fuji Electric FRENIC-Lift (LM2A)

**Manual(s):**
- FRENIC-Lift LM2A Instruction Manual INR-SI47-1894(d)-E and Reference Manual INR-SI47-1909-E. Names only, from search results. **No primary copy obtained.**
- Product page: https://www.fujielectric.com/products/drives_inverters/ac_drives_lv/product_series/frenic-lift-lm2a_info.html

**All fields: UNVERIFIED.**
- Expected: the same FRENIC RS-485 / Modbus RTU framework (y-codes, H30, S/M codes, group-byte addressing). Not confirmed for LM2A.
- LM2A is a lift drive with its own speed-profile / S-curve logic. Driving it with a controller-owned ramp needs the internal profile neutralised. UNVERIFIED how.

**Confidence: LOW.** Not recommended for this design without the Reference Manual.

---

### Hitachi WJ200 (WJ200-xxxSF/LF/HF)

**Manual(s):** [HI-WJ] WJ200 Series Inverter Instruction Manual NT326AX (rev 2, Aug 2011), Hitachi Industrial Equipment Systems. The copy is hosted by Wolf Automation. Confirm against hitachi-iesa.com before production. The newer NT325X-series revisions were not compared.

**RS-485 physical:**
- Control terminals **SP, SN** ("Serial communication terminal for RS485 Modbus communication").
- The RJ-45 is RS-422 for the external operator only [HI-WJ B-3].
- **Built-in 200 Ω termination resistor**, enabled by a DIP switch [HI-WJ B-3].
- Isolation: UNVERIFIED.

**Protocol:**
- Modbus RTU.
- FCs [HI-WJ B-6]: 01h read coils (max 32), **03h read holding (max 16 registers)**, 05h write coil, **06h write register**, 08h loopback, 0Fh write coils (32), **10h write registers (16)**, 17h read/write registers (16).
- Station numbers 1-247 (C072).

**Addressing:**
- "The PDU Register Number are addressed starting at zero … Register address value (transmitted on Modbus line) is 1 less than the Register Number" [HI-WJ B-13].
- Example 1: register 1029h (A020) is sent as **1028h** [HI-WJ B-13].
- Example 2: run coil 0001h is sent as coil address 0000h [HI-WJ B-10/B-11 note: coils "addressed as 0-30 … 1 less than the Coil Number"].
- Parameters have fixed register numbers from the tables. There is no formula.

**Comm settings** [HI-WJ B-4, register table B-42]:
- C071 baud: 03 = 2400, 04 = 4800, 05 = 9600, 06 = 19.2k, 07 = 38.4k, 08 = 57.6k, 09 = 76.8k, **10 = 115.2k**.
- C072 address 1-247.
- C074 parity: 00 none, 01 even, 02 odd.
- C075 stop bits: 1 or 2.
- C078 wait time: 0-1000 ms.
- **Changing C071, C074 or C075 requires a power cycle or reset** (troubleshooting table, PDF p.~293).
- Defaults: UNVERIFIED.

**Panel steps:**

| Code | Value | Why |
|---|---|---|
| A001 | 03 | Frequency source = Modbus [HI-WJ B-4, B-31] |
| A002 | 03 | Run source = Modbus [HI-WJ B-4, B-31] |
| C071 | 10 | 115200 bps |
| C072 | 1 | Station address |
| C074 | 00 | No parity |
| C075 | 1 | 1 stop bit |
| C076 | 01 or 04 | Comm-error action |
| C077 | 0.30 s | Comm watchdog |
| C078 | 0 | No extra response wait |
| C096 | 00 | Comm selection = Modbus. UNVERIFIED (seen only in the EzCOM context) |

Then power-cycle.

**Command source = Modbus:** A002 = 03 (register 1202h) [HI-WJ B-31].

**Reference source = Modbus:** A001 = 03 (register 1201h) [HI-WJ B-31].

**Control (coils, not a control word)** [HI-WJ B-24 coil list]:
- Coil 0001h operation command (1 run, 0 stop; valid when A002 = 03). On the wire: 0000h.
- Coil 0002h direction (1 reverse, 0 forward). On the wire: 0001h.
- Coil 0003h external trip.
- Coil **0004h trip reset (RS)**. On the wire: 0003h.
- RUN FWD = FC05 coil 0001h = ON with coil 0002h = OFF. STOP = coil 0001h OFF (stop per b091). Reset = coil 0004h ON.
- An FC0F write of coils 0001h-0004h in one frame is possible.

**Frequency reference** [HI-WJ B-26]:
- **F001 = registers 0001h (high word) + 0002h (low word)**, 0-40000, **0.01 Hz**, valid when A001 = 03.
- On the wire, write 2 registers with FC10 starting at 0000h.
- Whether a low-word-only FC06 write works: UNVERIFIED.
- The value is absolute Hz, limited by A004 max frequency.

**Status** [HI-WJ B-26]:
- Register **0003h status A**: 0 initial, 2 stopping, 3 running, 4 free-run stop, 5 jogging, 6 DC braking, 7 retrying, 8 tripping, 9 undervoltage.
- Register **0004h status B**: 0 stopping, 1 running, 2 tripping.
- Register 0005h status C: accelerating / decelerating / constant speed, etc.
- Coils: 000Fh operation status, 0011h inverter ready [HI-WJ B-24]. The numbering of the other output-signal coils (RUN, FA1, AL…) is ambiguous in the extracted table: UNVERIFIED. Use registers 0003h-0005h.

**Monitors** [HI-WJ B-30]:
- **1001h / 1002h d001** output frequency, 32-bit, 0.01 Hz.
- **1003h d002** output current, 0.1 A.
- 1011h d013 output voltage, 0.1 V.
- **1026h d102** DC bus voltage (P-N), 0.1 V.
- Fault: 0011h trip counter (d080), **0012h trip info 1 factor**, 0013h trip info 1 status, and so on [HI-WJ B-27]. The trip-factor list is on the following pages of Appendix B.

**Fault reset method:** coil 0004h = 1 [HI-WJ B-24].

**Comm-loss protection** [HI-WJ B-4, B-42]:
- C076: 0 trip (E60), 1 decelerate then trip, 2 ignore, 3 free-run stop, 4 decelerate to stop.
- **C077** watchdog 0.00-99.99 s. Register 1451h, 0.01 s units.
- Recommended: C077 = 0.30 s and C076 = 1.

**Ramps** [HI-WJ B-31]:
- **F002 accel time 1103h (high) / 1104h (low)** and F003 decel time 1105h / 1106h.
- Range 1-360000 = **0.01-3600 s**, unit 0.01 s.
- Minimum 0.01 s.

**Stop mode:** **b091** (register 135Eh): 0 = decelerate to stop, 1 = free-run [HI-WJ B-38].

**Control mode:** **A044** (123Eh): 0 VC (constant torque V/f), 1 VP (reduced-torque V/f), 2 free V/f, 3 sensorless vector [HI-WJ B-32]. For a hydraulic pump use 0 (VC) or 3 (SLV) if starting torque needs it. That is a recommendation, not from the manual.

**Motor nameplate:**
- A003 base frequency (1203h, 0.1 Hz). A004 max frequency (1204h, 0.1 Hz) [HI-WJ B-31].
- A082 AVR voltage select (126Ah, code 0-4 = 200 / 215 / 220 / 230 / 240 V; 400 V class codes UNVERIFIED).
- b012 electronic thermal level (130Dh, 0.1 %, range 200-1000).
- **H003** motor capacity code (1503h). **H004** poles code (1504h): 0 = 2P, 1 = 4P, 2 = 6P, 3 = 8P, 4 = 10P.
- **H001 auto-tuning (1501h): 1 = without rotation (stationary)**, 2 = with rotation [HI-WJ B-44].
- There is no rated-current or rpm parameter in the H block read. UNVERIFIED.

**Parameter save** [HI-WJ B-19, B-28]:
- **Modbus writes (06h / 10h) are temporary (RAM) and are lost at power-off.**
- To store them, write any value to **0900h (ENTER)**. Writing 1 saves all data; other values also recalculate motor constants.
- Manual: "The service life of the storage element … is limited (to about 100,000 write operations). Frequent use of the ENTER command may shorten its service life."
- 0902h "EEPROM write mode 0/1": semantics UNVERIFIED.

**Quirks:**
- Response time = 3.5-character silence + C078 [HI-WJ B-7/B-8].
- The master must wait at least 3.5 characters after a response before the next query.
- Max 16 registers per FC03 / FC10.
- Coil and register numbers are "minus one" on the wire.
- RJ-45 is not RS-485.

**Confidence: MEDIUM-HIGH.** The source is the manufacturer's own document, but via a distributor and an older revision.
Check on site:
- The coil map against the newer NT325x revision and the Version-2 data listing (Ver.2-18 ff.).
- The F001 32-bit write.
- The real turnaround time.

### Hitachi SJ-P1

Not researched. All fields are UNVERIFIED.

---

### Delta C2000 / C2000 Plus, MS300 / ME300, VFD-ED

**Manual(s):**
- Primary manuals were **not obtained**. The deltaww.com download center requires accepting terms of use (see top of file).
- The only Delta-authored text read is [DL-MS300x], a forum-hosted printout of MS300 User Manual chapter 12, group 09 address list (label 12.1-09-8), revision unknown.

**What the excerpt shows (MS300, UNVERIFIED-primary):**
- Parameter address = **GGnnH** (GG = group, nn = number). "The address of Pr.04-01 is 0401H."
- Whether the GGnn value is the 0-based PDU address or needs −1: UNVERIFIED.
- **2000H (write)**:
  - bit1-0: 00 none, 01 Stop, 10 Run, 11 JOG+Run
  - bit5-4: 00 none, 01 FWD, 10 REV, 11 change direction
  - bit7-6: accel/decel set 1-4
  - bit11-8: master speed / step speed 1-15
  - bit12: 1 = enable bit 06-11 function
  - bit14-13: 00 none, 01 keypad, 10 per Pr.00-21, 11 change operation source
- Derived from the excerpt's bit table: RUN FWD = 0x0012 (Run 10B + FWD 01B), STOP = 0x0001. UNVERIFIED on a drive.
- **2001H** frequency command, XXX.XX Hz (0.01 Hz).
- **2002H**: bit0 EF on, **bit1 Reset**, bit2 B.B on.
- **2100H**: high byte warning code, low byte error code.
- **2101H**: bit1-0 00 stopped, 01 decelerating, 10 standby, 11 operating; bit2 JOG; bit4-3 direction.

**UNVERIFIED (not seen in any document read):**
- The 2102H+ monitors (output frequency, current, DC bus).
- The 09-xx comm parameters (address, baud, protocol, timeout / action) and their ranges.
- Pr.00-20 / 00-21 source values. The caller's hint of P00-20 at 0014H follows the GGnnH rule, but the parameter meaning and values are not verified.
- The max baud (C2000 / MS300).
- Whether 2001H is RAM-only.
- Response time.
- RS-485 terminals (SG+ / SG− / RJ-45 pinout) and termination.
- Everything about C2000 / C2000 Plus, ME300 and VFD-ED.

VFD-ED (elevator drive): an official Traditional-Chinese manual URL exists, `filecenter.deltaww.com/.../DELTA_IA-MDS_VFD-ED_UM_TC_20200115.pdf`. It is gated by the same terms page. Not read.

**Confidence: LOW.** Next step: the user downloads from the Delta Download Center:
- the C2000 Plus user manual
- the MS300 user manual
- the ME300 user manual
- the VFD-ED user manual (English)

Then fill this section from chapter 12 (group 09 and the Modbus address list).
