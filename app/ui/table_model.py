# -*- coding: utf-8 -*-
"""冲稳保结果表格模型（虚拟渲染，万行不卡）。

扩展字段（一级学科、课程、教授等）来自本地 SQLite；
没有数据的字段统一显示“暂无数据”，不做任何推测。
"""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QBrush, QColor

from app.core.extinfo import EMPTY_TEXT, ExtRecord
from app.core.matcher import BUCKET_BAO, BUCKET_CHONG, BUCKET_WEN, MatchItem

# 列定义：(表头, 字段键)
COLUMNS: tuple[tuple[str, str], ...] = (
    ("档位", "bucket"),
    ("院校名称", "school"),
    ("专业名称", "major"),
    ("专业代码", "major_code"),
    ("计划数", "plan"),
    ("2026 最低分", "score"),
    ("2026 最低位次", "rank"),
    ("位次差", "diff"),
    ("一级学科", "level1"),
    ("二级学科", "level2"),
    ("必修/选修课程", "courses"),
    ("核心课程教授", "professors"),
    ("难易程度", "difficulty"),
    ("就业场景", "employment"),
    ("主要就业单位(校级)", "employers"),
    ("数据来源", "source"),
)

BUCKET_COLORS = {
    BUCKET_CHONG: QColor("#d97706"),
    BUCKET_WEN: QColor("#2563eb"),
    BUCKET_BAO: QColor("#059669"),
}


class MatchTableModel(QAbstractTableModel):
    """只读表格模型。"""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._items: list[MatchItem] = []
        self._ext: dict[tuple[str, str], ExtRecord] = {}

    # ---------------- Qt 接口 ----------------
    def rowCount(self, parent=QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._items)

    def columnCount(self, parent=QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):  # noqa: N802
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal:
            return COLUMNS[section][0]
        return section + 1

    def item_at(self, row: int) -> MatchItem | None:
        if 0 <= row < len(self._items):
            return self._items[row]
        return None

    def ext_of(self, item: MatchItem) -> ExtRecord | None:
        return self._ext.get((item.record.school_name, item.record.major_name))

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        item = self._items[index.row()]
        key = COLUMNS[index.column()][1]

        if role == Qt.DisplayRole:
            return self._text(item, key)

        if role == Qt.ForegroundRole and key == "bucket":
            return QBrush(BUCKET_COLORS.get(item.bucket, QColor("#16202e")))

        if role == Qt.TextAlignmentRole and key in ("plan", "score", "rank", "diff"):
            return int(Qt.AlignRight | Qt.AlignVCenter)

        if role == Qt.ToolTipRole:
            return (
                f"{item.record.school_name} · {item.record.major_name}\n"
                f"专业代码：{item.record.major_code}　计划：{item.record.plan} 人\n"
                f"2026 最低分：{item.record.min_score}　最低位次：{item.record.min_rank:,}\n"
                f"与基准位次差：{item.rank_diff:+,}\n"
                f"双击查看/补录专业详情"
            )
        return None

    def _text(self, item: MatchItem, key: str) -> str:
        record = item.record
        if key == "bucket":
            return item.bucket
        if key == "school":
            return record.school_name
        if key == "major":
            return record.major_name
        if key == "major_code":
            return record.major_code or EMPTY_TEXT
        if key == "plan":
            return str(record.plan)
        if key == "score":
            return str(record.min_score)
        if key == "rank":
            return f"{record.min_rank:,}"
        if key == "diff":
            return f"{item.rank_diff:+,}"

        ext = self.ext_of(item)
        if key == "source":
            if not ext:
                return EMPTY_TEXT
            used = sorted({s for s in ext.sources.values() if s})
            if any("第三方" in s for s in used):
                return "含第三方数据，仅供参考"
            return used[0] if used else EMPTY_TEXT
        return ext.get(key) if ext else EMPTY_TEXT

    # ---------------- 数据 ----------------
    def set_items(self, items: list[MatchItem]) -> None:
        self.beginResetModel()
        self._items = list(items)
        self.endResetModel()

    def set_ext_map(self, ext: dict[tuple[str, str], ExtRecord]) -> None:
        self.layoutAboutToBeChanged.emit()
        self._ext = ext
        self.layoutChanged.emit()

    # ---------------- 排序 ----------------
    def sort(self, column: int, order=Qt.AscendingOrder) -> None:
        if not self._items:
            return
        key = COLUMNS[column][1]
        numeric = {"plan": lambda x: x.record.plan,
                   "score": lambda x: x.record.min_score,
                   "rank": lambda x: x.record.min_rank,
                   "diff": lambda x: x.rank_diff}
        if key in numeric:
            getter = numeric[key]
        else:
            getter = lambda x: self._text(x, key)  # noqa: E731
        self.layoutAboutToBeChanged.emit()
        self._items.sort(key=getter, reverse=(order == Qt.DescendingOrder))
        self.layoutChanged.emit()
