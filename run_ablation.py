"""
消融实验脚本：验证各模块的必要性。

实验组设置:
  1. 完整方法 (InstantStyle style_only + ControlNet)
  2. 去除 InstantStyle 解耦 (使用 full IP-Adapter)
  3. 去除 ControlNet (仅风格迁移，无结构控制)
  4. Canny vs Depth 对比

用法:
    python run_ablation.py \
        --portrait data/portraits/face01.jpg \
        --style data/styles/oil_painting.jpg \
        --output_dir results/ablation
"""
import argparse
import csv
import json
import os
import time

from PIL import Image

from pipeline import PortraitStylizer
from evaluate import evaluate_single
from config import (
    DEFAULT_PROMPT,
    DEFAULT_NUM_STEPS,
    DEFAULT_SEED,
    DEFAULT_IMAGE_SIZE,
)


ABLATION_CONFIGS = [
    {
        "name": "full_method_canny",
        "desc": "完整方法 (InstantStyle + ControlNet Canny)",
        "condition_type": "canny",
        "style_mode": "style_only",
        "controlnet_scale": 0.6,
        "style_scale": 1.0,
    },
    {
        "name": "full_method_depth",
        "desc": "完整方法 (InstantStyle + ControlNet Depth)",
        "condition_type": "depth",
        "style_mode": "style_only",
        "controlnet_scale": 0.6,
        "style_scale": 1.0,
    },
    {
        "name": "no_decouple_canny",
        "desc": "去除风格解耦 (原始 IP-Adapter + ControlNet Canny)",
        "condition_type": "canny",
        "style_mode": "full",
        "controlnet_scale": 0.6,
        "style_scale": 1.0,
    },
    {
        "name": "style_layout_canny",
        "desc": "风格+布局层 (InstantStyle style+layout + ControlNet Canny)",
        "condition_type": "canny",
        "style_mode": "style_layout",
        "controlnet_scale": 0.6,
        "style_scale": 1.0,
    },
    {
        "name": "no_controlnet",
        "desc": "去除 ControlNet (仅 InstantStyle 风格迁移)",
        "condition_type": "canny",
        "style_mode": "style_only",
        "controlnet_scale": 0.0,
        "style_scale": 1.0,
    },
    {
        "name": "controlnet_only_canny",
        "desc": "仅 ControlNet (style_scale=0，无风格图注入)",
        "condition_type": "canny",
        "style_mode": "style_only",
        "controlnet_scale": 0.6,
        "style_scale": 0.0,
    },
]


def parse_args():
    parser = argparse.ArgumentParser(description="消融实验")
    parser.add_argument("--portrait", required=True, help="人物照片路径")
    parser.add_argument("--style", required=True, help="风格参考图路径")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT)
    parser.add_argument("--num_steps", type=int, default=DEFAULT_NUM_STEPS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output_dir", default="results/ablation")
    parser.add_argument("--image_size", type=int, default=DEFAULT_IMAGE_SIZE,
                        help="生成边长（显存不足可降低）")
    parser.add_argument("--low_vram", action="store_true",
                        help="低显存模式（CUDA 下 model CPU offload）")
    parser.add_argument(
        "--skip_depth",
        action="store_true",
        help="跳过需 MiDaS 的 depth 条件组（仅保留 full_method_canny 等 Canny 项）",
    )
    parser.add_argument(
        "--skip_existing",
        action="store_true",
        help="若该配置输出 png 已存在则跳过生成（仍会评估），用于中断后继续",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    os.makedirs(args.output_dir, exist_ok=True)

    portrait = Image.open(args.portrait).convert("RGB")
    style = Image.open(args.style).convert("RGB")

    configs = ABLATION_CONFIGS
    if args.skip_depth:
        configs = [c for c in ABLATION_CONFIGS if c.get("condition_type") != "depth"]

    results = []

    for i_cfg, cfg in enumerate(configs):
        print(f"\n{'='*60}")
        print(f"实验: {cfg['desc']}")
        print(f"{'='*60}")

        out_path = os.path.join(args.output_dir, f"{cfg['name']}.png")
        t0 = time.time()

        if (
            args.skip_existing
            and os.path.isfile(out_path)
            and os.path.getsize(out_path) > 0
        ):
            print("  → 跳过生成（已存在）")
            result_img = Image.open(out_path).convert("RGB")
            elapsed = time.time() - t0
        else:
            stylizer = PortraitStylizer(
                condition_type=cfg["condition_type"],
                style_mode=cfg["style_mode"],
                low_vram=args.low_vram or None,
            )
            result_img = stylizer.generate(
                portrait_image=portrait,
                style_image=style,
                prompt=args.prompt,
                style_scale=cfg["style_scale"],
                controlnet_scale=cfg["controlnet_scale"],
                num_steps=args.num_steps,
                seed=args.seed,
                image_size=args.image_size,
            )
            elapsed = time.time() - t0
            result_img.save(out_path)
            del stylizer

        metrics = evaluate_single(result_img, style, portrait, args.prompt)
        metrics["name"] = cfg["name"]
        metrics["desc"] = cfg["desc"]
        metrics["time_s"] = round(elapsed, 2)
        metrics["output"] = out_path
        results.append(metrics)

        print(f"  耗时: {elapsed:.1f}s")
        print(f"  风格相似度: {metrics['style_similarity']:.4f}")
        print(f"  文本一致性: {metrics.get('text_consistency', 'N/A')}")
        print(f"  身份保持度: {metrics.get('identity_score', 'N/A')}")
        n_done = sum(
            1
            for c in configs
            if os.path.isfile(os.path.join(args.output_dir, f"{c['name']}.png"))
            and os.path.getsize(os.path.join(args.output_dir, f"{c['name']}.png")) > 0
        )
        print(f"  消融磁盘上已完成 {n_done}/{len(configs)} 组（含本次前已存在的图）")

    # 保存结果
    csv_path = os.path.join(args.output_dir, "ablation_results.csv")
    fieldnames = [
        "name", "desc", "style_similarity", "text_consistency",
        "identity_score", "time_s", "output",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r.get(k) for k in fieldnames})

    json_path = os.path.join(args.output_dir, "ablation_results.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"\n{'='*60}")
    print("消融实验汇总")
    print(f"{'='*60}")
    print(f"{'实验配置':<40} {'风格相似':>8} {'文本一致':>8} {'身份保持':>8}")
    print("-" * 72)
    for r in results:
        ss = f"{r['style_similarity']:.4f}" if r.get('style_similarity') is not None else "N/A"
        tc = f"{r['text_consistency']:.4f}" if r.get('text_consistency') is not None else "N/A"
        ids = f"{r['identity_score']:.4f}" if r.get('identity_score') is not None else "N/A"
        print(f"{r['desc']:<40} {ss:>8} {tc:>8} {ids:>8}")

    print(f"\n结果保存至: {args.output_dir}")


if __name__ == "__main__":
    main()
