# -*- coding: utf-8 -*-
"""
下载公开测试用人物图与风格参考图到 data/portraits/ 与 data/styles/。

图片来源为 GitHub 官方仓库直链（OpenCV 示例图、InsightFace 包内测试图），无需登录，适合先跑通管线。
正式论文实验建议你再从 FFHQ / WikiArt 等补充更高质量、授权清晰的图片。

用法:
    python prepare_experiment_data.py
    python prepare_experiment_data.py --portraits-only
    python prepare_experiment_data.py --styles-only
"""
from __future__ import annotations

import argparse
import os
import urllib.request

# OpenCV 4.x 示例图（BSD 许可，见 OpenCV 仓库）
OPENCV_4X = "https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data"

# InsightFace 包内测试图（Apache-2.0，仓库 deepinsight/insightface）
INSIGHTFACE = (
    "https://raw.githubusercontent.com/deepinsight/insightface/master"
    "/python-package/insightface/data/images"
)

# (保存文件名, URL)
# 人物照：含清晰人脸，便于 ArcFace 身份指标；部分为经典测试图（Lena、球星照片等）
PORTRAITS: list[tuple[str, str]] = [
    ("p01_lena.jpg", f"{OPENCV_4X}/lena.jpg"),
    ("p02_messi5.jpg", f"{OPENCV_4X}/messi5.jpg"),
    ("p03_tom_hanks.png", f"{INSIGHTFACE}/Tom_Hanks_54745.png"),
    ("p04_t1.jpg", f"{INSIGHTFACE}/t1.jpg"),
    ("p05_mask_white.jpg", f"{INSIGHTFACE}/mask_white.jpg"),
    ("p06_mask_blue.jpg", f"{INSIGHTFACE}/mask_blue.jpg"),
]

# 风格参考：第一张为梵高《星月夜》扫描版（OpenCV 附带）；其余为色彩/纹理差异较大的自然与静物图，
# 用于测试管线。若论文要写「油画/水彩/动漫」等类别，请自行替换为对应艺术作品截图。
STYLES: list[tuple[str, str]] = [
    ("style_oil_starry_night.jpg", f"{OPENCV_4X}/starry_night.jpg"),
    ("style_colorful_butterfly.jpg", f"{OPENCV_4X}/butterfly.jpg"),
    ("style_still_life_fruits.jpg", f"{OPENCV_4X}/fruits.jpg"),
    ("style_texture_baboon.jpg", f"{OPENCV_4X}/baboon.jpg"),
    ("style_scene_building.jpg", f"{OPENCV_4X}/building.jpg"),
    ("style_mosaic_blox.jpg", f"{OPENCV_4X}/blox.jpg"),
]

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def _download(url: str, dest_path: str, timeout: int = 120) -> None:
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    if len(data) < 500:
        raise RuntimeError(f"文件过小，可能非图片: {url} ({len(data)} bytes)")
    with open(dest_path, "wb") as f:
        f.write(data)


def main() -> None:
    root = os.path.dirname(os.path.abspath(__file__))
    p_dir = os.path.join(root, "data", "portraits")
    s_dir = os.path.join(root, "data", "styles")
    notes = os.path.join(root, "data", "SOURCES.txt")

    ap = argparse.ArgumentParser()
    ap.add_argument("--portraits-only", action="store_true")
    ap.add_argument("--styles-only", action="store_true")
    args = ap.parse_args()

    tasks: list[tuple[str, str, str]] = []
    if not args.styles_only:
        for name, url in PORTRAITS:
            tasks.append((name, url, p_dir))
    if not args.portraits_only:
        for name, url in STYLES:
            tasks.append((name, url, s_dir))

    ok, bad = 0, []
    for name, url, d in tasks:
        path = os.path.join(d, name)
        try:
            print(f"下载 {name} ...", flush=True)
            _download(url, path)
            print(f"  -> {path} ({os.path.getsize(path) // 1024} KB)", flush=True)
            ok += 1
        except Exception as e:
            print(f"  失败: {e}")
            bad.append((name, url, str(e)))

    text = """实验数据说明（自动由 prepare_experiment_data.py 生成）

【人物照 data/portraits/】
- 来源：OpenCV 官方 samples（BSD）、InsightFace 包内测试图（Apache-2.0）。
- 数量与论文中「10 张 FFHQ」可为同一套思路：此处为便于复现的公开小样本。
- 若学校/盲审要求真实人脸数据集，请从 FFHQ、CelebA-HQ 等按许可自行选取并替换文件名。

【风格图 data/styles/】
- 包含 OpenCV 自带的《星月夜》JPEG 及若干自然/静物图，用于测试 ControlNet+InstantStyle 流程。
- 若需对应论文中的油画、水彩、卡通、动漫等标签，请从 WikiArt、正版截图等自行替换为同目录下的 jpg/png。

【许可】
- 请保留上述来源用于课程/毕业设计说明；商用请自行核对各仓库与作品版权。

"""
    with open(notes, "w", encoding="utf-8") as f:
        f.write(text)

    print(f"\n完成: 成功 {ok} 个，失败 {len(bad)} 个。")
    print(f"说明已写入: {notes}")
    if bad:
        print("失败项（可检查网络后重跑）:")
        for name, url, err in bad:
            print(f"  - {name}: {err[:80]}")


if __name__ == "__main__":
    main()
