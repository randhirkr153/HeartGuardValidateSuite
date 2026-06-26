"""
Tests for Compliance Checker.
"""

import unittest
import pandas as pd

from validator.compliance_checker import ComplianceChecker

class TestComplianceChecker(unittest.TestCase):

    def setUp(self) -> None:
        self.checker = ComplianceChecker()
        # Create a basic dataframe with 10 rows
        self.df = pd.DataFrame({
            "Packet_ID": list(range(1, 11)),
            "Timestamp": [f"12:00:00.{i*4:03d}" for i in range(10)],
            "Voltage_mV": [0.1] * 10,
            "Heart_Rate": [75] * 10,
            "Device_Status": ["OK"] * 10
        })

    def test_compliance_evaluation_pass(self) -> None:
        # All checks indicating 0 defects / perfect compliance
        packet_res = {"missing_count": 0, "duplicate_count": 0, "negative_count": 0, "out_of_order_count": 0, "packet_loss_percent": 0.0}
        voltage_res = {"spike_count": 0, "noise_count": 0, "min_voltage": 0.1, "max_voltage": 0.1, "mean_voltage": 0.1, "median_voltage": 0.1, "std_dev": 0.0}
        timestamp_res = {"duplicate_count": 0, "out_of_order_count": 0, "missing_count": 0}
        freeze_res = {"freeze_events": [], "flatline_events": [], "freeze_detected": False, "flatline_detected": False, "max_consecutive_freeze": 0, "max_consecutive_flatline": 0}

        res = self.checker.evaluate(self.df, packet_res, voltage_res, timestamp_res, freeze_res)
        
        self.assertEqual(res["compliance_result"], "PASS")
        self.assertEqual(res["compliance_score"], 100.0)
        self.assertEqual(res["defective_samples_count"], 0)

    def test_compliance_evaluation_fail_critical_rule(self) -> None:
        # Check that violating a critical rule (e.g. duplicate timestamp > 0) fails compliance
        # even if compliance score is > 95%
        packet_res = {"missing_count": 0, "duplicate_count": 0, "negative_count": 0, "out_of_order_count": 0, "packet_loss_percent": 0.0}
        voltage_res = {"spike_count": 0, "noise_count": 0, "min_voltage": 0.1, "max_voltage": 0.1, "mean_voltage": 0.1, "median_voltage": 0.1, "std_dev": 0.0}
        
        # 1 duplicate timestamp
        timestamp_res = {"duplicate_count": 1, "out_of_order_count": 0, "missing_count": 0}
        
        freeze_res = {"freeze_events": [], "flatline_events": [], "freeze_detected": False, "flatline_detected": False, "max_consecutive_freeze": 0, "max_consecutive_flatline": 0}

        # Modify DataFrame to contain duplicate timestamps to match actual evaluation
        self.df.at[1, "Timestamp"] = self.df.loc[0, "Timestamp"]

        res = self.checker.evaluate(self.df, packet_res, voltage_res, timestamp_res, freeze_res)
        
        # Should FAIL overall status because of duplicate timestamp critical rule (which must be 0)
        self.assertEqual(res["compliance_result"], "FAIL")
        # 1 duplicate row out of 10 total expected = 90% score
        self.assertEqual(res["compliance_score"], 90.0)

    def test_compliance_score_calculation(self) -> None:
        # Inject various defects and verify compliance score
        # Let's say: 1 missing packet, 1 spike
        packet_res = {"missing_count": 1, "duplicate_count": 0, "negative_count": 0, "out_of_order_count": 0, "packet_loss_percent": 9.09}
        voltage_res = {"spike_count": 1, "noise_count": 0, "min_voltage": -10.0, "max_voltage": 0.1, "mean_voltage": 0.1, "median_voltage": 0.1, "std_dev": 0.0}
        timestamp_res = {"duplicate_count": 0, "out_of_order_count": 0, "missing_count": 0}
        freeze_res = {"freeze_events": [], "flatline_events": [], "freeze_detected": False, "flatline_detected": False, "max_consecutive_freeze": 0, "max_consecutive_flatline": 0}

        # Mutate the dataframe to reflect 1 spike at index 5
        self.df.at[5, "Voltage_mV"] = -10.0

        res = self.checker.evaluate(self.df, packet_res, voltage_res, timestamp_res, freeze_res)
        
        # Expected: total rows = 10, missing = 1. Expected total = 11.
        # Defective rows: index 5 (spike) -> 1 defective row.
        # Total errors = 1 (spike) + 1 (missing) = 2 errors.
        # Score = 100 * (1 - 2/11) = 81.82%
        self.assertEqual(res["compliance_result"], "FAIL")
        self.assertEqual(res["compliance_score"], 81.82)
