# -*- coding: utf-8 -*-
"""单条专业详情 / 补录对话框。"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.core.extinfo import EXT_FIELDS, SOURCE_MANUAL, ExtRecord, ExtStore
from app.core.matcher import MatchItem

# 多行输入的字段
MULTILINE = {"courses", "employment", "employers"}


class DetailDialog(QDialog):
    """查看并补录一个专业的扩展字段。"""

    def __init__(
        self,
        item: MatchItem,
        ext: ExtRecord | None,
        store: ExtStore,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._item = item
        self._ext = ext
        self._store = store
        self._editors: dict[str, QWidget] = {}

        self.setWindowTitle("专业详情 / 补录")
        self.resize(640, 620)
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        header = QLabel(
            f"{self._item.record.school_name} · {self._item.record.major_name}\n"
            f"专业代码 {self._item.record.major_code}　"
            f"2026 最低分 {self._item.record.min_score}　"
            f"最低位次 {self._item.record.min_rank:,}"
        )
        header.setObjectName("InfoBanner")
        header.setWordWrap(True)
        root.addWidget(header)

        form = QFormLayout()
        form.setLabelAlignment(form.labelAlignment())
        form.setSpacing(8)

        for key, label in EXT_FIELDS:
            current = self._ext.values.get(key, "") if self._ext else ""
            source = self._ext.source_of(key) if self._ext else "—"

            if key in MULTILINE:
                editor = QPlainTextEdit()
                editor.setPlainText(current)
                editor.setFixedHeight(64)
            else:
                editor = QLineEdit(current)

            self._editors[key] = editor

            row = QWidget()
            row_layout = QVBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(2)
            row_layout.addWidget(editor)
            tip = QLabel(f"数据来源：{source}")
            tip.setObjectName("KpiNote")
            row_layout.addWidget(tip)

            form.addRow(QLabel(label), row)

        root.addLayout(form)

        note = QLabel(
            "留空的字段会保留原值；保存后来源标记为“手工补录”。"
            "请勿填写未经核实的人名或单位名称。"
        )
        note.setObjectName("KpiNote")
        note.setWordWrap(True)
        root.addWidget(note)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("保存")
        buttons.button(QDialogButtonBox.Cancel).setText("取消")
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def _on_save(self) -> None:
        values: dict[str, str] = {}
        for key, editor in self._editors.items():
            if isinstance(editor, QPlainTextEdit):
                values[key] = editor.toPlainText().strip()
            else:
                values[key] = editor.text().strip()  # type: ignore[attr-defined]

        self._store.upsert(
            self._item.record.school_name,
            self._item.record.major_name,
            values,
            SOURCE_MANUAL,
        )
        self.accept()
