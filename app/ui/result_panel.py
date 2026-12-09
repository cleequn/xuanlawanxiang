# -*- coding: utf-8 -*-
"""定位结果面板：一行六格的紧凑结果条。

依次展示：总分、2026 位次、基准位次 P、乐观、中性、保守。
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.core.predictor import PredictionResult
from app.core.ranker import RankResult


class ResultPanel(QWidget):
    """② 定位结果。"""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._stat_values: dict[str, QLabel] = {}
        self._scenario_values: dict[str, tuple[QLabel, QLabel]] = {}
        self._build_ui()

    # ---------------- UI ----------------
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        box = QGroupBox("② 定位结果")
        inner = QVBoxLayout(box)
        inner.setContentsMargins(4, 4, 4, 4)
        inner.setSpacing(6)

        self.banner = QLabel(
            "历史数据估算，非实际录取结果；2027 年分段表与招生计划尚未发布。"
        )
        self.banner.setObjectName("WarnBanner")
        self.banner.setWordWrap(True)
        inner.addWidget(self.banner)

        chips = QHBoxLayout()
        chips.setSpacing(8)

        for key, note in (
            ("总分", "满分 750"),
            ("2026 位次", "按分段表"),
            ("基准位次 P", "未跨年修正"),
        ):
            chips.addWidget(self._stat_card(key, note), 1)

        for name, coef in (("乐观", "×0.97"), ("中性", "×1.00"), ("保守", "×1.03")):
            chips.addWidget(self._scenario_card(name, coef), 1)

        inner.addLayout(chips)

        self.data_note = QLabel("")
        self.data_note.setObjectName("KpiNote")
        self.data_note.setWordWrap(True)
        inner.addWidget(self.data_note)

        root.addWidget(box)

    def _stat_card(self, key: str, note: str) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(0)

        k = QLabel(key)
        k.setObjectName("KpiKey")
        v = QLabel("—")
        v.setObjectName("RankValue")
        n = QLabel(note)
        n.setObjectName("KpiNote")

        lay.addWidget(k)
        lay.addWidget(v)
        lay.addWidget(n)

        self._stat_values[key] = v
        return card

    def _scenario_card(self, name: str, coef: str) -> QFrame:
        card = QFrame()
        card.setObjectName("Card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(0)

        title = QLabel(name)
        title.setObjectName("KpiKey")
        value = QLabel("—")
        value.setObjectName("RankValue")
        sub = QLabel(coef)
        sub.setObjectName("KpiNote")

        lay.addWidget(title)
        lay.addWidget(value)
        lay.addWidget(sub)

        self._scenario_values[name] = (value, sub)
        return card

    # ---------------- 数据填充 ----------------
    def show_result(
        self,
        total: int,
        rank: RankResult,
        prediction: PredictionResult,
    ) -> None:
        """把换算与预测结果填进界面。"""
        self._stat_values["总分"].setText(str(total))

        if rank.value is None:
            self._stat_values["2026 位次"].setText("—")
        else:
            self._stat_values["2026 位次"].setText(f"{rank.value:,}")

        self._stat_values["基准位次 P"].setText(f"{prediction.base_rank:,}")

        for item in prediction.scenarios:
            value_label, sub_label = self._scenario_values[item.name]
            value_label.setText(f"{item.rank:,}" if item.rank else "—")
            score_text = f"≈{item.score} 分" if item.in_range and item.score else "不可查"
            sub_label.setText(f"{score_text} · ×{item.coefficient:.2f}")

        notes: list[str] = []
        if rank.note:
            notes.append(rank.note)
        if not prediction.corrected:
            notes.append("数据 C 未提供，已按 2026 年原值处理，未做跨年修正。")
        self.data_note.setText("；".join(notes) if notes else "已完成换算。")
