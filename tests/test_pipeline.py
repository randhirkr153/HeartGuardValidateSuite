"""
Integration tests for the full pipeline.
"""

import os
import unittest
import pandas as pd
import logging

import config
from main import run_pipeline, setup_logging

class TestPipeline(unittest.TestCase):

    def setUp(self) -> None:
        # Save old config paths
        self.old_raw = config.RAW_ECG_LOG_PATH
        self.old_corrupted = config.CORRUPTED_ECG_LOG_PATH
        self.old_report = config.REPORT_PATH
        self.old_log = config.LOG_PATH
        self.old_graphs = config.GRAPHS_DIR
        
        # Setup temporary directories and files
        self.test_dir = os.path.join(config.BASE_DIR, "tests", "temp_test_run")
        self.test_graphs_dir = os.path.join(self.test_dir, "graphs")
        os.makedirs(self.test_graphs_dir, exist_ok=True)
        
        config.RAW_ECG_LOG_PATH = os.path.join(self.test_dir, "test_raw.csv")
        config.CORRUPTED_ECG_LOG_PATH = os.path.join(self.test_dir, "test_corrupted.csv")
        config.REPORT_PATH = os.path.join(self.test_dir, "Test_Validation_Report.pdf")
        config.LOG_PATH = os.path.join(self.test_dir, "test_validation.log")
        config.GRAPHS_DIR = self.test_graphs_dir

    def tearDown(self) -> None:
        # Clean up files
        for filepath in [config.RAW_ECG_LOG_PATH, config.CORRUPTED_ECG_LOG_PATH, config.REPORT_PATH, config.LOG_PATH]:
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except Exception:
                    pass
                    
        # Clean up test graphs
        if os.path.exists(self.test_graphs_dir):
            for filename in os.listdir(self.test_graphs_dir):
                try:
                    os.remove(os.path.join(self.test_graphs_dir, filename))
                except Exception:
                    pass
            try:
                os.rmdir(self.test_graphs_dir)
            except Exception:
                pass
                
        if os.path.exists(self.test_dir):
            try:
                os.rmdir(self.test_dir)
            except Exception:
                pass
                
        # Restore old config paths
        config.RAW_ECG_LOG_PATH = self.old_raw
        config.CORRUPTED_ECG_LOG_PATH = self.old_corrupted
        config.REPORT_PATH = self.old_report
        config.LOG_PATH = self.old_log
        config.GRAPHS_DIR = self.old_graphs

    def test_pipeline_integration(self) -> None:
        logger = setup_logging(config.LOG_PATH)
        
        # Run with 1000 rows for speed in testing, which is enough to execute all code paths
        success = run_pipeline(total_rows=1000, logger=logger)
        
        # The integration test should verify files are created
        self.assertTrue(os.path.exists(config.RAW_ECG_LOG_PATH))
        self.assertTrue(os.path.exists(config.CORRUPTED_ECG_LOG_PATH))
        self.assertTrue(os.path.exists(config.REPORT_PATH))
        self.assertTrue(os.path.exists(config.LOG_PATH))
        
        # Verify charts were created
        self.assertTrue(os.path.exists(os.path.join(self.test_graphs_dir, "ecg_waveform.png")))
        self.assertTrue(os.path.exists(os.path.join(self.test_graphs_dir, "voltage_histogram.png")))
        self.assertTrue(os.path.exists(os.path.join(self.test_graphs_dir, "compliance_pie.png")))
        self.assertTrue(os.path.exists(os.path.join(self.test_graphs_dir, "defect_distribution.png")))
