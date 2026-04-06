# -*- coding: utf-8 -*-
"""
下载「未列入 prepare_experiment_data.py 公开清单」的演示图片到选题根目录「网页上传图片」。

- 人物照：Picsum 固定 ID（可复现；仅作界面/录屏演示，正式论文人脸数据集请按学校要求替换）。
- 风格参考：OpenCV 官方 samples（master）中的 HappyFish.jpg（不在本工程 STYLES 下载列表里）。

用法（在 portrait_stylization 目录下）:
  python download_extra_demo_images.py
"""
from __future__ import annotations

import os
import urllib.request

THESIS_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(THESIS_ROOT, "网页上传图片")

# Picsum 会 302 到最终 CDN，需跟随重定向
_OPENER = urllib.request.build_opener(urllib.request.HTTPRedirectHandler)
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# 固定 ID，避免每次随机；与 data/portraits、p01~p06 无重叠
PICSUM_PORTRAIT = "https://picsum.photos/id/1027/600/800"

# OpenCV samples，不在 prepare_experiment_data.STYLES 的 6 个文件名中
OPENCV_HAPPY_FISH = (
    "https://raw.githubusercontent.com/opencv/opencv/master/samples/data/HappyFish.jpg"
)

TASKS: list[tuple[str, str, str]] = [
    ("人物照片_非工程数据集_Picsum.jpg", PICSUM_PORTRAIT, "Picsum 固定 id=1027，演示用"),
    ("风格参考_非工程数据集_OpenCV_HappyFish.jpg", OPENCV_HAPPY_FISH, "OpenCV samples BSD"),
]


def _download(url: str, dest: str, timeout: int = 120) -> int:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with _OPENER.open(req, timeout=timeout) as resp:
        data = resp.read()
    if len(data) < 800:
        raise RuntimeError(f"文件过小，可能下载失败: {len(data)} bytes")
    with open(dest, "wb") as f:
        f.write(data)
    return len(data)


def main() -> None:
    note_path = os.path.join(OUT_DIR, "非工程数据集图片来源.txt")
    lines = [
        "以下文件由 download_extra_demo_images.py 生成，不在 prepare_experiment_data.py 的默认下载列表中。",
        "",
    ]
    for name, url, lic in TASKS:
        path = os.path.join(OUT_DIR, name)
        try:
            n = _download(url, path)
            print(f"OK {name} ({n // 1024} KB) <- {url[:60]}...")
            lines.append(f"- {name}")
            lines.append(f"  来源: {url}")
            lines.append(f"  说明: {lic}")
            lines.append("")
        except Exception as e:
            print(f"FAIL {name}: {e}")

    with open(note_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("说明已写入:", note_path)


if __name__ == "__main__":
    main()
