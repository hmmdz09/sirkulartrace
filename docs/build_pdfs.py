"""Generate publication-grade PDF documents from SirkularTrace Markdown documentation and proposal."""

from __future__ import annotations

import math
import pathlib
import re
from typing import Any
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

# Brand palette aligned with DESIGN.md
EMERALD_DARK = colors.HexColor("#065F46")
EMERALD_MED = colors.HexColor("#047857")
EMERALD_TINT = colors.HexColor("#ECFDF5")
EMERALD_BORDER = colors.HexColor("#6EE7B7")

SLATE_DARK = colors.HexColor("#0F172A")
SLATE_BODY = colors.HexColor("#1E293B")
SLATE_MUTED = colors.HexColor("#475569")
SLATE_LIGHT = colors.HexColor("#F8FAFD")
SLATE_BORDER = colors.HexColor("#CBD8EA")

AMBER_DARK = colors.HexColor("#92400E")
AMBER_BORDER = colors.HexColor("#D97706")
AMBER_TINT = colors.HexColor("#FEF3C7")

RED_DARK = colors.HexColor("#991B1B")
RED_BORDER = colors.HexColor("#DC2626")
RED_TINT = colors.HexColor("#FEF2F2")

CONTENT_WIDTH_PT = 174 * mm  # A4 (210mm) - 18mm left - 18mm right (~493.2pt)
DIAGRAM_WIDTH = 490.0


def register_system_fonts() -> None:
    """Register Unicode-complete Windows TrueType fonts for prose and box-drawing code."""
    font_files = {
        "SegoeUI": r"C:\Windows\Fonts\segoeui.ttf",
        "SegoeUI-Bold": r"C:\Windows\Fonts\segoeuib.ttf",
        "SegoeUI-Italic": r"C:\Windows\Fonts\segoeuii.ttf",
        "SegoeUI-BoldItalic": r"C:\Windows\Fonts\segoeuiz.ttf",
        "Consolas": r"C:\Windows\Fonts\consola.ttf",
        "Consolas-Bold": r"C:\Windows\Fonts\consolab.ttf",
        "Consolas-Italic": r"C:\Windows\Fonts\consolai.ttf",
        "Consolas-BoldItalic": r"C:\Windows\Fonts\consolaz.ttf",
    }
    for alias, fpath in font_files.items():
        if alias not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(alias, fpath))

    registerFontFamily(
        "SegoeUI",
        normal="SegoeUI",
        bold="SegoeUI-Bold",
        italic="SegoeUI-Italic",
        boldItalic="SegoeUI-BoldItalic",
    )
    registerFontFamily(
        "Consolas",
        normal="Consolas",
        bold="Consolas-Bold",
        italic="Consolas-Italic",
        boldItalic="Consolas-BoldItalic",
    )


class NumberedDocCanvas(canvas.Canvas):
    """Canvas that renders clean running header and 'Halaman X dari Y' footer."""

    def __init__(self, *args: Any, doc_label: str = "", cover_first_page: bool = False, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []
        self._doc_label = doc_label
        self._cover_first_page = cover_first_page

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        total_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_chrome(total_pages)
            super().showPage()
        super().save()

    def _draw_chrome(self, total_pages: int) -> None:
        page_num = self._pageNumber
        width_pt, height_pt = A4
        left_x = 18 * mm
        right_x = width_pt - 18 * mm

        self.saveState()
        if not (self._cover_first_page and page_num == 1):
            self.setStrokeColor(SLATE_BORDER)
            self.setLineWidth(0.5)
            self.line(left_x, height_pt - 15 * mm, right_x, height_pt - 15 * mm)
            self.setFont("SegoeUI-Bold", 7.8)
            self.setFillColor(EMERALD_DARK)
            self.drawString(left_x, height_pt - 13 * mm, "SIRKULARTRACE · TKT 3-4")
            self.setFont("SegoeUI", 7.8)
            self.setFillColor(SLATE_MUTED)
            self.drawRightString(right_x, height_pt - 13 * mm, self._doc_label)

        self.setStrokeColor(SLATE_BORDER)
        self.setLineWidth(0.5)
        self.line(left_x, 15 * mm, right_x, 15 * mm)
        self.setFont("SegoeUI", 7.8)
        self.setFillColor(SLATE_MUTED)
        self.drawString(left_x, 10.5 * mm, "Sustainable Industry Hack 2026 · Track 3: Digital Circular Economy")
        self.drawRightString(right_x, 10.5 * mm, f"Halaman {page_num} dari {total_pages}")
        self.restoreState()


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "h2": ParagraphStyle(
            "STH2",
            parent=base["Heading2"],
            fontName="SegoeUI-Bold",
            fontSize=12.0,
            leading=16.0,
            textColor=EMERALD_DARK,
            spaceBefore=10,
            spaceAfter=3,
            keepWithNext=True,
        ),
        "h3": ParagraphStyle(
            "STH3",
            parent=base["Heading3"],
            fontName="SegoeUI-Bold",
            fontSize=10.2,
            leading=13.8,
            textColor=SLATE_DARK,
            spaceBefore=8,
            spaceAfter=2.5,
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "STBody",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=9.1,
            leading=13.5,
            textColor=SLATE_BODY,
            spaceAfter=4.5,
        ),
        "list_0": ParagraphStyle(
            "STList0",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=9.0,
            leading=13.2,
            textColor=SLATE_BODY,
            leftIndent=14,
            firstLineIndent=-10,
            spaceAfter=2.8,
        ),
        "list_0_head": ParagraphStyle(
            "STList0Head",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=9.0,
            leading=13.2,
            textColor=SLATE_BODY,
            leftIndent=14,
            firstLineIndent=-10,
            spaceAfter=2.8,
            keepWithNext=True,
        ),
        "list_1": ParagraphStyle(
            "STList1",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=8.8,
            leading=12.8,
            textColor=SLATE_BODY,
            leftIndent=26,
            firstLineIndent=-10,
            spaceAfter=2.5,
        ),
        "list_1_head": ParagraphStyle(
            "STList1Head",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=8.8,
            leading=12.8,
            textColor=SLATE_BODY,
            leftIndent=26,
            firstLineIndent=-10,
            spaceAfter=2.5,
            keepWithNext=True,
        ),
        "list_2": ParagraphStyle(
            "STList2",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=8.6,
            leading=12.3,
            textColor=SLATE_BODY,
            leftIndent=38,
            firstLineIndent=-9,
            spaceAfter=2.2,
        ),
        "code": ParagraphStyle(
            "STCode",
            parent=base["Normal"],
            fontName="Consolas",
            fontSize=7.1,
            leading=9.7,
            textColor=SLATE_DARK,
        ),
        "formula": ParagraphStyle(
            "STFormula",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=9.2,
            leading=14.0,
            textColor=SLATE_DARK,
            alignment=1,
        ),
        "caption": ParagraphStyle(
            "STCaption",
            parent=base["Normal"],
            fontName="SegoeUI-Italic",
            fontSize=7.9,
            leading=10.8,
            textColor=SLATE_MUTED,
            alignment=1,
            spaceBefore=2,
            spaceAfter=6,
        ),
        "cell_left": ParagraphStyle(
            "STCellL",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=8.0,
            leading=10.8,
            textColor=SLATE_DARK,
        ),
        "cell_right": ParagraphStyle(
            "STCellR",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=8.0,
            leading=10.8,
            textColor=SLATE_DARK,
            alignment=2,
        ),
        "cell_header": ParagraphStyle(
            "STCellH",
            parent=base["Normal"],
            fontName="SegoeUI-Bold",
            fontSize=7.9,
            leading=10.5,
            textColor=colors.white,
        ),
        "cell_header_right": ParagraphStyle(
            "STCellHR",
            parent=base["Normal"],
            fontName="SegoeUI-Bold",
            fontSize=7.9,
            leading=10.5,
            textColor=colors.white,
            alignment=2,
        ),
        "cell_left_dense": ParagraphStyle(
            "STCellLD",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=7.5,
            leading=10.2,
            textColor=SLATE_DARK,
        ),
        "cell_right_dense": ParagraphStyle(
            "STCellRD",
            parent=base["Normal"],
            fontName="SegoeUI",
            fontSize=7.5,
            leading=10.2,
            textColor=SLATE_DARK,
            alignment=2,
        ),
        "cell_header_dense": ParagraphStyle(
            "STCellHD",
            parent=base["Normal"],
            fontName="SegoeUI-Bold",
            fontSize=7.4,
            leading=9.8,
            textColor=colors.white,
        ),
        "cell_header_right_dense": ParagraphStyle(
            "STCellHRD",
            parent=base["Normal"],
            fontName="SegoeUI-Bold",
            fontSize=7.4,
            leading=9.8,
            textColor=colors.white,
            alignment=2,
        ),
    }


