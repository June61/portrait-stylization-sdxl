# -*- coding: utf-8 -*-
"""
毕业论文.docx: 用静态目录替换占位说明；完善表4-2~4-4 题注；3.6 节应用 Heading2 样式（与 3.1~3.5 一致）。
备份后原地写回。
"""
from __future__ import annotations

import os
import shutil
import zipfile
from datetime import date

THESIS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOCX = os.path.join(THESIS_DIR, "毕业论文.docx")


def _xml_escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _p_toc_line(text: str, indent: int = 0) -> str:
    pad = "　　" * indent
    return (
        "<w:p><w:pPr><w:spacing w:after=\"40\" w:line=\"300\" w:lineRule=\"auto\"/>"
        "<w:jc w:val=\"left\"/></w:pPr><w:r><w:rPr>"
        '<w:rFonts w:ascii="宋体" w:hAnsi="宋体" w:eastAsia="宋体"/>'
        '<w:sz w:val="24"/></w:rPr>'
        f'<w:t xml:space="preserve">{_xml_escape(pad + text)}</w:t></w:r></w:p>'
    )


def _p_toc_note() -> str:
    return _p_toc_line(
        "（以下为据正文生成的静态目录，无页码；定稿请在 Word 中使用「引用 → 目录 → 自动目录」更新域。）",
        0,
    )


def build_static_toc() -> str:
    rows = [
        (0, "摘  要"),
        (0, "Abstract"),
        (0, "第一章 绪论"),
        (1, "1.1 研究背景与意义"),
        (1, "1.2 国内外研究现状"),
        (2, "1.2.1 扩散模型的发展"),
        (2, "1.2.2 风格迁移技术演进"),
        (2, "1.2.3 可控图像生成研究"),
        (1, "1.3 本文主要研究内容与创新点"),
        (1, "1.4 论文组织结构"),
        (0, "第二章 相关技术综述"),
        (1, "2.1 扩散模型基础"),
        (2, "2.1.1 DDPM原理"),
        (2, "2.1.2 Latent Diffusion模型架构"),
        (2, "2.1.3 SDXL与CFG、CLIP、VAE、U-Net"),
        (1, "2.2 风格迁移技术演进"),
        (1, "2.3 InstantStyle框架详解"),
        (2, "2.3.1 特征空间解耦机制"),
        (2, "2.3.2 风格特定层注入策略"),
        (1, "2.4 ControlNet框架详解"),
        (2, "2.4.1 网络克隆与零卷积"),
        (2, "2.4.2 空间条件编码"),
        (1, "2.5 多条件组合机制"),
        (0, "第三章 基于InstantStyle与ControlNet的人物风格化方法设计"),
        (1, "3.1 整体框架设计"),
        (1, "3.2 风格特征提取与解耦模块"),
        (1, "3.3 人物结构控制模块"),
        (1, "3.4 多条件特征融合机制"),
        (1, "3.5 权重协调策略"),
        (1, "3.6 系统实现与代码结构"),
        (0, "第四章 实验设计与结果分析"),
        (1, "4.1 实验环境与数据集构建"),
        (1, "4.2 评估指标"),
        (1, "4.3 实验结果分析"),
        (2, "4.3.1 不同风格下的生成效果"),
        (2, "4.3.2 Canny与Depth条件对比"),
        (1, "4.4 消融实验"),
        (1, "4.5 参数敏感性分析"),
        (0, "第五章 总结与展望"),
        (1, "5.1 研究工作总结"),
        (1, "5.2 研究不足与改进方向"),
        (1, "5.3 未来展望"),
        (0, "参考文献"),
        (0, "致  谢"),
    ]
    return _p_toc_note() + "".join(_p_toc_line(t, ind) for ind, t in rows)


