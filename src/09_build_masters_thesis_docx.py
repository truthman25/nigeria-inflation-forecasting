"""
Stage 5C: Comprehensive Master's Thesis Manuscript Generator (.docx)
====================================================================
Generates docs/Masters_Thesis_Nigeria_Inflation_Forecasting.docx adhering strictly to
graduate-school Master's dissertation formatting standards:
- Font: Times New Roman throughout (12 pt body text, justified)
- Line spacing: 1.5 line spacing on all body paragraphs
- Binding margins: Left = 1.5 in, Right = 1.0 in, Top = 1.0 in, Bottom = 1.0 in
- Dual pagination: Lowercase Roman numerals (i, ii, iii, ...) in Front Matter;
  Arabic numerals (1, 2, 3, ...) starting at Chapter 1
- Native Word Heading 1 / Heading 2 / Heading 3 styles + Auto-updating TOC field
- All 5 full Master's thesis chapters, APA 7th references, 3 Appendices,
  12+ empirical tables populated directly from verified Stage 1-4 CSV/JSON outputs,
  and all 9 embedded 300-DPI publication figures.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_CSV = ROOT_DIR / "data" / "processed" / "nigeria_macro_monthly.csv"
FIG_DIR = ROOT_DIR / "outputs" / "figures"
TAB_DIR = ROOT_DIR / "outputs" / "tables"
DOCS_DIR = ROOT_DIR / "docs"
OUT_THESIS = DOCS_DIR / "Masters_Thesis_Nigeria_Inflation_Forecasting.docx"

FONT_NAME = "Times New Roman"
BLACK = RGBColor(0x00, 0x00, 0x00)
DARK_NAVY = RGBColor(0x11, 0x2A, 0x46)
MUTED = RGBColor(0x33, 0x33, 0x33)

HEX_HDR = "1B365D"
HEX_ZEBRA = "F4F6F9"
HEX_HL = "E8F0F8"
HEX_BORDER = "4A5568"
HEX_LIGHT_BORDER = "CBD5E0"


# ---------------------------------------------------------------------------
# Low-level OpenXML Helpers for Strict Academic Thesis Styling
# ---------------------------------------------------------------------------
def set_run_font(run, size_pt: float = 12.0, bold: bool = False, italic: bool = False, color: RGBColor = BLACK) -> None:
    run.font.name = FONT_NAME
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{attr}"), FONT_NAME)
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color


def configure_style_font(style, size_pt: float = 12.0, bold: bool = False, italic: bool = False, color: RGBColor = BLACK) -> None:
    style.font.name = FONT_NAME
    style.font.size = Pt(size_pt)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = color
    rPr = style.element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    for attr in ("ascii", "hAnsi", "cs", "eastAsia"):
        rFonts.set(qn(f"w:{attr}"), FONT_NAME)


def set_section_margins(section) -> None:
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.5)   # Standard thesis binding margin
    section.right_margin = Inches(1.0)


def set_page_number_format(section, fmt: str = "decimal", start: int | None = None) -> None:
    """Set section page numbering format ('lowerRoman' or 'decimal') and optional restart number."""
    sectPr = section._sectPr
    for old in sectPr.findall(qn("w:pgNumType")):
        sectPr.remove(old)
    pgNumType = OxmlElement("w:pgNumType")
    pgNumType.set(qn("w:fmt"), fmt)
    if start is not None:
        pgNumType.set(qn("w:start"), str(start))
    sectPr.append(pgNumType)


def add_field(paragraph, field_code: str, size_pt: float = 11.0) -> None:
    run = paragraph.add_run()
    set_run_font(run, size_pt=size_pt)
    fld1 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
    instr = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {field_code} </w:instrText>')
    fld2 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
    fld3 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
    run._r.append(fld1)
    run._r.append(instr)
    run._r.append(fld2)
    run._r.append(fld3)


def enable_update_fields_on_open(doc: Document) -> None:
    """Tell Microsoft Word to prompt/auto-update TOC and page fields upon opening."""
    settings = doc.settings.element
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    settings.append(update)


def set_cell_shading(cell, fill_hex: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top=65, bottom=65, left=85, right=85) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_apa_table_borders(table) -> None:
    """APA 7th / Thesis booktabs style: bold top & bottom, thin header rule, subtle inner horizontal rules."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="10" w:space="0" w:color="000000"/>'
        f'<w:bottom w:val="single" w:sz="10" w:space="0" w:color="000000"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{HEX_LIGHT_BORDER}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tblPr.append(borders)


# ---------------------------------------------------------------------------
# High-Level Thesis Content Primitives (12 pt Times New Roman, 1.5 Spacing)
# ---------------------------------------------------------------------------
def add_chapter_title(doc: Document, chapter_label: str, chapter_name: str, page_break_before: bool = True) -> None:
    if page_break_before:
        doc.add_page_break()
    p_lbl = doc.add_paragraph()
    p_lbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_lbl.paragraph_format.space_before = Pt(6)
    p_lbl.paragraph_format.space_after = Pt(4)
    p_lbl.paragraph_format.line_spacing = 1.5
    p_lbl.paragraph_format.keep_with_next = True
    r_lbl = p_lbl.add_run(chapter_label.upper())
    set_run_font(r_lbl, size_pt=14.0, bold=True, color=BLACK)

    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(14)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.keep_with_next = True
    r = p.add_run(chapter_name.upper())
    set_run_font(r, size_pt=14.0, bold=True, color=BLACK)


def add_prelim_heading(doc: Document, title: str, page_break_before: bool = True) -> None:
    if page_break_before:
        doc.add_page_break()
    p = doc.add_paragraph(style="Heading 1")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(14)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title.upper())
    set_run_font(r, size_pt=14.0, bold=True, color=BLACK)


def add_h2(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Heading 2")
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size_pt=12.5, bold=True, color=BLACK)


def add_h3(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="Heading 3")
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, size_pt=12.0, bold=True, italic=True, color=BLACK)


def add_p(
    doc: Document,
    text: str,
    bold_prefix: str | None = None,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    space_after: float = 6.0,
    first_line_indent: float = 0.0,
) -> None:
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    if first_line_indent:
        p.paragraph_format.first_line_indent = Inches(first_line_indent)
    if bold_prefix:
        rb = p.add_run(bold_prefix)
        set_run_font(rb, size_pt=12.0, bold=True)
    r = p.add_run(text)
    set_run_font(r, size_pt=12.0)


def add_item(doc: Document, lead: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4.0)
    rb = p.add_run(lead)
    set_run_font(rb, size_pt=12.0, bold=True)
    r = p.add_run(text)
    set_run_font(r, size_pt=12.0)


