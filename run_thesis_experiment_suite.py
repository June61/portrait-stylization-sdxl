# -*- coding: utf-8 -*-
"""
一键跑齐「写进论文」所需的主要数据产物（与 README 中清单一致）：

1. 批量实验 → experiment_results.csv、experiment_summary.json
2. 消融实验 → ablation_results.csv、ablation_results.json
3. 终端汇总 → summarize_experiment.py（主实验 + 消融各一次）
4. 本目录生成 THESIS_RUN_LOG.txt 记录命令与时间

用法（在 portrait_stylization 目录）::

    # 快速试跑（约 8 组主实验 + 若干消融，步数/分辨率降低，便于先打通）
    python run_thesis_experiment_suite.py --preset quick --low_vram

    # 正式出数（6 人像 × 6 风格 × Canny/Depth，默认 30 步，耗时可很长）
    python run_thesis_experiment_suite.py --preset full --low_vram

    # 只打印将要执行的命令，不运行
    python run_thesis_experiment_suite.py --preset full --dry_run

环境变量：与平时相同，建议 ``PORTRAIT_USE_LOCAL_MODELS=1``。
若未检测到 ``models/midas/dpt_large_384.pt``，主实验与消融会自动 **不包含 depth**（避免 MiDaS 联网失败）。
"""
from __future__ import annotations

import argparse
import datetime
import os
import subprocess
import sys

# 与 preprocess._midas_local_ready 一致
def _midas_weights_ready() -> bool:
    root = os.path.dirname(os.path.abspath(__file__))
    hub = os.path.join(root, "models", "midas", "MiDaS", "hubconf.py")
    pt = os.path.join(root, "models", "midas", "dpt_large_384.pt")
    return os.path.isfile(hub) and os.path.isfile(pt)


def _run(cmd: list[str], cwd: str, dry: bool) -> int:
    print("\n>>>", " ".join(cmd))
    if dry:
        return 0
    env = os.environ.copy()
    # 小显存：CLIP 放 CPU，避免 canny 跑完后占显存导致 depth 第二套 SDXL OOM
    env.setdefault("PORTRAIT_CLIP_DEVICE", "cpu")
    p = subprocess.run(cmd, cwd=cwd, env=env)
    return p.returncode


