# -*- coding: utf-8 -*-
"""全局路径配置。

所有脚本都从这里读取数据目录，避免硬编码本机路径。
可通过环境变量覆盖：

    set BISHE_DATA_DIR=D:\\stackexchange_data
    set BISHE_OUTPUT_DIR=D:\\stackexchange_out
"""
import os
from pathlib import Path

# 项目根目录（本文件所在目录）
ROOT = Path(__file__).resolve().parent

# 输入数据与中间结果目录（CSV）
DATA_DIR = Path(os.environ.get("BISHE_DATA_DIR", ROOT / "data")).resolve()

# 图表输出目录（PNG）
OUTPUT_DIR = Path(os.environ.get("BISHE_OUTPUT_DIR", ROOT / "outputs")).resolve()

for _dir in (DATA_DIR, OUTPUT_DIR):
    _dir.mkdir(parents=True, exist_ok=True)
