"""
Gradio Web 界面：人物照片多风格生成系统
"""
import os

# 与批量实验默认一致：未显式设置环境变量时使用 models/hf_local（见 config.py）。
# 若只想用 Hub 缓存，启动前设置：PORTRAIT_USE_LOCAL_MODELS=0
if os.environ.get("PORTRAIT_USE_LOCAL_MODELS", "").strip() == "":
    os.environ["PORTRAIT_USE_LOCAL_MODELS"] = "1"

import random

import cv2
import numpy as np
import torch
import gradio as gr
from PIL import Image
from diffusers import ControlNetModel, StableDiffusionXLControlNetPipeline

from ip_adapter import IPAdapterXL
from preprocess import extract_canny, extract_depth, resize_image
from config import (
    BASE_MODEL_PATH,
    IMAGE_ENCODER_PATH,
    IP_ADAPTER_CKPT,
    CONTROLNET_CANNY_PATH,
    CONTROLNET_DEPTH_PATH,
    DEVICE,
    DTYPE,
    STYLE_BLOCKS_ONLY,
    STYLE_AND_LAYOUT_BLOCKS,
    ORIGINAL_IP_ADAPTER_BLOCKS,
    DEFAULT_IMAGE_SIZE,
)

MAX_SEED = np.iinfo(np.int32).max

# ── 全局模型（懒加载） ────────────────────────────────────
_pipe_canny = None
_pipe_depth = None
_current_ip_model = None
_current_condition = None
_current_style_mode = None


def _load_pipeline(condition_type: str):
    global _pipe_canny, _pipe_depth

    if condition_type == "canny" and _pipe_canny is not None:
        return _pipe_canny
    if condition_type == "depth" and _pipe_depth is not None:
        return _pipe_depth

    cn_path = CONTROLNET_CANNY_PATH if condition_type == "canny" else CONTROLNET_DEPTH_PATH
    print(f"[App] 加载 ControlNet ({condition_type})...")
    controlnet = ControlNetModel.from_pretrained(cn_path, torch_dtype=DTYPE).to(DEVICE)

    print("[App] 加载 SDXL Pipeline...")
    pipe = StableDiffusionXLControlNetPipeline.from_pretrained(
        BASE_MODEL_PATH,
        controlnet=controlnet,
        torch_dtype=DTYPE,
        add_watermarker=False,
    )
    pipe.enable_vae_tiling()
    if DEVICE == "cuda":
        try:
            pipe.enable_attention_slicing()
        except Exception:
            pass

    if condition_type == "canny":
        _pipe_canny = pipe
    else:
        _pipe_depth = pipe

    return pipe


def _get_ip_model(condition_type: str, style_mode: str):
    global _current_ip_model, _current_condition, _current_style_mode

    if (_current_ip_model is not None
            and _current_condition == condition_type
            and _current_style_mode == style_mode):
        return _current_ip_model

    pipe = _load_pipeline(condition_type)

    if style_mode == "style_only":
        target_blocks = STYLE_BLOCKS_ONLY
    elif style_mode == "style_layout":
        target_blocks = STYLE_AND_LAYOUT_BLOCKS
    else:
        target_blocks = ORIGINAL_IP_ADAPTER_BLOCKS

    print(f"[App] 加载 IP-Adapter (mode={style_mode})...")
    if DEVICE == "cuda":
        torch.cuda.empty_cache()
    ip_enc_dev = "cpu" if DEVICE == "cuda" else DEVICE
    ip_model = IPAdapterXL(
        pipe,
        IMAGE_ENCODER_PATH,
        IP_ADAPTER_CKPT,
        DEVICE,
        target_blocks=target_blocks,
        image_encoder_device=ip_enc_dev,
    )

    _current_ip_model = ip_model
    _current_condition = condition_type
    _current_style_mode = style_mode
    return ip_model


# ── 核心生成函数 ──────────────────────────────────────────

