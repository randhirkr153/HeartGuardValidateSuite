"""
HeartGuard Validation Suite Orchestrator.
Main entry point to execute the ECG simulation, fault injection, validation checks,
visualization generation, and PDF compliance report compiler.
"""

import os
import sys
import argparse
import logging
import json
import datetime
from typing import Dict, Any
import pandas as pd
import numpy as np

import config
from simulator.ecg_generator import ECGGenerator
from simulator.fault_injector import FaultInjector
from validator.packet_validator import PacketValidator
from validator.voltage_validator import VoltageValidator
from validator.timestamp_validator import TimestampValidator
from validator.freeze_detector import FreezeDetector
from validator.compliance_checker import ComplianceChecker
from visualization.graphs import GraphGenerator
from reports.report_generator import ReportGenerator

def setup_logging(log_file: str) -> logging.Logger:
    """
    Sets up custom logging to print to console and write to the validation log file.
    """
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    
    logger = logging.getLogger("HeartGuard")
    logger.setLevel(logging.DEBUG)
    
    # Clean previous handlers if any (re-runs in interactive envs)
    logger.handlers.clear()
    
    # File handler (logs everything)
    file_handler = logging.FileHandler(log_file, mode="w", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    # Match the format from the SRS (simple prefixes)
    file_formatter = logging.Formatter("%(levelname)s | %(message)s")
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    # Console handler (logs INFO and above)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter("%(levelname)s: %(message)s")
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    return logger

def parse_arguments() -> argparse.Namespace:
    """
    Parses command line arguments for the orchestrator.
    """
    parser = argparse.ArgumentParser(description="HeartGuard Validation Suite")
    parser.add_argument(
        "--rows", 
        type=int, 
        choices=[10000, 50000, 100000],
        default=config.TOTAL_ROWS,
        help="Number of ECG telemetry rows to generate (default: 100,000)"
    )
    return parser.parse_args()

def run_pipeline(total_rows: int, logger: logging.Logger) -> bool:
    """
    Orchestrates the simulation, injection, validation, plotting, and reporting pipeline.
    """
    logger.info("Initializing HeartGuard Validation Suite...")
    
    # Ensure folders exist
    os.makedirs(config.DATA_DIR, exist_ok=True)
    os.makedirs(config.GRAPHS_DIR, exist_ok=True)
    os.makedirs(config.LOGS_DIR, exist_ok=True)

    # ==============================================================================
    # Step 1: Generate Raw ECG Telemetry
    # ==============================================================================
    logger.info(f"Generating {total_rows:,} rows of clean ECG telemetry...")
    generator = ECGGenerator(seed=config.RANDOM_SEED)
    raw_df = generator.generate_telemetry(total_rows)
    generator.save_to_csv(raw_df, config.RAW_ECG_LOG_PATH)
    logger.info(f"Clean ECG data saved to {config.RAW_ECG_LOG_PATH}")

    # ==============================================================================
    # Step 2: Inject Hardware Faults
    # ==============================================================================
    logger.info("Injecting hardware faults and defects...")
    injector = FaultInjector(seed=config.RANDOM_SEED)
    corrupted_df = injector.inject_all_faults(raw_df)
    injector.inject_all_faults(raw_df).to_csv(config.CORRUPTED_ECG_LOG_PATH, index=False)
    logger.info(f"Faulty ECG data saved to {config.CORRUPTED_ECG_LOG_PATH}")

    # ==============================================================================
    # Step 3: Load Telemetry Log for Validation
    # ==============================================================================
    logger.info("Loading ECG telemetry logs for validation...")
    try:
        df = pd.read_csv(config.CORRUPTED_ECG_LOG_PATH)
        # Log formatted as requested in SRS
        logger.info(f"Loaded CSV {len(df)} rows")
    except Exception as e:
        logger.error(f"Failed to read corrupted log CSV: {e}")
        return False

    # ==============================================================================
    # Step 4: Run Validation Engine Checks
    # ==============================================================================
    logger.info("Running telemetry validation pipeline...")
    
    # 4.1 Packet Validation
    packet_validator = PacketValidator()
    packet_res = packet_validator.validate(df)
    if packet_res["missing_count"] > 0:
        logger.info(f"Packet loss detected {packet_res['missing_count']} packets")
    if packet_res["duplicate_count"] > 0:
        logger.warning(f"Duplicate Packet IDs detected: {packet_res['duplicate_count']} occurrences")
    if packet_res["negative_count"] > 0:
        logger.warning(f"Corrupted negative Packet IDs detected: {packet_res['negative_count']} occurrences")

    # 4.2 Voltage Validation
    voltage_validator = VoltageValidator()
    voltage_res = voltage_validator.validate(df)
    
    # Log individual voltage spikes (limit to first 10 console logs to prevent flooding, but log all to file)
    # To log to file but limit console, we can check spikes.
    # Actually, we can search for spikes in the df
    spikes_df = df[np.abs(df["Voltage_mV"]) > config.COMPLIANCE_RULES["VOLTAGE_RANGE_LIMIT_MV"]]
    logged_spikes = 0
    for _, row in spikes_df.iterrows():
        msg = f"Voltage spike Packet {int(row['Packet_ID'])}: {row['Voltage_mV']} mV"
        if logged_spikes < 10:
            logger.warning(msg)
        else:
            # Write to file directly to avoid console flooding, using logger.debug or direct file writing.
            # But the Logger debug handler will catch it and write to file.
            logger.debug(msg)
        logged_spikes += 1
        
    if logged_spikes > 10:
        logger.warning(f"... and {logged_spikes - 10} more voltage spikes logged to debug log")

    # 4.3 Timestamp Validation
    timestamp_validator = TimestampValidator()
    timestamp_res = timestamp_validator.validate(df)
    if timestamp_res["duplicate_count"] > 0:
        logger.warning(f"Duplicate timestamps detected: {timestamp_res['duplicate_count']} occurrences")
    if timestamp_res["out_of_order_count"] > 0:
        logger.warning(f"Out-of-order timestamps detected: {timestamp_res['out_of_order_count']} occurrences")

    # 4.4 Freeze Detection
    freeze_detector = FreezeDetector(limit_consecutive=50)
    freeze_res = freeze_detector.validate(df)
    if freeze_res["freeze_detected"]:
        logger.warning(f"Sensor freeze detected! Longest run: {freeze_res['max_consecutive_freeze']} samples. Status: Sensor disconnected")
    if freeze_res["flatline_detected"]:
        logger.warning(f"Sensor flatline detected! Longest run: {freeze_res['max_consecutive_flatline']} samples.")

    # ==============================================================================
    # Step 5: Compliance Checker
    # ==============================================================================
    compliance_checker = ComplianceChecker()
    compliance_res = compliance_checker.evaluate(
        df, packet_res, voltage_res, timestamp_res, freeze_res
    )
    
    score = compliance_res["compliance_score"]
    result = compliance_res["compliance_result"]
    
    # Print result to logs matching the requested format:
    # "PASS Compliance Score 97%" or "FAIL Compliance Score 89%"
    if result == "PASS":
        logger.info(f"PASS Compliance Score {score:.1f}%")
    else:
        logger.warning(f"FAIL Compliance Score {score:.1f}%")

    # ==============================================================================
    # Step 6: Generate Visualization Plots
    # ==============================================================================
    logger.info("Generating visualization diagnostics...")
    graph_gen = GraphGenerator()
    graph_paths = graph_gen.generate_all_plots(
        df, packet_res, voltage_res, timestamp_res, freeze_res, score
    )
    logger.info("Diagnostics charts saved in graphs/ directory")

    # ==============================================================================
    # Step 7: Compile PDF Validation Report
    # ==============================================================================
    logger.info("Compiling PDF compliance validation report...")
    report_gen = ReportGenerator()
    report_path = report_gen.generate_report(
        df, packet_res, voltage_res, timestamp_res, freeze_res, compliance_res, graph_paths
    )
    logger.info(f"PDF Validation Report successfully generated: {report_path}")

    # ==============================================================================
    # Step 8: Save JS Results for HTML Dashboard
    # ==============================================================================
    logger.info("Saving results to data/results.js for interactive dashboard...")
    def convert_tuples(obj):
        if isinstance(obj, list):
            return [convert_tuples(i) for i in obj]
        elif isinstance(obj, tuple):
            return list(obj)
        elif isinstance(obj, dict):
            return {k: convert_tuples(v) for k, v in obj.items()}
        return obj

    serializable_freeze = convert_tuples(freeze_res)

    results_data = {
        "compliance_score": score,
        "compliance_result": result,
        "total_packets": len(df),
        "defective_samples_count": compliance_res["defective_samples_count"],
        "rules_status": compliance_res["rules_status"],
        "voltage_results": voltage_res,
        "packet_results": packet_res,
        "timestamp_results": timestamp_res,
        "freeze_results": serializable_freeze,
        "date_generated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    results_js_path = os.path.join(config.DATA_DIR, "results.js")
    with open(results_js_path, "w", encoding="utf-8") as f:
        f.write(f"window.validationResults = {json.dumps(results_data, indent=2)};")
    logger.info(f"Dashboard data saved to {results_js_path}")
    
    logger.info("HeartGuard Validation Suite run complete.")
    return result == "PASS"

def main() -> None:
    """
    Application main function.
    """
    args = parse_arguments()
    logger = setup_logging(config.LOG_PATH)
    
    try:
        success = run_pipeline(args.rows, logger)
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.exception(f"Unhandled exception in pipeline execution: {e}")
        sys.exit(2)

if __name__ == "__main__":
    main()
