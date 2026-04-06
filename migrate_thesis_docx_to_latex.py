# -*- coding: utf-8 -*-
"""
Migrate 基于扩散模型的人物照片多风格生成研究.docx -> portrait_diffusion_thesis_latex/
Writes docs/info.tex, abstract.tex, chap01–chap05.tex, main.bib; patches main.tex (\\nocite{*}).
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document

BASE = Path(__file__).resolve().parents[2]
DOCX = BASE / "基于扩散模型的人物照片多风格生成研究.docx"
TEX_ROOT = BASE / "portrait_diffusion_thesis_latex"
DOCS = TEX_ROOT / "docs"
MAIN_TEX = TEX_ROOT / "main.tex"
MAIN_BIB = TEX_ROOT / "main.bib"


def latex_escape(s: str) -> str:
    out = []
    for c in s:
        if c == "\\":
            out.append("\\textbackslash{}")
        elif c == "{":
            out.append("\\{")
        elif c == "}":
            out.append("\\}")
        elif c == "#":
            out.append("\\#")
        elif c == "$":
            out.append("\\$")
        elif c == "%":
            out.append("\\%")
        elif c == "&":
            out.append("\\&")
        elif c == "_":
            out.append("\\_")
        elif c == "^":
            out.append("\\textasciicircum{}")
        elif c == "~":
            out.append("\\textasciitilde{}")
        else:
            out.append(c)
    return "".join(out)


def strip_chapter_prefix(title: str) -> str:
    t = title.strip()
    t = re.sub(r"^[一二三四五六七八九十]+、", "", t)
    t = re.sub(r"^第[一二三四五六七八九十]+章\s*", "", t)
    return t.strip() or title.strip()


def strip_section_prefix(title: str) -> str:
    t = title.strip()
    t = re.sub(r"^[（(][一二三四五六七八九十]+[）)]", "", t)
    return t.strip() or title.strip()


def _next_nonempty_normal(paras: list, start: int) -> tuple[int, str]:
    j = start
    while j < len(paras):
        st, t = paras[j]
        if st == "Normal" and (t or "").strip():
            return j, t.strip()
        j += 1
    return -1, ""


def split_title_for_cover(ctitle: str) -> tuple[str, str]:
    if len(ctitle) <= 14:
        return ctitle, ""
    mid = len(ctitle) // 2
    for sep in ("与", "的", "模型", "研究", "基于"):
        i = ctitle.find(sep, 4)
        if 8 <= i <= len(ctitle) - 4:
            return ctitle[: i + len(sep)].strip(), ctitle[i + len(sep) :].strip()
    return ctitle[:mid], ctitle[mid:]


def extract_from_docx() -> dict:
    doc = Document(str(DOCX))
    paras = [(p.style.name if p.style else "Normal", (p.text or "").strip()) for p in doc.paragraphs]

    ctitle = ""
    for st, t in paras:
        if st == "Heading 1" and t:
            ctitle = t
            break

    cabstract = ""
    ckeywords = ""
    eabstract = ""
    ekeywords = ""
    for i, (st, t) in enumerate(paras):
        if st == "Heading 2" and "摘" in t and "要" in t.replace(" ", ""):
            j, body = _next_nonempty_normal(paras, i + 1)
            if j >= 0:
                cabstract = body
                j2, kwline = _next_nonempty_normal(paras, j + 1)
                if j2 >= 0 and "关键词" in kwline:
                    ckeywords = kwline.replace("关键词：", "").replace("关键词:", "").strip()
        if st == "Heading 2" and t.strip().upper() == "ABSTRACT":
            j, body = _next_nonempty_normal(paras, i + 1)
            if j >= 0:
                eabstract = body
                j2, kwline = _next_nonempty_normal(paras, j + 1)
                if j2 >= 0 and kwline.lower().startswith("keywords"):
                    ekeywords = re.sub(r"^keywords\s*:\s*", "", kwline, flags=re.I).strip()

    body_lines: list[str] = []
    in_body = False
    chapter_count = 0
    for st, text in paras:
        if st == "Heading 2" and text and re.match(r"^[一二三四五六七八九十]+、", text):
            in_body = True
        if not in_body:
            continue
        if st.startswith("toc"):
            continue
        if st == "Heading 2" and text and "参考文献" in text.replace(" ", "").replace("\u3000", ""):
            break
        if st == "Heading 2" and text:
            if re.match(r"^[一二三四五六七八九十]+、", text):
                chapter_count += 1
                title = strip_chapter_prefix(text)
                body_lines.append(f"\\chapter{{{latex_escape(title)}}}")
                body_lines.append(f"\\label{{cha:migrate{chapter_count}}}")
                body_lines.append("")
            else:
                body_lines.append("\\section*{%s}" % latex_escape(text))
                body_lines.append("")
        elif st == "Heading 3" and text:
            title = strip_section_prefix(text)
            body_lines.append("\\section{%s}" % latex_escape(title))
            body_lines.append("")
        elif st == "Normal" and text:
            body_lines.append(latex_escape(text))
            body_lines.append("")

    body_tex = "\n".join(body_lines).rstrip() + "\n"
    chapters: list[tuple[str, str]] = []
    current_title = ""
    current_lines: list[str] = []
    for line in body_tex.splitlines():
        if line.startswith("\\chapter{"):
            if current_lines and current_title:
                chapters.append((current_title, "\n".join(current_lines).strip() + "\n"))
            m = re.match(r"\\chapter\{(.+)\}", line)
            current_title = m.group(1) if m else "chapter"
            current_lines = [line, ""]
        else:
            current_lines.append(line)
    if current_lines:
        chapters.append((current_title, "\n".join(current_lines).strip() + "\n"))

    refs: list[str] = []
    seen_refs = False
    for st, text in paras:
        if st == "Heading 2" and text and "参考文献" in text.replace(" ", "").replace("\u3000", ""):
            seen_refs = True
            continue
        if seen_refs and st == "Normal" and text.startswith("["):
            refs.append(text)

    return {
        "ctitle": ctitle,
        "cabstract": cabstract,
        "ckeywords": ckeywords,
        "eabstract": eabstract,
        "ekeywords": ekeywords,
        "chapters": chapters,
        "refs": refs,
    }


MAIN_BIB_CONTENT = r"""%% Auto-generated for portrait diffusion thesis (GB/T 7714 numeric)
@online{zhang2023controlnet,
  author = {Zhang, Lvmin and Agrawala, Maneesh},
  title = {Adding conditional control to text-to-image diffusion models},
  year = {2023},
  url = {https://arxiv.org/abs/2302.05543},
  urldate = {2024-01-01},
}
@online{wang2024instantstyle,
  author = {Wang, Haofan and Lin, Quan and Rao, Yongqi and others},
  title = {{InstantStyle}: free lunch towards style-preserving in text-to-image generation},
  year = {2024},
  url = {https://arxiv.org/abs/2403.10516},
}
@online{ye2023ipadapter,
  author = {Ye, Hu and Zhang, Jun and Liu, Sibo and others},
  title = {{IP-Adapter}: text compatible image prompt adapter for text-to-image diffusion models},
  year = {2023},
  url = {https://arxiv.org/abs/2308.06721},
}
@online{podell2023sdxl,
  author = {Podell, Dustin and English, Zion and Lacey, Kyle and others},
  title = {{SDXL}: improving latent diffusion models for high-resolution image synthesis},
  year = {2023},
  url = {https://arxiv.org/abs/2307.01952},
}
@inproceedings{rombach2022high,
  author = {Rombach, Robin and Blattmann, Andreas and Lorenz, Dominik and Esser, Patrick and Ommer, Bj{\"o}rn},
  title = {High-Resolution Image Synthesis with Latent Diffusion Models},
  booktitle = {Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition},
  year = {2022},
  pages = {10684--10695},
}
@inproceedings{ho2020denoising,
  author = {Ho, Jonathan and Jain, Ajay and Abbeel, Pieter},
  title = {Denoising Diffusion Probabilistic Models},
  booktitle = {Advances in Neural Information Processing Systems},
  volume = {33},
  year = {2020},
  pages = {6840--6851},
}
@inproceedings{radford2021learning,
  author = {Radford, Alec and Kim, Jong Wook and Hallacy, Chris and others},
  title = {Learning Transferable Visual Models From Natural Language Supervision},
  booktitle = {International Conference on Machine Learning},
  publisher = {PMLR},
  year = {2021},
  pages = {8748--8763},
}
@article{ranftl2020towards,
  author = {Ranftl, Ren{\'e} and Lasinger, Katrin and Hafner, David and Schindler, Konrad and Koltun, Vladlen},
  title = {Towards Robust Monocular Depth Estimation: Mixing Datasets for Zero-shot Cross-dataset Transfer},
  journal = {IEEE Transactions on Pattern Analysis and Machine Intelligence},
  year = {2022},
  volume = {44},
  number = {3},
  pages = {1623--1637},
}
@online{song2020denoising,
  author = {Song, Jiaming and Meng, Chenlin and Ermon, Stefano},
  title = {Denoising Diffusion Implicit Models},
  year = {2020},
  url = {https://arxiv.org/abs/2010.02502},
}
@inproceedings{gatys2016image,
  author = {Gatys, Leon A. and Ecker, Alexander S. and Bethge, Matthias},
  title = {Image Style Transfer Using Convolutional Neural Networks},
  booktitle = {Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition},
  year = {2016},
  pages = {2414--2423},
}
@inproceedings{sohl2015deep,
  author = {Sohl-Dickstein, Jascha and Weiss, Eric and Maheswaranathan, Niru and Ganguli, Surya},
  title = {Deep Unsupervised Learning using Nonequilibrium Thermodynamics},
  booktitle = {International Conference on Machine Learning},
  publisher = {PMLR},
  year = {2015},
  pages = {2256--2265},
}
@inproceedings{deng2019arcface,
  author = {Deng, Jiankang and Guo, Jia and Xue, Niannan and Zafeiriou, Stefanos},
  title = {{ArcFace}: Additive Angular Margin Loss for Deep Face Recognition},
  booktitle = {Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition},
  year = {2019},
  pages = {4690--4699},
}
"""


def write_info_tex(data: dict) -> None:
    ctitle = data["ctitle"] or "基于扩散模型的人物照片多风格生成研究"
    first, second = split_title_for_cover(ctitle)
    etitle = "Multi-Style Portrait Photo Generation Based on Diffusion Models"
    path = DOCS / "info.tex"
    path.write_text(
        f"""%%
% Auto-generated — edit personal fields below
%%
\\covertitlefirst{{{latex_escape(first)}}}
\\covertitlesecond{{{latex_escape(second)}}}
\\etitlefirst{{Multi-Style Portrait Generation}}
\\etitlesecond{{Based on Diffusion Models}}
\\ctitle{{{latex_escape(ctitle)}}}
\\etitle{{{etitle}}}
\\author{{请填写姓名}}
\\cauthor{{请填写\\ 姓\\ 名}}
\\eauthor{{Please Fill Name}}
\\studentid{{请填写学号}}
\\cschool{{请填写院系}}
\\cmajor{{请填写专业}}
\\emajor{{Please fill major}}
\\cmentor{{请填写导师\\ （职称）}}
\\ementor{{Prof. Please Fill}}
""",
        encoding="utf-8",
    )
    print("Wrote", path)


def write_abstract_tex(data: dict) -> None:
    ca = data.get("cabstract") or "（请从 Word 核对摘要）"
    ck = data.get("ckeywords") or "扩散模型，人物照片风格化"
    ea = data.get("eabstract") or "Please edit English abstract."
    ek = data.get("ekeywords") or "diffusion model, portrait stylization"
    ck_tex = ck.replace("，", "，").replace(",", "，")
    if "，" not in ck_tex and "、" in ck_tex:
        ck_tex = ck_tex.replace("、", "，")
    path = DOCS / "abstract.tex"
    path.write_text(
        f"""%%
% Auto-generated from Word
%%
\\cabstract{{

{latex_escape(ca)}

}}
\\ckeywords{{{latex_escape(ck_tex)}}}

\\eabstract{{

{latex_escape(ea)}

}}
\\ekeywords{{{latex_escape(ek)}}}
""",
        encoding="utf-8",
    )
    print("Wrote", path)


def write_chapters(data: dict) -> None:
    chapters = data["chapters"]
    chap_files = ["chap01.tex", "chap02.tex", "chap03.tex", "chap04.tex", "chap05.tex"]
    for i, fn in enumerate(chap_files):
        if i < len(chapters):
            title, content = chapters[i]
            body = content
        else:
            title = "（空章）"
            body = "\\chapter{（空章）}\n\n% 无对应 Word 章节\n"
        path = DOCS / fn
        hdr = f"%% Auto-generated from Word — {title}\n\n"
        path.write_text(hdr + body, encoding="utf-8")
        print("Wrote", path)


def patch_main_tex() -> None:
    text = MAIN_TEX.read_text(encoding="utf-8")
    if r"\nocite{*}" in text:
        return
    text = text.replace(
        "\\backmatter\n% 参考文献",
        "\\backmatter\n\\nocite{*}\n% 参考文献",
    )
    MAIN_TEX.write_text(text, encoding="utf-8")
    print("Patched", MAIN_TEX)


def main() -> None:
    if not DOCX.is_file():
        raise SystemExit(f"Missing {DOCX}")
    if not DOCS.is_dir():
        raise SystemExit(f"Missing {TEX_ROOT} — copy sysu-thesis template first.")

    data = extract_from_docx()
    write_info_tex(data)
    write_abstract_tex(data)
    write_chapters(data)
    MAIN_BIB.write_text(MAIN_BIB_CONTENT, encoding="utf-8")
    print("Wrote", MAIN_BIB)
    patch_main_tex()


if __name__ == "__main__":
    main()
