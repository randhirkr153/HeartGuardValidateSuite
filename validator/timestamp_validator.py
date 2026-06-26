"""
Timestamp Validator Module.
Analyzes timestamps in HH:MM:SS.mmm format for duplicates, gaps, and out-of-order sequences.
"""

from typing import Dict, Any, List
import pandas as pd
import datetime

import config

class TimestampValidator:
    """
    Validates ECG log timestamps.
    Detects time jumps (gaps), duplicate timestamps, and out-of-order timestamps.
    """

    def __init__(self, sampling_rate: float = config.SAMPLING_RATE) -> None:
        """
        Initializes the timestamp validator.
        """
        self.sampling_rate = sampling_rate
        # Expected step in milliseconds
        self.expected_step_ms = 1000.0 / sampling_rate  # e.g., 4.0 ms for 250Hz

    def _parse_to_ms(self, time_str: str) -> float:
        """
        Helper to convert HH:MM:SS.mmm string into elapsed milliseconds of the day.
        """
        try:
            parts = time_str.split(":")
            if len(parts) != 3:
                return -1.0
            hh = int(parts[0])
            mm = int(parts[1])
            ss_parts = parts[2].split(".")
            ss = int(ss_parts[0])
            ms = int(ss_parts[1]) if len(ss_parts) > 1 else 0
            
            return float(hh * 3600000 + mm * 60000 + ss * 1000 + ms)
        except Exception:
            return -1.0

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyzes the Timestamp column for anomalies.

        Args:
            df: The telemetry DataFrame.

        Returns:
            A dictionary containing timestamp validation metrics:
            - "duplicate_count": number of duplicate timestamps
            - "out_of_order_count": number of out-of-order timestamps
            - "missing_count": number of missing timestamps (gaps)
            - "total_timestamps": count of timestamps
        """
        if df.empty or "Timestamp" not in df.columns:
            return {
                "duplicate_count": 0,
                "out_of_order_count": 0,
                "missing_count": 0,
                "total_timestamps": 0
            }

        timestamps = df["Timestamp"].tolist()
        total_timestamps = len(timestamps)

        duplicate_count = 0
        out_of_order_count = 0
        missing_count = 0

        # Parse all timestamps to ms
        ms_values = [self._parse_to_ms(t) for t in timestamps]

        for i in range(1, total_timestamps):
            t_curr = ms_values[i]
            t_prev = ms_values[i - 1]

            # Skip if parsing failed
            if t_curr < 0 or t_prev < 0:
                continue

            if t_curr == t_prev:
                duplicate_count += 1
            elif t_curr < t_prev:
                out_of_order_count += 1
            
            # Detect missing timestamps (gaps)
            # If the difference is significantly greater than the expected step
            # e.g., > 1.5 * expected_step
            diff = t_curr - t_prev
            if diff > 1.5 * self.expected_step_ms:
                # Approximate how many samples are missing in this gap
                gap_samples = int(round((diff - self.expected_step_ms) / self.expected_step_ms))
                if gap_samples > 0:
                    missing_count += gap_samples

        return {
            "duplicate_count": duplicate_count,
            "out_of_order_count": out_of_order_count,
            "missing_count": missing_count,
            "total_timestamps": total_timestamps
        }
