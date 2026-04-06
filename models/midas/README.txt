MiDaS 本地目录（用于 --condition depth，避免依赖 GitHub 在线 torch.hub）

推荐：在项目 portrait_stylization 目录执行
  python setup_midas_local.py

完成后应存在：
  MiDaS/hubconf.py 以及 midas/ 源码包
  dpt_large_384.pt（约 1.3GB）

也可手动：将 isl-org/MiDaS 仓库克隆到本目录下的 MiDaS/，并把
  https://github.com/isl-org/MiDaS/releases/download/v3/dpt_large_384.pt
保存为 dpt_large_384.pt（与本 README 同级）。

自定义路径可设环境变量：PORTRAIT_MIDAS_REPO、PORTRAIT_MIDAS_WEIGHTS
