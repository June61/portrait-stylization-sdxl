# -*- coding: utf-8 -*-
"""
完善《基于扩散模型的人物照片多风格生成研究.docx》：
  - 在标题后插入：摘　要、关键词、ABSTRACT、Keywords、目　录（含 TOC 域）
  - 扩充「参考文献」列表（保留 ControlNet 等，并补充 SDXL / LDM / DDPM / CLIP / IP-Adapter / MiDaS 等）
  - 可选：调用 Word COM 全篇更新域（刷新目录与页码）

运行（课题根目录下存在该 docx）:
  python complete_zhinan_thesis_front_back.py
"""
from __future__ import annotations

import os
import shutil
import sys
from datetime import date

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

THESIS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOCX_NAME = "基于扩散模型的人物照片多风格生成研究.docx"
MARKER_ABSTRACT = "【论文字段-摘要已插入】"


def _insert_paragraph_before(paragraph, text: str = "") -> Paragraph:
    new_p = OxmlElement("w:p")
    paragraph._element.addprevious(new_p)
    np = Paragraph(new_p, paragraph._parent)
    if text:
        np.add_run(text)
    return np


def _style_body(p: Paragraph) -> None:
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.space_after = Pt(6)
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(24)
    for r in p.runs:
        r.font.name = "宋体"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        r.font.size = Pt(12)


def _style_heading2_like(p: Paragraph, text: str) -> None:
    for r in list(p.runs):
        p._element.remove(r._element)
    r = p.add_run(text)
    r.font.name = "黑体"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    r.font.size = Pt(14)
    r.bold = True
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    try:
        p.style = "Heading 2"
    except Exception:
        pass


def _add_toc_to_paragraph(p: Paragraph) -> None:
    """向空段落写入 TOC 域（大纲 1–3 级，页码与超链接）。"""
    run = p.add_run()
    r = run._r
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    r.append(fld_begin)
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = r' TOC \o "1-3" \h \z \u '
    r.append(instr)
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    r.append(fld_sep)
    t = OxmlElement("w:t")
    t.text = "（右键此处 → 更新域）"
    r.append(t)
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r.append(fld_end)
    p.paragraph_format.space_after = Pt(12)


def _doc_has_marker(doc: Document) -> bool:
    return any(MARKER_ABSTRACT in (x.text or "") for x in doc.paragraphs)


REFERENCES_TEXT = [
    "[1] ZHANG L, AGRAWALA M. Adding conditional control to text-to-image diffusion models[J/OL]. arXiv:2302.05543, 2023.",
    "[2] WANG H, LIN Q, RAO A, et al. InstantStyle: free lunch towards style-preserving in text-to-image generation[J/OL]. "
    "arXiv:2403.10516, 2024.",
    "[3] YE H, ZHANG J, LIU S, et al. IP-Adapter: text compatible image prompt adapter for text-to-image diffusion models[J/OL]. "
    "arXiv:2308.06721, 2023.",
    "[4] PODELL D, ENGLISH Z, LACEY K, et al. SDXL: improving latent diffusion models for high-resolution image synthesis[J/OL]. "
    "arXiv:2307.01952, 2023.",
    "[5] ROMBACH R, BLATTMANN A, LORENZ D, et al. High-resolution image synthesis with latent diffusion models[C]//Proceedings of the "
    "IEEE/CVF Conference on Computer Vision and Pattern Recognition. 2022: 10684-10695.",
    "[6] HO J, JAIN A, ABBEEL P. Denoising diffusion probabilistic models[J]. Advances in Neural Information Processing Systems, 2020, 33: 6840-6851.",
    "[7] RADFORD A, KIM J W, HALLACY C, et al. Learning transferable visual models from natural language supervision[C]//International "
    "Conference on Machine Learning. PMLR, 2021: 8748-8763.",
    "[8] RANFTL R, Lasinger K, HILGER D, et al. Towards robust monocular depth estimation: mixing datasets for zero-shot cross-dataset "
    "transfer[J]. IEEE Transactions on Pattern Analysis and Machine Intelligence, 2020, 44(3): 1623-1637.",
    "[9] SONG J, MENG C, ERMON S. Denoising diffusion implicit models[C/OL]. arXiv:2010.02502, 2020.",
    "[10] GATYS L A, ECKER A S, BETHGE M. Image style transfer using convolutional neural networks[C]//Proceedings of the IEEE Conference "
    "on Computer Vision and Pattern Recognition. 2016: 2414-2423.",
    "[11] SOHL-DICKSTEIN J, WEISS E, MAHESWARANATHAN N, et al. Deep unsupervised learning using nonequilibrium thermodynamics[C]//"
    "International Conference on Machine Learning. PMLR, 2015: 2256-2265.",
    "[12] DENG J, GUO J, XUE N, et al. ArcFace: additive angular margin loss for deep face recognition[C]//Proceedings of the IEEE/CVF "
    "Conference on Computer Vision and Pattern Recognition. 2019: 4690-4699.",
]


