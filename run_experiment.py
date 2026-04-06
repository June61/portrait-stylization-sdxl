"""
批量实验脚本：遍历人物照片 x 风格图 x 控制条件（Canny/Depth），
生成全部组合并进行定量评估。

用法:
    python run_experiment.py \
        --portrait_dir data/portraits \
        --style_dir data/styles \
        --conditions canny depth \
        --output_dir results/experiment
"""
import argparse
import csv
import gc
import glob
import os
import time

import torch
from PIL import Image

from pipeline import PortraitStylizer
from evaluate import evaluate_single
from experiment_stats import write_experiment_summary_json
from config import (
    DEFAULT_PROMPT,
    DEFAULT_NUM_STEPS,
    DEFAULT_SEED,
    DEFAULT_IMAGE_SIZE,
)


def find_images(directory: str) -> list:
    exts = ("*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp")
    paths = []
    for ext in exts:
        paths.extend(glob.glob(os.path.join(directory, ext)))
    return sorted(paths)


def parse_args():
    parser = argparse.ArgumentParser(description="批量实验 - 多人物 x 多风格 x 多条件")
    parser.add_argument("--portrait_dir", default="data/portraits")
    parser.add_argument("--style_dir", default="data/styles")
    parser.add_argument("--conditions", nargs="+", default=["canny", "depth"],
                        choices=["canny", "depth"])
    parser.add_argument("--prompt", default=DEFAULT_PROMPT)
    parser.add_argument("--num_steps", type=int, default=DEFAULT_NUM_STEPS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output_dir", default="results/experiment")
    parser.add_argument("--image_size", type=int, default=DEFAULT_IMAGE_SIZE,
                        help="生成边长（显存不足可降低）")
    parser.add_argument("--low_vram", action="store_true",
                        help="低显存模式（CUDA 下 model CPU offload）")
    parser.add_argument("--max_portraits", type=int, default=None,
                        help="仅使用前 N 张人物图（调试用或快速出数）")
    parser.add_argument("--max_styles", type=int, default=None,
                        help="仅使用前 N 张风格图")
    parser.add_argument(
        "--skip_existing",
        action="store_true",
        help="若输出 png 已存在且非空则跳过扩散生成（仍会算指标），用于中断后继续",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    portrait_paths = find_images(args.portrait_dir)
    style_paths = find_images(args.style_dir)
    if args.max_portraits is not None:
        portrait_paths = portrait_paths[: max(0, args.max_portraits)]
    if args.max_styles is not None:
        style_paths = style_paths[: max(0, args.max_styles)]

    if not portrait_paths:
        print(f"错误: 未在 {args.portrait_dir} 中找到图片")
        return
    if not style_paths:
        print(f"错误: 未在 {args.style_dir} 中找到图片")
        return

    print(f"人物照片: {len(portrait_paths)} 张")
    print(f"风格图片: {len(style_paths)} 张")
    print(f"控制条件: {args.conditions}")
    total = len(portrait_paths) * len(style_paths) * len(args.conditions)
    print(f"总组合数: {total}")

    all_results = []
    t_start = time.time()

    for cond in args.conditions:
        cond_dir = os.path.join(args.output_dir, cond)
        os.makedirs(cond_dir, exist_ok=True)

        print(f"\n{'='*60}")
        print(f"条件: {cond}")
        print(f"{'='*60}")

        stylizer = PortraitStylizer(
            condition_type=cond,
            style_mode="style_only",
            low_vram=args.low_vram or None,
        )

        results = stylizer.batch_generate(
            portrait_paths=portrait_paths,
            style_paths=style_paths,
            prompt=args.prompt,
            save_dir=cond_dir,
            num_steps=args.num_steps,
            seed=args.seed,
            image_size=args.image_size,
            skip_existing=args.skip_existing,
        )

        for item in results:
            gen = Image.open(item["output"]).convert("RGB")
            style = Image.open(item["style"]).convert("RGB")
            portrait = Image.open(item["portrait"]).convert("RGB")
            metrics = evaluate_single(gen, style, portrait, args.prompt)
            item.update(metrics)
            all_results.append(item)

        del stylizer
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            print("[run_experiment] 已释放上一条件管线显存，准备下一条件…")

    # 保存结果为 CSV
    csv_path = os.path.join(args.output_dir, "experiment_results.csv")
    fieldnames = [
        "portrait", "style", "condition", "output",
        "style_similarity", "text_consistency", "identity_score",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in all_results:
            writer.writerow({k: row.get(k) for k in fieldnames})

    # 保存汇总为 JSON（含全体平均与去掉 p05 口罩人像等子集对比）
    json_path = os.path.join(args.output_dir, "experiment_summary.json")
    write_experiment_summary_json(all_results, json_path)

    elapsed = time.time() - t_start
    print(f"\n{'='*60}")
    print(f"实验完成，耗时 {elapsed:.1f}s")
    print(f"详细结果: {csv_path}")
    print(f"汇总报告: {json_path}")
    import experiment_stats as _es

    summary = _es.build_experiment_summary_dict(all_results)
    print(f"\n各条件均值（全体，与 JSON 顶层 canny/depth 一致）:")
    for cond in args.conditions:
        if cond not in summary:
            continue
        print(f"  [{cond}]")
        for k, v in summary[cond].items():
            print(f"    {k}: {v}")
    sc = summary.get("subset_comparison", {})
    if sc:
        ex = sc.get("excluded_portrait_basenames", [])
        print(f"\n子集对比（已排除人像 {ex} 的「without」行）见 JSON 字段 subset_comparison。")


if __name__ == "__main__":
    main()
