"""
Freeze Detector Module.
Detects consecutive identical voltage readings (sensor freezes) and constant zero voltages (flatlines).
"""

from typing import Dict, Any, List, Tuple
import pandas as pd
import numpy as np

import config

class FreezeDetector:
    """
    Detects frozen sensor states and flatlines.
    Flags "Sensor disconnected" if the sensor repeats values for a prolonged duration.
    """

    def __init__(self, limit_consecutive: int = 50) -> None:
        """
        Initializes the freeze detector.

        Args:
            limit_consecutive: Number of consecutive identical samples to trigger an alert.
        """
        self.limit_consecutive = limit_consecutive

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Finds consecutive identical voltage segments in the DataFrame.

        Args:
            df: The telemetry DataFrame.

        Returns:
            A dictionary containing:
            - "freeze_events": list of tuples (start_idx, length, value)
            - "flatline_events": list of tuples (start_idx, length, value)
            - "freeze_detected": boolean, whether any freeze >= limit_consecutive occurred
            - "flatline_detected": boolean, whether any flatline >= limit_consecutive occurred
            - "sensor_disconnected": boolean, set to True if any freeze >= limit_consecutive (non-zero) is detected
            - "max_consecutive_freeze": length of the longest frozen segment
            - "max_consecutive_flatline": length of the longest flatline segment
        """
        if df.empty or "Voltage_mV" not in df.columns:
            return {
                "freeze_events": [],
                "flatline_events": [],
                "freeze_detected": False,
                "flatline_detected": False,
                "sensor_disconnected": False,
                "max_consecutive_freeze": 0,
                "max_consecutive_flatline": 0
            }

        voltages = df["Voltage_mV"].to_numpy()
        n = len(voltages)

        freeze_events: List[Tuple[int, int, float]] = []
        flatline_events: List[Tuple[int, int, float]] = []

        current_val = voltages[0]
        current_len = 1
        start_idx = 0

        # RLE loop
        for i in range(1, n):
            if voltages[i] == current_val:
                current_len += 1
            else:
                if current_len >= self.limit_consecutive:
                    # Distinguish flatline (0.0 mV) from frozen sensor
                    if abs(current_val) < 1e-5:  # effectively 0.0
                        flatline_events.append((start_idx, current_len, float(current_val)))
                    else:
                        freeze_events.append((start_idx, current_len, float(current_val)))
                
                current_val = voltages[i]
                current_len = 1
                start_idx = i

        # Check last sequence
        if current_len >= self.limit_consecutive:
            if abs(current_val) < 1e-5:
                flatline_events.append((start_idx, current_len, float(current_val)))
            else:
                freeze_events.append((start_idx, current_len, float(current_val)))

        # Longest segments calculation
        max_freeze_len = max([ev[1] for ev in freeze_events]) if freeze_events else 0
        max_flatline_len = max([ev[1] for ev in flatline_events]) if flatline_events else 0

        freeze_detected = len(freeze_events) > 0
        flatline_detected = len(flatline_events) > 0
        sensor_disconnected = freeze_detected  # flag sensor disconnected if readings are frozen

        return {
            "freeze_events": freeze_events,
            "flatline_events": flatline_events,
            "freeze_detected": freeze_detected,
            "flatline_detected": flatline_detected,
            "sensor_disconnected": sensor_disconnected,
            "max_consecutive_freeze": max_freeze_len,
            "max_consecutive_flatline": max_flatline_len
        }
