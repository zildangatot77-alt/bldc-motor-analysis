"""Professional vector PDF reports without browser or Kaleido dependencies."""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
import math
from typing import Any
from xml.sax.saxutils import escape

import pandas as pd
from core.preprocessing import parse_bool
from reportlab.graphics.shapes import Drawing, Line, PolyLine, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether,
)


NAVY = colors.HexColor("#101d35")
BLUE = colors.HexColor("#2575e8")
TEAL = colors.HexColor("#079c91")
PALE = colors.HexColor("#eef4fb")
MUTED = colors.HexColor("#596a7e")


def _text(value: Any) -> str:
    """Escape uploaded content so it cannot become ReportLab paragraph markup."""
    return escape(str(value).replace("\x00", "")).replace("\n", "<br/>")


def _number(value: Any, decimals: int = 3) -> str:
    try:
        number = float(value)
        return f"{number:,.{decimals}f}" if math.isfinite(number) else "Tidak tersedia"
    except (TypeError, ValueError):
        return "Tidak tersedia"


def _get(value: Any, key: str, default: Any = None) -> Any:
    if isinstance(value, dict):
        return value.get(key, default)
    return getattr(value, key, default)


def _simulated(frame: pd.DataFrame) -> bool:
    if "is_simulated" not in frame:
        return False
    values = frame["is_simulated"].dropna()
    return bool(values.astype(str).str.lower().isin(["true", "1"]).any())


def _valid_measurements(frame: pd.DataFrame) -> pd.DataFrame:
    if "valid_flag" not in frame:
        return frame
    return frame.loc[parse_bool(frame["valid_flag"])].copy()


def _chart(frame: pd.DataFrame, x: str, y: str, title: str, color=BLUE) -> Drawing | None:
    if x not in frame or y not in frame:
        return None
    frame = _valid_measurements(frame)
    clean = frame[[x, y]].apply(pd.to_numeric, errors="coerce").replace([float("inf"), -float("inf")], float("nan")).dropna()
    if len(clean) < 2:
        return None
    clean = clean.sort_values(x)
    if len(clean) > 600:
        clean = clean.iloc[::max(1, math.ceil(len(clean) / 600))]
    x_values, y_values = clean[x].tolist(), clean[y].tolist()
    x_low, x_high = min(x_values), max(x_values)
    y_low, y_high = min(y_values), max(y_values)
    if x_high == x_low:
        x_high += 1
    if y_high == y_low:
        y_high += 1
    padding = (y_high - y_low) * 0.08
    y_low, y_high = y_low - padding, y_high + padding
    width, height = 468, 174
    left, bottom, plot_width, plot_height = 58, 36, 390, 110
    drawing = Drawing(width, height)
    drawing.add(Rect(0, 0, width, height, fillColor=PALE, strokeColor=None, rx=8, ry=8))
    drawing.add(String(15, height - 20, title, fontName="Helvetica-Bold", fontSize=10, fillColor=NAVY))
    for fraction in (0, 0.5, 1):
        py = bottom + fraction * plot_height
        drawing.add(Line(left, py, left + plot_width, py, strokeColor=colors.HexColor("#dce6f1"), strokeWidth=0.5))
        drawing.add(String(left - 7, py - 3, _number(y_low + fraction * (y_high - y_low), 0), fontSize=7, textAnchor="end", fillColor=MUTED))
    points = []
    for xv, yv in zip(x_values, y_values):
        points.extend([left + (xv - x_low) / (x_high - x_low) * plot_width, bottom + (yv - y_low) / (y_high - y_low) * plot_height])
    drawing.add(PolyLine(points, strokeColor=color, strokeWidth=1.5, fillColor=None))
    drawing.add(String(left, 21, _number(x_low, 1), fontSize=7, fillColor=MUTED))
    drawing.add(String(left + plot_width, 21, _number(x_high, 1), fontSize=7, textAnchor="end", fillColor=MUTED))
    drawing.add(String(left + plot_width / 2, 8, x, fontSize=7, textAnchor="middle", fillColor=MUTED))
    drawing.add(String(15, bottom + plot_height / 2, y, fontSize=7, fillColor=MUTED, angle=90))
    return drawing


