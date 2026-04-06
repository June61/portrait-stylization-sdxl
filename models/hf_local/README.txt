Local model layout (after running organize_hf_downloads.py from portrait_stylization/)

sdxl-base/          -> stabilityai/stable-diffusion-xl-base-1.0
  model_index.json
  scheduler/scheduler_config.json
  tokenizer/   merges.txt, vocab.json, tokenizer_config.json, special_tokens_map.json
  tokenizer_2/ same pattern (SDXL second tokenizer)
  text_encoder/config.json + model.fp16.safetensors
  text_encoder_2/config.json + model.fp16.safetensors
  unet/config.json + diffusion_pytorch_model.fp16.safetensors
  vae/config.json + diffusion_pytorch_model.fp16.safetensors

controlnet-canny-sdxl/   -> diffusers/controlnet-canny-sdxl-1.0
  config.json
  diffusion_pytorch_model.fp16.safetensors (or .fp16.bin)

controlnet-depth-sdxl/ -> diffusers/controlnet-depth-sdxl-1.0
  config.json
  diffusion_pytorch_model.fp16.safetensors (or .safetensors)

ip-adapter/         -> h94/IP-Adapter (SDXL subset)
  sdxl_models/image_encoder/config.json + model.safetensors (or pytorch_model.bin)
  sdxl_models/ip-adapter_sdxl.bin (or ip-adapter_sdxl.safetensors)

Enable in PowerShell before python run_single.py:
  $env:PORTRAIT_USE_LOCAL_MODELS = '1'

Re-run: python organize_hf_downloads.py
when new small config files appear in Downloads. Large weights: place manually into the folders above (see MISSING_WEIGHTS.txt).
