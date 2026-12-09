# -*- coding: utf-8 -*-
"""应用入口。"""

from __future__ import annotations

import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from app.config import APP_NAME
from app.ui.fonts import resolve_font_family
from app.ui.main_window import MainWindow
from app.ui.styles import build_qss


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)

    # 先探测本机可用的中文字体，再同时用于默认字体与样式表
    family = resolve_font_family()
    app.setFont(QFont(family, 10))
    app.setStyleSheet(build_qss(family))

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
