# -*- coding: utf-8 -*-
"""
对「基于扩散模型的人物照片多风格生成研究.doc」等 Word 文档：
  - 全篇更新域（目录 TOC、图表目录、页码、交叉引用等）
  - 单独更新 TablesOfContents / TablesOfFigures

依赖：本机已安装 Microsoft Word，且 Python 可 import win32com（conda: pip install pywin32）。

用法（在 portrait_stylization 下）:
  python sync_thesis_doc_word.py
  python sync_thesis_doc_word.py --doc "..\\..\\基于扩散模型的人物照片多风格生成研究.doc"
  python sync_thesis_doc_word.py --export-docx
"""
from __future__ import annotations

import argparse
import os
import sys

THESIS_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
DEFAULT_DOC = os.path.join(THESIS_DIR, "基于扩散模型的人物照片多风格生成研究.doc")

WD_FORMAT_XML_DOCUMENT = 12  # .docx


def _word_app():
    import win32com.client  # type: ignore

    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    return word


def update_word_document(path: str, export_docx: str | None) -> None:
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)

    try:
        word = _word_app()
    except Exception as e:
        raise RuntimeError(
            "无法启动 Word COM。请安装 Microsoft Word，并执行: pip install pywin32"
        ) from e

    doc = None
    try:
        doc = word.Documents.Open(path, ReadOnly=False, AddToRecentFiles=False)
        print("已打开:", path, flush=True)
        try:
            doc.Repaginate()
        except Exception:
            pass

        try:
            n = int(doc.TablesOfContents.Count)
            if n == 0:
                print(
                    "提示：未检测到自动目录（TablesOfContents=0）。"
                    "请在 Word 中对各级标题使用「标题1/2/…」样式后，"
                    "使用「引用」→「目录」插入目录，保存后再运行本脚本。",
                    flush=True,
                )
            else:
                print(f"正在更新 {n} 个目录…", flush=True)
            for i in range(n, 0, -1):
                try:
                    doc.TablesOfContents(i).Update()
                except Exception:
                    pass
        except Exception:
            pass

        try:
            n = int(doc.TablesOfFigures.Count)
            for i in range(n, 0, -1):
                try:
                    doc.TablesOfFigures(i).Update()
                except Exception:
                    pass
        except Exception:
            pass

        try:
            fc = int(doc.Fields.Count)
            for i in range(fc, 0, -1):
                try:
                    doc.Fields(i).Update()
                except Exception:
                    pass
        except Exception:
            pass

        doc.Save()

        if export_docx:
            export_docx = os.path.abspath(export_docx)
            doc.SaveAs2(export_docx, FileFormat=WD_FORMAT_XML_DOCUMENT)
            print("已导出:", export_docx, flush=True)
    finally:
        if doc is not None:
            try:
                doc.Close(SaveChanges=False)
            except Exception:
                pass
        try:
            word.Quit()
        except Exception:
            pass

    print("已更新域并保存:", path, flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Word .doc/.docx 更新目录与域")
    ap.add_argument("--doc", default=DEFAULT_DOC, help="论文 .doc 或 .docx 绝对/相对路径")
    ap.add_argument(
        "--export-docx",
        action="store_true",
        help="从 .doc 另存为同名 .docx（与 .doc 同目录）；若已是 .docx 则忽略",
    )
    args = ap.parse_args()

    doc_path = args.doc
    if not os.path.isabs(doc_path):
        doc_path = os.path.normpath(os.path.join(os.getcwd(), doc_path))
    if not os.path.isfile(doc_path):
        print("未找到文件:", doc_path, file=sys.stderr)
        return 1

    base, ext = os.path.splitext(doc_path)
    ext_l = ext.lower()
    export_docx_path = base + ".docx" if ext_l == ".doc" else None

    try:
        if ext_l == ".docx":
            update_word_document(doc_path, None)
        else:
            update_word_document(
                doc_path,
                export_docx_path if args.export_docx else None,
            )
    except Exception as e:
        print(e, file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