ABSTRACT_ZH = (
    "人物照片多风格生成在风格—内容耦合与结构保持方面面临突出矛盾。本文在 Stable Diffusion XL 潜空间扩散骨干上，"
    "将 InstantStyle 所代表的特征空间减法与风格特定层注入机制，与 ControlNet 在 Canny 边缘、MiDaS 深度等条件下的结构约束相结合，"
    "构建免训练、可脚本化与 Web 演示并行的完整管线；从风格相似度、文本一致性与人脸身份保持度等维度进行定量评估，并辅以定性对比与消融分析。"
    "实验表明，该方法能够在增强文本可控性、抑制内容泄露的同时，较好地保持人物结构，两种结构条件各具适用场景。"
)

KEYWORDS_ZH = "关键词：扩散模型；人物照片风格化；Stable Diffusion XL；InstantStyle；ControlNet；IP-Adapter；潜空间扩散"

ABSTRACT_EN = (
    "Portrait multi-style generation suffers from style–content entanglement and the need for faithful structure preservation. "
    "We present a training-free pipeline on the Stable Diffusion XL backbone that couples InstantStyle-style feature-space decoupling "
    "and style-layer injection with ControlNet spatial guidance (Canny edges or MiDaS depth). The system supports batch scripts and a "
    "Gradio interface. Quantitative metrics include CLIP-based style and text consistency and face identity similarity, together with "
    "qualitative comparisons and ablations. Results show a favorable trade-off among style fidelity, text controllability, and identity "
    "retention, with complementary behavior between edge-based and depth-based conditioning."
)

KEYWORDS_EN = "Keywords: diffusion model; portrait stylization; Stable Diffusion XL; InstantStyle; ControlNet; IP-Adapter; latent diffusion"


def insert_front_matter(doc: Document) -> None:
    if len(doc.paragraphs) < 2:
        raise RuntimeError("文档段落过少")
    # 固定锚点为「一、绪论」：每次在锚点之前插入，逆序遍历块以保证自上而下为 摘要→…→目录→TOC
    anchor = doc.paragraphs[1]

    blocks: list[tuple[str, str]] = [
        ("h2", "摘　要"),
        ("body", ABSTRACT_ZH),
        ("body_kw", KEYWORDS_ZH),
        ("h2", "ABSTRACT"),
        ("body_en", ABSTRACT_EN),
        ("body_kw_en", KEYWORDS_EN),
        ("h2", "目　录"),
        ("toc", ""),
    ]

    for kind, txt in reversed(blocks):
        p = _insert_paragraph_before(anchor, "")
        if kind == "h2":
            _style_heading2_like(p, txt)
        elif kind == "body":
            for r in list(p.runs):
                p._element.remove(r._element)
            p.add_run(txt)
            _style_body(p)
        elif kind == "body_kw":
            for r in list(p.runs):
                p._element.remove(r._element)
            p.add_run(txt)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.space_after = Pt(12)
            for r in p.runs:
                r.font.name = "宋体"
                r._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
                r.font.size = Pt(12)
        elif kind == "body_en":
            for r in list(p.runs):
                p._element.remove(r._element)
            p.add_run(txt)
            _style_body(p)
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(12)
        elif kind == "body_kw_en":
            for r in list(p.runs):
                p._element.remove(r._element)
            p.add_run(txt)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.space_after = Pt(18)
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(12)
        elif kind == "toc":
            _add_toc_to_paragraph(p)

    # 隐藏标记（不显示在版面中），用于二次运行跳过插入
    mp = _insert_paragraph_before(anchor, "")
    mr = mp.add_run(MARKER_ABSTRACT)
    mr.font.size = Pt(1)
    try:
        mr.font.hidden = True
    except Exception:
        rpr = mr._element.get_or_add_rPr()
        vanish = OxmlElement("w:vanish")
        rpr.append(vanish)


