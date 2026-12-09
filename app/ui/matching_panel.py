# -*- coding: utf-8 -*-
"""③ 冲稳保匹配面板：参数可调、实时计数、筛选、补录与导出。"""

from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from app.core.admissions import AdmissionTable
from app.core.extinfo import EMPTY_TEXT, SOURCE_IMPORT, ExtRecord, ExtStore
from app.core.matcher import (
    BUCKET_BAO,
    BUCKET_CHONG,
    BUCKET_WEN,
    BUCKETS,
    MatchItem,
    MatchParams,
    MatchResult,
    match,
    validate_params,
)
from app.ui.detail_dialog import DetailDialog
from app.ui.table_model import COLUMNS, MatchTableModel

FILTER_ALL = "全部"

# 导入文件可识别的列名 -> 内部字段
IMPORT_COLUMN_MAP = {
    "院校名称": "school",
    "专业名称": "major",
    "一级学科": "level1",
    "二级学科": "level2",
    "核心课程教授": "professors",
    "难易程度": "difficulty",
    "就业场景": "employment",
    "主要用工单位": "employers",
    "必修课程": "req_courses",
    "选修课程": "opt_courses",
}


class MatchingPanel(QGroupBox):
    """按基准位次 P 做冲稳保匹配。"""

    def __init__(self, table: AdmissionTable, parent: QWidget | None = None) -> None:
        super().__init__("③ 冲稳保匹配", parent)
        self._table = table
        self._base_rank: int | None = None
        self._result: MatchResult | None = None
        self._ext_map: dict[tuple[str, str], ExtRecord] = {}
        self._store = ExtStore()
        self._build_ui()
        self._reload_ext()

    # ---------------- UI ----------------
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(4, 8, 4, 4)
        root.setSpacing(8)

        # 资格过滤状态
        self.elig_label = QLabel(
            "选考资格过滤不可用（缺「选考科目要求」），结果未按选考剔除，仅作方向参考。"
        )
        self.elig_label.setObjectName("WarnBanner")
        self.elig_label.setWordWrap(True)
        root.addWidget(self.elig_label)

        # 参数区
        param_row = QHBoxLayout()
        param_row.setSpacing(8)
        hint = QLabel("区间参数（× 基准位次 P）")
        hint.setObjectName("KpiKey")
        param_row.addWidget(hint)

        self.sp_chong_lo = self._make_spin(0.88)
        self.sp_chong_hi = self._make_spin(0.95)
        self.sp_wen_hi = self._make_spin(1.05)
        self.sp_bao_hi = self._make_spin(1.15)

        for label, spin in (
            ("冲下限", self.sp_chong_lo),
            ("冲上限", self.sp_chong_hi),
            ("稳上限", self.sp_wen_hi),
            ("保上限", self.sp_bao_hi),
        ):
            item = QLabel(label)
            item.setObjectName("FieldLabel")
            param_row.addWidget(item)
            param_row.addWidget(spin)

        param_row.addStretch(1)
        root.addLayout(param_row)

        self.range_label = QLabel("请先在上方完成定位，得到基准位次 P。")
        self.range_label.setObjectName("Muted")
        self.range_label.setWordWrap(True)
        root.addWidget(self.range_label)

        # 计数 + 档位/学科筛选
        count_row = QHBoxLayout()
        count_row.setSpacing(12)

        self.count_labels: dict[str, QLabel] = {}
        for bucket in BUCKETS:
            label = QLabel(f"{bucket} 0 条")
            label.setObjectName("KpiKey")
            self.count_labels[bucket] = label
            count_row.addWidget(label)

        count_row.addStretch(1)

        self.benke_check = QCheckBox("仅本科")
        self.benke_check.setChecked(True)
        self.benke_check.setToolTip("勾选后只匹配本科专业（专业代号 0 开头），剔除专科")
        self.benke_check.stateChanged.connect(self._on_params_changed)
        count_row.addWidget(self.benke_check)

        bucket_label = QLabel("档位")
        bucket_label.setObjectName("FieldLabel")
        count_row.addWidget(bucket_label)
        self.bucket_combo = QComboBox()
        self.bucket_combo.addItems([FILTER_ALL, *BUCKETS])
        self.bucket_combo.setFixedWidth(80)
        self.bucket_combo.currentTextChanged.connect(self._refresh_table)
        count_row.addWidget(self.bucket_combo)

        level_label = QLabel("一级学科")
        level_label.setObjectName("FieldLabel")
        count_row.addWidget(level_label)
        self.level1_combo = QComboBox()
        self.level1_combo.setFixedWidth(140)
        self.level1_combo.currentTextChanged.connect(self._refresh_table)
        count_row.addWidget(self.level1_combo)

        reset_btn = QPushButton("重置")
        reset_btn.setObjectName("GhostButton")
        reset_btn.setFixedWidth(60)
        reset_btn.clicked.connect(self.reset_filters)
        count_row.addWidget(reset_btn)

        root.addLayout(count_row)

        # 关键字 + 导入 / 导出
        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self.keyword_edit = QLineEdit()
        self.keyword_edit.setPlaceholderText("搜索院校 / 专业 / 专业代码")
        self.keyword_edit.setClearButtonEnabled(True)
        self.keyword_edit.textChanged.connect(self._refresh_table)
        action_row.addWidget(self.keyword_edit, 1)

        self.import_btn = QPushButton("导入补充数据")
        self.import_btn.setObjectName("GhostButton")
        self.import_btn.clicked.connect(self._on_import)
        action_row.addWidget(self.import_btn)

        self.export_btn = QPushButton("导出结果")
        self.export_btn.clicked.connect(self._on_export)
        action_row.addWidget(self.export_btn)

        root.addLayout(action_row)

        # 表格
        self.model = MatchTableModel(self)
        self.table_view = QTableView()
        self.table_view.setModel(self.model)
        self.table_view.setSortingEnabled(True)
        self.table_view.setAlternatingRowColors(True)
        self.table_view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_view.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table_view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_view.verticalHeader().setVisible(False)
        self.table_view.setWordWrap(False)
        self.table_view.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.table_view.doubleClicked.connect(self._on_row_double_clicked)
        self.table_view.setToolTip("可左右拖动查看扩展字段；双击任意一行查看并补录专业详情")

        header = self.table_view.horizontalHeader()
        header.setMinimumSectionSize(50)
        widths = {0: 52, 3: 76, 4: 64, 5: 96, 6: 110, 7: 84,
                  8: 124, 9: 196, 10: 160, 11: 130, 12: 96, 13: 200, 14: 260, 15: 180}
        for index, width in widths.items():
            self.table_view.setColumnWidth(index, width)
        header.setSectionResizeMode(1, QHeaderView.Interactive)
        header.setSectionResizeMode(2, QHeaderView.Interactive)
        self.table_view.setColumnWidth(1, 190)
        self.table_view.setColumnWidth(2, 220)
        header.setStretchLastSection(False)
        root.addWidget(self.table_view, 1)

        # 空档提示
        self.empty_label = QLabel("")
        self.empty_label.setObjectName("WarnBanner")
        self.empty_label.setWordWrap(True)
        self.empty_label.setVisible(False)
        root.addWidget(self.empty_label)

        for spin in (self.sp_chong_lo, self.sp_chong_hi, self.sp_wen_hi, self.sp_bao_hi):
            spin.valueChanged.connect(self._on_params_changed)

    def _make_spin(self, value: float) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(0.50, 2.00)
        spin.setSingleStep(0.01)
        spin.setDecimals(2)
        spin.setValue(value)
        spin.setFixedWidth(80)
        return spin

    # ---------------- 逻辑 ----------------
    def current_params(self) -> MatchParams:
        return MatchParams(
            chong_lo=self.sp_chong_lo.value(),
            chong_hi=self.sp_chong_hi.value(),
            wen_hi=self.sp_wen_hi.value(),
            bao_hi=self.sp_bao_hi.value(),
        )

    def set_base_rank(self, base_rank: int) -> None:
        self._base_rank = max(1, base_rank)
        self.recompute()

    def _on_params_changed(self) -> None:
        if self._base_rank is not None:
            self.recompute()

    def recompute(self) -> None:
        if self._base_rank is None:
            return

        params = self.current_params()
        error = validate_params(params)
        if error:
            self.range_label.setText(f"参数错误：{error}")
            self.model.set_items([])
            self._set_counts({b: 0 for b in BUCKETS})
            self._show_empty("参数不合法，已暂停匹配。")
            return

        records = self._table.records
        if self.benke_check.isChecked():
            records = [r for r in records if r.is_benke]
        self._result = match(
            records,
            self._base_rank,
            params,
            unfilled=self._table.unfilled,
        )
        base = self._base_rank
        self.range_label.setText(
            f"基准位次 P = {base:,}　｜　"
            f"冲 {int(base * params.chong_lo):,}–{int(base * params.chong_hi):,}　"
            f"稳 {int(base * params.chong_hi):,}–{int(base * params.wen_hi):,}　"
            f"保 {int(base * params.wen_hi):,}–{int(base * params.bao_hi):,}"
        )
        self._set_counts({b: self._result.count(b) for b in BUCKETS})
        self._refresh_table()

        total = sum(self._result.count(b) for b in BUCKETS)
        if total == 0:
            self._show_empty(
                "预测位次附近无匹配院校，建议放宽区间"
                "（例如把冲下限调小、保上限调大），或检查位次是否输入正确。"
            )
        else:
            self._show_empty("")

    def _set_counts(self, counts: dict[str, int]) -> None:
        colors = {BUCKET_CHONG: "#d97706", BUCKET_WEN: "#2563eb", BUCKET_BAO: "#059669"}
        for bucket, label in self.count_labels.items():
            n = counts.get(bucket, 0)
            label.setText(f"{bucket} {n:,} 条" + ("（无匹配）" if n == 0 else ""))
            label.setStyleSheet(f"color:{colors.get(bucket, '#16202e')};font-weight:500;")

    def _show_empty(self, text: str) -> None:
        self.empty_label.setText(text)
        self.empty_label.setVisible(bool(text))

    # ---------------- 筛选 ----------------
    def reset_filters(self) -> None:
        self.keyword_edit.clear()
        self.bucket_combo.setCurrentText(FILTER_ALL)
        if self.level1_combo.count():
            self.level1_combo.setCurrentIndex(0)

    def _current_items(self) -> list[MatchItem]:
        """按档位 + 关键字 + 一级学科过滤后的结果。"""
        if not self._result:
            return []
        bucket = self.bucket_combo.currentText()
        if bucket == FILTER_ALL:
            items: list[MatchItem] = []
            for name in BUCKETS:
                items.extend(self._result.buckets.get(name, []))
        else:
            items = list(self._result.buckets.get(bucket, []))

        keyword = self.keyword_edit.text().strip().lower()
        level1 = self.level1_combo.currentText()
        if keyword:
            items = [
                x for x in items
                if keyword in x.record.school_name.lower()
                or keyword in x.record.major_name.lower()
                or keyword in x.record.major_code.lower()
            ]
        if level1 and level1 != FILTER_ALL:
            items = [
                x for x in items
                if (self._ext_map.get((x.record.school_name, x.record.major_name))
                    and self._ext_map[(x.record.school_name, x.record.major_name)].values.get("level1") == level1)
            ]
        return items

    def _refresh_table(self) -> None:
        self.model.set_items(self._current_items())

    # ---------------- 扩展字段 ----------------
    def _reload_ext(self) -> None:
        self._ext_map = self._store.load_map()
        self.model.set_ext_map(self._ext_map)
        self._reload_level1()

    def _reload_level1(self) -> None:
        values = sorted(
            {
                rec.values.get("level1", "").strip()
                for rec in self._ext_map.values()
                if rec.values.get("level1", "").strip()
            }
        )
        current = self.level1_combo.currentText()
        self.level1_combo.blockSignals(True)
        self.level1_combo.clear()
        self.level1_combo.addItems([FILTER_ALL, *values])
        if current in values:
            self.level1_combo.setCurrentText(current)
        self.level1_combo.blockSignals(False)

    def _on_row_double_clicked(self, index) -> None:
        item = self.model.item_at(index.row())
        if not item:
            return
        ext = self._ext_map.get((item.record.school_name, item.record.major_name))
        dialog = DetailDialog(item, ext, self._store, self)
        if dialog.exec():
            self._reload_ext()
            self._refresh_table()
            self.window().statusBar().showMessage(
                f"已保存：{item.record.school_name} · {item.record.major_name}", 5000
            )

    # ---------------- 导入 ----------------
    def _on_import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "选择补充数据文件", "", "表格文件 (*.xlsx *.xls *.csv)"
        )
        if not path:
            return
        try:
            rows = self._read_import_file(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "导入失败", f"读取文件出错：{exc}")
            return
        if not rows:
            QMessageBox.information(
                self,
                "没有可导入的数据",
                "未识别到有效行。请确认文件含「院校名称」「专业名称」两列。",
            )
            return
        count = self._store.upsert_many(rows)
        self._reload_ext()
        self._refresh_table()
        QMessageBox.information(self, "导入完成", f"已写入 {count} 条记录。")

    def _read_import_file(self, path: str) -> list[dict]:
        import pandas as pd

        if path.lower().endswith(".csv"):
            frame = pd.read_csv(path, dtype=str)
        else:
            frame = pd.read_excel(path, dtype=str)
        frame.columns = [str(c).strip() for c in frame.columns]

        rows: list[dict] = []
        for _, row in frame.iterrows():
            record: dict[str, str] = {}
            for column, key in IMPORT_COLUMN_MAP.items():
                if column in frame.columns:
                    value = row.get(column)
                    if isinstance(value, str) and value.strip():
                        record[key] = value.strip()

            school = record.pop("school", "")
            major = record.pop("major", "")
            if not school or not major:
                continue

            req = record.pop("req_courses", "")
            opt = record.pop("opt_courses", "")
            if req or opt:
                record["courses"] = "；".join(
                    part for part in (f"必修：{req}" if req else "",
                                      f"选修：{opt}" if opt else "") if part
                )
            rows.append({"school": school, "major": major,
                         "values": record, "source": SOURCE_IMPORT})
        return rows

    # ---------------- 导出 ----------------
    def _on_export(self) -> None:
        items = self.model._items  # noqa: SLF001
        if not items:
            QMessageBox.information(self, "没有可导出的数据", "当前筛选结果为空。")
            return
        path, selected = QFileDialog.getSaveFileName(
            self, "导出结果", "冲稳保匹配结果.xlsx", "Excel (*.xlsx);;CSV (*.csv)"
        )
        if not path:
            return

        headers = [name for name, _ in COLUMNS]
        data = []
        for item in items:
            record = item.record
            ext = self._ext_map.get((record.school_name, record.major_name))
            row: list = [
                item.bucket,
                record.school_name,
                record.major_name,
                record.major_code,
                record.plan,
                record.min_score,
                record.min_rank,
                item.rank_diff,
            ]
            for key in ("level1", "level2", "courses", "professors",
                        "difficulty", "employment", "employers"):
                row.append(ext.get(key) if ext else EMPTY_TEXT)
            used = sorted({s for s in ext.sources.values() if s}) if ext else []
            row.append("/".join(used) if used else EMPTY_TEXT)
            data.append(row)

        try:
            if path.lower().endswith(".csv") or "csv" in selected.lower():
                import csv

                with open(path, "w", newline="", encoding="utf-8-sig") as f:
                    writer = csv.writer(f)
                    writer.writerow(headers)
                    writer.writerows(data)
            else:
                import pandas as pd

                pd.DataFrame(data, columns=headers).to_excel(path, index=False)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "导出失败", f"写入文件出错：{exc}")
            return
        QMessageBox.information(
            self, "导出完成", f"已导出 {len(data)} 行到：\n{os.path.abspath(path)}"
        )
