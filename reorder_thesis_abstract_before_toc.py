# -*- coding: utf-8 -*-
"""
Move 摘要 / ABSTRACT blocks before 目 录 and TOC lines; fix in-block order.
Removes the placeholder paragraph 【论文字段-摘要已插入】.
Run once; uses hardcoded indices matching the current thesis docx structure.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

BASE = Path(__file__).resolve().parents[2]
THESIS = BASE / "基于扩散模型的人物照片多风格生成研究.docx"
BACKUP = BASE / "基于扩散模型的人物照片多风格生成研究_摘要目录顺序调整前备份.docx"


def _para_plain_text(p_el) -> str:
    return "".join(
        t.text or "" for t in p_el.iter(qn("w:t"))
    )


def main() -> None:
    if not THESIS.is_file():
        raise SystemExit(f"Missing: {THESIS}")

    shutil.copy2(THESIS, BACKUP)
    doc = Document(str(THESIS))
    body = doc._element.body
    sect = body.find(qn("w:sectPr"))
    if sect is None:
        raise SystemExit("No w:sectPr in document body")

    non_sect = [c for c in body if c is not sect]
    if len(non_sect) < 40:
        raise SystemExit(f"Unexpected body: only {len(non_sect)} blocks before sectPr")

    def must(idx: int, substr: str) -> None:
        t = _para_plain_text(non_sect[idx])
        if substr not in t:
            raise SystemExit(
                f"Paragraph {idx} mismatch: expected {substr!r} in {t[:80]!r}. "
                "Document structure changed; aborting."
            )

    must(0, "基于扩散")
    must(28, "目")
    must(29, "Keywords")
    must(31, "ABSTRACT")
    must(32, "关键词")
    must(34, "摘")
    must(36, "一、绪论")

    ph = _para_plain_text(non_sect[35])
    if "摘要已插入" not in ph:
        raise SystemExit(f"Paragraph 35 expected placeholder with 摘要已插入, got: {ph[:80]!r}")

    new_order = (
        [non_sect[0]]
        + [non_sect[34], non_sect[33], non_sect[32]]
        + [non_sect[31], non_sect[30], non_sect[29]]
        + [non_sect[27], non_sect[28]]
        + non_sect[1:27]
        + non_sect[36:]
    )

    for c in list(body):
        body.remove(c)
    for c in new_order:
        body.append(c)
    body.append(sect)

    doc.save(str(THESIS))
    print("Saved:", THESIS)
    print("Backup:", BACKUP)
    print("Note: In Word, right-click the table of contents -> Update field -> Update entire table.")


if __name__ == "__main__":
    main()
