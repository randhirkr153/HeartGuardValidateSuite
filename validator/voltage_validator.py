"""
Voltage Validator Module.
Computes voltage signal statistics (mean, median, std dev, min, max) and detects spikes/noise.
"""

from typing import Dict, Any
import pandas as pd
import numpy as np

import config

class VoltageValidator:
    """
    Validates ECG voltage signal quality and characteristics.
    Identifies high-amplitude spikes and high-frequency noise.
    """

    def __init__(self, limit_mv: float = config.COMPLIANCE_RULES["VOLTAGE_RANGE_LIMIT_MV"]) -> None:
        """
        Initializes the voltage validator.

        Args:
            limit_mv: Medical limit for normal voltage range (default ±5.0 mV).
        """
        self.limit_mv = limit_mv

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculates signal statistics and counts out-of-bounds spikes and noise.

        Args:
            df: The telemetry DataFrame.

        Returns:
            A dictionary containing voltage validation metrics:
            - "min_voltage": minimum voltage value
            - "max_voltage": maximum voltage value
            - "mean_voltage": mean voltage value
            - "median_voltage": median voltage value
            - "std_dev": standard deviation of voltage
            - "spike_count": number of samples exceeding the normal range (e.g., ±5.0 mV)
            - "noise_count": number of samples indicating high-frequency noise
        """
        if df.empty or "Voltage_mV" not in df.columns:
            return {
                "min_voltage": 0.0,
                "max_voltage": 0.0,
                "mean_voltage": 0.0,
                "median_voltage": 0.0,
                "std_dev": 0.0,
                "spike_count": 0,
                "noise_count": 0
            }

        voltages = df["Voltage_mV"].to_numpy()
        
        # Calculate statistics
        min_vol = float(np.min(voltages))
        max_vol = float(np.max(voltages))
        mean_vol = float(np.mean(voltages))
        median_vol = float(np.median(voltages))
        std_dev = float(np.std(voltages))

        # Detect spikes: absolute voltage exceeding the safety limit
        spikes = np.abs(voltages) > self.limit_mv
        spike_count = int(np.sum(spikes))

        # Detect noise: consecutive absolute differences > 0.6 mV that are not spikes
        # (to distinguish a standard high-frequency noise from a sudden extreme spike)
        diffs = np.abs(np.diff(voltages))
        
        # We check noise on non-spike indices
        noise_threshold = 0.6  # mV threshold for high-frequency noise
        
        # Mark diffs where step exceeds threshold, and neither point is a spike
        noise_count = 0
        for i in range(len(diffs)):
            if diffs[i] > noise_threshold:
                # If neither the current nor the next sample is a spike, count as noise
                if not (abs(voltages[i]) > self.limit_mv or abs(voltages[i+1]) > self.limit_mv):
                    noise_count += 1

        return {
            "min_voltage": round(min_vol, 3),
            "max_voltage": round(max_vol, 3),
            "mean_voltage": round(mean_vol, 3),
            "median_voltage": round(median_vol, 3),
            "std_dev": round(std_dev, 3),
            "spike_count": spike_count,
            "noise_count": noise_count
        }
