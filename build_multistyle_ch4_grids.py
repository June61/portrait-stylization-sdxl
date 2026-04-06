# -*- coding: utf-8 -*-
"""
为毕业论文生成 ch4_multistyle 拼图（及 fig_4_1_multistyle_canny.png）：
7×2 网格、无文字：上排原图 + 6 张风格参考；下排结构条件图 + 6 张生成结果。
风格列顺序固定（与论文表归类一致）：油画、水彩、卡通、动漫、版画、3D 对应 style_* 主干。
保存前默认按非白像素裁四周，去掉上下 letterbox 白带；可用 --no-trim 保留 930×538。
"""
from __future__ import annotations

import argparse
import os
import sys

from PIL import Image

from preprocess import extract_canny, extract_depth

GRID_W, GRID_H = 930, 538
COLS, ROWS = 7, 2
# 缩略图在格内垂直居中会在行间叠出大块白边；故上排底对齐、下排顶对齐。
# 两行块之间保留少量像素缝，避免贴得过紧。
MARGIN = 1
GAP_X = 1
GAP_Y = 4

# 与原先中文标签顺序一致的风格文件主干（用于排序，图上不再绘制文字）
STYLE_ORDER_MIDS: list[str] = [
    "oil_starry_night",
    "still_life_fruits",
    "mosaic_blox",
    "colorful_butterfly",
    "texture_baboon",
    "scene_building",
]


def _project_root() -> str:
    return os.path.dirname(os.path.abspath(__file__))


def _thesis_fig_dir() -> str:
    root = _project_root()
    return os.path.dirname(os.path.dirname(root))


def _thesis_ch4_dir() -> str:
    return os.path.join(_thesis_fig_dir(), "毕业论文配图", "ch4_multistyle")


def _resolve_portrait_path(stem: str) -> str | None:
    base = os.path.join(_project_root(), "data", "portraits", stem)
    for ext in (".jpg", ".jpeg", ".png", ".webp", ".JPG", ".PNG"):
        p = base + ext
        if os.path.isfile(p):
            return p
    return None


def _trim_outer_whitespace(
    im: Image.Image,
    white_thresh: int = 248,
    pad: int = 2,
) -> Image.Image:
    """
    裁掉四周接近纯白的区域（合成图上下因 letterbox 常积出一条白带）。
    需要 numpy；若未安装则原样返回。
    """
    try:
        import numpy as np
    except ImportError:
        return im
    rgb = im.convert("RGB")
    a = np.asarray(rgb)
    if a.size == 0:
        return im
    mask = np.any(a < white_thresh, axis=-1)
    if not np.any(mask):
        return im
    ys, xs = np.where(mask)
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0 = max(0, y0 - pad)
    x0 = max(0, x0 - pad)
    y1 = min(rgb.height, y1 + pad)
    x1 = min(rgb.width, x1 + pad)
    if x1 <= x0 or y1 <= y0:
        return im
    return rgb.crop((x0, y0, x1, y1))


def _fit_thumb_v(
    im: Image.Image, tw: int, th: int, valign: str = "center"
) -> Image.Image:
    """将图缩放到不超过 tw×th，白底；valign 为 top / bottom / center 控制垂直贴边。"""
    im = im.convert("RGB")
    im.thumbnail((tw, th), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (tw, th), (255, 255, 255))
    x = (tw - im.width) // 2
    if valign == "top":
        y = 0
    elif valign == "bottom":
        y = th - im.height
    else:
        y = (th - im.height) // 2
    canvas.paste(im, (x, y))
    return canvas


def _ordered_style_paths(
    styles_dir: str, stem: str, exp_dir: str, cond: str
) -> tuple[list[str], list[str]]:
    """按 STYLE_ORDER_MIDS 返回 (生成图路径列表, 风格参考路径列表)。"""
    gen_paths: list[str] = []
    style_paths: list[str] = []
    for mid in STYLE_ORDER_MIDS:
        gen_name = f"{stem}_style_{mid}_{cond}.png"
        gen_path = os.path.join(exp_dir, gen_name)
        if not os.path.isfile(gen_path):
            print(f"缺少生成图: {gen_name}", file=sys.stderr)
            return [], []
        found = None
        for ext in (".jpg", ".jpeg", ".png", ".webp"):
            cand = os.path.join(styles_dir, f"style_{mid}{ext}")
            if os.path.isfile(cand):
                found = cand
                break
        if not found:
            print("找不到风格参考:", mid, file=sys.stderr)
            return [], []
        gen_paths.append(gen_path)
        style_paths.append(found)
    return gen_paths, style_paths


