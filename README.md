# HeartGuard Validation Suite

Medical ECG Sensor Data Validation & Compliance Reporting System (V1.0)
**Author:** Randhir Kumar

---

## Introduction

The **HeartGuard Validation Suite** is a modular medical device verification framework built in Python. It simulates ECG sensor telemetry, injects realistic hardware defects, validates incoming data streams against regulatory compliance criteria, outputs diagnostic plots, and compiles a comprehensive PDF validation report.

This system is designed for medical device verification engineers to evaluate software verification pipelines locally without requiring physical sensor hardware.

---

## System Architecture

The project is structured with strict separation of concerns into distinct packages:

```
HeartGuard-Validation-Suite/
├── simulator/
│   ├── ecg_generator.py      # Synthetic ECG generator (P-QRS-T phase model)
│   └── fault_injector.py     # Parameterized hardware anomaly injector
├── validator/
│   ├── packet_validator.py   # Checks packet sequence (gaps, order, negative IDs)
│   ├── voltage_validator.py  # Calculates signal stats & detects out-of-range spikes
│   ├── timestamp_validator.py# Detects duplicate, disordered, or missing timestamps
│   ├── freeze_detector.py    # Detects sensor freezes and signal flatlines
│   └── compliance_checker.py # Evaluates aggregated telemetry metrics against medical rules
├── visualization/
│   └── graphs.py             # Generates telemetry plots & compliance charts
├── reports/
│   └── report_generator.py   # Compiles professional PDF reports via ReportLab
├── data/                     # Output directory for raw and corrupted log files
├── logs/                     # Output directory for execution logs
├── tests/                    # Unit and integration test suite
├── config.py                 # Central configurations and thresholds
├── main.py                   # Orchestrator and entry point
├── requirements.txt          # Package dependencies
└── README.md                 # System manual
```

---

## Installation & Setup

Ensure you have **Python 3.12+** installed.

1. Clone or download the repository into your local directory.
2. Install the package dependencies:
   ```bash
   pip install -r requirements.txt
   ```

---

## Usage Guide

The validation suite can be executed directly from `main.py` using the CLI.

### Running the Validation Pipeline

Run the pipeline with default configuration (100,000 rows):
```bash
python main.py
```

Run the pipeline with a specific dataset size (10,000 or 50,000 rows):
```bash
python main.py --rows 10000
```

*Note: The CLI returns exit code `0` if compliance checks PASS, and `1` if compliance checks FAIL.*

---

## Generated Deliverables

Upon completion, the system generates the following outputs in your workspace:

1. **`data/raw_ecg_log.csv`**: Raw, clean Lead II ECG signals.
2. **`data/corrupted_ecg_log.csv`**: ECG signals injected with packet drops, duplicate/ooo timestamps, flatlines, frozen values, and spikes.
3. **`logs/validation.log`**: Detailed audit logs tracking validation checks, specific spike events, and compliance summaries.
4. **`graphs/`**: Diagnostic plots used to visually verify telemetry quality.
   - `ecg_waveform.png`: ECG wave showing normal beats and highlights where packet drops, spikes, and freezes occurred.
   - `voltage_histogram.png`: Amplitude distribution of clean voltages.
   - `compliance_pie.png`: Summary of clean vs defective samples.
   - `defect_distribution.png`: Frequency breakdown of detected hardware defects.
5. **`Validation_Report.pdf`**: A high-fidelity, formatted compliance report summarizing device statistics, rules validation status (PASS/FAIL), visual charts, and specific engineering recommendations.

---

## Verification & Testing

The validation engine and simulator are backed by a robust suite of unit and integration tests.

### Running the Tests
To run all tests:
```bash
pytest
```

To run tests with a detailed coverage report:
```bash
pytest --cov=. --cov-report=term-missing tests/
```

The current test coverage stands at **95%** overall coverage across all package modules.
