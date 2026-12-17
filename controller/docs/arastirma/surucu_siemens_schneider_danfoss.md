# Drive research: Siemens, Schneider Electric, Danfoss (Modbus RTU)

Template: `SABLON.md`. Research date: 2026-12-13.
Only primary manufacturer documents were used. Each is listed once in the
"Sources" section at the end and referred to by its short tag (for example
[SIE-FB]). Page numbers are the printed page numbers of that document.
`UNVERIFIED` means that no primary source we read confirms the value. It must
be checked on the drive or in a newer manual before use.

Address convention used in this file:
- "Reg" is the manufacturer's register number as printed in the manual.
- "PDU" is the 0-based address that goes into the Modbus frame. This is the
  number the Pi controller must send.

---

## Recommendation (read this first)

| Family | Modbus RTU control at 50-100 ms realistic? | Main limits | EEPROM risk from cyclic writes |
|---|---|---|---|
| Siemens G120 / G120C (CU240E-2, CU250S-2, G120C USS/MB) | Yes. Use the process-data registers 40100/40101 (STW1/HSW) and 40110/40111 (ZSW1/HIW). | The 04/2014 fieldbus manual lists only FC03 (read) and FC06 (single-register write). STW1 and HSW therefore need 2 separate writes per cycle. FC16 support on newer firmware is UNVERIFIED. Baud up to 187500. p2040 (process-data timeout) is 100 ms by default: raise it. | None for STW1/HSW. They are process data, not parameters. Do not write parameter registers (402xx-405xx, for example ramp times 40322/40323) cyclically: if p0014 = 1 (buffer memory), continuous fieldbus parameter changes fill the non-volatile buffer (alarms A01066/A01067). |
| Siemens V20 | Yes. Same process-data registers (40100/40101/40110/40111). FC16 is supported, so STW+HSW can be written in one frame. | Baud up to 115200. Factory P2014 telegram-off time is 2000 ms (Cn011 default 100 ms). | Low. P0014[0] (store mode for USS/Modbus on RS485) is factory 0 = RAM. Keep it at 0. |
| Schneider ATV320 | Yes, but the bus is limited to **38.4 kbit/s max** (4.8/9.6/19.2/38.4). The Pi bus must drop from 115200 to 38400 for this drive. | FC23 (read/write multiple) with the communication scanner gives one transaction per cycle: write CMD+LFR, read ETA+RFR+... Modbus timeout `tto` min 0.1 s, factory 10 s. | Low. CMD/LFR are control/setpoint words. Configuration writes go to RAM until saved with CMI bit 1 or SCS. The EEPROM is rated for 100,000 writes, so never set CMI bit 1 cyclically. |
| Schneider ATV630 (ATV600) / ATV340 | Yes, same register model as ATV320. The ATV600 and ATV340 Modbus manuals also list only 4.8-38.4 kbit/s. | Same as ATV320. | Same as ATV320 (CMI bit 1, 100,000 writes). |
| Danfoss FC 302 / FC 102 / FC 280 | Yes. Use registers 2810/2811 (CTW/REF) and 2910/2911 (STW/MAV) with FC16/FC03. Baud up to 115200. | 8-35 Minimum Response Delay is 10 ms by default (adjustable). 8-03 Control Word Timeout Time min 0.1 s. FC 102 ramp minimum is 1.00 s. | Low. Parameter writes go to RAM unless coil 65 = 1. Coil 65 returns to Off after power cycle. CTW/REF are process data. |
| Danfoss FC 51 (Micro) | Possible but marginal: max 38400 baud, small feature set. | Same register model (FC series). FC 51 register specifics UNVERIFIED (only parameter list read). | Same as other Danfoss (coil 65); UNVERIFIED for FC 51 specifically. |

General notes for all families:
- None of the documents we read states a guaranteed slave response (turnaround) time. Siemens p2024[0] and V20 P2022 are only *maximum* processing times (factory 1000 ms). Danfoss 8-35 is a *minimum* response delay (factory 10 ms). **Real latency must be measured on site** with the Pi: log the request-to-response time over 10,000 cycles.
- Rough bus budget at 38400 8E1 (1 char = 11 bits = 0.286 ms): an FC16 2-register write (13 bytes) plus its echo (8 bytes) plus an FC03 3-register read (8 + 11 bytes) is about 40 chars, which is about 11.5 ms on the wire, plus 4 inter-frame gaps (about 4 ms), plus 2 drive turnarounds. This fits within a 50 ms cycle for one drive if the turnaround is below about 15 ms. At 115200 baud the wire time falls to about 4 ms.
- Process-data words (control word and reference) never touch EEPROM in any of these families. The EEPROM risk exists only if the controller writes *parameters* (ramp times, limits) cyclically. Write parameters once at commissioning, then save them once.
- Use the drive ramp as a safety slope limiter. Do not set it to 0: Siemens notes that 0 s "does not make sense" for V/f and sensorless control. Set it slightly faster than the controller ramp.
- Simplest profile choice: Siemens has one profile (STW1 = PROFIdrive-like; the sequence 0x047E then 0x047F is enough). Schneider: the **I/O profile is simpler** than CiA402 (bit 0 = run forward, no state machine). Danfoss: FC profile (0x047C run, 0x043C ramp stop).

---

### Siemens SINAMICS G120 / G120C / G120X (CU240B-2, CU240E-2, CU250S-2, G120C USS/MB)

Manual(s):
- [SIE-FB] SINAMICS G120, G120P, G120C, G120D, G110M Fieldbuses, Function Manual, edition 04/2014, FW V4.7, doc no. A5E34229197B AA, section 5.4 "Communication using Modbus RTU", pp. 94-104. URL: https://cache.industry.siemens.com/dl/files/275/109981275/att_1314024/v1/A6V10556730.pdf. Newer editions exist (04/2018 A5E34229197B AE; 11/2020); we did not read them. Check them for FC16 support.
- [SIE-G120C] SINAMICS G120C Operating Instructions, 09/2017, FW V4.7 SP9, A5E34263257B AF, section 6.6 "Drive control via Modbus RTU", pp. 194-196. URL: https://cache.industry.siemens.com/dl/files/317/109751317/att_931919/v1/G120C_op_instr_0917_en-US.pdf
- [SIE-G120X] SINAMICS G120X Operating Instructions, 03/2019, FW V1.0, A5E44751209B AB (used only for the parameter list: p1120/p1121, p1300, p1900, p0014). URL: https://cache.industry.siemens.com/dl/files/682/109766682/att_982202/v1/G120X_op_instr_0319_en-US.pdf

RS-485 physical:
- G120C: only the "G120C USS/MB" variant has the RS485 interface. It has a bus-termination switch and an address switch ([SIE-G120C] §4.9.1, p. 81). Connector pinout: UNVERIFIED (not extracted).
- CU240E-2 / CU250S-2: connector type and pinout UNVERIFIED.
- Bias: "Two 100 kΩ resistors are provided to polarize the receive and send cables". Max cable length 100 m ([SIE-FB] p. 94).
- Galvanic isolation: UNVERIFIED.

Protocol: Modbus RTU slave, up to 247 slaves ([SIE-FB] p. 94). Function codes: **FC03 read holding registers, FC06 write single register only** ([SIE-FB] §5.4.4, p. 101). Max 125 registers per FC03 read (exception 03 above that, [SIE-FB] Table 5-12, p. 101). FC16: not listed in this edition. UNVERIFIED for later firmware.

