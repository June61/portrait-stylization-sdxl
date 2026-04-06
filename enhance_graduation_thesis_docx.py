# -*- coding: utf-8 -*-
"""
Patch 上级目录中的 毕业论文.docx（OOXML），不依赖 lxml。
运行: python enhance_graduation_thesis_docx.py
"""
from __future__ import annotations

import os
import shutil
import zipfile
from datetime import date

THESIS_DIR = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..")
)
DOCX_NAME = "毕业论文.docx"
BACKUP_SUFFIX = f"_备份_{date.today().strftime('%Y%m%d')}.docx"


def _p(text: str, *, bold: bool = False, title: bool = False) -> str:
    """Single run paragraph, Songti 12pt equivalent sz val 24."""
    b = "<w:b/>" if bold else ""
    sz = '<w:sz w:val="28"/>' if title else '<w:sz w:val="24"/>'
    return (
        f'<w:p><w:pPr><w:spacing w:after="120" w:line="360" w:lineRule="auto"/>'
        f'</w:pPr><w:r><w:rPr><w:rFonts w:ascii="宋体" w:hAnsi="宋体" w:eastAsia="宋体"/>'
        f"{b}{sz}</w:rPr><w:t xml:space=\"preserve\">{_xml_escape(text)}</w:t></w:r></w:p>"
    )


def _xml_escape(s: str) -> str:
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_section_36() -> str:
    """3.6 系统实现与代码结构（与 portrait_stylization 仓库一致）"""
    lines = [
        ("3.6 系统实现与代码结构", True, True),
        (
            "本文方法在工程上实现为 Python 包 portrait_stylization，"
            "基于 PyTorch、diffusers 与 Hugging Face Hub 加载 Stable Diffusion XL、"
            "SDXL 版 ControlNet（Canny/Depth）及 IP-Adapter（InstantStyle 所用风格注入）相关权重。",
            False,
            False,
        ),
        (
            "核心类 PortraitStylizer（pipeline.py）串联：ControlNetModel 与 "
            "StableDiffusionXLControlNetPipeline 的构建、VAE 分块（enable_vae_tiling）、"
            "可选 model CPU offload（低显存）、以及 IPAdapterXL 对 U-Net 注意力处理器的替换与风格权重加载。",
            False,
            False,
        ),
        (
            "风格解耦与多模式注入对应配置项 style_mode：style_only（默认，仅 up_blocks.0.attentions.1）、"
            "style_layout（增加布局相关层）、full（原始 IP-Adapter 全层）。",
            False,
            False,
        ),
        (
            "结构条件由 preprocess.extract_condition 生成：Canny 使用 OpenCV，"
            "阈值与 config.py 中 CANNY_LOW_THRESHOLD/CANNY_HIGH_THRESHOLD 一致；"
            "Depth 分支懒加载 MiDaS（torch.hub），首次使用需联网下载权重。",
            False,
            False,
        ),
        (
            "可执行入口包括：run_single.py（单张生成）、run_experiment.py（人物目录×风格目录×条件组合批量生成并写 CSV/JSON）、"
            "run_ablation.py（消融）、summarize_experiment.py（对实验 CSV 求均值便于填表）。"
            "评估模块 evaluate.py 提供 CLIP 风格相似度、文本一致性；身份指标依赖 InsightFace/ArcFace（可选安装）。",
            False,
            False,
        ),
        (
            "当权重需离线部署时，可将模型文件整理至 models/hf_local/ 下（见 README 与 organize_hf_downloads.py），"
            "并通过环境变量 PORTRAIT_USE_LOCAL_MODELS=1 切换为本地路径；"
            "显存紧张时使用 --low_vram 或 PORTRAIT_LOW_VRAM=1，并降低 --image_size（如 512）。",
            False,
            False,
        ),
    ]
    parts = []
    for text, is_title, is_big in lines:
        parts.append(_p(text, bold=is_title, title=is_big))
    return "".join(parts)


def main() -> None:
    src = os.path.join(THESIS_DIR, DOCX_NAME)
    if not os.path.isfile(src):
        raise SystemExit(f"未找到: {src}")

    backup = os.path.join(THESIS_DIR, DOCX_NAME.replace(".docx", "") + BACKUP_SUFFIX)
    shutil.copy2(src, backup)
    print("已备份:", backup)

    with zipfile.ZipFile(src, "r") as zin:
        xml = zin.read("word/document.xml").decode("utf-8")

    # 笔误与编号
    xml = xml.replace("在億用于人物照片时", "在应用于人物照片时")
    xml = xml.replace("每步按预设的港度调整", "每步按预设的幅度调整")
    xml = xml.replace("实验环境详见表1-1", "实验环境详见表4-1")

    # 数据集表述与代码一致
    old_ds = (
        "人物照片集从FFHQ公开数据集中选取10张高质量人脸图像，风格参考图集收集了6种代表性艺术风格"
        "（油画、水彩、卡通、动漫、版画、3D渲染）。总计产生10×6×2=120组实验。"
    )
    new_ds = (
        "人物照片与风格参考图可通过项目脚本 prepare_experiment_data.py 从公开直链下载至 data/portraits 与 "
        "data/styles（含 OpenCV 示例图、经典测试图及 InsightFace 包内人像示例，具体来源见 data/SOURCES.txt）。"
        "本论文实验以该数据子集为主，亦可按需扩展至 FFHQ 等高质量人脸数据集。风格参考覆盖油画质感、高饱和度自然图、"
        "静物与纹理等多种视觉特征。批量实验由 run_experiment.py 遍历人物目录、风格目录与控制条件；"
        "若人物 n 张、风格 m 张、条件 k 种，则共 n×m×k 组生成与评估。"
    )
    if old_ds in xml:
        xml = xml.replace(old_ds, new_ds)
        print("已更新：4.1 数据集描述（与工程脚本一致）")
    else:
        print("提示：未匹配到原 FFHQ 数据集段落（可能已手动改过），跳过替换。")

    old_gpu = "（4）至少12GB显存，可通过模型量化降低硬件门槛。"
    new_gpu = (
        "（4）完整 SDXL 管线官方常建议约12GB 及以上显存；本实现可在约6GB 级显存上通过 model CPU offload、"
        "降低生成边长（如512）与半精度推理运行，代价为推理时间增加，亦可结合模型量化进一步降低门槛。"
    )
    if old_gpu in xml:
        xml = xml.replace(old_gpu, new_gpu)
        print("已更新：5.2 显存表述（与低显存实现一致）")

    marker = "<w:sectPr"
    idx = xml.find(marker)
    if idx == -1:
        raise SystemExit("未找到 w:sectPr，放弃插入 3.6")

    insert = build_section_36()
    if "3.6 系统实现与代码结构" in xml:
        print("文档中已含「3.6 系统实现与代码结构」，跳过插入。")
    else:
        xml = xml[:idx] + insert + xml[idx:]
        print("已插入：3.6 系统实现与代码结构")

    out_buf = xml.encode("utf-8")
    tmp = src + ".tmp.zip"
    with zipfile.ZipFile(src, "r") as zin:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "word/document.xml":
                    data = out_buf
                zout.writestr(item, data)
    os.replace(tmp, src)
    print("已写回:", src)


if __name__ == "__main__":
    main()
