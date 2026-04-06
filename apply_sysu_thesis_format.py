# -*- coding: utf-8 -*-
"""
Apply SYSU undergraduate thesis format (中山大学本科毕业论文写作与印制规范)
to the main thesis .docx: margins, line spacing, fonts/sizes per style, references/captions.
"""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

BASE = Path(__file__).resolve().parents[2]
THESIS = BASE / "基于扩散模型的人物照片多风格生成研究.docx"
BACKUP = BASE / "基于扩散模型的人物照片多风格生成研究_格式修改前备份.docx"

# Half-line spacing for 12pt @ 1.5×: 12 * 1.5 / 2 = 9 pt
HALF_LINE_PT = Pt(9)

CAPTION_FIG = re.compile(r"^\s*图[\d\.\-\s—–]+")
CAPTION_TBL = re.compile(r"^\s*表[\d\.\-\s—–]+")


def detect_cjk_fonts_prefer_fandol() -> tuple[str, str]:
    """
    Return (song_family, hei_family) for body vs headings.
    If Fandol font files exist (Windows or per-user Fonts), use Fandol Song / Fandol Hei
    (same as SYSU LaTeX template main.fandol); else SimSun / SimHei.
    """
    candidates = [
        Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
        Path.home() / "AppData" / "Local" / "Microsoft" / "Windows" / "Fonts",
    ]
    for fonts_dir in candidates:
        if not fonts_dir.is_dir():
            continue
        fandol = list(fonts_dir.glob("Fandol*.otf")) + list(fonts_dir.glob("Fandol*.ttf"))
        if fandol:
            return "Fandol Song", "Fandol Hei"
    return "SimSun", "SimHei"


def set_run_fonts(
    run,
    east_asia: str,
    ascii_font: str = "Times New Roman",
) -> None:
    run.font.name = ascii_font
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.get_or_add_rFonts()
    r_fonts.set(qn("w:ascii"), ascii_font)
    r_fonts.set(qn("w:hAnsi"), ascii_font)
    r_fonts.set(qn("w:eastAsia"), east_asia)


def format_runs(
    paragraph,
    east_asia: str,
    ascii_font: str = "Times New Roman",
    size_pt: float | None = None,
    bold: bool | None = None,
) -> None:
    for run in paragraph.runs:
        set_run_fonts(run, east_asia, ascii_font)
        if size_pt is not None:
            run.font.size = Pt(size_pt)
        if bold is not None:
            run.bold = bold


def mainly_english(text: str) -> bool:
    t = text.strip()
    if len(t) < 20:
        return False
    non_ws = sum(1 for c in t if not c.isspace())
    if non_ws == 0:
        return False
    letters = sum(1 for c in t if c.isascii() and c.isalpha())
    return letters / non_ws > 0.65


def configure_sections(doc: Document) -> None:
    for sec in doc.sections:
        sec.page_width = Mm(210)
        sec.page_height = Mm(297)
        sec.top_margin = Mm(25)
        sec.bottom_margin = Mm(20)
        sec.left_margin = Mm(30)
        sec.right_margin = Mm(30)


def set_heading_spacing(paragraph_format) -> None:
    paragraph_format.space_before = HALF_LINE_PT
    paragraph_format.space_after = HALF_LINE_PT