def _convert_latex_expr(expr: str) -> str:
    """Convert LaTeX expressions deterministically into clean ReportLab rich XML without backslashes."""
    s = expr.strip()

    # Step 1: Canonical whole patterns first
    s = s.replace(r"\text{CO}_2\text{e\_Dicegah (kg)}", "CO<sub>2</sub>e_Dicegah (kg)")
    s = s.replace(r"\text{CO}_2\text{e\_Avoided (kg)}", "CO<sub>2</sub>e_Avoided (kg)")

    # Step 2: Unwrap \text{...} preserving escaped \_ as literal underscores via token
    us_token = "\x00US\x00"

    def _unwrap_text(m: re.Match[str]) -> str:
        return m.group(1).replace(r"\_", us_token)

    s = re.sub(r"\\text\{([^{}]*)\}", _unwrap_text, s)
    s = s.replace(r"\_", us_token)

    # Step 3: Operators and symbols before \frac
    replacements = [
        (r"\operatorname{atan2}", "atan2"),
        (r"\exp", "exp"),
        (r"\max", "max"),
        (r"\Delta\phi", "Δφ"),
        (r"\Delta\lambda", "Δλ"),
        (r"\phi_1", "φ<sub>1</sub>"),
        (r"\phi_2", "φ<sub>2</sub>"),
        (r"\sin^2", "sin<sup>2</sup>"),
        (r"\cos", "cos"),
        (r"\sqrt{a}", "√a"),
        (r"\sqrt{1-a}", "√(1 − a)"),
        (r"{,}", ","),
        (r"\left(", "("),
        (r"\right)", ")"),
        (r"\!", ""),
        (r"\,", " "),
        (r"\;", " "),
        (r"\quad", "   "),
        (r"\cdot", "·"),
        (r"\times", "×"),
        (r"\ge", "≥"),
        (r"\le", "≤"),
    ]
    for old, new in replacements:
        s = s.replace(old, new)

    # Step 4: Iteratively unwrap \frac{num}{den} now that nested \text{...} is already flat
    while r"\frac{" in s:
        updated = re.sub(r"\\frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1 / \2)", s)
        if updated == s:
            break
        s = updated

    # Step 5: Remaining subscripts / superscripts (note literal identifiers already use us_token)
    s = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", s)
    s = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"_([A-Za-z0-9]+)", r"<sub>\1</sub>", s)
    s = re.sub(r"\^([0-9]+)", r"<sup>\1</sup>", s)

    s = s.replace("{", "").replace("}", "").replace(us_token, "_")
    if "\\" in s:
        raise ValueError(f"Unconverted LaTeX backslash left in expression: {s}")
    return s


def inline_md_to_rl(text: str) -> str:
    """Convert inline markdown (**bold**, *italic*, `code`, $math$) to ReportLab XML safely."""
    placeholders: dict[str, str] = {}
    counter = 0

    def _stash(html_snippet: str) -> str:
        nonlocal counter
        token = f"\x00PH{counter}\x00"
        counter += 1
        placeholders[token] = html_snippet
        return token

    def _code_repl(m: re.Match[str]) -> str:
        inner = escape(m.group(1))
        return _stash(f'<font name="Consolas" size="8.0" color="#065F46">{inner}</font>')

    working = re.sub(r"`([^`\n]+)`", _code_repl, text)

    def _math_repl(m: re.Match[str]) -> str:
        converted = _convert_latex_expr(m.group(1))
        parts = re.split(r"(</?(?:sub|sup)>)", converted)
        safe = "".join(p if p in {"<sub>", "</sub>", "<sup>", "</sup>"} else escape(p) for p in parts)
        return _stash(f"<i>{safe}</i>")

    working = re.sub(r"\$([^$\n]+?)\$", _math_repl, working)
    working = escape(working)
    working = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", working)
    working = re.sub(r"(?<!\*)\*([^*\n]+?)\*(?!\*)", r"<i>\1</i>", working)
    working = working.replace(" -&gt; ", " → ")

    for token, html_snippet in placeholders.items():
        working = working.replace(token, html_snippet)
    return working


