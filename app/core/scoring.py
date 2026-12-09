# -*- coding: utf-8 -*-
"""成绩计分与校验。

只负责“算分 + 找错”，不涉及界面。界面层每次输入变化都调用 evaluate()。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.config import (
    MAX_ELECTIVE_SCORE,
    MAX_REQUIRED_SCORE,
    REQUIRED_SUBJECTS,
    TOTAL_MAX_SCORE,
)


@dataclass
class ScoreResult:
    """一次计分的结果。"""

    total: int = 0                                  # 当前已填项的合计分
    errors: list[str] = field(default_factory=list)  # 阻断性问题（不能提交）
    warnings: list[str] = field(default_factory=list)  # 提示性问题（可继续）
    complete: bool = False                          # 6 门是否全部填写且合法

    @property
    def ok(self) -> bool:
        """无阻断性问题即可继续。"""
        return not self.errors


def _parse_score(raw: object, upper: int, label: str, errors: list[str]) -> int:
    """把输入解析为整数分值；非法值写入 errors 并返回 0。"""
    if raw is None or str(raw).strip() == "":
        errors.append(f"{label}未填写")
        return 0
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        errors.append(f"{label}不是有效整数")
        return 0
    if value < 0 or value > upper:
        errors.append(f"{label}应在 0–{upper} 之间")
        return 0
    return value


def evaluate(
    required: dict[str, object],
    elective: list[tuple[str, object]],
) -> ScoreResult:
    """计算总分并校验。

    参数
    ----
    required: {"语文": "120", "数学": "130", "外语": "125"}
    elective: [("物理", "90"), ("化学", "88"), ("生物", "85")]，允许重复项以暴露错误
    """
    result = ScoreResult()

    # ---- 必考 3 门 ----
    for subject in REQUIRED_SUBJECTS:
        result.total += _parse_score(
            required.get(subject), MAX_REQUIRED_SCORE, subject, result.errors
        )

    # ---- 选考 3 门 ----
    names = [name for name, _ in elective]
    if len(elective) != 3:
        result.errors.append("选考科目必须正好 3 门")
    if len(set(names)) != len(names):
        result.errors.append("选考科目不能重复")

    for subject, value in elective:
        result.total += _parse_score(
            value, MAX_ELECTIVE_SCORE, f"选考·{subject}", result.errors
        )

    # ---- 兜底：总分上限 ----
    if result.total > TOTAL_MAX_SCORE:
        result.errors.append(f"总分 {result.total} 超过上限 {TOTAL_MAX_SCORE}")

    # ---- 完整性 ----
    filled_required = all(
        str(required.get(s, "")).strip() != "" for s in REQUIRED_SUBJECTS
    )
    filled_elective = all(str(v).strip() != "" for _, v in elective)
    result.complete = (
        filled_required
        and filled_elective
        and len(elective) == 3
        and len(set(names)) == 3
        and result.ok
    )

    # ---- 非阻断提示 ----
    if result.complete:
        if result.total < 266:
            result.warnings.append(
                "总分低于 2026 年二段线（266 分），一分一段表无对应位次。"
            )
        elif result.total > 693:
            result.warnings.append(
                "总分高于 2026 年分段表最高分（693 分），位次按最高分段（392 名）处理。"
            )

    return result
