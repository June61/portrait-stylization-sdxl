# -*- coding: utf-8 -*-
"""
从 run_experiment.py / run_ablation.py 输出的 CSV 汇总第四章表格数据，
供 generate_thesis.py 写入 Word。

表 4-2：仅 Canny 条件，按风格参考图 basename 分组（与 data/styles 中公开示例图对应）。
表 4-3：Canny vs Depth 全体样本均值。
表 4-3 附：全体 vs 排除遮挡测试人像（默认 p05）的全局均值（experiment_summary.json 的 subset_comparison）。
表 4-4：消融实验（与 run_ablation.py 中 name 字段对应）。
"""
from __future__ import annotations

import csv
import json
import os
import statistics
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

METRICS = ("style_similarity", "text_consistency", "identity_score")

# 风格文件名（无扩展名）→ 论文章节用语（与 4.3.1 表述一致）
STYLE_FILE_TO_LABEL: Dict[str, str] = {
    "style_oil_starry_night": "油画",
    "style_colorful_butterfly": "水彩",
    "style_texture_baboon": "卡通",
    "style_mosaic_blox": "动漫",
    "style_still_life_fruits": "版画",
    "style_scene_building": "3D渲染",
}

ABLATION_ORDER: List[Tuple[str, str]] = [
    ("完整方法", "full_method_canny"),
    ("完整方法(Depth条件)", "full_method_depth"),
    ("去除风格解耦(full IP-Adapter)", "no_decouple_canny"),
    ("风格+布局层", "style_layout_canny"),
    ("去除ControlNet", "no_controlnet"),
    ("仅ControlNet(无风格注入)", "controlnet_only_canny"),
]


def _mean(vals: List[float]) -> Optional[float]:
    return float(statistics.mean(vals)) if vals else None


def _fmt(x: Optional[float], digits: int = 2) -> str:
    if x is None:
        return "—"
    return f"{x:.{digits}f}"