def build_formula_card(raw_latex_lines: list[str], styles: dict[str, ParagraphStyle]) -> Table:
    """Render display math block ($$...$$) inside a crisp emerald-accented formula box."""
    formatted_lines: list[str] = []
    for raw_line in raw_latex_lines:
        clean_expr = _convert_latex_expr(raw_line)
        parts = re.split(r"(</?(?:sub|sup)>)", clean_expr)
        safe_line = "".join(p if p in {"<sub>", "</sub>", "<sup>", "</sup>"} else escape(p) for p in parts)
        formatted_lines.append(f"<b>{safe_line}</b>")

    body_html = "<br/>".join(formatted_lines)
    card = Table([[Paragraph(body_html, styles["formula"])]], colWidths=[CONTENT_WIDTH_PT])
    card.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SLATE_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.6, SLATE_BORDER),
                ("LINEBEFORE", (0, 0), (0, -1), 3.0, EMERALD_DARK),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    return card


def _arrow_head(x2: float, y2: float, x1: float, y1: float, color: colors.Color, size: float = 5.0) -> Polygon:
    angle = math.atan2(y2 - y1, x2 - x1)
    left = (x2 - size * math.cos(angle - 0.45), y2 - size * math.sin(angle - 0.45))
    right = (x2 - size * math.cos(angle + 0.45), y2 - size * math.sin(angle + 0.45))
    return Polygon([x2, y2, left[0], left[1], right[0], right[1]], fillColor=color, strokeColor=color)


def _draw_box(
    d: Drawing,
    x: float,
    y: float,
    w: float,
    h: float,
    lines: list[str],
    fill: colors.Color = colors.white,
    stroke: colors.Color = SLATE_BORDER,
    text_color: colors.Color = SLATE_DARK,
    title_bold: bool = True,
    font_size: float = 7.3,
    radius: float = 6.0,
) -> None:
    d.add(Rect(x, y, w, h, rx=radius, ry=radius, fillColor=fill, strokeColor=stroke, strokeWidth=1.0))
    line_gap = font_size + 2.4
    total_h = len(lines) * line_gap
    start_y = y + (h + total_h) / 2.0 - font_size + 1.0
    for idx, line in enumerate(lines):
        fname = "SegoeUI-Bold" if (idx == 0 and title_bold) else "SegoeUI"
        d.add(
            String(
                x + w / 2.0,
                start_y - idx * line_gap,
                line,
                fontName=fname,
                fontSize=font_size,
                fillColor=text_color,
                textAnchor="middle",
            )
        )


def _draw_arrow(
    d: Drawing,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: colors.Color = SLATE_MUTED,
    dashed: bool = False,
) -> None:
    line = Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.1)
    if dashed:
        line.strokeDashArray = [3, 2.5]
    d.add(line)
    d.add(_arrow_head(x2, y2, x1, y1, color=color))


def build_architecture_diagram() -> Drawing:
    """Vector diagram matching KONSEP Section 2 architecture flowchart."""
    d = Drawing(DIAGRAM_WIDTH, 214)
    d.add(Rect(0, 0, DIAGRAM_WIDTH, 214, rx=8, ry=8, fillColor=SLATE_LIGHT, strokeColor=SLATE_BORDER, strokeWidth=0.8))

    _draw_box(
        d,
        14,
        130,
        118,
        56,
        ["Frontend Next.js 15", "3 POV Peran Adaptif", "& Verifikasi QR Publik"],
        fill=colors.white,
        stroke=EMERALD_DARK,
        text_color=SLATE_DARK,
    )
    _draw_box(
        d,
        14,
        36,
        118,
        56,
        ["Simulator IoT ESP32", "+ Load Cell Webhook", "POST /api/iot/ingest"],
        fill=AMBER_TINT,
        stroke=AMBER_BORDER,
        text_color=AMBER_DARK,
    )

    _draw_box(
        d,
        162,
        82,
        92,
        60,
        ["Backend FastAPI", "REST API v2", "(7 Router Modular)"],
        fill=EMERALD_DARK,
        stroke=EMERALD_DARK,
        text_color=colors.white,
    )

    _draw_arrow(d, 132, 158, 162, 120, EMERALD_DARK)
    _draw_arrow(d, 132, 64, 162, 104, AMBER_BORDER)

    modules = [
        ("Guardrail K3 / B3 (PP 22/2021)", AMBER_TINT, AMBER_BORDER, AMBER_DARK),
        ("RandomForest + Haversine Optimizer", EMERALD_TINT, EMERALD_DARK, EMERALD_DARK),
        ("Kalkulator Kekekalan Massa & CO2e", EMERALD_TINT, EMERALD_DARK, EMERALD_DARK),
        ("DPP Hash SHA-256 + QR PNG / SVG", colors.white, SLATE_BORDER, SLATE_DARK),
        ("ReportLab PDF & Audit CSV Exporter", colors.white, SLATE_BORDER, SLATE_DARK),
        ("Runner Lab TKT 3-4 (4 Benchmark)", colors.white, SLATE_BORDER, SLATE_DARK),
    ]
    mod_x = 278
    mod_w = 132
    mod_h = 25
    gap = 6
    top_y = 178
    for i, (label, fill, stroke, txt_c) in enumerate(modules):
        my = top_y - i * (mod_h + gap)
        _draw_box(d, mod_x, my, mod_w, mod_h, [label], fill=fill, stroke=stroke, text_color=txt_c, title_bold=False, font_size=6.8, radius=5)
        center_my = my + mod_h / 2.0
        _draw_arrow(d, 254, 112, mod_x, center_my, SLATE_MUTED)
        if i in {0, 1, 2, 3, 5}:
            _draw_arrow(d, mod_x + mod_w, center_my, 428, 112, SLATE_MUTED)

    db_x, db_y, db_w, db_h = 428, 70, 52, 84
    d.add(Rect(db_x, db_y, db_w, db_h, rx=8, ry=8, fillColor=SLATE_DARK, strokeColor=SLATE_DARK))
    d.add(Circle(db_x + db_w / 2.0, db_y + db_h - 16, 12, fillColor=EMERALD_MED, strokeColor=colors.white, strokeWidth=0.8))
    d.add(String(db_x + db_w / 2.0, db_y + db_h - 18.5, "DB", fontName="SegoeUI-Bold", fontSize=7, fillColor=colors.white, textAnchor="middle"))
    d.add(String(db_x + db_w / 2.0, db_y + 40, "SQLite", fontName="SegoeUI-Bold", fontSize=7.4, fillColor=colors.white, textAnchor="middle"))
    d.add(String(db_x + db_w / 2.0, db_y + 29, "WAL Mode", fontName="SegoeUI", fontSize=6.4, fillColor=EMERALD_BORDER, textAnchor="middle"))
    d.add(String(db_x + db_w / 2.0, db_y + 18, "8 Tabel", fontName="SegoeUI", fontSize=6.4, fillColor=colors.white, textAnchor="middle"))

    return d