def build_grid_for_stem(
    stem: str, cond: str, out_path: str, *, trim_whitespace: bool = True
) -> bool:
    root = _project_root()
    exp_dir = os.path.join(root, "results", "experiment", cond)
    styles_dir = os.path.join(root, "data", "styles")
    portrait_path = _resolve_portrait_path(stem)
    if not portrait_path:
        print("跳过（无人像文件）:", stem, file=sys.stderr)
        return False

    gen_paths, style_paths = _ordered_style_paths(styles_dir, stem, exp_dir, cond)
    if len(gen_paths) != 6:
        return False

    portrait_pil = Image.open(portrait_path).convert("RGB")
    if cond == "canny":
        cond_img = extract_canny(portrait_pil)
    else:
        cond_img = extract_depth(portrait_pil)

    usable_w = GRID_W - 2 * MARGIN - (COLS - 1) * GAP_X
    thumb_w = usable_w // COLS
    usable_h = GRID_H - 2 * MARGIN - (ROWS - 1) * GAP_Y
    row_block_h = usable_h // ROWS
    thumb_h = row_block_h

    canvas = Image.new("RGB", (GRID_W, GRID_H), (255, 255, 255))

    def paste_cell(col: int, row: int, img: Image.Image) -> None:
        x = MARGIN + col * (thumb_w + GAP_X)
        y = MARGIN + row * (row_block_h + GAP_Y)
        va = "bottom" if row == 0 else "top"
        t = _fit_thumb_v(img, thumb_w, thumb_h, valign=va)
        canvas.paste(t, (x, y))

    paste_cell(0, 0, portrait_pil)
    for i, sp in enumerate(style_paths):
        paste_cell(1 + i, 0, Image.open(sp))
    paste_cell(0, 1, cond_img)
    for i, gp in enumerate(gen_paths):
        paste_cell(1 + i, 1, Image.open(gp))

    if trim_whitespace:
        canvas = _trim_outer_whitespace(canvas)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.save(out_path, optimize=True)
    print("已写入", out_path)
    return True


def build_fig_4_1(stem: str, *, trim_whitespace: bool = True) -> bool:
    out = os.path.join(_thesis_fig_dir(), "毕业论文配图", "fig_4_1_multistyle_canny.png")
    return build_grid_for_stem(stem, "canny", out, trim_whitespace=trim_whitespace)


def all_portrait_stems() -> list[str]:
    d = os.path.join(_project_root(), "data", "portraits")
    stems: list[str] = []
    for name in sorted(os.listdir(d)):
        if name.startswith(".") or name == ".gitkeep":
            continue
        stem, ext = os.path.splitext(name)
        if ext.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            stems.append(stem)
    return stems


def main() -> int:
    parser = argparse.ArgumentParser(description="生成毕业论文 ch4_multistyle 拼图（无文字）")
    parser.add_argument(
        "--stem",
        action="append",
        help="仅处理指定人像 stem（可多次指定）；默认处理 portraits 目录下全部",
    )
    parser.add_argument("--out-dir", default="", help="ch4_multistyle 输出目录（默认选题根/毕业论文配图/ch4_multistyle）")
    parser.add_argument(
        "--fig41-stem",
        default="p01_lena",
        help="生成 fig_4_1_multistyle_canny.png 使用的人像 stem（默认 p01_lena；设为空跳过）",
    )
    parser.add_argument("--skip-fig41", action="store_true", help="不更新 fig_4_1_multistyle_canny.png")
    parser.add_argument(
        "--no-trim",
        action="store_true",
        help="不裁四周白边（保留固定 930×538 画布）",
    )
    args = parser.parse_args()
    trim = not args.no_trim
    out_base = args.out_dir or _thesis_ch4_dir()
    stems = args.stem if args.stem else all_portrait_stems()
    ok = 0
    for stem in stems:
        for cond in ("canny", "depth"):
            out_name = f"multistyle_{cond}_{stem}.png"
            out_path = os.path.join(out_base, out_name)
            if build_grid_for_stem(stem, cond, out_path, trim_whitespace=trim):
                ok += 1
    if not args.skip_fig41 and args.fig41_stem:
        if build_fig_4_1(args.fig41_stem, trim_whitespace=trim):
            ok += 1
    print(f"完成，成功生成 {ok} 个文件。")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
