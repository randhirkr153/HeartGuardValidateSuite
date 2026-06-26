"""
Compliance Checker Module.
Evaluates validation metrics against medical rules and computes the overall compliance score.
"""

from typing import Dict, Any, Set
import pandas as pd
import numpy as np

import config

class ComplianceChecker:
    """
    Evaluates system compliance against medical regulations.
    Checks rules for packet loss, voltage ranges, timestamp integrity, freeze events, and flatlines.
    """

    def __init__(self, rules: Dict[str, Any] = config.COMPLIANCE_RULES) -> None:
        """
        Initializes the compliance checker.
        """
        self.rules = rules

    def evaluate(self, 
                 df: pd.DataFrame, 
                 packet_results: Dict[str, Any], 
                 voltage_results: Dict[str, Any], 
                 timestamp_results: Dict[str, Any], 
                 freeze_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluates the validation results against compliance rules.

        Args:
            df: The telemetry DataFrame.
            packet_results: Result dictionary from PacketValidator.
            voltage_results: Result dictionary from VoltageValidator.
            timestamp_results: Result dictionary from TimestampValidator.
            freeze_results: Result dictionary from FreezeDetector.

        Returns:
            A dictionary containing:
            - "rules_status": dict of rule_name -> {"value": val, "passed": bool}
            - "compliance_score": overall clean-data percentage
            - "compliance_result": "PASS" or "FAIL"
            - "defective_samples_count": total count of defective or missing samples
        """
        # 1. Identify all defective rows by index
        defective_indices: Set[int] = set()

        # Spikes
        voltages = df["Voltage_mV"].to_numpy()
        limit_mv = self.rules.get("VOLTAGE_RANGE_LIMIT_MV", 5.0)
        spike_indices = np.where(np.abs(voltages) > limit_mv)[0]
        defective_indices.update(spike_indices)

        # Freezes (indices of frozen segments)
        for start, length, _ in freeze_results.get("freeze_events", []):
            defective_indices.update(range(start, start + length))

        # Flatlines
        for start, length, _ in freeze_results.get("flatline_events", []):
            defective_indices.update(range(start, start + length))

        # Duplicate or negative/corrupted packet IDs
        packet_ids = df["Packet_ID"].tolist()
        seen_pids = set()
        for i, pid in enumerate(packet_ids):
            if pid < 0 or pid in seen_pids or pid > 500000:
                defective_indices.add(i)
            seen_pids.add(pid)

        # Duplicate or out-of-order timestamps
        # We can mark duplicate indices
        timestamps = df["Timestamp"].tolist()
        seen_timestamps = set()
        for i, ts in enumerate(timestamps):
            if ts in seen_timestamps:
                defective_indices.add(i)
            seen_timestamps.add(ts)

        # 2. Calculate compliance score
        missing_count = packet_results.get("missing_count", 0)
        defective_rows_count = len(defective_indices)
        
        total_errors = defective_rows_count + missing_count
        total_expected = len(df) + missing_count
        
        if total_expected > 0:
            compliance_score = (1.0 - (total_errors / total_expected)) * 100.0
        else:
            compliance_score = 0.0
            
        compliance_score = max(0.0, min(100.0, compliance_score))

        # 3. Check individual rule boundaries
        rules_status = {}

        # Packet Loss Rule (< 1.0%)
        loss_val = packet_results.get("packet_loss_percent", 0.0)
        rules_status["Packet Loss"] = {
            "value": f"{loss_val:.2f}%",
            "criteria": f"< {self.rules['MAX_PACKET_LOSS_PERCENT']}%",
            "passed": loss_val < self.rules["MAX_PACKET_LOSS_PERCENT"]
        }

        # Voltage Range Rule (±5.0 mV)
        # Spike count must be 0
        spike_cnt = voltage_results.get("spike_count", 0)
        rules_status["Voltage Range"] = {
            "value": f"{spike_cnt} Spikes",
            "criteria": "0 Spikes",
            "passed": spike_cnt == 0
        }

        # Duplicate Timestamp Rule (0)
        dup_ts_cnt = timestamp_results.get("duplicate_count", 0)
        rules_status["Duplicate Timestamp"] = {
            "value": str(dup_ts_cnt),
            "criteria": "0",
            "passed": dup_ts_cnt == 0
        }

        # Frozen Samples Rule (< 50 consecutive)
        max_freeze = freeze_results.get("max_consecutive_freeze", 0)
        rules_status["Frozen Samples"] = {
            "value": f"{max_freeze} consecutive",
            "criteria": f"< {self.rules['MAX_CONSECUTIVE_FREEZES']}",
            "passed": max_freeze < self.rules["MAX_CONSECUTIVE_FREEZES"]
        }

        # Flatline Rule (0 occurrences)
        flatline_cnt = len(freeze_results.get("flatline_events", []))
        rules_status["Flatline"] = {
            "value": f"{flatline_cnt} events",
            "criteria": "0",
            "passed": flatline_cnt == 0
        }

        # Overall Compliance Score Rule (>= 95%)
        rules_status["Compliance Score"] = {
            "value": f"{compliance_score:.2f}%",
            "criteria": f"> {self.rules['MIN_COMPLIANCE_SCORE']}%",
            "passed": compliance_score >= self.rules["MIN_COMPLIANCE_SCORE"]
        }

        # Determine overall result
        all_passed = all(status["passed"] for status in rules_status.values())
        compliance_result = "PASS" if all_passed else "FAIL"

        return {
            "rules_status": rules_status,
            "compliance_score": round(compliance_score, 2),
            "compliance_result": compliance_result,
            "defective_samples_count": total_errors
        }
