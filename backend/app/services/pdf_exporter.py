"""ReportLab PDF generators for Pertek/ESG Mass Balance reports and TKT 3-4 Lab Verification dossiers."""

import hashlib
import io
from datetime import datetime, timezone
from typing import Any
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

EMERALD_DARK = colors.HexColor("#065F46")
SLATE_DARK = colors.HexColor("#0F172A")
SLATE_MUTED = colors.HexColor("#475569")
SLATE_LIGHT = colors.HexColor("#F8FAFD")
SLATE_ALT = colors.HexColor("#F1F5FB")
SLATE_BORDER = colors.HexColor("#CBD8EA")
AMBER_BG = colors.HexColor("#FEF3C7")


def _build_styles():
    base = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "STTitle",
        parent=base["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=13.5,
        leading=17,
        textColor=SLATE_DARK,
        spaceAfter=3,
    )
    subtitle_style = ParagraphStyle(
        "STSubtitle",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=SLATE_MUTED,
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "STSection",
        parent=base["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=EMERALD_DARK,
        spaceBefore=10,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "STBody",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=12,
        textColor=SLATE_DARK,
    )
    cell_left = ParagraphStyle(
        "STCellLeft",
        parent=base["Normal"],
        fontName="Helvetica",
        fontSize=7.4,
        leading=9.6,
        textColor=SLATE_DARK,
        wordWrap="CJK",
    )
    cell_right = ParagraphStyle(
        "STCellRight",
        parent=cell_left,
        alignment=2,
    )
    cell_header = ParagraphStyle(
        "STCellHeader",
        parent=base["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        leading=9.5,
        textColor=colors.white,
    )
    cell_header_right = ParagraphStyle(
        "STCellHeaderRight",
        parent=cell_header,
        alignment=2,
    )
    return (
        title_style,
        subtitle_style,
        section_style,
        body_style,
        cell_left,
        cell_right,
        cell_header,
        cell_header_right,
    )


def _p(text: Any, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text)), style)


def generate_compliance_esg_pdf(compliance_data: dict[str, Any]) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="Laporan Neraca Limbah & ESG SirkularTrace",
    )
    (
        title_style,
        subtitle_style,
        section_style,
        body_style,
        cell_left,
        cell_right,
        cell_header,
        cell_header_right,
    ) = _build_styles()
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    story: list[Any] = []
    story.append(
        Paragraph(
            "SIRKULARTRACE · LAPORAN NERACA LIMBAH INDUSTRI & PENGURANGAN EMISI ESG (PERTEK)",
            title_style,
        )
    )
    story.append(
        Paragraph(
            f"Waktu Ekspor: {now_str} | Klasifikasi: Purwarupa TKT 3-4 (Data Simulasi Laboratorium & Input Aktual)",
            subtitle_style,
        )
    )

    totals = compliance_data["totals"]
    summary_rows = [
        [
            _p("Indikator Kepatuhan & Neraca", cell_header),
            _p("Nilai Aktual", cell_header_right),
            _p("Indikator Sirkularitas & Karbon", cell_header),
            _p("Nilai Aktual", cell_header_right),
        ],
        [
            _p("Total Batch Tercatat (Non-B3 + B3)", cell_left),
            _p(f"{totals['total_batches']} batch", cell_right),
            _p("Total Massa Input Non-B3", cell_left),
            _p(f"{totals['non_b3_input_weight_kg']:,.2f} kg", cell_right),
        ],
        [
            _p("Batch Diblokir Guardrail B3", cell_left),
            _p(f"{totals['b3_flagged_batches']} batch ({totals['b3_flagged_weight_kg']:,.2f} kg)", cell_right),
            _p("Total Massa Teralokasi ke DPP", cell_left),
            _p(f"{totals['allocated_to_dpp_kg']:,.2f} kg", cell_right),
        ],
        [
            _p("Total Residu Kontaminan", cell_left),
            _p(f"{totals['non_b3_residual_kg']:,.2f} kg", cell_right),
            _p("Sisa Stok Bersih Tersedia", cell_left),
            _p(f"{totals['non_b3_available_kg']:,.2f} kg", cell_right),
        ],
        [
            _p("Audit Kekekalan Massa", cell_left),
            _p("TERVERIFIKASI VALID" if totals["mass_conservation_valid"] else "PELANGGARAN", cell_right),
            _p("Emisi CO2e Dicegah (Potensi / DPP)", cell_left),
            _p(f"{totals['potential_co2e_avoided_kg']:,.2f} / {totals['verified_dpp_co2e_avoided_kg']:,.2f} kg", cell_right),
        ],
    ]
    summary_table = Table(summary_rows, colWidths=[64 * mm, 68 * mm, 66 * mm, 71 * mm])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), EMERALD_DARK),
                ("BACKGROUND", (0, 1), (-1, -1), SLATE_LIGHT),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_ALT]),
                ("GRID", (0, 0), (-1, -1), 0.5, SLATE_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph("Rincian Neraca Massa & Emisi Karbon per Batch", section_style))
    batch_rows: list[list[Any]] = [
        [
            _p("Kode Batch", cell_header),
            _p("Pabrik Sumber", cell_header),
            _p("Material", cell_header),
            _p("Input (kg)", cell_header_right),
            _p("Kontam", cell_header_right),
            _p("Residu (kg)", cell_header_right),
            _p("DPP (kg)", cell_header_right),
            _p("Sisa (kg)", cell_header_right),
            _p("CO2e (kg)", cell_header_right),
            _p("Status K3/B3", cell_header),
        ]
    ]
    b3_row_indices: list[int] = []
    for idx, b in enumerate(compliance_data["batch_ledger"], start=1):
        status_label = "BLOKIR LIMBAH B3" if b["is_b3_flagged"] else b["status"].replace("_", " ")
        if b["is_b3_flagged"]:
            b3_row_indices.append(idx)
        mat_clean = str(b["material_type"]).replace("_", " ")
        code_txt = b["batch_code"] + (" [SIM]" if b["is_simulation_data"] else "")
        batch_rows.append(
            [
                _p(code_txt, cell_left),
                _p(b["generator_name"], cell_left),
                _p(mat_clean, cell_left),
                _p(f"{b['input_weight_kg']:,.1f}", cell_right),
                _p(f"{b['contamination_pct']:.1f}%", cell_right),
                _p(f"{b['residual_weight_kg']:,.1f}", cell_right),
                _p(f"{b['allocated_weight_kg']:,.1f}", cell_right),
                _p(f"{b['available_weight_kg']:,.1f}", cell_right),
                _p(f"{b['potential_co2e_avoided_kg']:,.2f}", cell_right),
                _p(status_label, cell_left),
            ]
        )

    ledger_table = Table(
        batch_rows,
        colWidths=[29 * mm, 52 * mm, 33 * mm, 21 * mm, 16 * mm, 21 * mm, 21 * mm, 21 * mm, 24 * mm, 31 * mm],
        repeatRows=1,
    )
    ledger_styles: list[tuple[Any, ...]] = [
        ("BACKGROUND", (0, 0), (-1, 0), SLATE_DARK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.4, SLATE_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4.5),
    ]
    for r_idx in b3_row_indices:
        ledger_styles.append(("BACKGROUND", (0, r_idx), (-1, r_idx), AMBER_BG))
    ledger_table.setStyle(TableStyle(ledger_styles))
    story.append(ledger_table)
    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph("Metodologi Faktor Emisi & Checksum Integritas", section_style))
    digest = hashlib.sha256(str(totals).encode("utf-8")).hexdigest()[:24]
    story.append(
        Paragraph(
            "1. Rumus emisi: CO2e_Avoided = Massa_Bersih_NonB3_kg x (EF_Baseline_TPA_Virgin - EF_Proses_Sirkular), mengacu US EPA WARM v16, IPCC 2006/2019 Vol. 5, dan IGRK KLHK RI.<br/>"
            "2. Kekekalan Massa: Berat_Input_Batch >= Berat_Teralokasi_DPP + Berat_Residu_Kontaminan diverifikasi pada setiap transaksi.<br/>"
            f"3. Guardrail B3 (PP 22/2021): Batch B3 diblokir dari rantai non-B3. | SHA-256 Digest: {digest} | [SIM] = Data Simulasi Lab TKT 3-4.",
            body_style,
        )
    )

    doc.build(story)
    return buf.getvalue()


