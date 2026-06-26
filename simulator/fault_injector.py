"""
Hardware Fault Injector Module.
Injects packet loss, voltage spikes, frozen values, duplicate/disordered timestamps, flatlines,
and corrupted packet IDs into a clean ECG telemetry DataFrame.
"""

import random
from typing import List
import pandas as pd
import numpy as np

import config

class FaultInjector:
    """
    Simulates hardware defects in ECG telemetry data.
    Provides methods to inject various categories of anomalies and defects for validator verification.
    """

    def __init__(self,
                 seed: int = config.RANDOM_SEED,
                 packet_drop_percent: float = config.PACKET_DROP_PERCENT,
                 spike_percent: float = config.SPIKE_PERCENT,
                 freeze_length: int = config.FREEZE_LENGTH,
                 freeze_count: int = config.FREEZE_COUNT,
                 flatline_length: int = config.FLATLINE_LENGTH,
                 flatline_count: int = config.FLATLINE_COUNT,
                 disorder_count: int = config.DISORDER_COUNT,
                 duplicate_timestamp_percent: float = config.DUPLICATE_TIMESTAMP_PERCENT,
                 corrupted_id_percent: float = config.CORRUPTED_ID_PERCENT) -> None:
        """
        Initializes the injector with custom rate and size configurations.
        """
        self.seed = seed
        self.packet_drop_percent = packet_drop_percent
        self.spike_percent = spike_percent
        self.freeze_length = freeze_length
        self.freeze_count = freeze_count
        self.flatline_length = flatline_length
        self.flatline_count = flatline_count
        self.disorder_count = disorder_count
        self.duplicate_timestamp_percent = duplicate_timestamp_percent
        self.corrupted_id_percent = corrupted_id_percent

    def inject_packet_loss(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Deletes random packets to simulate data loss during transmission.
        """
        if len(df) <= 10 or self.packet_drop_percent <= 0:
            return df

        drop_size = int(len(df) * (self.packet_drop_percent / 100.0))
        if drop_size == 0:
            return df

        # Exclude first and last records to keep boundaries clean for validation
        candidate_indices = df.index[1:-1]
        drop_indices = np.random.choice(candidate_indices, size=drop_size, replace=False)
        
        # Drop rows and reset pandas index, keeping the Packet_ID column as-is (with gaps)
        df_dropped = df.drop(drop_indices).reset_index(drop=True)
        return df_dropped

    def inject_voltage_spikes(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Replaces random voltage measurements with extreme non-physiological values.
        """
        if len(df) == 0 or self.spike_percent <= 0:
            return df

        spike_size = int(len(df) * (self.spike_percent / 100.0))
        if spike_size == 0:
            return df

        spike_indices = np.random.choice(df.index, size=spike_size, replace=False)
        for idx in spike_indices:
            sign = np.random.choice([-1, 1])
            # Generate a spike between config.SPIKE_MIN_MV and config.SPIKE_MAX_MV
            spike_val = sign * np.random.uniform(config.SPIKE_MIN_MV, config.SPIKE_MAX_MV)
            df.at[idx, "Voltage_mV"] = round(spike_val, 3)

        return df

    def inject_frozen_sensor(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Simulates frozen sensor reading by repeating a single voltage reading multiple times.
        """
        n = len(df)
        if n <= self.freeze_length or self.freeze_count <= 0:
            return df

        for _ in range(self.freeze_count):
            # Select a random start point ensuring the freeze fits
            start_idx = np.random.randint(0, n - self.freeze_length)
            freeze_val = df.loc[start_idx, "Voltage_mV"]
            # Set the voltage for the block to freeze_val
            df.loc[start_idx : start_idx + self.freeze_length - 1, "Voltage_mV"] = freeze_val

        return df

    def inject_duplicate_timestamps(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Duplicates timestamps across adjacent rows.
        """
        n = len(df)
        if n <= 10 or self.duplicate_timestamp_percent <= 0:
            return df

        dup_size = int(n * (self.duplicate_timestamp_percent / 100.0))
        if dup_size == 0:
            return df

        # Choose random rows (avoiding the first row) and sort them
        dup_indices = np.random.choice(df.index[1:], size=dup_size, replace=False)
        for idx in sorted(dup_indices):
            df.at[idx, "Timestamp"] = df.loc[idx - 1, "Timestamp"]

        return df

    def inject_timestamp_disorder(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Reorders small sections of packets to simulate out-of-order delivery.
        """
        n = len(df)
        if n <= 5 or self.disorder_count <= 0:
            return df

        for _ in range(self.disorder_count):
            # Pick a starting index where we can swap 3 rows
            idx = np.random.randint(1, n - 3)
            # Reorder three rows: move idx to idx+2, idx+1 to idx, and idx+2 to idx+1
            # E.g., original: [510, 511, 512] -> [511, 512, 510]
            row_idx = df.iloc[idx].copy()
            row_idx_1 = df.iloc[idx + 1].copy()
            row_idx_2 = df.iloc[idx + 2].copy()

            df.iloc[idx] = row_idx_1
            df.iloc[idx + 1] = row_idx_2
            df.iloc[idx + 2] = row_idx

        return df

    def inject_flatlines(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Sets a segment of voltages to a constant 0.0 mV.
        """
        n = len(df)
        if n <= self.flatline_length or self.flatline_count <= 0:
            return df

        for _ in range(self.flatline_count):
            start_idx = np.random.randint(0, n - self.flatline_length)
            df.loc[start_idx : start_idx + self.flatline_length - 1, "Voltage_mV"] = 0.0

        return df

    def inject_corrupted_packet_ids(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Corrupts packet IDs to be negative, duplicate, or have large jumps.
        """
        n = len(df)
        if n <= 10 or self.corrupted_id_percent <= 0:
            return df

        corrupt_size = int(n * (self.corrupted_id_percent / 100.0))
        if corrupt_size == 0:
            return df

        # Choose random rows and sort them
        corrupt_indices = np.random.choice(df.index[1:], size=corrupt_size, replace=False)
        for idx in sorted(corrupt_indices):
            corruption_type = np.random.choice(["negative", "duplicate", "jump"])
            current_id = int(df.loc[idx, "Packet_ID"])

            if corruption_type == "negative":
                df.at[idx, "Packet_ID"] = -current_id
            elif corruption_type == "duplicate":
                df.at[idx, "Packet_ID"] = int(df.loc[idx - 1, "Packet_ID"])
            else:  # jump
                df.at[idx, "Packet_ID"] = current_id + 10000

        return df

    def inject_all_faults(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Applies all fault injections to a copy of the clean telemetry DataFrame.
        """
        if self.seed is not None:
            random.seed(self.seed)
            np.random.seed(self.seed)

        # Work on a deep copy of the dataframe
        corrupted_df = df.copy()

        # Injections (order matters: packet loss first, then other manipulations)
        corrupted_df = self.inject_packet_loss(corrupted_df)
        corrupted_df = self.inject_voltage_spikes(corrupted_df)
        corrupted_df = self.inject_frozen_sensor(corrupted_df)
        corrupted_df = self.inject_duplicate_timestamps(corrupted_df)
        corrupted_df = self.inject_timestamp_disorder(corrupted_df)
        corrupted_df = self.inject_flatlines(corrupted_df)
        corrupted_df = self.inject_corrupted_packet_ids(corrupted_df)

        return corrupted_df