Addressing: holding registers 40001-40065 (MM436-compatible) and 40100-40522 ([SIE-FB] p. 98). PDU = Reg - 40001 (from the frame examples):
- Read 40110 + 40111: start address bytes `00 6D` = 109 ([SIE-FB] Table 5-13, p. 101).
- Write 40100: address bytes `00 63` = 99 ([SIE-FB] Table 5-16, p. 102).

Comm settings ([SIE-FB] pp. 95-98; [SIE-G120C] p. 194):
- p2030 = 2 (Modbus) is the fieldbus protocol selection.
- p2020 baud: 5 = 4800, 6 = 9600, **7 = 19200 (factory)**, 8 = 38400, 9 = 57600, 10 = 76800, 11 = 93750, **12 = 115200**, 13 = 187500 (max).
- p2031 parity: 0 = none, 1 = odd, **2 = even (factory)**. Stop-bit setting: UNVERIFIED (not listed).
- p2021 address: 1-247, factory 1. Active only if the address switches are all OFF/0. "A change only becomes effective after the inverter power supply has been switched off and switched on again" ([SIE-G120C] p. 194; [SIE-FB] p. 96).
- p2024[0] max telegram processing time (G120C factory 1000 ms). p2024[1] character delay. p2024[2] inter-telegram delay (factory 0 = automatic from baud). Above 19200 baud the minimum pause is 1.75 ms ([SIE-FB] Table 5-10, p. 98).
- Power-cycle needed after changing protocol or address: yes for the address (above). For p2030/p2020 a power cycle is UNVERIFIED but recommended.

Panel steps BEFORE Modbus works ([SIE-FB] p. 95):
1. p0015 = 21 ("USS Fieldbus" default setting; activates the RS485 fieldbus as command and setpoint source).
2. p2030 = 2 (Modbus).
3. p2021 = address (or use the DIP switches).
4. p2020, p2031 = baud and parity.
5. p2040 = timeout (see below).
6. Save: p0971 = 1 (RAM to EEPROM) ([SIE-G120C] p. 194 area; save procedure in [SIE-G120X] p0971).
7. Power cycle.

Command source = Modbus: p0015 = 21 macro (above). The macro interconnects STW1 bits (p0840 = r2090.0 and so on, [SIE-FB] p. 20). Per-bit BICO details are in the list manual: UNVERIFIED here.

Reference source = Modbus: set by the same p0015 = 21 macro. The exact BICO for the main setpoint (p1070 = r2050[1]) is UNVERIFIED.

Control word STW1 = Reg 40100 (PDU 99), R/W ([SIE-FB] Table 5-11, p. 99). Bits ([SIE-FB] pp. 19-20; [SIE-G120C] pp. 194-195):
- bit 0: ON/OFF1 (0 = ramp stop p1121).
- bit 1: OFF2 (0 = coast).
- bit 2: OFF3 (0 = quick stop p1135).
- bit 3: enable operation.
- bit 4: RFG enable.
- bit 5: RFG start.
- bit 6: setpoint enable.
- bit 7: fault acknowledge on the 0 to 1 edge.
- bit 10: **control via PLC; must be 1 or the inverter ignores the bus process data**.
- bit 11: direction reversal.
- bits 13/14: MOP up/down.

Command values derived from the bit table (Siemens example uses 047E hex, [SIE-FB] p. 174):
- READY/OFF1 = `0x047E`. Send it first after power-up or fault so the drive leaves "switch-on inhibit".
- **RUN FWD = `0x047F`**.
- **STOP (ramp, OFF1) = `0x047E`**.
- Coast stop (OFF2) = `0x047C`.
- **Fault RESET = `0x04FE`** (bit 7 rising edge while bit 0 = 0), then back to `0x047E`.
- No CiA402 state machine. The only sequence is: after a fault or power-up send OFF1 (bit 0 = 0) before ON ([SIE-FB] ZSW1 bit 6 "closing lockout", p. 21).

Frequency reference: HSW = Reg 40101 (PDU 100) ([SIE-FB] p. 99). Signed 16-bit, **0x4000 (16384) = 100 % = p2000** reference speed, in **rpm** ([SIE-FB] Appendix A.2 Table A-1, p. 173; Modbus Reg 40324 = p2000, R/W, rpm, [SIE-FB] p. 99). Formula: HSW = n_set[rpm] / p2000 × 16384. For a 4-pole 50 Hz motor, setting p2000 = 1500 rpm makes 0x4000 equal 50 Hz synchronous. The setpoint is limited by p1082 (max speed).

Status word ZSW1 = Reg 40110 (PDU 109), R ([SIE-FB] pp. 21, 99):
- bit 0: ready to switch on.
- bit 1: ready.
- **bit 2: operation enabled (running)**.
- **bit 3: fault active**.
- bit 4: OFF2 inactive.
- bit 5: OFF3 inactive.
- bit 6: switch-on inhibit.
- bit 7: alarm.
- **bit 8: speed deviation within tolerance (at speed)**.
- bit 9: master control requested.
- bit 10: comparison speed reached.
- bit 11: I/M/P limit.
- bit 14: rotation direction.

HIW = Reg 40111, same 0x4000 = p2000 scaling.

Monitors ([SIE-FB] Table 5-11, pp. 99-100):

| Value | Reg (PDU) | Parameter | Unit | Scaling |
|---|---|---|---|---|
| Output frequency | 40342 (341) | r0024 | Hz | ×100 (0.01 Hz), signed |
| DC-link voltage | 40344 (343) | r0026 | V | ×1 |
| Output current | 40345 (344) | r0027 | A | ×100; **range 0-163.83 A**, enough for lift sizes |
| Fault number, index 0..7 | 40400-40407 | r0947[0..7] | | |
| Alarm | 40408 | r2110[0] | | |
| Parameter-access error code | 40499 | | | |

Fault list: in the Control Unit list manual or operating instructions ("Alarms, faults and system messages"). Not extracted.

Fault reset method: STW1 bit 7 rising edge (`0x04FE`, then `0x047E`).

Comm-loss protection: p2040 fieldbus monitoring time, **factory 100 ms**, range 0-1999999 ms; 0 = off. On expiry the drive trips with **F01910**. The timeout counts only accesses to process data 40100/40101/40110/40111, not parameter registers ([SIE-FB] pp. 96, 104). Recommended: p2040 = 300-500 ms (3-5 × cycle) and make every cycle read/write the process-data registers. F01910 fault reaction (OFF2 or OFF3): UNVERIFIED.

Ramps: p1120 ramp-up, p1121 ramp-down, unit s, range **0.000-999999 s** ([SIE-G120X] parameter list, p. 509). Siemens note: a 0 s ramp-up "does not make sense" for U/f and sensorless vector control. Modbus Reg 40322/40323 = p1120/p1121 (×100, s) ([SIE-FB] p. 99).

Stop mode: selected by the control-word bit used: OFF1 (bit 0) = ramp p1121; OFF2 (bit 1) = coast; OFF3 (bit 2) = p1135 quick ramp ([SIE-FB] p. 20).

Control mode: p1300: 0 = U/f linear (factory 0), 20 = speed control without encoder ([SIE-G120X] p1300 list, Min 0 Max 20). The other values (2 = U/f parabolic and so on) are UNVERIFIED here. Recommended for a hydraulic pump: 0 (U/f linear), or 20 if the pump needs high starting torque at low Hz.

