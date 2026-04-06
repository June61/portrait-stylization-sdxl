# 基于扩散模型的人物照片多风格生成系统

本项目结合 **InstantStyle** 风格解耦框架与 **ControlNet** 空间控制网络，实现免训练的人物照片多风格生成。

## 项目结构

```
portrait_stylization/
├── config.py            # 全局配置
├── ip_adapter/          # IP-Adapter 核心模块（源自 InstantStyle）
├── preprocess.py        # 图像预处理（Canny / Depth）
├── pipeline.py          # 统一生成管线
├── evaluate.py          # 评估指标（CLIP 风格相似度、身份保持度）
├── run_single.py        # 单张生成
├── run_experiment.py    # 批量实验
├── run_ablation.py      # 消融实验
├── summarize_experiment.py  # 从 CSV 汇总均值（填论文表格用）
├── organize_hf_downloads.py   # 浏览器下载文件归类到 models/hf_local/
├── thesis_patch_toc_tables.py # 补丁：论文目录/表注/3.6 样式（见 README 下文）
├── enhance_graduation_thesis_docx.py
├── fix_thesis_36_position.py
├── app.py               # Gradio Web 界面
├── models/hf_local/     # 可选：本地模型目录（README.txt）
├── data/
│   ├── portraits/       # 人物照片
│   └── styles/          # 风格参考图
└── results/             # 输出目录
```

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
pip install lxml            # 若需用 python-docx 以编程方式改 Word（否则可省略）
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

### 毕业论文与实验数据（自动生成第四章表格）

**一键跑齐主实验 CSV、消融 CSV 与汇总（推荐）**：在已准备好 `data/` 与本地模型后执行  
`python run_thesis_experiment_suite.py --preset quick --low_vram`（快速）或 `--preset full`（正式全组合，耗时可很长）。日志见 `THESIS_RUN_LOG.txt`，产出在 `results/thesis_paper_data/`。  
若中途断掉，**用相同参数再加 `--skip_existing`** 可跳过已生成的 png、只补缺失项并重新写全量 CSV（已存在图仍会重新算 CLIP/身份指标）。终端可设 `$env:PYTHONUNBUFFERED='1'` 便于实时刷日志。

1. `pip install python-docx lxml`（与生成/修补 Word 所用环境一致，Anaconda 下建议 `python -m pip install lxml`）。
2. 准备数据：`python prepare_experiment_data.py`。
3. 批量实验（显存充足时可去掉 `--low_vram` 以显著加速；可先 `--max_portraits 2 --max_styles 2` 试跑）：
   - `$env:PORTRAIT_USE_LOCAL_MODELS='1'`
   - `python run_experiment.py --conditions canny depth --output_dir results/experiment`
4. 消融：`python run_ablation.py --portrait data/portraits/p01_lena.jpg --style data/styles/style_oil_starry_night.jpg --output_dir results/ablation`
5. 汇总：`python summarize_experiment.py results/experiment/experiment_results.csv`
6. 生成论文：`python generate_thesis.py` → 上级目录 `毕业论文.docx`；若已存在 `experiment_results.csv`，第四章表 4-2、4-3 将自动填入实测均值；表 4-4 需步骤 4 的 `ablation_results.csv`。

### 不加载扩散大模型时的自检

```bash
python prepare_experiment_data.py
python -c "from PIL import Image; from preprocess import extract_canny; im=Image.open('data/portraits/p01_lena.jpg').convert('RGB'); extract_canny(im,512).save('results/smoke_canny.png'); print('preprocess ok')"
```

（需已有人物示例图；`results/` 不存在时会报错可先 `mkdir results`。）

### 毕业论文 Word（上级目录 `毕业论文.docx`）

- 静态目录与表注补丁：`python thesis_patch_toc_tables.py`（会先备份 `毕业论文_备份_toc_日期.docx`）。
- 其它正文补丁：`python enhance_graduation_thesis_docx.py`（见脚本内说明）。

## 准备实验数据（示例图）

首次可将公开测试图下载到 `data/portraits/` 与 `data/styles/`（详见 `data/SOURCES.txt`）：

```bash
python prepare_experiment_data.py
```

正式论文可再自行替换为 FFHQ 人脸、WikiArt 风格图等。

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

批量实验完成后，可用下列命令打印填表用的汇总：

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
