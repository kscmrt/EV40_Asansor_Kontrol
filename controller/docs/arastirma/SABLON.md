# Drive research template (one section per drive family)

Context: a Raspberry Pi controller for a HYDRAULIC elevator drives a frequency
inverter that runs the pump motor (upward travel only; downward travel is by
valves). The controller owns the speed ramp: during a ride it writes a new
frequency reference every ~50-100 ms over Modbus RTU (RS-485, 2-wire), plus
RUN/STOP. It reads output frequency, output current and fault code for the UI.
Bus today: 115200 8N1 but baud/parity/stop bits are configurable.

For every drive family fill in ALL fields. Cite the manual (title, document
number, revision, URL) and the page/section for every register and value.
Write `UNVERIFIED` next to anything you could not confirm from a primary
manufacturer document. Never guess a register address.

```
### <Brand> <family> (models covered)
Manual(s): title, doc no, rev, URL
RS-485 physical: terminal names (or RJ45 pinout), built-in termination?, isolated?
Protocol: Modbus RTU? (or brand protocol only)  | function codes supported (03/04/06/16)
Addressing: how a manual register/parameter number maps to the Modbus PDU
  address (0-based vs 1-based, 4xxxx offset, param-number formula). Give 2 examples.
Comm settings: baud rates available (max), parity/stop options, factory defaults,
  param codes for address/baud/parity; does a change need power cycle/refresh?
Panel steps BEFORE Modbus works: list of (param, value, why)
Command source = Modbus: (param, value)
Reference source = Modbus: (param, value)
Control word: register address, bit meanings; exact values for RUN FWD, STOP
  (ramp), fault RESET; state machine sequence if any (e.g. CiA402 6->7->F)
Frequency reference: register, unit/scaling (0.01 Hz? % of max with full scale
  0x4000/10000/20000?), which param defines 100 %
Status word: register, bits for running / fault / ready / at-speed
Monitors: output frequency (reg, unit), output current (reg, unit), DC bus V
  (reg, unit), fault code (reg) + where the fault code list is
Fault reset method
Comm-loss protection: params for timeout + action (fault/stop) and recommended values
Ramps: accel/decel time params, unit, MIN allowed value (controller will set ~0/min)
Stop mode param (ramp vs coast)
Control mode param (V/f vs sensorless vector) + recommended for pump
Motor nameplate params: power, voltage, current, frequency, rpm, poles
  (address + unit/scale each), and motor auto-tune (stationary) param/value
Parameter save: are Modbus writes stored in EEPROM automatically? Is there a
  RAM-only write option or a separate "save" command? EEPROM write-endurance warning?
Quirks / gotchas (response delay, max regs per read, broadcast, etc.)
Confidence: high/medium/low + what must be checked on site
```
