# -*- coding: utf-8 -*-
"""
根据 run_experiment.py 输出的 experiment_results.csv 汇总统计量，
便于填入毕业论文表 4-2（按风格）、表 4-3（按 Canny/Depth）等。

用法:
    python summarize_experiment.py results/experiment/experiment_results.csv

也可指定消融结果:
    python summarize_experiment.py results/ablation/ablation_results.csv --ablation
"""
from __future__ import annotations

import argparse
import csv
import os
import statistics
from collections import defaultdict
from typing import Dict, List, Optional


METRICS = ("style_similarity", "text_consistency", "identity_score")


def _mean(vals: List[float]) -> Optional[float]:
    return float(statistics.mean(vals)) if vals else None


def load_rows(path: str) -> List[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def summarize_experiment(rows: List[dict]) -> None:
    by_condition: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    by_style: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))

    for r in rows:
        cond = r.get("condition") or ""
        style_key = os.path.splitext(os.path.basename(r.get("style") or ""))[0]
        for m in METRICS:
            v = r.get(m)
            if v is None or v == "":
                continue
            try:
                fv = float(v)
            except ValueError:
                continue
            by_condition[cond][m].append(fv)
            if style_key:
                by_style[style_key][m].append(fv)

    print("=== 按 ControlNet 条件（表 4-3 类） ===")
    print(f"{'条件':<12} {'风格相似↑':>12} {'文本一致↑':>12} {'身份保持↑':>12} {'n':>6}")
    for cond in sorted(by_condition.keys()):
        g = by_condition[cond]
        ss, tc, ids = (_mean(g.get(m, [])) for m in METRICS)
        n = len(g.get("style_similarity", []))
        def fmt(x):
            return f"{x:.4f}" if x is not None else "N/A"
        print(f"{cond:<12} {fmt(ss):>12} {fmt(tc):>12} {fmt(ids):>12} {n:>6}")

    if by_style:
        print("\n=== 按风格参考图文件名（表 4-2 类，按 basename 分组） ===")
        print(f"{'风格图':<24} {'风格相似↑':>12} {'文本一致↑':>12} {'身份保持↑':>12} {'n':>6}")
        for sk in sorted(by_style.keys()):
            g = by_style[sk]
            ss, tc, ids = (_mean(g.get(m, [])) for m in METRICS)
            n = len(g.get("style_similarity", []))
            def fmt(x):
                return f"{x:.4f}" if x is not None else "N/A"
            print(f"{sk[:24]:<24} {fmt(ss):>12} {fmt(tc):>12} {fmt(ids):>12} {n:>6}")

        all_vals: Dict[str, List[float]] = defaultdict(list)
        for r in rows:
            for m in METRICS:
                v = r.get(m)
                if v is None or v == "":
                    continue
                try:
                    all_vals[m].append(float(v))
                except ValueError:
                    pass
        print("\n=== 全局平均（所有样本） ===")
        for m in METRICS:
            mm = _mean(all_vals.get(m, []))
            print(f"  avg_{m}: {mm:.4f}" if mm is not None else f"  avg_{m}: N/A")


def summarize_ablation(rows: List[dict]) -> None:
    print("=== 消融实验（对应表 4-4） ===")
    print(f"{'配置':<36} {'风格相似↑':>10} {'文本一致↑':>10} {'身份保持↑':>10}")
    for r in rows:
        desc = (r.get("desc") or r.get("name") or "")[:36]
        def fmt(key):
            v = r.get(key)
            if v is None or v == "":
                return "N/A"
            try:
                return f"{float(v):.4f}"
            except ValueError:
                return "N/A"
        print(f"{desc:<36} {fmt('style_similarity'):>10} {fmt('text_consistency'):>10} {fmt('identity_score'):>10}")


def main():
    p = argparse.ArgumentParser(description="汇总实验 CSV，便于填写论文表格")
    p.add_argument("csv_path", help="experiment_results.csv 或 ablation_results.csv 路径")
    p.add_argument("--ablation", action="store_true", help="按消融格式解析（name/desc 行）")
    args = p.parse_args()

    rows = load_rows(args.csv_path)
    if not rows:
        print("CSV 为空或不存在数据行")
        return

    if args.ablation or ("name" in rows[0] and "desc" in rows[0] and "condition" not in rows[0]):
        summarize_ablation(rows)
    else:
        summarize_experiment(rows)


if __name__ == "__main__":
    main()
