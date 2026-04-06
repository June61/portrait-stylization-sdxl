# -*- coding: utf-8 -*-
"""
将选题根目录下毕业论文 PDF 中的嵌入图，按阅读顺序替换为「毕业论文配图」中的同名 PNG。
依赖：pip install pymupdf pillow
"""
from __future__ import annotations

import glob
import os
import sys

try:
    import fitz  # PyMuPDF
except ImportError:
    print("请先安装: pip install pymupdf", file=sys.stderr)
    raise SystemExit(1)


def _thesis_root() -> str:
    # 本文件在 …/代码/portrait_stylization/ 下，选题根为其上两级
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _figure_png_order(fig_dir: str) -> list[str]:
    """与论文章节插图顺序一致（与 LaTeX / 常见 Word 结构对齐）。"""
    root_names = [
        "fig_2_1_latent_diffusion.png",
        "fig_3_1_system_pipeline.png",
        "fig_3_2_preprocess_conditions.png",
        "fig_3_3_gradio_interface.png",
        "fig_4_1_multistyle_canny.png",
        "fig_4_2_canny_vs_depth.png",
        "fig_4_3_ablation_grid.png",
    ]
    paths: list[str] = []
    for name in root_names:
        p = os.path.join(fig_dir, name)
        if os.path.isfile(p):
            paths.append(p)
    ch4 = os.path.join(fig_dir, "ch4_multistyle")
    if os.path.isdir(ch4):
        mids = [
            "p01_lena",
            "p02_messi5",
            "p03_tom_hanks",
            "p04_t1",
            "p05_mask_white",
            "p06_mask_blue",
        ]
        for mid in mids:
            for cond in ("canny", "depth"):
                fn = f"multistyle_{cond}_{mid}.png"
                p = os.path.join(ch4, fn)
                if os.path.isfile(p):
                    paths.append(p)
    return paths


def _collect_pdf_image_instances(doc: fitz.Document) -> list[tuple[int, float, float, int]]:
    """
    (page_index, y0, x0, xref) 阅读顺序：页码、自上而下、从左到右。
    同一 xref 在文档中多处引用时，只保留首次出现（replace_image 会全局替换该 xref）。
    """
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


def main() -> int:
    dry = "--dry-run" in sys.argv
    root = _thesis_root()
    pdfs = glob.glob(os.path.join(root, "*22330129.pdf"))
    if not pdfs:
        print("未找到 *22330129.pdf", file=sys.stderr)
        return 1
    pdf_path = pdfs[0]
    fig_dir = os.path.join(root, "毕业论文配图")
    if not os.path.isdir(fig_dir):
        print("未找到 毕业论文配图 目录", file=sys.stderr)
        return 1

    targets = _figure_png_order(fig_dir)
    if not targets:
        print("未找到任何待替换 PNG", file=sys.stderr)
        return 1

    doc = fitz.open(pdf_path)
    instances = _collect_pdf_image_instances(doc)
    if len(instances) != len(targets):
        print(
            f"警告: PDF 内去重后图像数 {len(instances)} 与配图列表 {len(targets)} 不一致。"
            f"将按较少数量替换 min={min(len(instances), len(targets))}。",
            file=sys.stderr,
        )
    n = min(len(instances), len(targets))
    if dry:
        print("DRY-RUN 映射预览（页, y0, x0, xref）-> PNG")
        for i in range(n):
            print(instances[i], "->", os.path.basename(targets[i]))
        for j in range(n, len(instances)):
            print("PDF 多出的 xref:", instances[j])
        for j in range(n, len(targets)):
            print("未匹配的 PNG:", os.path.basename(targets[j]))
        doc.close()
        return 0
    # 任选一页调用 replace_image（按 xref 全局替换）
    page_by_xref: dict[int, fitz.Page] = {}
    for pno in range(len(doc)):
        page = doc[pno]
        for img in page.get_images(full=True):
            xref = img[0]
            if xref not in page_by_xref:
                page_by_xref[xref] = page

    for i in range(n):
        pno, y0, x0, xref = instances[i]
        png = targets[i]
        page = page_by_xref.get(xref)
        if page is None:
            for pn in range(len(doc)):
                pg = doc[pn]
                for im in pg.get_images(full=True):
                    if im[0] == xref:
                        page = pg
                        break
                if page:
                    break
        if page is None:
            print(f"跳过 xref={xref} 无页面", file=sys.stderr)
            continue
        try:
            page.replace_image(xref, filename=png)
            print(f"[{i+1}/{n}] xref={xref} <- {os.path.basename(png)}")
        except Exception as e:
            print(f"失败 xref={xref} {png}: {e}", file=sys.stderr)

    backup = pdf_path + ".before_img_replace.bak"
    if not os.path.isfile(backup):
        import shutil

        shutil.copy2(pdf_path, backup)
        print("已备份:", backup)
    tmp_out = pdf_path + ".tmp_replace.pdf"
    doc.save(tmp_out, incremental=False, deflate=True)
    doc.close()
    os.replace(tmp_out, pdf_path)
    print("已保存:", pdf_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
