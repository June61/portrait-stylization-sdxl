"""
核心管线：整合 InstantStyle 风格解耦与 ControlNet 结构控制，
实现人物照片多风格生成。
"""
import os
import time
from typing import List, Optional, Union

import torch
from diffusers import (
    ControlNetModel,
    StableDiffusionXLControlNetPipeline,
)
from PIL import Image

from ip_adapter import IPAdapterXL
from preprocess import extract_condition, resize_image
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
    DEFAULT_PROMPT,
    DEFAULT_NEGATIVE_PROMPT,
    DEFAULT_STYLE_SCALE,
    DEFAULT_CONTROLNET_SCALE,
    DEFAULT_GUIDANCE_SCALE,
    DEFAULT_NUM_STEPS,
    DEFAULT_SEED,
    DEFAULT_IMAGE_SIZE,
    RESULT_DIR,
    LOW_VRAM_FROM_ENV,
)


class PortraitStylizer:
    """
    人物照片多风格生成器。

    整合 InstantStyle（风格解耦注入）与 ControlNet（Canny/Depth 结构控制），
    基于 Stable Diffusion XL 实现免训练的风格迁移。

    用法示例::

        stylizer = PortraitStylizer(condition_type="canny")
        result = stylizer.generate(
            portrait_path="face.jpg",
            style_path="oil_painting.jpg",
            prompt="a person, oil painting style",
        )
        result.save("output.png")
    """

    def __init__(
        self,
        condition_type: str = "canny",
        style_mode: str = "style_only",
        base_model_path: str = BASE_MODEL_PATH,
        image_encoder_path: str = IMAGE_ENCODER_PATH,
        ip_ckpt: str = IP_ADAPTER_CKPT,
        device: str = DEVICE,
        low_vram: Optional[bool] = None,
    ):
        """
        Args:
            condition_type: 控制条件类型，"canny" 或 "depth"
            style_mode: 风格注入模式
                - "style_only": 仅风格层 (up_blocks.0.attentions.1)
                - "style_layout": 风格+布局层
                - "full": 原始 IP-Adapter 全部层
            base_model_path: Stable Diffusion XL 基础模型路径
            image_encoder_path: CLIP 图像编码器路径
            ip_ckpt: IP-Adapter 权重路径
            device: 运算设备
            low_vram: 是否启用 diffusers 的 model CPU offload（显存紧张时使用，速度较慢）。
                默认 None 时读取环境变量 PORTRAIT_LOW_VRAM=1 或 config.LOW_VRAM_FROM_ENV。
        """
        self.condition_type = condition_type
        self.style_mode = style_mode
        self.device = device
        if low_vram is None:
            low_vram = LOW_VRAM_FROM_ENV
        self.low_vram = bool(low_vram) and device == "cuda"

        target_blocks = self._resolve_target_blocks(style_mode)

        controlnet_path = (
            CONTROLNET_CANNY_PATH if condition_type == "canny"
            else CONTROLNET_DEPTH_PATH
        )

        print(f"[Pipeline] 加载 ControlNet ({condition_type})...")
        cn = ControlNetModel.from_pretrained(
            controlnet_path,
            torch_dtype=DTYPE,
        )
        if not self.low_vram:
            cn = cn.to(device)
        self.controlnet = cn

        print("[Pipeline] 加载 Stable Diffusion XL...")
        self.pipe = StableDiffusionXLControlNetPipeline.from_pretrained(
            base_model_path,
            controlnet=self.controlnet,
            torch_dtype=DTYPE,
            add_watermarker=False,
        )
        self.pipe.enable_vae_tiling()
        if self.low_vram:
            print("[Pipeline] 启用 model_cpu_offload（低显存模式）...")
            self.pipe.enable_model_cpu_offload()

        print("[Pipeline] 加载 IP-Adapter (InstantStyle)...")
        self.ip_model = IPAdapterXL(
            self.pipe,
            image_encoder_path,
            ip_ckpt,
            device,
            target_blocks=target_blocks,
            move_pipe_to_device=not self.low_vram,
        )

        print("[Pipeline] 初始化完成。")

    @staticmethod
    def _resolve_target_blocks(style_mode: str) -> list:
        if style_mode == "style_only":
            return STYLE_BLOCKS_ONLY
        elif style_mode == "style_layout":
            return STYLE_AND_LAYOUT_BLOCKS
        elif style_mode == "full":
            return ORIGINAL_IP_ADAPTER_BLOCKS
        else:
            raise ValueError(
                f"未知的 style_mode: {style_mode}，"
                f"可选: 'style_only', 'style_layout', 'full'"
            )

    def generate(
        self,
        portrait_path: Optional[str] = None,
        style_path: Optional[str] = None,
        portrait_image: Optional[Image.Image] = None,
        style_image: Optional[Image.Image] = None,
        prompt: str = DEFAULT_PROMPT,
        negative_prompt: str = DEFAULT_NEGATIVE_PROMPT,
        style_scale: float = DEFAULT_STYLE_SCALE,
        controlnet_scale: float = DEFAULT_CONTROLNET_SCALE,
        guidance_scale: float = DEFAULT_GUIDANCE_SCALE,
        num_steps: int = DEFAULT_NUM_STEPS,
        seed: int = DEFAULT_SEED,
        image_size: int = DEFAULT_IMAGE_SIZE,
        neg_content_prompt: Optional[str] = None,
        neg_content_scale: float = 0.5,
    ) -> Image.Image:
        """
        生成风格化人物图像。

        Args:
            portrait_path: 人物照片路径
            style_path: 风格参考图路径
            portrait_image: PIL 格式的人物照片（与 portrait_path 二选一）
            style_image: PIL 格式的风格图（与 style_path 二选一）
            prompt: 文本提示词
            negative_prompt: 负面提示词
            style_scale: 风格强度 (0~2)
            controlnet_scale: ControlNet 条件强度 (0~1)
            guidance_scale: CFG 引导强度
            num_steps: 推理步数
            seed: 随机种子
            image_size: 生成图像尺寸
            neg_content_prompt: 负面内容提示（用于进一步减少内容泄露）
            neg_content_scale: 负面内容强度

        Returns:
            生成的 PIL 图像
        """
        if portrait_image is None:
            if portrait_path is None:
                raise ValueError("必须提供 portrait_path 或 portrait_image")
            portrait_image = Image.open(portrait_path).convert("RGB")

        if style_image is None:
            if style_path is None:
                raise ValueError("必须提供 style_path 或 style_image")
            style_image = Image.open(style_path).convert("RGB")

        portrait_image = resize_image(portrait_image, image_size)
        style_image = style_image.resize((512, 512))

        condition_map = extract_condition(
            portrait_image,
            condition_type=self.condition_type,
            target_size=image_size,
        )

        gen_kwargs = dict(
            pil_image=style_image,
            prompt=prompt,
            negative_prompt=negative_prompt,
            scale=style_scale,
            guidance_scale=guidance_scale,
            num_samples=1,
            num_inference_steps=num_steps,
            seed=seed,
            image=condition_map,
            controlnet_conditioning_scale=controlnet_scale,
        )

        if neg_content_prompt and neg_content_scale > 0:
            gen_kwargs["neg_content_prompt"] = neg_content_prompt
            gen_kwargs["neg_content_scale"] = neg_content_scale

        images = self.ip_model.generate(**gen_kwargs)
        return images[0]

    def batch_generate(
        self,
        portrait_paths: List[str],
        style_paths: List[str],
        prompt: str = DEFAULT_PROMPT,
        save_dir: Optional[str] = None,
        skip_existing: bool = False,
        **kwargs,
    ) -> List[dict]:
        """
        批量生成：遍历所有 人物x风格 组合。

        Returns:
            结果列表，每项包含 portrait, style, output_path 等信息
        """
        if save_dir is None:
            save_dir = RESULT_DIR
        os.makedirs(save_dir, exist_ok=True)

        results = []
        total = len(portrait_paths) * len(style_paths)
        idx = 0
        t_batch0 = time.perf_counter()

        for p_path in portrait_paths:
            for s_path in style_paths:
                idx += 1
                p_name = os.path.splitext(os.path.basename(p_path))[0]
                s_name = os.path.splitext(os.path.basename(s_path))[0]
                out_name = f"{p_name}_{s_name}_{self.condition_type}.png"
                out_path = os.path.join(save_dir, out_name)

                print(f"[{idx}/{total}] {p_name} + {s_name} ({self.condition_type})")

                t0 = time.perf_counter()
                if (
                    skip_existing
                    and os.path.isfile(out_path)
                    and os.path.getsize(out_path) > 0
                ):
                    print("  → 跳过生成（已存在）")
                else:
                    result_img = self.generate(
                        portrait_path=p_path,
                        style_path=s_path,
                        prompt=prompt,
                        **kwargs,
                    )
                    result_img.save(out_path)

                dt = time.perf_counter() - t0
                elapsed = time.perf_counter() - t_batch0
                eta = (elapsed / idx) * (total - idx) if idx else 0.0
                print(
                    f"  本张耗时 {dt:.1f}s | 本条件已用 {elapsed/60:.1f}min | "
                    f"预计本条件剩余 ~{eta/60:.1f}min"
                )

                results.append({
                    "portrait": p_path,
                    "style": s_path,
                    "condition": self.condition_type,
                    "output": out_path,
                })

        return results


def load_stylizer(
    condition_type: str = "canny",
    style_mode: str = "style_only",
    low_vram: Optional[bool] = None,
) -> PortraitStylizer:
    """便捷工厂函数"""
    return PortraitStylizer(
        condition_type=condition_type,
        style_mode=style_mode,
        low_vram=low_vram,
    )
