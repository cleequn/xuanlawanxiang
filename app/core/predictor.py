# -*- coding: utf-8 -*-
"""三档位次预测。

默认假设
--------
- 数据 C（2027 考生规模 / 招生计划）缺失时，跨年修正系数取 1.0，即
  “2027 预测位次 = 2026 等效位次”，界面必须标注“未做跨年修正”。
- 三档区间通过系数体现不确定性：
    乐观 0.97（位次前移，竞争减弱）
    中性 1.00
    保守 1.03（位次后移，竞争加剧）
  系数全部可调，方向如需反转让改这里即可。
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.ranker import SegTable

# 档位名称 -> 位次系数
SCENARIOS: dict[str, float] = {
    "乐观": 0.97,
    "中性": 1.00,
    "保守": 1.03,
}

# 数据 C 缺失时的默认跨年修正系数
DEFAULT_YEAR_CORRECTION = 1.0


@dataclass
class ScenarioResult:
    """单个档位的预测结果。"""

    name: str
    coefficient: float       # 档位系数
    rank: int                # 预测位次
    score: int | None        # 反查得到的分数（2026 口径）
    in_range: bool           # 是否在分段表覆盖范围内


@dataclass
class PredictionResult:
    """一次完整预测。"""

    rank_2026: int           # 2026 等效位次
    year_correction: float   # 跨年修正系数
    base_rank: int           # 修正后的基准位次 P
    corrected: bool          # 是否做了跨年修正
    scenarios: list[ScenarioResult]


def predict(
    seg: SegTable,
    rank_2026: int,
    year_correction: float = DEFAULT_YEAR_CORRECTION,
) -> PredictionResult:
    """以 2026 等效位次为基准，给出三档预测位次与对应分数。"""
    base = max(1, int(round(rank_2026 * year_correction)))
    corrected = abs(year_correction - 1.0) > 1e-9

    scenarios: list[ScenarioResult] = []
    for name, coef in SCENARIOS.items():
        rank = max(1, int(round(base * coef)))
        s = seg.score_of(rank)
        scenarios.append(
            ScenarioResult(
                name=name,
                coefficient=coef,
                rank=rank,
                score=s.value,
                in_range=s.in_range,
            )
        )

    return PredictionResult(
        rank_2026=rank_2026,
        year_correction=year_correction,
        base_rank=base,
        corrected=corrected,
        scenarios=scenarios,
    )
