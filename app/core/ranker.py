# -*- coding: utf-8 -*-
"""一分一段表（分数段表）读取与位次换算。

口径说明
--------
- “累计人数”即该分数对应的最低位次：分数 ≥ 该分的考生人数。
- 位次数值越小，排名越靠前。
- 分数高于表内最高分时，按最高分段累计人数处理（该段为“X 分及以上”合并统计）。
"""

from __future__ import annotations

import csv
from dataclasses import dataclass

from app.config import SEG_CSV_NAME, data_path


@dataclass
class RankResult:
    """位次换算结果。"""

    value: int | None       # 位次；None 表示超出表范围
    in_range: bool          # 是否落在分段表覆盖区间内
    note: str = ""          # 口径提示


@dataclass
class ScoreResult:
    """位次反查分数结果。"""

    value: int | None
    in_range: bool
    note: str = ""


class SegTable:
    """2026 年一分一段表。"""

    def __init__(self, csv_name: str = SEG_CSV_NAME) -> None:
        self.path = data_path(csv_name)
        # rows 按分数降序存放：(分数, 累计人数)
        self.rows: list[tuple[int, int]] = []
        self._load()

    def _load(self) -> None:
        with open(self.path, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                try:
                    score = int(row["分数"])
                    cum = int(row["累计人数(位次)"])
                except (KeyError, TypeError, ValueError):
                    continue
                self.rows.append((score, cum))
        self.rows.sort(key=lambda item: item[0], reverse=True)
        if not self.rows:
            raise ValueError(f"分段表为空或格式不正确：{self.path}")

    # ---------------- 基本属性 ----------------
    @property
    def max_score(self) -> int:
        return self.rows[0][0]

    @property
    def min_score(self) -> int:
        return self.rows[-1][0]

    @property
    def total(self) -> int:
        """表内最低分对应的累计人数（二段线上总人数）。"""
        return self.rows[-1][1]

    @property
    def top_cum(self) -> int:
        """最高分段（X 分及以上）的人数。"""
        return self.rows[0][1]

    # ---------------- 换算 ----------------
    def rank_of(self, score: int) -> RankResult:
        """总分 → 位次。"""
        if score > self.max_score:
            return RankResult(
                self.top_cum,
                True,
                f"总分高于分段表最高分 {self.max_score}，按“{self.max_score} 分及以上”段处理",
            )
        if score < self.min_score:
            return RankResult(
                None,
                False,
                f"总分低于分段表最低分 {self.min_score}（2026 年二段线），无对应位次",
            )
        for s, cum in self.rows:
            if s == score:
                return RankResult(cum, True)
        # 理论上不会走到这里（分数为整数且表内连续）
        return RankResult(None, False, "分段表未覆盖该分数")

    def score_of(self, rank: int) -> ScoreResult:
        """位次 → 分数（反查）。"""
        if rank <= 0:
            return ScoreResult(None, False, "位次必须大于 0")
        if rank > self.total:
            return ScoreResult(
                None,
                False,
                f"位次超出 2026 年分段表覆盖范围（最大 {self.total:,}）",
            )
        # 累计人数首次 ≥ 目标位次的那个分数，即为该位次所在分数
        for s, cum in self.rows:
            if cum >= rank:
                return ScoreResult(s, True)
        return ScoreResult(self.min_score, True)

    def percentile(self, rank: int) -> float:
        """位次转百分位（0–100，越小越靠前）。"""
        if self.total <= 0:
            return 0.0
        return rank / self.total * 100.0