def generate_tkt_lab_dossier_pdf(lab_runs: list[dict[str, Any]], compiled_at: str) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title="Laporan Hasil Uji TKT 3-4 SirkularTrace",
    )
    (
        title_style,
        subtitle_style,
        section_style,
        body_style,
        cell_left,
        cell_right,
        cell_header,
        _cell_header_right,
    ) = _build_styles()
    story: list[Any] = []

    story.append(
        Paragraph(
            "LAPORAN VERIFIKASI LABORATORIUM TKT 3-4 · SIRKULARTRACE",
            title_style,
        )
    )
    story.append(
        Paragraph(
            f"Sustainable Industry Hack 2026 (Track 3: Digital Circular Economy) | Waktu Kompilasi: {compiled_at}",
            subtitle_style,
        )
    )

    overview_rows: list[list[Any]] = [
        [
            _p("Kode Run", cell_header),
            _p("Suite Pengujian TKT 3-4", cell_header),
            _p("Status", cell_header),
            _p("Waktu Eksekusi (UTC)", cell_header),
        ]
    ]
    for run in lab_runs:
        overview_rows.append(
            [
                _p(run["run_code"], cell_left),
                _p(run["test_suite_name"], cell_left),
                _p(run["status"], cell_left),
                _p(str(run["executed_at"])[:19], cell_left),
            ]
        )
    ov_table = Table(overview_rows, colWidths=[34 * mm, 82 * mm, 20 * mm, 44 * mm], repeatRows=1)
    ov_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), EMERALD_DARK),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.5, SLATE_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(ov_table)

    for run in lab_runs:
        metrics = run["summary_metrics"]
        story.append(Paragraph(f"{run['test_suite_name']} ({run['run_code']} · {run['status']})", section_style))
        kv_rows: list[list[Any]] = [
            [_p("Parameter Evaluasi Aktual", cell_header), _p("Hasil Pengukuran Runtime", cell_header)]
        ]
        for key, val in metrics.items():
            if isinstance(val, (int, float, str, bool)):
                formatted = f"{val:.4f}" if isinstance(val, float) else str(val)
                kv_rows.append([_p(key.replace("_", " "), cell_left), _p(formatted, cell_left)])
        kv_table = Table(kv_rows, colWidths=[72 * mm, 108 * mm], repeatRows=1)
        kv_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), SLATE_DARK),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_LIGHT]),
                    ("GRID", (0, 0), (-1, -1), 0.4, SLATE_BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(kv_table)

    story.append(Spacer(1, 5 * mm))
    story.append(
        Paragraph(
            "Catatan Integritas: Seluruh metrik dihasilkan langsung pada runtime dari evaluasi 20% hold-out test RandomForestClassifier, "
            "validasi matematis Decimal, pengiriman 25 payload ke webhook IoT, serta uji konkurensi 100 request asinkron.",
            body_style,
        )
    )

    doc.build(story)
    return buf.getvalue()
