# -*- coding: utf-8 -*-
"""Move misplaced section 3.6 to after section 3.5 (before chapter 4 page break)."""
import os
import zipfile

from enhance_graduation_thesis_docx import build_section_36

THESIS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOCX = os.path.join(THESIS_DIR, "毕业论文.docx")

ANCHOR_END = "实验中可通过模型搜索确定最佳参数组合。</w:t></w:r></w:p>"

TITLE_OPEN = (
    '<w:p><w:pPr><w:spacing w:after="120" w:line="360" w:lineRule="auto"/></w:pPr>'
    '<w:r><w:rPr><w:rFonts w:ascii="宋体" w:hAnsi="宋体" w:eastAsia="宋体"/>'
    '<w:b/><w:sz w:val="28"/></w:rPr>'
    '<w:t xml:space="preserve">3.6 系统实现与代码结构</w:t></w:r></w:p>'
)


def main() -> None:
    with zipfile.ZipFile(DOCX, "r") as zin:
        xml = zin.read("word/document.xml").decode("utf-8")

    if TITLE_OPEN not in xml:
        print("未找到错误位置的 3.6 标题块，跳过。")
        return

    start_bad = xml.find(TITLE_OPEN)
    sect = xml.find("<w:sectPr", start_bad)
    if sect == -1:
        raise SystemExit("sectPr not found")
    end_bad = xml.rfind("</w:p>", start_bad, sect) + len("</w:p>")
    xml_wo = xml[:start_bad] + xml[end_bad:]

    if ANCHOR_END not in xml_wo:
        raise SystemExit("anchor not found after removal")

    insert_pos = xml_wo.find(ANCHOR_END) + len(ANCHOR_END)
    block = build_section_36()
    xml_new = xml_wo[:insert_pos] + block + xml_wo[insert_pos:]

    tmp = DOCX + ".fix.zip"
    out_buf = xml_new.encode("utf-8")
    with zipfile.ZipFile(DOCX, "r") as zin:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "word/document.xml":
                    data = out_buf
                zout.writestr(item, data)
    os.replace(tmp, DOCX)
    print("已把 3.6 移到第三章末尾（第四章分页符之前）。")


if __name__ == "__main__":
    main()