def build_er_diagram() -> Drawing:
    """Vector diagram of the 8-table relational database schema (KONSEP Section 3)."""
    d = Drawing(DIAGRAM_WIDTH, 236)
    d.add(Rect(0, 0, DIAGRAM_WIDTH, 236, rx=8, ry=8, fillColor=SLATE_LIGHT, strokeColor=SLATE_BORDER, strokeWidth=0.8))

    _draw_box(d, 175, 180, 140, 42, ["organizations (PK: id)", "org_type (3 POV) · kota · lat/lon", "pertek_license_no · is_simulation"], fill=EMERALD_DARK, stroke=EMERALD_DARK, text_color=colors.white, font_size=6.7)

    _draw_box(d, 14, 104, 128, 46, ["waste_batches (PK: id)", "FK generator_id · batch_code", "material · weight_kg > 0 · b3_flag"], fill=EMERALD_TINT, stroke=EMERALD_DARK, text_color=SLATE_DARK, font_size=6.6)
    _draw_box(d, 182, 104, 126, 46, ["symbiosis_matches (PK: id)", "FK batch_id, demand_id", "ml_confidence · score · is_locked"], fill=colors.white, stroke=SLATE_BORDER, text_color=SLATE_DARK, font_size=6.6)
    _draw_box(d, 352, 104, 126, 46, ["processor_demands (PK: id)", "FK processor_id · material", "max_contam · max_moist · harga"], fill=EMERALD_TINT, stroke=EMERALD_DARK, text_color=SLATE_DARK, font_size=6.6)

    _draw_box(d, 14, 18, 128, 46, ["iot_telemetry_logs (PK: id)", "FK converted_batch_id", "measured_kg · latency_ms · payload"], fill=AMBER_TINT, stroke=AMBER_BORDER, text_color=AMBER_DARK, font_size=6.6)
    _draw_box(d, 182, 18, 126, 46, ["dpp_batch_links (PK: id)", "FK dpp_id, batch_id (Unique)", "allocated_weight_kg (Kekekalan)"], fill=colors.white, stroke=EMERALD_DARK, text_color=EMERALD_DARK, font_size=6.6)
    _draw_box(d, 352, 18, 126, 46, ["digital_product_passports", "FK processor_id · dpp_code", "recycled_pct · verification_hash"], fill=SLATE_DARK, stroke=SLATE_DARK, text_color=colors.white, font_size=6.6)

    _draw_box(d, 352, 182, 126, 38, ["lab_test_runs (PK: id)", "run_code · suite · status (PASS/FAIL)", "summary_metrics_json"], fill=colors.white, stroke=SLATE_BORDER, text_color=SLATE_MUTED, font_size=6.5)

    # Relationships with clean spacing
    _draw_arrow(d, 175, 200, 78, 150, EMERALD_DARK)
    d.add(String(104, 184, "1 : N menghasilkan", fontName="SegoeUI", fontSize=6.2, fillColor=EMERALD_DARK))

    _draw_arrow(d, 315, 200, 415, 150, EMERALD_DARK)
    d.add(String(388, 166, "1 : N meminta", fontName="SegoeUI", fontSize=6.2, fillColor=EMERALD_DARK))

    _draw_arrow(d, 142, 127, 182, 127, SLATE_MUTED)
    _draw_arrow(d, 352, 127, 308, 127, SLATE_MUTED)

    _draw_arrow(d, 78, 104, 78, 64, AMBER_BORDER)
    d.add(String(83, 81, "konversi IoT", fontName="SegoeUI", fontSize=6.1, fillColor=AMBER_DARK))

    _draw_arrow(d, 122, 104, 198, 64, EMERALD_DARK)
    d.add(String(124, 81, "alokasi N:M", fontName="SegoeUI", fontSize=6.1, fillColor=EMERALD_DARK))
    _draw_arrow(d, 352, 41, 308, 41, EMERALD_DARK)

    # Dedicated clean channel for organizations -> digital_product_passports
    d.add(Line(315, 191, 329, 191, strokeColor=SLATE_MUTED, strokeWidth=1.0, strokeDashArray=[3, 2]))
    d.add(Line(329, 191, 329, 48, strokeColor=SLATE_MUTED, strokeWidth=1.0, strokeDashArray=[3, 2]))
    _draw_arrow(d, 329, 48, 352, 48, SLATE_MUTED, dashed=True)
    d.add(String(332, 84, "terbit DPP", fontName="SegoeUI", fontSize=6.0, fillColor=SLATE_MUTED))

    return d


def build_sequence_diagram() -> Drawing:
    """Vector sequence diagram matching KONSEP Section 4 end-to-end flow."""
    d = Drawing(DIAGRAM_WIDTH, 266)
    d.add(Rect(0, 0, DIAGRAM_WIDTH, 266, rx=8, ry=8, fillColor=SLATE_LIGHT, strokeColor=SLATE_BORDER, strokeWidth=0.8))

    actors = [
        (52, "Timbangan IoT", AMBER_TINT, AMBER_BORDER, AMBER_DARK),
        (146, "Pabrik Penghasil", colors.white, EMERALD_DARK, SLATE_DARK),
        (245, "Backend FastAPI + AI", EMERALD_DARK, EMERALD_DARK, colors.white),
        (346, "Mitra Pengolah", colors.white, EMERALD_DARK, SLATE_DARK),
        (440, "Pembeli / Auditor", SLATE_DARK, SLATE_DARK, colors.white),
    ]
    for ax, label, fill, stroke, txt in actors:
        _draw_box(d, ax - 42, 234, 84, 23, [label], fill=fill, stroke=stroke, text_color=txt, font_size=6.7, radius=5)
        d.add(Line(ax, 234, ax, 14, strokeColor=SLATE_BORDER, strokeWidth=0.9, strokeDashArray=[3, 2.5]))

    steps = [
        (216, 52, 245, "1. POST /api/iot/ingest (berat & kadar air)", AMBER_BORDER, False),
        (200, 245, 146, "2. Log tersimpan + ingest_latency_ms", SLATE_MUTED, True),
        (184, 146, 245, "3. POST /api/batches / convert-batch -> Cek Guardrail B3", SLATE_DARK, False),
    ]
    for y, x1, x2, lbl, col, dash in steps:
        _draw_arrow(d, x1, y, x2, y, col, dashed=dash)
        d.add(String((x1 + x2) / 2.0, y + 3.5, lbl, fontName="SegoeUI", fontSize=6.3, fillColor=SLATE_DARK, textAnchor="middle"))

    d.add(Rect(128, 144, 136, 26, rx=4, ry=4, fillColor=RED_TINT, strokeColor=RED_BORDER, strokeWidth=0.8))
    d.add(String(196, 159, "ALT Terdeteksi B3 -> BLOKIR PP 22/2021", fontName="SegoeUI-Bold", fontSize=6.4, fillColor=RED_DARK, textAnchor="middle"))
    d.add(String(196, 149, "Dilarang ke marketplace & DPP", fontName="SegoeUI", fontSize=6.0, fillColor=RED_DARK, textAnchor="middle"))

    # Generous padding above step 4 label inside ELSE container
    d.add(Rect(18, 18, 456, 120, rx=5, ry=5, fillColor=EMERALD_TINT, strokeColor=EMERALD_DARK, strokeWidth=0.7))
    d.add(String(24, 127, "ELSE Non-B3 Valid:", fontName="SegoeUI-Bold", fontSize=6.6, fillColor=EMERALD_DARK))

    else_steps = [
        (109, 245, 146, "4. Terbit BCH-2026-XXXX + QR PNG/SVG", EMERALD_DARK, True),
        (93, 146, 245, "5. POST /api/matching/recommend + RandomForest & Haversine", EMERALD_DARK, False),
        (77, 146, 346, "6. POST /api/matching/lock (Batch -> Dicocokkan)", EMERALD_DARK, False),
        (61, 346, 245, "7. POST /api/dpp (Cek Kekekalan Massa + CO2e + SHA-256)", EMERALD_DARK, False),
        (45, 245, 346, "8. Terbit DPP-2026-XXXX + QR Publik (/verify/hash)", EMERALD_DARK, True),
        (29, 440, 245, "9. Scan QR -> GET /api/verify/{hash} (Chain of Custody + CO2e)", SLATE_DARK, False),
    ]
    for y, x1, x2, lbl, col, dash in else_steps:
        _draw_arrow(d, x1, y, x2, y, col, dashed=dash)
        d.add(String((x1 + x2) / 2.0, y + 3.5, lbl, fontName="SegoeUI", fontSize=6.2, fillColor=SLATE_DARK, textAnchor="middle"))

    return d


