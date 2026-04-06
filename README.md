# 基于扩散模型的人物照片多风格生成系统

本项目结合 **InstantStyle** 风格解耦框架与 **ControlNet** 空间控制网络，实现免训练的人物照片多风格生成。

## 项目结构

```
portrait_stylization/
├── config.py                  # 全局配置
├── ip_adapter/                # IP-Adapter 核心模块（源自 InstantStyle）
├── preprocess.py              # 图像预处理（Canny / Depth）
├── pipeline.py                # 统一生成管线
├── evaluate.py                # 评估指标（CLIP 风格相似度、身份保持度）
├── run_single.py              # 单张生成
├── run_experiment.py          # 批量实验
├── run_ablation.py            # 消融实验
├── summarize_experiment.py    # 从 CSV 汇总均值（实验统计）
├── prepare_experiment_data.py # 下载/准备示例数据
├── organize_hf_downloads.py   # 浏览器下载文件归类到 models/hf_local/
├── setup_midas_local.py       # MiDaS 深度预处理本地化（可选）
├── ensure_hf_local_diffusers_names.py  # 本地 diffusers 权重文件名对齐
├── app.py                     # Gradio Web 界面
├── models/hf_local/           # 可选：本地模型目录（见 README.txt）
├── data/
│   ├── portraits/             # 人物照片
│   └── styles/               # 风格参考图
└── results/                   # 输出目录
```

（仓库中若另有文档处理、格式转换类辅助脚本，与本说明中的默认推理与实验流程无关，可按需忽略。）

## 环境要求

- Python >= 3.9（推荐 Anaconda，与 `pip` / `python` 指向同一环境）
- CUDA >= 11.8（推荐，用于 PyTorch GPU 版）
- GPU 显存：完整 SDXL 管线官方常建议约 **12GB** 及以上；**约 6GB** 时可尝试 `--low_vram`、`--image_size 512` 及半精度推理（速度更慢）

## 安装

**命令行推理（推荐）**——与 `requirements-core.txt` 对齐：

```bash
pip install -r requirements-core.txt
```

可选（按需）：

```bash
pip install gradio          # Web 界面 app.py
pip install insightface     # ArcFace 身份指标 / 部分评估
```

完整列表见 `requirements.txt`（若与 core 冲突，以能跑通 `run_single.py` 为准）。

### Hugging Face 与本地权重

- 网络不稳定时可设：`HF_HUB_DISABLE_XET=1`；避免安装易走 XET 的 `hf-xet` 包（大文件易超时）。
- **国内访问 hub 慢或超时**：在同一终端先设镜像再跑脚本（PowerShell 示例）：
  - `$env:HF_ENDPOINT = "https://hf-mirror.com"`
  - 或使用系统代理 / VPN，保证能访问 `https://huggingface.co`。
- **实验前自检（强烈建议）**：下列任一条失败，则 `run_experiment` 会在生成完成后、算 CLIP 指标时崩掉。
  ```powershell
  python -c "from transformers import CLIPModel; CLIPModel.from_pretrained('openai/clip-vit-large-patch14'); print('CLIP ok')"
  ```
  若已安装 CLI：`huggingface-cli download openai/clip-vit-large-patch14`（把模型拉进 `%USERPROFILE%\.cache\huggingface`）。
- **Depth 条件**：（1）**ControlNet Depth** 权重可放在 `models/hf_local/controlnet-depth-sdxl/` 并设 `PORTRAIT_USE_LOCAL_MODELS=1`（见 `config.py`）。（2）**MiDaS 深度图** 默认走 `torch.hub`（需访问 GitHub）；断网或 DNS 失败时，在 `portrait_stylization` 目录执行 **`python setup_midas_local.py`**，将源码与 `dpt_large_384.pt` 下载到 `models/midas/`，之后 `preprocess` 会自动走本地（说明见 `models/midas/README.txt`）。
- 浏览器下载的零散文件可整理到 `models/hf_local/`，并运行 `python organize_hf_downloads.py`（默认扫描用户「下载」文件夹，可用 `--downloads` 指定路径）。
- 使用本地权重前设置：`PORTRAIT_USE_LOCAL_MODELS=1`（见 `config.py`）。
- 若本地只有 `*.fp16.safetensors` 而 diffusers 报错找不到 `diffusion_pytorch_model.safetensors` / `model.safetensors`，在 `portrait_stylization` 目录运行：`python ensure_hf_local_diffusers_names.py`（生成同内容副本，满足加载器默认文件名）。

### 批量实验与消融（典型流程）

在已准备好 `data/` 与模型权重后：

1. 准备数据：`python prepare_experiment_data.py`。
2. 批量实验（显存充足时可去掉 `--low_vram` 以显著加速；可先 `--max_portraits 2 --max_styles 2` 试跑）：
   - PowerShell：`$env:PORTRAIT_USE_LOCAL_MODELS='1'`
   - `python run_experiment.py --conditions canny depth --output_dir results/experiment`
3. 消融示例：`python run_ablation.py --portrait data/portraits/p01_lena.jpg --style data/styles/style_oil_starry_night.jpg --output_dir results/ablation`
4. 汇总指标：`python summarize_experiment.py results/experiment/experiment_results.csv`

### 不加载扩散大模型时的自检

```bash
python prepare_experiment_data.py
python -c "from PIL import Image; from preprocess import extract_canny; im=Image.open('data/portraits/p01_lena.jpg').convert('RGB'); extract_canny(im,512).save('results/smoke_canny.png'); print('preprocess ok')"
```

（需已有人物示例图；`results/` 不存在时会报错可先 `mkdir results`。）

## 准备实验数据（示例图）

首次可将公开测试图下载到 `data/portraits/` 与 `data/styles/`（详见 `data/SOURCES.txt`）：

```bash
python prepare_experiment_data.py
```

可按需替换为 FFHQ、CelebA-HQ、WikiArt 等符合许可的数据。

## 快速使用

### 命令行生成

```bash
python run_single.py \
  --portrait data/portraits/face01.jpg \
  --style data/styles/oil_painting.jpg \
  --condition canny \
  --prompt "a person, oil painting style"
```

显存紧张时可加：`--low_vram` 或环境变量 `PORTRAIT_LOW_VRAM=1`，并尝试 `--image_size 768`。

批量实验完成后，可打印指标汇总：

```bash
python summarize_experiment.py results/experiment/experiment_results.csv
python summarize_experiment.py results/ablation/ablation_results.csv --ablation
```

### Web 界面

```bash
python app.py
```

浏览器打开 `http://localhost:7860` 即可使用。

## 技术原理

1. **InstantStyle 风格解耦**：通过 CLIP 特征空间减法分离内容与风格，仅向 `up_blocks.0.attentions.1` 风格层注入解耦后的风格特征。
2. **ControlNet 结构控制**：以 Canny 边缘图或 MiDaS 深度图作为条件输入，通过零卷积连接保持人物结构精准性。
3. **协同生成**：两个模块共享 Stable Diffusion XL 骨干网络，风格特征与结构条件在 U-Net 不同层级融合。

## 参考文献

- Wang et al. "InstantStyle: Free Lunch towards Style-Preserving in Text-to-Image Generation" (2024)
- Zhang et al. "Adding Conditional Control to Text-to-Image Diffusion Models" (2023)