Motor nameplate (parameter numbers per the [SIE-G120X] parameter list; Modbus access to these is NOT in the 402xx map, so set them via BOP/STARTUP or USS/acyclic):
- p0304 voltage V.
- p0305 current A.
- p0307 power kW.
- p0310 frequency Hz.
- p0311 speed rpm.
- Poles: derived, not a direct parameter.

Motor ID: p1900 = 2 (standstill identification only), executed at the next ON command ([SIE-G120X] p1900).

Parameter save: Modbus parameter writes go to RAM; save with p0971 = 1 ([SIE-G120C] p. 194 area; [SIE-G120X] p0971). With p0014 = 1 (buffer memory), changes are also written to a non-volatile buffer, and continuous fieldbus writes raise A01066 (70 % full) and A01067 (100 % full) ([SIE-G120X] alarm list, p. ~798). Keep p0014 = 0. Default value of p0014 on CU240E-2: UNVERIFIED.

Quirks:
- Unit switchover is not permitted with Modbus ([SIE-FB] p. 94).
- Invalid read requests return exception 02, or a telegram with all values 0 for reserved registers ([SIE-FB] Table 5-12).
- Writing a read-only register gives exception 04. The detailed cause is in 40499 ([SIE-FB] p. 102).
- On a parity/CRC error there is no response ([SIE-FB] p. 103).
- STW1 bit 10 must be 1.
- G120X Modbus register map and FC16 support: UNVERIFIED (G120X op-instr 03/2019 has no Modbus chapter; see the Siemens application example 109770380 "G120XA Modbus communication with S7-1200").

Confidence: **medium-high** for G120/G120C register map and STW1/ZSW1. Lower for G120X. Check on site:
- firmware version and whether FC16 is accepted;
- actual turnaround time;
- p0014 value;
- the F01910 reaction;
- the HSW sign and scale (send 0x2000 and expect 50 % of p2000).

---

### Siemens SINAMICS V20

Manual(s): [SIE-V20] SINAMICS V20 Inverter Operating Instructions, 01/2018, doc no. A5E34559884-009, section 7.2 "MODBUS communication", pp. 173-181; parameter list chapter 8. URL: https://cache.industry.siemens.com/dl/files/193/109756193/att_942991/v1/V20_op_instr_0118_en-US.pdf. A newer revision -015 (05/2022) exists; we did not read it.

RS-485 physical:
- Control terminals P+ (RS485 P+) and N- (RS485 N-), with 0V as common reference ([SIE-V20] terminal table, p. 44).
- No built-in termination is documented. Siemens says to fit a 120 Ω resistor at one end and a termination network (1.5 kΩ 10V to P+, 120 Ω P+ to N-, 470 Ω N- to 0V) at the other end ([SIE-V20] p. 169).
- Isolation: UNVERIFIED.

Protocol: Modbus RTU. **FC3, FC6, FC16 only** ([SIE-V20] pp. 174-175). Max 125 registers per read, 123 per write (exception 03, p. 175). Broadcast address 0 is supported for writes (p. 173).

Addressing: the mapping table gives both numbers: PDU = Reg - 40001 ([SIE-V20] mapping table, pp. 177-180):
- 40100 STW is PDU 99.
- 40110 ZSW is PDU 109.

Comm settings ([SIE-V20] p. 176; parameter list p. 266):
- P2023 RS485 protocol: **2 = Modbus** (factory 1 = USS). "After changing P2023, powercycle the inverter." If P2023 is changed via the bus, save it with P0971.
- P2010[0] baud: 6 = 9600 (factory), 7 = 19200, 8 = 38400, 9 = 57600, 10 = 76800, 11 = 93750, **12 = 115200 (max)**.
- P2021 Modbus address: 1-247, factory 1.
- P2034 parity: 0 none, 1 odd, 2 even.
- P2035 stop bits: 1 or 2.
- P2022 Modbus reply timeout: 0-10000 ms, factory 1000.
- P2010/P2021/P2023 keep their values after a factory reset (p. 176).

Panel steps BEFORE Modbus works: easiest is connection macro **Cn011 "MODBUS RTU control"** in quick commissioning. It sets P0700 = 5, P1000 = 5, P2023 = 2, P2010 = 6 (9600), P2021 = 1, P2022 = 1000, P2014 = 100, P2034 = 2, P2035 = 1 ([SIE-V20] §5.5.1.3, pp. 75-76). Then adjust P2010 (for example 12 = 115200) and power cycle.

Command source = Modbus: P0700 = 5 (USS/MODBUS on RS485) ([SIE-V20] p. 176).

Reference source = Modbus: P1000 = 5 ([SIE-V20] Cn011 table, p. 75).

Control word STW = Reg 40100 (PDU 99), R/W. Bits per r0054 "active control word 1" ([SIE-V20] p. 194):
- bit 0: ON/OFF1.
- bit 1: OFF2 (no coast).
- bit 2: OFF3 (no fast stop).
- bit 3: pulse enable.
- bit 4: RFG enable.
- bit 5: RFG start.
- bit 6: setpoint enable.
- bit 7: fault acknowledge.
- bits 8/9: JOG.
- bit 10: control from PLC.
- bit 11: reverse.
- bits 13/14: MOP.

Same layout as G120, so:
- RUN FWD = `0x047F` (derived).
- STOP ramp = `0x047E`.
- RESET = `0x04FE` then `0x047E`.
- Values derived from the bit list, not printed in the manual: confirm on site.

Frequency reference: HSW = Reg 40101 (PDU 100). Normalization 4000 hex = 100 % ([SIE-V20] p. ~186 "Scaling") of **P2000 reference frequency (Hz)**. Modbus Reg 40324 = P2000 (×100, Hz) ([SIE-V20] p. 178). HSW = f[Hz] / P2000 × 16384.

Status word ZSW = Reg 40110 (PDU 109). Bits per r0052 ([SIE-V20] p. 193):
- bit 0: inverter ready.
- bit 1: ready to run.
- **bit 2: running**.
- **bit 3: fault active**.
- bit 4: OFF2 active (0).
- bit 5: OFF3 active (0).
- bit 6: ON inhibit.
- bit 7: warning.
- **bit 8: deviation setpoint/actual (0 = deviation, so 1 = at speed)**.
- bit 9: PZD control.
- bit 10: f_act ≥ P1082.
- bit 11: current limit (inverted).
- bit 12: brake open.

HIW = 40111.

Monitors ([SIE-V20] pp. 178-180):

| Value | Reg | Parameter | Scaling |
|---|---|---|---|
| Output frequency | 40342 | r0024 | Hz ×100 |
| DC bus voltage | 40344 | r0026 | V ×1 |
| Current filtered | 40345 | r0027 | A ×100 |
| Current unfiltered | 40350 | r0068 | A ×100 |
| Faults 1-8 | 40400-40407 | r0947[0..7] | |
| Warning | 40408 | r2110 | |

Fault list: [SIE-V20] fault chapter (not extracted).

Fault reset method: STW bit 7 rising edge. Register 40007 "Fault acknowledgement" (STW:7) is an alternative ([SIE-V20] p. 177).

Comm-loss protection: P2014[0] USS/MODBUS telegram off time (ms). 0 = no fault. Factory 2000, Cn011 default 100 ([SIE-V20] pp. 75, 176). On expiry the drive trips with **F72**, but only after process data has been received once since start-up ([SIE-V20] p. 181). Recommended: 300-500 ms.