def build_proposal_flowchart() -> Drawing:
    """Vector flowchart matching DRAFT_PROPOSAL Bab 3 End-to-End Flow."""
    d = Drawing(DIAGRAM_WIDTH, 248)
    d.add(Rect(0, 0, DIAGRAM_WIDTH, 248, rx=8, ry=8, fillColor=SLATE_LIGHT, strokeColor=SLATE_BORDER, strokeWidth=0.8))

    _draw_box(d, 155, 206, 180, 30, ["1. Intake Limbah Industri", "Form Manual Tervalidasi / Webhook IoT ESP32"], fill=colors.white, stroke=SLATE_DARK, font_size=6.8)
    _draw_arrow(d, 245, 206, 245, 190, SLATE_DARK)

    _draw_box(d, 165, 158, 160, 32, ["2. Guardrail K3 & B3 (PP 22/2021)", "Cek Flag Eksplisit & Kata Kunci Kimia"], fill=AMBER_TINT, stroke=AMBER_BORDER, text_color=AMBER_DARK, font_size=6.7)

    _draw_arrow(d, 165, 174, 134, 174, RED_BORDER)
    d.add(String(150, 178, "B3", fontName="SegoeUI-Bold", fontSize=6.3, fillColor=RED_DARK, textAnchor="middle"))
    _draw_box(d, 14, 154, 120, 40, ["Blokir Marketplace & DPP", "Wajib Serah ke Pengelola B3", "Berizin KLHK (CO2e = 0)"], fill=RED_TINT, stroke=RED_BORDER, text_color=RED_DARK, font_size=6.4)

    _draw_arrow(d, 245, 158, 245, 142, EMERALD_DARK)
    d.add(String(276, 147, "Non-B3 Valid", fontName="SegoeUI-Bold", fontSize=6.3, fillColor=EMERALD_DARK))

    _draw_box(d, 155, 112, 180, 30, ["3. Terbit Kode Batch + QR Token", "Mesin RandomForestClassifier + Haversine"], fill=EMERALD_TINT, stroke=EMERALD_DARK, text_color=EMERALD_DARK, font_size=6.7)
    _draw_arrow(d, 245, 112, 245, 96, EMERALD_DARK)

    _draw_box(d, 14, 62, 120, 34, ["Kelas Risiko Kontaminasi", "Kunci Kontrak Ditolak Otomatis", "(Lindungi Mesin Pengolah)"], fill=RED_TINT, stroke=RED_BORDER, text_color=RED_DARK, font_size=6.3)
    _draw_arrow(d, 165, 79, 134, 79, RED_BORDER)
    d.add(String(150, 84, "Tolak", fontName="SegoeUI-Bold", fontSize=6.1, fillColor=RED_DARK, textAnchor="middle"))

    _draw_box(d, 165, 62, 160, 34, ["4. Kunci Kontrak Simbiosis", "Status Batch -> Dicocokkan", "Hitung Nilai Bersih (Rp) & Jarak"], fill=colors.white, stroke=EMERALD_DARK, text_color=SLATE_DARK, font_size=6.5)

    _draw_arrow(d, 335, 127, 362, 127, EMERALD_DARK)
    _draw_arrow(d, 325, 79, 362, 108, EMERALD_DARK)
    _draw_box(d, 362, 92, 116, 52, ["Kalkulator Neraca & CO2e", "EPA WARM v16 · IPCC · KLHK", "Ekspor PDF Pertek & CSV"], fill=colors.white, stroke=SLATE_BORDER, text_color=SLATE_DARK, font_size=6.5)

    _draw_arrow(d, 245, 62, 245, 48, EMERALD_DARK)
    _draw_box(d, 118, 12, 254, 36, ["5. Alokasi Massa ke DPP (Cek Kekekalan Massa)", "Terbit DPP + Sidik Jari SHA-256 + QR Publik (/verify/[hash])"], fill=EMERALD_DARK, stroke=EMERALD_DARK, text_color=colors.white, font_size=6.8)
    _draw_arrow(d, 372, 30, 420, 92, SLATE_MUTED)

    return d


def render_mermaid_vector(block_lines: list[str], source_name: str, mermaid_index: int) -> tuple[Drawing, str]:
    joined = "\n".join(block_lines)
    if "flowchart LR" in joined and "SQLite WAL" in joined:
        return build_architecture_diagram(), "Diagram 1: Arsitektur Sistem Monorepo & Modul Inti SirkularTrace"
    if "erDiagram" in joined:
        return build_er_diagram(), "Diagram 2: Skema Relasional 8 Tabel Basis Data SQLite WAL"
    if "sequenceDiagram" in joined:
        return build_sequence_diagram(), "Diagram 3: Alur Kerja End-to-End 5 Aktor (Intake IoT hingga Verifikasi QR Publik)"
    if "flowchart TD" in joined and "Guardrail K3" in joined:
        return build_proposal_flowchart(), "Diagram 4: Alur Keputusan Guardrail B3, AI Matching, Kekekalan Massa & Penerbitan DPP"
    raise ValueError(f"Unmapped mermaid block #{mermaid_index} in {source_name}")


