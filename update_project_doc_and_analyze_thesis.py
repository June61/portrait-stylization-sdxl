# -*- coding: utf-8 -*-
"""Update 项目详细说明文档.docx; analyze 毕业论文.docx vs 参考版; optional Word COM for .doc."""
from __future__ import annotations

import os
import sys
from datetime import date

from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

# 选题根目录（portrait_stylization -> 代码 -> 根）
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJECT_DOC = os.path.join(ROOT, "项目详细说明文档.docx")
THESIS_DOC = os.path.join(ROOT, "毕业论文.docx")
REF_DOC = os.path.join(ROOT, "毕业论文-参考版.doc")


def _set_run_font(run, name="宋体", size=10.5, bold=False):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold


def _add_heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        _set_run_font(run, "黑体", 14 if level == 1 else 12, bold=True)
    return h


def _add_para(doc, text, bold=False):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0.74)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    _set_run_font(run, "宋体", 10.5, bold=bold)
    return p


def build_project_manual_document() -> Document:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "宋体"
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    style.font.size = Pt(10.5)

    _add_heading(doc, "基于扩散模型的人物照片多风格生成 — 项目详细说明", level=1)
    _add_para(
        doc,
        f"文档版本：自动更新（{date.today().isoformat()}）。对应代码目录：选题下的「代码/portrait_stylization」。",
    )

    _add_heading(doc, "一、项目做什么", level=1)
    _add_para(
        doc,
        "将人物照片按指定艺术风格生成新图像：用 InstantStyle（IP-Adapter 解耦）注入风格，"
        "用 ControlNet（Canny 或 Depth）保持人物姿态与轮廓；骨干为 Stable Diffusion XL。",
    )

    _add_heading(doc, "二、目录与关键脚本", level=1)
    _add_para(
        doc,
        "• config.py：模型路径、默认步数（30）、默认边长（1024）、设备等。\n"
        "• pipeline.py：PortraitStylizer，含 --low_vram 时 enable_model_cpu_offload（省显存、变慢）。\n"
        "• preprocess.py：Canny / MiDaS 深度；MiDaS 权重见 models/midas/。\n"
        "• run_single.py：命令行单张生成（适合答辩前预生成或脚本调用）。\n"
        "• run_experiment.py：批量主实验，输出 CSV。\n"
        "• run_ablation.py：消融实验 CSV。\n"
        "• run_thesis_experiment_suite.py：一键主实验+消融+汇总（--preset quick|full）。\n"
        "• summarize_experiment.py：打印表格式汇总。\n"
        "• thesis_metrics.py / generate_thesis.py：从 CSV 填论文章节表格。\n"
        "• app.py：Gradio 网页演示（见下文）。",
    )

    _add_heading(doc, "三、环境与依赖", level=1)
    _add_para(
        doc,
        "Python≥3.9，CUDA 推荐；显存紧张用 --low_vram 与较小 --image_size（如 512）。\n"
        "安装：pip install -r requirements-core.txt；Web 界面需 pip install gradio。\n"
        "身份指标（可选）：pip install insightface onnxruntime；Windows 若编译失败需安装 "
        "Visual C++ Build Tools 或使用 conda-forge。\n"
        "本地 Hugging Face 权重：设置环境变量 PORTRAIT_USE_LOCAL_MODELS=1（见 config.py）。\n"
        "多库 OpenMP 冲突时可设 KMP_DUPLICATE_LIB_OK=TRUE。",
    )

    _add_heading(doc, "四、quick 与 full 实验（论文数据）", level=1)
    _add_para(
        doc,
        "run_thesis_experiment_suite.py 的 --preset：\n"
        "• quick：max_portraits=2、max_styles=2、10 步、512 边长；消融同步为 10 步/512。用于试跑与快速填表草稿。\n"
        "• full：使用 data 下全部人像×风格组合，30 步、默认 1024；消融同步为正式设置。\n"
        "完整跑一次 full 可得到与脚本设计一致的主实验 CSV、消融 CSV 及汇总；"
        "若需论文章节中的「身份保持度」数值，须安装 InsightFace 且能下载 buffalo_l 模型；"
        "插图、系统截图、与参考版一致的图表结构需自行在 Word 中补充（generate_thesis 主要生成文字与表格）。",
    )

    _add_heading(doc, "五、Gradio 演示（app.py）", level=1)
    _add_para(
        doc,
        "app.py 提供浏览器界面：上传风格图与人物图，选 canny/depth 与 InstantStyle 模式，调参后点击生成。\n"
        "启动（在 portrait_stylization 目录）：pip install gradio opencv-python 后执行 python app.py。\n"
        "默认监听 0.0.0.0:7860，本机浏览器访问 http://127.0.0.1:7860 。\n"
        "注意：app 默认将整管线放在 GPU（未使用 pipeline 的 low_vram 开关），小显存可能 OOM；"
        "答辩现场更稳妥的做法是提前用 run_single.py 生成好图片，现场仅展示结果与录像。",
    )

    _add_heading(doc, "六、答辩现场：单张风格 + 个人照片", level=1)
    _add_para(
        doc,
        "方式 A（推荐）：会前用 run_single.py 生成并保存 PNG，答辩投屏展示。\n"
        "示例：\n"
        "  set PORTRAIT_USE_LOCAL_MODELS=1\n"
        "  python run_single.py --portrait 你的照片.jpg --style 风格.jpg --condition canny "
        "--low_vram --num_steps 20 --image_size 512 --output results/defense_demo.png\n"
        "耗时：首次加载 SDXL+ControlNet+IP-Adapter 约 1～3 分钟；之后每张约 1～5 分钟（视步数、分辨率、是否 low_vram）。\n"
        "方式 B：现场启动 app.py，浏览器内上传生成；需预留首次加载时间 + 单次推理时间，并准备备用电源与离线结果。",
    )

    _add_heading(doc, "七、论文 Word 与数据流", level=1)
    _add_para(
        doc,
        "实验产出：results/experiment/experiment_results.csv、results/ablation/ablation_results.csv；"
        "日志 THESIS_RUN_LOG.txt。\n"
        "填表：在 portrait_stylization 下运行 python generate_thesis.py，会覆盖/更新上级目录中的 毕业论文.docx "
        "（运行前请关闭 Word）。\n"
        "参考版 毕业论文-参考版.doc 为二进制 .doc，若需对齐图表与排版，建议在 Word 中人工对照合并。",
    )

    return doc