def main() -> int:
    root = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="论文用：主实验 + 消融 + 汇总")
    ap.add_argument(
        "--preset",
        choices=("quick", "full"),
        default="full",
        help="quick=2×2 人像风格、10 步、512 边长；full=全部人像×风格、30 步、默认边长",
    )
    ap.add_argument("--low_vram", action="store_true", help="传给 run_experiment / run_ablation")
    ap.add_argument(
        "--skip_existing",
        action="store_true",
        help="传给 run_experiment / run_ablation：已存在的 png 跳过扩散，仅补跑缺失部分",
    )
    ap.add_argument("--dry_run", action="store_true", help="只打印命令")
    ap.add_argument(
        "--experiment_dir",
        default="results/experiment",
        help="主实验输出目录（与 generate_thesis.py / thesis_metrics 默认一致）",
    )
    ap.add_argument(
        "--ablation_dir",
        default="results/ablation",
        help="消融输出目录",
    )
    args = ap.parse_args()

    depth_ok = _midas_weights_ready()
    conditions = ["canny", "depth"] if depth_ok else ["canny"]
    skip_depth_ab = not depth_ok

    if args.preset == "quick":
        exp_extra = [
            "--max_portraits",
            "2",
            "--max_styles",
            "2",
            "--num_steps",
            "10",
            "--image_size",
            "512",
        ]
    else:
        exp_extra = []

    portrait = os.path.join("data", "portraits", "p01_lena.jpg")
    style = os.path.join("data", "styles", "style_oil_starry_night.jpg")
    if not os.path.isfile(os.path.join(root, portrait)):
        print("错误: 未找到", portrait, "请先运行: python prepare_experiment_data.py", file=sys.stderr)
        return 1

    lines = []
    if args.dry_run:
        lines.append("=== DRY RUN：仅打印命令，未执行 ===")
    lines.append(f"开始时间: {datetime.datetime.now().isoformat()}")
    lines.append(f"MiDaS 本地权重就绪: {depth_ok} → 主实验条件: {conditions}")
    if not depth_ok:
        lines.append("提示: 将 dpt_large_384.pt 放到 models/midas/ 后重跑可包含 Depth。")

    exp_cmd = [
        sys.executable,
        "-X",
        "utf8",
        "run_experiment.py",
        "--portrait_dir",
        "data/portraits",
        "--style_dir",
        "data/styles",
        "--conditions",
        *conditions,
        "--output_dir",
        args.experiment_dir,
        *exp_extra,
    ]
    if args.low_vram:
        exp_cmd.append("--low_vram")
    if args.skip_existing:
        exp_cmd.append("--skip_existing")

    rc = _run(exp_cmd, root, args.dry_run)
    lines.append("run_experiment.py → rc=" + str(rc))
    if rc != 0:
        _write_log(root, lines, args)
        return rc

    ab_cmd = [
        sys.executable,
        "-X",
        "utf8",
        "run_ablation.py",
        "--portrait",
        portrait,
        "--style",
        style,
        "--output_dir",
        args.ablation_dir,
    ]
    if args.preset == "quick":
        ab_cmd.extend(["--num_steps", "10", "--image_size", "512"])
    if args.low_vram:
        ab_cmd.append("--low_vram")
    if args.skip_existing:
        ab_cmd.append("--skip_existing")
    if skip_depth_ab:
        ab_cmd.append("--skip_depth")

    rc = _run(ab_cmd, root, args.dry_run)
    lines.append("run_ablation.py → rc=" + str(rc))
    if rc != 0:
        _write_log(root, lines, args)
        return rc

    csv_exp = os.path.join(root, args.experiment_dir, "experiment_results.csv")
    csv_ab = os.path.join(root, args.ablation_dir, "ablation_results.csv")

    if not args.dry_run:
        if os.path.isfile(csv_exp):
            _run([sys.executable, "-X", "utf8", "summarize_experiment.py", csv_exp], root, False)
        if os.path.isfile(csv_ab):
            _run(
                [sys.executable, "-X", "utf8", "summarize_experiment.py", csv_ab, "--ablation"],
                root,
                False,
            )

    lines.append(f"主实验 CSV: {csv_exp}")
    lines.append(f"消融 CSV: {csv_ab}")
    if args.dry_run:
        lines.append("（dry_run 未生成上述文件）")
    else:
        lines.append("定性图: 从上述 output 目录选取对比图插入论文。")
        lines.append("可选: python generate_thesis.py（需已安装 python-docx，且路径与项目约定一致）")
    lines.append(f"结束时间: {datetime.datetime.now().isoformat()}")
    _write_log(root, lines, args)
    print("\n[完成] 详见 THESIS_RUN_LOG.txt" + ("（dry_run）" if args.dry_run else ""))
    return 0


def _write_log(root: str, lines: list[str], args: argparse.Namespace) -> None:
    log_path = os.path.join(root, "THESIS_RUN_LOG.txt")
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    if not args.dry_run:
        os.makedirs(os.path.join(root, "results", "thesis_paper_data"), exist_ok=True)
        readme = os.path.join(root, "results", "thesis_paper_data", "README_论文数据说明.txt")
        with open(readme, "w", encoding="utf-8") as f:
            f.write(
                "本目录由 run_thesis_experiment_suite.py 生成。\n\n"
                f"experiment/  — experiment_results.csv、experiment_summary.json、各条件子目录下的生成图\n"
                f"ablation/    — ablation_results.csv、ablation_results.json、各配置 png\n\n"
                "写入论文时请在「实验设置」中说明：人像/风格来源（见 data/SOURCES.txt）、"
                "是否使用 quick/full 预设、随机种子与超参是否与 config 一致。\n"
            )


if __name__ == "__main__":
    raise SystemExit(main())
