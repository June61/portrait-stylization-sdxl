# -*- coding: utf-8 -*-
"""
一次性下载 MiDaS 源码与 DPT-Large 权重到 models/midas/，供 preprocess.py 在断网时使用 --condition depth。

用法（在 portrait_stylization 目录）:
    python setup_midas_local.py

完成后无需再访问 GitHub 即可加载深度估计（仍需本机已安装 torch 等依赖）。
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import urllib.request
import zipfile

from config import MIDAS_DPT_WEIGHTS, MIDAS_REPO_DIR, PROJECT_ROOT

ZIP_URL = "https://github.com/isl-org/MiDaS/archive/refs/heads/master.zip"
WEIGHTS_URL = "https://github.com/isl-org/MiDaS/releases/download/v3/dpt_large_384.pt"

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def _download(url: str, dest: str, label: str) -> None:
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    print(f"下载 {label} …")
    with urllib.request.urlopen(req, timeout=120) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        n = 0
        chunk = 1024 * 1024
        while True:
            b = r.read(chunk)
            if not b:
                break
            f.write(b)
            n += len(b)
            if total:
                print(f"  {label}: {n // (1024 * 1024)} / {total // (1024 * 1024)} MiB", end="\r")
    print(f"\n  -> {dest}")


def main() -> None:
    midas_root = os.path.join(PROJECT_ROOT, "models", "midas")
    os.makedirs(midas_root, exist_ok=True)

    hubconf = os.path.join(MIDAS_REPO_DIR, "hubconf.py")
    if not os.path.isfile(hubconf):
        with tempfile.TemporaryDirectory() as td:
            zpath = os.path.join(td, "midas.zip")
            _download(ZIP_URL, zpath, "MiDaS 源码 zip")
            with zipfile.ZipFile(zpath, "r") as zf:
                zf.extractall(td)
            extracted = os.path.join(td, "MiDaS-master")
            if not os.path.isdir(extracted):
                raise RuntimeError("zip 内未找到 MiDaS-master 目录")
            if os.path.isdir(MIDAS_REPO_DIR):
                shutil.rmtree(MIDAS_REPO_DIR)
            shutil.move(extracted, MIDAS_REPO_DIR)
        print("[ok] 仓库 ->", MIDAS_REPO_DIR)
    else:
        print("[skip] 已有仓库:", MIDAS_REPO_DIR)

    if not os.path.isfile(MIDAS_DPT_WEIGHTS):
        _download(WEIGHTS_URL, MIDAS_DPT_WEIGHTS, "dpt_large_384.pt")
        print("[ok] 权重 ->", MIDAS_DPT_WEIGHTS)
    else:
        print("[skip] 已有权重:", MIDAS_DPT_WEIGHTS)

    print("\n完成。请使用 --condition depth 运行 run_single / run_experiment 等。")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("失败:", e, file=sys.stderr)
        sys.exit(1)