def _keep_flat(items: list[Any]) -> KeepTogether:
    """Flatten nested KeepTogether objects so ReportLab never double-breaks frames."""
    flat: list[Any] = []
    for it in items:
        if isinstance(it, KeepTogether):
            flat.extend(it._content)
        else:
            flat.append(it)
    return KeepTogether(flat)


def _build_table_flowable(rows: list[list[str]], align_row: list[str], styles: dict[str, ParagraphStyle]) -> Any:
    """Create a well-proportioned ReportLab table preventing awkward mid-word column wrapping."""
    num_cols = len(rows[0])
    col_aligns: list[str] = []
    for idx in range(num_cols):
        sep = align_row[idx].strip() if idx < len(align_row) else "---"
        col_aligns.append("RIGHT" if sep.endswith(":") and not sep.startswith(":") else "LEFT")

    dense = num_cols >= 6

    # Guarantee minimum column width so single contiguous tokens (headers, identifiers) do not hyphen/break mid-word
    min_pts: list[float] = []
    desired_pts: list[float] = []
    pt_per_char = 4.65 if dense else 5.0
    pad_lr = 10.0 if dense else 14.0

    for c_idx in range(num_cols):
        col_texts = [re.sub(r"[`*]", "", r[c_idx]) if c_idx < len(r) else "" for r in rows]
        longest_token = max(
            (len(tok) for txt in col_texts for tok in re.split(r"\s+", txt.strip()) if tok),
            default=4,
        )
        # Allow super-long code tokens to wrap softly at underscores by capping token width floor sensibly
        eff_token_len = min(longest_token, 26)
        min_w = max(36.0, eff_token_len * pt_per_char + pad_lr)
        max_len = max((len(txt) for txt in col_texts), default=8)
        des_w = max(min_w, min(float(max_len) * 4.3 + pad_lr, 240.0))
        min_pts.append(min_w)
        desired_pts.append(des_w)

    # Distribute CONTENT_WIDTH_PT respecting min_pts floors first
    if sum(min_pts) >= CONTENT_WIDTH_PT:
        scale = CONTENT_WIDTH_PT / sum(min_pts)
        col_widths = [m * scale for m in min_pts]
    else:
        remaining = CONTENT_WIDTH_PT - sum(min_pts)
        extra_weights = [max(0.5, d - m) for m, d in zip(min_pts, desired_pts)]
        ew_sum = sum(extra_weights)
        col_widths = [m + remaining * (ew / ew_sum) for m, ew in zip(min_pts, extra_weights)]

    table_data: list[list[Paragraph]] = []
    for r_idx, row in enumerate(rows):
        formatted_row: list[Paragraph] = []
        for c_idx in range(num_cols):
            cell_raw = row[c_idx] if c_idx < len(row) else ""
            is_right = col_aligns[c_idx] == "RIGHT"
            if r_idx == 0:
                if dense:
                    st = styles["cell_header_right_dense"] if is_right else styles["cell_header_dense"]
                else:
                    st = styles["cell_header_right"] if is_right else styles["cell_header"]
            else:
                if dense:
                    st = styles["cell_right_dense"] if is_right else styles["cell_left_dense"]
                else:
                    st = styles["cell_right"] if is_right else styles["cell_left"]
            formatted_row.append(Paragraph(inline_md_to_rl(cell_raw), st))
        table_data.append(formatted_row)

    vpad = 4.2 if dense or len(rows) >= 8 else 5.2
    hpad = 4.5 if dense else 6.0

    tbl = Table(table_data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), EMERALD_DARK),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.45, SLATE_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), vpad),
                ("BOTTOMPADDING", (0, 0), (-1, -1), vpad),
                ("LEFTPADDING", (0, 0), (-1, -1), hpad),
                ("RIGHTPADDING", (0, 0), (-1, -1), hpad),
            ]
        )
    )
    # Keep compact analytical tables whole when they easily fit under ~60% page height
    if (len(rows) <= 9 and num_cols >= 5) or len(rows) <= 4:
        return _keep_flat([tbl])
    return tbl