Ramps: P1120 / P1121, s, range **0.00-650.00 s**, factory 10.00 ([SIE-V20] p. 102). Modbus Reg 40322/40323 (×100) ([SIE-V20] p. 178).

Stop mode: as G120: OFF1 = ramp, OFF2 = coast, OFF3 = P1135.

Control mode: P1300: 0 = linear V/f (factory), 1 = V/f with FCC, 4/7 = V/f Eco modes ([SIE-V20] Cn/AP tables pp. 76-77 and p. 113). V20 is V/f only (no sensorless vector found in the manual: UNVERIFIED claim). Recommended: 0 or 1.

Motor nameplate: P0304 voltage V, P0305 current A, P0307 power kW, P0308 cos φ, P0310 frequency Hz, P0311 speed rpm ([SIE-V20] quick-commissioning table, pp. 63-64). Modbus access to these: UNVERIFIED (not in the 400xx map; use the parameter channel 40550-40559, p. 180).

Motor ID: P1900 = 2 (identification of all parameters at standstill) ([SIE-V20] p. 64).

Parameter save: **P0014[0] store mode for USS/Modbus on RS485: 0 = volatile RAM (factory), 1 = EEPROM** ([SIE-V20] P0014, p. 190). Writing P0014 interrupts communication briefly. P0971 saves RAM to EEPROM.

Quirks:
- A FC16 frame with one bad register still writes the valid ones but returns an exception (p. 175).
- No response on CRC/parity error.
- BICO registers (40200...) accept only 0/1 and overwrite the BICO link (p. 181).

Confidence: **medium-high**. Check on site: STW command values, HSW scaling vs P2000, P0014 value, turnaround time.

---

### Schneider Electric Altivar Machine ATV320

Manual(s):
- [SE-320MB] Altivar Machine 320 Modbus Serial Link Manual, NVE41308, 04/2016, rev 01 (file ATV320_Modbus_manual_EN_NVE41308_01.pdf). URL: https://www.se.com/us/en/download/document/NVE41308 (download mirror used: https://download.schneider-electric.com/files?p_Doc_Ref=NVE41308)
- [SE-320CP] ATV320 Communication Parameters, NVE41316, V3.5 (xlsx: sheets Parameters / Enumerations / Registers). URL: https://download.schneider-electric.com/files?p_Doc_Ref=NVE41316
- [SE-FAQ320] Schneider FAQ FA376400 (ATV320 does not store parameters written via communication; CMI bit 1). URL: https://www.se.com/ar/es/faqs/FA376400
- Programming manual NVE41295 was **not read** (newer revision 04/2025 exists). Items that point to it are UNVERIFIED.

RS-485 physical:
- RJ45 on the drive: pin 4 = D1, pin 5 = D0, pin 7 = VP 10 Vdc, pin 8 = Common; pins 1-3 and 6 not used ([SE-320MB] p. 26).
- Line terminator per Modbus spec: 120 Ω 0.25 W in series with 1 nF ([SE-320MB] p. 27).
- Built-in termination: none documented, so UNVERIFIED.
- Isolation: UNVERIFIED.
- D1/D0 naming follows Modbus.org: D1 = B/+, D0 = A/-. Swap if no response.

Protocol: Modbus RTU. FC03 (max 63 words), FC06, FC16 (max 61 words), **FC23 read/write multiple (max 20 W + 20 R)**, FC43/14 device ID, FC08 diagnostics ([SE-320MB] pp. 18-22). Broadcast address 0 accepted without reply (p. 17).

Addressing: **PDU = logical address as printed (no offset)**:
- Read W3102...W3105 uses start `0C1E` hex = 3102 ([SE-320MB] p. 19).
- Write ACC W9001 uses `2329` hex = 9001 (p. 19).

Comm settings ([SE-320MB] pp. 31-33; [SE-320CP]):
- Add (6001): OFF/1-247, factory OFF.
- tbr (6003): **24 = 4800, 28 = 9600, 32 = 19200 (factory), 36 = 38400. Max 38.4 kbit/s.**
- tFO (6004): 2 = 8O1, **3 = 8E1 (factory)**, 4 = 8N1, 5 = 8N2.
- tto (6005): 0.1-30.0 s, factory 10.0 s.
- "The modification of communication parameters is taken into account after a power cycle of the drive" (p. 31).

Panel steps BEFORE Modbus works ([SE-320MB] pp. 60, 69-70):
1. Optional factory reset (FCS).
2. COM- / Md1-: Add = address, tbr = 38.4 kbit/s, tFO = 8E1 (or match the bus).
3. Choose the profile (below).
4. Set tto and SLL (comm-loss).
5. Power cycle.

Profile choice: **use the I/O profile; it is the simplest** (bit 0 of CMD = run forward, the drive starts as soon as the run bit is set; [SE-320MB] p. 40). CiA402 needs a state-machine sequence (below).

Command source = Modbus:
- I/O profile: CHCF (8401) = 3 [I/O profile]; CD1 (8423) = 10 [Modbus]; CCS = CD1 ([SE-320MB] p. 69; enum values from [SE-320CP]).
- CiA402 combined: CHCF = 1 [SIM] (factory) and Fr1 = Mdb ([SE-320MB] p. 70).

Reference source = Modbus: Fr1 (8413) = 164 [Modbus/MDB] ([SE-320CP] PSA list; [SE-320MB] p. 60).

