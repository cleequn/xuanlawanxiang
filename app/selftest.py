# -*- coding: utf-8 -*-
"""打包自检：仅在环境变量 XNWZ_SELFTEST=1 时运行。

用于验证冻结后的 exe 能否正确加载数据、完成匹配、写入数据库与导出 Excel。
结果写入 <可写数据目录>/selftest.log，并以退出码表示成败（0 成功 / 1 失败）。
"""

from __future__ import annotations

import os
import traceback

from app.config import writable_data_dir


def run() -> int:
    lines: list[str] = []
    code = 0
    try:
        from app.core.admissions import load_admissions
        from app.core.extinfo import EMPTY_TEXT, ExtStore
        from app.core.matcher import MatchParams, match
        from app.core.predictor import predict
        from app.core.ranker import SegTable

        seg = SegTable()
        lines.append(f"分段表 OK：{seg.min_score}-{seg.max_score}，总人数 {seg.total}")

        rank = seg.rank_of(600)
        lines.append(f"600 分 -> 位次 {rank.value}")
        assert rank.value == 54748, "位次换算结果与预期不符"

        pred = predict(seg, rank.value)
        lines.append(f"三档：{[s.rank for s in pred.scenarios]}")

        table = load_admissions()
        lines.append(f"投档线 OK：{len(table.records)} 条，未满额 {table.unfilled}")

        result = match(table.records, pred.base_rank, MatchParams(), table.unfilled)
        counts = {b: result.count(b) for b in ("冲", "稳", "保")}
        lines.append(f"匹配结果：{counts}")
        assert counts == {"冲": 328, "稳": 457, "保": 471}, "匹配条数与预期不符"

        store = ExtStore()
        lines.append(f"扩展库 OK：{store.path}")

        import pandas as pd

        frame = pd.DataFrame(
            [["冲", "示例校验行", "示例专业", "001", 1, 600, 54748, -100]],
            columns=["档位", "院校名称", "专业名称", "专业代码", "计划数",
                     "2026 最低分", "2026 最低位次", "位次差"],
        )
        out = os.path.join(writable_data_dir(), "selftest_export.xlsx")
        frame.to_excel(out, index=False)
        lines.append(f"pandas/openpyxl 导出 OK：{out}（{os.path.getsize(out)} 字节）")
        os.remove(out)

        lines.append(f"空字段占位：{EMPTY_TEXT}")
        lines.append("SELFTEST=OK")
    except Exception:  # noqa: BLE001
        code = 1
        lines.append("SELFTEST=FAIL")
        lines.append(traceback.format_exc())

    log_path = os.path.join(writable_data_dir(), "selftest.log")
    with open(log_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return code
