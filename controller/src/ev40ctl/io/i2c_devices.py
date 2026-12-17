"""I2C chips of the universal drive interface (new board, docs/YENI_KART_TASARIMI.md).

All three sit on the Pi's I2C-1 bus (GPIO2/3), which the RTC (PCF8523, 0x68; DS3231 on Y7 and older) shares:

  - TCA9555 (PCA9555-compatible) 16-bit GPIO expander, address 0x20, on the
    Pi side. Port 0 drives the four photoMOS "dry contact" outputs to the
    drive (bit = 1 -> contact closed); port 1 reads the opto-isolated status
    inputs from the drive (bit = 1 -> input energised).
  - MCP4725 12-bit DAC (0x60) and ADS1115 16-bit ADC (0x48), both behind the
    ISO1540 I2C isolator on the drive-side (isolated) ground. The DAC runs
    from a 5.000 V reference (LM4040) and an x2 op-amp, so code 4095 = 10.0 V
    at the AO terminal. The ADC reads the drive's analog outputs through a
    100k/47k divider (10 V -> 3.197 V).

Every class takes a `bus` object with the smbus2 SMBus methods it uses
(`read_byte_data`, `write_byte_data`, `read_i2c_block_data`,
`write_i2c_block_data`), so tests use MockI2cBus and the Pi uses
smbus2.SMBus(1).
"""
from __future__ import annotations

import threading
import time
from typing import Callable, Protocol


class I2cBus(Protocol):
    def read_byte_data(self, addr: int, reg: int) -> int: ...
    def write_byte_data(self, addr: int, reg: int, value: int) -> None: ...
    def read_i2c_block_data(self, addr: int, reg: int, length: int) -> list[int]: ...
    def write_i2c_block_data(self, addr: int, reg: int, data: list[int]) -> None: ...


def open_bus(name: str, bus_number: int = 1) -> I2cBus:
    if name == "mock":
        return MockI2cBus()
    if name == "smbus":
        from smbus2 import SMBus  # only on the Pi
        return SMBus(bus_number)
    raise ValueError(f"unknown i2c backend: {name!r} (mock | smbus)")


ADDR_TCA9555, ADDR_ADS1115, ADDR_MCP4725, ADDR_DS3231 = 0x20, 0x48, 0x60, 0x68
AO_READBACK_CH = 2      # ADS1115 AIN2 is wired to the AO terminal (netlist ADC_AO)


# --------------------------------------------------------------------- TCA9555
class Tca9555:
    """Port 0 = outputs, port 1 = inputs (fixed by the board wiring)."""

    REG_IN0, REG_IN1, REG_OUT0, REG_OUT1 = 0x00, 0x01, 0x02, 0x03
    REG_POL0, REG_POL1, REG_CFG0, REG_CFG1 = 0x04, 0x05, 0x06, 0x07

    def __init__(self, bus: I2cBus, address: int = 0x20) -> None:
        self._bus = bus
        self._addr = address
        self._out = 0x00
        self._lock = threading.Lock()
        # Output latch first (all contacts open), then direction: the pins
        # power up as inputs, so no glitch closes a contact.
        bus.write_byte_data(address, self.REG_OUT0, 0x00)
        bus.write_byte_data(address, self.REG_CFG0, 0x00)   # port 0: outputs
        bus.write_byte_data(address, self.REG_CFG1, 0xFF)   # port 1: inputs
        bus.write_byte_data(address, self.REG_POL1, 0x00)

    def set_output(self, bit: int, on: bool) -> None:
        if not 0 <= bit <= 7:
            raise ValueError(f"output bit must be 0..7, got {bit}")
        with self._lock:
            new = (self._out | (1 << bit)) if on else (self._out & ~(1 << bit))
            if new != self._out:
                self._bus.write_byte_data(self._addr, self.REG_OUT0, new)
                self._out = new

    def output(self, bit: int) -> bool:
        return bool(self._out >> bit & 1)

    def read_inputs(self) -> int:
        return self._bus.read_byte_data(self._addr, self.REG_IN1) & 0xFF

    def read_input(self, bit: int) -> bool:
        return bool(self.read_inputs() >> bit & 1)


# --------------------------------------------------------------------- MCP4725
class Mcp4725:
    """12-bit DAC. full_scale_v is the AO terminal voltage at code 4095
    (5.000 V reference x op-amp gain 2 = 10.0 V on the board)."""

    def __init__(self, bus: I2cBus, address: int = 0x60, full_scale_v: float = 10.0,
                 gain_correction: float = 1.0) -> None:
        self._bus = bus
        self._addr = address
        self.full_scale_v = full_scale_v
        self.gain_correction = gain_correction
        self._code = 0
        self.write_code(0)

    def write_code(self, code: int) -> None:
        code = max(0, min(4095, int(code)))
        # "Fast mode" write: 2 bytes, no EEPROM (never wears the chip's
        # EEPROM, which only holds the power-up value 0 from the factory).
        # smbus2 block write sends [reg, data...]; for fast mode the first
        # byte is the high nibble with PD bits 00.
        self._bus.write_i2c_block_data(self._addr, (code >> 8) & 0x0F, [code & 0xFF])
        self._code = code

    def write_volts(self, volts: float) -> None:
        volts = max(0.0, min(self.full_scale_v, volts))
        self.write_code(round(volts / self.full_scale_v * self.gain_correction * 4095))

    @property
    def code(self) -> int:
        return self._code

    @property
    def volts(self) -> float:
        return self._code / 4095 * self.full_scale_v / self.gain_correction