def _float_cell(v: Any) -> Optional[float]:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _load_csv(path: str) -> List[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _first_existing(project_root: str, rels: Tuple[str, ...]) -> Optional[str]:
    for rel in rels:
        p = os.path.join(project_root, rel)
        if os.path.isfile(p):
            return p
    return None


def build_chapter4_tables(project_root: str) -> Optional[Dict[str, Any]]:
    exp_path = _first_existing(
        project_root,
        (
            os.path.join("results", "experiment", "experiment_results.csv"),
            os.path.join("results", "thesis_paper_data", "experiment", "experiment_results.csv"),
        ),
    )
    if not exp_path:
        return None
    rows = _load_csv(exp_path)
    if not rows:
        return None

    canny_rows = [r for r in rows if (r.get("condition") or "").lower() == "canny"]
    depth_rows = [r for r in rows if (r.get("condition") or "").lower() == "depth"]

    # 表 4-2：Canny，按风格
    by_style: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
    for r in canny_rows:
        sk = os.path.splitext(os.path.basename(r.get("style") or ""))[0]
        for m in METRICS:
            fv = _float_cell(r.get(m))
            if fv is not None:
                by_style[sk][m].append(fv)

    ordered_styles = sorted(by_style.keys(), key=lambda k: STYLE_FILE_TO_LABEL.get(k, k))
    table42: List[Tuple[str, str, str, str]] = []
    for sk in ordered_styles:
        g = by_style[sk]
        label = STYLE_FILE_TO_LABEL.get(sk, sk)
        ss, tc, ids = (_mean(g.get(m, [])) for m in METRICS)
        table42.append((label, _fmt(ss), _fmt(tc), _fmt(ids)))

    all_canny = defaultdict(list)
    for r in canny_rows:
        for m in METRICS:
            fv = _float_cell(r.get(m))
            if fv is not None:
                all_canny[m].append(fv)
    avg_row = (
        "平均",
        _fmt(_mean(all_canny["style_similarity"])),
        _fmt(_mean(all_canny["text_consistency"])),
        _fmt(_mean(all_canny["identity_score"])),
    )
    table42.append(avg_row)

    # 表 4-3
    def cond_means(cond_rows: List[dict]) -> Tuple[Optional[float], Optional[float], Optional[float]]:
        acc = defaultdict(list)
        for r in cond_rows:
            for m in METRICS:
                fv = _float_cell(r.get(m))
                if fv is not None:
                    acc[m].append(fv)
        return tuple(_mean(acc[m]) for m in METRICS)  # type: ignore

    c_ss, c_tc, c_id = cond_means(canny_rows)
    d_ss, d_tc, d_id = cond_means(depth_rows)

    def diff(a: Optional[float], b: Optional[float]) -> Optional[float]:
        if a is None or b is None:
            return None
        return b - a

    def _fd(x: Optional[float]) -> str:
        if x is None:
            return "—"
        return f"{x:+.2f}"

    table43: List[Tuple[str, str, str, str]] = [
        ("Canny边缘", _fmt(c_ss), _fmt(c_tc), _fmt(c_id)),
        ("Depth深度", _fmt(d_ss), _fmt(d_tc), _fmt(d_id)),
        (
            "差异(Depth−Canny)",
            _fd(diff(c_ss, d_ss)),
            _fd(diff(c_tc, d_tc)),
            _fd(diff(c_id, d_id)),
        ),
    ]

    n_p = len({os.path.basename(r.get("portrait") or "") for r in rows if r.get("portrait")})
    n_s = len({os.path.splitext(os.path.basename(r.get("style") or ""))[0] for r in rows if r.get("style")})
    n_c = len({r.get("condition") for r in rows if r.get("condition")})
    total = len(rows)

    dataset_blurb = (
        f"人物照片与风格参考图来自公开可复现示例（OpenCV、InsightFace 测试图等），"
        f"本批实验共使用约 {n_p} 张人物图、{n_s} 张风格参考图，"
        f"在 Canny 与 Depth 两种 ControlNet 条件下各生成 {total // max(n_c, 1)} 组配对结果，"
        f"合计 {total} 组；定量指标由脚本批量计算后汇总于表 4-2、表 4-3。"
    )

    # 表 4-4 消融
    table44: Optional[List[Tuple[str, str, str, str, bool]]] = None
    ab_path = _first_existing(
        project_root,
        (
            os.path.join("results", "ablation", "ablation_results.csv"),
            os.path.join("results", "thesis_paper_data", "ablation", "ablation_results.csv"),
        ),
    )
    if ab_path:
        ab_rows = {r.get("name"): r for r in _load_csv(ab_path)}
        table44 = []
        for label, key in ABLATION_ORDER:
            r = ab_rows.get(key)
            if not r:
                continue
            ss = _float_cell(r.get("style_similarity"))
            tc = _float_cell(r.get("text_consistency"))
            ids = _float_cell(r.get("identity_score"))
            bold = key in ("full_method_canny", "full_method_depth")
            table44.append((label, _fmt(ss), _fmt(tc), _fmt(ids), bold))

    # 表 4-3 附：全体 vs 排除遮挡测试人像（默认 p05）的全局均值（折中补充，不重复表 4-2）
    table43_sup: Optional[List[Tuple[str, str, str, str, str]]] = None
    table43_sup_note: str = ""
    summary_json = os.path.join(os.path.dirname(exp_path), "experiment_summary.json")
    sc: Optional[dict] = None
    if os.path.isfile(summary_json):
        try:
            with open(summary_json, encoding="utf-8") as jf:
                sc = json.load(jf).get("subset_comparison")
        except (OSError, json.JSONDecodeError):
            sc = None
    if sc is None:
        try:
            from experiment_stats import build_experiment_summary_dict

            sc = build_experiment_summary_dict(rows).get("subset_comparison")
        except Exception:
            sc = None
    if sc and sc.get("canny") and sc.get("depth"):
        ex_list = sc.get("excluded_portrait_basenames") or []
        ex_str = "、".join(ex_list) if ex_list else "见 experiment_summary.json"
        table43_sup_note = (
            f"排除对象为遮挡测试人像（{ex_str}）。"
            "身份保持度在该类样本上常因检测失败而无有效值，故排除前后身份列均值可能相同。"
        )
        cond_labels = {"canny": "Canny边缘", "depth": "Depth深度"}
        table43_sup = []
        for cond_key, cond_zh in cond_labels.items():
            blk = sc.get(cond_key) or {}
            for scope_key, scope_zh in (
                ("all", "全体样本"),
                ("without_excluded", "排除上述人像后"),
            ):
                a = blk.get(scope_key) or {}
                table43_sup.append(
                    (
                        cond_zh,
                        scope_zh,
                        _fmt(_float_cell(a.get("avg_style_similarity"))),
                        _fmt(_float_cell(a.get("avg_text_consistency"))),
                        _fmt(_float_cell(a.get("avg_identity_score"))),
                    )
                )

    return {
        "table42": table42,
        "table43": table43,
        "table44": table44,
        "table43_sup": table43_sup,
        "table43_sup_note": table43_sup_note,
        "dataset_blurb": dataset_blurb,
        "caption42_suffix": "（Canny 条件；数据由 run_experiment.py 实测）",
        "caption43_suffix": "（数据由 run_experiment.py 实测）",
        "caption44_suffix": "（数据由 run_ablation.py 实测）" if table44 else "",
    }
