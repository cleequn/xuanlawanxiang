# -*- coding: utf-8 -*-
"""字体解析：按优先级挑选本机可用的中文字体。

Windows 默认有“微软雅黑”，但精简版系统或某些环境下可能缺失；
这里逐一探测，全部缺失时退回 Qt 默认字体，避免中文显示为方块。
"""

from __future__ import annotations

import os

from PySide6.QtGui import QFontDatabase

# 优先级从高到低
FONT_CANDIDATES: tuple[str, ...] = (
    "Microsoft YaHei UI",
    "Microsoft YaHei",
    "微软雅黑",
    "SimHei",
    "Noto Sans CJK SC",
    "Source Han Sans SC",
    "PingFang SC",
    "SimSun",
)

# 极端情况下（Qt 字体库为空，例如部分无桌面会话环境）直接加载字体文件
SYSTEM_FONT_FILES: tuple[str, ...] = (
    "msyh.ttc",      # 微软雅黑
    "msyhbd.ttc",
    "simhei.ttf",    # 黑体
    "simsun.ttc",    # 宋体
)


def _load_font_files() -> None:
    """把 Windows 字体目录中的中文字体显式注册进 Qt。"""
    font_dir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for name in SYSTEM_FONT_FILES:
        path = os.path.join(font_dir, name)
        if os.path.exists(path):
            QFontDatabase.addApplicationFont(path)


def resolve_font_family() -> str:
    """返回本机可用的第一个中文字体名。"""
    families = set(QFontDatabase.families())

    # 字体库为空或没有中文字体时，先尝试显式加载字体文件
    if not any(name in families for name in FONT_CANDIDATES):
        _load_font_files()
        families = set(QFontDatabase.families())

    for name in FONT_CANDIDATES:
        if name in families:
            return name

    # 退一步：挑一个名字里带 CJK / Hei / Song / YaHei 的字体
    for name in families:
        lowered = name.lower()
        if any(key in lowered for key in ("cjk", "hei", "song", "yahei", "kai", "ming")):
            return name

    # 再退一步：用 Qt 默认字体，至少保证程序可运行
    return "Sans Serif"
