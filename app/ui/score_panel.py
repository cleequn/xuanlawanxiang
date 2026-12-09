# -*- coding: utf-8 -*-
"""成绩录入面板：3 门必考 + 3 门选考，实时算总分并校验。"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIntValidator
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import (
    ELECTIVE_SUBJECTS,
    MAX_ELECTIVE_SCORE,
    MAX_REQUIRED_SCORE,
    REQUIRED_SUBJECTS,
    TOTAL_MAX_SCORE,
)
from app.core.scoring import ScoreResult, evaluate


class ScorePanel(QGroupBox):
    """① 成绩录入。"""

    resultChanged = Signal(object)   # 发出 ScoreResult
    locateRequested = Signal()       # 点击“开始定位”

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("① 成绩录入", parent)
        self._required_edits: dict[str, QLineEdit] = {}
        self._elective_combos: list[QComboBox] = []
        self._elective_edits: list[QLineEdit] = []
        self._build_ui()
        self._recalc()

    # ---------------- UI ----------------
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 8, 4, 4)
        root.setSpacing(12)

        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)
        grid.setColumnMinimumWidth(0, 88)

        # ---- 必考 ----
        head1 = QLabel("必考 3 门（各 150 分）")
        head1.setObjectName("KpiKey")
        grid.addWidget(head1, 0, 0, 1, 2)

        for i, subject in enumerate(REQUIRED_SUBJECTS, start=1):
            label = QLabel(subject)
            label.setObjectName("FieldLabel")
            edit = QLineEdit()
            edit.setPlaceholderText(f"0–{MAX_REQUIRED_SCORE}")
            edit.setValidator(QIntValidator(0, MAX_REQUIRED_SCORE, self))
            edit.setAlignment(Qt.AlignRight)
            edit.textChanged.connect(self._recalc)
            self._required_edits[subject] = edit
            grid.addWidget(label, i, 0)
            grid.addWidget(edit, i, 1)

        # ---- 选考 ----
        head2 = QLabel("选考 3 门（各 100 分）")
        head2.setObjectName("KpiKey")
        grid.addWidget(head2, 4, 0, 1, 2)

        for i in range(3):
            combo = QComboBox()
            combo.addItems(ELECTIVE_SUBJECTS)
            combo.setCurrentIndex(i)  # 默认物理 / 化学 / 生物，避免初始重复
            combo.currentIndexChanged.connect(self._recalc)

            edit = QLineEdit()
            edit.setPlaceholderText(f"0–{MAX_ELECTIVE_SCORE}")
            edit.setValidator(QIntValidator(0, MAX_ELECTIVE_SCORE, self))
            edit.setAlignment(Qt.AlignRight)
            edit.textChanged.connect(self._recalc)

            self._elective_combos.append(combo)
            self._elective_edits.append(edit)
            grid.addWidget(combo, 5 + i, 0)
            grid.addWidget(edit, 5 + i, 1)

        root.addLayout(grid)

        # ---- 总分 ----
        self.total_label = QLabel("0")
        self.total_label.setObjectName("TotalScore")
        self.total_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        total_row = QHBoxLayout()
        total_row.setSpacing(6)
        hint = QLabel("总分")
        hint.setObjectName("KpiKey")
        suffix = QLabel(f"/ {TOTAL_MAX_SCORE}")
        suffix.setObjectName("TotalHint")
        total_row.addWidget(hint)
        total_row.addStretch(1)
        total_row.addWidget(self.total_label)
        total_row.addWidget(suffix, 0, Qt.AlignBottom)
        root.addLayout(total_row)

        # ---- 校验信息 ----
        self.error_label = QLabel("")
        self.error_label.setObjectName("ErrorText")
        self.error_label.setWordWrap(True)
        root.addWidget(self.error_label)

        # ---- 按钮 ----
        self.locate_btn = QPushButton("开始定位 →")
        self.locate_btn.setEnabled(False)
        self.locate_btn.clicked.connect(self.locateRequested.emit)
        root.addWidget(self.locate_btn)

        tip = QLabel("提示：语数外各 150 分，选考各 100 分，总分 750 分。")
        tip.setObjectName("Muted")
        tip.setWordWrap(True)
        root.addWidget(tip)

        root.addStretch(1)

    # ---------------- 逻辑 ----------------
    def current_inputs(self) -> tuple[dict[str, str], list[tuple[str, str]]]:
        """返回当前输入：必考字典 + 选考（科目, 分数）列表。"""
        required = {k: v.text().strip() for k, v in self._required_edits.items()}
        elective = [
            (combo.currentText(), edit.text().strip())
            for combo, edit in zip(self._elective_combos, self._elective_edits)
        ]
        return required, elective

    def current_result(self) -> ScoreResult:
        required, elective = self.current_inputs()
        return evaluate(required, elective)

    def _recalc(self) -> None:
        result = self.current_result()
        self.total_label.setText(str(result.total))

        if result.errors:
            self.error_label.setText(result.errors[0])
        elif result.warnings:
            self.error_label.setText(result.warnings[0])
        else:
            self.error_label.setText("")

        self.locate_btn.setEnabled(result.complete)
        self.resultChanged.emit(result)
