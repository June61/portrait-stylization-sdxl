# -*- coding: utf-8 -*-
"""
对《基于扩散模型的人物照片多风格生成研究.docx》做版式整理（不改写任何文字），并导出 PDF。

版式策略（与常见本科/学位论文相近）：
  - 纸张 A4；页边距约 2.54 cm（四边一致，可按需改脚本常量）。
  - 更新文档内「正文 / Normal」「标题 1–3」等样式定义，使后续段落一致。
  - 遍历主文段落：跳过表格内、题注等；对正文类段落仅设置字体/段落格式，不修改 Range.Text。
  - 参考文献类行（以 [ 数字 ] 开头）跳过首行缩进，避免破坏悬挂排版。
  - 全篇更新域后另存 docx，再 ExportAsFixedFormat 生成同名 .pdf。

依赖：Microsoft Word + pywin32（pip install pywin32）

用法（在 portrait_stylization 目录）:
  python format_zhinan_thesis_docx_export_pdf.py
  python format_zhinan_thesis_docx_export_pdf.py --docx "..\\..\\基于扩散模型的人物照片多风格生成研究.docx"
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from datetime import date

THESIS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_DOCX = os.path.join(THESIS_DIR, "基于扩散模型的人物照片多风格生成研究.docx")

# 厘米转磅（Word 内部）
def _cm_to_points(cm: float) -> float:
    return cm * 28.3464567


# WdLineSpacing: https://learn.microsoft.com/en-us/office/vba/api/word.wdlinespacing
WD_LINE_SPACE_MULTIPLE = 5
WD_EXPORT_FORMAT_PDF = 17
WD_EXPORT_CREATE_HEADING_BOOKMARKS = 1
WD_EXPORT_OPTIMIZE_FOR_PRINT = 0
# WdInformation
WD_ACTIVE_END_ADJUSTED_PAGE_NUMBER = 1
WD_WITHIN_TABLE = 12


def _word_app():
    import win32com.client  # type: ignore

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    return word


def _style_name_local(st) -> str:
    try:
        return str(st.NameLocal)
    except Exception:
        return ""


def _is_heading_style(name: str) -> bool:
    n = name.replace(" ", "")
    if name.startswith("标题 ") or name.startswith("Heading"):
        return True
    if n in ("TOC1", "TOC2", "TOC3", "图表目录", "图表题注", "题注"):
        return True
    return False


def _looks_like_reference_line(t: str) -> bool:
    s = (t or "").strip()
    if len(s) < 4:
        return False
    if not s.startswith("["):
        return False
    i = 1
    while i < len(s) and s[i].isdigit():
        i += 1
    return i > 1 and i < len(s) and s[i] == "]"


def _configure_page_setup(doc) -> None:
    ps = doc.PageSetup
    ps.PageWidth = _cm_to_points(21.0)
    ps.PageHeight = _cm_to_points(29.7)
    m = _cm_to_points(2.54)
    ps.TopMargin = m
    ps.BottomMargin = m
    ps.LeftMargin = m
    ps.RightMargin = m
    try:
        ps.HeaderDistance = _cm_to_points(1.5)
        ps.FooterDistance = _cm_to_points(1.75)
    except Exception:
        pass


def _configure_document_styles(doc) -> None:
    styles = doc.Styles
    # 正文 Normal
    try:
        n = styles(-1)  # wdStyleNormal = -1
        n.Font.NameAscii = "Times New Roman"
        n.Font.NameFarEast = "宋体"
        n.Font.Size = 12
        pf = n.ParagraphFormat
        pf.LineSpacingRule = WD_LINE_SPACE_MULTIPLE
        pf.LineSpacing = 18  # 1.5 * 12pt
        pf.FirstLineIndent = 24  # 约 2 字符
        pf.Alignment = 3  # wdAlignParagraphJustify
        pf.SpaceBefore = 0
        pf.SpaceAfter = 0
    except Exception:
        pass
    # 标题 1–3：黑体 + 字号（常见层级）
    specs = [
        (-2, 18),   # wdStyleHeading1
        (-3, 16),   # wdStyleHeading2
        (-4, 14),   # wdStyleHeading3
    ]
    for sid, pt in specs:
        try:
            s = styles(sid)
            s.Font.NameAscii = "Times New Roman"
            s.Font.NameFarEast = "黑体"
            s.Font.Bold = True
            s.Font.Size = pt
            spf = s.ParagraphFormat
            spf.SpaceBefore = 6
            spf.SpaceAfter = 6
            spf.FirstLineIndent = 0
            spf.LineSpacingRule = WD_LINE_SPACE_MULTIPLE
            spf.LineSpacing = 18
        except Exception:
            pass


def _format_paragraph_body(p, skip_first_line_indent: bool) -> None:
    rng = p.Range
    try:
        rng.Font.NameAscii = "Times New Roman"
        rng.Font.NameFarEast = "宋体"
        rng.Font.Size = 12
    except Exception:
        pass
    try:
        pf = p.Format
        pf.Alignment = 3  # justify
        pf.LineSpacingRule = WD_LINE_SPACE_MULTIPLE
        pf.LineSpacing = 18
        pf.SpaceBefore = 0
        pf.SpaceAfter = 0
        if skip_first_line_indent:
            pf.FirstLineIndent = 0
            pf.LeftIndent = 0
            pf.HangingIndent = 0
        else:
            pf.FirstLineIndent = 24
    except Exception:
        pass


def _format_paragraph_heading(p, level: int) -> None:
    rng = p.Range
    sizes = {1: 18, 2: 16, 3: 14}
    pt = sizes.get(level, 14)
    try:
        rng.Font.NameAscii = "Times New Roman"
        rng.Font.NameFarEast = "黑体"
        rng.Font.Bold = True
        rng.Font.Size = pt
    except Exception:
        pass
    try:
        pf = p.Format
        pf.FirstLineIndent = 0
        pf.LineSpacingRule = WD_LINE_SPACE_MULTIPLE
        pf.LineSpacing = 18
        pf.SpaceBefore = 6
        pf.SpaceAfter = 6
    except Exception:
        pass


def _heading_level_from_style(name: str) -> int:
    nl = name.replace(" ", "")
    if nl.startswith("标题1") or nl.startswith("Heading1"):
        return 1
    if nl.startswith("标题2") or nl.startswith("Heading2"):
        return 2
    if nl.startswith("标题3") or nl.startswith("Heading3"):
        return 3
    if name.startswith("标题 "):
        try:
            return int(name.split()[-1])
        except Exception:
            return 2
    if name.startswith("Heading "):
        try:
            return int(name.split()[-1])
        except Exception:
            return 2
    return 0


def apply_paragraph_formats(doc) -> None:
    n = int(doc.Paragraphs.Count)
    for i in range(1, n + 1):
        p = doc.Paragraphs(i)
        try:
            if p.Range.Information(WD_WITHIN_TABLE):
                continue
        except Exception:
            pass
        name = _style_name_local(p.Style)
        if _style_name_local(p.Style) in ("题注", "图表题注", "Caption"):
            continue
        txt = (p.Range.Text or "").replace("\r", "").replace("\x07", "")
        if _is_heading_style(name):
            lvl = _heading_level_from_style(name)
            if lvl:
                _format_paragraph_heading(p, lvl)
            continue
        # 正文：Normal / 正文 / 无样式名但非标题
        body_like = (
            name in ("Normal", "正文", "正文文本", "普通(网站)", "Plain Text")
            or name == ""
            or name.startswith("Normal")
        )
        if not body_like:
            # 列表类可统一为正文行距；其余专用样式（目录、题注等）保持不动
            if not any(x in name for x in ("列表", "List", "Bullet", "编号")):
                continue
        ref_line = _looks_like_reference_line(txt)
        kw_line = txt.strip().startswith("关键词") or txt.strip().lower().startswith("keywords")
        _format_paragraph_body(p, skip_first_line_indent=ref_line or kw_line)


def update_all_fields(doc) -> None:
    try:
        doc.Repaginate()
    except Exception:
        pass
    try:
        for j in range(int(doc.TablesOfContents.Count), 0, -1):
            try:
                doc.TablesOfContents(j).Update()
            except Exception:
                pass
    except Exception:
        pass
    try:
        for j in range(int(doc.TablesOfFigures.Count), 0, -1):
            try:
                doc.TablesOfFigures(j).Update()
            except Exception:
                pass
    except Exception:
        pass
    try:
        fc = int(doc.Fields.Count)
        for j in range(fc, 0, -1):
            try:
                doc.Fields(j).Update()
            except Exception:
                pass
    except Exception:
        pass


def export_pdf(doc, pdf_path: str) -> None:
    doc.ExportAsFixedFormat(
        OutputFileName=os.path.abspath(pdf_path),
        ExportFormat=WD_EXPORT_FORMAT_PDF,
        OpenAfterExport=False,
        OptimizeFor=WD_EXPORT_OPTIMIZE_FOR_PRINT,
        Range=0,  # wdExportAllDocument
        Item=0,  # wdExportDocumentContent
        IncludeDocProps=True,
        KeepIRM=True,
        CreateBookmarks=WD_EXPORT_CREATE_HEADING_BOOKMARKS,
        DocStructureTags=True,
        BitmapMissingFonts=True,
        UseISO19005_1=False,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="论文字体段落版式整理并导出 PDF（不改文字）")
    ap.add_argument("--docx", default=DEFAULT_DOCX, help="论文 .docx 路径")
    args = ap.parse_args()
    docx_path = args.docx
    if not os.path.isabs(docx_path):
        docx_path = os.path.normpath(os.path.join(os.getcwd(), docx_path))
    if not os.path.isfile(docx_path):
        print("未找到文件:", docx_path, file=sys.stderr)
        return 1

    pdf_path = os.path.splitext(docx_path)[0] + ".pdf"
    backup = os.path.join(
        os.path.dirname(docx_path),
        os.path.splitext(os.path.basename(docx_path))[0]
        + f"_备份_format_{date.today().strftime('%Y%m%d')}.docx",
    )
    try:
        shutil.copy2(docx_path, backup)
        print("已备份 docx:", backup, flush=True)
    except Exception as e:
        print("备份失败（继续处理）:", e, flush=True)

    try:
        word = _word_app()
    except Exception as e:
        print("无法启动 Word COM:", e, file=sys.stderr)
        print("请安装 Microsoft Word 与 pywin32。", file=sys.stderr)
        return 1

    doc = None
    try:
        doc = word.Documents.Open(
            os.path.abspath(docx_path),
            ReadOnly=False,
            AddToRecentFiles=False,
        )
        print("已打开:", docx_path, flush=True)
        _configure_page_setup(doc)
        _configure_document_styles(doc)
        apply_paragraph_formats(doc)
        update_all_fields(doc)
        doc.Save()
        print("已保存版式:", docx_path, flush=True)
        export_pdf(doc, pdf_path)
        print("已导出 PDF:", pdf_path, flush=True)
    except Exception as e:
        print("处理失败:", e, file=sys.stderr)
        return 1
    finally:
        if doc is not None:
            try:
                doc.Close(SaveChanges=False)
            except Exception:
                pass
        try:
            word.Quit()
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