def _make_section_heading(text: str, styles: dict[str, ParagraphStyle]) -> Table:
    """Render H2 inside a single-cell full-width bordered block so keepWithNext stays bound to its bottom rule."""
    tbl = Table(
        [[Paragraph(inline_md_to_rl(text), styles["h2"])], [""]],
        colWidths=[CONTENT_WIDTH_PT],
        rowHeights=[None, 4],
    )
    tbl.setStyle(
        TableStyle(
            [
                ("LINEBELOW", (0, 0), (-1, 0), 0.9, EMERALD_BORDER),
                ("TOPPADDING", (0, 0), (-1, 0), 6),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 3),
                ("TOPPADDING", (0, 1), (-1, 1), 0),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 0),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    tbl.keepWithNext = True
    return tbl


def build_proposal_cover_flowables(meta_pairs: list[tuple[str, str]], title_text: str, subtitle_text: str, styles: dict[str, ParagraphStyle]) -> list[Any]:
    flow: list[Any] = []

    banner = Table(
        [
            [
                Paragraph(
                    '<font name="SegoeUI-Bold" size="9" color="#6EE7B7">SUSTAINABLE INDUSTRY HACK 2026 · TRACK 3: DIGITAL CIRCULAR ECONOMY</font><br/><br/>'
                    f'<font name="SegoeUI-Bold" size="21" color="#FFFFFF">{escape(title_text)}</font><br/><br/>'
                    f'<font name="SegoeUI" size="10.8" color="#ECFDF5">{escape(subtitle_text)}</font>',
                    ParagraphStyle("CoverBanner", fontName="SegoeUI", leading=15.5, textColor=colors.white),
                )
            ]
        ],
        colWidths=[CONTENT_WIDTH_PT],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), EMERALD_DARK),
                ("TOPPADDING", (0, 0), (-1, -1), 22),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 22),
                ("LEFTPADDING", (0, 0), (-1, -1), 20),
                ("RIGHTPADDING", (0, 0), (-1, -1), 20),
            ]
        )
    )
    flow.append(Spacer(1, 8 * mm))
    flow.append(banner)
    flow.append(Spacer(1, 10 * mm))

    meta_rows = [[Paragraph("INFORMASI PROPOSAL", styles["cell_header"]), Paragraph("KETERANGAN PURWARUPA", styles["cell_header"])]]
    for k, v in meta_pairs:
        meta_rows.append([Paragraph(f"<b>{escape(k)}</b>", styles["cell_left"]), Paragraph(escape(v), styles["cell_left"])])
    meta_tbl = Table(meta_rows, colWidths=[56 * mm, 118 * mm])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SLATE_DARK),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_LIGHT]),
                ("GRID", (0, 0), (-1, -1), 0.5, SLATE_BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    flow.append(meta_tbl)
    flow.append(Spacer(1, 10 * mm))

    summary_box = Table(
        [
            [
                Paragraph(
                    '<font name="SegoeUI-Bold" size="9.5" color="#065F46">RINGKASAN HASIL VERIFIKASI LABORATORIUM TKT 3-4 (ACTUAL RUNTIME)</font><br/><br/>'
                    '<font name="SegoeUI" size="8.8" color="#1E293B">'
                    '• <b>Model AI/ML (RandomForestClassifier, 180 Hold-Out)</b>: Accuracy <b>89,44%</b> · Macro F1 <b>0,8954</b> · ROC-AUC <b>0,9817</b><br/>'
                    '• <b>Validasi Matematis CO2e &amp; Kekekalan Massa (20 Skenario)</b>: <b>20/20 PASS</b> · Max Absolute Error <b>0,000000 kg</b><br/>'
                    '• <b>Benchmark Simulasi IoT (25 Payload 1,0–50,0 kg)</b>: MAE <b>0,2632 kg</b> · Rata-rata Eror Kalibrasi <b>1,029%</b> · Latensi Ingest <b>8,154 ms</b><br/>'
                    '• <b>Uji Beban Konkurensi (100 Request Asinkron)</b>: Success Rate <b>100,0%</b> · Throughput <b>7,02 req/detik</b><br/>'
                    '• <b>Automated Test Suite (pytest)</b>: <b>7/7 Skenario E2E, Guardrail B3 &amp; TKT PASS</b>'
                    '</font>',
                    ParagraphStyle("CoverSummary", fontName="SegoeUI", leading=13.8, textColor=SLATE_BODY),
                )
            ]
        ],
        colWidths=[CONTENT_WIDTH_PT],
    )
    summary_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), EMERALD_TINT),
                ("BOX", (0, 0), (-1, -1), 0.8, EMERALD_DARK),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    flow.append(summary_box)
    flow.append(PageBreak())
    return flow


def build_konsep_header_flowable(title: str, intro_lines: list[str], styles: dict[str, ParagraphStyle]) -> list[Any]:
    flow: list[Any] = []
    header_card = Table(
        [
            [
                Paragraph(
                    '<font name="SegoeUI-Bold" size="8.2" color="#6EE7B7">DOKUMENTASI TEKNIS &amp; PANDUAN PERAN · TKT 3-4</font><br/>'
                    f'<font name="SegoeUI-Bold" size="15.0" color="#FFFFFF">{escape(title)}</font>',
                    ParagraphStyle("KonsepBanner", fontName="SegoeUI", leading=19.5, textColor=colors.white),
                )
            ]
        ],
        colWidths=[CONTENT_WIDTH_PT],
    )
    header_card.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), EMERALD_DARK),
                ("TOPPADDING", (0, 0), (-1, -1), 13),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 13),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    flow.append(header_card)
    flow.append(Spacer(1, 4 * mm))
    if intro_lines:
        flow.append(Paragraph(inline_md_to_rl(" ".join(intro_lines)), styles["body"]))
        flow.append(Spacer(1, 2 * mm))
    return flow