def generate_report(
    frame: pd.DataFrame,
    model: Any = None,
    metrics: dict[str, Any] | None = None,
    integration: Any = None,
    metadata: dict[str, Any] | None = None,
) -> bytes:
    """Build a PDF from actual supplied calculations; never invent missing results.

    ``metadata`` may contain experiment_name, operator, motor, esc, institution,
    calibration_count, validation_count and interpretation (list of strings).
    """
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        raise ValueError("Laporan memerlukan dataset yang berisi sampel.")
    valid_measurements = _valid_measurements(frame)
    excluded_count = len(frame) - len(valid_measurements)
    details = metadata or {}
    measurements = metrics or {}
    output = BytesIO()
    document = SimpleDocTemplate(
        output, pagesize=(595.28, 841.89), rightMargin=1.9 * cm,
        leftMargin=1.9 * cm, topMargin=1.7 * cm, bottomMargin=1.8 * cm,
        title="PrototypePerformance | BLDC Analytics Lab", author=str(details.get("operator", "PrototypePerformance")),
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="ReportTitle", fontName="Helvetica-Bold", fontSize=23, leading=27, textColor=NAVY, spaceAfter=12))
    styles.add(ParagraphStyle(name="ReportSection", fontName="Helvetica-Bold", fontSize=13, leading=18, textColor=BLUE, spaceBefore=17, spaceAfter=8))
    styles.add(ParagraphStyle(name="ReportBody", fontName="Helvetica", fontSize=9, leading=14, textColor=NAVY, alignment=TA_LEFT, spaceAfter=6))
    styles.add(ParagraphStyle(name="ReportSmall", fontName="Helvetica", fontSize=7.5, leading=11, textColor=MUTED))
    story: list[Any] = []

    def paragraph(value: Any, style: str = "ReportBody") -> Paragraph:
        return Paragraph(_text(value), styles[style])

    def table(rows: list[list[Any]], widths: list[int] | None = None) -> None:
        content = [[paragraph(cell, "ReportSmall") for cell in row] for row in rows]
        result = Table(content, colWidths=widths or [160, 307], hAlign="LEFT", repeatRows=1)
        result.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), PALE),
            ("LINEBELOW", (0, 0), (-1, 0), 0.7, colors.HexColor("#cddcef")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        story.append(result)

    story.append(paragraph("PROTOTYPEPERFORMANCE", "ReportSmall"))
    story.append(Spacer(1, 8))
    story.append(paragraph("BLDC Analytics Lab", "ReportTitle"))
    story.append(paragraph("Sistem Evaluasi Karakteristik dan Kinerja Motor BLDC Drone Berbasis ESC Menggunakan Metode Numerik"))
    classification = "DEMO / SIMULASI - BUKAN PENGUKURAN NYATA" if _simulated(frame) else "DATA IMPOR / PENGUKURAN - PROVENANS SESUAI DATASET"
    story.append(paragraph(classification, "ReportSection"))
    if _simulated(frame) and frame["is_simulated"].astype(str).str.lower().isin(["false", "0"]).any():
        story.append(paragraph("Dataset memuat campuran simulasi dan data non-simulasi. Pisahkan keduanya sebelum menarik kesimpulan eksperimen."))
    story.append(paragraph(f"Dibuat: {datetime.now(timezone.utc).isoformat(timespec='seconds')} (UTC)", "ReportSmall"))
    story.append(paragraph("01 / Identitas eksperimen", "ReportSection"))
    table([
        ["Parameter", "Keterangan"],
        ["Nama eksperimen", details.get("experiment_name", "Eksperimen BLDC")],
        ["Operator / penulis", details.get("operator", "Belum diisi")],
        ["Motor / ESC", f"{details.get('motor', 'Tidak dicatat')} / {details.get('esc', 'Tidak dicatat')}"],
        ["Kondisi eksperimen", details.get("condition", "Tidak dicatat")],
        ["Institusi", details.get("institution", "Proyek Metode Numerik - Teknik Elektronika")],
        ["Session ID", ", ".join(frame.get("session_id", pd.Series(dtype=str)).dropna().astype(str).unique()) or "Tidak tersedia"],
        ["Motor ID", ", ".join(frame.get("motor_id", pd.Series(dtype=str)).dropna().astype(str).unique()) or "Tidak tersedia"],
    ])
    story.append(paragraph("02 / Ringkasan dataset dan asal sensor", "ReportSection"))
    rows = [["Parameter", "Nilai"], ["Jumlah sampel", len(frame)],
            ["Sampel valid / dikecualikan", f"{len(valid_measurements)} / {excluded_count}"],
            ["Kolom", ", ".join(map(str, frame.columns))]]
    for column, label in [("source", "Sumber dataset"), ("voltage_source", "Sumber tegangan"), ("current_source", "Sumber arus"), ("test_type", "Jenis pengujian")]:
        if column in frame:
            rows.append([label, ", ".join(frame[column].dropna().astype(str).unique()) or "Tidak dicatat"])
    if "time_s" in frame:
        times = pd.to_numeric(frame["time_s"], errors="coerce").dropna()
        if not times.empty:
            rows.append(["Rentang waktu", f"{_number(times.min())} sampai {_number(times.max())} s (periksa batas antar-sesi)"])
    if "timestamp_utc" in frame:
        timestamps = pd.to_datetime(frame["timestamp_utc"], errors="coerce", utc=True).dropna()
        if not timestamps.empty:
            rows.append(["Timestamp UTC awal / akhir", f"{timestamps.min().isoformat()} / {timestamps.max().isoformat()}"])
    for column, label in [("rpm", "RPM maksimum"), ("power_w", "Daya maksimum (W)")]:
        if column in valid_measurements:
            rows.append([label, _number(pd.to_numeric(valid_measurements[column], errors="coerce").max())])
    table(rows)
    if excluded_count:
        story.append(paragraph(f"Peringatan kualitas: {excluded_count} sampel bertanda valid_flag=False dikecualikan dari KPI maksimum dan grafik sensor. Jumlah sampel total tetap mencakup seluruh baris dataset; interval energi mengikuti validasi integrasi."))
    story.append(paragraph("03 / Metode dan hasil regresi", "ReportSection"))
    story.append(paragraph("Least Squares manual menggunakan a = [n SUM(xy) - SUM(x) SUM(y)] / [n SUM(x^2) - SUM(x)^2] dan b = mean(y) - a mean(x). Model: RPM = a x throttle_pct + b. NumPy hanya memverifikasi hasil implementasi."))
    if model is not None:
        rows = [["Parameter", "Hasil"], ["Persamaan", f"RPM = {_number(_get(model, 'slope'), 6)} x throttle (%) + {_number(_get(model, 'intercept'), 6)}"],
                ["Koefisien NumPy a / b", f"{_number(_get(model, 'numpy_slope'), 6)} / {_number(_get(model, 'numpy_intercept'), 6)}"],
                ["Sampel kalibrasi", details.get("calibration_count", _get(model, "sample_count", "Lihat metadata model"))],
                ["Sampel validasi", details.get("validation_count", "Tidak dipisahkan / belum tersedia")],
                ["Sesi kalibrasi", ", ".join(map(str, details.get("calibration_sessions", []))) or "Lihat metadata model"],
                ["Sesi validasi", ", ".join(map(str, details.get("validation_sessions", []))) or "Belum tersedia"]]
        for key, label in [("rmse", "RMSE (RPM)"), ("mae", "MAE (RPM)"), ("r_squared", "R-squared"), ("mape_pct", "MAPE (%)")]:
            if key in measurements:
                rows.append([label, _number(measurements[key], 5)])
        table(rows)
        sums = _get(model, "sums", {})
        if sums:
            story.append(paragraph("Jumlah perhitungan manual: " + "; ".join(f"{key}={_number(value, 5)}" for key, value in sums.items()), "ReportSmall"))
    else:
        story.append(paragraph("Model regresi belum dikalibrasi atau dataset belum memenuhi syarat. Tidak ada koefisien maupun metrik yang diasumsikan."))
    story.append(paragraph("Kalibrasi dan validasi harus dipisahkan berdasarkan sesi atau pengulangan eksperimen. Metrik pada data kalibrasi adalah goodness of fit, bukan bukti generalisasi ke sesi baru."))
    story.append(paragraph("04 / Integrasi energi listrik", "ReportSection"))
    story.append(paragraph("Daya P_i = V_i I_i. Kontribusi interval E_i = 0.5 (P_i + P_(i+1)) (t_(i+1) - t_i). Energi total adalah jumlah interval valid; Wh = joule / 3600. Batas antar-sesi dan gap yang ditolak tidak boleh dijembatani."))
    if details.get("integration_max_gap_s") is not None:
        story.append(paragraph(f"Batas gap yang digunakan untuk seluruh perhitungan laporan: {_number(details['integration_max_gap_s'])} s."))
    if integration is not None:
        manual = _get(integration, "energy_j")
        reference = _get(integration, "numpy_energy_j")
        difference = abs(float(manual) - float(reference)) if manual is not None and reference is not None else None
        relative = difference / abs(float(reference)) * 100 if difference is not None and reference else None
        rows = [["Parameter", "Hasil"], ["Trapezoidal manual", f"{_number(manual, 6)} J / {_number(_get(integration, 'energy_wh'), 6)} Wh"],
                ["Verifikasi NumPy", f"{_number(reference, 6)} J"], ["Selisih absolut / relatif", f"{_number(difference, 9)} J / {_number(relative, 9)} %"]]
        if details.get("reference_energy_j") is not None:
            reference_sensor = details["reference_energy_j"]
            rows.append(["Referensi alat independen", f"{_number(reference_sensor)} J (identitas: {details.get('reference_instrument', 'tidak dicatat')})"])
            try:
                sensor_difference = abs(float(manual) - float(reference_sensor))
                sensor_relative = sensor_difference / abs(float(reference_sensor)) * 100 if reference_sensor else None
                rows.append(["Selisih terhadap alat independen", f"{_number(sensor_difference, 6)} J / {_number(sensor_relative, 6)} %"])
            except (TypeError, ValueError):
                rows.append(["Selisih terhadap alat independen", "Tidak dapat dihitung: nilai referensi tidak valid"])
        table(rows)
        for warning in _get(integration, "warnings", []):
            story.append(paragraph(f"Catatan integrasi: {warning}"))
    else:
        story.append(paragraph("Hasil integrasi belum tersedia; periksa timestamp, tegangan, arus, dan interval valid."))
    story.append(paragraph("Kesamaan dengan NumPy memverifikasi implementasi algoritma. Akurasi sensor memerlukan kalibrasi dan pembanding alat ukur independen. Arus BAT adalah arus total sistem; arus ESC adalah arus kanal ESC sesuai sumber yang dicatat."))
    story.append(paragraph("05 / Grafik pengukuran", "ReportSection"))
    chart_frame = frame
    groups = [key for key in ("session_id", "motor_id") if key in frame]
    if groups and frame.groupby(groups, dropna=False).ngroups > 1:
        _, chart_frame = next(iter(frame.groupby(groups, dropna=False)))
        story.append(paragraph("Grafik waktu di bawah menampilkan kelompok sesi/motor pertama. Ringkasan numerik mengikuti hasil yang disediakan; gunakan halaman Visualization untuk perbandingan semua sesi."))
    for x, y, title, color in [("throttle_command_pct", "rpm", "Throttle terhadap RPM aktual", BLUE), ("time_s", "rpm", "RPM terhadap waktu", BLUE), ("time_s", "power_w", "Daya listrik terhadap waktu (W)", TEAL)]:
        drawing = _chart(chart_frame, x, y, title, color)
        if drawing:
            story.append(KeepTogether([drawing, Spacer(1, 10)]))
    samples = _get(integration, "samples")
    if isinstance(samples, pd.DataFrame):
        energy_frame = samples
        if groups and all(key in samples for key in groups) and samples.groupby(groups, dropna=False).ngroups > 1:
            _, energy_frame = next(iter(samples.groupby(groups, dropna=False)))
        drawing = _chart(energy_frame, "time_s", "energy_j", "Energi kumulatif (J)", TEAL)
        if drawing:
            story.append(drawing)
    story.append(paragraph("06 / Interpretasi dan kesimpulan", "ReportSection"))
    interpretations = details.get("interpretation", [])
    if isinstance(interpretations, str):
        interpretations = [interpretations]
    for index, item in enumerate(interpretations, 1):
        story.append(paragraph(f"{index}. {item}"))
    if not interpretations:
        story.append(paragraph("Interpretasi spesifik belum disertakan. Gunakan halaman Engineering Interpretation untuk menghasilkan pembahasan berdasarkan metrik dataset aktif."))
    story.append(paragraph("Energi listrik input ESC tidak sama dengan efisiensi mekanik motor. Efisiensi memerlukan daya mekanik dari torsi dan kecepatan sudut. Pengujian tanpa propeller memiliki beban dan pendinginan yang berbeda dari kondisi terbang; hasil tidak dapat langsung diekstrapolasi."))
    story.append(paragraph("Dokumen ini melaporkan data yang dimasukkan operator. Data simulasi tidak membuktikan kinerja perangkat keras, keselamatan sistem, atau akurasi sensor."))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#dce6f1"))
        canvas.line(54, 39, 541, 39)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(54, 27, "PrototypePerformance | BLDC Analytics Lab | Metode Numerik")
        canvas.drawRightString(541, 27, f"Halaman {doc.page}")
        canvas.restoreState()

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
