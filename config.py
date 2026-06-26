"""
HeartGuard Validation Suite Configuration Module.
Defines parameters for ECG simulation, hardware defect injection, and validation thresholds.
"""

import os
from typing import Dict, Any

# ==============================================================================
# Simulation & Telemetry Settings
# ==============================================================================
# Total rows to generate. Can be 10000, 50000, or 100000.
TOTAL_ROWS: int = 100000

# Sampling rate in Hz (number of samples per second)
SAMPLING_RATE: float = 250.0

# Heart rate range in Beats Per Minute (BPM)
HEART_RATE_MIN: float = 60.0
HEART_RATE_MAX: float = 100.0

# Base voltage range for normal ECG in mV
NORMAL_VOLTAGE_MIN: float = -2.5
NORMAL_VOLTAGE_MAX: float = 2.5

# Random seed for reproducibility
RANDOM_SEED: int = 42

# ==============================================================================
# Fault Injection Settings
# ==============================================================================
# Percentage of packets to drop (Packet Loss)
PACKET_DROP_PERCENT: float = 1.0  # e.g., 1.0%

# Percentage of samples to inject with voltage spikes
SPIKE_PERCENT: float = 0.3        # e.g., 0.3%
SPIKE_MIN_MV: float = 10.0        # absolute value must exceed 5.0 mV to be a spike
SPIKE_MAX_MV: float = 35.0

# Length of consecutive frozen sensor samples
FREEZE_LENGTH: int = 100          # consecutive samples
FREEZE_COUNT: int = 2             # number of freeze events to inject

# Flatline injection parameters
FLATLINE_LENGTH: int = 100        # consecutive samples with 0.0 mV
FLATLINE_COUNT: int = 1           # number of flatline events to inject

# Number of out-of-order timestamp sequence events
DISORDER_COUNT: int = 5           # number of swaps to perform

# Percentage of timestamps to duplicate
DUPLICATE_TIMESTAMP_PERCENT: float = 0.2  # % of rows to duplicate

# Percentage of packets to corrupt IDs for (e.g. negative, large jump, duplicate)
CORRUPTED_ID_PERCENT: float = 0.2

# ==============================================================================
# Medical Compliance Rules
# ==============================================================================
COMPLIANCE_RULES: Dict[str, Any] = {
    "MAX_PACKET_LOSS_PERCENT": 1.0,      # PASS if < 1.0%
    "VOLTAGE_RANGE_LIMIT_MV": 5.0,        # PASS if absolute voltage values <= 5.0 mV
    "MAX_DUPLICATE_TIMESTAMPS": 0,        # PASS if 0 duplicate timestamps
    "MAX_CONSECUTIVE_FREEZES": 50,       # PASS if < 50 consecutive frozen samples
    "MAX_FLATLINES": 0,                  # PASS if 0 flatlines
    "MIN_COMPLIANCE_SCORE": 95.0         # PASS if compliance score >= 95.0%
}

# ==============================================================================
# System Path Settings
# ==============================================================================
BASE_DIR: str = os.path.dirname(os.path.abspath(__file__))
DATA_DIR: str = os.path.join(BASE_DIR, "data")
GRAPHS_DIR: str = os.path.join(BASE_DIR, "graphs")
LOGS_DIR: str = os.path.join(BASE_DIR, "logs")

# Outputs
RAW_ECG_LOG_PATH: str = os.path.join(DATA_DIR, "raw_ecg_log.csv")
CORRUPTED_ECG_LOG_PATH: str = os.path.join(DATA_DIR, "corrupted_ecg_log.csv")
REPORT_PATH: str = os.path.join(BASE_DIR, "Validation_Report.pdf")
LOG_PATH: str = os.path.join(LOGS_DIR, "validation.log")
