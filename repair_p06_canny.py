# -*- coding: utf-8 -*-
"""补跑 p06 的 Canny 六风格，覆盖 PNG 并更新 experiment_results.csv / experiment_summary.json。"""
from __future__ import annotations

import csv
import glob
import os
import sys

from PIL import Image

from config import (
    DEFAULT_PROMPT,
    DEFAULT_NUM_STEPS,
    DEFAULT_SEED,
    DEFAULT_IMAGE_SIZE,
)
from evaluate import evaluate_single
from experiment_stats import write_experiment_summary_json
from pipeline import PortraitStylizer


def _style_paths(styles_dir: str) -> list[str]:
    paths: list[str] = []
    for ext in ("*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp"):
        paths.extend(glob.glob(os.path.join(styles_dir, ext)))
    return sorted(paths)


def main() -> int:
    root = os.path.dirname(os.path.abspath(__file__))
    portrait = os.path.join(root, "data", "portraits", "p06_mask_blue.jpg")
    styles_dir = os.path.join(root, "data", "styles")
    canny_dir = os.path.join(root, "results", "experiment", "canny")
    csv_path = os.path.join(root, "results", "experiment", "experiment_results.csv")
    json_path = os.path.join(root, "results", "experiment", "experiment_summary.json")

    if not os.path.isfile(portrait):
        print("错误: 未找到", portrait, file=sys.stderr)
        return 1
    if not os.path.isfile(csv_path):
        print("错误: 未找到", csv_path, file=sys.stderr)
        return 1

    os.makedirs(canny_dir, exist_ok=True)
    style_paths = _style_paths(styles_dir)
    if not style_paths:
        print("错误: styles 目录无图片", file=sys.stderr)
        return 1

    print("[repair_p06_canny] 加载 Canny 管线 (low_vram=True) …")
    stylizer = PortraitStylizer(
        condition_type="canny",
        style_mode="style_only",
        low_vram=True,
    )

    p_base = os.path.splitext(os.path.basename(portrait))[0]
    metrics_by_style_base: dict[str, dict] = {}

    for sp in style_paths:
        s_base = os.path.splitext(os.path.basename(sp))[0]
        out_name = f"{p_base}_{s_base}_canny.png"
        out_path = os.path.join(canny_dir, out_name)
        print(f"\n>>> 生成 {out_name}")
        result = stylizer.generate(
            portrait_path=portrait,
            style_path=sp,
            prompt=DEFAULT_PROMPT,
            num_steps=DEFAULT_NUM_STEPS,
            seed=DEFAULT_SEED,
            image_size=DEFAULT_IMAGE_SIZE,
        )
        result.save(out_path)

        gen = result.convert("RGB")
        st = Image.open(sp).convert("RGB")
        po = Image.open(portrait).convert("RGB")
        m = evaluate_single(gen, st, po, DEFAULT_PROMPT)
        metrics_by_style_base[s_base] = {
            "style_similarity": m.get("style_similarity"),
            "text_consistency": m.get("text_consistency"),
            "identity_score": m.get("identity_score"),
        }
        print(
            f"    style_sim={m.get('style_similarity')} "
            f"text={m.get('text_consistency')} id={m.get('identity_score')}"
        )

    del stylizer

    fieldnames = [
        "portrait", "style", "condition", "output",
        "style_similarity", "text_consistency", "identity_score",
    ]
    rows_out: list[dict] = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            port = row.get("portrait", "").replace("/", os.sep)
            cond = row.get("condition", "")
            if "p06_mask_blue" in port and cond == "canny":
                st_path = row.get("style", "")
                s_base = os.path.splitext(os.path.basename(st_path))[0]
                mm = metrics_by_style_base.get(s_base)
                if mm is None:
                    print("警告: 无指标", s_base, file=sys.stderr)
                    rows_out.append(row)
                    continue
                row["style_similarity"] = (
                    f"{mm['style_similarity']:.16g}"
                    if mm.get("style_similarity") is not None
                    else ""
                )
                row["text_consistency"] = (
                    f"{mm['text_consistency']:.16g}"
                    if mm.get("text_consistency") is not None
                    else ""
                )
                v = mm.get("identity_score")
                row["identity_score"] = f"{v:.16g}" if v is not None else ""
            rows_out.append(row)

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for row in rows_out:
            w.writerow({k: row.get(k, "") for k in fieldnames})

    write_experiment_summary_json(rows_out, json_path)

    print(f"\n[repair_p06_canny] 已更新 {csv_path} 与 {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