def count_docx_stats(path: str) -> dict:
    if not os.path.isfile(path):
        return {"exists": False}
    d = Document(path)
    paras = sum(1 for _ in d.paragraphs)
    tables = len(d.tables)
    # python-docx: inline shapes via body
    try:
        body = d.element.body
        pics = body.xpath(".//wp:inline") + body.xpath(".//wp:anchor")
        n_pic = len(pics)
    except Exception:
        n_pic = -1
    return {"exists": True, "paragraphs": paras, "tables": tables, "inline_images_approx": n_pic}


def try_read_doc_via_word(path: str) -> str | None:
    if not os.path.isfile(path):
        return None
    try:
        import win32com.client  # type: ignore
    except ImportError:
        return None
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    try:
        doc = word.Documents.Open(os.path.abspath(path), ReadOnly=True)
        text = doc.Content.Text
        doc.Close(False)
        return text[:8000]  # head only
    except Exception as e:
        return f"[COM error] {e}"
    finally:
        word.Quit()


def main() -> int:
    print("ROOT:", ROOT)
    # 1) Write project manual
    doc = build_project_manual_document()
    doc.save(PROJECT_DOC)
    print("Wrote:", PROJECT_DOC)

    # 2) Stats
    print("thesis:", count_docx_stats(THESIS_DOC))
    print("project_doc:", count_docx_stats(PROJECT_DOC))

    ref_text = try_read_doc_via_word(REF_DOC)
    if ref_text:
        out = os.path.join(ROOT, "_reference_thesis_head.txt")
        with open(out, "w", encoding="utf-8") as f:
            f.write(ref_text if not ref_text.startswith("[COM") else ref_text)
        print("Reference head saved:", out, "len=", len(ref_text))
    else:
        print("Reference .doc: skipped (file missing, or pywin32/Word unavailable)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
