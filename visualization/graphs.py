"""
Graphs Module.
Generates Matplotlib and Seaborn plots of the ECG waveform (with anomaly annotations),
voltage distribution, compliance breakdown, and defect statistics.
"""

import os
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

import config

# Set styling context
sns.set_theme(style="whitegrid")
plt.rcParams.update({
    "font.size": 10,
    "axes.labelsize": 11,
    "axes.titlesize": 12,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "figure.titlesize": 14
})

class GraphGenerator:
    """
    Handles plotting of ECG sensor telemetry and validation status.
    Saves clean, high-DPI charts for reporting.
    """

    def __init__(self, output_dir: Optional[str] = None) -> None:
        """
        Initializes the generator with a destination directory.
        """
        self.output_dir = output_dir if output_dir is not None else config.GRAPHS_DIR
        os.makedirs(self.output_dir, exist_ok=True)

    def plot_ecg_waveform(self, 
                          df: pd.DataFrame, 
                          freeze_results: Dict[str, Any],
                          packet_results: Dict[str, Any]) -> str:
        """
        Plots a sample segment of the ECG waveform with highlights for spikes,
        freezes, flatlines, and packet drops.
        """
        plt.figure(figsize=(10, 4.5))
        
        # Take a subset for high resolution visualization (first 1000 points = 4 seconds)
        plot_limit = min(1000, len(df))
        sub_df = df.iloc[:plot_limit].copy()
        
        # Time axis in seconds
        time_sec = np.arange(len(sub_df)) / config.SAMPLING_RATE

        # Base ECG waveform
        plt.plot(time_sec, sub_df["Voltage_mV"], color="#0D9488", label="ECG Voltage (mV)", linewidth=1.2)

        # 1. Overlay Spikes (points exceeding ±5.0 mV)
        limit_mv = config.COMPLIANCE_RULES["VOLTAGE_RANGE_LIMIT_MV"]
        spikes = sub_df[np.abs(sub_df["Voltage_mV"]) > limit_mv]
        if not spikes.empty:
            plt.scatter(
                np.array(spikes.index) / config.SAMPLING_RATE,
                spikes["Voltage_mV"],
                color="#EF4444",
                marker="x",
                s=50,
                zorder=5,
                label="Voltage Spike (>±5mV)"
            )

        # 2. Overlay Frozen periods
        # Find freeze events starting within the window
        for start, length, val in freeze_results.get("freeze_events", []):
            if start < plot_limit:
                end = min(start + length, plot_limit)
                plt.axvspan(
                    start / config.SAMPLING_RATE,
                    end / config.SAMPLING_RATE,
                    color="#F59E0B",
                    alpha=0.3,
                    label="Sensor Frozen" if "Sensor Frozen" not in plt.gca().get_legend_handles_labels()[1] else ""
                )

        # 3. Overlay Flatline periods
        for start, length, val in freeze_results.get("flatline_events", []):
            if start < plot_limit:
                end = min(start + length, plot_limit)
                plt.axvspan(
                    start / config.SAMPLING_RATE,
                    end / config.SAMPLING_RATE,
                    color="#8B5CF6",
                    alpha=0.3,
                    label="Flatline (0.0 mV)" if "Flatline (0.0 mV)" not in plt.gca().get_legend_handles_labels()[1] else ""
                )

        # 4. Overlay Packet Drops
        # Detect packet drops in our window by checking gaps in Packet_ID
        pids = sub_df["Packet_ID"].tolist()
        for i in range(1, len(pids)):
            # If there's a gap between consecutive Packet_IDs (excluding large jumps)
            if pids[i] - pids[i-1] > 1 and pids[i] - pids[i-1] < 1000:
                drop_time = time_sec[i]
                plt.axvline(
                    drop_time,
                    color="#EF4444",
                    linestyle="--",
                    alpha=0.6,
                    linewidth=1.0,
                    label="Packet Loss Event" if "Packet Loss Event" not in plt.gca().get_legend_handles_labels()[1] else ""
                )

        plt.title("ECG Waveform Analysis (Sample Segment)", fontsize=13, fontweight="bold", pad=10)
        plt.xlabel("Time (seconds)")
        plt.ylabel("Amplitude (mV)")
        plt.xlim(0, time_sec[-1])
        plt.ylim(
            min(-6.0, sub_df["Voltage_mV"].min() - 1.0),
            max(6.0, sub_df["Voltage_mV"].max() + 1.0)
        )
        plt.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="none")
        plt.tight_layout()

        output_path = os.path.join(self.output_dir, "ecg_waveform.png")
        plt.savefig(output_path, dpi=150)
        plt.close()
        return output_path

    def plot_voltage_histogram(self, df: pd.DataFrame) -> str:
        """
        Plots a frequency distribution histogram of the ECG voltages (excluding spikes).
        """
        plt.figure(figsize=(6, 4))
        
        # Filter spikes for a clean normal distribution plot
        limit_mv = config.COMPLIANCE_RULES["VOLTAGE_RANGE_LIMIT_MV"]
        clean_voltages = df[np.abs(df["Voltage_mV"]) <= limit_mv]["Voltage_mV"]

        sns.histplot(clean_voltages, bins=60, kde=True, color="#0D9488", edgecolor="none", alpha=0.7)
        plt.title("Voltage Amplitude Distribution", fontsize=12, fontweight="bold", pad=10)
        plt.xlabel("Voltage (mV)")
        plt.ylabel("Sample Count")
        plt.tight_layout()

        output_path = os.path.join(self.output_dir, "voltage_histogram.png")
        plt.savefig(output_path, dpi=150)
        plt.close()
        return output_path

    def plot_compliance_pie(self, compliance_score: float) -> str:
        """
        Generates a pie chart displaying the compliance percentage.
        """
        plt.figure(figsize=(5, 5))
        
        sizes = [compliance_score, 100.0 - compliance_score]
        labels = ["Compliant Data", "Defective Data"]
        colors = ["#10B981", "#EF4444"]
        
        # Don't draw section if size is 0
        explode = (0, 0.1) if sizes[1] > 0 else (0, 0)

        plt.pie(
            sizes,
            explode=explode,
            labels=labels,
            colors=colors,
            autopct="%1.1f%%",
            shadow=False,
            startangle=140,
            textprops={"fontsize": 11, "fontweight": "bold"}
        )
        
        plt.title("ECG Compliance Dashboard", fontsize=13, fontweight="bold", pad=15)
        plt.tight_layout()

        output_path = os.path.join(self.output_dir, "compliance_pie.png")
        plt.savefig(output_path, dpi=150)
        plt.close()
        return output_path

    def plot_defect_distribution(self, 
                                 packet_results: Dict[str, Any], 
                                 voltage_results: Dict[str, Any], 
                                 timestamp_results: Dict[str, Any], 
                                 freeze_results: Dict[str, Any]) -> str:
        """
        Plots a bar chart showing the frequencies of the different defect categories.
        """
        plt.figure(figsize=(7, 4.5))

        defect_types = [
            "Packet Loss\n(Gaps)",
            "Voltage Spikes\n(Out-of-Bounds)",
            "Sensor Freeze\n(Repeats)",
            "Sensor Flatline\n(Grounding)",
            "Duplicate\nTimestamps",
            "Out-of-Order\nPackets"
        ]

        # Extract counts
        counts = [
            packet_results.get("missing_count", 0),
            voltage_results.get("spike_count", 0),
            len(freeze_results.get("freeze_events", [])),
            len(freeze_results.get("flatline_events", [])),
            timestamp_results.get("duplicate_count", 0),
            packet_results.get("out_of_order_count", 0) + timestamp_results.get("out_of_order_count", 0)
        ]

        # Create DataFrame for Seaborn
        data = pd.DataFrame({
            "Defect Category": defect_types,
            "Count": counts
        })

        # Palette
        colors = ["#EF4444" if c > 0 else "#6B7280" for c in counts]

        sns.barplot(x="Count", y="Defect Category", data=data, palette=colors, hue="Defect Category", legend=False)
        
        plt.title("Detected Hardware Defects Breakdown", fontsize=12, fontweight="bold", pad=10)
        plt.xlabel("Occurrence Count")
        plt.ylabel("")
        plt.xlim(0, max(counts) + 5 if max(counts) > 0 else 10)
        
        # Annotate bar counts
        for index, value in enumerate(counts):
            plt.text(value + 0.1, index, f" {value}", va="center", fontweight="bold", fontsize=10)

        plt.tight_layout()

        output_path = os.path.join(self.output_dir, "defect_distribution.png")
        plt.savefig(output_path, dpi=150)
        plt.close()
        return output_path

    def generate_all_plots(self,
                           df: pd.DataFrame,
                           packet_results: Dict[str, Any],
                           voltage_results: Dict[str, Any],
                           timestamp_results: Dict[str, Any],
                           freeze_results: Dict[str, Any],
                           compliance_score: float) -> Dict[str, str]:
        """
        Convenience method to generate and save all plots.
        """
        waveform_path = self.plot_ecg_waveform(df, freeze_results, packet_results)
        histogram_path = self.plot_voltage_histogram(df)
        pie_path = self.plot_compliance_pie(compliance_score)
        defect_path = self.plot_defect_distribution(
            packet_results, voltage_results, timestamp_results, freeze_results
        )

        return {
            "ecg_waveform": waveform_path,
            "voltage_histogram": histogram_path,
            "compliance_pie": pie_path,
            "defect_distribution": defect_path
        }
