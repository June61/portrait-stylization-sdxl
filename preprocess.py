"""
图像预处理模块：Canny 边缘检测与 MiDaS 深度估计
"""
import os

import cv2
import numpy as np
import torch
from PIL import Image

from config import (
    CANNY_LOW_THRESHOLD,
    CANNY_HIGH_THRESHOLD,
    DEVICE,
    DEFAULT_IMAGE_SIZE,
    MIDAS_REPO_DIR,
    MIDAS_DPT_WEIGHTS,
    MIDAS_INFER_DEVICE,
    PROJECT_ROOT,
)


def resize_image(image: Image.Image, target_size: int = DEFAULT_IMAGE_SIZE) -> Image.Image:
    """将图像调整至目标尺寸，保持宽高为 64 的倍数"""
    w, h = image.size
    ratio = target_size / max(w, h)
    new_w = int(round(ratio * w / 64) * 64)
    new_h = int(round(ratio * h / 64) * 64)
    return image.resize((new_w, new_h), Image.BILINEAR)


def pil_to_cv2(image: Image.Image) -> np.ndarray:
    arr = np.array(image)
    if arr.ndim == 2:
        return arr
    return cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)


def cv2_to_pil(image: np.ndarray) -> Image.Image:
    if image.ndim == 2:
        return Image.fromarray(image).convert("RGB")
    return Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))


# ── Canny 边缘检测 ─────────────────────────────────────────

def extract_canny(
    image: Image.Image,
    low_threshold: int = CANNY_LOW_THRESHOLD,
    high_threshold: int = CANNY_HIGH_THRESHOLD,
    target_size: int = DEFAULT_IMAGE_SIZE,
) -> Image.Image:
    """
    对输入图像进行 Canny 边缘检测。

    Args:
        image: PIL 格式的输入图像
        low_threshold: Canny 低阈值
        high_threshold: Canny 高阈值
        target_size: 输出图像长边尺寸

    Returns:
        PIL 格式的边缘图（RGB 三通道）
    """
    image = resize_image(image, target_size)
    cv_img = pil_to_cv2(image)
    edges = cv2.Canny(cv_img, low_threshold, high_threshold)
    edge_pil = Image.fromarray(edges).convert("RGB")
    return edge_pil


# ── MiDaS 深度估计 ─────────────────────────────────────────

_depth_model = None
_depth_transform = None

_MIDAS_HUB_REMOTE = "isl-org/MiDaS"


def _hub_load(repo, model: str, **kwargs):
    try:
        return torch.hub.load(repo, model, **kwargs, trust_repo=True)
    except TypeError:
        return torch.hub.load(repo, model, **kwargs)


def _torch_load_checkpoint(path: str):
    try:
        return torch.load(path, map_location="cpu", weights_only=True)
    except TypeError:
        return torch.load(path, map_location="cpu")


def _midas_local_ready() -> bool:
    hubconf = os.path.join(MIDAS_REPO_DIR, "hubconf.py")
    return os.path.isfile(hubconf) and os.path.isfile(MIDAS_DPT_WEIGHTS)


def _load_depth_model():
    """懒加载 MiDaS DPT-Large：优先本地 models/midas/（见 setup_midas_local.py），否则 torch.hub。"""
    global _depth_model, _depth_transform
    if _depth_model is not None:
        return _depth_model, _depth_transform

    if _midas_local_ready():
        repo = os.path.normpath(os.path.abspath(MIDAS_REPO_DIR))
        print(f"[preprocess] MiDaS 使用本地仓库: {repo}（推理设备: {MIDAS_INFER_DEVICE}）")
        _depth_model = _hub_load(repo, "DPT_Large", pretrained=False, source="local")
        state = _torch_load_checkpoint(MIDAS_DPT_WEIGHTS)
        _depth_model.load_state_dict(state)
        _depth_model.eval().to(MIDAS_INFER_DEVICE)
        midas_transforms = _hub_load(repo, "transforms", source="local")
        _depth_transform = midas_transforms.dpt_transform
        return _depth_model, _depth_transform

    print(f"[preprocess] MiDaS 未在本地就绪（缺少 {MIDAS_REPO_DIR}/hubconf.py 或 {MIDAS_DPT_WEIGHTS}），尝试 torch.hub …")
    print(f"[preprocess] 可运行: python {os.path.join(PROJECT_ROOT, 'setup_midas_local.py')}")
    _depth_model = _hub_load(_MIDAS_HUB_REMOTE, "DPT_Large", pretrained=True)
    _depth_model.eval().to(MIDAS_INFER_DEVICE)
    midas_transforms = _hub_load(_MIDAS_HUB_REMOTE, "transforms")
    _depth_transform = midas_transforms.dpt_transform
    return _depth_model, _depth_transform


def extract_depth(
    image: Image.Image,
    target_size: int = DEFAULT_IMAGE_SIZE,
) -> Image.Image:
    """
    使用 MiDaS DPT-Large 估计单目深度。

    Args:
        image: PIL 格式的输入图像
        target_size: 输出图像长边尺寸

    Returns:
        PIL 格式的深度图（RGB 三通道，近处亮远处暗）
    """
    image = resize_image(image, target_size)
    model, transform = _load_depth_model()

    cv_img = pil_to_cv2(image)
    cv_img_rgb = cv2.cvtColor(cv_img, cv2.COLOR_BGR2RGB)
    input_batch = transform(cv_img_rgb).to(MIDAS_INFER_DEVICE)

    with torch.no_grad():
        prediction = model(input_batch)
        prediction = torch.nn.functional.interpolate(
            prediction.unsqueeze(1),
            size=image.size[::-1],  # (H, W)
            mode="bicubic",
            align_corners=False,
        ).squeeze()

    depth = prediction.cpu().numpy()
    depth_min, depth_max = depth.min(), depth.max()
    if depth_max - depth_min > 1e-6:
        depth_normalized = (depth - depth_min) / (depth_max - depth_min) * 255.0
    else:
        depth_normalized = np.zeros_like(depth)

    depth_uint8 = depth_normalized.astype(np.uint8)
    depth_pil = Image.fromarray(depth_uint8).convert("RGB")
    return depth_pil


def extract_condition(
    image: Image.Image,
    condition_type: str = "canny",
    target_size: int = DEFAULT_IMAGE_SIZE,
    **kwargs,
) -> Image.Image:
    """
    统一条件提取接口。

    Args:
        image: 输入图像
        condition_type: "canny" 或 "depth"
        target_size: 目标尺寸

    Returns:
        条件图像
    """
    if condition_type == "canny":
        return extract_canny(image, target_size=target_size, **kwargs)
    elif condition_type == "depth":
        return extract_depth(image, target_size=target_size)
    else:
        raise ValueError(f"不支持的条件类型: {condition_type}，仅支持 'canny' 或 'depth'")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("用法: python preprocess.py <图片路径> [canny|depth]")
        sys.exit(1)

    img_path = sys.argv[1]
    cond_type = sys.argv[2] if len(sys.argv) > 2 else "canny"

    img = Image.open(img_path).convert("RGB")
    result = extract_condition(img, cond_type)
    out_path = f"condition_{cond_type}.png"
    result.save(out_path)
    print(f"条件图已保存: {out_path}")