def parse_markdown_to_flowables(md_path: pathlib.Path, styles: dict[str, ParagraphStyle], is_proposal: bool) -> list[Any]:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    flow: list[Any] = []
    mermaid_idx = 0
    i = 0

    if is_proposal:
        subtitle_line = ""
        meta_pairs: list[tuple[str, str]] = []
        while i < len(lines):
            ln = lines[i].strip()
            if ln == "---":
                i += 1
                break
            if ln.startswith("## "):
                subtitle_line = ln[3:].strip()
            elif ln.startswith("**") and ":**" in ln:
                k, v = ln.split(":**", 1)
                meta_pairs.append((k.lstrip("*").strip(), v.strip()))
            i += 1
        flow.extend(
            build_proposal_cover_flowables(
                meta_pairs=meta_pairs,
                title_text="DRAF PROPOSAL INOVASI: SIRKULARTRACE",
                subtitle_text=subtitle_line.replace("SIRKULARTRACE: ", ""),
                styles=styles,
            )
        )
    else:
        doc_title = ""
        intro_lines: list[str] = []
        while i < len(lines):
            ln = lines[i].strip()
            if ln == "---":
                i += 1
                break
            if ln.startswith("# "):
                doc_title = ln[2:].strip()
            elif ln:
                intro_lines.append(ln)
            i += 1
        flow.extend(build_konsep_header_flowable(doc_title, intro_lines, styles))

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            flow.append(Spacer(1, 1.5 * mm))
            flow.append(HRFlowable(width="100%", thickness=0.55, color=SLATE_BORDER, spaceBefore=1, spaceAfter=3))
            i += 1
            continue

        if stripped.startswith("## "):
            flow.append(Spacer(1, 2.5 * mm))
            flow.append(_make_section_heading(stripped[3:].strip(), styles))
            i += 1
            continue

        if stripped.startswith("### "):
            flow.append(Paragraph(inline_md_to_rl(stripped[4:].strip()), styles["h3"]))
            i += 1
            continue

        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            block_lines: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block_lines.append(lines[i])
                i += 1
            i += 1

            if lang == "mermaid":
                mermaid_idx += 1
                drawing, cap = render_mermaid_vector(block_lines, md_path.name, mermaid_idx)
                cap_para = Paragraph(escape(cap), styles["caption"])
                # Pop immediately preceding H3 if it's a diagram section header so heading + diagram + caption never split
                if flow and isinstance(flow[-1], Paragraph) and flow[-1].style.name == "STH3":
                    prev_h3 = flow.pop()
                    flow.append(KeepTogether([prev_h3, Spacer(1, 1.5 * mm), drawing, cap_para]))
                else:
                    flow.append(KeepTogether([Spacer(1, 1.5 * mm), drawing, cap_para]))
            else:
                code_html = "<br/>".join(escape(cl).replace(" ", "&nbsp;") if cl else "&nbsp;" for cl in block_lines)
                code_box = Table([[Paragraph(code_html, styles["code"])]], colWidths=[CONTENT_WIDTH_PT])
                code_box.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, -1), SLATE_LIGHT),
                            ("BOX", (0, 0), (-1, -1), 0.6, SLATE_BORDER),
                            ("TOPPADDING", (0, 0), (-1, -1), 7),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                            ("LEFTPADDING", (0, 0), (-1, -1), 9),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                        ]
                    )
                )
                flow.append(code_box)
                flow.append(Spacer(1, 2.5 * mm))
            continue

        if stripped.startswith("$$"):
            eq_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("$$"):
                ln_eq = lines[i].strip()
                if ln_eq.endswith("$$") and len(ln_eq) > 4:
                    eq_lines.append(ln_eq[2:-2].strip())
                    i += 1
                else:
                    i += 1
                    inner: list[str] = []
                    while i < len(lines) and not lines[i].strip().startswith("$$"):
                        inner.append(lines[i].strip())
                        i += 1
                    i += 1
                    eq_lines.append(" ".join(inner))
            flow.append(build_formula_card(eq_lines, styles))
            flow.append(Spacer(1, 2 * mm))
            continue

        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|---"):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            align_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            table_rows = [header_cells]
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                row_cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                table_rows.append(row_cells)
                i += 1
            tbl_flowable = _build_table_flowable(table_rows, align_cells, styles)
            if (
                isinstance(tbl_flowable, KeepTogether)
                and flow
                and isinstance(flow[-1], Paragraph)
                and flow[-1].style.name == "STLead"
            ):
                lead_para = flow.pop()
                flow.append(_keep_flat([lead_para, Spacer(1, 1 * mm), tbl_flowable]))
            else:
                flow.append(tbl_flowable)
            flow.append(Spacer(1, 2.5 * mm))
            continue

        list_match = re.match(r"^(\s*)([*\-]|\d+\.)\s+(.*)$", raw)
        if list_match:
            indent_spaces = len(list_match.group(1))
            marker = list_match.group(2)
            body_text = list_match.group(3).strip()
            # Peek next non-empty line to keep subheadings (e.g. "2. Seleksi ...:") tied to first sub-bullet
            next_is_deeper = False
            if i + 1 < len(lines):
                nxt_m = re.match(r"^(\s*)([*\-]|\d+\.)\s+", lines[i + 1])
                if nxt_m and len(nxt_m.group(1)) > indent_spaces:
                    next_is_deeper = True
            i += 1
            bullet_symbol = "•" if marker in {"*", "-"} else marker
            if indent_spaces >= 4:
                st = styles["list_2"]
            elif indent_spaces >= 2:
                st = styles["list_1_head"] if next_is_deeper else styles["list_1"]
            else:
                st = styles["list_0_head"] if next_is_deeper else styles["list_0"]
            flow.append(Paragraph(f"<b>{escape(bullet_symbol)}</b>  {inline_md_to_rl(body_text)}", st))
            continue

        para_lines = [stripped]
        i += 1
        while i < len(lines):
            nxt = lines[i]
            ns = nxt.strip()
            if (
                not ns
                or ns == "---"
                or ns.startswith("#")
                or ns.startswith("```")
                or ns.startswith("$$")
                or ns.startswith("|")
                or re.match(r"^(\s*)([*\-]|\d+\.)\s+", nxt)
            ):
                break
            para_lines.append(ns)
            i += 1
        para_str = " ".join(para_lines)
        para_obj = Paragraph(inline_md_to_rl(para_str), styles["body"])
        # If paragraph introduces a figure/matrix right below ("...:", e.g. "Confusion Matrix 3x3 ...:"), keep with next
        if para_str.rstrip("*_").endswith(":"):
            para_obj = Paragraph(
                inline_md_to_rl(para_str),
                ParagraphStyle("STLead", parent=styles["body"], keepWithNext=True),
            )
        flow.append(para_obj)

    # Bind every standalone heading (H2 / H3) tightly with its following block so no heading orphans at page bottoms.
    grouped: list[Any] = []
    idx = 0
    while idx < len(flow):
        curr = flow[idx]
        is_h2_tbl = isinstance(curr, Table) and getattr(curr, "keepWithNext", False)
        is_h3_p = isinstance(curr, Paragraph) and curr.style.name == "STH3"
        if (is_h2_tbl or is_h3_p) and idx + 1 < len(flow):
            nxt = flow[idx + 1]
            # Avoid nesting KeepTogether infinitely when two headings appear back-to-back (e.g., BAB 8 -> 8.1)
            nxt_is_h3 = isinstance(nxt, Paragraph) and nxt.style.name == "STH3"
            if is_h2_tbl and nxt_is_h3 and idx + 2 < len(flow):
                grouped.append(_keep_flat([curr, nxt, flow[idx + 2]]))
                idx += 3
                continue
            grouped.append(_keep_flat([curr, nxt]))
            idx += 2
            continue
        grouped.append(curr)
        idx += 1

    return grouped


def generate_pdf_from_markdown(md_path: pathlib.Path, out_pdf_path: pathlib.Path, is_proposal: bool, short_label: str) -> None:
    styles = build_styles()
    flowables = parse_markdown_to_flowables(md_path=md_path, styles=styles, is_proposal=is_proposal)

    doc = SimpleDocTemplate(
        str(out_pdf_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
        title=short_label,
        author="Tim Pengembang SirkularTrace · Sustainable Industry Hack 2026",
    )

    def _make_canvas(*args: Any, **kwargs: Any) -> NumberedDocCanvas:
        return NumberedDocCanvas(*args, doc_label=short_label, cover_first_page=is_proposal, **kwargs)

    doc.build(flowables, canvasmaker=_make_canvas)


def main() -> None:
    register_system_fonts()
    docs_dir = pathlib.Path(__file__).resolve().parent

    targets = [
        (
            docs_dir / "KONSEP_ARSITEKTUR_DAN_CARA_KERJA_SIRKULARTRACE.md",
            docs_dir / "KONSEP_ARSITEKTUR_DAN_CARA_KERJA_SIRKULARTRACE.pdf",
            False,
            "Konsep, Arsitektur & Cara Kerja Web (3 POV)",
        ),
        (
            docs_dir / "DRAFT_PROPOSAL_SIRKULARTRACE_2026.md",
            docs_dir / "DRAFT_PROPOSAL_SIRKULARTRACE_2026.pdf",
            True,
            "Draf Proposal Sustainable Industry Hack 2026",
        ),
    ]

    for md_path, pdf_path, is_prop, label in targets:
        generate_pdf_from_markdown(md_path=md_path, out_pdf_path=pdf_path, is_proposal=is_prop, short_label=label)
        print(f"GENERATED: {pdf_path} ({pdf_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
