# -*- coding: utf-8 -*-
"""主窗口：左侧录入、右侧结果。"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from app.config import APP_NAME, APP_SUBTITLE, APP_VERSION
from app.core.admissions import load_admissions
from app.core.predictor import predict
from app.core.ranker import SegTable
from app.ui.matching_panel import MatchingPanel
from app.ui.result_panel import ResultPanel
from app.ui.score_panel import ScorePanel


class MainWindow(QMainWindow):
    """应用主窗口。"""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} · {APP_SUBTITLE}")
        self.resize(1400, 830)
        self.setMinimumSize(1100, 720)

        self.seg = SegTable()  # 启动即加载 2026 分段表，失败会直接抛错便于定位
        self.admissions = load_admissions()  # 2026 投档线，含未满额计数

        self._build_ui()
        self._build_status_bar()

    # ---------------- UI ----------------
    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(24, 20, 24, 12)
        outer.setSpacing(14)

        # 顶部标题
        title = QLabel(APP_NAME)
        title.setObjectName("AppTitle")
        subtitle = QLabel(f"{APP_SUBTITLE} · v{APP_VERSION}")
        subtitle.setObjectName("AppSubtitle")
        outer.addWidget(title)
        outer.addWidget(subtitle)

        # 主体：左侧「录入 + 定位结果」，右侧「冲稳保表格」
        body = QHBoxLayout()
        body.setSpacing(16)

        self.score_panel = ScorePanel()
        self.result_panel = ResultPanel()
        self.matching_panel = MatchingPanel(self.admissions)

        self.score_panel.setFixedWidth(400)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(12)
        right_layout.addWidget(self.result_panel, 0)
        right_layout.addWidget(self.matching_panel, 1)

        body.addWidget(self.score_panel, 0)
        body.addWidget(right, 1)
        outer.addLayout(body, 1)

        # 信号
        self.score_panel.locateRequested.connect(self._on_locate)

    def _build_status_bar(self) -> None:
        bar = self.statusBar()
        bar.showMessage(
            "数据源：2026 年浙江省一分一段表（官方）｜"
            "功能二限制：缺「选考科目要求」列，选考资格过滤暂不可用"
        )

    # ---------------- 交互 ----------------
    def _on_locate(self) -> None:
        result = self.score_panel.current_result()
        if not result.complete:
            QMessageBox.warning(
                self,
                "输入不完整",
                "请先填满 3 门必考与 3 门选考，并确保分数在允许范围内。",
            )
            return

        rank = self.seg.rank_of(result.total)
        if rank.value is None:
            QMessageBox.warning(self, "无法换算位次", rank.note or "分段表无对应数据。")
            self.result_panel.data_note.setText(rank.note)
            return

        prediction = predict(self.seg, rank.value)
        self.result_panel.show_result(result.total, rank, prediction)
        self.matching_panel.set_base_rank(prediction.base_rank)
