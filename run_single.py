"""
单张图片风格化生成脚本

用法:
    python run_single.py \
        --portrait data/portraits/face01.jpg \
        --style data/styles/oil_painting.jpg \
        --condition canny \
        --prompt "a person, oil painting style" \
        --output results/output.png
"""
import argparse
import os
import time

from PIL import Image

from pipeline import PortraitStylizer
from evaluate import evaluate_single
from config import (
    DEFAULT_PROMPT,
    DEFAULT_NEGATIVE_PROMPT,
    DEFAULT_STYLE_SCALE,
    DEFAULT_CONTROLNET_SCALE,
    DEFAULT_GUIDANCE_SCALE,
    DEFAULT_NUM_STEPS,
    DEFAULT_SEED,
    DEFAULT_IMAGE_SIZE,
    RESULT_DIR,
)


def parse_args():
    parser = argparse.ArgumentParser(description="人物照片多风格生成 - 单张模式")
    parser.add_argument("--portrait", required=True, help="人物照片路径")
    parser.add_argument("--style", required=True, help="风格参考图路径")
    parser.add_argument("--condition", default="canny", choices=["canny", "depth"],
                        help="ControlNet 条件类型")
    parser.add_argument("--style_mode", default="style_only",
                        choices=["style_only", "style_layout", "full"],
                        help="InstantStyle 风格注入模式")
    parser.add_argument("--prompt", default=DEFAULT_PROMPT, help="文本提示词")
    parser.add_argument("--negative_prompt", default=DEFAULT_NEGATIVE_PROMPT)
    parser.add_argument("--style_scale", type=float, default=DEFAULT_STYLE_SCALE)
    parser.add_argument("--controlnet_scale", type=float, default=DEFAULT_CONTROLNET_SCALE)
    parser.add_argument("--guidance_scale", type=float, default=DEFAULT_GUIDANCE_SCALE)
    parser.add_argument("--num_steps", type=int, default=DEFAULT_NUM_STEPS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--output", default=None, help="输出路径（默认自动命名）")
    parser.add_argument("--eval", action="store_true", help="生成后进行质量评估")
    parser.add_argument("--image_size", type=int, default=DEFAULT_IMAGE_SIZE,
                        help="生成边长（建议 1024；显存不足可试 768 或 512）")
    parser.add_argument("--low_vram", action="store_true",
                        help="低显存模式（CUDA 下启用 model CPU offload，较慢）")
    return parser.parse_args()


def main():
    args = parse_args()

    stylizer = PortraitStylizer(
        condition_type=args.condition,
        style_mode=args.style_mode,
        low_vram=args.low_vram or None,
    )

    print(f"\n正在生成...")
    print(f"  人物: {args.portrait}")
    print(f"  风格: {args.style}")
    print(f"  条件: {args.condition}")
    print(f"  提示: {args.prompt}")

    t0 = time.time()
    result = stylizer.generate(
        portrait_path=args.portrait,
        style_path=args.style,
        prompt=args.prompt,
        negative_prompt=args.negative_prompt,
        style_scale=args.style_scale,
        controlnet_scale=args.controlnet_scale,
        guidance_scale=args.guidance_scale,
        num_steps=args.num_steps,
        seed=args.seed,
        image_size=args.image_size,
    )
    elapsed = time.time() - t0

    if args.output is None:
        os.makedirs(RESULT_DIR, exist_ok=True)
        p_name = os.path.splitext(os.path.basename(args.portrait))[0]
        s_name = os.path.splitext(os.path.basename(args.style))[0]
        args.output = os.path.join(
            RESULT_DIR, f"{p_name}_{s_name}_{args.condition}.png"
        )

    out_dir = os.path.dirname(os.path.abspath(args.output))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    result.save(args.output)
    print(f"\n生成完成 ({elapsed:.1f}s): {args.output}")

    if args.eval:
        print("\n── 质量评估 ──")
        portrait = Image.open(args.portrait).convert("RGB")
        style = Image.open(args.style).convert("RGB")
        metrics = evaluate_single(result, style, portrait, args.prompt)
        for k, v in metrics.items():
            print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