def replace_references_section(doc: Document) -> int:
    """删除「参考文献」标题后的旧条目段落，换为 REFERENCES_TEXT。返回写入条数。"""
    idx_heading = None
    for i, p in enumerate(doc.paragraphs):
        t = (p.text or "").strip()
        if t == "参考文献" or t.startswith("参考文献"):
            if p.style and "Heading" in p.style.name:
                idx_heading = i
                break
    if idx_heading is None:
        print("未找到「参考文献」标题，跳过参考文献替换。")
        return 0

    to_remove = []
    i = idx_heading + 1
    while i < len(doc.paragraphs):
        t = (doc.paragraphs[i].text or "").strip()
        if not t:
            to_remove.append(doc.paragraphs[i]._element)
            i += 1
            continue
        if t.startswith("[") and ("]" in t[:4] or t[1:2].isdigit()):
            to_remove.append(doc.paragraphs[i]._element)
            i += 1
            continue
        break
    for el in to_remove:
        parent = el.getparent()
        if parent is not None:
            parent.remove(el)

    anchor = doc.paragraphs[idx_heading]
    prev = anchor
    for line in REFERENCES_TEXT:
        new_p = OxmlElement("w:p")
        prev._element.addnext(new_p)
        para = Paragraph(new_p, anchor._parent)
        para.add_run(line)
        _style_body(para)
        para.paragraph_format.first_line_indent = Pt(0)
        prev = para
    return len(REFERENCES_TEXT)


def try_word_update_fields(docx_path: str) -> bool:
    try:
        import win32com.client  # type: ignore
    except ImportError:
        print("未安装 pywin32，跳过 Word 更新域；请在 Word 中按 Ctrl+A 后按 F9 更新目录。")
        return False
    path = os.path.abspath(docx_path)
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    doc = None
    try:
        doc = word.Documents.Open(path, ReadOnly=False)
        try:
            doc.TablesOfContents.Count
            for j in range(int(doc.TablesOfContents.Count), 0, -1):
                try:
                    doc.TablesOfContents(j).Update()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            n = int(doc.Fields.Count)
            for j in range(n, 0, -1):
                try:
                    doc.Fields(j).Update()
                except Exception:
                    pass
        except Exception:
            pass
        doc.Save()
        doc.Close(False)
        print("已通过 Microsoft Word 更新目录域与全文字段。")
        return True
    except Exception as e:
        print("Word COM 更新失败:", e)
        return False
    finally:
        try:
            word.Quit()
        except Exception:
            pass


def main() -> int:
    docx_path = os.path.join(THESIS_DIR, DOCX_NAME)
    if not os.path.isfile(docx_path):
        print("未找到:", docx_path, file=sys.stderr)
        return 1
    backup = os.path.join(
        THESIS_DIR,
        os.path.splitext(DOCX_NAME)[0] + f"_备份_front_back_{date.today().strftime('%Y%m%d')}.docx",
    )
    shutil.copy2(docx_path, backup)
    print("已备份:", backup)

    doc = Document(docx_path)
    if not _doc_has_marker(doc):
        insert_front_matter(doc)
        print("已插入摘要、关键词、英文摘要、目录（TOC 域）。")
    else:
        print("检测到已插入摘要标记，跳过前置部分插入。")

    nref = replace_references_section(doc)
    print(f"参考文献已写为 {nref} 条。")

    doc.save(docx_path)
    print("已保存:", docx_path)
    try_word_update_fields(docx_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