# --------------------------------------------------------------------- ADS1115
class Ads1115:
    """Single-shot, single-ended reads of AIN0..AIN3, PGA +-4.096 V.
    divider = terminal volts per ADC-pin volt (100k + 47k over 47k)."""

    REG_CONV, REG_CFG = 0x00, 0x01
    LSB_V = 4.096 / 32768

    def __init__(self, bus: I2cBus, address: int = 0x48, divider: float = 147.0 / 47.0,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self._bus = bus
        self._addr = address
        self.divider = divider
        self._sleep = sleep
        self._lock = threading.Lock()

    def read_volts(self, channel: int) -> float:
        if not 0 <= channel <= 3:
            raise ValueError(f"ADS1115 channel must be 0..3, got {channel}")
        # OS=1 start, MUX=1xx single-ended, PGA=001 (+-4.096 V), MODE=1
        # single shot, DR=100 (128 SPS), comparator off (COMP_QUE=11).
        cfg = 0x8000 | ((4 + channel) << 12) | (0b001 << 9) | (1 << 8) | (0b100 << 5) | 0b11
        with self._lock:
            self._bus.write_i2c_block_data(self._addr, self.REG_CFG, [cfg >> 8, cfg & 0xFF])
            for _ in range(20):
                self._sleep(0.002)
                hi, _lo = self._bus.read_i2c_block_data(self._addr, self.REG_CFG, 2)
                if hi & 0x80:          # OS=1: conversion done
                    break
            else:
                raise IOError("ADS1115 conversion timed out")
            hi, lo = self._bus.read_i2c_block_data(self._addr, self.REG_CONV, 2)
        raw = (hi << 8) | lo
        if raw & 0x8000:
            raw -= 0x10000
        return max(0.0, raw * self.LSB_V * self.divider)


# --------------------------------------------------------------------- mock
class MockI2cBus:
    """Enough of the three chips for tests and the dev UI. `analog_in[ch]`
    sets the terminal voltage the ADS1115 sees; `ao_loopback` copies the DAC
    terminal voltage to ADC channel 0 (drive "output frequency" monitor).
    Channel 2 always reads the AO terminal back, as on the board (AO_READBACK);
    `ao_gain_error` scales the simulated AO output (calibration tests)."""

    def __init__(self, ao_loopback: bool = True) -> None:
        self.regs: dict[tuple[int, int], int] = {}
        self.dac_code: dict[int, int] = {}
        self.analog_in = [0.0, 0.0, 0.0, 0.0]
        self.inputs = 0x01          # TCA9555 port 1 levels (IN1 = drive fault relay closed = healthy)
        self.ao_loopback = ao_loopback
        self.ao_gain_error = 1.0
        self._ads_mux: dict[int, int] = {}

    def read_byte_data(self, addr: int, reg: int) -> int:
        if reg == Tca9555.REG_IN1:
            return self.inputs
        if reg == Tca9555.REG_IN0:
            return self.regs.get((addr, Tca9555.REG_OUT0), 0)
        return self.regs.get((addr, reg), 0)

    def write_byte_data(self, addr: int, reg: int, value: int) -> None:
        self.regs[(addr, reg)] = value & 0xFF

    def write_i2c_block_data(self, addr: int, reg: int, data: list[int]) -> None:
        if addr == 0x60 or (0x60 <= addr <= 0x67):
            self.dac_code[addr] = ((reg & 0x0F) << 8) | data[0]
            return
        if reg == Ads1115.REG_CFG:
            cfg = (data[0] << 8) | data[1]
            self._ads_mux[addr] = (cfg >> 12) & 0x7
            return
        self.regs[(addr, reg)] = data[0]

    def read_i2c_block_data(self, addr: int, reg: int, length: int) -> list[int]:
        if reg == Ads1115.REG_CFG:
            return [0x80, 0x00]
        ch = self._ads_mux.get(addr, 4) - 4
        volts = self.analog_in[ch]
        ao = (next(iter(self.dac_code.values())) / 4095 * 10.0 * self.ao_gain_error
              if self.dac_code else 0.0)
        if ch == AO_READBACK_CH or (self.ao_loopback and ch == 0):
            volts = ao
        raw = max(-32768, min(32767, round(volts / (147.0 / 47.0) / Ads1115.LSB_V)))
        raw &= 0xFFFF
        return [raw >> 8, raw & 0xFF]
