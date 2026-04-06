# -*- coding: utf-8 -*-
"""
Remove empty Normal paragraphs in common accidental gaps:
  - after 中文关键词 until ABSTRACT
  - after English Keywords until 目录
  - after TOC block until first chapter (一、…)
Only deletes paragraphs that are truly empty (whitespace-only).
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document

BASE = Path(__file__).resolve().parents[2]
DOCX = BASE / "基于扩散模型的人物照片多风格生成研究.docx"


def _is_empty_normal(p) -> bool:
    st = p.style.name if p.style else ""
    if st != "Normal":
        return False
    return not (p.text or "").strip()


def main() -> None:
    doc = Document(str(DOCX))
    ps = doc.paragraphs
    n = len(ps)

    def idx(pred, start=0):
        for i in range(start, n):
            t = (ps[i].text or "").strip()
            st = ps[i].style.name if ps[i].style else ""
            if pred(i, st, t):
                return i
        return -1

    i_zh = idx(lambda i, st, t: st == "Heading 2" and "摘" in t and "要" in t.replace(" ", ""))
    i_ab = idx(lambda i, st, t: st == "Heading 2" and t.upper() == "ABSTRACT")
    i_mu = idx(lambda i, st, t: st == "Heading 2" and "目" in t and "录" in t.replace(" ", "").replace("\u3000", ""))
    i_ch = idx(lambda i, st, t: st == "Heading 2" and t and re.match(r"^[一二三四五六七八九十]+、", t))

    if i_zh < 0 or i_ab < 0 or i_mu < 0 or i_ch < 0:
        raise SystemExit(f"Could not locate front matter headings: zh={i_zh} ab={i_ab} mu={i_mu} ch={i_ch}")

    i_kw = -1
    for j in range(i_zh + 1, min(i_ab + 1, n)):
        t = (ps[j].text or "").strip()
        if "关键词" in t and ps[j].style.name == "Normal":
            i_kw = j
            break

    i_ekw = -1
    for j in range(i_ab + 1, min(i_mu + 1, n)):
        t = (ps[j].text or "").strip()
        if ps[j].style.name == "Normal" and t.lower().startswith("keywords"):
            i_ekw = j
            break

    last_toc = -1
    for j in range(i_mu + 1, i_ch + 1):
        st = ps[j].style.name if ps[j].style else ""
        if st.startswith("toc"):
            last_toc = j

    to_remove = []
    if i_kw >= 0:
        for j in range(i_kw + 1, i_ab):
            if _is_empty_normal(ps[j]):
                to_remove.append(ps[j]._element)
    if i_ekw >= 0:
        for j in range(i_ekw + 1, i_mu):
            if _is_empty_normal(ps[j]):
                to_remove.append(ps[j]._element)
    if last_toc >= 0:
        for j in range(last_toc + 1, i_ch):
            if _is_empty_normal(ps[j]):
                to_remove.append(ps[j]._element)

    for el in to_remove:
        parent = el.getparent()
        if parent is not None:
            parent.remove(el)

    doc.save(str(DOCX))
    print(f"Removed {len(to_remove)} empty Normal paragraph(s).")
    print(f"Anchors: 摘要@{i_zh} ABSTRACT@{i_ab} 目录@{i_mu} 正文@{i_ch}")


if __name__ == "__main__":
    main()
