"""
评估指标模块：
1. CLIP 风格相似度 —— 衡量生成图像与风格参考图的风格一致性
2. 身份保持度   —— 衡量生成图像与原始人物照片的人脸身份相似度
3. CLIP 文本一致性 —— 衡量生成图像与文本提示词的匹配度

环境变量 PORTRAIT_CLIP_DEVICE：设为 cpu 可在小显存下将 CLIP 放 CPU，避免与 SDXL 争显存（批量实验第二套管线时常需）。
"""
import os
from typing import Dict, List, Optional

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

from config import CLIP_MODEL_NAME, DEVICE


# ═══════════════════════════════════════════════════════════
#  CLIP 相关指标
# ═══════════════════════════════════════════════════════════

_clip_model = None
_clip_processor = None


def _clip_device() -> str:
    d = os.environ.get("PORTRAIT_CLIP_DEVICE", "").strip().lower()
    if d in ("cpu", "cuda"):
        if d == "cuda" and not torch.cuda.is_available():
            return "cpu"
        return d
    return DEVICE


def _load_clip():
    global _clip_model, _clip_processor
    if _clip_model is not None:
        return _clip_model, _clip_processor
    dev = _clip_device()
    print(f"[Eval] 加载 CLIP 模型… (设备: {dev})")
    _clip_model = CLIPModel.from_pretrained(CLIP_MODEL_NAME).to(dev).eval()
    _clip_processor = CLIPProcessor.from_pretrained(CLIP_MODEL_NAME)
    return _clip_model, _clip_processor


@torch.no_grad()
def clip_image_embedding(image: Image.Image) -> torch.Tensor:
    """提取单张图像的 CLIP 特征向量（归一化）"""
    model, processor = _load_clip()
    inputs = processor(images=image, return_tensors="pt").to(_clip_device())
    emb = model.get_image_features(**inputs)
    return F.normalize(emb, dim=-1)


@torch.no_grad()
def clip_text_embedding(text: str) -> torch.Tensor:
    """提取文本的 CLIP 特征向量（归一化）"""
    model, processor = _load_clip()
    inputs = processor(text=[text], return_tensors="pt", padding=True).to(_clip_device())
    emb = model.get_text_features(**inputs)
    return F.normalize(emb, dim=-1)


def clip_style_similarity(
    generated: Image.Image,
    style_ref: Image.Image,
) -> float:
    """
    计算生成图与风格参考图的 CLIP 余弦相似度。
    值域 [-1, 1]，越接近 1 表示风格越相似。
    """
    emb_gen = clip_image_embedding(generated)
    emb_ref = clip_image_embedding(style_ref)
    sim = F.cosine_similarity(emb_gen, emb_ref).item()
    return sim


def clip_text_consistency(
    generated: Image.Image,
    prompt: str,
) -> float:
    """计算生成图与文本提示词的 CLIP 余弦相似度"""
    emb_img = clip_image_embedding(generated)
    emb_txt = clip_text_embedding(prompt)
    sim = F.cosine_similarity(emb_img, emb_txt).item()
    return sim


# ═══════════════════════════════════════════════════════════
#  人脸身份保持度（基于 insightface）
# ═══════════════════════════════════════════════════════════

_face_app = None


def _load_face_model():
    global _face_app
    if _face_app is not None:
        return _face_app
    try:
        from insightface.app import FaceAnalysis
        print("[Eval] 加载人脸识别模型...")
        _face_app = FaceAnalysis(
            name="buffalo_l",
            providers=["CUDAExecutionProvider", "CPUExecutionProvider"],
        )
        _face_app.prepare(ctx_id=0 if DEVICE == "cuda" else -1, det_size=(640, 640))
    except ImportError:
        print("[Eval] 警告: insightface 未安装，身份保持度指标不可用。")
        _face_app = None
    return _face_app


def face_identity_score(
    generated: Image.Image,
    original: Image.Image,
) -> Optional[float]:
    """
    计算生成图与原始人物图的人脸身份余弦相似度。

    Returns:
        相似度分数 [0, 1]，或 None（未检测到人脸时）
    """
    app = _load_face_model()
    if app is None:
        return None

    gen_arr = np.array(generated)[:, :, ::-1]  # RGB -> BGR
    ori_arr = np.array(original)[:, :, ::-1]

    faces_gen = app.get(gen_arr)
    faces_ori = app.get(ori_arr)

    if not faces_gen or not faces_ori:
        return None

    emb_gen = faces_gen[0].embedding
    emb_ori = faces_ori[0].embedding

    emb_gen = emb_gen / np.linalg.norm(emb_gen)
    emb_ori = emb_ori / np.linalg.norm(emb_ori)
    sim = float(np.dot(emb_gen, emb_ori))
    return max(0.0, sim)


# ═══════════════════════════════════════════════════════════
#  综合评估
# ═══════════════════════════════════════════════════════════

def evaluate_single(
    generated: Image.Image,
    style_ref: Image.Image,
    portrait_orig: Image.Image,
    prompt: str = "",
) -> Dict[str, Optional[float]]:
    """
    对单张生成图进行综合评估。

    Returns:
        包含各项指标的字典：
        - style_similarity: CLIP 风格相似度
        - text_consistency: CLIP 文本一致性
        - identity_score: 人脸身份保持度
    """
    metrics = {
        "style_similarity": clip_style_similarity(generated, style_ref),
    }
    if prompt:
        metrics["text_consistency"] = clip_text_consistency(generated, prompt)
    else:
        metrics["text_consistency"] = None

    metrics["identity_score"] = face_identity_score(generated, portrait_orig)
    return metrics


def evaluate_batch(
    results: List[dict],
    prompt: str = "",
) -> Dict[str, float]:
    """
    对批量实验结果进行评估并计算均值。

    Args:
        results: batch_generate 返回的结果列表，每项需含
                 output, portrait, style 路径
        prompt: 统一的文本提示词

    Returns:
        各指标的均值字典
    """
    all_metrics = []
    for item in results:
        gen = Image.open(item["output"]).convert("RGB")
        style = Image.open(item["style"]).convert("RGB")
        portrait = Image.open(item["portrait"]).convert("RGB")

        m = evaluate_single(gen, style, portrait, prompt)
        all_metrics.append(m)
        print(f"  {os.path.basename(item['output'])}: "
              f"style={m['style_similarity']:.4f}, "
              f"text={m.get('text_consistency', 'N/A')}, "
              f"id={m.get('identity_score', 'N/A')}")

    avg = {}
    for key in ["style_similarity", "text_consistency", "identity_score"]:
        valid = [m[key] for m in all_metrics if m[key] is not None]
        avg[f"avg_{key}"] = float(np.mean(valid)) if valid else None

    print(f"\n[评估均值] {avg}")
    return avg


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 4:
        print("用法: python evaluate.py <生成图> <风格图> <原始人物图> [提示词]")
        sys.exit(1)

    gen = Image.open(sys.argv[1]).convert("RGB")
    style = Image.open(sys.argv[2]).convert("RGB")
    portrait = Image.open(sys.argv[3]).convert("RGB")
    p = sys.argv[4] if len(sys.argv) > 4 else ""

    metrics = evaluate_single(gen, style, portrait, p)
    print("评估结果:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")