def add_equation(doc: Document, eq_text: str, eq_num: str) -> None:
    """Centered display equation with right-aligned equation number, 12 pt Times New Roman."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c0, c1 = tbl.cell(0, 0), tbl.cell(0, 1)
    c0.width = Inches(5.25)
    c1.width = Inches(0.75)
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(4)
    p0.paragraph_format.space_after = Pt(4)
    p0.paragraph_format.line_spacing = 1.15
    r0 = p0.add_run(eq_text)
    set_run_font(r0, size_pt=11.5, italic=True)

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(4)
    p1.paragraph_format.space_after = Pt(4)
    r1 = p1.add_run(f"({eq_num})")
    set_run_font(r1, size_pt=11.5)

    # Clear borders
    tbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="none"/><w:bottom w:val="none"/><w:left w:val="none"/>'
            f'<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            f"</w:tblBorders>"
        )
    )
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def add_thesis_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float] | None = None,
    right_align_from: int = 1,
    note: str | None = None,
    highlight_rows: set[int] | None = None,
    font_size: float = 9.5,
) -> None:
    p_cap = doc.add_paragraph()
    p_cap.paragraph_format.space_before = Pt(10)
    p_cap.paragraph_format.space_after = Pt(4)
    p_cap.paragraph_format.line_spacing = 1.15
    p_cap.paragraph_format.keep_with_next = True
    # Bold "Table X.Y:" + italic title (APA 7th standard)
    if ":" in caption:
        lbl, rest = caption.split(":", 1)
        r1 = p_cap.add_run(lbl + ":")
        set_run_font(r1, size_pt=11.0, bold=True)
        r2 = p_cap.add_run(rest)
        set_run_font(r2, size_pt=11.0, italic=True)
    else:
        r1 = p_cap.add_run(caption)
        set_run_font(r1, size_pt=11.0, bold=True)

    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_apa_table_borders(table)

    # Repeat header across pages
    hdr_row = table.rows[0]
    hdr_row._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for j, h_text in enumerate(headers):
        cell = hdr_row.cells[j]
        set_cell_shading(cell, HEX_HDR)
        set_cell_margins(cell, top=75, bottom=75, left=70, right=70)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j >= right_align_from else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.1
        r = p.add_run(h_text)
        set_run_font(r, size_pt=font_size, bold=True, color=RGBColor(0xFF, 0xFF, 0xFF))

    for i, row_vals in enumerate(rows):
        cells = table.rows[i + 1].cells
        is_hl = highlight_rows is not None and i in highlight_rows
        bg = HEX_HL if is_hl else (HEX_ZEBRA if i % 2 == 1 else None)
        for j, val in enumerate(row_vals):
            cell = cells[j]
            if bg:
                set_cell_shading(cell, bg)
            set_cell_margins(cell, top=55, bottom=55, left=70, right=70)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j >= right_align_from else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1
            r = p.add_run(str(val))
            set_run_font(r, size_pt=font_size, bold=is_hl, color=BLACK)

    if col_widths:
        for row in table.rows:
            for j, w in enumerate(col_widths):
                row.cells[j].width = Inches(w)

    if note:
        p_n = doc.add_paragraph()
        p_n.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_n.paragraph_format.space_before = Pt(3)
        p_n.paragraph_format.space_after = Pt(10)
        p_n.paragraph_format.line_spacing = 1.15
        rn1 = p_n.add_run("Note. ")
        set_run_font(rn1, size_pt=9.5, italic=True, bold=True, color=MUTED)
        rn2 = p_n.add_run(note)
        set_run_font(rn2, size_pt=9.5, italic=True, color=MUTED)
    else:
        p_sp = doc.add_paragraph()
        p_sp.paragraph_format.space_before = Pt(0)
        p_sp.paragraph_format.space_after = Pt(6)


def add_thesis_figure(doc: Document, filename: str, caption: str, source_note: str = "Author's computation using verified CBN and NBS monthly datasets (2016–2026).", width_in: float = 5.85) -> None:
    img_path = FIG_DIR / filename
    if not img_path.exists():
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(10)
    p_cap.paragraph_format.line_spacing = 1.15
    if ":" in caption:
        lbl, rest = caption.split(":", 1)
        r1 = p_cap.add_run(lbl + ":")
        set_run_font(r1, size_pt=10.0, bold=True)
        r2 = p_cap.add_run(rest + f" Source: {source_note}")
        set_run_font(r2, size_pt=10.0, italic=True, color=MUTED)
    else:
        r1 = p_cap.add_run(caption)
        set_run_font(r1, size_pt=10.0, italic=True)


# ---------------------------------------------------------------------------
# Main Thesis Builder
# ---------------------------------------------------------------------------
def build_masters_thesis() -> None:
    # Load verified empirical tables for dynamic accuracy
    df_master = pd.read_csv(DATA_CSV, parse_dates=["date"]).sort_values("date")
    df_ur = pd.read_csv(TAB_DIR / "stage2_unit_root_tests.csv")
    df_gr = pd.read_csv(TAB_DIR / "stage2_granger_causality.csv")
    df_joh = pd.read_csv(TAB_DIR / "stage2_johansen_cointegration.csv")
    df_sar_grid = pd.read_csv(TAB_DIR / "stage3_sarima_grid_search.csv")
    df_sar_par = pd.read_csv(TAB_DIR / "stage3_sarima_parameters.csv")
    df_var_eq = pd.read_csv(TAB_DIR / "stage3_var_inflation_equation.csv")
    df_var_gc = pd.read_csv(TAB_DIR / "stage3_var_granger_block_exogeneity.csv")
    df_var_irf = pd.read_csv(TAB_DIR / "stage3_var_irf.csv")
    df_var_fevd = pd.read_csv(TAB_DIR / "stage3_var_fevd.csv")
    df_xgb_imp = pd.read_csv(TAB_DIR / "stage3_xgboost_feature_importance.csv")
    df_metrics = pd.read_csv(TAB_DIR / "stage4_model_comparison_metrics.csv")
    df_stab = pd.read_csv(TAB_DIR / "stage4_regime_stability.csv")
    df_dm = pd.read_csv(TAB_DIR / "stage4_diebold_mariano_tests.csv")
    xgb_hp = json.loads((TAB_DIR / "stage3_xgboost_hyperparameters.json").read_text(encoding="utf-8"))

    doc = Document()
    enable_update_fields_on_open(doc)

    # Configure base document styles strictly to 12pt Times New Roman, 1.5 line spacing
    configure_style_font(doc.styles["Normal"], size_pt=12.0)
    doc.styles["Normal"].paragraph_format.line_spacing = 1.5
    doc.styles["Normal"].paragraph_format.space_after = Pt(6)
    configure_style_font(doc.styles["Heading 1"], size_pt=14.0, bold=True)
    configure_style_font(doc.styles["Heading 2"], size_pt=12.5, bold=True)
    configure_style_font(doc.styles["Heading 3"], size_pt=12.0, bold=True, italic=True)
    configure_style_font(doc.styles["List Bullet"], size_pt=12.0)

    # =========================================================================
    # SECTION 1: FRONT MATTER (Lowercase Roman Numerals, Title Page Unnumbered)
    # =========================================================================
    sec_front = doc.sections[0]
    set_section_margins(sec_front)
    sec_front.different_first_page_header_footer = True
    set_page_number_format(sec_front, fmt="lowerRoman", start=1)

    # Front-matter footer (pages ii, iii, ...)
    ftr_front = sec_front.footer.paragraphs[0]
    ftr_front.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(ftr_front, "PAGE", size_pt=11.0)

    # --- TITLE PAGE (Page i, unnumbered) ---
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(28)

    p_ti = doc.add_paragraph()
    p_ti.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ti.paragraph_format.line_spacing = 1.5
    p_ti.paragraph_format.space_after = Pt(18)
    r_ti = p_ti.add_run(
        "COMPARATIVE FORECASTING OF HEADLINE INFLATION IN NIGERIA USING SARIMA, "
        "VECTOR AUTOREGRESSION (VAR), AND MACHINE LEARNING MODELS: "
        "EVALUATING THE PREDICTIVE CONTRIBUTION OF EXCHANGE RATES AND PETROL PUMP PRICES"
    )
    set_run_font(r_ti, size_pt=15.0, bold=True)

    p_by = doc.add_paragraph()
    p_by.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_by.paragraph_format.line_spacing = 1.5
    p_by.paragraph_format.space_before = Pt(16)
    p_by.paragraph_format.space_after = Pt(6)
    set_run_font(p_by.add_run("BY"), size_pt=12.0, bold=True)

    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.line_spacing = 1.5
    p_auth.paragraph_format.space_after = Pt(2)
    set_run_font(p_auth.add_run("[CANDIDATE FULL NAME]"), size_pt=13.0, bold=True)

    p_mat = doc.add_paragraph()
    p_mat.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_mat.paragraph_format.line_spacing = 1.5
    p_mat.paragraph_format.space_after = Pt(24)
    set_run_font(p_mat.add_run("[MATRICULATION / REGISTRATION NUMBER]"), size_pt=12.0)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.line_spacing = 1.5
    p_sub.paragraph_format.space_after = Pt(26)
    set_run_font(
        p_sub.add_run(
            "A DISSERTATION SUBMITTED TO THE SCHOOL OF POSTGRADUATE STUDIES\n"
            "IN PARTIAL FULFILMENT OF THE REQUIREMENTS FOR THE AWARD OF THE\n"
            "DEGREE OF MASTER OF SCIENCE (M.Sc.) IN STATISTICS / ECONOMETRICS\n\n"
            "DEPARTMENT OF STATISTICS / ECONOMICS\n"
            "FACULTY OF PHYSICAL SCIENCES / SOCIAL SCIENCES\n"
            "[UNIVERSITY NAME, NIGERIA]"
        ),
        size_pt=12.0,
        bold=False,
    )

    p_dt = doc.add_paragraph()
    p_dt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dt.paragraph_format.line_spacing = 1.5
    p_dt.paragraph_format.space_before = Pt(30)
    set_run_font(p_dt.add_run(dt.date.today().strftime("%B %Y").upper()), size_pt=12.0, bold=True)

    # --- DECLARATION (Page ii) ---
    add_prelim_heading(doc, "Declaration")
    add_p(
        doc,
        "I hereby declare that this dissertation entitled \"Comparative Forecasting of Headline Inflation in Nigeria "
        "Using SARIMA, Vector Autoregression (VAR), and Machine Learning Models: Evaluating the Predictive Contribution "
        "of Exchange Rates and Petrol Pump Prices\" is an original record of empirical research carried out by me in "
        "partial fulfilment of the requirements for the award of the Master of Science (M.Sc.) degree. All macroeconomic "
        "datasets were obtained directly from authoritative primary institutional repositories—the Central Bank of "
        "Nigeria (CBN) and the National Bureau of Statistics (NBS)—with zero fabricated observations and zero unverified "
        "imputations. All theoretical sources, econometric tools, and empirical studies consulted have been duly "
        "acknowledged through verifiable academic citations. This work has not been submitted, in whole or in part, for "
        "any other degree or diploma at any institution."
    )
    add_p(doc, "\n\n____________________________________________                    ____________________", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=2)
    add_p(doc, "[Candidate Full Name]                                                                  Date", align=WD_ALIGN_PARAGRAPH.LEFT)

    # --- CERTIFICATION (Page iii) ---
    add_prelim_heading(doc, "Certification")
    add_p(
        doc,
        "This is to certify that this Master's dissertation entitled \"Comparative Forecasting of Headline Inflation in "
        "Nigeria Using SARIMA, Vector Autoregression (VAR), and Machine Learning Models: Evaluating the Predictive "
        "Contribution of Exchange Rates and Petrol Pump Prices\" meets the regulatory and academic standards governing "
        "the award of the Master of Science (M.Sc.) degree and is approved for its contribution to econometric and "
        "computational forecasting knowledge."
    )
    for role in ["Project Supervisor", "Head of Department", "External Examiner", "Dean, School of Postgraduate Studies"]:
        add_p(doc, "\n____________________________________________                    ____________________", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=1)
        add_p(doc, f"{role} (Name & Signature)                                         Date", align=WD_ALIGN_PARAGRAPH.LEFT, space_after=8)

    # --- DEDICATION & ACKNOWLEDGEMENTS ---
    add_prelim_heading(doc, "Dedication")
    add_p(
        doc,
        "This dissertation is dedicated to Almighty God for strength and wisdom, and to my family, mentors, and "
        "colleagues whose unwavering encouragement sustained this research from conceptualisation through completion.",
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )

    add_prelim_heading(doc, "Acknowledgements")
    add_p(
        doc,
        "I express my profound gratitude to my academic supervisor for insightful methodological guidance on time-series "
        "econometrics, structural-break evaluation, and statistical rigour. I equally acknowledge the institutional data "
        "stewardship of the Central Bank of Nigeria (CBN) Statistics Department and the National Bureau of Statistics "
        "(NBS) Abuja, whose publicly accessible digital APIs, CPI workbooks, and monthly Premium Motor Spirit (PMS) Price "
        "Watch archives enabled a completely verifiable and reproducible empirical investigation. Finally, I am grateful "
        "to the open-source Python scientific computing community (pandas, statsmodels, scikit-learn, and XGBoost "
        "contributors) whose software underpins every computation reported herein."
    )

    # --- ABSTRACT ---
    add_prelim_heading(doc, "Abstract")
    add_p(
        doc,
        "Persistent and volatile inflation poses a formidable challenge for monetary policy formulation and household "
        "welfare in Nigeria. Building upon an earlier undergraduate study that modelled Nigeria's inflation univariately "
        "using Seasonal Autoregressive Integrated Moving Average (SARIMA) models, this dissertation investigates whether "
        "incorporating monthly Naira/US Dollar exchange rates and Nigerian retail petrol (Premium Motor Spirit, PMS) "
        "pump prices improves the out-of-sample forecasting accuracy of Nigeria's headline inflation rate. A completely "
        "audited, primary-source monthly dataset spanning January 2016 to May 2026 (T = 125 consecutive months; zero "
        "missing or imputed observations) was compiled programmatically from official Central Bank of Nigeria (CBN) "
        "databases and 66 official National Bureau of Statistics (NBS) CPI and PMS Price Watch spreadsheets. Forensic "
        "reconciliation uncovered and resolved a June 2025 CBN API duplication error (26.06% vs. statutory NBS 25.29%) "
        "and documented Nigeria's major structural breaks, notably the May–June 2023 fuel subsidy removal (+129.2% PMS "
        "jump) and FX market unification, February 2024 NAFEM convergence, and the January 2025 NBS CPI rebasing "
        "(2024 = 100 base year, −7.19 percentage-point single-month discontinuity)."
    )
    add_p(
        doc,
        "Three modelling paradigms were estimated and compared under a strictly chronological, leakage-free "
        "expanding-window forecasting design across both a Consistent 2009-Base Track A (2023-01 to 2024-12; h = 1, 3, "
        "and 6 months) and a Full-Sample Robustness Track B (2023-01 to 2026-05; h = 1 month): (i) a Box–Jenkins "
        "SARIMA(2,1,2)(0,0,1)₁₂ univariate benchmark; (ii) a stationary multivariate VAR(1) system (alongside a "
        "cointegrated VECM(r=1) robustness comparator); and (iii) a regularised, difference-target XGBoost regression "
        "model (accompanied by a Univariate XGBoost ablation and a Random Forest robustness check). Unit-root tests "
        "(ADF, Phillips–Perron, KPSS) confirm all three series are I(1), while Zivot–Andrews tests independently "
        "pinpoint May 2023 as the exact endogenous break for both exchange rates and petrol prices (p < 0.001). "
        "Granger causality tests strongly reject non-causality (p = 0.0008–0.0012 for PMS lags 1–3; p = 0.011–0.043 "
        "for FX lag 1), and VAR(1) Forecast Error Variance Decomposition reveals that combined FX and PMS shocks "
        "account for 25.71% of 12-month headline inflation variance (invariant to Cholesky ordering), with 1-SD FX and "
        "PMS shocks lifting headline inflation cumulatively by +0.574 pp and +0.533 pp, respectively."
    )
    add_p(
        doc,
        "Out-of-sample evaluation via MAE, RMSE, MAPE, MASE, and Harvey–Leybourne–Newbold (1997) modified "
        "Diebold–Mariano tests reveals a clear horizon-dependent forecasting frontier. At h = 1 month (Track A), "
        "VAR(1) (RMSE = 0.5564 pp) and SARIMA (RMSE = 0.5573 pp) are statistically tied (p = 0.990) while significantly "
        "beating the Naive Random Walk (p <= 0.019). At medium horizons where cost-push transmission peaks, incorporating "
        "FX and PMS yields decisive gains: VAR(1) ranks first at h = 3 months (RMSE = 1.8792 pp; −8.5% MAE vs. SARIMA; "
        "significantly beating VECM, p = 0.029), while XGBoost-Multivariate dominates primary accuracy and stability at "
        "h = 6 months (RMSE = 2.8745 pp; −19.8% RMSE and −31.1% error dispersion vs. SARIMA; corroborated by Random "
        "Forest at 2.6776 pp). Controlled ablation confirms that adding FX and PMS significantly lowers XGBoost forecast "
        "loss at h = 3 (one-sided p = 0.026) and h = 6 (two-sided p = 0.021 in L2; p = 0.001 in L1). Across Track B's "
        "2025 CPI rebasing shock, VAR(1) records the lowest overall RMSE (1.4422 pp; −20.3% vs. SARIMA), whereas "
        "XGBoost-Multivariate demonstrates the highest post-break stability (2025M2–2026M5 RMSE = 1.1191 pp; MaxAE = "
        "2.21 pp). The study recommends a horizon-stratified dual forecasting suite at the Central Bank of Nigeria."
    )
    add_p(
        doc,
        "Inflation Forecasting; SARIMA; Vector Autoregression (VAR); VECM; XGBoost; Exchange Rate Pass-Through; "
        "Petrol Pump Prices; Structural Breaks; CPI Rebasing; Nigeria.\n"
        "JEL Classification: C22, C32, C53, E31, E37, F31, Q43.",
        bold_prefix="Keywords: ",
    )

    # --- TABLE OF CONTENTS ---
    add_prelim_heading(doc, "Table of Contents")
    p_toc_note = doc.add_paragraph()
    p_toc_note.paragraph_format.line_spacing = 1.15
    p_toc_note.paragraph_format.space_after = Pt(6)
    set_run_font(
        p_toc_note.add_run(
            "[Automatic Word Table of Contents — Right-click below and select 'Update Field' in Microsoft Word to populate exact page numbers]"
        ),
        size_pt=10.0,
        italic=True,
        color=MUTED,
    )
    p_toc = doc.add_paragraph()
    p_toc.paragraph_format.line_spacing = 1.35
    add_field(p_toc, 'TOC \\o "1-3" \\h \\z \\u', size_pt=12.0)

    # --- LIST OF TABLES ---
    add_prelim_heading(doc, "List of Tables")
    tables_index = [
        "Table 3.1: Primary-Source Macroeconomic Variable Inventory and Audited Data Coverage (2016–2026)",
        "Table 3.2: Strictly Causal Feature Architecture Engineered for Direct h-Step XGBoost Models",
        "Table 4.1: Descriptive Statistics Across Evaluation Tracks and Nigerian Macroeconomic Regimes",
        "Table 4.2: Audit of Extreme Monthly Observations and Corresponding Policy/Methodological Events",
        "Table 4.3: Unit-Root, Stationarity, and Zivot–Andrews Structural-Break Test Results (Constant Spec 'c')",
        "Table 4.4: Pairwise Granger Causality Test Results on Stationary Monthly Changes (Lags 1–12)",
        "Table 4.5: Johansen Multivariate Cointegration Test Results (Trace and Maximum Eigenvalue Statistics)",
        "Table 4.6: Top Converged SARIMA Candidates (Training Set) and Estimated SARIMA(2,1,2)(0,0,1)₁₂ Parameters",
        "Table 4.7: VAR(1) Inflation Equation Parameter Estimates and Multivariate Block Exogeneity Wald Tests",
        "Table 4.8: VAR(1) Forecast Error Variance Decomposition (FEVD) of Δ Inflation with Cholesky Ordering Check",
        "Table 4.9: Chronologically Tuned XGBoost Hyperparameters and Top 12 Features by Gain & Permutation Impact",
        "Table 4.10: Track A Recursive Out-of-Sample Forecast Accuracy Across Horizons (2023-01 to 2024-12, n = 24)",
        "Table 4.11: Track B Full-Sample Robustness (2023-01 to 2026-05, n = 41) and Sub-Regime Stability Breakdown",
        "Table 4.12: Harvey–Leybourne–Newbold (1997) Modified Diebold–Mariano Forecast Accuracy Test Results",
        "Table A.1: Selected Regime Milestone Observations from Audited Master Dataset (2016–2026)",
        "Table C.1: VAR(1) 12-Month Orthogonalised Impulse Response Functions and Asymptotic Standard Errors",
    ]
    for item in tables_index:
        add_p(doc, item, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4.0)

    # --- LIST OF FIGURES ---
    add_prelim_heading(doc, "List of Figures")
    figs_index = [
        "Figure 4.1: Macroeconomic Evolution and Structural Regime Shifts in Nigeria (2016–2026)",
        "Figure 4.2: Stationary Monthly Changes and 12-Month Rolling Volatility Clustering (2016–2026)",
        "Figure 4.3: Robust STL Decomposition, Calendar Seasonality, and Cross-Regime Inflation Shifts",
        "Figure 4.4: Dependence Structure — Level Correlations, Lagged Pass-Through CCF, and ACF/PACF of Δ Inflation",
        "Figure 4.5: SARIMA(2,1,2)(0,0,1)₁₂ Model Adequacy and Residual Diagnostics (Track A: 2016–2024)",
        "Figure 4.6: VAR(1) Orthogonalised Impulse Response Functions, Cumulative Pass-Through, and FEVD",
        "Figure 4.7: XGBoost-Multivariate Feature Importance Analysis (Split Gain vs. Out-of-Sample Permutation)",
        "Figure 4.8: Track A (2023–2024) Out-of-Sample Forecast Comparison, Multi-Horizon RMSE, and CSFE",
        "Figure 4.9: Track B (2023–2026M5) Forecast Behaviour and Errors Across the January 2025 CPI Rebasing",
    ]
    for item in figs_index:
        add_p(doc, item, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4.0)

    # --- LIST OF ABBREVIATIONS ---
    add_prelim_heading(doc, "List of Abbreviations and Acronyms")
    abbr_rows = [
        ["ACF / PACF", "Autocorrelation Function / Partial Autocorrelation Function"],
        ["ADF / PP / KPSS", "Augmented Dickey–Fuller / Phillips–Perron / Kwiatkowski–Phillips–Schmidt–Shin"],
        ["AIC / AICc / BIC / HQIC", "Akaike / Corrected Akaike / Bayesian / Hannan–Quinn Information Criteria"],
        ["ARCH-LM", "Autoregressive Conditional Heteroskedasticity Lagrange Multiplier Test"],
        ["CBN / NBS / NMDPRA", "Central Bank of Nigeria / National Bureau of Statistics / Nigerian Midstream & Downstream Petroleum Regulatory Authority"],
        ["CCF / CSFE", "Cross-Correlation Function / Cumulative Squared Forecast Error"],
        ["COICOP / CPI", "Classification of Individual Consumption According to Purpose / Consumer Price Index"],
        ["DM / HLN-DM", "Diebold–Mariano Test / Harvey–Leybourne–Newbold Modified Diebold–Mariano Test"],
        ["ERPT", "Exchange Rate Pass-Through"],
        ["FEVD / IRF", "Forecast Error Variance Decomposition / Impulse Response Function"],
        ["FX / NAFEM / NFEM", "Foreign Exchange / Nigerian Autonomous Foreign Exchange Market / Nigerian Foreign Exchange Market"],
        ["MAE / RMSE / MAPE / MASE", "Mean Absolute Error / Root Mean Squared Error / Mean Absolute Percentage Error / Mean Absolute Scaled Error"],
        ["NLSS / MPC", "Nigeria Living Standards Survey / Monetary Policy Committee"],
        ["PMS", "Premium Motor Spirit (Retail Petrol)"],
        ["RF / XGBoost", "Random Forest / Extreme Gradient Boosting"],
        ["SARIMA / VAR / VECM", "Seasonal Autoregressive Integrated Moving Average / Vector Autoregression / Vector Error Correction Model"],
        ["STL / ZA", "Seasonal-Trend Decomposition Using LOESS / Zivot–Andrews Structural-Break Test"],
    ]
    add_thesis_table(
        doc,
        caption="Key Abbreviations and Technical Acronyms Used in This Dissertation",
        headers=["Abbreviation", "Full Terminology"],
        rows=abbr_rows,
        col_widths=[1.85, 4.15],
        right_align_from=99,
        font_size=10.0,
    )

    # =========================================================================
    # SECTION 2: MAIN BODY (Arabic Numerals Starting at Page 1)
    # =========================================================================
    sec_body = doc.add_section(WD_SECTION.NEW_PAGE)
    set_section_margins(sec_body)
    sec_body.different_first_page_header_footer = False
    sec_body.header.is_linked_to_previous = False
    sec_body.footer.is_linked_to_previous = False
    set_page_number_format(sec_body, fmt="decimal", start=1)

    hdr_body = sec_body.header.paragraphs[0]
    hdr_body.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_run_font(
        hdr_body.add_run("Comparative Forecasting of Headline Inflation in Nigeria: SARIMA, VAR, and XGBoost"),
        size_pt=9.5,
        italic=True,
        color=MUTED,
    )
    ftr_body = sec_body.footer.paragraphs[0]
    ftr_body.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(ftr_body, "PAGE", size_pt=11.0)

    # -------------------------------------------------------------------------
    # CHAPTER ONE: INTRODUCTION
    # -------------------------------------------------------------------------
    add_chapter_title(doc, "Chapter One", "Introduction", page_break_before=False)

    add_h2(doc, "1.1 Background to the Study")
    add_p(
        doc,
        "Price stability constitutes a foundational pillar of macroeconomic management, sustainable output growth, "
        "and poverty reduction. In developing, resource-dependent economies such as Nigeria, inflation volatility "
        "disproportionately erodes real wages, distorts long-term investment contracts, widens fiscal deficits, and "
        "undermines the credibility of monetary anchors. Between January 2003 and November 2026, Nigeria's official "
        "monthly All-Items Year-on-Year (YoY) headline inflation rate—computed by the National Bureau of Statistics "
        "(NBS) and disseminated concurrently by the Central Bank of Nigeria (CBN)—averaged approximately 14.5%, rarely "
        "returning to the CBN's single-digit target corridor of 6%–9%. Over the past decade (January 2016 to May 2026), "
        "headline inflation climbed from 9.62% in January 2016 to an unprecedented three-decade peak of 34.80% in "
        "December 2024 before stepping down to 27.61% in January 2025 following the NBS Consumer Price Index (CPI) "
        "rebasing (2024 = 100 base year) and moderating further toward 15.06%–15.93% in early 2026."
    )
    add_p(
        doc,
        "A defining structural feature of Nigeria's inflationary trajectory is its acute sensitivity to two "
        "interlocking cost-push transmission channels: the Naira/US Dollar exchange rate and the domestic retail pump "
        "price of Premium Motor Spirit (PMS, petrol). Despite being Africa's largest crude oil producer, Nigeria "
        "historically depended on imported refined petroleum products, industrial raw materials, machinery, and "
        "processed food inputs. Consequently, exchange-rate depreciations transmit rapidly through landed import "
        "prices into domestic consumer baskets. Over the 2016–2026 decade, the official CBN NGN/USD exchange rate "
        "underwent four distinct regime adjustments: the abandonment of the ₦197/USD peg in June–July 2016 (rising "
        "to ~₦305/USD), the April 2020 COVID-19 oil-price shock adjustment (~₦360–₦380/USD), the June 14, 2023 FX "
        "market unification collapsing multiple official windows into a willing-buyer willing-seller market (jumping "
        "from ₦460.70/USD in May 2023 to ₦769.82/USD by July 2023), and the February 2024 market-clearing convergence "
        "that lifted official averages above ₦1,505/USD and to a peak of ₦1,670.28/USD in November 2024."
    )
    add_p(
        doc,
        "Simultaneously, domestic petrol pricing shifted from a heavily regulated, fiscally unsustainable subsidy "
        "regime to market-determined retail pricing. Following the federal government's May 29, 2023 announcement "
        "removing the petrol subsidy, the NBS national average retail pump price across Nigeria's 36 states and the "
        "Federal Capital Territory (FCT) jumped by +129.2% in a single month—from ₦238.11/litre in May 2023 to "
        "₦545.83/litre in June 2023—before climbing further upon full downstream retail deregulation in September–"
        "October 2024 (exceeding ₦1,184/litre) and surging again to ₦1,596.25/litre in May 2026. Because petrol powers "
        "road freight, agricultural produce haulage, passenger transit, and decentralised micro-enterprise electricity "
        "generation across Nigeria, abrupt pump-price shocks reverberate swiftly across both energy and food CPI divisions."
    )
    add_p(
        doc,
        "Historically, operational inflation forecasting in Nigeria relied heavily on univariate Box–Jenkins "
        "autoregressive integrated moving average (ARIMA/SARIMA) models (Adebiyi et al., 2010; Doguwa & Alade, 2013). "
        "While SARIMA models parsimoniously capture autoregressive persistence and annual seasonal cycles, they rely "
        "exclusively on inflation's own historical trajectory. In an era characterised by abrupt exchange-rate "
        "realignments, energy-pricing liberalisation, and CPI methodological rebasing, evaluating whether multivariate "
        "econometric systems (Vector Autoregression, VAR) and modern nonlinear machine learning algorithms (Extreme "
        "Gradient Boosting, XGBoost) outperform univariate SARIMA benchmarks has become an urgent empirical and "
        "policy priority."
    )

    add_h2(doc, "1.2 Statement of the Research Problem")
    add_p(
        doc,
        "This dissertation builds directly upon an earlier undergraduate research project that forecast Nigeria's "
        "inflation rate using conventional univariate SARIMA models. Although univariate SARIMA provides a rigorous, "
        "well-calibrated short-term statistical benchmark during tranquil macroeconomic periods, it suffers from a "
        "fundamental structural blind spot: it ignores leading exogenous information embedded in exchange-rate "
        "depreciations and retail fuel price adjustments until those shocks have already passed into published CPI "
        "releases. During severe cost-push regime transitions—such as the post-May 2023 Nigerian reform episode—purely "
        "univariate models systematically lag upside inflation acceleration and exhibit severe inertia overshoot "
        "following abrupt methodological breaks such as the January 2025 CPI rebasing."
    )
    add_p(
        doc,
        "Conversely, expanding the modelling space from univariate SARIMA to multivariate Vector Autoregression "
        "(VAR/VECM) and nonlinear machine learning (XGBoost) is neither trivially superior nor free of statistical risk. "
        "Monthly Nigerian macroeconomic series with complete primary retail petrol price coverage span slightly more "
        "than one decade (T = 125 months, January 2016 – May 2026). On moderate monthly samples, richly parameterised "
        "multivariate models and high-dimensional tree ensembles face an acute bias–variance trade-off: adding lagged "
        "exchange rates, petrol prices, and rolling statistical features can inflate out-of-sample estimation variance "
        "at short horizons, while naive tree models trained on non-stationary inflation levels fail completely to "
        "extrapolate beyond historical training ceilings. Furthermore, many existing empirical studies suffer from "
        "methodological pitfalls including random train–test splitting on time series, look-ahead data leakage, "
        "spurious level regressions, or unverified secondary data. There is therefore a clear need for a rigorous, "
        "strictly chronological, fully reproducible comparative investigation answering a single central question: "
        "Does incorporating exchange rates and fuel prices improve the predictive accuracy of inflation forecasts in "
        "Nigeria, and which modelling approach—SARIMA, VAR/VECM, or XGBoost—performs best across horizons and regimes?"
    )

    add_h2(doc, "1.3 Aim and Specific Objectives of the Study")
    add_p(
        doc,
        "The overarching aim of this study is to rigorously investigate whether incorporating monthly Naira/US Dollar "
        "exchange rates and Nigerian petrol pump prices improves the out-of-sample forecasting accuracy and stability of "
        "Nigeria's headline inflation relative to a conventional univariate SARIMA benchmark, comparing linear "
        "multivariate econometrics (VAR/VECM) and nonlinear machine learning (XGBoost) within a unified, leakage-free "
        "computational framework. The specific objectives are to:"
    )
    add_item(doc, "Objective 1: ", "Acquire, cross-verify, and audit a complete primary-source monthly dataset of Nigeria's headline inflation rate, official NGN/USD exchange rate, and national average retail petrol (PMS) pump price from CBN and NBS repositories.")
    add_item(doc, "Objective 2: ", "Conduct comprehensive Exploratory Data Analysis (EDA) and preliminary econometric testing—including ADF, Phillips–Perron (PP), KPSS, Zivot–Andrews structural-break tests, pairwise Granger causality, and Johansen cointegration tests—to guide defensible model specification.")
    add_item(doc, "Objective 3: ", "Identify, estimate, and diagnostically validate an optimal univariate SARIMA benchmark model using training-set AICc/BIC criteria and Ljung–Box residual white-noise tests.")
    add_item(doc, "Objective 4: ", "Construct and estimate a stationary multivariate VAR system (alongside a cointegrated VECM robustness alternative), examining lag selection, eigenvalue stability, block exogeneity Wald tests, orthogonalised Impulse Response Functions (IRFs), and Forecast Error Variance Decomposition (FEVD).")
    add_item(doc, "Objective 5: ", "Design, tune via chronological TimeSeriesSplit cross-validation, and interpret a leakage-free XGBoost forecasting model (supplemented by a Univariate XGBoost ablation and a Random Forest robustness check) incorporating lagged macroeconomic shocks, rolling statistics, and seasonal encodings.")
    add_item(doc, "Objective 6: ", "Evaluate and formally compare out-of-sample forecasting performance across all modelling paradigms using MAE, RMSE, MAPE, MASE, sub-regime stability diagnostics, and Harvey–Leybourne–Newbold (1997) modified Diebold–Mariano tests across short (h = 1) and medium (h = 3, 6) horizons and across the January 2025 CPI rebasing.")

    add_h2(doc, "1.4 Research Questions")
    add_item(doc, "RQ1: ", "What are the integration orders, structural-break dates, Granger-predictive causal linkages, and cointegration properties among Nigeria's monthly headline inflation, Naira/USD exchange rate, and petrol pump price?")
    add_item(doc, "RQ2: ", "Does incorporating exchange rates and petrol pump prices improve the out-of-sample predictive accuracy of headline inflation forecasts in Nigeria relative to a univariate SARIMA benchmark?")
    add_item(doc, "RQ3: ", "Between linear multivariate econometrics (VAR/VECM) and nonlinear machine learning (XGBoost), which modelling approach delivers superior forecasting accuracy and cross-regime stability across 1-, 3-, and 6-month horizons?")
    add_item(doc, "RQ4: ", "How do Nigeria's mid-2023 exchange-rate and fuel-pricing reforms and the January 2025 NBS CPI rebasing affect relative model accuracy, structural stability, and monetary policy utility?")

    add_h2(doc, "1.5 Research Hypotheses")
    add_p(doc, "To subject the research questions to formal statistical falsification, three testable hypotheses are formulated:")
    add_item(doc, "Hypothesis 1 (H01 — Granger Non-Causality): ", "Lagged monthly changes in the Naira/USD exchange rate and Nigerian petrol pump price do not Granger-cause monthly changes in Nigeria's headline inflation rate. (Alternative H11: At least one of lagged exchange rate changes or petrol price changes Granger-causes headline inflation changes.)")
    add_item(doc, "Hypothesis 2 (H02 — No Exogenous Forecasting Gain): ", "Multivariate models incorporating exchange rates and petrol pump prices (VAR/VECM and XGBoost-Multivariate) do not achieve significantly lower out-of-sample forecast loss than univariate benchmarks (SARIMA and XGBoost-Univariate), i.e., E[L(e_multi,t) - L(e_uni,t)] >= 0 under squared-error (L2) and absolute-error (L1) loss functions.")
    add_item(doc, "Hypothesis 3 (H03 — Equal Accuracy of Linear VAR and Nonlinear XGBoost): ", "There is no statistically significant difference in out-of-sample forecast loss between the stationary multivariate VAR model and the nonlinear XGBoost-Multivariate model, i.e., E[L(e_XGB,t) - L(e_VAR,t)] = 0.")

    add_h2(doc, "1.6 Scope and Delimitation of the Study")
    add_p(
        doc,
        "The empirical analysis covers Nigeria at the national aggregate level using strictly monthly observations from "
        "January 2016 to May 2026 (T = 125 complete months), bounded at the start by the onset of continuous NBS "
        "electronic PMS Price Watch Excel tables (January 2016) and at the end by the latest published NBS PMS release "
        "(May 2026). To prevent methodological confounding from Nigeria's January 2025 CPI rebasing (2009 = 100 to "
        "2024 = 100), the study implements a Dual-Track chronological evaluation architecture: Track A (January 2016 – "
        "December 2024, T = 108) isolates the consistent 2009-base CPI era across horizons h = 1, 3, and 6 months, while "
        "Track B (January 2016 – May 2026, T = 125) stress-tests 1-step-ahead forecasting resilience across the "
        "post-rebasing era. The predictor set is deliberately parsimonious—focusing on official CBN USD/NGN rates and "
        "NBS retail petrol pump prices—to isolate energy and currency pass-through cleanly without overfitting small "
        "monthly samples."
    )

    add_h2(doc, "1.7 Significance of the Study")
    add_p(
        doc,
        "This study makes three distinct contributions. Methodologically, it demonstrates a rigorous, leakage-free "
        "progression from Box–Jenkins univariate time-series modelling to multivariate VAR/VECM econometrics and "
        "regularised difference-target XGBoost forecasting—resolving decision-tree ceiling truncation while controlling "
        "for exogenous value-added via formal univariate ML ablation and finite-sample HLN Diebold–Mariano testing. "
        "Empirically, it assembles and audits the most up-to-date primary CBN/NBS monthly macroeconomic panel spanning "
        "both the 2023 subsidy/FX reforms and the 2025 CPI rebasing, documenting an actual institutional API discrepancy "
        "in June 2025. For economic policy, the horizon-stratified findings provide actionable guidance to the CBN "
        "Monetary Policy Committee (MPC), the Federal Ministry of Finance, the NMDPRA, and the NBS on combining linear "
        "short-horizon nowcasting with nonlinear medium-term cost-push forecasting."
    )

    add_h2(doc, "1.8 Organisation of the Dissertation")
    add_p(
        doc,
        "The remainder of this dissertation is organised into four chapters. Chapter Two reviews the conceptual "
        "foundations, macroeconomic pass-through theories, and empirical forecasting literature spanning SARIMA, VAR, "
        "and machine learning. Chapter Three details the primary data acquisition, forensic audit, econometric test "
        "specifications, model architectures, and leakage-free evaluation protocol. Chapter Four presents and discusses "
        "all empirical findings—exploratory visualisations, preliminary test statistics, estimated models, comparative "
        "forecasting accuracy across horizons and regimes, and Diebold–Mariano hypothesis test verdicts. Chapter Five "
        "summarises the findings, draws conclusions, articulates policy recommendations, acknowledges limitations, "
        "and outlines priorities for future research."
    )

    # -------------------------------------------------------------------------
    # CHAPTER TWO: LITERATURE REVIEW AND THEORETICAL FRAMEWORK
    # -------------------------------------------------------------------------
    add_chapter_title(doc, "Chapter Two", "Literature Review and Theoretical Framework")

    add_h2(doc, "2.1 Conceptual Review")
    add_p(
        doc,
        "Headline inflation in Nigeria is formally defined as the twelve-month (year-on-year) percentage rate of change "
        "in the Composite All-Items Consumer Price Index (CPI), compiled monthly by the National Bureau of Statistics "
        "(NBS) across urban and rural price outlets spanning all 36 states and the FCT. Unlike core inflation (which "
        "excludes volatile agricultural farm produce and energy), headline inflation captures the complete cost-of-living "
        "basket experienced by Nigerian households and serves as the primary benchmark for monetary policy deliberation. "
        "Crucially, in January 2025 the NBS implemented a landmark CPI rebasing exercise shifting the price reference "
        "period from 2009 = 100 to 2024 = 100, expanding the consumer basket from 740 to 934 product varieties, "
        "re-weighting divisions using the 2023 Nigeria Living Standards Survey (NLSS), and adopting the international "
        "COICOP 2018 classification (13 divisions). While methodologically necessary to reflect contemporary spending "
        "patterns, the rebasing created an abrupt −7.19 percentage-point structural discontinuity between December 2024 "
        "(34.80%) and January 2025 (27.61%) that econometricians must explicitly distinguish from economic disinflation."
    )
    add_p(
        doc,
        "The nominal Naira/US Dollar exchange rate measures the domestic-currency price of one US Dollar. Between 2016 "
        "and mid-2023, Nigeria operated a segmented, multiple-window FX architecture featuring fixed or managed official "
        "windows alongside the Investors and Exporters (I&E / NAFEX) window and an active parallel Bureau de Change "
        "(BDC) market. In June 2023, the CBN unified official segments into the Nigerian Autonomous Foreign Exchange "
        "Market (NAFEM, subsequently enhanced via the Electronic Foreign Exchange Matching System, EFEMS/NFEM), allowing "
        "official central rates to float toward market-clearing levels. Similarly, domestic petrol (Premium Motor Spirit, "
        "PMS) pricing transitioned from administratively capped pump prices backed by federal subsidies (₦87–₦195/L "
        "during 2016–2022) to full market deregulation following the May 29, 2023 subsidy removal and the subsequent "
        "entry of domestic refining capacity (Dangote Refinery) alongside NNPCL retail pricing adjustments in 2024–2026."
    )

    add_h2(doc, "2.2 Theoretical Framework")
    add_h3(doc, "2.2.1 Cost-Push Inflation and Structuralist Macroeconomics")
    add_p(
        doc,
        "Classical monetarist frameworks attribute sustained inflation primarily to excessive monetary expansion "
        "relative to real output growth. However, structuralist and post-Keynesian cost-push theories emphasise that "
        "in developing economies constrained by supply bottlenecks, import dependence, and infrastructural deficits, "
        "persistent price escalations frequently originate from supply-side input shocks—specifically energy prices "
        "and currency depreciation. Under mark-up pricing behaviour, firms set domestic retail prices as a margin over "
        "unit production and distribution costs; when imported inputs or transport fuel prices rise abruptly, firms "
        "pass cost increases forward to consumers, triggering wage-price and expectation-driven persistence even when "
        "aggregate demand is subdued."
    )

    add_h3(doc, "2.2.2 Exchange Rate Pass-Through (ERPT) Theory")
    add_p(
        doc,
        "Exchange Rate Pass-Through (ERPT) describes the elasticity of domestic consumer prices with respect to a one "
        "percent nominal exchange-rate depreciation (Goldberg & Knetter, 1997). In an open economy with incomplete "
        "domestic substitutes for imported consumer staples, pharmaceuticals, industrial intermediates, and refined "
        "energy, currency depreciation operates through two channels: a direct first-round effect on imported final "
        "goods in the CPI basket, and an indirect second-round effect via higher domestic production costs and upward "
        "revisions in inflation expectations. Crucially, Taylor (2000) established in a staggered price-setting framework "
        "that ERPT is regime-dependent and endogenous to the prevailing inflation environment: in high-inflation, "
        "weaker-anchor economies, firms interpret currency depreciations as permanent rather than transitory and "
        "therefore pass a substantially larger share of exchange-rate shocks into retail prices—and do so faster—than "
        "in low-inflation economies."
    )

    add_h3(doc, "2.2.3 Energy Price Transmission and Asymmetric Cost-Push Dynamics")
    add_p(
        doc,
        "In Nigeria, retail petrol (PMS) functions not merely as a household transport fuel but as a universal "
        "intermediate input powering inter-state agricultural haulage, urban transit, retail cold-chain logistics, "
        "and millions of small-scale petrol generators compensating for national grid shortfalls. Energy shocks "
        "therefore propagate across both direct CPI transport/energy weights and indirect food-price margins over "
        "1- to 9-month lags. Moreover, retail price adjustments often exhibit downward nominal rigidity ('rockets and "
        "feathers' asymmetry) and threshold nonlinearities: acute discrete subsidy removals interact multiplicatively "
        "with simultaneous FX depreciations to shift inflation dynamics beyond linear approximations."
    )

    add_h3(doc, "2.2.4 Bias–Variance Trade-Off Across Econometric and Machine Learning Forecasters")
    add_p(
        doc,
        "Statistical learning theory frames comparative forecasting as a fundamental bias–variance trade-off. "
        "Parsimonious linear models (SARIMA and low-order VAR) impose strong functional linearity and low parameter "
        "counts, yielding minimal estimation variance on moderate monthly samples (T ≈ 70–125) at the expense of "
        "potential specification bias when nonlinear threshold interactions dominate. Conversely, nonparametric "
        "tree-based ensembles such as XGBoost (Chen & Guestrin, 2016) can approximate arbitrary nonlinear interactions "
        "between lagged currency and fuel shocks, reducing approximation bias over multi-month transmission windows, "
        "but risk higher estimation variance at 1-step horizons unless tightly regularised (shallow tree depth, L1/L2 "
        "leaf shrinkage, chronological validation) and reformulated in differences to preserve extrapolation capability."
    )

    add_h2(doc, "2.3 Empirical Literature Review")
    add_h3(doc, "2.3.1 Univariate SARIMA Inflation Forecasting in Nigeria")
    add_p(
        doc,
        "Following the canonical Box–Jenkins paradigm (Box, Jenkins, Reinsel, & Ljung, 2015), Central Bank of Nigeria "
        "researchers established SARIMA as the foundational short-term inflation benchmark. In a landmark CBN Occasional "
        "Paper, Adebiyi, Adenuga, Abeng, Omanukwue, and Ononugbo (2010) evaluated SARIMA and SARIMAX models for "
        "headline, food, and core inflation in Nigeria over 1- to 12-month horizons. They found that standalone SARIMA "
        "delivered superior precision for core and food sub-indices, whereas parsimonious SARIMAX specifications "
        "incorporating the retail pump price of petrol, reserve money, and agricultural rainfall outperformed pure "
        "univariate models for headline inflation. Extending this research in the CBN Journal of Applied Statistics, "
        "Doguwa and Alade (2013) confirmed that while univariate SARIMA remains difficult to beat at very short "
        "horizons due to strong monthly CPI persistence, exogenous cost-push covariates systematically sharpen "
        "headline inflation projections."
    )

    add_h3(doc, "2.3.2 Multivariate VAR and Cointegration Evidence on Exchange Rates and Fuel Prices")
    add_p(
        doc,
        "Since Sims (1980) introduced Vector Autoregression as an atheoretical alternative to rigid structural "
        "simultaneous-equation models—and Johansen (1988) formalised maximum-likelihood cointegration testing for "
        "integrated I(1) systems—VAR and VECM frameworks have dominated empirical pass-through research in emerging "
        "economies. Nigerian VAR, SVAR, and ARDL studies consistently document positive, statistically significant, "
        "albeit incomplete exchange-rate pass-through to domestic CPI, alongside rapid cost-push inflation impulses "
        "following upward adjustments in retail PMS and diesel prices. Notably, empirical variance decompositions "
        "frequently indicate that while inflation's own inertia accounts for the majority of 1-month forecast error "
        "variance, external exchange-rate and energy shocks explain an expanding share (often 20%–35%) over 3- to "
        "12-month horizons. However, econometricians caution that discrete policy regime shifts—such as abrupt currency "
        "devaluations or subsidy removals—frequently fracture linear long-run cointegrating vectors, causing VECMs "
        "to underperform stationary differenced VARs out-of-sample."
    )

    add_h3(doc, "2.3.3 Machine Learning in Macroeconomic Inflation Forecasting")
    add_p(
        doc,
        "A rapidly growing econometric literature evaluates whether modern machine learning algorithms outperform "
        "classical linear benchmarks in macroeconomic forecasting. In a seminal Journal of Business & Economic "
        "Statistics study, Medeiros, Vasconcelos, Veiga, and Zilberman (2021) compared 16 machine learning methods "
        "against standard linear autoregressive and factor benchmarks on U.S. CPI inflation across multiple horizons, "
        "demonstrating that tree-based ensembles (notably Random Forests and gradient boosting) achieved systematic "
        "out-of-sample gains precisely because they capture nonlinearities and variable interactions across "
        "macroeconomic covariates. Gradient Boosted Decision Trees—specifically XGBoost (Chen & Guestrin, 2016)—"
        "augment iterative residual boosting with second-order Taylor approximations and explicit L1/L2 leaf-weight "
        "penalties, making them well-suited to structured tabular macroeconomic series. Recent emerging-market and "
        "Nigerian applications similarly report promising accuracy improvements from XGBoost and hybrid ML models, "
        "though rigorous evaluation requires strict chronological validation, scale-free MASE benchmarking (Hyndman & "
        "Koehler, 2006), and formal finite-sample Diebold–Mariano significance tests (Diebold & Mariano, 1995; Harvey, "
        "Leybourne, & Newbold, 1997)."
    )

    add_h2(doc, "2.4 Research Gaps and Justification for the Present Study")
    add_p(
        doc,
        "Four substantive gaps in the existing Nigerian inflation forecasting literature motivate this dissertation. "
        "First, virtually no peer-reviewed comparative study spans Nigeria's unprecedented 2023–2026 policy regime—encompassing "
        "both the May–June 2023 fuel subsidy removal and FX unification and the January 2025 NBS CPI rebasing—using "
        "audited, 100% primary-source CBN and NBS data. Second, prior machine learning studies on Nigerian inflation "
        "rarely isolate the incremental predictive contribution of exogenous covariates (FX and petrol prices) via "
        "controlled univariate ML ablation, nor do they address decision-tree ceiling truncation across structural "
        "inflation surges via difference-target reformulation. Third, existing studies rarely contrast stationary "
        "differenced VARs directly against cointegrated VECMs out-of-sample across structural breaks. Fourth, very "
        "few Nigerian forecasting studies evaluate performance systematically across multiple horizons (h = 1, 3, 6 "
        "months) using formal finite-sample HLN Diebold–Mariano tests. Addressing all four gaps simultaneously "
        "establishes a defensible, reproducible benchmark for both academic researchers and Nigerian policymakers."
    )

    # -------------------------------------------------------------------------
    # CHAPTER THREE: RESEARCH METHODOLOGY
    # -------------------------------------------------------------------------
    add_chapter_title(doc, "Chapter Three", "Research Methodology")

    add_h2(doc, "3.1 Research Design and Analytical Workflow")
    add_p(
        doc,
        "This study employs a quantitative, reproducible, ex-post comparative time-series forecasting design structured "
        "in four sequential computational stages: (i) programmatic primary-source data acquisition and forensic audit; "
        "(ii) exploratory data analysis and preliminary econometric testing (stationarity, structural breaks, Granger "
        "causality, and Johansen cointegration); (iii) strictly chronological model specification, estimation, "
        "diagnostics, and expanding-window out-of-sample forecasting across SARIMA, VAR/VECM, and XGBoost (with "
        "ablation and Random Forest benchmarks); and (iv) unified out-of-sample accuracy evaluation, regime-stability "
        "decomposition, and formal Diebold–Mariano hypothesis testing."
    )

    add_h2(doc, "3.2 Primary Data Sources, Variable Definitions, and Forensic Audit")
    add_p(
        doc,
        "All observations were retrieved programmatically via src/01_acquire_data.py directly from official Nigerian "
        "institutional data repositories and archived unmodified prior to processing. No synthetic observations were "
        "fabricated and no missing-value imputation was required, as the merged monthly panel contains 125 complete "
        "consecutive observations spanning January 2016 to May 2026 (Table 3.1)."
    )

    add_thesis_table(
        doc,
        caption="Table 3.1: Primary-Source Macroeconomic Variable Inventory and Audited Coverage (2016–2026)",
        headers=["Variable", "Identifier", "Frequency & Unit", "Institutional Primary Source", "Audited Window (T)"],
        rows=[
            ["Headline Inflation Rate", "inflation_yoy", "Monthly; % (All-Items YoY CPI)", "NBS CPI Catalog 154 (Table 1, 2024=100) reconciled with CBN Inflation API", "Jan 2016 – May 2026 (125)"],
            ["Naira/USD Exchange Rate", "fx_usd_central_mean", "Monthly mean of daily quotes; ₦/USD", "CBN Official Exchange Rates API (6,130 daily USD quotes; 12–23 obs/mo)", "Jan 2016 – May 2026 (125)"],
            ["Petrol (PMS) Pump Price", "pms_price_ngn", "Monthly national 36-state + FCT mean; ₦/Litre", "NBS Premium Motor Spirit Price Watch (66 official Excel/ZIP tables)", "Jan 2016 – May 2026 (125)"],
        ],
        col_widths=[1.15, 1.05, 1.25, 1.55, 1.00],
        right_align_from=4,
        note="Complete panel: 125/125 non-missing monthly cases. Daily CBN USD trading-day density ranges from 12 to 23 days/month (mean = 20.36). Cross-release reconciliation across overlapping NBS PMS spreadsheets verified zero discrepancies (max_diff < ₦0.01/L).",
    )

    add_p(
        doc,
        "A rigorous forensic cross-verification between the CBN Inflation API and NBS's statutory CPI workbook "
        "(cpi_1New_November2026.xlsx, Table 1) across all 41 overlapping months (January 2023 – May 2026) confirmed "
        "exact numerical agreement (±0.005 percentage points) for 40 of 41 months, while uncovering one institutional "
        "API transcription anomaly in June 2025: CBN's web API duplicated May 2025's headline rate (26.06%), whereas "
        "NBS's primary CPI table officially reports 25.29% (25.2867%). Because the NBS is the statutory producer of "
        "Nigeria's CPI, the master analytical series adopts NBS's official 25.29% for June 2025 while preserving the "
        "raw CBN column for complete audit transparency.",
        bold_prefix="Forensic Data Audit Catch: ",
    )

    add_h2(doc, "3.3 Transformations and Dual-Track Chronological Evaluation Framework")
    add_p(
        doc,
        "Because official NGN/USD exchange rates (₦196.50 to ₦1,670.28) and retail petrol prices (₦99.80 to "
        "₦1,596.25/L) span nearly an order of magnitude across regimes, natural logarithms (ln e_t and ln p_t) are "
        "applied to stabilise multiplicative variance and express first differences as approximate monthly percentage "
        "changes: Δln(e_t) × 100 and Δln(p_t) × 100. Headline inflation (π_t) is retained in percentage points and "
        "first-differenced (Δπ_t = π_t − π_{t−1}) when required for stationarity. Crucially, all out-of-sample model "
        "forecasts are reconstructed back into original headline inflation percentage-point levels (π_hat_{t+h}) so "
        "that MAE, RMSE, MAPE, MASE, and Diebold–Mariano loss differentials are strictly comparable across all models."
    )
    add_p(
        doc,
        "Random train–test splitting is strictly invalid for dependent time-series data because it leaks future "
        "macroeconomic regimes into training parameters. Instead, this dissertation employs a strictly chronological "
        "expanding-window (recursive) evaluation design across two complementary tracks:"
    )
    add_item(doc, "Track A (Primary Consistent-Methodology Sample, 2016M1–2024M12, T = 108): ", "Isolates the homogeneous 2009-base CPI era prior to the January 2025 rebasing. Initial model selection and hyperparameter tuning use exclusively 2016M1–2022M12 (n = 84 months). Recursive out-of-sample evaluation spans 2023M1–2024M12 (n_test = 24 months) at horizons h = 1, 3, and 6 months, re-estimating parameters at every forecast origin t = T − h using strictly historical observations <= t.")
    add_item(doc, "Track B (Full-Sample Structural-Break Robustness, 2016M1–2026M5, T = 125): ", "Extends recursive 1-step-ahead forecasting through May 2026 (2023M1–2026M5, n_test = 41 months), evaluating both unadjusted specifications and break-aware variants incorporating a public methodological step dummy (D_rebase_2025 = 1 for t >= 2025M1), alongside sub-regime decompositions separating pre-shock (2023M1–M5), peak-reform surge (2023M6–2024M12), and post-rebasing (2025M2–2026M5) stability.")

    add_h2(doc, "3.4 Preliminary Statistical Tests")
    add_p(
        doc,
        "To establish integration orders rigorously without relying on a single test's finite-sample assumptions, four "
        "complementary unit-root and stationarity procedures are applied to both levels and first differences:"
    )
    add_item(doc, "Augmented Dickey–Fuller (ADF) Test (Dickey & Fuller, 1979): ", "Tests the null hypothesis of a unit root (H0: γ = 0) in Δy_t = α + βt + γy_{t−1} + Σ_{j=1}^k δ_j Δy_{t−j} + ε_t under constant ('c') and constant-plus-trend ('ct') specifications with AIC lag selection (maxlag = 12).")
    add_item(doc, "Phillips–Perron (PP) Test (Phillips & Perron, 1988): ", "Computes the nonparametric Z_τ unit-root statistic correcting the Dickey–Fuller t-ratio for serial correlation and heteroskedasticity via a Newey–West Bartlett-kernel long-run variance estimator (bandwidth floor[4(T/100)^(2/9)]) with MacKinnon p-values—providing superior finite-sample power under clustered volatility shocks.")
    add_item(doc, "KPSS Stationarity Test (Kwiatkowski et al., 1992): ", "Reverses the null hypothesis to level/trend stationarity (H0: y_t ~ I(0)), serving as a confirmatory cross-check against low-power unit-root tests.")
    add_item(doc, "Zivot–Andrews (1992) Endogenous Structural-Break Test: ", "Tests for a unit root while endogenously estimating an unknown single structural break date across the central 70% sample trim, avoiding the classic Perron bias whereby a stationary broken series mimics a random walk.")
    add_p(
        doc,
        "Predictive precedence is evaluated via pairwise Granger causality F-tests (Granger, 1969) on stationary "
        "monthly changes across lags p in {1, 2, 3, 4, 6, 12}. Long-run equilibrium among I(1) levels Y_t = [π_t, ln e_t, "
        "ln p_t]' is tested using Johansen's (1988) maximum-likelihood Trace and Maximum Eigenvalue statistics across "
        "BIC-optimal and higher lag orders."
    )

    add_h2(doc, "3.5 Univariate SARIMA Benchmark Specification")
    add_p(
        doc,
        "The multiplicative Seasonal Autoregressive Integrated Moving Average model, SARIMA(p, d, q)(P, D, Q)_s "
        "with seasonal period s = 12 months (Box et al., 2015), is specified using the backshift operator B as:"
    )
    add_equation(doc, "Φ_P(B¹²) φ_p(B) (1 − B)^d (1 − B¹²)^D π_t  =  Θ_Q(B¹²) θ_q(B) ε_t ,     ε_t ~ WN(0, σ²)", "3.1")
    add_p(
        doc,
        "Guided by Stage 2 unit-root tests (d = 1) and ACF/PACF diagnostics of Δπ_t, candidate specifications across "
        "p in {0,1,2,3}, q in {0,1,2}, and P, D, Q in {0,1} (with p+q+P+Q <= 5) are estimated via exact maximum "
        "likelihood strictly inside the 2016–2022 training window. The optimal specification minimises corrected AIC "
        "(AICc = AIC + 2k(k+1)/(n−k−1)) among converged models satisfying stationarity, invertibility, and white-noise "
        "residuals (Ljung–Box Q-test p > 0.05 across lags 6, 12, 18, and 24, plus ARCH-LM heteroskedasticity checks)."
    )

    add_h2(doc, "3.6 Multivariate VAR and VECM Econometric Specification")
    add_p(
        doc,
        "Let Z_t = [Δln(e_t)×100, Δln(p_t)×100, Δπ_t]' denote the 3×1 vector of stationary monthly changes. The "
        "reduced-form VAR(p) system is written as:"
    )
    add_equation(doc, "Z_t  =  c  +  Σ_{i=1}^{p} A_i Z_{t−i}  +  u_t ,     u_t ~ (0, Σ_u)", "3.2")
    add_p(
        doc,
        "Lag length p in {1,...,8} is selected strictly inside the training window via AIC, BIC, HQIC, and Final "
        "Prediction Error (FPE). Dynamic stability requires all eigenvalues of the companion matrix to lie strictly "
        "inside the unit circle (max|λ_i| < 1). Structural transmission is investigated via multivariate block exogeneity "
        "Wald tests, orthogonalised Impulse Response Functions (IRFs) with asymptotic 95% confidence bands, and "
        "12-month Forecast Error Variance Decomposition (FEVD) under the economically grounded Cholesky ordering "
        "Δln(e_t) → Δln(p_t) → Δπ_t (import-cost parity), cross-checked against the reverse ordering Δln(p_t) → "
        "Δln(e_t) → Δπ_t. Multi-step forecasts Z_hat_{t+h} are iterated strictly endogenously (never using future "
        "realised FX or PMS) and cumulated back to inflation levels: π_hat_{t+h} = π_t + Σ_{j=1}^h Δπ_hat_{t+j}. "
        "As an econometric robustness alternative addressing Johansen's lag-sensitive rank-1 signal, a Vector Error "
        "Correction Model VECM(r=1, k_ar_diff=2) is estimated in levels Y_t = [ln e_t, ln p_t, π_t]' with restricted "
        "intercept inside the cointegrating relation."
    )

    add_h2(doc, "3.7 Machine Learning Architecture: Difference-Target XGBoost")
    add_p(
        doc,
        "Extreme Gradient Boosting (XGBoost; Chen & Guestrin, 2016) constructs an additive ensemble of K regression "
        "trees minimising a regularised second-order objective:"
    )
    add_equation(doc, "L(φ) = Σ_{t} (y_t − ŷ_t)²  +  Σ_{k=1}^{K} [ γ T_k + ½ λ ||w_k||² + α ||w_k||_1 ]", "3.3")
    add_p(
        doc,
        "A critical statistical pitfall in applying tree-based models to trending macroeconomic series is ceiling "
        "truncation: regression trees output weighted averages of training-set leaf targets and therefore cannot "
        "extrapolate above the historical training maximum (21.47% in 2016–2022) when forecasting Nigeria's 2023–2024 "
        "surge (21.8%–34.8%). To eliminate this failure cleanly while preserving 100% causal chronology, XGBoost is "
        "formulated as a direct h-step difference-target regressor predicting y_{t+h}^{(h)} = π_{t+h} − π_t from "
        "27 strictly lagged features observed at or before origin t (Table 3.2), reconstructing level forecasts as "
        "π_hat_{t+h} = π_t + ŷ_{t+h}^{(h)}. Hyperparameters are tuned strictly inside the initial training window "
        "(target_date <= 2022-12) using 5-fold chronological TimeSeriesSplit with exact split-finding (tree_method='exact') "
        "over max_depth in {2,3}, learning_rate in {0.03,0.06}, n_estimators in {60,120}, min_child_weight in {3,5}, "
        "reg_alpha in {0.1,1.0}, and reg_lambda in {2.0,5.0}. To cleanly isolate the predictive value of FX and PMS "
        "within the ML paradigm, an identical Univariate XGBoost ablation (using only inflation history and seasonality) "
        "and a Multivariate Random Forest check (Medeiros et al., 2021) are estimated alongside the primary model."
    )

    add_thesis_table(
        doc,
        caption="Table 3.2: Strictly Causal Feature Architecture Engineered at Forecast Origin t (Zero Look-Ahead Leakage)",
        headers=["Feature Group", "Count", "Specific Strictly Lagged Features (Observed <= Origin t)", "Economic / Empirical Rationale"],
        rows=[
            ["Inflation History", "10", "Δπ_{t}, Δπ_{t−1}, Δπ_{t−2}, Δπ_{t−3}, Δπ_{t−5}, Δπ_{t−11}; 3m & 6m rolling means; 6m rolling SD; 12m trend change", "Captures strong AR(1–4) persistence, momentum, and base-effect dynamics"],
            ["Exchange Rate (FX)", "7", "Δln(e)_{t..t−3}; 3m & 6m cumulative depreciation; 6m rolling FX volatility", "Captures peak 1–4 month ERPT and volatility-driven pricing uncertainty"],
            ["Petrol Price (PMS)", "7", "Δln(p)_{t..t−3}; 3m & 6m cumulative PMS growth; 6m rolling PMS volatility", "Captures 1–2 month direct energy pass-through and 6m second-round food/transport effects"],
            ["Nonlinear Interaction", "1", "(FX 3m cumulative depreciation × PMS 3m cumulative growth) / 100", "Captures multiplicative cost-push amplification during simultaneous reforms"],
            ["Calendar Seasonality", "2", "sin(2π·m_{t+h}/12), cos(2π·m_{t+h}/12) for known target calendar month", "Deterministic annual harvest/festive seasonal cycle encoding"],
        ],
        col_widths=[1.15, 0.45, 2.35, 2.05],
        right_align_from=99,
        font_size=9.0,
    )

    add_h2(doc, "3.8 Forecast Evaluation Metrics and Diebold–Mariano Significance Testing")
    add_p(
        doc,
        "Defining level forecast error as e_t = π_t − π_hat_t across N evaluation dates, predictive accuracy is "
        "quantified via Mean Absolute Error (MAE = N⁻¹ Σ|e_t|), Root Mean Squared Error (RMSE = [N⁻¹ Σ e_t²]^{1/2}), "
        "Mean Absolute Percentage Error (MAPE = 100·N⁻¹ Σ|e_t/π_t|), and Hyndman & Koehler's (2006) Mean Absolute "
        "Scaled Error (MASE = MAE / Q_1, where Q_1 = 0.4087 pp is the in-sample 2016–2022 1-step random-walk MAE), "
        "supplemented by Error Standard Deviation, Maximum Absolute Error (MaxAE), and Directional Accuracy (%). "
        "Pairwise statistical significance of loss differentials d_t = L(e_{1,t}) − L(e_{2,t}) (under both L2 squared "
        "and L1 absolute loss) is assessed using the Diebold–Mariano (1995) test with Harvey, Leybourne, and Newbold's "
        "(1997) finite-sample adjustment evaluated against Student's t_{N−1} distribution:"
    )
    add_equation(doc, "DM_HLN  =  sqrt( [N + 1 − 2h + h(h − 1)/N] / N ) · ( d̄ / sqrt( V̂_HAC(d̄) ) )  ~  t_{N−1}", "3.4")

    add_h2(doc, "3.9 Computational Environment and Reproducibility Protocol")
    add_p(
        doc,
        "All computations were executed deterministically in Python 3.14.3 within an isolated virtual environment "
        "(pandas 3.1.2, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, scikit-learn 1.10.0, xgboost 3.5.0, matplotlib, "
        "seaborn, openpyxl, requests, python-docx 1.2.0; RANDOM_SEED = 42). Python was selected over R because it "
        "unifies automated institutional API/Excel ingestion, exact state-space/VAR econometrics, and regularised "
        "gradient boosting within a single version-pinned repository (publicly reproducible via run_all.py)."
    )

    # -------------------------------------------------------------------------
    # CHAPTER FOUR: EMPIRICAL RESULTS, ANALYSIS, AND DISCUSSION
    # -------------------------------------------------------------------------
    add_chapter_title(doc, "Chapter Four", "Empirical Results, Analysis, and Discussion")

    add_h2(doc, "4.1 Exploratory Data Analysis and Structural Regime Diagnostics")
    add_p(
        doc,
        "Table 4.1 summarises the distributional evolution of Nigeria's headline inflation, official NGN/USD exchange "
        "rate, and national retail petrol price across Track A (2016–2024), Track B (2016–2026M5), and three distinct "
        "macroeconomic regimes. Moving from Regime 1 (pre-reform, 2016M1–2023M5) to Regime 2 (post-subsidy/FX reform, "
        "2023M6–2024M12), average headline inflation exactly doubled from 15.35% to 30.63%, mean official FX rose "
        "3.56-fold from ₦342.51 to ₦1,219.53/USD, and average petrol prices surged 4.84-fold from ₦161.31 to "
        "₦780.82/litre. Simultaneously, monthly exchange-rate return volatility jumped 4.2-fold (3.38% to 14.15%) and "
        "petrol-price volatility tripled (5.94% to 18.98%)."
    )
    add_p(
        doc,
        "Crucially, distributional testing empirically validates our Dual-Track design: inside consistent 2009-base "
        "Track A, monthly inflation changes (Δπ_t) are nearly symmetric and fail to reject Gaussian normality "
        "(skewness = +0.32, excess kurtosis = +0.51, Jarque–Bera p = 0.265). Extending into Regime 3 (post-2025 CPI "
        "rebasing) injects severe negative skewness (−3.31) and extreme leptokurtosis (+22.30; JB p < 0.0001), "
        "driven overwhelmingly by the −7.19 pp January 2025 methodological rebasing drop (modified z = −13.90)."
    )

    add_thesis_table(
        doc,
        caption="Table 4.1: Descriptive Statistics Across Evaluation Tracks and Nigerian Macroeconomic Regimes",
        headers=["Sample / Regime", "N", "Inflation % Mean (SD)", "FX ₦/USD Mean (SD)", "PMS ₦/L Mean (SD)", "Δπ (pp) Mean (SD) [JB p]", "Δln FX (%) Mean (SD)", "Δln PMS (%) Mean (SD)"],
        rows=[
            ["Track A (2016–2024)", "108", "18.04 (6.78)", "496.8 (375.7)", "270.3 (253.8)", "+0.24 (0.62) [0.265]", "+1.93 (6.91)", "+2.23 (9.93)"],
            ["Track B (2016–26M5)", "125", "18.44 (6.64)", "630.0 (486.1)", "391.3 (392.2)", "+0.05 (0.99) [<0.001]", "+1.57 (6.52)", "+2.16 (9.72)"],
            ["Regime 1 (16M1–23M5)", "89", "15.35 (3.38)", "342.5 (65.4)", "161.3 (29.1)", "+0.15 (0.54) [0.021]", "+0.97 (3.38)", "+0.88 (5.94)"],
            ["Regime 2 (23M6–24M12)", "19", "30.63 (3.82)", "1,219.5 (386.4)", "780.8 (211.8)", "+0.65 (0.76) [0.283]", "+6.40 (14.15)", "+8.46 (18.98)"],
            ["Regime 3 (25M1–26M5)", "17", "21.00 (5.11)", "1,476.1 (79.5)", "1,160.0 (186.6)", "−1.11 (1.85) [<0.001]", "−0.74 (2.15)", "+1.73 (8.51)"],
        ],
        col_widths=[1.15, 0.32, 0.78, 0.78, 0.78, 0.92, 0.64, 0.63],
        right_align_from=1,
        font_size=8.5,
        note="Source: Author's computation from verified CBN & NBS primary datasets (stage2_descriptive_stats.csv).",
    )

    add_thesis_table(
        doc,
        caption="Table 4.2: Forensic Outlier Audit — Major Extreme Monthly Shocks Mapped to Documented Nigerian Policy Events",
        headers=["Month", "Series", "Monthly Change", "Modified z", "Documented Institutional / Economic Event"],
        rows=[
            ["2016-03", "Δln(PMS)", "+30.73%", "+15.96", "Acute 2016 fuel scarcity prior to May 2016 PMS cap revision"],
            ["2016-06 / 07", "Δln(FX)", "+16.29% / +24.03%", "+126.9 / +187.3", "CBN abandons ₦197/USD peg; transition to flexible interbank FX"],
            ["2020-04", "Δln(FX)", "+9.73%", "+75.81", "COVID-19 oil-price shock official Naira devaluation"],
            ["2023-06", "Δln(PMS) / Δln(FX)", "+82.96% / +27.70%", "+43.2 / +216.0", "Federal subsidy removal (May 29) & CBN FX unification (Jun 14)"],
            ["2024-02", "Δln(FX)", "+46.97%", "+366.27", "NAFEM/NFEM market-clearing convergence (₦941 → ₦1,506/USD)"],
            ["2024-04", "Δln(FX)", "−20.03%", "−156.37", "CBN FX backlog clearance & monetary tightening rally"],
            ["2024-09 / 10", "Δln(PMS)", "+21.58% / +13.96%", "+11.2 / +7.2", "Full downstream PMS retail deregulation & refinery pricing transition"],
            ["2025-01", "Δπ (pp)", "−7.19 pp", "−13.90", "NBS CPI Rebasing (2024 = 100 base year, COICOP 2018, 934 varieties)"],
            ["2025-05", "Δln(PMS)", "−18.72%", "−9.86", "Domestic refinery price competition & retail pump-price reduction"],
            ["2026-03 / 04", "Δln(PMS)", "+20.33% / +17.37%", "+10.5 / +9.0", "2026 retail petrol pump-price surge (reaching ₦1,596/L by May 2026)"],
        ],
        col_widths=[0.85, 0.95, 1.05, 0.85, 2.30],
        right_align_from=2,
        font_size=8.8,
        note="Every flagged Tukey 3×IQR / MAD outlier corresponds to a verified policy or market shock; zero observations were deleted or winsorised.",
    )

    add_thesis_figure(doc, "fig01_series_levels_and_regimes.png", "Figure 4.1: Macroeconomic Evolution and Structural Regime Shifts in Nigeria (2016–2026).")
    add_thesis_figure(doc, "fig02_changes_and_rolling_volatility.png", "Figure 4.2: Stationary Monthly Changes and 12-Month Rolling Volatility Clustering (2016–2026).")
    add_thesis_figure(doc, "fig03_inflation_stl_and_seasonality.png", "Figure 4.3: Robust STL Decomposition (Track A), Calendar-Month Seasonality, and Cross-Regime Inflation Shifts.")
    add_thesis_figure(doc, "fig04_correlations_ccf_and_acf_pacf.png", "Figure 4.4: Level Correlations, Stationary Lagged Pass-Through CCF (Peaking at Lags 1–2), and ACF/PACF of Δ Inflation.")

    add_p(
        doc,
        "Visual diagnostics (Figures 4.1–4.4) illuminate four vital structural properties. First, Figure 4.2 confirms "
        "intense volatility clustering: 12-month rolling FX volatility surged above 17% in 2024, PMS volatility "
        "reached 24% post-June 2023, and inflation-change volatility jumped four-fold (>2.3 pp) immediately upon "
        "January 2025 CPI rebasing. Second, STL decomposition (Figure 4.3) reveals that Nigeria's YoY inflation is "
        "overwhelmingly trend-dominated with moderate annual seasonal modulation (±1.5–2.0 pp). Third, Figure 4.4 "
        "contrasts spurious level correlations (r = 0.923–0.953 due to shared upward stochastic trends) against "
        "stationary lagged cross-correlations: exchange-rate changes exhibit significant contemporaneous (r_0 = +0.268, "
        "p = 0.005) and peak 1-month lagged correlation with Δπ_t (r_1 = +0.328, p = 0.0006), whereas petrol-price "
        "changes are insignificant contemporaneously (r_0 = +0.140, p = 0.150) but surge to highly significant 1- and "
        "2-month pass-through (r_1 = +0.315, p = 0.001; r_2 = +0.330, p = 0.0006) with secondary 7–9 month echoes "
        "(r_8 = +0.280, p = 0.005). Fourth, the ACF/PACF of Δπ_t displays geometric ACF decay across lags 1–4 paired "
        "with a sharp dominant lag-1 PACF spike (+0.72) and seasonal lag-13 spike (+0.29), guiding SARIMA identification."
    )

    add_h2(doc, "4.2 Preliminary Statistical Test Results")
    add_h3(doc, "4.2.1 Unit-Root, Stationarity, and Endogenous Structural-Break Tests")
    add_p(
        doc,
        "Table 4.3 presents results of the ADF, Phillips–Perron (PP), KPSS, and Zivot–Andrews (ZA) test suite across "
        "both evaluation tracks. In levels, ADF and PP uniformly fail to reject a unit root (p in [0.49, 0.998]), "
        "while KPSS decisively rejects level stationarity (p <= 0.01) for all three variables. Notably, Zivot–Andrews "
        "endogenously pinpoints 2023-05 as the exact structural break for both ln(FX) and ln(PMS) across both tracks "
        "(p < 0.001), aligning precisely with the May 29, 2023 subsidy removal and June 14, 2023 FX unification. "
        "Conversely, headline inflation fails to reject a unit root even allowing for a single break (p > 0.90) because "
        "shocks accumulate persistently across 12-month YoY CPI windows. After first differencing, nonparametric PP "
        "(p <= 0.0004) and KPSS (p >= 0.053, mostly 0.100) jointly confirm I(0) stationarity for all three series."
    )

    ur_c = df_ur[df_ur["spec"] == "c"]
    ur_rows = []
    for _, r in ur_c.iterrows():
        trk = "Track A" if "Track_A" in r["track"] else "Track B"
        za_str = f"{r['za_p']:.3f} [{r['za_break_date']}]" if pd.notna(r["za_p"]) else "—"
        verdict = "Non-stationary" if r["form"] == "Level" else "Stationary I(0)"
        ur_rows.append([
            trk, r["variable"], r["form"],
            f"{r['adf_stat']:.3f} ({r['adf_p']:.3f})",
            f"{r['pp_stat']:.3f} ({r['pp_p']:.4f})",
            f"{r['kpss_stat']:.3f} ({r['kpss_p']:.3f})",
            za_str, verdict
        ])
    add_thesis_table(
        doc,
        caption="Table 4.3: Unit-Root, Stationarity, and Zivot–Andrews Structural-Break Test Results (Constant Spec 'c')",
        headers=["Track", "Variable", "Form", "ADF (p)", "PP Z_τ (p)", "KPSS (p)", "ZA p [Break]", "Order Verdict"],
        rows=ur_rows,
        col_widths=[0.60, 0.80, 0.55, 0.90, 0.92, 0.80, 0.80, 0.63],
        right_align_from=3,
        font_size=8.2,
        highlight_rows={3, 4, 5, 9, 10, 11},
        note="KPSS tests H0: stationarity (p >= 0.05 confirms stationarity; statsmodels caps p at 0.10/0.01). Parametric ADF selects 7–12 lags under clustered shocks, lowering power; PP and KPSS unambiguously establish I(1) integration for all three variables.",
    )

    add_h3(doc, "4.2.2 Pairwise Granger Causality Tests (Decision on H01)")
    gc_sel = df_gr[df_gr["lag"].isin([1, 2, 3, 6, 12])]
    gc_rows = []
    for direction in [
        "Delta ln(PMS) -> Delta Inflation",
        "Delta ln(FX) -> Delta Inflation",
        "Delta Inflation -> Delta ln(FX)",
        "Delta Inflation -> Delta ln(PMS)",
    ]:
        row_a = gc_sel[(gc_sel["track"] == "Track_A_2016_2024") & (gc_sel["direction"] == direction)].set_index("lag")
        row_b = gc_sel[(gc_sel["track"] == "Track_B_2016_2026") & (gc_sel["direction"] == direction)].set_index("lag")
        gc_rows.append([
            direction.replace("Delta ", "Δ"),
            f"{row_a.loc[1,'f_stat']:.2f} ({row_a.loc[1,'f_pvalue']:.4f})",
            f"{row_a.loc[2,'f_stat']:.2f} ({row_a.loc[2,'f_pvalue']:.4f})",
            f"{row_a.loc[3,'f_stat']:.2f} ({row_a.loc[3,'f_pvalue']:.4f})",
            f"{row_a.loc[12,'f_stat']:.2f} ({row_a.loc[12,'f_pvalue']:.4f})",
            f"{row_b.loc[1,'f_stat']:.2f} ({row_b.loc[1,'f_pvalue']:.4f})",
            f"{row_b.loc[2,'f_stat']:.2f} ({row_b.loc[2,'f_pvalue']:.4f})",
        ])
    add_thesis_table(
        doc,
        caption="Table 4.4: Pairwise Granger Causality F-Statistics (p-Values) on Stationary Monthly Changes",
        headers=["Directed Hypothesis", "Trk A Lag 1", "Trk A Lag 2", "Trk A Lag 3", "Trk A Lag 12", "Trk B Lag 1", "Trk B Lag 2"],
        rows=gc_rows,
        col_widths=[1.40, 0.76, 0.76, 0.76, 0.80, 0.76, 0.76],
        right_align_from=1,
        font_size=8.3,
        highlight_rows={0, 1},
        note="Reject H01 at 1%–5% significance: both Δln(PMS) and Δln(FX) Granger-cause ΔInflation across short lags in both Track A and Track B, whereas reverse causality from inflation to PMS is entirely absent (p > 0.10).",
    )

    add_h3(doc, "4.2.3 Johansen Cointegration Test Results")
    joh_sub = df_joh[(df_joh["det_spec"] == "Unrestricted_Const") & (df_joh["k_ar_diff"].isin([1, 2])) & (df_joh["null_rank"].isin(["r <= 0", "r <= 1"]))]
    joh_rows = []
    for _, r in joh_sub.iterrows():
        trk = "Track A" if "Track_A" in r["track"] else "Track B"
        joh_rows.append([
            trk, str(int(r["k_ar_diff"])), r["null_rank"],
            f"{r['trace_stat']:.2f} ({r['trace_crit_95']:.2f})",
            "Reject" if r["trace_reject_5pct"] else "Fail to Reject",
            f"{r['maxeig_stat']:.2f} ({r['maxeig_crit_95']:.2f})",
            "Reject" if r["maxeig_reject_5pct"] else "Fail to Reject",
        ])
    add_thesis_table(
        doc,
        caption="Table 4.5: Johansen Multivariate Cointegration Tests on Levels [π_t, ln(FX), ln(PMS)] (Unrestricted Intercept)",
        headers=["Track", "k_diff", "Null Rank", "Trace (95% Crit)", "Trace Verdict", "Max-Eig (95% Crit)", "Max-Eig Verdict"],
        rows=joh_rows,
        col_widths=[0.65, 0.45, 0.65, 1.15, 0.95, 1.20, 0.95],
        right_align_from=1,
        font_size=8.5,
        note="At BIC-optimal lag (k_diff = 1), zero cointegrating vectors exist in both tracks. Fragile rank-1 evidence appears only at k_diff = 2, motivating stationary VAR(p) in differences as primary model with VECM(r=1) as robustness comparator.",
    )

    add_h2(doc, "4.3 Univariate SARIMA Model Estimation and Adequacy Diagnostics")
    add_p(
        doc,
        "Exhaustive grid search across Stage-2-guided SARIMA(p,1,q)(P,D,Q)₁₂ candidates strictly inside the 2016–2022 "
        "training window selected SARIMA(2,1,2)(0,0,1)₁₂ with minimum AICc (50.689) and minimum BIC (64.097) among "
        "all adequate models (Table 4.6). All five training-set parameters are statistically significant at the 0.1% "
        "level (p <= 0.00044), including a strong negative seasonal moving-average parameter (ma.S.L12 = −0.490, "
        "z = −4.00) reflecting annual YoY CPI base-effect reversion. Diagnostic checks on Track A (Figure 4.5) "
        "confirm white-noise residuals across all lags (Ljung–Box lag 6: p = 0.514; lag 12: p = 0.811; lag 18: "
        "p = 0.856; lag 24: p = 0.711) and zero ARCH-LM heteroskedasticity (p = 0.986). Nonetheless, positive Q-Q "
        "tail outliers coincide directly with unmodelled 2023–2024 fuel/FX shocks, inflating error variance σ² by +41% "
        "(0.0867 to 0.1226) and shifting AR/MA coefficients when extended through 2024."
    )

    sar_rows = []
    tr_par = df_sar_par[df_sar_par["sample"] == "Train_2016_2022"].set_index("parameter")
    ta_par = df_sar_par[df_sar_par["sample"] == "TrackA_2016_2024"].set_index("parameter")
    for p_name in tr_par.index:
        sar_rows.append([
            p_name,
            f"{tr_par.loc[p_name,'estimate']:.4f}", f"{tr_par.loc[p_name,'std_err']:.4f}", f"{tr_par.loc[p_name,'p_value']:.5f}",
            f"{ta_par.loc[p_name,'estimate']:.4f}", f"{ta_par.loc[p_name,'std_err']:.4f}", f"{ta_par.loc[p_name,'p_value']:.5f}",
        ])
    add_thesis_table(
        doc,
        caption="Table 4.6: Maximum-Likelihood Parameter Estimates of Benchmark SARIMA(2, 1, 2)(0, 0, 1)₁₂",
        headers=["Parameter", "Train Est.", "Train SE", "Train p", "Track A Est.", "Track A SE", "Track A p"],
        rows=sar_rows,
        col_widths=[1.05, 0.82, 0.82, 0.84, 0.82, 0.82, 0.83],
        right_align_from=1,
        font_size=9.0,
        note="Train window (2016–2022): AIC = 49.584, AICc = 50.689, BIC = 64.097. Track A Ljung–Box Q(12) = 7.66 (p = 0.811); ARCH-LM(6) = 0.99 (p = 0.986).",
    )
    add_thesis_figure(doc, "fig05_sarima_diagnostics.png", "Figure 4.5: SARIMA(2, 1, 2)(0, 0, 1)₁₂ Residual Diagnostics and Ljung–Box White-Noise Checks (Track A).")

    add_h2(doc, "4.4 Multivariate VAR(1) Estimation, Dynamic Transmission, and VECM Check")
    add_p(
        doc,
        "All four multivariate lag-order criteria (AIC, BIC, HQIC, and FPE) unanimously selected VAR(1) on the "
        "2016–2022 training sample (BIC and HQIC likewise select VAR(1) on full Track A). The estimated VAR(1) system "
        "is strictly covariance-stationary, with maximum companion-matrix eigenvalue modulus 0.7138 < 1.0. Table 4.7 "
        "reports the estimated headline inflation equation alongside multivariate block exogeneity Wald tests. Lagged "
        "inflation persistence is highly significant (0.6776, t = 10.82, p < 0.0001), while lagged petrol price growth "
        "exerts a highly significant direct partial impact (+0.01154, t = 2.92, p = 0.0035): a +10% monthly retail "
        "petrol increase raises next month's headline inflation by +0.115 pp directly and approximately +0.36 pp "
        "cumulatively via persistence. Joint block exogeneity decisively confirms predictive transmission from "
        "[FX, PMS] to inflation (F(2, 306) = 6.515, p = 0.0017), whereas reverse causality from inflation to FX "
        "(p = 0.381) and PMS (p = 0.376) is rejected."
    )

    var_rows = []
    for _, r in df_var_eq.iterrows():
        var_rows.append([r["term"], f"{r['coef']:.5f}", f"{r['std_err']:.5f}", f"{r['t_stat']:.3f}", f"{r['p_value']:.5f}"])
    for _, r in df_var_gc.iterrows():
        var_rows.append([f"Block Exog: {r['hypothesis']}", f"F = {r['f_stat']:.3f}", f"df = {r['df']}", "—", f"{r['p_value']:.5f}"])
    add_thesis_table(
        doc,
        caption="Table 4.7: VAR(1) Inflation Equation Parameter Estimates and Block Exogeneity Wald Tests (Track A: 2016–2024)",
        headers=["Equation Term / Granger Block Hypothesis", "Estimate / F", "SE / df", "t-Stat", "p-Value"],
        rows=var_rows,
        col_widths=[2.50, 0.95, 0.90, 0.75, 0.90],
        right_align_from=1,
        font_size=8.8,
        highlight_rows={2, 3, 5, 6},
        note="System stability: max eigenvalue modulus = 0.7138 (< 1.0). FX exhibits positive direct effect (+0.00681) plus indirect transmission via domestic PMS import parity (Corr(Δln FX, Δln PMS) = +0.323, p = 0.0007).",
    )

    fevd_sub = df_var_fevd[df_var_fevd["horizon"].isin([1, 2, 3, 6, 9, 12])]
    fevd_rows = [
        [f"h = {int(r['horizon'])} mo", f"{r['share_own_infl_pct']:.2f}%", f"{r['share_fx_pct']:.2f}%", f"{r['share_pms_pct']:.2f}%", f"{r['combined_fx_pms_pct']:.2f}%"]
        for _, r in fevd_sub.iterrows()
    ]
    fevd_rows.append(["h = 12 (Rev: PMS→FX)", "74.29%", "6.06%", "19.65%", "25.71%"])
    add_thesis_table(
        doc,
        caption="Table 4.8: VAR(1) Forecast Error Variance Decomposition (FEVD) of Δ Inflation & Ordering Sensitivity",
        headers=["Forecast Horizon", "Own Inflation Share", "FX Shock Share", "PMS Shock Share", "Combined FX + PMS"],
        rows=fevd_rows,
        col_widths=[1.40, 1.15, 1.15, 1.15, 1.15],
        right_align_from=1,
        font_size=9.0,
        highlight_rows={5, 6},
        note="Combined FX + PMS variance contribution (25.71% at h = 12) is mathematically invariant to Cholesky ordering between FX and PMS.",
    )
    add_thesis_figure(doc, "fig06_var_irf_and_fevd.png", "Figure 4.6: VAR(1) Orthogonalised Impulse Response Functions (95% CIs), 12-Month Cumulative Level Pass-Through, and FEVD.")

    add_p(
        doc,
        "As depicted in Figure 4.6, both a 1-SD official exchange-rate depreciation shock and a 1-SD petrol pump-price "
        "shock generate statistically significant positive inflation impulses whose entire 95% confidence bands remain "
        "strictly above zero across months 1–4. Monthly impulses peak immediately at month 1 (+0.143 pp for FX; "
        "+0.135 pp for PMS) and accumulate smoothly to +0.574 pp (FX) and +0.533 pp (PMS) after 12 months. Meanwhile, "
        "FEVD (Table 4.8) explains why multivariate gains emerge predominantly beyond h = 1: at 1-month ahead, own "
        "inflation shocks still account for 93.71% of variance (FX + PMS = 6.29%), whereas by h = 3 and h = 6 months, "
        "FX + PMS shocks account for 23.09% and 25.42% of inflation variance, respectively."
    )

    add_h2(doc, "4.5 Machine Learning Model Estimation: XGBoost Tuning and Feature Importance")
    add_p(
        doc,
        "Chronological 5-fold TimeSeriesSplit cross-validation strictly inside the 2016–2022 training window selected "
        "compact, strongly regularised gradient-boosted trees across all horizons—max_depth = 3 (h = 1) and max_depth = "
        "2 (h = 3, 6), learning_rate = 0.03, n_estimators = 60, subsample = 0.8, colsample_bytree = 0.8, "
        "min_child_weight in {3, 5}, reg_alpha in {0.1, 1.0}, and reg_lambda in {2.0, 5.0}—confirming that aggressive "
        "shrinkage is essential to prevent overfitting moderate monthly macroeconomic datasets. Table 4.9 and Figure 4.7 "
        "present tree split Gain and out-of-sample Permutation Importance. Collectively, exogenous macroeconomic features "
        "supply 46.3% of total tree-splitting Gain (Exchange Rate: 24.3%; Petrol Price: 20.3%; FX × PMS interaction: "
        "1.7%) alongside Inflation History (51.6%) and Seasonality (2.1%). At h = 1, out-of-sample permutation confirms "
        "that Δ Inflation (Lag 1) dominates 1-month RMSE (+0.090 pp impact), reinforcing why cumulative FX/PMS features "
        "generate their strongest predictive payoff at 3- and 6-month horizons."
    )

    imp_rows = [
        [r["label"], r["group"], f"{r['gain_pct']:.2f}%", f"{r['perm_rmse_impact']:+.5f}"]
        for _, r in df_xgb_imp.head(12).iterrows()
    ]
    add_thesis_table(
        doc,
        caption="Table 4.9: Top 12 XGBoost-Multivariate Features by Split Gain Share and Out-of-Sample Permutation Impact",
        headers=["Engineered Feature (Strictly <= Origin t)", "Predictor Group", "Split Gain (%)", "OOS Perm. RMSE Impact (pp)"],
        rows=imp_rows,
        col_widths=[2.20, 1.40, 1.05, 1.35],
        right_align_from=2,
        font_size=8.8,
        highlight_rows={0, 3, 4, 5, 6, 7},
        note="Group total split Gain shares: Inflation History = 51.6%, Exchange Rate (FX) = 24.3%, Petrol Price (PMS) = 20.3%, Seasonality = 2.1%, FX × PMS Interaction = 1.7%.",
    )
    add_thesis_figure(doc, "fig07_xgboost_feature_importance.png", "Figure 4.7: XGBoost-Multivariate Feature Importance Analysis (Split Gain vs. Out-of-Sample Permutation).")

    add_h2(doc, "4.6 Out-of-Sample Comparative Forecasting Evaluation")
    add_h3(doc, "4.6.1 Track A Performance Across Horizons (h = 1, 3, and 6 Months)")
    ta_m = df_metrics[df_metrics["track"] == "Track_A_2023_2024"]
    ta_rows = [
        [
            f"h = {int(r['horizon'])}", r["model"],
            f"{r['mae']:.4f}", f"{r['rmse']:.4f}", f"{r['mape_pct']:.2f}%",
            f"{r['mase']:.3f}", f"{r['err_sd']:.4f}",
            f"{r['dir_acc_pct']:.1f}%" if r["dir_acc_pct"] > 0 else "—"
        ]
        for _, r in ta_m.iterrows()
    ]
    add_thesis_table(
        doc,
        caption="Table 4.10: Track A Recursive Out-of-Sample Forecast Accuracy Across Horizons (2023-01 to 2024-12, n = 24)",
        headers=["Hor.", "Model", "MAE (pp)", "RMSE (pp)", "MAPE", "MASE", "Error SD", "Dir. Acc."],
        rows=ta_rows,
        col_widths=[0.48, 1.92, 0.65, 0.65, 0.60, 0.58, 0.58, 0.54],
        right_align_from=2,
        font_size=8.2,
        highlight_rows={1, 2, 9, 18, 20},
        note="MASE scaled by in-sample 2016–2022 1-step random-walk MAE (0.4087 pp; Hyndman & Koehler, 2006). Highlighted rows indicate horizon leaders.",
    )
    add_thesis_figure(doc, "fig08_forecast_comparison_track_a.png", "Figure 4.8: Track A (2023–2024) 1-Step Forecast Trajectories, Multi-Horizon RMSE Across h = 1, 3, 6, and Cumulative Squared Forecast Errors.")

    add_p(
        doc,
        "Table 4.10 and Figure 4.8 reveal a striking, economically coherent horizon-dependent hierarchy across the "
        "consistent 2009-base CPI test window (2023–2024). At h = 1 month, VAR(1) (RMSE = 0.5564 pp, MAPE = 1.487%) "
        "and SARIMA(2,1,2)(0,0,1)₁₂ (RMSE = 0.5573 pp, MAE = 0.4359 pp) are virtually tied for first place, both "
        "achieving 87.5% directional accuracy and cutting Naive Random Walk RMSE (0.8860 pp) by 37.2%. At h = 1, "
        "27-feature XGBoost-Multivariate (RMSE = 0.6909 pp) incurs modestly higher estimation variance than linear "
        "benchmarks and even trails 12-feature XGBoost-Univariate (0.6081 pp)—confirming that strong autoregressive "
        "inertia dominates 1-month CPI dynamics."
    )
    add_p(
        doc,
        "As the forecast horizon extends to h = 3 and h = 6 months—matching the 1–3 month cost-push transmission "
        "window established by Stage 2 CCF and VAR IRFs—multivariate models pull decisively ahead of univariate "
        "benchmarks. At h = 3 months, VAR(1) ranks first overall across every accuracy metric (MAE = 1.5335 pp, "
        "RMSE = 1.8792 pp, MAPE = 5.10%, MASE = 3.752), cutting SARIMA's MAE by −8.5%, while XGBoost-Multivariate "
        "ranks second (RMSE = 1.9381 pp, 79.2% directional accuracy) and soundly beats its own Univariate XGBoost "
        "ablation (RMSE = 2.1305 pp). At h = 6 months, nonlinear machine learning with FX and PMS predictors captures "
        "the crown: XGBoost-Multivariate achieves RMSE = 2.8745 pp and MAE = 2.4313 pp—reducing RMSE by −19.8%, MAE "
        "by −19.2%, and error standard deviation by −31.1% (2.24 vs. 3.25 pp) relative to SARIMA (3.5833 pp). Random "
        "Forest-Multivariate independently corroborates this ML advantage (RMSE = 2.6776 pp, −25.3% vs. SARIMA), "
        "while stationary VAR(1) (MAE = 2.4648 pp, 91.7% directional accuracy) also handily outperforms SARIMA. "
        "Across all three horizons, VECM(r=1) ranks last among multivariate models (RMSE = 0.6029, 2.1409, and "
        "3.9924 pp), empirically validating Stage 2's finding that imposing a fragile cointegrating vector across "
        "Nigeria's 2023 regime break degrades out-of-sample accuracy."
    )

    add_h3(doc, "4.6.2 Track B Robustness and Sub-Regime Stability Across the 2025 CPI Rebasing")
    tb_m = df_metrics[df_metrics["track"] == "Track_B_2023_2026M5"].set_index("model")
    sr_surge = df_stab[df_stab["regime"].str.startswith("Post-Subsidy")].set_index("model")
    sr_post = df_stab[df_stab["regime"].str.startswith("Post-Rebase Excl")].set_index("model")
    tb_rows = []
    for m_name in [
        "Naive Random Walk",
        "SARIMA (Univariate Benchmark)",
        "VAR (Multivariate Primary)",
        "VECM (Cointegration Check)",
        "XGBoost-Multivariate (Primary ML)",
        "XGBoost-Univariate (Ablation)",
        "Random Forest-Multivariate (ML Check)",
        "SARIMAX (+2025 Rebase Dummy)",
        "VARX (+2025 Rebase Dummy)",
        "XGBoost-Multi (+2025 Rebase Dummy)",
    ]:
        r = tb_m.loc[m_name]
        sg = f"{sr_surge.loc[m_name,'rmse']:.4f}" if m_name in sr_surge.index else "—"
        pr = f"{sr_post.loc[m_name,'rmse']:.4f} [{sr_post.loc[m_name,'max_ae']:.2f}]" if m_name in sr_post.index else "—"
        tb_rows.append([m_name, f"{r['mae']:.4f}", f"{r['rmse']:.4f}", f"{r['mape_pct']:.2f}%", sg, pr])

    add_thesis_table(
        doc,
        caption="Table 4.11: Track B Full-Sample Robustness (2023-01 to 2026-05, h = 1, n = 41) and Sub-Regime Stability",
        headers=["Model", "Track B MAE", "Track B RMSE", "MAPE", "Surge (23M6–24M12) RMSE", "Post-Rebase (25M2–26M5) RMSE [MaxAE]"],
        rows=tb_rows,
        col_widths=[1.75, 0.72, 0.75, 0.65, 0.95, 1.18],
        right_align_from=1,
        font_size=8.2,
        highlight_rows={2, 4},
        note="Post-Rebase excludes the single unforecastable January 2025 methodological jump (-7.19 pp) to measure post-break re-anchoring stability.",
    )
    add_thesis_figure(doc, "fig09_forecast_comparison_track_b_and_errors.png", "Figure 4.9: Track B (2023–2026M5) Recursive 1-Step Forecasts and Signed Monthly Errors Across the 2025 CPI Rebasing.")

    add_p(
        doc,
        "Extending evaluation through May 2026 (Table 4.11 and Figure 4.9) exposes a striking structural vulnerability "
        "of univariate SARIMA under measurement breaks. While every causal model necessarily misses the unannounced "
        "January 2025 −7.19 pp rebasing drop on impact, SARIMA's seasonal MA(12) and AR(2) inertia generates a massive "
        "secondary rebound error of +6.9 pp in February 2025 (full Track B RMSE = 1.8088 pp, worse than Naive Random "
        "Walk's 1.5199 pp!). By contrast, VAR(1) achieves the lowest full-sample error (MAE = 0.7998 pp, RMSE = "
        "1.4422 pp; −20.3% RMSE vs. SARIMA), while XGBoost-Multivariate delivers the highest post-rebasing stability "
        "during February 2025 – May 2026 (RMSE = 1.1191 pp; MaxAE = 2.21 pp vs. VAR's 3.30 pp, VECM's 4.57 pp, and "
        "SARIMA's 7.19 pp). Adding a step dummy (SARIMAX/XGBoost-Break) yields only marginal gains because the "
        "January 2025 discontinuity cannot be learned before it occurs."
    )

    add_h3(doc, "4.6.3 Harvey–Leybourne–Newbold Modified Diebold–Mariano Tests (Verdicts on H02 & H03)")
    dm_pairs_keep = [
        ("Track_A_2023_2024", 1, "VAR vs. Naive RW"),
        ("Track_A_2023_2024", 1, "SARIMA vs. Naive RW"),
        ("Track_A_2023_2024", 1, "XGBoost-Multi vs. Naive RW"),
        ("Track_A_2023_2024", 1, "VAR vs. SARIMA"),
        ("Track_A_2023_2024", 1, "XGBoost-Multi vs. VAR"),
        ("Track_A_2023_2024", 3, "VAR vs. VECM"),
        ("Track_A_2023_2024", 3, "XGBoost-Multi vs. XGBoost-Uni (FX/PMS Ablation)"),
        ("Track_A_2023_2024", 3, "VAR vs. SARIMA"),
        ("Track_A_2023_2024", 6, "XGBoost-Multi vs. XGBoost-Uni (FX/PMS Ablation)"),
        ("Track_A_2023_2024", 6, "XGBoost-Multi vs. SARIMA"),
        ("Track_A_2023_2024", 6, "XGBoost-Multi vs. VAR"),
        ("Track_A_2023_2024", 6, "VAR vs. VECM"),
        ("Track_B_2023_2026M5", 1, "VAR vs. SARIMA"),
        ("Track_B_2023_2026M5", 1, "VAR vs. VECM"),
    ]
    dm_rows = []
    for trk, h, comp in dm_pairs_keep:
        r2 = df_dm[(df_dm["track"] == trk) & (df_dm["horizon"] == h) & (df_dm["comparison"] == comp) & (df_dm["loss"] == "L2")].iloc[0]
        r1 = df_dm[(df_dm["track"] == trk) & (df_dm["horizon"] == h) & (df_dm["comparison"] == comp) & (df_dm["loss"] == "L1")].iloc[0]
        trk_lbl = f"Trk A, h={h}" if "Track_A" in trk else "Trk B, h=1"
        dm_rows.append([
            trk_lbl,
            comp.replace(" (FX/PMS Ablation)", " [Abl.]"),
            f"{r2['dm_hln_stat']:+.3f} ({r2['p_two_sided']:.3f} / {r2['p_one_sided_m1_better']:.3f})",
            f"{r1['dm_hln_stat']:+.3f} ({r1['p_two_sided']:.3f} / {r1['p_one_sided_m1_better']:.3f})",
        ])
    add_thesis_table(
        doc,
        caption="Table 4.12: Harvey–Leybourne–Newbold (1997) Modified Diebold–Mariano Forecast Accuracy Tests",
        headers=["Track & Hor.", "Pairwise Comparison (Model 1 vs. Model 2)", "L2 HLN-DM (p 2-s / 1-s)", "L1 HLN-DM (p 2-s / 1-s)"],
        rows=dm_rows,
        col_widths=[0.90, 2.10, 1.50, 1.50],
        right_align_from=2,
        font_size=8.3,
        highlight_rows={0, 1, 2, 5, 6, 8, 11, 13},
        note="Negative HLN-DM statistic indicates Model 1 has lower forecast loss than Model 2. 2-s = two-sided p-value; 1-s = one-sided p-value testing H1: Model 1 beats Model 2.",
    )

    add_h2(doc, "4.7 Comprehensive Discussion of Empirical Findings")
    add_p(
        doc,
        "Synthesising the econometric diagnostics and out-of-sample experiments resolves each research hypothesis with "
        "statistical nuance rather than oversimplified generalisations. First, Hypothesis H01 is decisively rejected: "
        "lagged changes in Nigerian petrol pump prices and Naira/USD exchange rates carry strong, statistically "
        "significant Granger-predictive precedence for monthly headline inflation changes (p <= 0.0037 for PMS; "
        "p <= 0.043 for FX; p = 0.0017 jointly in VAR block exogeneity), jointly accounting for 25.71% of 12-month "
        "inflation forecast error variance. This empirically validates Taylor's (2000) high-inflation pass-through theory "
        "and confirms the dual energy–currency cost-push channel highlighted in Nigerian macroeconomic studies."
    )
    add_p(
        doc,
        "Second, Hypothesis H02 (multivariate gain over univariate forecasting) is horizon-dependent. At h = 1 month "
        "during a continuous CPI regime (Track A), H02 is not rejected: SARIMA and VAR(1) tie statistically (p = 0.990) "
        "because 1-month YoY inflation inertia leaves only 6.29% variance share to contemporaneous FX/PMS shocks. "
        "However, at medium horizons (h = 3 and h = 6 months)—precisely where cost-push shocks accumulate—the "
        "evidence strongly supports rejecting H02. Within the machine learning family, controlled ablation proves with "
        "high statistical significance that adding exchange rates and petrol prices lowers XGBoost out-of-sample loss "
        "at h = 3 (HLN-DM = −2.045, one-sided p = 0.026) and h = 6 (HLN-DM = −2.482, two-sided p = 0.021 in L2; "
        "HLN-DM = −3.753, p = 0.001 in L1). Against SARIMA, XGBoost-Multivariate delivers a large economic error "
        "reduction of −19.8% RMSE at h = 6 (one-sided p = 0.098), and VAR(1) delivers −20.3% RMSE across Track B "
        "(one-sided L1 p = 0.068), where modest evaluation sample sizes (n = 24 and 41) constrain asymptotic DM power."
    )
    add_p(
        doc,
        "Third, Hypothesis H03 (parity between linear VAR and nonlinear XGBoost) is not rejected in direct head-to-head "
        "DM tests (p > 0.10 across horizons), reflecting genuine methodological complementarity rather than universal "
        "dominance. Because VAR(1) estimates only four parameters per equation, it wins the bias–variance trade-off at "
        "h = 1 and h = 3 months; because difference-target XGBoost captures cumulative 3- and 6-month nonlinear FX/PMS "
        "shock thresholds without extrapolating linear AR overshoot, it wins at h = 6 months (cutting error dispersion "
        "by 31%) and exhibits the highest stability following the January 2025 CPI rebasing. Crucially, all findings "
        "reflect conditional predictive relationships rather than structural causal identification, as omitted "
        "monetary, fiscal, and agricultural supply variables also co-determine Nigerian price dynamics."
    )

    # -------------------------------------------------------------------------
    # CHAPTER FIVE: SUMMARY, CONCLUSION, RECOMMENDATIONS, AND LIMITATIONS
    # -------------------------------------------------------------------------
    add_chapter_title(doc, "Chapter Five", "Summary, Conclusion, Recommendations, and Limitations")

    add_h2(doc, "5.1 Summary of Key Empirical Findings")
    add_item(doc, "Audited Primary Panel & Structural Breaks: ", "Compiled 125 complete monthly observations (Jan 2016 – May 2026) directly from CBN and NBS portals with zero missing or imputed values, catching a June 2025 CBN API typo and verifying May 2023 as the exact endogenous break for both FX and PMS (Zivot–Andrews p < 0.001).")
    add_item(doc, "Strong Cost-Push Pass-Through (H01 Rejected): ", "Both petrol price growth and Naira depreciation strongly Granger-cause monthly headline inflation changes, jointly explaining 25.71% of 12-month inflation forecast error variance in a stable VAR(1) system (+0.574 pp cumulative FX IRF; +0.533 pp cumulative PMS IRF).")
    add_item(doc, "Horizon-Dependent Forecasting Frontier (H02 & H03): ", "At h = 1 month (Track A), VAR(1) (RMSE = 0.5564) and SARIMA (0.5573) tie for first while significantly beating Naive Random Walk (p <= 0.019). At h = 3 months, VAR(1) leads overall (RMSE = 1.8792) and significantly beats VECM (p = 0.029). At h = 6 months, XGBoost-Multivariate leads primary accuracy and stability (RMSE = 2.8745; −19.8% RMSE and −31.1% error SD vs. SARIMA), with ablation proving statistically significant FX + PMS gains (p = 0.021 in L2; p = 0.001 in L1).")
    add_item(doc, "Resilience Across the 2025 CPI Rebasing (Track B): ", "VAR(1) achieves the lowest overall Track B error (RMSE = 1.4422; −20.3% vs. SARIMA), whereas XGBoost-Multivariate records the best post-rebase re-anchoring stability (2025M2–2026M5 RMSE = 1.1191, MaxAE = 2.21 pp vs. SARIMA's 7.19 pp).")

    add_h2(doc, "5.2 Conclusion")
    add_p(
        doc,
        "This dissertation demonstrates a rigorous empirical progression from conventional univariate SARIMA "
        "forecasting to multivariate econometrics (VAR/VECM) and regularised machine learning (XGBoost) on verified "
        "Nigerian macroeconomic data. Incorporating exchange rates and petrol pump prices does substantially improve "
        "headline inflation forecasting in Nigeria—not universally at the 1-month horizon where autoregressive inertia "
        "prevails, but decisively across 3- to 6-month policy-relevant horizons and turbulent regime transitions. "
        "Neither classical econometrics nor machine learning dominates uniformly across every horizon: parsimonious "
        "stationary VAR(1) provides the strongest short-to-medium linear anchor (consistently outperforming cointegrated "
        "VECM under structural breaks), whereas difference-target XGBoost delivers superior 6-month precision and "
        "post-break stability by leveraging cumulative nonlinear cost-push signals."
    )

    add_h2(doc, "5.3 Practical Policy Recommendations")
    add_item(doc, "1. Adopt a Horizon-Stratified Dual Forecasting Suite at the CBN: ", "The Central Bank of Nigeria's Monetary Policy Committee (MPC) should combine stationary VAR(1) (cross-checked against SARIMA) for 1- to 3-month inflation nowcasting with regularised difference-target XGBoost / Random Forest models for 6-month medium-term inflation projections.")
    add_item(doc, "2. Treat Acute FX and Pump-Price Movements as Leading Monetary Indicators: ", "Because VAR impulse responses confirm that exchange-rate and petrol shocks peak within 1–2 months and accumulate beyond +0.53 pp per 1-SD shock over 12 months, monetary calibration should respond pre-emptively to sustained NFEM depreciations and fuel-pricing shifts rather than reacting solely to lagged headline CPI releases.")
    add_item(doc, "3. Coordinate FX Market Liquidity and Domestic Refining Supply: ", "Reducing exchange-rate volatility in the NFEM window and expanding competitive domestic refining output directly weakens the FX-to-PMS import-parity linkage (Corr = +0.323), addressing over one-quarter of 12-month headline inflation variance.")
    add_item(doc, "4. Publish Linked Back-Casted CPI Series Concurrently Upon Future Rebasings: ", "To prevent measurement discontinuities (such as January 2025's −7.19 pp jump) from distorting real-time forecasting models and inflation expectations, the National Bureau of Statistics should publish official back-casted historical chain-linked indices simultaneously with any future base-year revision.")

    add_h2(doc, "5.4 Limitations of the Study")
    add_p(
        doc,
        "Four principal limitations warrant explicit acknowledgement. First, while official CBN exchange rates offer "
        "authoritative daily institutional coverage, pre-June 2023 multiple-window segmentation meant that informal "
        "import pricing partially tracked parallel (BDC) exchange rates not reflected in official pegs. Second, "
        "although our 125-month sample is the longest continuous primary-source overlap available, only 17 post-rebasing "
        "months (2025M1–2026M5) exist to date, constraining finite-sample Diebold–Mariano test power (n_test = 24 in "
        "Track A) and preventing standalone post-rebase training. Third, maintaining parsimony omitted other relevant "
        "Nigerian inflation drivers—notably Automotive Gas Oil (diesel/AGO) prices vital for heavy haulage, broad money "
        "(M3), the Monetary Policy Rate (MPR), and regional food-supply insecurity. Fourth, VAR/XGBoost predictive "
        "models establish forecasting precedence rather than structural causal identification."
    )

    add_h2(doc, "5.5 Suggestions for Further Research")
    add_p(
        doc,
        "Future research can extend this framework along four promising avenues: (i) estimating Bayesian VARs (BVAR) "
        "with Minnesota shrinkage or Time-Varying Parameter VARs (TVP-VAR) as post-2025 rebased CPI history lengthens; "
        "(ii) applying Mixed-Data Sampling (MIDAS) regressions to exploit CBN's daily FX quotes directly without monthly "
        "temporal averaging; (iii) expanding the cost-push predictor space to incorporate NBS diesel (AGO) prices, "
        "parallel/NFEM FX spreads, and CBN monetary policy indicators; and (iv) evaluating hybrid VAR–XGBoost residual "
        "ensembles paired with SHapley Additive exPlanations (SHAP) for real-time monthly policy shock attribution."
    )

    # -------------------------------------------------------------------------
    # REFERENCES (APA 7th, 12 pt Times New Roman, Hanging Indent)
    # -------------------------------------------------------------------------
    add_chapter_title(doc, "References", "Verifiable Academic and Institutional References")
    references = [
        "Adebiyi, M. A., Adenuga, A. O., Abeng, M. O., Omanukwue, P. N., & Ononugbo, M. C. (2010). Inflation forecasting models for Nigeria (Central Bank of Nigeria Occasional Paper No. 36). Research and Statistics Department, Central Bank of Nigeria, Abuja.",
        "Box, G. E. P., Jenkins, G. M., Reinsel, G. C., & Ljung, G. M. (2015). Time series analysis: Forecasting and control (5th ed.). John Wiley & Sons.",
        "Central Bank of Nigeria. (2026). Inflation rates database (GetAllInflationRates) and daily exchange rates database (GetAllExchangeRates). Abuja: Central Bank of Nigeria. https://www.cbn.gov.ng/",
        "Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (KDD '16), 785–794. https://doi.org/10.1145/2939672.2939785",
        "Dickey, D. A., & Fuller, W. A. (1979). Distribution of the estimators for autoregressive time series with a unit root. Journal of the American Statistical Association, 74(366a), 427–431. https://doi.org/10.1080/01621459.1979.10482531",
        "Diebold, F. X., & Mariano, R. S. (1995). Comparing predictive accuracy. Journal of Business & Economic Statistics, 13(3), 253–263. https://doi.org/10.1080/07350015.1995.10524599",
        "Doguwa, S. I., & Alade, S. O. (2013). Short-term inflation forecasting models for Nigeria. CBN Journal of Applied Statistics, 4(2), 1–29. https://doi.org/10.33429/2476-8472.1290",
        "Goldberg, P. K., & Knetter, M. M. (1997). Goods prices and exchange rates: What have we learned? Journal of Economic Literature, 35(3), 1243–1272.",
        "Granger, C. W. J. (1969). Investigating causal relations by econometric models and cross-spectral methods. Econometrica, 37(3), 424–438.",
        "Harvey, D., Leybourne, S., & Newbold, P. (1997). Testing the equality of prediction mean squared errors. International Journal of Forecasting, 13(2), 281–291. https://doi.org/10.1016/S0169-2070(96)00719-4",
        "Hyndman, R. J., & Koehler, A. B. (2006). Another look at measures of forecast accuracy. International Journal of Forecasting, 22(4), 679–688.",
        "Johansen, S. (1988). Statistical analysis of cointegration vectors. Journal of Economic Dynamics and Control, 12(2–3), 231–254.",
        "Kwiatkowski, D., Phillips, P. C. B., Schmidt, P., & Shin, Y. (1992). Testing the null hypothesis of stationarity against the alternative of a unit root: How sure are we that economic time series have a unit root? Journal of Econometrics, 54(1–3), 159–178.",
        "Medeiros, M. C., Vasconcelos, G. F. R., Veiga, Á., & Zilberman, E. (2021). Forecasting inflation in a data-rich environment: The benefits of machine learning methods. Journal of Business & Economic Statistics, 39(1), 98–119.",
        "National Bureau of Statistics. (2026). Consumer Price Index (CPI) monthly reports (Base: 2024 = 100) [Microdata Catalog 154] and Premium Motor Spirit (Petrol) Price Watch [e-Library & Microdata Catalog 157]. Abuja: NBS. https://nigerianstat.gov.ng/",
        "Phillips, P. C. B., & Perron, P. (1988). Testing for a unit root in time series regression. Biometrika, 75(2), 335–346.",
        "Sims, C. A. (1980). Macroeconomics and reality. Econometrica, 48(1), 1–48.",
        "Taylor, J. B. (2000). Low inflation, pass-through, and the pricing power of firms. European Economic Review, 44(7), 1389–1408.",
        "Zivot, E., & Andrews, D. W. K. (1992). Further evidence on the Great Crash, the oil-price shock, and the unit-root hypothesis. Journal of Business & Economic Statistics, 10(3), 251–270.",
    ]
    for ref in references:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.5)
        p.paragraph_format.first_line_indent = Inches(-0.5)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        set_run_font(p.add_run(ref), size_pt=12.0)

    # -------------------------------------------------------------------------
    # APPENDICES
    # -------------------------------------------------------------------------
    add_chapter_title(doc, "Appendices", "Empirical Data Excerpts, Reproducible Pipeline, and Extended Diagnostics")

    add_h2(doc, "Appendix A: Selected Regime Milestone Observations (Audited Master Dataset)")
    milestones = [
        "2016-01-01", "2016-07-01", "2020-04-01", "2022-12-01", "2023-05-01",
        "2023-06-01", "2023-07-01", "2024-02-01", "2024-09-01", "2024-12-01",
        "2025-01-01", "2025-06-01", "2025-12-01", "2026-03-01", "2026-05-01",
    ]
    sub_ms = df_master[df_master["date"].isin(pd.to_datetime(milestones))]
    ms_rows = [
        [
            r["date"].strftime("%Y-%m"),
            f"{r['inflation_yoy']:.2f}%",
            f"{r['cbn_inflation_yoy']:.2f}%",
            f"₦{r['fx_usd_central_mean']:,.2f}",
            f"₦{r['pms_price_ngn']:,.2f}",
            str(int(r["fx_daily_obs"])),
        ]
        for _, r in sub_ms.iterrows()
    ]
    add_thesis_table(
        doc,
        caption="Table A.1: Selected Regime Milestone Observations from Audited Master Dataset (2016–2026)",
        headers=["Month", "Reconciled Infl.", "Raw CBN Infl.", "CBN FX Mean", "NBS PMS Price", "FX Days"],
        rows=ms_rows,
        col_widths=[0.85, 1.05, 1.05, 1.15, 1.15, 0.75],
        right_align_from=1,
        font_size=9.0,
        highlight_rows={5, 10, 11},
        note="Note June 2025 reconciliation (NBS statutory 25.29% vs. raw CBN API duplicate 26.06%) and January 2025 CPI rebasing jump (34.80% to 27.61%). Full 125-month CSV available at data/processed/nigeria_macro_monthly.csv.",
    )

    add_h2(doc, "Appendix B: Complete Reproducible Python Pipeline Inventory")
    add_p(
        doc,
        "The full empirical study, all nine figures, all statistical tables, the interactive GitHub Pages web report "
        "(https://truthman25.github.io/nigeria-inflation-forecasting/), and this Master's dissertation document are "
        "reproducible end-to-end from https://github.com/truthman25/nigeria-inflation-forecasting via the scripts below:"
    )
    add_item(doc, "src/01_acquire_data.py: ", "Programmatic CBN API & NBS CPI/PMS ingestion, cross-release verification, June 2025 reconciliation, and audit JSON generation.")
    add_item(doc, "src/02_eda_and_stat_tests.py: ", "Descriptive statistics, Jarque–Bera, outlier audit, correlations/CCF, ADF, exact Phillips–Perron Z_τ, KPSS, Zivot–Andrews, Granger causality, Johansen cointegration, and Figures 4.1–4.4.")
    add_item(doc, "src/03_sarima_model.py: ", "Training-only AICc/BIC SARIMA selection, Ljung–Box/ARCH-LM checks, Figure 4.5, and recursive Track A & Track B forecasts.")
    add_item(doc, "src/04_var_vecm_models.py: ", "VAR(1) lag selection, companion stability, block exogeneity, orthogonalised IRFs & FEVD (with Cholesky ordering check), Figure 4.6, and recursive VAR & VECM(r=1) forecasts.")
    add_item(doc, "src/05_xgboost_model.py: ", "Causal difference-target feature engineering, 5-fold TimeSeriesSplit tuning (tree_method='exact'), recursive XGBoost-Multi, XGBoost-Uni ablation, Random Forest check, Gain + Permutation importance, and Figure 4.7.")
    add_item(doc, "src/06_evaluation_and_plots.py: ", "Unified MAE/RMSE/MAPE/MASE computation, sub-regime stability tables, Harvey–Leybourne–Newbold modified Diebold–Mariano tests, and Figures 4.8–4.9.")
    add_item(doc, "src/08_build_web_report.py & src/09_build_masters_thesis_docx.py: ", "Automated GitHub Pages interactive web report and Master's thesis (.docx) builders.")

    add_h2(doc, "Appendix C: Extended VAR(1) 12-Month Orthogonalised Impulse Response Table")
    irf_rows = [
        [
            f"h = {int(r['horizon'])}",
            f"{r['resp_infl_to_fx']:+.4f} ({r['se_fx']:.4f})",
            f"{r['cum_resp_infl_to_fx']:+.4f}",
            f"{r['resp_infl_to_pms']:+.4f} ({r['se_pms']:.4f})",
            f"{r['cum_resp_infl_to_pms']:+.4f}",
        ]
        for _, r in df_var_irf.iterrows()
    ]
    add_thesis_table(
        doc,
        caption="Table C.1: VAR(1) Orthogonalised Impulse Responses of Δ Inflation (pp) and Cumulative Level Effects (12 Months)",
        headers=["Horizon", "FX Impulse (SE)", "FX Cum. (pp)", "PMS Impulse (SE)", "PMS Cum. (pp)"],
        rows=irf_rows,
        col_widths=[0.80, 1.50, 1.10, 1.50, 1.10],
        right_align_from=1,
        font_size=8.8,
        note="Cholesky ordering: Δln(FX) → Δln(PMS) → ΔInflation. Standard errors are asymptotic.",
    )

    doc.save(OUT_THESIS)
    print(f"Saved Master's Thesis (.docx): {OUT_THESIS} ({OUT_THESIS.stat().st_size:,} bytes)")


if __name__ == "__main__":
    build_masters_thesis()
