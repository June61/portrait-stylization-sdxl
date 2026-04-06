# -*- coding: utf-8 -*-
"""
一次性：从 Word 提取消融图并写入 PDF（覆盖 thesis PDF）；对比 Word 表格与 CSV（不改 Word）。
依赖：pip install pymupdf python-docx
"""
from __future__ import annotations

import csv
import glob
import io
import os
import re
import sys
import zipfile

try:
    import fitz
except ImportError:
    print("pip install pymupdf python-docx", file=sys.stderr)
    raise
try:
    from docx import Document
except ImportError:
    print("pip install pymupdf python-docx", file=sys.stderr)
    raise

# 保证 Windows 控制台尽量不炸（仍建议重定向到文件）
if hasattr(sys.stdout, "buffer"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJ = os.path.dirname(os.path.abspath(__file__))


def _find_docx() -> str:
    for pat in ("基于扩散模型的人物照片多风格生成研究.docx",):
        p = os.path.join(ROOT, pat)
        if os.path.isfile(p):
            return p
    for p in glob.glob(os.path.join(ROOT, "*.docx")):
        if p.endswith(".docx") and "开题" not in p and "过程" not in p and "项目详细" not in p:
            bn = os.path.basename(p)
            if "参考" in bn or "22330129" in bn:
                continue
            if "扩散" in bn or "多风格" in bn:
                return p
    raise FileNotFoundError("未找到论文 .docx")


def _find_pdf() -> str:
    for p in glob.glob(os.path.join(ROOT, "*22330129.pdf")):
        if os.path.isfile(p):
            return p
    raise FileNotFoundError("未找到 *22330129.pdf")


def _extract_tables_from_docx(path: str) -> list[list[list[str]]]:
    doc = Document(path)
    return [[[cell.text.strip().replace("\n", " ") for cell in row.cells] for row in tbl.rows] for tbl in doc.tables]


def _docx_ablation_media_path() -> str:
    """
    Word 使用 VML：找「消融实验定性」之前最后一次 v:imagedata（与正文图 4.15 对应）。
    返回 docx 内路径，如 word/media/image24.png。
    """
    docx_path = _find_docx()
    with zipfile.ZipFile(docx_path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
        rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
    rid_to_target: dict[str, str] = {}
    for m in re.finditer(
        r'<Relationship[^>]+Id="(rId\d+)"[^>]+Target="([^"]+)"', rels
    ):
        rid_to_target[m.group(1)] = m.group(2).replace("../", "word/")
    poses: list[tuple[int, str]] = []
    for m in re.finditer(r'<v:imagedata[^>]+r:id="(rId\d+)"', xml):
        poses.append((m.start(), m.group(1)))
    cap = "消融实验定性"
    pos = xml.find(cap)
    if pos < 0:
        raise RuntimeError(f"document.xml 中未找到锚点 {cap!r}")
    before = [p for p in poses if p[0] < pos]
    if not before:
        raise RuntimeError("未找到锚点之前的插图")
    rid = before[-1][1]
    rel = rid_to_target.get(rid)
    if not rel:
        raise RuntimeError(f"无法解析 rId {rid}")
    if rel.startswith("media/"):
        rel = "word/" + rel
    if not rel.startswith("word/media/"):
        raise RuntimeError(f"无法解析 rId {rid} -> {rel!r}")
    return rel


def _collect_pdf_image_instances(doc: fitz.Document) -> list[tuple[int, float, float, int]]:
    seen_xref: set[int] = set()
    out: list[tuple[int, float, float, int]] = []
    for pno in range(len(doc)):
        page = doc[pno]
        for img in page.get_images(full=True):
            xref = img[0]
            if xref in seen_xref:
                continue
            rects = page.get_image_rects(xref)
            if not rects:
                seen_xref.add(xref)
                out.append((pno, 0.0, 0.0, xref))
                continue
            r = min(rects, key=lambda rr: (rr.y0, rr.x0))
            seen_xref.add(xref)
            out.append((pno, float(r.y0), float(r.x0), xref))
    out.sort(key=lambda t: (t[0], t[1], t[2]))
    return out


def _page_for_xref(doc: fitz.Document, xref: int) -> fitz.Page | None:
    for pno in range(len(doc)):
        pg = doc[pno]
        for im in pg.get_images(full=True):
            if im[0] == xref:
                return pg
    return None


def _compare_word_tables_to_csv() -> None:
    """使用 thesis_metrics.build_chapter4_tables 与 Word 表格逐格对比（UTF-8 输出）。"""
    from thesis_metrics import build_chapter4_tables, STYLE_FILE_TO_LABEL  # noqa: WPS433

    docx_path = _find_docx()
    tables = _extract_tables_from_docx(docx_path)
    built = build_chapter4_tables(PROJ)
    if not built:
        print("未能从 CSV 构建表（检查 portrait_stylization/results）。")
        return

    def norm(s: str) -> str:
        return s.replace(" ", "").replace("−", "-").replace("—", "-")

    # Table 0：风格 × 三指标（跳过表头）
    if tables:
        w0 = tables[0]
        csv_by_label = {r[0]: (r[1], r[2], r[3]) for r in built["table42"]}
        print("\n=== 表4-1（Word 表0）与 experiment_results.csv 汇总（thesis_metrics）===")
        for row in w0[1:]:
            if len(row) < 4:
                continue
            lab = row[0].strip()
            if not lab or lab == "风格参考（归类）":
                continue
            trip = tuple(norm(row[i]) for i in (1, 2, 3))
            c = csv_by_label.get(lab)
            if c is None:
                # 兼容「3D 渲染」空格
                c = csv_by_label.get(lab.replace(" ", "")) if "3D" in lab else None
            if c is None:
                print(f"[仅Word行] {lab}: {trip}")
                continue
            ct = tuple(norm(x) for x in c)
            if trip != ct:
                print(f"[不一致] {lab}  Word={trip}  CSV={ct}")
            else:
                print(f"[一致] {lab}: {trip}")

    # Table 1：Canny / Depth / 差异
    if len(tables) > 1:
        w1 = tables[1]
        print("\n=== 表4-2（Word 表1）与 CSV 条件均值 ===")
        want = built["table43"]
        map_key = {
            "canny边缘": 0,
            "depth深度": 1,
            "差异(depth-canny)": 2,
            "差异（depth−canny）": 2,
            "差异(Depth−Canny)": 2,
        }
        for row in w1[1:]:
            if len(row) < 4:
                continue
            key = norm(row[0]).lower()
            idx = None
            for k, i in map_key.items():
                if norm(k).lower() == key:
                    idx = i
                    break
            if idx is None:
                continue
            trip = tuple(norm(row[i]) for i in (1, 2, 3))
            csv_row = want[idx]
            ct = tuple(norm(x) for x in csv_row[1:4])
            label = csv_row[0]
            if trip != ct:
                print(f"[不一致] {label}  Word={trip}  CSV={ct}")
            else:
                print(f"[一致] {label}: {trip}")

    # 表 4-3 消融：找含「完整方法」且≥5行的表
    if built.get("table44"):
        print("\n=== 表4-3 消融：Word 与 ablation_results.csv（thesis_metrics）===")
        ab_csv = {}
        ab_path = os.path.join(PROJ, "results", "ablation", "ablation_results.csv")
        if os.path.isfile(ab_path):
            for r in csv.DictReader(open(ab_path, newline="", encoding="utf-8")):
                ab_csv[r["name"]] = r
        for tbl in tables:
            flat = " ".join(" ".join(c for c in row) for row in tbl)
            if "完整方法" not in flat or "解耦" not in flat:
                continue
            for row in tbl[1:]:
                if len(row) < 4:
                    continue
                lab = row[0].strip()
                trip_w = [norm(row[i]) for i in (1, 2, 3)]
                # 对比 key 用 ABLATION_ORDER
                from thesis_metrics import ABLATION_ORDER

                key = None
                for zh, en in sorted(ABLATION_ORDER, key=lambda x: -len(x[0])):
                    if lab == zh or lab.startswith(zh + "("):
                        key = en
                        break
                if not key or key not in ab_csv:
                    print(f"[跳过] {lab!r}")
                    continue
                r = ab_csv[key]

                def fv(k: str) -> str:
                    v = (r.get(k) or "").strip()
                    if not v:
                        return "—"
                    return f"{float(v):.2f}"

                trip_c = [fv("style_similarity"), fv("text_consistency"), fv("identity_score")]
                # 文本列「—」兼容
                for i in range(3):
                    if trip_w[i] in ("", "-"):
                        trip_w[i] = "—"
                if trip_w != trip_c:
                    print(f"[不一致] {lab}  Word={trip_w}  CSV={trip_c} ({key})")
                else:
                    print(f"[一致] {lab}: {trip_w}")
            break


def main() -> int:
    docx_path = _find_docx()
    pdf_path = _find_pdf()
    print("DOCX:", docx_path)
    print("PDF:", pdf_path)

    _compare_word_tables_to_csv()

    inner = _docx_ablation_media_path()
    zpath = _find_docx()
    with zipfile.ZipFile(zpath) as z:
        ab_bytes = z.read(inner)
    out_ab = os.path.join(ROOT, "毕业论文配图", "_from_word_ablation_for_pdf.png")
    os.makedirs(os.path.dirname(out_ab), exist_ok=True)
    with open(out_ab, "wb") as f:
        f.write(ab_bytes)
    print("\n已从 Word 导出消融图:", inner, "->", out_ab)

    doc = fitz.open(pdf_path)
    instances = _collect_pdf_image_instances(doc)
    if not instances:
        print("PDF 无图像", file=sys.stderr)
        doc.close()
        return 1
    last_page = max(t[0] for t in instances)
    xrefs_on_last = [t[3] for t in instances if t[0] == last_page]
    print(
        f"最后一幅插图页: {last_page + 1}，去重 xref 数 {len(xrefs_on_last)}:",
        xrefs_on_last,
    )

    for xref in xrefs_on_last:
        page = _page_for_xref(doc, xref)
        if page is None:
            continue
        page.replace_image(xref, filename=out_ab)
        print("已 replace_image xref=", xref)

    backup = pdf_path + ".before_ablation_sync.bak"
    if not os.path.isfile(backup):
        import shutil

        shutil.copy2(pdf_path, backup)
        print("已备份:", backup)
    tmp = pdf_path + ".tmp_ablation.pdf"
    doc.save(tmp, incremental=False, deflate=True)
    doc.close()
    os.replace(tmp, pdf_path)
    print("\n已覆盖保存 PDF:", pdf_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
