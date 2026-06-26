"""
Packet Validator Module.
Analyzes Packet_ID sequence to detect missing, duplicate, negative, and out-of-order IDs.
"""

from typing import Dict, Any, List, Set
import pandas as pd

class PacketValidator:
    """
    Validates packet sequence and integrity.
    Detects packet drops, duplication, out-of-order delivery, and negative IDs.
    """

    def __init__(self) -> None:
        pass

    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyzes the Packet_ID column for anomalies.

        Args:
            df: The telemetry DataFrame.

        Returns:
            A dictionary containing packet validation metrics:
            - "total_packets": count of records in DataFrame
            - "missing_count": number of missing packet IDs (gaps)
            - "duplicate_count": number of duplicate packet IDs
            - "negative_count": number of negative packet IDs
            - "out_of_order_count": number of packets arriving out of order
            - "packet_loss_percent": percentage of packets lost
            - "corrupted_ids": list of invalid packet IDs
        """
        if df.empty or "Packet_ID" not in df.columns:
            return {
                "total_packets": 0,
                "missing_count": 0,
                "duplicate_count": 0,
                "negative_count": 0,
                "out_of_order_count": 0,
                "packet_loss_percent": 0.0,
                "corrupted_ids": []
            }

        packet_ids = df["Packet_ID"].tolist()
        total_packets = len(packet_ids)

        duplicate_count = 0
        negative_count = 0
        out_of_order_count = 0
        corrupted_ids: List[int] = []

        seen_ids: Set[int] = set()
        
        # Analyze packet sequence
        for i, pid in enumerate(packet_ids):
            if pid < 0:
                negative_count += 1
                corrupted_ids.append(pid)
            
            if pid in seen_ids:
                duplicate_count += 1
            else:
                seen_ids.add(pid)

            if i > 0:
                # Check for out-of-order sequence
                if pid < packet_ids[i - 1]:
                    out_of_order_count += 1

        # Calculate gaps (missing packets) in the sequence
        # We look at positive, non-corrupted packet IDs to find sequence boundaries
        valid_ids = [pid for pid in packet_ids if pid > 0 and pid < 500000] # exclude large jump outliers from boundary calc
        if valid_ids:
            min_id = min(valid_ids)
            max_id = max(valid_ids)
            # Gaps are IDs in the range [min_id, max_id] that are not in the DataFrame
            expected_set = set(range(min_id, max_id + 1))
            actual_set = set(valid_ids)
            missing_count = len(expected_set - actual_set)
        else:
            missing_count = 0

        # Calculate packet loss percentage
        # Expected packets is actual records + missing records
        expected_total = total_packets + missing_count
        packet_loss_percent = (missing_count / expected_total * 100.0) if expected_total > 0 else 0.0

        return {
            "total_packets": total_packets,
            "missing_count": missing_count,
            "duplicate_count": duplicate_count,
            "negative_count": negative_count,
            "out_of_order_count": out_of_order_count,
            "packet_loss_percent": round(packet_loss_percent, 3),
            "corrupted_ids": corrupted_ids
        }
