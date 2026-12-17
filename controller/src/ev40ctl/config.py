from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import yaml


@dataclass
class DirectionConfig:
    inputs: list[int]
    outputs: list[int]
    transitions: dict[str, list[str]]


@dataclass
class ModbusConfig:
    backend: str
    port: str
    baudrate: int
    parity: str
    stopbits: int
    timeout_ms: int
    # True when the RS485 transceiver hears its own transmission (e.g. a
    # MAX485 board with RE held low): the Pi then reads back every request
    # it sends before the drive's real reply. Passed to pymodbus as
    # handle_local_echo so it discards those bytes instead of parsing them.
    local_echo: bool = False


@dataclass
class InverterConfig:
    driver: str
    slave_id: int
    on_address: int
    on_value: int
    value_address: int
    poll_interval_ms: int
    retries: int
    apply_defaults_on_start: bool = False
    apply_motor_params_on_start: bool = False
    # CONFIRMED relevant (see REVERSE_ENGINEERING_NOTES.md "GA700 vs
    # L1000H parameter map"): which real drive is installed. Both are
    # Yaskawa elevator-application drives sharing most of the parameter
    # map, but at least one confirmed exception exists (H1 group digital
    # input function addresses) -- see control/yaskawa_params.py's
    # GROUP_OVERRIDES. Informational/UI-facing for now ("ga700" or
    # "l1000h"); doesn't change which registers drive_init.py/motor_init.py
    # write (those only use groups confirmed identical on both).
    model: str = "ga700"
    # Resolution of the drive's motor-current parameters (E2-01/E2-03/T1-04):
    # 0.01 A on small Yaskawa sizes, 0.1 A on larger ones. Check by reading
    # E2-01 (0x030E) against the motor nameplate current.
    current_unit_a: float = 0.01
    # Drive supply class (200 or 400 V) -> allowed motor-voltage range in the UI.
    voltage_class: int = 400
    # Drive rated output current (A, from the CIPR/nameplate). When set, the
    # UI only accepts a motor current of 10-200 % of it (Yaskawa E2-01 range).
    rated_current_a: float | None = None
    # ABB only (driver: abb): Hz that reference value 20000 means. Written to
    # the drive's 46.02 Frequency scaling at startup so both sides agree.
    frequency_scaling_hz: float = 50.0
    # driver: terminal only -- drives/terminal.py TerminalSettings fields
    # (max_hz, run_output, fault_input, monitor channels ...).
    terminal: dict | None = None


@dataclass
class SensorConfig:
    pressure: dict
    temperature: dict


@dataclass
class ApiConfig:
    host: str
    port: int
    service_pin: str = ""


@dataclass
class Config:
    gpio: dict
    directions: dict[str, DirectionConfig]
    signal: dict
    modbus: ModbusConfig
    inverter: InverterConfig
    speeds: dict[str, float]
    installation: dict
    sensors: SensorConfig
    api: ApiConfig
    motor: dict
    curve: dict
    limits: dict
    loss: dict
    mode: dict
    system: dict
    learn: dict
    oil: dict
    pump: dict
    # Shaft encoder + shaft learning (io/encoder.py, control/shaft.py).
    encoder: dict = field(default_factory=dict)
    # Programmable inputs/outputs (control/io_functions.py).
    io: dict = field(default_factory=dict)
    valves: dict = field(default_factory=lambda: {"profile": "gmv_blain_bucher", "k1_mode": "up_valve"})
    sensors_ext: dict = field(default_factory=lambda: {
        "j13_mode": "none", "j13_max_value": 200.0,
        "j18_mode": "encoder", "flow_pulses_per_liter": 100.0,
        "pwm_enabled": False, "pwm_freq_hz": 180,
        "can_enabled": False, "can_bitrate": 250000,
    })

    @staticmethod
    def load(path: str | Path) -> "Config":
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))

        directions = {
            name: DirectionConfig(
                inputs=d["inputs"],
                outputs=d.get("outputs", []),
                transitions=d.get("transitions", {}),
            )
            for name, d in raw["directions"].items()
        }

        modbus = ModbusConfig(**raw["modbus"])
        inverter = InverterConfig(**raw["inverter"])
        sensors = SensorConfig(**raw["sensors"])
        api = ApiConfig(**raw["api"])

        return Config(
            gpio=raw["gpio"],
            directions=directions,
            signal=raw.get("signal", {}),
            modbus=modbus,
            inverter=inverter,
            speeds=raw.get("speeds", {}),
            installation=raw.get("installation", {}),
            sensors=sensors,
            api=api,
            motor=raw.get("motor", {}),
            curve=raw.get("curve", {}),
            limits=raw.get("limits", {}),
            loss=raw.get("loss", {}),
            mode=raw.get("mode", {"value": 0}),
            system=raw.get("system", {}),
            learn=raw.get("learn", {"min_temp_c": 15, "min_runs": 3}),
            oil=raw.get("oil", {"viscosity_a": 9.36378, "viscosity_b": 3.66229}),
            # SEIM pump model selection -- informational/UI-facing only (see
            # catalog/seim_pumps.py), the pump itself isn't Modbus-controlled.
            pump=raw.get("pump", {"model": ""}),
            encoder=raw.get("encoder", {}),
            io=raw.get("io", {}) or {},
            valves=raw.get("valves") or {"profile": "gmv_blain_bucher", "k1_mode": "up_valve"},
            sensors_ext=raw.get("sensors_ext") or {
                "j13_mode": "none", "j13_max_value": 200.0,
                "j18_mode": "encoder", "flow_pulses_per_liter": 100.0,
                "pwm_enabled": False, "pwm_freq_hz": 180,
                "can_enabled": False, "can_bitrate": 250000,
            },
        )
