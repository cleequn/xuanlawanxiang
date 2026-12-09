# -*- coding: utf-8 -*-
"""2026 年第一段平行投档线数据读取。

数据来源：浙江省 2026 年普通高校招生第一段平行投档分数线表（官方）。
粒度：一个“院校 + 专业”即一个志愿单位。
注意：位次为空表示该专业本轮投档未满额，门槛不明，不参与冲稳保匹配。
"""

from __future__ import annotations

import csv
from dataclasses import dataclass

from app.config import ADMISSIONS_CSV_NAME, data_path


@dataclass(frozen=True)
class AdmissionRecord:
    """一条投档线记录（志愿单位）。"""

    school_code: str
    school_name: str
    major_code: str
    major_name: str
    plan: int
    min_score: int
    min_rank: int

    @property
    def is_benke(self) -> bool:
        """是否本科。

        依据专业代号首位：0 开头为本科，5 开头为专科（高职）。
        """
        return self.major_code.startswith("0")


@dataclass
class AdmissionTable:
    """投档线数据集合。"""

    records: list[AdmissionRecord]
    unfilled: int          # 位次为空（未满额）的记录数
    total: int             # 原始记录总数


def load_admissions(csv_name: str = ADMISSIONS_CSV_NAME) -> AdmissionTable:
    """读取投档线 CSV。"""
    path = data_path(csv_name)
    records: list[AdmissionRecord] = []
    unfilled = 0
    total = 0

    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            total += 1
            rank_text = (row.get("最低位次") or "").strip()
            if rank_text == "":
                unfilled += 1
                continue
            try:
                records.append(
                    AdmissionRecord(
                        school_code=(row.get("学校代号") or "").strip(),
                        school_name=(row.get("院校名称") or "").strip(),
                        major_code=(row.get("专业代号") or "").strip(),
                        major_name=(row.get("专业名称") or "").strip(),
                        plan=int(row.get("计划数") or 0),
                        min_score=int(row.get("最低分") or 0),
                        min_rank=int(rank_text),
                    )
                )
            except (TypeError, ValueError):
                continue

    records.sort(key=lambda r: r.min_rank)
    return AdmissionTable(records=records, unfilled=unfilled, total=total)
