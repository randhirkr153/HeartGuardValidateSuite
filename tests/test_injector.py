"""
Tests for Fault Injector.
"""

import unittest
import pandas as pd
import numpy as np

from simulator.fault_injector import FaultInjector

class TestFaultInjector(unittest.TestCase):

    def setUp(self) -> None:
        # Create a clean dummy DataFrame mimicking ECG telemetry
        timestamps = [
            f"12:30:00.{i*4:03d}" for i in range(150)
        ]  # 150 rows, 4ms steps
        self.clean_df = pd.DataFrame({
            "Timestamp": timestamps,
            "Packet_ID": list(range(1, 151)),
            "Voltage_mV": [round(0.5 + 0.1 * (i % 5), 3) for i in range(150)],
            "Heart_Rate": [75] * 150,
            "Device_Status": ["OK"] * 150
        })
        self.injector = FaultInjector(seed=42)

    def test_inject_packet_loss(self) -> None:
        # Test default packet drop of 1.0%
        # 150 * 0.01 = 1.5 -> 1 packet dropped
        self.injector.packet_drop_percent = 5.0  # 150 * 0.05 = 7.5 -> 7 rows
        res_df = self.injector.inject_packet_loss(self.clean_df)
        self.assertEqual(len(res_df), len(self.clean_df) - 7)

    def test_inject_voltage_spikes(self) -> None:
        self.injector.spike_percent = 10.0  # 150 * 0.10 = 15 spikes
        res_df = self.injector.inject_voltage_spikes(self.clean_df.copy())
        
        # Check that we have values exceeding standard ECG bounds
        spikes = res_df[np.abs(res_df["Voltage_mV"]) > 5.0]
        self.assertEqual(len(spikes), 15)

    def test_inject_frozen_sensor(self) -> None:
        self.injector.freeze_count = 1
        self.injector.freeze_length = 20
        res_df = self.injector.inject_frozen_sensor(self.clean_df.copy())
        
        # Look for a run of 20 identical voltages
        voltages = res_df["Voltage_mV"].tolist()
        has_freeze = False
        for i in range(len(voltages) - 20):
            sub = voltages[i:i+20]
            if len(set(sub)) == 1:
                has_freeze = True
                break
        self.assertTrue(has_freeze)

    def test_inject_duplicate_timestamps(self) -> None:
        self.injector.duplicate_timestamp_percent = 10.0  # 15 rows
        res_df = self.injector.inject_duplicate_timestamps(self.clean_df.copy())
        
        # Count identical adjacent timestamps
        dups = 0
        ts = res_df["Timestamp"].tolist()
        for i in range(1, len(ts)):
            if ts[i] == ts[i-1]:
                dups += 1
        self.assertEqual(dups, 15)

    def test_inject_timestamp_disorder(self) -> None:
        self.injector.disorder_count = 2
        res_df = self.injector.inject_timestamp_disorder(self.clean_df.copy())
        
        # Out of order timestamps count
        out_of_order = 0
        ts = res_df["Timestamp"].tolist()
        for i in range(1, len(ts)):
            if ts[i] < ts[i-1]:
                out_of_order += 1
        self.assertTrue(out_of_order > 0)

    def test_inject_flatlines(self) -> None:
        self.injector.flatline_count = 1
        self.injector.flatline_length = 30
        res_df = self.injector.inject_flatlines(self.clean_df.copy())
        
        # Check for 30 consecutive 0.0 values
        voltages = res_df["Voltage_mV"].tolist()
        has_flatline = False
        for i in range(len(voltages) - 30):
            sub = voltages[i:i+30]
            if all(v == 0.0 for v in sub):
                has_flatline = True
                break
        self.assertTrue(has_flatline)

    def test_inject_corrupted_packet_ids(self) -> None:
        self.injector.corrupted_id_percent = 10.0  # 15 rows
        res_df = self.injector.inject_corrupted_packet_ids(self.clean_df.copy())
        
        pids = res_df["Packet_ID"].tolist()
        
        # Check if we have duplicate, negative, or large jump IDs
        corruptions = 0
        seen = set()
        for i, pid in enumerate(pids):
            if pid < 0 or pid in seen or pid > 5000:
                corruptions += 1
            seen.add(pid)
            
        self.assertEqual(corruptions, 15)

    def test_inject_all_faults(self) -> None:
        self.injector.packet_drop_percent = 5.0
        self.injector.spike_percent = 5.0
        self.injector.duplicate_timestamp_percent = 5.0
        self.injector.corrupted_id_percent = 5.0
        
        res_df = self.injector.inject_all_faults(self.clean_df)
        self.assertNotEqual(len(res_df), len(self.clean_df))  # packet drops
        # Check some modifications exist
        spikes = res_df[np.abs(res_df["Voltage_mV"]) > 5.0]
        self.assertTrue(len(spikes) > 0)
