"""
Tests for validators.
"""

import unittest
import pandas as pd
import numpy as np

from validator.packet_validator import PacketValidator
from validator.voltage_validator import VoltageValidator
from validator.timestamp_validator import TimestampValidator
from validator.freeze_detector import FreezeDetector

class TestValidators(unittest.TestCase):

    def test_packet_validator(self) -> None:
        validator = PacketValidator()
        
        # 1. Test clean sequence
        clean_df = pd.DataFrame({"Packet_ID": [1, 2, 3, 4, 5]})
        res = validator.validate(clean_df)
        self.assertEqual(res["missing_count"], 0)
        self.assertEqual(res["duplicate_count"], 0)
        self.assertEqual(res["negative_count"], 0)
        self.assertEqual(res["out_of_order_count"], 0)
        self.assertEqual(res["packet_loss_percent"], 0.0)

        # 2. Test missing sequence gaps
        gap_df = pd.DataFrame({"Packet_ID": [1, 2, 5, 6]})  # 3 and 4 are missing
        res = validator.validate(gap_df)
        self.assertEqual(res["missing_count"], 2)
        # expected total = 4 + 2 = 6, loss = 2 / 6 = 33.333%
        self.assertAlmostEqual(res["packet_loss_percent"], 33.333, places=3)

        # 3. Test duplicates
        dup_df = pd.DataFrame({"Packet_ID": [1, 2, 2, 3]})
        res = validator.validate(dup_df)
        self.assertEqual(res["duplicate_count"], 1)

        # 4. Test negative IDs
        neg_df = pd.DataFrame({"Packet_ID": [1, -2, 3]})
        res = validator.validate(neg_df)
        self.assertEqual(res["negative_count"], 1)

        # 5. Test out of order IDs
        ooo_df = pd.DataFrame({"Packet_ID": [1, 3, 2, 4]})
        res = validator.validate(ooo_df)
        self.assertEqual(res["out_of_order_count"], 1)

    def test_voltage_validator(self) -> None:
        validator = VoltageValidator(limit_mv=5.0)
        
        # 1. Test clean signal
        clean_voltages = [0.1, 0.2, 0.3, 0.2, 0.1]
        clean_df = pd.DataFrame({"Voltage_mV": clean_voltages})
        res = validator.validate(clean_df)
        self.assertEqual(res["spike_count"], 0)
        self.assertEqual(res["noise_count"], 0)
        self.assertAlmostEqual(res["mean_voltage"], 0.18, places=3)
        self.assertAlmostEqual(res["max_voltage"], 0.3, places=3)
        self.assertAlmostEqual(res["min_voltage"], 0.1, places=3)
        self.assertAlmostEqual(res["median_voltage"], 0.2, places=3)

        # 2. Test spikes
        spike_df = pd.DataFrame({"Voltage_mV": [0.1, 15.0, 0.2, -12.0]})
        res = validator.validate(spike_df)
        self.assertEqual(res["spike_count"], 2)

        # 3. Test high frequency noise
        # Step difference > 0.6 mV without exceeding ±5.0 mV spike limits
        noise_df = pd.DataFrame({"Voltage_mV": [0.1, 0.9, 0.2, 1.0, 0.3]})
        res = validator.validate(noise_df)
        # steps: 0.1->0.9 (diff 0.8 > 0.6), 0.9->0.2 (diff 0.7 > 0.6), 0.2->1.0 (diff 0.8 > 0.6), 1.0->0.3 (diff 0.7 > 0.6)
        self.assertEqual(res["noise_count"], 4)

    def test_timestamp_validator(self) -> None:
        validator = TimestampValidator(sampling_rate=250.0)
        
        # 1. Test clean timestamps (4ms intervals)
        clean_df = pd.DataFrame({"Timestamp": ["12:00:00.000", "12:00:00.004", "12:00:00.008"]})
        res = validator.validate(clean_df)
        self.assertEqual(res["duplicate_count"], 0)
        self.assertEqual(res["out_of_order_count"], 0)
        self.assertEqual(res["missing_count"], 0)

        # 2. Test duplicates
        dup_df = pd.DataFrame({"Timestamp": ["12:00:00.000", "12:00:00.000", "12:00:00.004"]})
        res = validator.validate(dup_df)
        self.assertEqual(res["duplicate_count"], 1)

        # 3. Test out of order
        ooo_df = pd.DataFrame({"Timestamp": ["12:00:00.004", "12:00:00.000", "12:00:00.008"]})
        res = validator.validate(ooo_df)
        self.assertEqual(res["out_of_order_count"], 1)

        # 4. Test missing timestamps (gap > 6ms)
        # Jump from 000 to 012 is 12ms. Expected is 4ms. Gap is 8ms -> missing 2 samples
        gap_df = pd.DataFrame({"Timestamp": ["12:00:00.000", "12:00:00.012"]})
        res = validator.validate(gap_df)
        self.assertEqual(res["missing_count"], 2)

    def test_freeze_detector(self) -> None:
        # Using limit_consecutive = 5 for short tests
        detector = FreezeDetector(limit_consecutive=5)
        
        # 1. Test clean signal
        clean_df = pd.DataFrame({"Voltage_mV": [0.1, 0.2, 0.1, 0.2, 0.1, 0.2]})
        res = detector.validate(clean_df)
        self.assertFalse(res["freeze_detected"])
        self.assertFalse(res["flatline_detected"])
        self.assertEqual(res["max_consecutive_freeze"], 0)
        self.assertEqual(res["max_consecutive_flatline"], 0)

        # 2. Test freeze (consecutive identical values != 0)
        freeze_df = pd.DataFrame({"Voltage_mV": [0.1, 0.8, 0.8, 0.8, 0.8, 0.8, 0.2]})
        res = detector.validate(freeze_df)
        self.assertTrue(res["freeze_detected"])
        self.assertFalse(res["flatline_detected"])
        self.assertTrue(res["sensor_disconnected"])
        self.assertEqual(res["max_consecutive_freeze"], 5)
        self.assertEqual(len(res["freeze_events"]), 1)

        # 3. Test flatline (consecutive identical values == 0)
        flatline_df = pd.DataFrame({"Voltage_mV": [0.1, 0.0, 0.0, 0.0, 0.0, 0.0, 0.3]})
        res = detector.validate(flatline_df)
        self.assertFalse(res["freeze_detected"])
        self.assertTrue(res["flatline_detected"])
        self.assertEqual(res["max_consecutive_flatline"], 5)
        self.assertEqual(len(res["flatline_events"]), 1)