def generate(
    style_image,
    portrait_image,
    prompt,
    negative_prompt,
    condition_type,
    style_mode,
    style_scale,
    controlnet_scale,
    guidance_scale,
    num_steps,
    seed,
    randomize_seed,
    neg_content_prompt,
    neg_content_scale,
):
    if randomize_seed:
        seed = random.randint(0, MAX_SEED)

    if style_image is None:
        raise gr.Error("请上传风格参考图")

    ip_model = _get_ip_model(condition_type, style_mode)

    # 预处理条件图
    if portrait_image is not None:
        portrait_pil = resize_image(portrait_image, DEFAULT_IMAGE_SIZE)
        if condition_type == "canny":
            condition_map = extract_canny(portrait_pil)
        else:
            condition_map = extract_depth(portrait_pil)
    else:
        condition_map = Image.new("RGB", (DEFAULT_IMAGE_SIZE, DEFAULT_IMAGE_SIZE), (255, 255, 255))
        controlnet_scale = 0.0

    style_image = style_image.resize((512, 512))

    gen_kwargs = dict(
        pil_image=style_image,
        prompt=prompt,
        negative_prompt=negative_prompt,
        scale=style_scale,
        guidance_scale=guidance_scale,
        num_samples=1,
        num_inference_steps=int(num_steps),
        seed=int(seed),
        image=condition_map,
        controlnet_conditioning_scale=float(controlnet_scale),
    )

    if neg_content_prompt and neg_content_scale > 0:
        gen_kwargs["neg_content_prompt"] = neg_content_prompt
        gen_kwargs["neg_content_scale"] = neg_content_scale

    images = ip_model.generate(**gen_kwargs)
    return images, condition_map, seed


# ── Gradio 界面 ──────────────────────────────────────────

TITLE = """
<h1 align="center">基于扩散模型的人物照片多风格生成系统</h1>
<p align="center">结合 InstantStyle 风格解耦与 ControlNet 结构控制</p>
"""

DESCRIPTION = """
<b>使用说明：</b>
1. 上传一张<b>风格参考图</b>（如油画、水彩、卡通等风格的图片）
2. 上传一张<b>人物照片</b>作为结构参考
3. 选择控制条件类型（Canny 边缘 / Depth 深度）
4. 输入文本提示词，描述想要生成的内容
5. 点击 <b>生成</b> 按钮
"""


def build_ui():
    with gr.Blocks(title="人物照片多风格生成", theme=gr.themes.Soft()) as app:
        gr.HTML(TITLE)
        gr.Markdown(DESCRIPTION)

        with gr.Row():
            with gr.Column(scale=1):
                style_image = gr.Image(label="风格参考图", type="pil")
                portrait_image = gr.Image(label="人物照片", type="pil")

                condition_type = gr.Radio(
                    ["canny", "depth"],
                    value="canny",
                    label="ControlNet 条件类型",
                )
                style_mode = gr.Radio(
                    ["style_only", "style_layout", "full"],
                    value="style_only",
                    label="InstantStyle 模式",
                    info="style_only=仅风格层, style_layout=风格+布局, full=原始IP-Adapter",
                )

                prompt = gr.Textbox(
                    label="文本提示词",
                    value="a person, masterpiece, best quality, high quality",
                )

                with gr.Accordion("高级参数", open=False):
                    negative_prompt = gr.Textbox(
                        label="负面提示词",
                        value="text, watermark, lowres, low quality, worst quality, deformed, glitch, low contrast, noisy, saturation, blurry",
                    )
                    style_scale = gr.Slider(0, 2.0, value=1.0, step=0.05, label="风格强度")
                    controlnet_scale = gr.Slider(0, 1.0, value=0.6, step=0.05, label="ControlNet 强度")
                    guidance_scale = gr.Slider(1, 15, value=5.0, step=0.5, label="CFG 引导强度")
                    num_steps = gr.Slider(5, 50, value=30, step=1, label="推理步数")
                    seed = gr.Slider(0, MAX_SEED, value=42, step=1, label="随机种子")
                    randomize_seed = gr.Checkbox(label="随机化种子", value=True)
                    neg_content_prompt = gr.Textbox(label="负面内容提示（减少内容泄露）", value="")
                    neg_content_scale = gr.Slider(0, 1.0, value=0.5, step=0.05, label="负面内容强度")

                generate_btn = gr.Button("生成", variant="primary", size="lg")

            with gr.Column(scale=1):
                output_gallery = gr.Gallery(label="生成结果", columns=1, height=512)
                condition_preview = gr.Image(label="条件图预览")
                output_seed = gr.Number(label="使用的种子", interactive=False)

        generate_btn.click(
            fn=generate,
            inputs=[
                style_image, portrait_image, prompt, negative_prompt,
                condition_type, style_mode, style_scale, controlnet_scale,
                guidance_scale, num_steps, seed, randomize_seed,
                neg_content_prompt, neg_content_scale,
            ],
            outputs=[output_gallery, condition_preview, output_seed],
        )

    return app


if __name__ == "__main__":
    app = build_ui()
    app.launch(server_name="0.0.0.0", server_port=7860)
