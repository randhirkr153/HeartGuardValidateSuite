"""
ECG Telemetry Generator Module.
Generates realistic Lead II ECG signals using a phase-accumulation model with P, Q, R, S, T waves.
"""

import os
import math
import random
import datetime
from typing import Tuple, List, Optional
import pandas as pd
import numpy as np

import config

class ECGGenerator:
    """
    Simulates realistic ECG telemetry data.
    Generates synthetic ECG voltages using Gaussian modeling of P, Q, R, S, T waves,
    incorporates heart rate variability, adds measurement noise, and outputs structured DataFrame logs.
    """

    def __init__(self, 
                 sampling_rate: float = config.SAMPLING_RATE,
                 hr_min: float = config.HEART_RATE_MIN,
                 hr_max: float = config.HEART_RATE_MAX,
                 seed: int = config.RANDOM_SEED) -> None:
        """
        Initializes the generator with sampling and heart rate settings.

        Args:
            sampling_rate: Sampling frequency in Hz (samples per second).
            hr_min: Minimum heart rate in BPM.
            hr_max: Maximum heart rate in BPM.
            seed: Seed value for deterministic random generation.
        """
        self.sampling_rate = sampling_rate
        self.hr_min = hr_min
        self.hr_max = hr_max
        self.seed = seed

    def _gaussian_wave(self, phase: float, peak: float, width: float, height: float) -> float:
        """
        Computes the amplitude of a specific wave in the cardiac cycle modeled as a Gaussian.

        Args:
            phase: Current normalized phase of the cardiac cycle (0.0 to 1.0).
            peak: Phase point where the peak occurs (0.0 to 1.0).
            width: Standard deviation (width) of the wave peak.
            height: Peak amplitude in mV.

        Returns:
            voltage: Current wave voltage contribution in mV.
        """
        # Account for periodic boundary conditions by checking closest distance in circle
        diff = phase - peak
        # Wrap around distance
        if diff > 0.5:
            diff -= 1.0
        elif diff < -0.5:
            diff += 1.0
        return height * math.exp(-(diff**2) / (2 * (width**2)))

    def generate_sample(self, phase: float) -> float:
        """
        Generates a clean ECG sample value for a given phase in the cardiac cycle.
        Uses Gaussian profiles for Lead II ECG waveform components: P, Q, R, S, and T waves.

        Args:
            phase: Normalized phase of the heartbeat (0.0 to 1.0).

        Returns:
            The combined ECG voltage at the given phase in millivolts.
        """
        # ECG components parameters (peak phase, width, amplitude)
        # Lead II standard approximations
        p_wave = self._gaussian_wave(phase, peak=0.20, width=0.035, height=0.15)
        q_wave = self._gaussian_wave(phase, peak=0.36, width=0.010, height=-0.18)
        r_wave = self._gaussian_wave(phase, peak=0.40, width=0.008, height=2.10)
        s_wave = self._gaussian_wave(phase, peak=0.44, width=0.012, height=-0.38)
        t_wave = self._gaussian_wave(phase, peak=0.62, width=0.055, height=0.35)

        return p_wave + q_wave + r_wave + s_wave + t_wave

    def generate_telemetry(self, num_rows: int) -> pd.DataFrame:
        """
        Generates a DataFrame of synthetic ECG telemetry logs.

        Args:
            num_rows: Number of records to generate.

        Returns:
            A pandas DataFrame with columns:
            ['Timestamp', 'Packet_ID', 'Voltage_mV', 'Heart_Rate', 'Device_Status']
        """
        # Set seeds for reproducibility
        if self.seed is not None:
            random.seed(self.seed)
            np.random.seed(self.seed)

        # Baseline setup
        dt = 1.0 / self.sampling_rate  # Time step in seconds
        current_time = datetime.datetime(2026, 6, 26, 12, 30, 0, 0)
        
        # State variables
        hr = 75.0  # Initial Heart Rate in BPM
        phase = 0.0
        
        timestamps: List[str] = []
        packet_ids: List[int] = []
        voltages: List[float] = []
        heart_rates: List[int] = []
        statuses: List[str] = []

        # Optimization: pre-calculate noise
        noise_samples = np.random.normal(0, 0.015, num_rows)  # Noise std_dev 0.015 mV
        
        # Heart rate random walk steps
        hr_steps = np.random.normal(0, 0.05, num_rows)

        for i in range(num_rows):
            # 1. Update Heart Rate with random walk, bounded
            hr += hr_steps[i]
            if hr < self.hr_min:
                hr = self.hr_min
            elif hr > self.hr_max:
                hr = self.hr_max

            # 2. Update phase based on current HR
            beat_duration = 60.0 / hr  # Duration of one beat in seconds
            phase = (phase + (dt / beat_duration)) % 1.0

            # 3. Generate clean voltage + noise
            clean_voltage = self.generate_sample(phase)
            voltage = round(clean_voltage + noise_samples[i], 3)
            
            # Format Timestamp: HH:MM:SS.mmm
            timestamp_str = current_time.strftime("%H:%M:%S.%f")[:-3]
            
            timestamps.append(timestamp_str)
            packet_ids.append(i + 1)
            voltages.append(voltage)
            heart_rates.append(int(round(hr)))
            statuses.append("OK")

            # Advance current time by dt
            current_time += datetime.timedelta(seconds=dt)

        # Create DataFrame
        df = pd.DataFrame({
            "Timestamp": timestamps,
            "Packet_ID": packet_ids,
            "Voltage_mV": voltages,
            "Heart_Rate": heart_rates,
            "Device_Status": statuses
        })

        return df

    @staticmethod
    def save_to_csv(df: pd.DataFrame, file_path: str) -> None:
        """
        Saves the telemetry DataFrame to a CSV file.
        Creates parent directories if they do not exist.

        Args:
            df: DataFrame to save.
            file_path: Absolute destination file path.
        """
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        df.to_csv(file_path, index=False)
