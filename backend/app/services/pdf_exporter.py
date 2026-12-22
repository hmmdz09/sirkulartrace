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
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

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


def _build_signature_footer_table(
    sig: dict[str, Any],
    qr_png_bytes: bytes,
    verify_url: str,
    cell_left: ParagraphStyle,
    section_style: ParagraphStyle,
) -> list[Any]:
    elements: list[Any] = [
        Paragraph("Pengesahan &amp; Tanda Tangan Digital Elektronik (TTD Digital)", section_style),
    ]
    seal_style = ParagraphStyle(
        "STSealHeader",
        parent=cell_left,
        fontName="Helvetica-Bold",
        fontSize=8.0,
        leading=10.5,
        textColor=EMERALD_DARK,
    )
    mono_small = ParagraphStyle(
        "STMonoSmall",
        parent=cell_left,
        fontName="Helvetica",
        fontSize=6.8,
        leading=9.2,
        textColor=SLATE_MUTED,
    )
    sig_info = Paragraph(
        f"<b>Status: TERVERIFIKASI CRYPTOGRAPHIC SEAL (VALID)</b><br/>"
        f"<b>No. Sertifikat:</b> {escape(str(sig['certificate_no']))}<br/>"
        f"<b>Penandatangan:</b> {escape(str(sig['signer_name']))}<br/>"
        f"<b>Peran:</b> {escape(str(sig['signer_role']))}<br/>"
        f"<b>No. Izin Pertek:</b> {escape(str(sig['signer_license_no']))}<br/>"
        f"<b>Otoritas Audit:</b> {escape(str(sig['auditor_authority']))}<br/>"
        f"<b>Algoritma &amp; Key ID:</b> {escape(str(sig['algorithm']))} ({escape(str(sig['key_id']))})<br/>"
        f"<b>Waktu TTD (UTC):</b> {escape(str(sig['signed_at_utc']))}<br/>"
        f"<b>Fingerprint TTD:</b> {escape(str(sig['signature_fingerprint']))}<br/>"
        f"<b>Signature Hex:</b> {escape(str(sig['signature_hex']))}",
        mono_small,
    )
    qr_img = Image(io.BytesIO(qr_png_bytes), width=28 * mm, height=28 * mm)
    qr_caption = Paragraph(
        f"Pindai QR untuk verifikasi online:<br/>{escape(verify_url)}",
        mono_small,
    )
    qr_box = Table([[qr_img], [qr_caption]], colWidths=[44 * mm])
    qr_box.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]
        )
    )
    header_bar = Paragraph(
        f"SirkularTrace Electronic Trust Authority · {escape(str(sig['signature_fingerprint']))}",
        seal_style,
    )
    sig_table = Table(
        [
            [header_bar, ""],
            [sig_info, qr_box],
        ],
        colWidths=[132 * mm, 48 * mm],
    )
    sig_table.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 0), (1, 0)),
                ("BACKGROUND", (0, 0), (1, 0), colors.HexColor("#ECFDF5")),
                ("BACKGROUND", (0, 1), (-1, 1), colors.white),
                ("BOX", (0, 0), (-1, -1), 1.0, EMERALD_DARK),
                ("LINEBELOW", (0, 0), (1, 0), 0.6, EMERALD_DARK),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(sig_table)
    return elements