def main() -> None:
    if not os.path.isfile(DOCX):
        raise SystemExit(f"未找到 {DOCX}")

    bak = os.path.join(
        THESIS_DIR,
        f"毕业论文_备份_toc_{date.today().strftime('%Y%m%d')}.docx",
    )
    shutil.copy2(DOCX, bak)
    print("备份:", bak)

    with zipfile.ZipFile(DOCX, "r") as zin:
        xml = zin.read("word/document.xml").decode("utf-8")

    # 1) 静态目录（只替换占位所在的那一个 w:p）
    needle = "（请在 Word 中插入自动目录"
    idx = xml.find(needle)
    if idx != -1:
        start = xml.rfind("<w:p ", 0, idx)
        end = xml.find("</w:p>", idx) + len("</w:p>")
        if start != -1 and end > start:
            xml = xml[:start] + build_static_toc() + xml[end:]
            print("已插入静态目录")
        else:
            print("警告: 无法定位目录占位段落边界")
    else:
        print("提示: 未找到目录占位句（可能已替换过），跳过目录")

    # 2) 表题注
    rep_pairs = [
        (
            "表4-2 不同风格的定量评估结果（Canny条件）（以下数据为占位符，需替换为实际实验结果）",
            "表4-2 不同风格的定量评估结果（Canny条件）（数据待实验生成后填入：可按 results/experiment/experiment_results.csv 在相同 condition 下按风格分组求均值；亦可运行 python summarize_experiment.py results/experiment/experiment_results.csv 辅助汇总。）",
        ),
        (
            "表4-3 Canny与Depth条件的对比结果（以下数据为占位符，需替换为实际实验结果）",
            "表4-3 Canny与Depth条件的对比结果（数据待实验生成后填入：同上，对 experiment_results.csv 按 condition 分组统计；命令同上。）",
        ),
        (
            "表4-4 消融实验结果（以下数据为占位符，需替换为实际实验结果）",
            "表4-4 消融实验结果（数据待实验生成后填入：由 run_ablation.py 得到 results/ablation/ablation_results.csv 后，运行 python summarize_experiment.py results/ablation/ablation_results.csv --ablation 辅助汇总。）",
        ),
    ]
    for old, new in rep_pairs:
        if old in xml:
            xml = xml.replace(old, new, 1)
            print("已更新:", new[:40], "...")
        else:
            print("跳过（未找到原文）:", old[:30])

    # 3) 3.6 节样式与 3.1 同级
    old_36 = (
        "<w:pPr><w:spacing w:after=\"120\" w:line=\"360\" w:lineRule=\"auto\"/>"
        "<w:rPr><w:rFonts w:hint=\"eastAsia\"/><w:lang w:eastAsia=\"zh-CN\"/></w:rPr></w:pPr>"
        "<w:r><w:rPr><w:b/><w:sz w:val=\"28\"/><w:lang w:eastAsia=\"zh-CN\"/></w:rPr>"
        "<w:t>3.6 系统实现与代码结构</w:t>"
    )
    new_36 = (
        "<w:pPr><w:pStyle w:val=\"21\"/><w:spacing w:after=\"120\" w:line=\"360\" w:lineRule=\"auto\"/>"
        "<w:rPr><w:rFonts w:hint=\"eastAsia\"/><w:lang w:eastAsia=\"zh-CN\"/></w:rPr></w:pPr>"
        "<w:r><w:rPr><w:b/><w:sz w:val=\"28\"/><w:lang w:eastAsia=\"zh-CN\"/></w:rPr>"
        "<w:t>3.6 系统实现与代码结构</w:t>"
    )
    if old_36 in xml:
        xml = xml.replace(old_36, new_36, 1)
        print("已设置 3.6 节为样式 21（二级标题）")
    else:
        print("提示: 未匹配 3.6 段落结构，跳过样式补丁")

    out = xml.encode("utf-8")
    tmp = DOCX + ".tmp.zip"
    with zipfile.ZipFile(DOCX, "r") as zin:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "word/document.xml":
                    data = out
                zout.writestr(item, data)
    os.replace(tmp, DOCX)
    print("已写回:", DOCX)


if __name__ == "__main__":
    main()
