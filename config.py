"""
全局配置：模型路径、生成参数、实验设置
"""
import os
import torch

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE = torch.float16 if DEVICE == "cuda" else torch.float32

# ── 数据目录（模型路径依赖 PROJECT_ROOT）──────────────────
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
_HF_LOCAL = os.path.join(PROJECT_ROOT, "models", "hf_local")
_USE_LOCAL_MODELS = os.environ.get("PORTRAIT_USE_LOCAL_MODELS", "").strip().lower() in (
    "1",
    "true",
    "yes",
)


def _sdxl_local_dir() -> str:
    return os.path.join(_HF_LOCAL, "sdxl-base")


def _cn_canny_local_dir() -> str:
    return os.path.join(_HF_LOCAL, "controlnet-canny-sdxl")


def _cn_depth_local_dir() -> str:
    return os.path.join(_HF_LOCAL, "controlnet-depth-sdxl")


def _ip_adapter_local_dir() -> str:
    return os.path.join(_HF_LOCAL, "ip-adapter")


# ── 模型路径 ──────────────────────────────────────────────
BASE_MODEL_PATH = "stabilityai/stable-diffusion-xl-base-1.0"
IMAGE_ENCODER_PATH = "h94/IP-Adapter"
IP_ADAPTER_CKPT = "sdxl_models/ip-adapter_sdxl.bin"

CONTROLNET_CANNY_PATH = "diffusers/controlnet-canny-sdxl-1.0"
CONTROLNET_DEPTH_PATH = "diffusers/controlnet-depth-sdxl-1.0"


def _controlnet_has_weights(cn_dir: str) -> bool:
    return os.path.isfile(os.path.join(cn_dir, "diffusion_pytorch_model.safetensors")) or os.path.isfile(
        os.path.join(cn_dir, "diffusion_pytorch_model.fp16.safetensors")
    )


if _USE_LOCAL_MODELS:
    if os.path.isfile(os.path.join(_sdxl_local_dir(), "model_index.json")):
        BASE_MODEL_PATH = _sdxl_local_dir()
    if os.path.isfile(os.path.join(_cn_canny_local_dir(), "config.json")) and _controlnet_has_weights(
        _cn_canny_local_dir()
    ):
        CONTROLNET_CANNY_PATH = _cn_canny_local_dir()
    if os.path.isfile(os.path.join(_cn_depth_local_dir(), "config.json")) and _controlnet_has_weights(
        _cn_depth_local_dir()
    ):
        CONTROLNET_DEPTH_PATH = _cn_depth_local_dir()
    _ipa_root = _ip_adapter_local_dir()
    if os.path.isfile(os.path.join(_ipa_root, "sdxl_models", "image_encoder", "config.json")):
        IMAGE_ENCODER_PATH = _ipa_root
    _bin = os.path.join(_ipa_root, "sdxl_models", "ip-adapter_sdxl.bin")
    _saf = os.path.join(_ipa_root, "sdxl_models", "ip-adapter_sdxl.safetensors")
    if os.path.isfile(_bin):
        IP_ADAPTER_CKPT = _bin
    elif os.path.isfile(_saf):
        IP_ADAPTER_CKPT = _saf
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
PORTRAIT_DIR = os.path.join(DATA_DIR, "portraits")
STYLE_DIR = os.path.join(DATA_DIR, "styles")
RESULT_DIR = os.path.join(PROJECT_ROOT, "results")

# ── 生成默认参数 ──────────────────────────────────────────
DEFAULT_PROMPT = "a person, masterpiece, best quality, high quality"
DEFAULT_NEGATIVE_PROMPT = (
    "text, watermark, lowres, low quality, worst quality, "
    "deformed, glitch, low contrast, noisy, saturation, blurry"
)
DEFAULT_STYLE_SCALE = 1.0
DEFAULT_CONTROLNET_SCALE = 0.6
DEFAULT_GUIDANCE_SCALE = 5.0
DEFAULT_NUM_STEPS = 30
DEFAULT_SEED = 42
DEFAULT_IMAGE_SIZE = 1024

# 低显存：在初始化 PortraitStylizer(..., low_vram=True) 或环境变量 PORTRAIT_LOW_VRAM=1
LOW_VRAM_FROM_ENV = os.environ.get("PORTRAIT_LOW_VRAM", "").strip().lower() in (
    "1", "true", "yes",
)

# ── InstantStyle 注意力层设置 ─────────────────────────────
STYLE_BLOCKS_ONLY = ["up_blocks.0.attentions.1"]
STYLE_AND_LAYOUT_BLOCKS = [
    "up_blocks.0.attentions.1",
    "down_blocks.2.attentions.1",
]
ORIGINAL_IP_ADAPTER_BLOCKS = ["block"]

# ── Canny 边缘检测参数 ───────────────────────────────────
CANNY_LOW_THRESHOLD = 50
CANNY_HIGH_THRESHOLD = 200

# ── MiDaS（depth 条件图预处理）──────────────────────────────
# 若仓库与权重均在本地，则无需访问 GitHub。准备方式：python setup_midas_local.py
_MIDAS_DIR = os.path.join(PROJECT_ROOT, "models", "midas")
MIDAS_REPO_DIR = os.environ.get("PORTRAIT_MIDAS_REPO", "").strip() or os.path.join(_MIDAS_DIR, "MiDaS")
MIDAS_DPT_WEIGHTS = os.environ.get("PORTRAIT_MIDAS_WEIGHTS", "").strip() or os.path.join(
    _MIDAS_DIR, "dpt_large_384.pt"
)
# MiDaS 深度图推理设备：默认 CPU，避免与 SDXL 同卡争显存（6GB 等小显存必用）
MIDAS_INFER_DEVICE = os.environ.get("PORTRAIT_MIDAS_DEVICE", "cpu").strip() or "cpu"

# ── 评估指标设置 ──────────────────────────────────────────
# 本地 CLIP（网页下载后放入 models/clip-vit-large-patch14/）；若目录不存在则回退 Hub 名
_CLIP_LOCAL = os.path.join(PROJECT_ROOT, "models", "clip-vit-large-patch14")
CLIP_MODEL_NAME = (
    _CLIP_LOCAL if os.path.isfile(os.path.join(_CLIP_LOCAL, "config.json")) else "openai/clip-vit-large-patch14"
)