def apply(
    doc: Document,
    *,
    font_song: str | None = None,
    font_hei: str | None = None,
) -> None:
    song = font_song or "SimSun"
    hei = font_hei or "SimHei"
    configure_sections(doc)

    # Normal: 宋体/Fandol Song 小四 + TNR for Latin, 1.5×
    try:
        ns = doc.styles["Normal"]
        ns.font.size = Pt(12)
        ns.font.name = "Times New Roman"
        ns._element.rPr.rFonts.set(qn("w:eastAsia"), song)
        ns.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        ns.paragraph_format.first_line_indent = None
    except (KeyError, AttributeError):
        pass

    # Heading 1: 论文题目 黑体二号居中
    try:
        h1 = doc.styles["Heading 1"]
        h1.font.name = "Times New Roman"
        h1._element.rPr.rFonts.set(qn("w:eastAsia"), hei)
        h1.font.size = Pt(22)
        h1.font.bold = True
        h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_heading_spacing(h1.paragraph_format)
    except (KeyError, AttributeError):
        pass

    # Heading 2: 章标题 / 摘要标题 / 目录标题 黑体三号居中
    try:
        h2 = doc.styles["Heading 2"]
        h2.font.name = "Times New Roman"
        h2._element.rPr.rFonts.set(qn("w:eastAsia"), hei)
        h2.font.size = Pt(16)
        h2.font.bold = True
        h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_heading_spacing(h2.paragraph_format)
    except (KeyError, AttributeError):
        pass

    # Heading 3: 节一级标题 黑体四号左对齐
    try:
        h3 = doc.styles["Heading 3"]
        h3.font.name = "Times New Roman"
        h3._element.rPr.rFonts.set(qn("w:eastAsia"), hei)
        h3.font.size = Pt(14)
        h3.font.bold = True
        h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        set_heading_spacing(h3.paragraph_format)
    except (KeyError, AttributeError):
        pass

    for toc_name in ("toc 1", "toc 2", "toc 3"):
        try:
            ts = doc.styles[toc_name]
            ts.font.size = Pt(12)
            ts.font.name = "Times New Roman"
            ts._element.rPr.rFonts.set(qn("w:eastAsia"), song)
            ts.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        except (KeyError, AttributeError):
            pass

    # Header/footer: 宋体五号居中
    for sec in doc.sections:
        if sec.header:
            for p in sec.header.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                format_runs(p, song, size_pt=10.5)
        if sec.footer:
            for p in sec.footer.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                format_runs(p, song, size_pt=10.5)

    # Table cells: treat as 正文
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
                    format_runs(p, song, size_pt=12)

    def _is_refs_heading(t: str) -> bool:
        flat = t.replace(" ", "").replace("\u3000", "")
        return "参考文献" in flat

    in_references = False
    for p in doc.paragraphs:
        name = p.style.name if p.style else "Normal"
        text = (p.text or "").strip()

        if name == "Heading 2" and text:
            in_references = _is_refs_heading(text)

        if name == "Heading 1":
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            set_heading_spacing(p.paragraph_format)
            format_runs(p, hei, size_pt=22, bold=True)
        elif name == "Heading 2":
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            set_heading_spacing(p.paragraph_format)
            format_runs(p, hei, size_pt=16, bold=True)
            if text.replace(" ", "").upper() == "ABSTRACT":
                p.text = "ABSTRACT"
        elif name == "Heading 3":
            p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            set_heading_spacing(p.paragraph_format)
            format_runs(p, hei, size_pt=14, bold=True)
        elif name in ("toc 1", "toc 2", "toc 3"):
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            format_runs(p, song, size_pt=12)
        elif name == "Normal":
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            if in_references and text:
                format_runs(p, song, size_pt=10.5)
            elif text and (CAPTION_FIG.match(text) or CAPTION_TBL.match(text)):
                format_runs(p, song, size_pt=10.5)
            elif mainly_english(text):
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(12)
                    r_pr = run._element.get_or_add_rPr()
                    r_fonts = r_pr.get_or_add_rFonts()
                    r_fonts.set(qn("w:ascii"), "Times New Roman")
                    r_fonts.set(qn("w:hAnsi"), "Times New Roman")
                    r_fonts.set(qn("w:eastAsia"), "Times New Roman")
            else:
                format_runs(p, song, size_pt=12)


def main() -> None:
    if not THESIS.is_file():
        raise SystemExit(f"Missing thesis file: {THESIS}")
    shutil.copy2(THESIS, BACKUP)
    doc = Document(str(THESIS))
    fs, fh = detect_cjk_fonts_prefer_fandol()
    apply(doc, font_song=fs, font_hei=fh)
    doc.save(str(THESIS))
    print(f"Updated: {THESIS}")
    print(f"Backup:  {BACKUP}")
    print(f"CJK fonts: {fs!r} / {fh!r}")


if __name__ == "__main__":
    main()
