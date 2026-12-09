# -*- coding: utf-8 -*-
"""冲稳保匹配。

方向约定：投档“最低位次”数值越小，代表该专业录取门槛越高（越难）。
因此以考生基准位次 P 为参照：
    冲：0.88P ≤ 最低位次 < 0.95P   （门槛比考生更靠前，需要“跳一跳”）
    稳：0.95P ≤ 最低位次 ≤ 1.05P
    保：1.05P < 最低位次 ≤ 1.15P   （门槛比考生靠后，相对安全）
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.core.admissions import AdmissionRecord

BUCKET_CHONG = "冲"
BUCKET_WEN = "稳"
BUCKET_BAO = "保"
BUCKETS = (BUCKET_CHONG, BUCKET_WEN, BUCKET_BAO)


@dataclass
class MatchParams:
    """三档区间参数（相对基准位次 P 的比例）。"""

    chong_lo: float = 0.88
    chong_hi: float = 0.95
    wen_hi: float = 1.05
    bao_hi: float = 1.15


@dataclass
class MatchItem:
    """一条匹配结果。"""

    record: AdmissionRecord
    bucket: str
    rank_diff: int          # 最低位次 − 基准位次；正数表示门槛更靠后（更容易）


@dataclass
class MatchResult:
    """一次匹配的完整结果。"""

    base_rank: int
    params: MatchParams
    buckets: dict[str, list[MatchItem]] = field(default_factory=dict)
    eligibility_available: bool = False   # 选考资格过滤是否可用（当前缺数据）
    unfilled: int = 0                     # 未满额、未参与匹配的记录数

    def count(self, bucket: str) -> int:
        return len(self.buckets.get(bucket, []))


def validate_params(params: MatchParams) -> str | None:
    """校验参数是否单调递增且大于 0；返回错误信息或 None。"""
    values = (params.chong_lo, params.chong_hi, params.wen_hi, params.bao_hi)
    if any(v <= 0 for v in values):
        return "区间参数必须大于 0"
    if not (params.chong_lo < params.chong_hi < params.wen_hi < params.bao_hi):
        return "区间必须依次递增：冲下限 < 冲上限 < 稳上限 < 保上限"
    if params.chong_lo > 1.2 or params.bao_hi > 3:
        return "区间参数明显超出常规范围，请检查"
    return None


def match(
    records: list[AdmissionRecord],
    base_rank: int,
    params: MatchParams | None = None,
    unfilled: int = 0,
) -> MatchResult:
    """按基准位次做冲稳保匹配。"""
    params = params or MatchParams()
    base = max(1, base_rank)

    chong_lo = base * params.chong_lo
    chong_hi = base * params.chong_hi
    wen_hi = base * params.wen_hi
    bao_hi = base * params.bao_hi

    result = MatchResult(base_rank=base, params=params, unfilled=unfilled)
    result.buckets = {name: [] for name in BUCKETS}

    for record in records:
        rank = record.min_rank
        if chong_lo <= rank < chong_hi:
            bucket = BUCKET_CHONG
        elif chong_hi <= rank <= wen_hi:
            bucket = BUCKET_WEN
        elif wen_hi < rank <= bao_hi:
            bucket = BUCKET_BAO
        else:
            continue
        result.buckets[bucket].append(
            MatchItem(record=record, bucket=bucket, rank_diff=rank - base)
        )

    # 排序：冲按“门槛由高到低”（位次升序），稳按贴近基准位次，保按“由稳到保”（位次升序）
    result.buckets[BUCKET_CHONG].sort(key=lambda x: x.record.min_rank)
    result.buckets[BUCKET_WEN].sort(key=lambda x: abs(x.rank_diff))
    result.buckets[BUCKET_BAO].sort(key=lambda x: x.record.min_rank)

    return result
