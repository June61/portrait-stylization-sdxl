# -*- coding: utf-8 -*-
"""兼容入口：等价于 python build_multistyle_ch4_grids.py --stem p06_mask_blue"""
from __future__ import annotations

import sys

from build_multistyle_ch4_grids import main as main_all


def main() -> int:
    sys.argv = [sys.argv[0], "--stem", "p06_mask_blue"]
    return main_all()


if __name__ == "__main__":
    raise SystemExit(main())