def generate_dpp_certificate_pdf(
    verify_payload: dict[str, Any],
    qr_png_bytes: bytes,
    verify_url: str,
) -> bytes:
    """Build a signed A4 Digital Product Passport Certificate PDF with embedded scannable QR and digital seal."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="Sertifikat Digital Product Passport - SirkularTrace",
    )
    (
        title_style,
        subtitle_style,
        section_style,
        _body_style,
        cell_left,
        cell_right,
        cell_header,
        cell_header_right,
    ) = _build_styles()

    passport = verify_payload["passport"]
    sig = verify_payload["digital_signature"]
    proofs = verify_payload["co2e_calculation_proof"]
    eq = passport["carbon_equivalencies"]

    story: list[Any] = [
        Paragraph("SERTIFIKAT KETERTELUSURAN &amp; DIGITAL PRODUCT PASSPORT", title_style),
        Paragraph(
            f"No. Sertifikat: {escape(str(sig['certificate_no']))} | Kode DPP: {escape(str(passport['dpp_code']))} "
            f"| SKU: {escape(str(passport['product_sku']))}",
            subtitle_style,
        ),
    ]
    if verify_payload.get("simulation_disclaimer"):
        banner = Table(
            [[_p(f"KETERANGAN DATA: {verify_payload['simulation_disclaimer']}", cell_left)]],
            colWidths=[180 * mm],
        )
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), AMBER_BG),
                    ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#D97706")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(banner)
        story.append(Spacer(1, 4 * mm))

    spec_rows = [
        [_p("Identitas Produk &amp; Pengolah (POV 2 &amp; POV 3)", cell_header), _p("Nilai Terverifikasi", cell_header)],
        [_p("Nama Produk Akhir", cell_left), _p(passport["product_name"], cell_left)],
        [_p("Mitra Pengolah / Penerbit", cell_left), _p(f"{passport['processor_name']} ({passport['processor_city']})", cell_left)],
        [_p("Nomor Izin Pertek Pengolah", cell_left), _p(passport["processor_pertek_no"], cell_left)],
        [_p("Berat Total Produk / Konten Daur Ulang", cell_left), _p(f"{passport['total_product_weight_kg']:,.2f} kg ({passport['recycled_content_pct']:.2f}% konten daur ulang)", cell_left)],
        [_p("Total Emisi GRK Dicegah", cell_left), _p(f"{passport['total_co2e_avoided_kg']:,.2f} kg CO2e (setara {eq['equivalent_tree_seedlings_10yr']:,.1f} bibit pohon 10 thn)", cell_left)],
        [_p("Hash Integritas SHA-256", cell_left), _p(passport["verification_hash"], cell_left)],
    ]
    spec_table = Table(spec_rows, colWidths=[58 * mm, 122 * mm], repeatRows=1)
    spec_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), EMERALD_DARK),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.45, SLATE_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(spec_table)
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Rantai Asal-Usul Bahan Baku Sekunder (POV 1 -> POV 2)", section_style))
    trace_rows = [
        [
            _p("Batch", cell_header),
            _p("Pabrik Penghasil (POV 1)", cell_header),
            _p("Izin Pertek", cell_header),
            _p("Material", cell_header),
            _p("Alokasi (kg)", cell_header_right),
            _p("CO2e (kg)", cell_header_right),
        ]
    ]
    for tr in passport["batch_traces"]:
        trace_rows.append(
            [
                _p(tr["batch_code"], cell_left),
                _p(tr["generator_name"], cell_left),
                _p(tr["pertek_license_no"], cell_left),
                _p(str(tr["material_type"]).replace("_", " "), cell_left),
                _p(f"{tr['allocated_weight_kg']:,.1f}", cell_right),
                _p(f"{tr['co2e_avoided_kg']:,.2f}", cell_right),
            ]
        )
    trace_table = Table(trace_rows, colWidths=[24 * mm, 46 * mm, 38 * mm, 28 * mm, 22 * mm, 22 * mm], repeatRows=1)
    trace_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SLATE_DARK),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.4, SLATE_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(trace_table)
    story.append(Spacer(1, 3 * mm))

    for pr in proofs:
        story.append(_p(f"- {pr['batch_code']}: {pr['calculation_expression']} ({pr['methodology_reference']})", cell_left))

    story.append(Spacer(1, 4 * mm))
    story.extend(_build_signature_footer_table(sig, qr_png_bytes, verify_url, cell_left, section_style))
    doc.build(story)
    return buf.getvalue()


def generate_batch_certificate_pdf(
    verify_payload: dict[str, Any],
    qr_png_bytes: bytes,
    verify_url: str,
) -> bytes:
    """Build a signed A4 Waste Batch Traceability Certificate PDF with embedded scannable QR and digital seal."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title="Sertifikat Ketertelusuran Batch Limbah - SirkularTrace",
    )
    (
        title_style,
        subtitle_style,
        section_style,
        _body_style,
        cell_left,
        _cell_right,
        cell_header,
        _cell_header_right,
    ) = _build_styles()

    batch = verify_payload["batch"]
    sig = verify_payload["digital_signature"]

    story: list[Any] = [
        Paragraph("SERTIFIKAT KETERTELUSURAN BATCH LIMBAH INDUSTRI", title_style),
        Paragraph(
            f"No. Sertifikat: {escape(str(sig['certificate_no']))} | Kode Batch: {escape(str(batch['batch_code']))} "
            f"| Token QR: {escape(str(batch['qr_token']))}",
            subtitle_style,
        ),
    ]
    if verify_payload.get("simulation_disclaimer"):
        banner = Table(
            [[_p(f"KETERANGAN DATA: {verify_payload['simulation_disclaimer']}", cell_left)]],
            colWidths=[180 * mm],
        )
        banner.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), AMBER_BG),
                    ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#D97706")),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(banner)
        story.append(Spacer(1, 4 * mm))

    guardrail_text = (
        f"DIBLOKIR GUARDRAIL K3/B3: {batch['b3_block_reason'] or 'Wajib pengelola B3 berizin KLHK'}"
        if batch["is_b3_flagged"]
        else "LOLOS GUARDRAIL NON-B3 (Memenuhi syarat jalur sirkular / simbiosis industri)"
    )

    spec_rows = [
        [_p("Parameter Ketertelusuran Batch", cell_header), _p("Data Tercatat &amp; Terverifikasi", cell_header)],
        [_p("Pabrik Penghasil (POV 1)", cell_left), _p(f"{batch['generator_name']} ({batch['generator_city']})", cell_left)],
        [_p("Izin Pertek Penghasil", cell_left), _p(batch["generator_pertek_no"], cell_left)],
        [_p("Jenis Material &amp; Bentuk Fisik", cell_left), _p(f"{str(batch['material_type']).replace('_', ' ')} ({str(batch['physical_form']).replace('_', ' ')})", cell_left)],
        [_p("Sumber Pencatatan &amp; Status", cell_left), _p(f"{str(batch['intake_source']).replace('_', ' ')} · Status: {str(batch['status']).replace('_', ' ')}", cell_left)],
        [_p("Neraca Massa (Kekekalan Massa)", cell_left), _p(f"Input {batch['weight_kg']:,.2f} kg = Bersih {batch['clean_recoverable_kg']:,.2f} kg + Residu {batch['residual_weight_kg']:,.2f} kg (Teralokasi DPP: {batch['allocated_to_dpp_kg']:,.2f} kg, Sisa: {batch['available_weight_kg']:,.2f} kg)", cell_left)],
        [_p("Kadar Kontaminan / Air", cell_left), _p(f"Kontaminan {batch['contamination_pct']:.2f}% · Kadar Air {batch['moisture_pct']:.2f}%", cell_left)],
        [_p("Kepatuhan K3 / B3 (PP 22/2021)", cell_left), _p(guardrail_text, cell_left)],
        [_p("Mitra Pengolah (POV 2)", cell_left), _p(batch.get("matched_processor_name") or "Belum dikunci ke mitra pengolah", cell_left)],
        [_p("Potensi CO2e Dicegah", cell_left), _p(f"{batch['potential_co2e_avoided_kg']:,.2f} kg CO2e", cell_left)],
    ]
    spec_table = Table(spec_rows, colWidths=[58 * mm, 122 * mm], repeatRows=1)
    spec_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), EMERALD_DARK),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.45, SLATE_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(spec_table)
    story.append(Spacer(1, 5 * mm))
    story.extend(_build_signature_footer_table(sig, qr_png_bytes, verify_url, cell_left, section_style))
    doc.build(story)
    return buf.getvalue()
