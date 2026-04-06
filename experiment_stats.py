# -*- coding: utf-8 -*-
"""
从 experiment_results.csv 或内存中的结果行，计算按条件的均值；
支持按人像文件名子集（如去掉戴口罩测试图 p05）对比全体平均。

run_experiment.py、repair_p06_canny.py 写 experiment_summary.json 时共用此模块。
"""
from __future__ import annotations

import csv
import json
import os
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set

METRICS = ("style_similarity", "text_consistency", "identity_score")

# 论文中「戴口罩/遮挡脸」测试人像，默认从「非遮挡子集」均值中排除
DEFAULT_MASK_SUBSET_BASENAMES = ("p05_mask_white.jpg",)


def portrait_basename(portrait_path: str) -> str:
    if not portrait_path:
        return ""
    return os.path.basename(portrait_path.replace("/", os.sep))


def _float_cell(v: Any) -> Optional[float]:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def aggregate_metrics(rows: Iterable[dict]) -> Dict[str, Any]:
    """对行列表计算各指标均值及有效样本数。"""
    rows = list(rows)
    out: Dict[str, Any] = {}
    for metric in METRICS:
        vals = []
        for r in rows:
            fv = _float_cell(r.get(metric))
            if fv is not None:
                vals.append(fv)
        out[f"n_{metric}"] = len(vals)
        out[f"avg_{metric}"] = (sum(vals) / len(vals)) if vals else None
    out["row_count"] = len(rows)
    return out


def filter_rows(
    rows: Iterable[dict],
    condition: Optional[str] = None,
    exclude_portrait_basenames: Optional[Set[str]] = None,
    only_portrait_basenames: Optional[Set[str]] = None,
) -> List[dict]:
    exclude_portrait_basenames = exclude_portrait_basenames or set()
    only_portrait_basenames = only_portrait_basenames or set()
    out: List[dict] = []
    for r in rows:
        if condition is not None and r.get("condition") != condition:
            continue
        base = portrait_basename(r.get("portrait") or "")
        if base in exclude_portrait_basenames:
            continue
        if only_portrait_basenames and base not in only_portrait_basenames:
            continue
        out.append(r)
    return out


def build_experiment_summary_dict(
    rows: Sequence[dict],
    mask_portrait_basenames: Sequence[str] = DEFAULT_MASK_SUBSET_BASENAMES,
) -> Dict[str, Any]:
    """
    生成写入 experiment_summary.json 的字典。

    - canny / depth：与历史一致，仅含 avg_*（全体平均，含 p05）
    - subset_comparison：同一条件下「去掉 mask 人像」与「仅 mask 人像」的均值对比
    """
    rows_list = list(rows)
    mask_set = set(mask_portrait_basenames)
    summary: Dict[str, Any] = {}

    for cond in ("canny", "depth"):
        cond_rows = filter_rows(rows_list, condition=cond)
        if not cond_rows:
            continue
        agg = aggregate_metrics(cond_rows)
        summary[cond] = {f"avg_{m}": agg[f"avg_{m}"] for m in METRICS}

    subset_block: Dict[str, Any] = {
        "description": (
            "全体平均（canny/depth）包含所有人像；"
            "without_excluded 为去掉下列人像后的平均；only_excluded 为仅这些人像的平均。"
        ),
        "excluded_portrait_basenames": list(mask_set),
    }
    for cond in ("canny", "depth"):
        cond_all = filter_rows(rows_list, condition=cond)
        if not cond_all:
            continue
        without = filter_rows(rows_list, condition=cond, exclude_portrait_basenames=mask_set)
        only_mask = filter_rows(rows_list, condition=cond, only_portrait_basenames=mask_set)
        subset_block[cond] = {
            "all": aggregate_metrics(cond_all),
            "without_excluded": aggregate_metrics(without),
            "only_excluded": aggregate_metrics(only_mask),
        }
    summary["subset_comparison"] = subset_block
    return summary


def load_csv_rows(path: str) -> List[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_experiment_summary_json(rows: Sequence[dict], json_path: str) -> None:
    summary = build_experiment_summary_dict(rows)
    os.makedirs(os.path.dirname(os.path.abspath(json_path)), exist_ok=True)
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)


def print_subset_table(rows: Sequence[dict], mask_basenames: Sequence[str] = DEFAULT_MASK_SUBSET_BASENAMES) -> None:
    """命令行打印对比表。"""
    s = build_experiment_summary_dict(rows, mask_portrait_basenames=mask_basenames)
    sc = s.get("subset_comparison", {})
    print("excluded_portrait_basenames:", sc.get("excluded_portrait_basenames"))
    for cond in ("canny", "depth"):
        if cond not in sc:
            continue
        blk = sc[cond]
        print(f"\n=== {cond.upper()} ===")
        for name, key in (
            ("全体（含口罩测试图）", "all"),
            ("去掉 excluded 人像后", "without_excluded"),
            ("仅 excluded 人像", "only_excluded"),
        ):
            a = blk.get(key, {})
            print(f"  [{name}] 行数={a.get('row_count')}  "
                  f"style={a.get('avg_style_similarity')} (n={a.get('n_style_similarity')})  "
                  f"text={a.get('avg_text_consistency')} (n={a.get('n_text_consistency')})  "
                  f"id={a.get('avg_identity_score')} (n={a.get('n_identity_score')})")


if __name__ == "__main__":
    import argparse
    import sys

    p = argparse.ArgumentParser(description="从 CSV 打印全体/去 p05/仅 p05 的指标对比")
    p.add_argument("csv", nargs="?", default="results/experiment/experiment_results.csv", help="experiment_results.csv 路径")
    p.add_argument(
        "--exclude",
        nargs="*",
        default=list(DEFAULT_MASK_SUBSET_BASENAMES),
        help="要从「无遮挡子集」中排除的人像文件名（默认 p05_mask_white.jpg）",
    )
    args = p.parse_args()
    root = os.path.dirname(os.path.abspath(__file__))
    csv_path = args.csv if os.path.isabs(args.csv) else os.path.join(root, args.csv)
    if not os.path.isfile(csv_path):
        print("文件不存在:", csv_path, file=sys.stderr)
        sys.exit(1)
    print_subset_table(load_csv_rows(csv_path), mask_basenames=tuple(args.exclude))
