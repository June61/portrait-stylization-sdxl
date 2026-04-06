# -*- coding: utf-8 -*-
"""
Align thesis .docx with SYSU LaTeX Fandol template (main.fandol.pdf): same page setup
and CJK fonts as apply_sysu_thesis_format (Fandol Song/Hei when installed, else SimSun/SimHei),
then export PDF via Microsoft Word.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document

from apply_sysu_thesis_format import (
    THESIS,
    apply,
    detect_cjk_fonts_prefer_fandol,
)

BASE = THESIS.parent
PDF_OUT = BASE / "基于扩散模型的人物照片多风格生成研究.pdf"
BACKUP = BASE / "基于扩散模型的人物照片多风格生成研究_fandol导出前备份.docx"


def export_pdf_word(docx_path: Path, pdf_path: Path) -> None:
    import win32com.client

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    wd_export_pdf = 17
    try:
        doc = word.Documents.Open(str(docx_path.resolve()), ReadOnly=False)
        try:
            doc.ExportAsFixedFormat(
                OutputFileName=str(pdf_path.resolve()),
                ExportFormat=wd_export_pdf,
                OpenAfterExport=False,
                OptimizeFor=0,
                BitmapMissingFonts=True,
                DocStructureTags=True,
                CreateBookmarks=0,
                UseISO19005_1=False,
            )
        finally:
            doc.Close(SaveChanges=False)
    finally:
        word.Quit()


def main() -> None:
    if not THESIS.is_file():
        raise SystemExit(f"Missing: {THESIS}")

    shutil.copy2(THESIS, BACKUP)
    song, hei = detect_cjk_fonts_prefer_fandol()
    doc = Document(str(THESIS))
    apply(doc, font_song=song, font_hei=hei)
    doc.save(str(THESIS))
    print(f"Saved docx: {THESIS}")
    print(f"CJK fonts:  {song!r} / {hei!r}")
    if song == "SimSun":
        print(
            "Note: Fandol fonts not found under Windows\\Fonts. "
            "Install Fandol (e.g. from TeX Live) for a closer match to main.fandol.pdf."
        )

    export_pdf_word(THESIS, PDF_OUT)
    print(f"Saved pdf:  {PDF_OUT}")
    print(f"Backup:     {BACKUP}")


if __name__ == "__main__":
    main()
