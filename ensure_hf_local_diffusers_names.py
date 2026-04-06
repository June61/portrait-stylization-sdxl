# -*- coding: utf-8 -*-
"""
diffusers 的 from_pretrained 默认查找:
  unet/vae: diffusion_pytorch_model.safetensors
  text_encoder*: model.safetensors
  controlnet-canny: diffusion_pytorch_model.safetensors

若浏览器仅下载了 *.fp16.safetensors，请运行本脚本在同一目录生成一份无 fp16 后缀的副本
（内容相同，不增加逻辑分支，仅满足加载器文件名约定）。

用法（在 portrait_stylization 目录）:
    python ensure_hf_local_diffusers_names.py
"""
from __future__ import annotations

import os
import shutil

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "hf_local")


def _copy_if_src(src: str, dst: str) -> bool:
    if not os.path.isfile(src) or os.path.isfile(dst):
        return False
    shutil.copy2(src, dst)
    print("[ok]", dst)
    return True


def main() -> None:
    pairs = [
        (
            os.path.join(ROOT, "sdxl-base", "unet", "diffusion_pytorch_model.fp16.safetensors"),
            os.path.join(ROOT, "sdxl-base", "unet", "diffusion_pytorch_model.safetensors"),
        ),
        (
            os.path.join(ROOT, "sdxl-base", "vae", "diffusion_pytorch_model.fp16.safetensors"),
            os.path.join(ROOT, "sdxl-base", "vae", "diffusion_pytorch_model.safetensors"),
        ),
        (
            os.path.join(ROOT, "sdxl-base", "text_encoder", "model.fp16.safetensors"),
            os.path.join(ROOT, "sdxl-base", "text_encoder", "model.safetensors"),
        ),
        (
            os.path.join(ROOT, "sdxl-base", "text_encoder_2", "model.fp16.safetensors"),
            os.path.join(ROOT, "sdxl-base", "text_encoder_2", "model.safetensors"),
        ),
        (
            os.path.join(ROOT, "controlnet-canny-sdxl", "diffusion_pytorch_model.fp16.safetensors"),
            os.path.join(ROOT, "controlnet-canny-sdxl", "diffusion_pytorch_model.safetensors"),
        ),
        (
            os.path.join(ROOT, "controlnet-depth-sdxl", "diffusion_pytorch_model.fp16.safetensors"),
            os.path.join(ROOT, "controlnet-depth-sdxl", "diffusion_pytorch_model.safetensors"),
        ),
    ]
    for src, dst in pairs:
        if os.path.isfile(dst):
            print("[skip exists]", dst)
        elif os.path.isfile(src):
            _copy_if_src(src, dst)
        else:
            print("[skip no src]", src)


if __name__ == "__main__":
    main()
