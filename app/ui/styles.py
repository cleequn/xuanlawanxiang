# -*- coding: utf-8 -*-
"""界面样式（QSS）。

配色：浅灰底 + 白卡片 + 蓝色主操作，字号整体偏大便于长时间阅读。
"""

APP_QSS = """
* {
    font-family: "__FONT_FAMILY__";
    font-size: 14px;
    color: #16202e;
}
QMainWindow, QWidget#Root {
    background: #f5f7fa;
}

/* ---------- 顶部标题 ---------- */
QLabel#AppTitle {
    font-size: 22px;
    font-weight: 600;
    color: #16202e;
}
QLabel#AppSubtitle {
    font-size: 13px;
    color: #5b6b7f;
}

/* ---------- 卡片 ---------- */
QGroupBox {
    background: #ffffff;
    border: 1px solid #e3e8ef;
    border-radius: 10px;
    margin-top: 14px;
    padding: 18px 16px 14px 16px;
    font-size: 15px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    padding: 0 6px;
    color: #2563eb;
    background: #ffffff;
}

/* ---------- 输入 ---------- */
QLabel#FieldLabel {
    font-size: 14px;
    color: #5b6b7f;
    font-weight: 400;
}
QLineEdit {
    background: #ffffff;
    border: 1px solid #d7dee8;
    border-radius: 7px;
    padding: 8px 10px;
    font-size: 16px;
    selection-background-color: #bfd3ff;
}
QLineEdit:focus {
    border-color: #2563eb;
}
QLineEdit:disabled {
    background: #f2f5f9;
    color: #9aa8b8;
}
QComboBox {
    background: #ffffff;
    border: 1px solid #d7dee8;
    border-radius: 7px;
    padding: 7px 10px;
    font-size: 15px;
}
QComboBox:focus {
    border-color: #2563eb;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #d7dee8;
    selection-background-color: #e8f0ff;
    selection-color: #16202e;
    outline: none;
}

/* ---------- 按钮 ---------- */
QPushButton {
    background: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 7px;
    padding: 10px 18px;
    font-size: 15px;
    font-weight: 500;
}
QPushButton:hover {
    background: #1d4ed8;
}
QPushButton:disabled {
    background: #c9d4e3;
    color: #ffffff;
}
QPushButton#GhostButton {
    background: #ffffff;
    color: #16202e;
    border: 1px solid #d7dee8;
}
QPushButton#GhostButton:hover {
    background: #f2f5f9;
}

/* ---------- 结果 ---------- */
QLabel#TotalScore {
    font-size: 30px;
    font-weight: 600;
    color: #2563eb;
}
QLabel#TotalHint {
    font-size: 13px;
    color: #5b6b7f;
}
QLabel#RankValue {
    font-size: 20px;
    font-weight: 600;
    color: #16202e;
}
QLabel#KpiKey {
    font-size: 12px;
    color: #5b6b7f;
}
QLabel#KpiNote {
    font-size: 12px;
    color: #8b99aa;
}
QLabel#ErrorText {
    font-size: 13px;
    color: #d92d20;
}
QLabel#WarnBanner {
    background: #fff7e8;
    border: 1px solid #f5d9a8;
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 12px;
    color: #9a5b00;
}
QLabel#InfoBanner {
    background: #f2f7ff;
    border: 1px solid #d6e4ff;
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 13px;
    color: #1d4ed8;
}
QLabel#Muted {
    font-size: 12px;
    color: #8b99aa;
}
QFrame#Card {
    background: #ffffff;
    border: 1px solid #e3e8ef;
    border-radius: 10px;
}
QStatusBar {
    background: #eef2f7;
    color: #5b6b7f;
    font-size: 12px;
}

/* ---------- 结果表格 ---------- */
QTableView {
    background: #ffffff;
    border: 1px solid #e3e8ef;
    border-radius: 8px;
    gridline-color: #eef2f7;
    font-size: 13px;
    selection-background-color: #e8f0ff;
    selection-color: #16202e;
    alternate-background-color: #fafcff;
}
QHeaderView::section {
    background: #f2f5f9;
    color: #5b6b7f;
    border: none;
    border-bottom: 1px solid #e3e8ef;
    padding: 8px 10px;
    font-size: 13px;
    font-weight: 500;
}
QDoubleSpinBox {
    background: #ffffff;
    border: 1px solid #d7dee8;
    border-radius: 6px;
    padding: 6px 8px;
    font-size: 14px;
}
"""


def build_qss(font_family: str) -> str:
    """把解析到的字体名注入样式表。"""
    return APP_QSS.replace("__FONT_FAMILY__", font_family)
