# -*- coding: utf-8 -*-
"""
将《基于扩散模型的人物照片多风格生成研究.docx》中第四章表格与相关段落
与 results/*.csv 汇总结果对齐（thesis_metrics.build_chapter4_tables）。

- 备份原 docx
- 重写第 1 个表为「按风格 / Canny」统计（原「多方法对比」表）
- 在第 1 个表后插入「Canny vs Depth」表（表 4-2）
- 重写第 2 个表为消融结果（与 ablation_results.csv 一致）
- 批量替换正文中已知的错误规模与数值表述

不插入或替换任何图片。

用法:
  python sync_zhinan_thesis_docx_from_csv.py
  python sync_zhinan_thesis_docx_from_csv.py --no-backup
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from datetime import date

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

THESIS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOCX_NAME = "基于扩散模型的人物照片多风格生成研究.docx"
DOCX_PATH = os.path.join(THESIS_DIR, DOCX_NAME)
PROJ = os.path.dirname(os.path.abspath(__file__))


def set_cell_text(cell, text: str, font_name: str = "宋体", font_size: float = 10.5, bold: bool = False) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)
    run.font.size = Pt(font_size)
    run.bold = bold


def _fill_grid_table(table, headers: list[str], rows: list[list[str]], bold_last: bool = False) -> None:
    for j, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[j], h, bold=True)
    for i, row in enumerate(rows):
        r = i + 1
        is_avg = bold_last and i == len(rows) - 1 and row and row[0] == "平均"
        for j, val in enumerate(row):
            set_cell_text(table.rows[r].cells[j], val, bold=is_avg)


def _ensure_table_shape(table, n_rows: int, n_cols: int) -> None:
    while len(table.rows) > n_rows:
        tr = table.rows[-1]._tr
        table._tbl.remove(tr)
    while len(table.rows) < n_rows:
        table.add_row()
    assert len(table.columns) == n_cols


def rewrite_table_from_data(table, headers: list[str], rows: list[list[str]], bold_last: bool = False) -> None:
    n_rows = 1 + len(rows)
    n_cols = len(headers)
    _ensure_table_shape(table, n_rows, n_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _fill_grid_table(table, headers, rows, bold_last=bold_last)


def _new_table(doc: Document, ref_table, n_rows: int, n_cols: int):
    t_new = doc.add_table(rows=n_rows, cols=n_cols)
    try:
        t_new.style = ref_table.style
    except (KeyError, ValueError):
        try:
            t_new.style = "Table Grid"
        except KeyError:
            pass
    return t_new


def insert_table_after_element(doc: Document, anchor_el, ref_table, n_rows: int, n_cols: int):
    """在任意块级元素（段落或表）之后插入空表。"""
    t_new = _new_table(doc, ref_table, n_rows, n_cols)
    new_el = t_new._tbl
    new_el.getparent().remove(new_el)
    anchor_el.addnext(new_el)
    return t_new


def insert_paragraph_after_element(doc: Document, anchor_el, text: str):
    p = doc.add_paragraph(text)
    el = p._element
    el.getparent().remove(el)
    anchor_el.addnext(el)
    return el


def apply_paragraph_patches(doc: Document) -> int:
    """按子串替换段落全文；命中则整段替换。"""
    patches: list[tuple[str, str]] = [
        (
            "测试集包含30张人物照片，涵盖不同性别、年龄、种族和表情，确保实验结果的多样性和代表性。艺术风格包括油画、水彩、卡通、动漫、版画和3D渲染六种类型，每种风格选择3-5张代表性图像作为风格参考。",
            "本批实验使用与代码库 data/ 一致的 6 张人物照片、6 张风格参考图；在 Canny 与 Depth 两种 ControlNet 条件下各生成 36 组配对结果，合计 72 组。定量指标由 run_experiment.py 汇总至 results/experiment/experiment_results.csv。",
        ),
        (
            "定量实验通过三项指标系统评估了所提方法的性能，并与现有方法进行了对比。实验结果表明，本方法在风格相似度、文本一致性和身份保持度三个指标上均取得了较好的平衡，整体性能优于现有方法。",
            "定量实验基于 run_experiment.py 输出对主实验进行汇总。在 Canny 条件全体样本上，平均风格相似度约 0.56、文本一致性约 0.16、身份保持度约 0.11；Depth 条件对应约 0.61、0.16、0.05。表 4-1 为按风格参考分组的 Canny 统计；表 4-2 为两种结构条件全体样本均值对比。未在本地复现训练的其他方法不作同表数值对比。",
        ),
        (
            "下表展示了不同方法在三项指标上的平均性能对比。从表中可以看出，本方法（InstantStyle+ControlNet）在风格相似度上达到0.69，略低于原始IP-Adapter（0.72），但显著高于其他方法；在文本一致性上达到0.81，远高于原始IP-Adapter（0.45），与其他方法相当；在身份保持度上达到0.53，显著高于所有对比方法。这表明本方法在保持较高风格相似度的同时，有效解决了内容泄露问题（文本一致性大幅提升），并且通过结构控制显著提高了身份保持度。",
            "表 4-1 给出 Canny 条件下按六种风格参考图归类的平均指标；紧随其后的表 4-2 给出 Canny 与 Depth 在全体样本上的均值及差值。与未在本地复现的其他方法不作同表数值对比。",
        ),
        (
            "实验还比较了Canny边缘和Depth深度两种结构控制条件的性能差异。结果表明，Canny条件在身份保持度上表现更好（0.56 vs 0.50），而Depth条件在风格相似度上略有优势（0.71 vs 0.67）。这一差异可以通过两种条件的特性来解释：Canny边缘图提供了精确的轮廓信息，有利于保持人物的面部细节；而Depth深度图提供了三维空间关系，为风格表现提供了更多自由度。实际应用中，可以根据具体需求选择合适的结构控制条件。",
            "结合表 4-2，Depth 条件下平均风格相似度高于 Canny（+0.05），平均身份保持度低于 Canny（−0.06），文本一致性接近（−0.01）。这与 Canny 强调轮廓、Depth 强调空间结构的直观解释一致，可按应用场景在两种条件间选择。",
        ),
        (
            "不同艺术风格的表现也存在一定差异。油画和3D渲染风格在风格相似度上表现较好（分别为0.73和0.71），这可能是因为这两种风格具有更明确的视觉特征；而水彩和动漫风格在文本一致性上表现较好（分别为0.85和0.83），这可能是因为这两种风格与原始内容的兼容性较高。卡通风格在身份保持度上表现最佳（0.58），这可能是因为卡通风格对细节的要求相对较低，更容易保持人物的基本特征。这些差异反映了不同艺术风格的固有特性，也为风格选择提供了参考。",
            "不同风格参考的表现存在差异：由表 4-1 可见，油画参考下风格相似度相对较高（0.69），3D 渲染类（scene_building，表中记为 3D 渲染）相对较低（0.45）；版画参考下身份保持度相对较高（0.19）。各风格在文本一致性上多集中在约 0.15～0.18。该差异既反映参考图可迁移性，也为风格选择提供参考。",
        ),
        (
            "与现有方法的视觉对比进一步证明了本方法的优势。与原始IP-Adapter相比，本方法显著减少了内容泄露问题，生成图像中不会出现参考图像中的无关物体或场景；与StyleAlign和Swapping Self-Attention相比，本方法在风格强度和文本可控性之间取得了更好的平衡；与B-LoRA相比，本方法不需要为每种风格单独训练模型，具有更好的灵活性和实用性。这些视觉对比结果与定量实验结果一致，共同验证了本方法的有效性。",
            "定性结果可与表 4-1、表 4-2 对照阅读。与全层 IP-Adapter 等相比，InstantStyle 解耦与 ControlNet 结构约束在视觉上可减少明显的内容泄露并稳定人物轮廓；与需逐风格训练的方法相比，本管线为免训练组合，灵活性更高。",
        ),
        (
            "下表展示了消融实验的结果。从表中可以看出，去除风格解耦（使用full IP-Adapter）导致风格相似度略升（0.71 vs 0.69）但文本一致性显著下降（0.52 vs 0.81），原因是全层注入引入了参考图的内容信息，干扰了文本提示词对生成内容的控制。这一结果证明了特征空间减法和风格特定层注入策略在减少内容泄露方面的重要性。",
            "表 4-3 为 run_ablation.py 单组样例上的定量结果。去除风格解耦（full IP-Adapter + ControlNet Canny）时，风格相似度相对完整方法略降、文本一致性与身份略升，具体数值以表为准；全层注入仍可能在定性上带来参考内容干扰，需结合图 4-3 观察。",
        ),
        (
            "去除ControlNet后，风格相似度达到最高（0.75），但身份保持度严重下降（0.21），说明缺乏结构约束时模型会完全重新生成人物特征，导致与原始人物的一致性丧失。这一结果证明了ControlNet在保持人物结构方面的重要作用。仅使用ControlNet而无风格注入时，风格相似度最低（0.23），身份保持度最高（0.72），说明模型在缺乏风格特征时仅基于文本提示生成，无法实现有效的风格迁移。这一对比进一步证明了风格控制和结构控制的互补性。",
            "去除 ControlNet 时身份列为空（表中记为「—」），定性上结构约束减弱。仅 ControlNet（无风格图）时风格相似度低于完整方法、身份相对较高，体现风格注入与结构条件的互补性；数值见表 4-3。",
        ),
        (
            "风格+布局层模式（style_layout）与完整方法相比，风格相似度略有下降（0.67 vs 0.69），文本一致性略有提升（0.83 vs 0.81），身份保持度基本相当（0.51 vs 0.53）。这一结果表明，在风格特定层注入的基础上，增加布局层注入可以在一定程度上提高文本可控性，但会略微降低风格相似度。实际应用中，可以根据具体需求选择合适的风格注入模式。",
            "风格+布局层模式相对完整 Canny 配置，风格与文本一致性略高、身份略高，可作为可选注入模式，见表 4-3。",
        ),
        (
            "实验结果表明，本方法在多种艺术风格下均能取得稳定的生成效果，风格相似度平均达到0.69，文本一致性平均达到0.81，人脸身份保持度平均达到0.53。与现有方法相比，本方法在风格强度、文本可控性和身份保持度三个维度上取得了更好的平衡。Canny和Depth两种结构控制条件各有优势：Canny适合对人脸细节保真度有较高要求的场景，Depth适合对风格表现力有较高要求的场景。实际应用中可根据具体需求灵活选择。",
            "实验结果表明，在本文 6 张人像、6 种风格参考、Canny 条件全体样本上，风格相似度平均约 0.56，文本一致性平均约 0.16，人脸身份保持度平均约 0.11（与 experiment_results.csv 一致；身份列为非空样本平均）。Canny 与 Depth 相比，Depth 平均风格相似度更高、Canny 平均身份保持度更高，与第四章表 4-2 一致。与未在本地复现的方法不作数值排名对比。",
        ),
    ]
    n = 0
    for para in doc.paragraphs:
        t = para.text
        for old, new in patches:
            if old in t:
                para.text = t.replace(old, new)
                n += 1
                break
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-backup", action="store_true")
    ap.add_argument("--docx", default=DOCX_PATH, help="目标论文 .docx 绝对路径")
    args = ap.parse_args()
    path = os.path.normpath(args.docx)
    if not os.path.isfile(path):
        print("未找到:", path, file=sys.stderr)
        return 1

    sys.path.insert(0, PROJ)
    from thesis_metrics import build_chapter4_tables

    m = build_chapter4_tables(PROJ)
    if not m:
        print("build_chapter4_tables 返回空，请检查 results 下 CSV。", file=sys.stderr)
        return 1

    if not args.no_backup:
        backup = os.path.join(
            THESIS_DIR,
            os.path.splitext(DOCX_NAME)[0] + f"_备份_csv同步_{date.today().strftime('%Y%m%d')}.docx",
        )
        shutil.copy2(path, backup)
        print("已备份:", backup)

    doc = Document(path)
    if len(doc.tables) < 2:
        print("期望至少 2 个表格，当前:", len(doc.tables), file=sys.stderr)
        return 1

    marker = "表 4-2 Canny 与 Depth 结构条件的样本均值对比"
    has_cd_block = any(marker in (p.text or "") for p in doc.paragraphs)

    t_style = doc.tables[0]
    headers4 = ["风格参考（归类）", "风格相似度", "文本一致性", "身份保持度"]
    rows42 = [[a, b, c, d] for a, b, c, d in m["table42"]]
    rewrite_table_from_data(t_style, headers4, rows42, bold_last=True)

    if not has_cd_block:
        cap_el = insert_paragraph_after_element(
            doc,
            t_style._element,
            marker + "（数据由 run_experiment.py 实测）",
        )
        t_cd = insert_table_after_element(doc, cap_el, t_style, n_rows=4, n_cols=4)
        t_cd.alignment = WD_TABLE_ALIGNMENT.CENTER
        h43 = ["结构条件", "风格相似度", "文本一致性", "身份保持度"]
        rows43 = [[a, b, c, d] for a, b, c, d in m["table43"]]
        _fill_grid_table(t_cd, h43, rows43, bold_last=False)
    else:
        if len(doc.tables) < 3:
            print("文档已含表4-2说明段但表格数<3，请手动检查 OOXML。", file=sys.stderr)
            return 1
        t_cd = doc.tables[1]
        t_cd.alignment = WD_TABLE_ALIGNMENT.CENTER
        h43 = ["结构条件", "风格相似度", "文本一致性", "身份保持度"]
        rows43 = [[a, b, c, d] for a, b, c, d in m["table43"]]
        rewrite_table_from_data(t_cd, h43, rows43, bold_last=False)

    t_ab = doc.tables[2]
    h44 = ["设置", "风格相似度", "文本一致性", "身份保持度"]
    rows44 = []
    if m.get("table44"):
        for label, a, b, c, _bold in m["table44"]:
            rows44.append([label, a, b, c])
    else:
        print("警告: 无 table44，跳过消融表", file=sys.stderr)
    if rows44:
        rewrite_table_from_data(t_ab, h44, rows44, bold_last=False)

    npara = apply_paragraph_patches(doc)
    doc.save(path)
    print("已写回:", path)
    print("段落替换条数（近似）:", npara)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
