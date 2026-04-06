# -*- coding: utf-8 -*-
"""
将浏览器下载的 Hugging Face 零散文件按 diffusers / transformers 目录归类到:

    models/hf_local/sdxl-base/
    models/hf_local/controlnet-canny-sdxl/
    models/hf_local/ip-adapter/

用法（在 portrait_stylization 目录下）:
    python organize_hf_downloads.py
    python organize_hf_downloads.py --downloads "D:\\MyDownloads"

下载完成后若有大文件（.safetensors / .bin），可再次运行本脚本；
也可把大文件手动放进 README 中说明的子目录。

完成后设置环境变量启用本地权重（见 models/hf_local/README.txt）:
    set PORTRAIT_USE_LOCAL_MODELS=1
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys


DEFAULT_DOWNLOADS = os.path.join(os.environ.get("USERPROFILE", ""), "Downloads")


def _project_root() -> str:
    return os.path.dirname(os.path.abspath(__file__))


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _is_controlnet_root_config(path: str) -> bool:
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d.get("_class_name") == "ControlNetModel"
    except (OSError, json.JSONDecodeError):
        return False


def _is_sdxl_model_index(path: str) -> bool:
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d.get("_class_name") == "StableDiffusionXLPipeline"
    except (OSError, json.JSONDecodeError):
        return False


def _fix_vision_config(src_path: str, dst_path: str) -> None:
    with open(src_path, encoding="utf-8") as f:
        d = json.load(f)
    d.pop("architectures", None)
    d["architectures"] = ["CLIPVisionModelWithProjection"]
    _ensure_dir(os.path.dirname(dst_path))
    with open(dst_path, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=2, ensure_ascii=False)


def _copy_if_exists(src: str, dst: str) -> bool:
    if not os.path.isfile(src):
        return False
    _ensure_dir(os.path.dirname(dst))
    shutil.copy2(src, dst)
    return True


def organize(downloads: str, dry_run: bool) -> None:
    root = _project_root()
    base = os.path.join(root, "models", "hf_local")
    sdxl = os.path.join(base, "sdxl-base")
    cn = os.path.join(base, "controlnet-canny-sdxl")
    ipa = os.path.join(base, "ip-adapter")

    if dry_run:
        print("[dry-run] would write under:", base)
    else:
        _ensure_dir(sdxl)
        _ensure_dir(cn)
        _ensure_dir(ipa)

    plan: list[tuple[str, str, str]] = []

    mi = os.path.join(downloads, "model_index.json")
    if os.path.isfile(mi) and _is_sdxl_model_index(mi):
        plan.append((mi, os.path.join(sdxl, "model_index.json"), "copy"))

    sc = os.path.join(downloads, "scheduler_config.json")
    if os.path.isfile(sc):
        plan.append((sc, os.path.join(sdxl, "scheduler", "scheduler_config.json"), "copy"))

    pairs_tok = [
        ("merges.txt", "tokenizer", "merges.txt"),
        ("special_tokens_map.json", "tokenizer", "special_tokens_map.json"),
        ("tokenizer_config.json", "tokenizer", "tokenizer_config.json"),
        ("vocab.json", "tokenizer", "vocab.json"),
    ]
    for src_name, sub, dst_name in pairs_tok:
        src = os.path.join(downloads, src_name)
        if os.path.isfile(src):
            plan.append((src, os.path.join(sdxl, sub, dst_name), "copy"))

    t2 = [
        ("merges.txt", os.path.join(sdxl, "tokenizer_2", "merges.txt")),
        ("vocab.json", os.path.join(sdxl, "tokenizer_2", "vocab.json")),
    ]
    for src_name, dst in t2:
        src = os.path.join(downloads, src_name)
        if os.path.isfile(src):
            plan.append((src, dst, "copy"))

    st2 = os.path.join(downloads, "special_tokens_map (2).json")
    if os.path.isfile(st2):
        plan.append((st2, os.path.join(sdxl, "tokenizer_2", "special_tokens_map.json"), "copy"))
    tc2 = os.path.join(downloads, "tokenizer_config (2).json")
    if os.path.isfile(tc2):
        plan.append((tc2, os.path.join(sdxl, "tokenizer_2", "tokenizer_config.json"), "copy"))

    te2 = os.path.join(downloads, "config (2).json")
    if os.path.isfile(te2):
        with open(te2, encoding="utf-8") as f:
            j = json.load(f)
        if j.get("architectures") == ["CLIPTextModelWithProjection"]:
            plan.append((te2, os.path.join(sdxl, "text_encoder_2", "config.json"), "copy"))

    unet_cfg = os.path.join(downloads, "config (3).json")
    if os.path.isfile(unet_cfg):
        with open(unet_cfg, encoding="utf-8") as f:
            j = json.load(f)
        if j.get("_class_name") == "UNet2DConditionModel":
            plan.append((unet_cfg, os.path.join(sdxl, "unet", "config.json"), "copy"))

    vae_cfg = os.path.join(downloads, "config (4).json")
    if os.path.isfile(vae_cfg):
        with open(vae_cfg, encoding="utf-8") as f:
            j = json.load(f)
        if j.get("_class_name") == "AutoencoderKL":
            plan.append((vae_cfg, os.path.join(sdxl, "vae", "config.json"), "copy"))

    vision_cfg = os.path.join(downloads, "config (1).json")
    if os.path.isfile(vision_cfg):
        plan.append((vision_cfg, os.path.join(ipa, "sdxl_models", "image_encoder", "config.json"), "vision_fix"))

    cn_cfg = os.path.join(downloads, "config.json")
    if os.path.isfile(cn_cfg) and _is_controlnet_root_config(cn_cfg):
        plan.append((cn_cfg, os.path.join(cn, "config.json"), "copy"))

    for extra, dst_sub in [
        ("README.md", "README.md"),
        ("gitattributes", ".gitattributes"),
    ]:
        src = os.path.join(downloads, extra)
        if os.path.isfile(src):
            plan.append((src, os.path.join(cn, dst_sub), "copy"))

    if not dry_run:
        for src, dst, kind in plan:
            if kind == "vision_fix":
                _fix_vision_config(src, dst)
                print("[ok] vision config ->", dst)
            else:
                if _copy_if_exists(src, dst):
                    print("[ok]", os.path.basename(src), "->", dst)

    else:
        for src, dst, kind in plan:
            print("[plan]", kind, src, "->", dst)

    # SDXL VAE fp16 在 Hub 上约 167MB，文件名 diffusion_pytorch_model.fp16.safetensors 在 Downloads 中可唯一识别
    vae_fp16 = os.path.join(downloads, "diffusion_pytorch_model.fp16.safetensors")
    if os.path.isfile(vae_fp16):
        sz = os.path.getsize(vae_fp16)
        lo, hi = 155 * 1024 * 1024, 190 * 1024 * 1024
        if lo <= sz <= hi:
            dst_vae = os.path.join(sdxl, "vae", "diffusion_pytorch_model.fp16.safetensors")
            if dry_run:
                print("[plan] copy", vae_fp16, "->", dst_vae, f"({sz // (1024 * 1024)} MiB)")
            elif _copy_if_exists(vae_fp16, dst_vae):
                print("[ok] diffusion_pytorch_model.fp16.safetensors ->", dst_vae)

    # 大权重文件名在多个仓库重复（如 model.fp16.safetensors），无法自动区分来源，请按 README / MISSING_WEIGHTS 手动放入子目录。
    miss = os.path.join(base, "MISSING_WEIGHTS.txt")
    if not dry_run and os.path.isfile(miss):
        print("\n清单（未自动改写）:", miss)

    print("\n说明: 未完成的 .crdownload 不会被复制；请等浏览器下完后再运行本脚本。")


def main() -> None:
    ap = argparse.ArgumentParser(description="归类 Downloads 中的 HF 模型文件到 models/hf_local/")
    ap.add_argument(
        "--downloads",
        default=DEFAULT_DOWNLOADS,
        help="下载目录（默认 %%USERPROFILE%%\\Downloads）",
    )
    ap.add_argument("--dry-run", action="store_true", help="只打印计划不复制")
    args = ap.parse_args()
    dl = os.path.expandvars(os.path.expanduser(args.downloads))
    if not os.path.isdir(dl):
        print("Downloads 目录不存在:", dl, file=sys.stderr)
        sys.exit(1)
    organize(dl, args.dry_run)


if __name__ == "__main__":
    main()