Control word CMD = **8501** (16#2135), R/W ([SE-320CP]).
- I/O profile, 2-wire (TCC = 2C):
  - bit 0 = forward (fixed).
  - bits 1-15 assignable (Cd01...Cd15; for example rrS = Cd01 reverse, rSF = Cd07 fault reset; [SE-320MB] p. 69).
  - **RUN FWD = 0x0001**.
  - **STOP = 0x0000** (stop per Stt, factory ramp).
  - **RESET = 0x0080** (rising edge; requires rSF (7124) = [CD07] = 167 ([SE-320CP] PSLIN list)).
- CiA402 ([SE-320MB] p. 46):
  - bit 0 switch on, bit 1 enable voltage, bit 2 quick stop (0 = active), bit 3 enable operation, bit 7 fault reset (edge), bit 8 halt, bit 11 = reverse by default.
  - Sequence: **0x0006 Shutdown**; wait for ETA & 0x006F = 0x0021 (ready to switch on), then **0x000F Enable operation** (direct 0x0006 → 0x000F is allowed, p. 52). Run = 0x000F with LFR ≠ 0.
  - Stop: 0x0007 (Disable operation; reaction per dOtd) or **0x010F halt** (ramp per Stt, stays enabled).
  - Quick stop 0x0002. Disable voltage 0x0000. **Fault reset 0x0080**.
  - In CiA402 the reference AND the command must each be written at least once before transition to state 5 ([SE-320MB] p. 78).

Frequency reference: **LFR = 8502** (16#2136), INT16, **0.1 Hz**, -599.0...599.0 Hz ([SE-320CP]). Alternative CMI (8504) bit 9 = 1 makes LFR/RFR "32767 = tFr" ([SE-320CP] Registers). LFRD (8602) = speed reference in rpm. 100 % is not used with LFR (absolute 0.1 Hz). Limits: HSP (3104) / LSP (3105), 0.1 Hz; tFr (3103) max output frequency.

Status word ETA = **3201** (16#0C81), R ([SE-320CP]; [SE-320MB] pp. 49, 79):
- bit 0: ready to switch on.
- bit 1: switched on.
- **bit 2: operation enabled (running)**.
- **bit 3: fault**.
- bit 4: voltage enabled.
- bit 5: quick stop (0 = active).
- bit 6: switch-on disabled.
- bit 7: warning.
- bit 9: remote (command via fieldbus).
- **bit 10: target reference reached (at speed)**.
- bit 11: reference outside LSP/HSP.
- bit 14: STOP key.
- bit 15: direction.

ETA masked with 0x006F: 0x0021 ready, 0x0023 switched on, 0x0027 running, 0x0008 fault ([SE-320MB] p. 49).

Monitors ([SE-320CP]):

| Value | Address | Unit |
|---|---|---|
| Output frequency RFR | 3202 | 0.1 Hz, INT16 |
| Motor current LCR | 3204 | 0.1 A |
| Mains voltage ULN | 3207 | 0.1 V |
| Motor voltage UOP | 3208 | 1 V |
| Drive thermal THD | 3209 | % |
| Last fault LFT | 7121 | enumeration; 61 entries in [SE-320CP] "Enumerations" list LFT, for example 5 = SLF1 Modbus com fault |
| CiA402 fault code ERRD | 8606 | |
| Fault history DP0/DP1 | 7200 / 7201 | |

DC bus voltage: **no DC-bus monitor found in NVE41316 for ATV320**, so UNVERIFIED / possibly not available.

Fault reset method: I/O profile: CMD bit assigned to rSF (Cd07, 0x0080). CiA402: CMD bit 7 edge (0x0080). The cause must be cleared first.

Comm-loss protection ([SE-320MB] pp. 66, 80): tto (6005) 0.1-30 s. SLF1 fault when no Modbus request is addressed to the drive for tto. Reaction SLL (7010): 1 = freewheel (factory), 6 = ramp stop, 7 = fast stop, 4 = fallback speed LFF, 5 = keep speed, 0 = ignore (Schneider warning: commissioning only) ([SE-320CP] ECFG list). Recommended: tto = 0.5 s, SLL = 1 (freewheel, latch fault) or 6 (ramp).

Ramps: ACC (9001) / DEC (9002), UINT 0-9999 in units set by INR (9020): 0 = 0.01 s, **1 = 0.1 s (factory)**, 2 = 1 s. Factory ACC = DEC = 30 (3.0 s) ([SE-320CP]). Minimum per the range is 0, which is UNVERIFIED as accepted. The programming manual may enforce a lower limit; recommend ≥ 0.1 s.

Stop mode: Stt (11201): 0 = ramp (RMP, factory), 1 = fast, 2 = freewheel, 3 = DC injection ([SE-320CP]).

Control mode: Ctt (9607): 0 = SVC V (sensorless flux vector), 3 = Standard, 4 = V/F 5 pts, 6 = V/F quadratic, 7 = energy saving, 5 = sync motor ([SE-320CP] CTT list). Recommended for the pump: 3 (Standard) or 0 (SVC V) for high starting torque.

Motor nameplate ([SE-320CP]; all R/WS = write only when stopped):
- bFr (3015): standard frequency 50/60 Hz.
- UnS (9601): voltage, 1 V.
- nCr (9603): current, 0.1 A.
- FrS (9602): frequency, 0.1 Hz.
- nSP (9604): speed, 1 rpm.
- nPr (9613): power, unit per programming manual, UNVERIFIED (0.01 kW or 0.1 kW).
- COS (9606): cos φ, 0.01.
- Poles: not a parameter.

Auto-tune: tUn (9608) = 1 [Do tune] (2 = erase). The drive must be in "Operation enabled" for tuning in CiA402 ([SE-320MB] p. 43). Stationary by nature: UNVERIFIED.

Parameter save: writes go to RAM. Save with **CMI (8504) bit 1** (auto-clears; only when stopped) or SCS (8001). **EEPROM life 100,000 write operations**, so never set bit 1 cyclically ([SE-320CP] Registers/CMI; [SE-FAQ320]).

Quirks:
- **Max 38.4 kbit/s.**
- Communication parameter changes need a power cycle.
- The communication scanner (nCA1..8 at 12721..., nMA1..8 at 12701...; values at nC1 12761... and nM1 12741...) maps CMD + LFRD by default. With FC23 one transaction can write 12761 (CMD) + 12762 (LFRD, **rpm**) and read 12741 (ETA) + 12742 (RFRD) ([SE-320MB] pp. 34-37, 63). To use Hz, set nCA2 = 8502 (LFR) instead of LFRD.
- R/WS parameters written in state 4 force state 2 ([SE-320CP] Instructions).
- Forced local mode disables the channel.

Confidence: **medium-high** (two Schneider primary docs agree). Check on site:
- 38.4 k limit on your firmware;
- D0/D1 polarity;
- ACC minimum;
- nPr unit;
- turnaround time.

---

### Schneider Electric Altivar Process ATV630 (ATV600) and Altivar Machine ATV340

Manual(s):
- [SE-600MB] Altivar Process Modbus Serial Link Manual (Embedded), EAV64325, 11/2014, rev 01. URL: https://download.schneider-electric.com/files?p_Doc_Ref=EAV64325
- [SE-600CP] ATV600 Communication Parameters, EAV64332, V4.6 (xlsx). URL: https://download.schneider-electric.com/files?p_Doc_Ref=EAV64332
- [SE-340MB] Altivar Machine ATV340 Modbus Serial Line Manual, NVE61654, 06/2016, rev 01. URL: https://download.schneider-electric.com/files?p_Doc_Ref=NVE61654
- [SE-340CP] ATV340 Communication Parameters, NVE61728, V4.6 (xlsx). URL: https://download.schneider-electric.com/files?p_Doc_Ref=NVE61728
- [SE-FAQ630] FAQ FA293779 "Why does the ATV630 drive not save parameters when programmed over Modbus RTU?". URL: https://www.se.com/uk/en/faqs/FA293779/

The register model is identical to ATV320. Same addresses for CMD 8501, LFR 8502, CMI 8504, ETA 3201, RFR 3202, LCR 3204, LFT 7121, ACC 9001, DEC 9002, INR 9020, Stt 11201, SLL 7010, Add 6001, tbr 6003, tFO 6004, tto 6005, Fr1 8413, CHCF 8401, Cd1 8423, tUn 9608, Ctt 9607, UnS 9601, FrS 9602, nCr 9603, nSP 9604, nPr 9613 ([SE-600CP], [SE-340CP]). Differences:

- RS-485 physical: RJ45, same pinout (4 = D1, 5 = D0, 7 = VP 10 V, 8 = Common) ([SE-600MB] p. 45; [SE-340MB] RJ45 table). The ATV600 port is labelled "Modbus VP12S" on the control board (Schneider FAQ FA294734, not read in full).
- Function codes: same list (FC03 63 words, FC06, FC16 61 words, FC23 20/20, FC43, FC08) ([SE-600MB] p. 36; [SE-340MB]).
- Baud: tbr 24/28/32/36 = **4.8 / 9.6 / 19.2 (factory) / 38.4 kbit/s** in both Modbus manuals ([SE-600MB] p. 53; [SE-340MB] p. 32). The xlsx enumeration list "TBR" is a shared list with values up to 100 Mbps, so it does **not** prove that higher rates work. Above 38.4 k: UNVERIFIED (newer firmware may add 57.6/115.2 k; check the drive menu).
- LFR (8502): "-5000...5000" (ATV600) / "-5990...5990" (ATV340), unit "refer to programming manual". The CMI bit 9 description says LFR/RFR are 0.1 Hz when bit 9 = 0 ([SE-600CP] Registers), so **0.1 Hz**.
- LCR (3204) unit: "refer to programming manual" (likely 0.1 A on small ratings), so UNVERIFIED.
- **DC bus voltage VBUS = 3243 (16#0CAB), 0.1 V**, R ([SE-600CP], [SE-340CP]).
- Ctt (9607): ATV600: 3 = U/F VC Standard, 4 = U/F VC 5pts, **6 = U/F VC Quadratic (factory)**, 10 = SYN_U VC, 11 = U/F VC energy saving, 12 = reluctance ([SE-600CP]). ATV340 factory = Sensorless flux vector V (VVC) ([SE-340CP]). Hydraulic pump = **constant torque**, so on ATV630 change Ctt from UFQ (quadratic) to **3 = Standard**.
- ACC/DEC factory 100 (10.0 s) on ATV600, 30 on ATV340. INR same (factory 0.1 s).
- SLL enumeration identical (1 = freewheel factory; [SE-600CP]).
- Save: CMI bit 1, EEPROM 100,000 writes, only when not in "Operation enabled" ([SE-600CP] Registers; [SE-FAQ630]).
- Fault list: LFT enumeration in the xlsx "Enumerations" sheet.
- Profiles and CMD/ETA bits: identical (I/O profile simplest; CiA402 0x0006 → 0x000F, halt 0x010F, reset 0x0080) ([SE-600MB] profile chapter, pp. 18-33).

Confidence: **medium** (same structure as ATV320, confirmed by the xlsx). Check on site: firmware baud options, LCR and nPr units, Ctt on ATV630.

---

### Danfoss VLT AutomationDrive FC 302 (also FC 301)

Manual(s):
- [DAN-MB] Danfoss Modbus RTU Operating Instructions, MG92B102 (asset AQ361181101347en-000101), for FC Series. URL: https://assets.danfoss.com/documents/271338/AQ361181101347en-000101.pdf. Cited by section number (§).
- [DAN-302PG] VLT AutomationDrive FC 301/FC 302 Programming Guide, SW 9.5x / 48.96, AU275636650261en-003201 / 130R0334, 2024.09. URL: https://assets.danfoss.com/documents/431896/AU275636650261en-003201.pdf

RS-485 physical:
- Control terminals **68 = P (TX+/RX+), 69 = N (TX-/RX-)**. Terminal 61 is the cable screen/common ([DAN-MB] §3.1.3).
- **Built-in termination: switch S801 (BUS TER.) "On"** ([DAN-MB] §3.1.4).
- Isolation: galvanically isolated (PELV) is stated for FC 280 (below). For FC 302: UNVERIFIED.

Protocol: Modbus RTU. FC 01 read coils, 03 read holding, 05 write coil, 06 write register, 0F write coils, 10 (16) write multiple registers, 0B comm event counter, 11 report slave ID, 08 diagnostics ([DAN-MB] §4.1.10).

Addressing:
- **Holding register = parameter number × 10; PDU = that − 1**. Example: 3-41 Ramp 1 Up Time = register 3410, sent as **PDU 3409 (0x0D51)**. Example: 1-00 = register 1000, PDU 999 (0x03E7) ([DAN-MB] §4.1.13, §6.1.5).
- 32-bit parameters use 2 registers, high word first ([DAN-MB] §4.1.18).
- Array index: write register 9 (PDU 8) first; it resets to 0 at power cycle ([DAN-MB] §4.1.15).
- Coils: coil n = PDU n−1.

Comm settings ([DAN-302PG] pp. 332-333):
- 8-30 Protocol: **[2] Modbus RTU** ("not effective until after powering off").
- 8-31 Address: 1-247.
- 8-32 Baud: [0] 2400, [1] 4800, [2] 9600, [3] 19200, [4] 38400, [5] 57600, [6] 76800, **[7] 115200**.
- 8-33: [0] even 1 stop (factory), [1] odd 1, [2] none 1, [3] none 2.
- 8-35 Minimum Response Delay: **10 ms factory**, range 1-10000 ms.
- 8-36 Max Response Delay: 11-10001 ms.
- Above 19200 baud the 3.5-char gap becomes 1.75 ms ([DAN-MB] §4.1.2).

Panel steps BEFORE Modbus works:
1. 8-30 = [2], 8-31, 8-32 = [7], 8-33 = [0]. Power cycle.
2. 8-01 Control Site = [2] Controlword only (or [0] Digital and ctrl. word) ([DAN-302PG] p. 315).
3. 8-02 Control Word Source = [1] FC RS485 ([DAN-302PG] p. 315).
4. 8-10 Control Word Profile = [0] FC profile ([DAN-302PG] 8-10).
5. 8-03/8-04 timeout (below).
6. 5-12 Terminal 27 default is "Coast inverse" ([DAN-302PG] p. 220): either jumper 12-27 or set 5-12 = [0] No operation. Terminal 37 (STO) needs 24 V or the drive will not run (common Danfoss requirement; UNVERIFIED in the docs read).
7. 8-42 PCD write config: [0] = 16-85 CTW and [1] = 16-86 REF are fixed. 8-43 PCD read config: [0] = 16-03 STW and [1] = 16-05 MAV are fixed; add 1613 Frequency, 1614 Motor current, 1630 DC link ([DAN-MB] §5.2.2-5.2.3).

Command source = Modbus: 8-01 = [2] and 8-02 = [1]. With 8-01 = [0] Digital and ctrl. word, 8-50...8-56 merge the terminals and the bus (factory "Logic OR") ([DAN-MB] §8.1.5).

Reference source = Modbus: the bus reference is written to REF (register 2811 or 50010). To avoid adding analog references, set 3-15/3-16/3-17 Reference Resource to [0] No function ([DAN-302PG] p. 151: the sum of resources = actual reference). Whether the bus reference is always summed independently of 3-15: UNVERIFIED (3-15 also offers [11] Local Bus Reference).

Control word CTW (FC profile): **Reg 2810 = PDU 2809** (recommended by Danfoss), or Reg 50000 = PDU 49999, or coils 1-16 ([DAN-MB] §4.1.12, §5.1). Bits ([DAN-MB] §7.1, Table 4.4):
- 0/1: preset reference select.
- 2: DC brake (1 = ramp).
- 3: coast (1 = no coast).
- 4: quick stop (1 = ramp).
- 5: hold frequency (1 = use ramp).
- **6: ramp stop (0) / start (1)**.
- **7: reset on rising edge**.
- 8: jog.
- 9: ramp 1/2.
- **10: data valid (must be 1)**.
- 11/12: relays.
- 13: setup.
- 15: reverse.

Values derived from the table:
- **RUN FWD = 0x047C**.
- **STOP ramp = 0x043C**.
- Coast = 0x0474.
- Quick stop = 0x046C.
- **RESET = 0x04FC → 0x047C** (or 0x043C → 0x04BC for reset while stopped).

No state machine.

Frequency reference: **REF Reg 2811 = PDU 2810** (or 50010 = PDU 50009, or coils 17-32). Signed 16-bit, **0x4000 (16384) = 100 %**. With 3-00 Reference Range = [0] Min-Max: 0..0x4000 maps 3-02 Min ref .. 3-03 Max ref. With [1] -Max..+Max: 0xC000..0x4000 = -100 %..+100 % ([DAN-MB] §7.1.3). 100 % is defined by **3-03 Maximum Reference** (unit follows 1-00 / 0-02, for example Hz) ([DAN-302PG] p. 146).

Status word STW: **Reg 2910 = PDU 2909** (or 50200, or coils 33-48). Bits ([DAN-MB] Table 4.5):
- 0: control ready.
- 1: drive ready.
- 2: enable (no coast).
- **3: trip**.
- 4: error (no trip).
- 6: triplock.
- 7: warning.
- **8: speed = reference**.
- 9: bus control.
- 10: frequency limit OK.
- **11: in operation (running)**.
- 12: stopped/autostart.
- 13: voltage exceeded.
- 14: torque exceeded.
- 15: timer exceeded.

MAV = Reg 2911 (PDU 2910), same 0x4000 scaling.

Monitors (direct parameter registers = par × 10):
- 16-13 Frequency: reg 16130, 0.1 Hz (conv. index -1), Uint16 ([DAN-302PG] p. 558).
- 16-14 Motor current: reg 16140-16141, Int32, 0.01 A (conv. -2) ([DAN-302PG] p. 558). Note: 1.3 s filtered.
- 16-30 DC link voltage: reg 16300, 1 V ([DAN-302PG] p. 561).
- 16-90 Alarm word: reg 16900, Uint32, hex bits ([DAN-302PG] p. 573).
- 15-30 Fault Log: Error Code: reg 15300, array [10] via index register 9 ([DAN-302PG] p. 547). Fault codes are in the "Troubleshooting" chapter.
- Better: map 1613 / 1614 / 1630 / 1690 into 8-43 and read 2910..2915 in one FC03.

Fault reset method: CTW bit 7 rising edge ([DAN-MB] §7.1). Trip-lock alarms need a power cycle.

Comm-loss protection ([DAN-302PG] p. 316):
- 8-03 Control Word Timeout Time: 0.1-18000 s.
- 8-04 Control Word Timeout Function: [0] Off, [1] Freeze output, [2] Stop (auto restart), [3] Jogging, [4] Max speed, **[5] Stop and trip**, [6] Qstop and trip, ...
- Recommended: 8-03 = 0.5 s, 8-04 = [5] Stop and trip (do NOT use [2]/[1]/[4] for a lift).

Ramps: 3-41 / 3-42 Ramp 1 Up/Down, **0.01-3600 s**, conv. index -2 (0.01 s), Uint32 (2 registers 3410/3411, 3420/3421) ([DAN-302PG] p. 165).

Stop mode: through CTW bits (bit 6 = ramp stop, bit 3 = coast, bit 4 = quick stop 3-81). There is no separate "stop mode" parameter for the bus stop.

Control mode: 1-01 Motor Control Principle: [0] U/f, [1] VVC+, [2] Flux sensorless, [3] Flux w/ feedback ([DAN-302PG] p. 79). Recommended for the pump: [1] VVC+.

Motor nameplate ([DAN-302PG] pp. 92-103):

| Parameter | Register | Range / scale |
|---|---|---|
| 1-20 Motor Power kW | 1200 | 0.09-3000 kW, conv. index 1, Uint32 (unit/scale UNVERIFIED: read back to confirm) |
| 1-22 Motor Voltage | 1220 | 10-1000 V, conv. 0 |
| 1-23 Motor Frequency | 1230 | 20-1000 Hz, conv. 0 |
| 1-24 Motor Current | 1240 | 0.01 A, Uint32 |
| 1-25 Motor Nominal Speed | 1250 | RPM, conv. 67 |
| 1-39 Motor Poles | 1390 | count |

All cannot be changed while running.

Auto-tune: 1-29 AMA: [1] Enable complete AMA, [2] Enable reduced AMA (stationary; runs at standstill on a cold motor). Activated with [Hand On] on the LCP ([DAN-302PG] p. 96). Starting AMA from the bus: UNVERIFIED.

Parameter save: **Coil 65 (PDU 64): 0 = parameter writes to RAM only (default), 1 = RAM + EEPROM. Coil 65 returns to Off after power cycle** ([DAN-MB] §4.1.11, §4.1.14). CTW/REF are process data. Never set coil 65 while writing cyclically.

Quirks:
- Danfoss recommends using only ONE of the three control methods (coils, 50000 group, or 2810 group). 2810/2910 is preferred ([DAN-MB] §5.1).
- 32-bit values in PCD must be on PCD2+3 / PCD4+5 boundaries ([DAN-MB] §5.2.3).
- 16-14 is filtered (about 1.3 s).
- 8-35 adds ≥ 10 ms per response unless reduced to 1 ms.
- Max 63 registers per PCD telegram ([DAN-MB] §5.2.2).

Confidence: **high** for addressing, CTW/STW/REF, coil 65. Medium for unit scales of 1-20. Check on site: the turnaround (set 8-35 = 1-5 ms), terminal 27/37 wiring, whether 3-15 must be changed.

---

### Danfoss VLT HVAC Drive FC 102

Manual(s): [DAN-102PG] VLT HVAC Drive FC 102 Programming Guide, SW 7.61, AU430028034214en-001901 / 130R0310, 2024.10. URL: https://assets.danfoss.com/documents/435027/AU430028034214en-001901.pdf. Modbus details: [DAN-MB] (FC Series).

Same as FC 302 (FC series register model, coil 65, CTW/REF/STW/MAV, ×10 addressing), with these confirmed differences:
- 8-30: [0] FC, [1] FC MC, **[2] Modbus RTU**, [3] Metasys N2, [4] FLN, [5] BACnet, [9] FC option ([DAN-102PG] p. 230).
- 8-32: 2400-115200 baud, same option numbers [0]..[7] ([DAN-102PG] p. 231).
- **3-41 / 3-42 ramp range 1.00-3600 s (minimum 1 s)** ([DAN-102PG] p. 133). The controller ramp must be no faster than 1 s from 0 to the 3-03 reference, or the drive ramp will limit it.
- 1-01: [0] U/f, **[1] VVC+ (factory)**; [2] Flux sensorless needs a license ([DAN-102PG] p. 81).
- 8-04 default [0] Off ([DAN-102PG] p. 222). **Set it to a trip function.**

HVAC firmware is aimed at fans/pumps (quadratic). Check the torque characteristic (1-03) for a hydraulic pump (constant torque): UNVERIFIED parameter name for FC 102.

Confidence: **medium-high** (shares FC 302 model; specific registers not re-checked for FC 102).

---

### Danfoss VLT Midi Drive FC 280

Manual(s):
- [DAN-280DG] VLT Midi Drive FC 280 Design Guide, MG07B302, 05/2017 (asset AJ275647019268en-000501), chapter 5 "RS485 Installation and Set-up", pp. 54-64. URL: https://assets.danfoss.com/documents/272336/AJ275647019268en-000501.pdf
- [DAN-280PG] FC 280 Programming Guide, MG07C402, 02/2019 (asset AU275649135273en-000701). URL: https://assets.danfoss.com/documents/271134/AU275649135273en-000701.pdf

RS-485 physical:
- 68 = P (TX+/RX+), 69 = N (TX-/RX-).
- Termination switch S801 (factory OFF) ([DAN-280DG] p. 55, terminal figure).
- "The RS485 serial communication circuit is galvanically isolated from the supply voltage (PELV)" ([DAN-280DG] specifications).

Protocol and function codes: same as FC series (01, 03, 05, 06, 0F, 10, 0B, 11, 08) ([DAN-280DG] §5.8.10, p. 63).

Addressing: register = 10 × parameter number. The value in the telegram = register − 1 ([DAN-280DG] Table 5.18 note 1, p. 62; §5.9.1 example 3-12 = register 3120, p. 63).

Comm settings: 8-30 = [2] Modbus RTU ([DAN-280PG] p. 80); 8-31 = 1-247; 8-32 = 2400-115200; 8-33 even 1 stop default ([DAN-280DG] Table 5.11, p. 59).

Coils and storage:
- Coil 65: RAM vs RAM + EEPROM, same as FC 302 ([DAN-280DG] §5.8.8, §5.9.2).
- Control word coils 1-16, status word coils 33-48 (FC profile) ([DAN-280DG] Tables 5.16/5.17).

Register control:
- Register-based CTW/REF (2810/2811 via 8-42/8-43; 16-85/16-86 exist in [DAN-280PG] parameter list): UNVERIFIED register numbers for FC 280 specifically.
- 50000/50010 register group for FC 280: UNVERIFIED.

Reference: 0x4000 = 100 % ([DAN-280DG] p. ~65).

Ramps: 3-41 = 0.01-3600 s ([DAN-280PG] p. 54).

Defaults: 1-01 factory [1] VVC+. 8-03 factory 1 s, 8-04 factory [0] Disable ([DAN-280PG] parameter list).

Confidence: **medium**. Check on site: whether registers 2810/2910 work (otherwise use coils 1-32 + 33-48).

---

### Danfoss VLT Micro Drive FC 51 (only if cost matters)

Manual(s): [DAN-51PG] VLT Micro Drive FC 51 Programming Guide, MG02C702, 12/2014 (asset AU361182403098en-000901). URL: https://assets.danfoss.com/documents/273489/AU361182403098en-000901.pdf

Confirmed:
- 8-30: [0] FC (factory), [2] Modbus RTU (takes effect after power off).
- 8-31: Modbus range 1-247.
- **8-32: 2400 / 4800 / 9600 / 19200 (Modbus default) / 38400. Max 38.4 k.**
- 8-33: even (factory) / odd / none 1 stop / none 2 stop.
- 8-35: 0.001-0.500 s, factory 0.010 s.
- 8-03: 0.1-6500 s, factory 1.0 s.
- 8-04: [0] Off (factory), [1] freeze, [2] stop, [3] jog, [4] max speed, [5] stop and trip.
- ([DAN-51PG] p. 37)
- 3-41 ramp **0.05-3600 s** ([DAN-51PG] p. 23).
- 1-29 is "Automatic Motor Tuning (AMT)".

Not confirmed for FC 51: coil 65, the 2810/2910 PCD registers (8-42/8-43 "FC Port PCD Write/Read Configuration" exist), and the CTW/STW bit identity with FC profile. All UNVERIFIED. Use [DAN-MB] as the model and test.

Confidence: **low-medium**. 38.4 k max and a limited feature set. Not recommended unless cost forces it.

---

## Sources (primary manufacturer documents used)

| Tag | Title | Doc no. / rev | URL |
|---|---|---|---|
| SIE-FB | SINAMICS G120/G120P/G120C/G120D/G110M Fieldbuses Function Manual | A5E34229197B AA, 04/2014, FW V4.7 | https://cache.industry.siemens.com/dl/files/275/109981275/att_1314024/v1/A6V10556730.pdf |
| SIE-G120C | SINAMICS G120C Operating Instructions | A5E34263257B AF, 09/2017, FW V4.7 SP9 | https://cache.industry.siemens.com/dl/files/317/109751317/att_931919/v1/G120C_op_instr_0917_en-US.pdf |
| SIE-G120X | SINAMICS G120X Operating Instructions | A5E44751209B AB, 03/2019, FW V1.0 | https://cache.industry.siemens.com/dl/files/682/109766682/att_982202/v1/G120X_op_instr_0319_en-US.pdf |
| SIE-V20 | SINAMICS V20 Inverter Operating Instructions | A5E34559884-009, 01/2018 | https://cache.industry.siemens.com/dl/files/193/109756193/att_942991/v1/V20_op_instr_0118_en-US.pdf |
| SE-320MB | Altivar Machine 320 Modbus Serial Link Manual | NVE41308, 04/2016, rev 01 | https://www.se.com/us/en/download/document/NVE41308 |
| SE-320CP | ATV320 Communication Parameters (xlsx) | NVE41316, V3.5 | https://download.schneider-electric.com/files?p_Doc_Ref=NVE41316 |
| SE-FAQ320 | Schneider FAQ: ATV320 parameters via communication not stored in EEPROM | FA376400 | https://www.se.com/ar/es/faqs/FA376400 |
| SE-600MB | Altivar Process Modbus Serial Link Manual (Embedded) | EAV64325, 11/2014, rev 01 | https://download.schneider-electric.com/files?p_Doc_Ref=EAV64325 |
| SE-600CP | ATV600 Communication Parameters (xlsx) | EAV64332, V4.6 | https://download.schneider-electric.com/files?p_Doc_Ref=EAV64332 |
| SE-340MB | Altivar Machine ATV340 Modbus Serial Line Manual | NVE61654, 06/2016, rev 01 | https://download.schneider-electric.com/files?p_Doc_Ref=NVE61654 |
| SE-340CP | ATV340 Communication Parameters (xlsx) | NVE61728, V4.6 | https://download.schneider-electric.com/files?p_Doc_Ref=NVE61728 |
| SE-FAQ630 | Schneider FAQ: ATV630 does not save parameters over Modbus RTU | FA293779 | https://www.se.com/uk/en/faqs/FA293779/ |
| DAN-MB | Danfoss Modbus RTU Operating Instructions (FC Series) | MG92B102 / AQ361181101347en-000101 | https://assets.danfoss.com/documents/271338/AQ361181101347en-000101.pdf |
| DAN-302PG | VLT AutomationDrive FC 301/302 Programming Guide | AU275636650261en-003201 / 130R0334, 2024.09 | https://assets.danfoss.com/documents/431896/AU275636650261en-003201.pdf |
| DAN-102PG | VLT HVAC Drive FC 102 Programming Guide | AU430028034214en-001901 / 130R0310, 2024.10 | https://assets.danfoss.com/documents/435027/AU430028034214en-001901.pdf |
| DAN-280DG | VLT Midi Drive FC 280 Design Guide | MG07B302, 05/2017 | https://assets.danfoss.com/documents/272336/AJ275647019268en-000501.pdf |
| DAN-280PG | VLT Midi Drive FC 280 Programming Guide | MG07C402, 02/2019 | https://assets.danfoss.com/documents/271134/AU275649135273en-000701.pdf |
| DAN-51PG | VLT Micro Drive FC 51 Programming Guide | MG02C702, 12/2014 | https://assets.danfoss.com/documents/273489/AU361182403098en-000901.pdf |

Not read (newer revisions exist and could change details): Siemens fieldbus manual 04/2018 (A5E34229197B AE) and 11/2020; V20 OI 05/2022 (A5E34559884-015); ATV320 programming manual NVE41295; ATV630 / ATV340 programming manuals.
