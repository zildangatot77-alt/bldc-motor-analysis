"""Simulator empiris orde satu; seluruh keluaran berlabel simulasi."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import math
import numpy as np
import pandas as pd
from core.preprocessing import prepare_data


@dataclass
class MotorSimulator:
    seed: int = 42
    session_id: str = "DEMO-LIVE"
    motor_id: str = "1"
    time_s: float = 0.0
    rpm: float = 0.0
    energy_j: float = 0.0
    _previous_power: float | None = None
    _rng: object = field(init=False, repr=False)

    def __post_init__(self):
        self._rng = np.random.default_rng(self.seed)

    def step(self, throttle, dt=0.1):
        throttle, dt = float(throttle), float(dt)
        if not 0 <= throttle <= 100 or not 0 < dt <= 5:
            raise ValueError("Throttle simulasi 0–100% dan dt (0, 5] s diperlukan.")
        target = max(0., 118.0*throttle-180.)
        self.rpm += (target-self.rpm)*(1-math.exp(-dt/0.35))
        measured_rpm = max(0., self.rpm+float(self._rng.normal(0, 15))) if throttle else max(0., self.rpm)
        current = max(0.15, 0.35 + 0.000000075*self.rpm**2 + float(self._rng.normal(0, 0.025)))
        voltage = 16.8-current*0.055-self.time_s*0.0003
        power = voltage*current
        if self._previous_power is not None:
            self.energy_j += (self._previous_power+power)*dt/2
        self._previous_power = power
        self.time_s += dt
        return {"time_s": round(self.time_s, 6), "throttle_command_pct": throttle,
                "rpm": measured_rpm, "voltage_v": voltage, "current_a": current, "power_w": power,
                "motor_id": str(self.motor_id), "session_id": self.session_id,
                "test_type": "simulation", "source": "DEMO DATA — NOT MEASURED", "is_simulated": True,
                "valid_flag": True, "voltage_source": "simulator empiris", "current_source": "simulator empiris input ESC",
                "energy_j": self.energy_j, "energy_wh": self.energy_j/3600}


def generate_demo(seed=42):
    records = []
    for repetition, profile in enumerate(([10, 20, 30, 40, 50, 60, 70, 50, 30, 10], [15, 25, 35, 45, 55, 65, 75, 55, 35, 15]), 1):
        simulator = MotorSimulator(seed+repetition, session_id=f"DEMO-{repetition:02d}")
        for index, throttle in enumerate(profile, 1):
            for _ in range(40):
                row = simulator.step(throttle, 0.1)
                row["test_id"] = f"R{repetition}-T{index:02d}"
                records.append(row)
    data, _ = prepare_data(pd.DataFrame(records))
    return data
