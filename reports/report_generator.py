"""
Validation Report Generator Module.
Creates a professional PDF compliance report using ReportLab with tables, charts, and recommendations.
"""

import os
import datetime
from typing import Dict, Any, List, Optional
import pandas as pd

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

import config

class ReportGenerator:
    """
    Generates a production-quality PDF validation report.
    Presents simulation config, validation summary, tables of defects, signal statistics,
    and embedded dashboard charts.
    """

    def __init__(self, output_path: Optional[str] = None) -> None:
        self.output_path = output_path if output_path is not None else config.REPORT_PATH
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)

    def _draw_header_footer(self, canvas, doc) -> None:
        """
        Draws page numbers and running header/footer.
        """
        canvas.saveState()
        
        # Draw Header
        canvas.setFont("Helvetica-Bold", 8)
        canvas.setFillColor(colors.HexColor("#475569"))
        canvas.drawString(54, 750, "HEARTGUARD VALIDATION SUITE — COMPLIANCE REPORT")
        canvas.setStrokeColor(colors.HexColor("#CBD5E1"))
        canvas.setLineWidth(0.5)
        canvas.line(54, 742, 558, 742)
        
        # Draw Footer
        canvas.setFont("Helvetica", 8)
        canvas.drawString(54, 40, f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        canvas.drawRightString(558, 40, f"Page {doc.page}")
        canvas.line(54, 52, 558, 52)
        
        canvas.restoreState()

    def generate_report(self,
                        df: pd.DataFrame,
                        packet_results: Dict[str, Any],
                        voltage_results: Dict[str, Any],
                        timestamp_results: Dict[str, Any],
                        freeze_results: Dict[str, Any],
                        compliance_results: Dict[str, Any],
                        graph_paths: Dict[str, str]) -> str:
        """
        Builds the PDF document using Platypus flowables.
        """
        # Set up document
        doc = SimpleDocTemplate(
            self.output_path,
            pagesize=letter,
            leftMargin=54,  # 0.75 in
            rightMargin=54,
            topMargin=72,   # 1.0 in (leaving space for running header)
            bottomMargin=72
        )

        styles = getSampleStyleSheet()
        
        # Define custom ParagraphStyles
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#1E3A8A"),
            spaceAfter=6
        )

        subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#475569"),
            spaceAfter=20
        )

        section_heading = ParagraphStyle(
            "SectionHeading",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#1E3A8A"),
            spaceBefore=12,
            spaceAfter=8,
            keepWithNext=True
        )

        body_style = ParagraphStyle(
            "ReportBody",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#334155")
        )

        body_bold = ParagraphStyle(
            "ReportBodyBold",
            parent=body_style,
            fontName="Helvetica-Bold"
        )

        meta_label_style = ParagraphStyle(
            "MetaLabel",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#475569")
        )

        meta_val_style = ParagraphStyle(
            "MetaVal",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#1E293B")
        )

        table_header_style = ParagraphStyle(
            "TableHeader",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=colors.white
        )

        table_cell_style = ParagraphStyle(
            "TableCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#334155")
        )

        table_cell_bold = ParagraphStyle(
            "TableCellBold",
            parent=table_cell_style,
            fontName="Helvetica-Bold"
        )

        pass_badge_style = ParagraphStyle(
            "PassBadge",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#15803D")
        )

        fail_badge_style = ParagraphStyle(
            "FailBadge",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#B91C1C")
        )

        story = []

        # ==============================================================================
        # 1. Header block
        # ==============================================================================
        story.append(Paragraph("HeartGuard Validation Suite", title_style))
        story.append(Paragraph(
            "Medical ECG Device Compliance Verification Report | Version 1.0",
            subtitle_style
        ))

        # ==============================================================================
        # 2. Executive Summary Block
        # ==============================================================================
        result = compliance_results["compliance_result"]
        score = compliance_results["compliance_score"]
        
        status_bg = "#DCFCE7" if result == "PASS" else "#FEE2E2"
        status_text_color = "#15803D" if result == "PASS" else "#B91C1C"
        
        summary_html = f"""
        <b>Validation Status:</b> <font color="{status_text_color}"><b>{result}</b></font><br/>
        <b>Overall Compliance Score:</b> <b>{score:.2f}%</b> (Threshold: &gt; 95.0%)<br/>
        <b>Telemetry Processed:</b> {len(df):,} packets | <b>Defects Count:</b> {compliance_results["defective_samples_count"]:,} anomalies
        """

        summary_para = Paragraph(summary_html, ParagraphStyle(
            "SummaryText",
            parent=body_style,
            fontSize=11,
            leading=16,
            textColor=colors.HexColor("#1E293B")
        ))

        summary_table = Table([[summary_para]], colWidths=[504])
        summary_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(status_bg)),
            ("BOX", (0, 0), (-1, -1), 1.5, colors.HexColor(status_text_color)),
            ("TOPPADDING", (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
            ("LEFTPADDING", (0, 0), (-1, -1), 15),
            ("RIGHTPADDING", (0, 0), (-1, -1), 15),
        ]))
        story.append(summary_table)
        story.append(Spacer(1, 15))

        # ==============================================================================
        # 3. Project Information & Metadata Table
        # ==============================================================================
        meta_data = [
            [
                Paragraph("Verification Engineer:", meta_label_style), Paragraph("Randhir Kumar", meta_val_style),
                Paragraph("Sampling Rate:", meta_label_style), Paragraph(f"{config.SAMPLING_RATE} Hz", meta_val_style)
            ],
            [
                Paragraph("Target System Version:", meta_label_style), Paragraph("V1.0", meta_val_style),
                Paragraph("Row Settings:", meta_label_style), Paragraph(f"{config.TOTAL_ROWS:,} rows", meta_val_style)
            ],
            [
                Paragraph("Report Date:", meta_label_style), Paragraph(datetime.datetime.now().strftime("%Y-%m-%d"), meta_val_style),
                Paragraph("Injected Defect Seed:", meta_label_style), Paragraph(str(config.RANDOM_SEED), meta_val_style)
            ]
        ]
        
        meta_table = Table(meta_data, colWidths=[120, 130, 110, 144])
        meta_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 15))

        # ==============================================================================
        # 4. Compliance Rules Table
        # ==============================================================================
        story.append(Paragraph("Medical Compliance Rules Validation", section_heading))
        
        rules_data = [
            [
                Paragraph("Compliance Rule", table_header_style),
                Paragraph("Required Criteria", table_header_style),
                Paragraph("Measured Value", table_header_style),
                Paragraph("Status", table_header_style)
            ]
        ]

        for rule, details in compliance_results["rules_status"].items():
            badge = Paragraph("PASS", pass_badge_style) if details["passed"] else Paragraph("FAIL", fail_badge_style)
            rules_data.append([
                Paragraph(rule, table_cell_bold),
                Paragraph(details["criteria"], table_cell_style),
                Paragraph(details["value"], table_cell_style),
                badge
            ])

        rules_table = Table(rules_data, colWidths=[160, 120, 120, 104])
        rules_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A8A")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(rules_table)
        story.append(Spacer(1, 15))

        # ==============================================================================
        # 5. Signal Statistics Table
        # ==============================================================================
        story.append(Paragraph("ECG Signal Statistics Summary", section_heading))
        
        # Calculate heart rate range
        hr_min = df["Heart_Rate"].min()
        hr_max = df["Heart_Rate"].max()
        hr_mean = df["Heart_Rate"].mean()

        stats_data = [
            [
                Paragraph("Metric Description", table_header_style),
                Paragraph("Value", table_header_style),
                Paragraph("Metric Description", table_header_style),
                Paragraph("Value", table_header_style)
            ],
            [
                Paragraph("Voltage Max (mV)", table_cell_style),
                Paragraph(f"{voltage_results['max_voltage']:.3f}", table_cell_style),
                Paragraph("Heart Rate Min (BPM)", table_cell_style),
                Paragraph(str(hr_min), table_cell_style)
            ],
            [
                Paragraph("Voltage Min (mV)", table_cell_style),
                Paragraph(f"{voltage_results['min_voltage']:.3f}", table_cell_style),
                Paragraph("Heart Rate Max (BPM)", table_cell_style),
                Paragraph(str(hr_max), table_cell_style)
            ],
            [
                Paragraph("Voltage Mean (mV)", table_cell_style),
                Paragraph(f"{voltage_results['mean_voltage']:.3f}", table_cell_style),
                Paragraph("Heart Rate Mean (BPM)", table_cell_style),
                Paragraph(f"{hr_mean:.1f}", table_cell_style)
            ],
            [
                Paragraph("Voltage Median (mV)", table_cell_style),
                Paragraph(f"{voltage_results['median_voltage']:.3f}", table_cell_style),
                Paragraph("Noise Sample Count", table_cell_style),
                Paragraph(f"{voltage_results['noise_count']:,}", table_cell_style)
            ],
            [
                Paragraph("Voltage Std Dev (mV)", table_cell_style),
                Paragraph(f"{voltage_results['std_dev']:.3f}", table_cell_style),
                Paragraph("Total Telemetry Rows", table_cell_style),
                Paragraph(f"{len(df):,}", table_cell_style)
            ]
        ]

        stats_table = Table(stats_data, colWidths=[150, 102, 150, 102])
        stats_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F8FAFC"), colors.white]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(stats_table)
        
        # Break to page 2 for charts and recommendations
        story.append(PageBreak())

        # ==============================================================================
        # Page 2: Visual Diagnostics
        # ==============================================================================
        story.append(Paragraph("ECG Signal Diagnostic Charts", section_heading))
        
        # Load charts
        waveform_img = Image(graph_paths["ecg_waveform"], width=6.5*inch, height=2.925*inch)
        story.append(waveform_img)
        story.append(Spacer(1, 10))

        # Compliance Pie and Defect distribution side by side
        pie_img = Image(graph_paths["compliance_pie"], width=3.1*inch, height=3.1*inch)
        defect_img = Image(graph_paths["defect_distribution"], width=3.3*inch, height=2.3*inch)

        # Place charts inside a borderless table
        charts_table = Table([[pie_img, defect_img]], colWidths=[3.25*inch, 3.25*inch])
        charts_table.setStyle(TableStyle([
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(charts_table)
        story.append(Spacer(1, 15))

        # ==============================================================================
        # 6. Recommendations / Action Items
        # ==============================================================================
        story.append(Paragraph("Compliance Findings & Engineering Recommendations", section_heading))
        
        recs = []
        if result == "PASS":
            recs.append("<b>Device Compliance:</b> The device meets all medical compliance criteria. No modifications required.")
            recs.append("<b>Recommendation 1:</b> Continue routine testing during sensor firmware updates.")
            recs.append("<b>Recommendation 2:</b> Archive this report as part of the Design History File (DHF).")
        else:
            recs.append("<b>Device Compliance:</b> <font color='red'><b>FAIL</b></font> — The sensor logs exceeded acceptable compliance limits.")
            
            if not compliance_results["rules_status"]["Packet Loss"]["passed"]:
                recs.append("<b>Packet Loss Warning:</b> Loss exceeds 1%. Inspect RF transmitter connection, antenna alignment, or increase bluetooth output buffer size to mitigate packet drop.")
            if not compliance_results["rules_status"]["Voltage Range"]["passed"]:
                recs.append("<b>Voltage Spike Alert:</b> Voltage spikes detected outside limits (±5 mV). Inspect electrode skin contact, check system ground loops, or add low-pass filters to clean analog input.")
            if not compliance_results["rules_status"]["Frozen Samples"]["passed"]:
                recs.append("<b>Sensor Frozen Alert:</b> Frozen data detected (>50 identical samples). Verify ADC interrupt routine and sensor sleep states. Ensure sensor SPI/I2C communication does not lock.")
            if not compliance_results["rules_status"]["Flatline"]["passed"]:
                recs.append("<b>Flatline Alert:</b> Flatline events detected (0.0 mV). Check for lead disconnections, electrode falloff detection circuitry, or sensor power failure.")
            if not compliance_results["rules_status"]["Duplicate Timestamp"]["passed"]:
                recs.append("<b>Duplicate Timestamps:</b> Duplicate timestamps indicate clock jitter or packet duplication in firmware telemetry scheduler. Check scheduling clock source.")

            recs.append("<b>General Recommendation:</b> Rectify the above defect sources and re-run the HeartGuard Validation Suite before submitting for FDA 510(k) approval.")

        bullet_points = []
        for rec in recs:
            bullet_points.append([Paragraph("•", body_style), Paragraph(rec, body_style)])

        bullet_table = Table(bullet_points, colWidths=[15, 489])
        bullet_table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        story.append(bullet_table)

        # Build PDF and call header/footer drawer
        doc.build(story, onFirstPage=self._draw_header_footer, onLaterPages=self._draw_header_footer)
        return self.output_path
