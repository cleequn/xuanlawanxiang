# -*- coding: utf-8 -*-
"""全局配置：科目定义、分值与路径。

制度口径（浙江“3+3”）：
- 必考 3 门：语文、数学、外语，各 150 分；
- 选考 3 门：从 7 门中自选，各 100 分；
- 总分上限 750 分。
"""

from __future__ import annotations

import os
import sys

# ---------------- 应用信息 ----------------
APP_NAME = "轩纳万象"
APP_SUBTITLE = "浙江 2027 高考位次预测与志愿模拟"
APP_VERSION = "0.1.0"

# ---------------- 科目与分值 ----------------
REQUIRED_SUBJECTS: tuple[str, ...] = ("语文", "数学", "外语")
ELECTIVE_SUBJECTS: tuple[str, ...] = (
    "物理",
    "化学",
    "生物",
    "技术",
    "历史",
    "地理",
    "政治",
)

MAX_REQUIRED_SCORE = 150   # 必考单科上限
MAX_ELECTIVE_SCORE = 100   # 选考单科上限
TOTAL_MAX_SCORE = 750      # 总分上限

# ---------------- 数据文件 ----------------
SEG_CSV_NAME = "seg_2026.csv"   # 2026 年一分一段表（分数 / 本段人数 / 累计人数）
ADMISSIONS_CSV_NAME = "admissions_2026.csv"  # 2026 年第一段平行投档线（专业 + 院校）


def resource_path(relative: str) -> str:
    """返回资源文件的绝对路径。

    开发态：项目根目录下的相对路径；
    打包态（PyInstaller）：解包目录 _MEIPASS 下的相对路径。
    """
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS  # type: ignore[attr-defined]
    else:
        # 当前文件位于 <项目根>/app/config.py，向上两级即项目根
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, relative)


def data_path(filename: str) -> str:
    """数据目录下的文件路径。"""
    return resource_path(os.path.join("data", filename))


def writable_data_dir() -> str:
    """可写数据目录（扩展字段库放这里）。

    - Windows 打包态：exe 同级 data 目录；
    - macOS 打包态：~/Library/Application Support/轩纳万象/data（应用包内通常不可写）；
    - 开发态：项目根/data。
    """
    if hasattr(sys, "_MEIPASS"):
        if sys.platform == "darwin":
            base = os.path.join(os.path.expanduser("~"), "Library",
                                "Application Support", APP_NAME)
        else:
            base = os.path.dirname(os.path.abspath(sys.executable))
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target = os.path.join(base, "data")
    os.makedirs(target, exist_ok=True)
    return target
