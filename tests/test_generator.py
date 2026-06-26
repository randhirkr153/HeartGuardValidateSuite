"""
Tests for ECG Generator.
"""

import os
import unittest
import pandas as pd
import numpy as np

from simulator.ecg_generator import ECGGenerator
import config

class TestECGGenerator(unittest.TestCase):

    def setUp(self) -> None:
        self.generator = ECGGenerator(sampling_rate=250.0, seed=42)

    def test_generator_initialization(self) -> None:
        self.assertEqual(self.generator.sampling_rate, 250.0)
        self.assertEqual(self.generator.seed, 42)

    def test_gaussian_wave_boundary(self) -> None:
        # Test periodic boundary wrapping
        val1 = self.generator._gaussian_wave(0.01, peak=0.99, width=0.05, height=1.0)
        val2 = self.generator._gaussian_wave(0.99, peak=0.01, width=0.05, height=1.0)
        self.assertAlmostEqual(val1, val2, places=5)

    def test_generate_sample(self) -> None:
        # Sample value should be deterministic and realistic
        val_at_r = self.generator.generate_sample(0.40)  # R peak is at phase 0.40
        self.assertTrue(val_at_r > 1.5, f"R peak voltage should be high, got {val_at_r}")

    def test_generate_telemetry(self) -> None:
        num_rows = 100
        df = self.generator.generate_telemetry(num_rows)
        
        # Verify shape
        self.assertEqual(len(df), num_rows)
        self.assertEqual(list(df.columns), ["Timestamp", "Packet_ID", "Voltage_mV", "Heart_Rate", "Device_Status"])
        
        # Verify values range
        self.assertTrue(df["Voltage_mV"].max() <= 3.0)
        self.assertTrue(df["Voltage_mV"].min() >= -1.0)
        self.assertTrue(all(60 <= hr <= 100 for hr in df["Heart_Rate"]))

    def test_deterministic_output(self) -> None:
        g1 = ECGGenerator(seed=123)
        g2 = ECGGenerator(seed=123)
        
        df1 = g1.generate_telemetry(50)
        df2 = g2.generate_telemetry(50)
        
        pd.testing.assert_frame_equal(df1, df2)

    def test_save_to_csv(self) -> None:
        df = self.generator.generate_telemetry(10)
        temp_path = "data/temp_test_raw.csv"
        
        # Ensure cleanup
        if os.path.exists(temp_path):
            os.remove(temp_path)
            
        try:
            self.generator.save_to_csv(df, temp_path)
            self.assertTrue(os.path.exists(temp_path))
            loaded_df = pd.read_csv(temp_path)
            self.assertEqual(len(loaded_df), 10)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
