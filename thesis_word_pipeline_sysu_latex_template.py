# -*- coding: utf-8 -*-
"""
Use the local SYSU LaTeX thesis folder (sysu-thesis-*.*/sysuthesis.cls) as the
format reference: apply the same page geometry, line spacing, and font roles to
the Word thesis, then export PDF via Microsoft Word.

Word cannot compile .tex; this pipeline matches cls settings in .docx and
produces the thesis PDF from Word. To build the LaTeX template demo itself,
run `make pdf` inside the sysu-thesis folder with XeLaTeX.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document

from apply_fandol_format_and_export_pdf import export_pdf_word
from apply_sysu_thesis_format import apply, detect_cjk_fonts_prefer_fandol

_CODE_DIR = Path(__file__).resolve().parent
BASE = _CODE_DIR.parents[1]
THESIS = BASE / "基于扩散模型的人物照片多风格生成研究.docx"
PDF_OUT = BASE / "基于扩散模型的人物照片多风格生成研究.pdf"
BACKUP = BASE / "基于扩散模型的人物照片多风格生成研究_sysu-latex模板流水线备份.docx"

# Folder you asked to use (version suffix may vary)
SYSU_TEMPLATE_DIR = BASE / "sysu-thesis-1.1.20230212"
SYSU_CLS = SYSU_TEMPLATE_DIR / "sysuthesis.cls"


def _assert_template_present() -> None:
    if not SYSU_CLS.is_file():
        raise SystemExit(
            f"Missing LaTeX template class file:\n  {SYSU_CLS}\n"
            "Keep the sysu-thesis-* folder next to the thesis .docx, or edit "
            "SYSU_TEMPLATE_DIR in thesis_word_pipeline_sysu_latex_template.py."
        )


def main() -> None:
    _assert_template_present()
    if not THESIS.is_file():
        raise SystemExit(f"Missing thesis: {THESIS}")

    shutil.copy2(THESIS, BACKUP)
    song, hei = detect_cjk_fonts_prefer_fandol()
    doc = Document(str(THESIS))
    apply(doc, font_song=song, font_hei=hei)
    doc.save(str(THESIS))

    print("LaTeX reference:", SYSU_CLS)
    print("Aligned with sysuthesis.cls: A4; top 25mm, bottom 20mm, left/right 30mm;")
    print("  baseline 1.5×; ctex zihao=-4 body; 三号黑体章 / 四号黑体节 / 小四宋体加粗小节;")
    print("  图题表题五号; 参考文献五号; Times New Roman + Fandol Song/Hei (if installed).")
    print(f"Saved docx: {THESIS}")
    print(f"CJK fonts:  {song!r} / {hei!r}")
    if song == "SimSun":
        print(
            "Install Fandol fonts (e.g. copy from TeX Live to Windows\\Fonts) "
            "to match template fontset=fandol."
        )

    export_pdf_word(THESIS, PDF_OUT)
    print(f"Saved pdf:  {PDF_OUT}")
    print(f"Backup:     {BACKUP}")


if __name__ == "__main__":
    main()
