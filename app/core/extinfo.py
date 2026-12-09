# -*- coding: utf-8 -*-
"""扩展字段存储（本地 SQLite）。

设计要点
--------
- 主键用「院校名称 + 专业名称」，不用专业代号（代号逐年重编）。
- 每个字段单独记录来源标记，便于区分“官方网页 / 用户导入 / 手工补录”。
- 没有数据的字段一律返回“暂无数据”，绝不推测填充。
"""

from __future__ import annotations

import json
import shutil
import os
import sqlite3
from dataclasses import dataclass, field

from app.config import writable_data_dir

DB_FILENAME = "ext_info.db"

# (字段名, 界面标签)
EXT_FIELDS: tuple[tuple[str, str], ...] = (
    ("level1", "一级学科"),
    ("level2", "二级学科"),
    ("courses", "必修/选修课程"),
    ("professors", "核心课程教授"),
    ("difficulty", "难易程度"),
    ("employment", "就业场景"),
    ("employers", "主要就业单位（校级）"),
)

EMPTY_TEXT = "暂无数据"
SOURCE_OFFICIAL = "官方网页"
SOURCE_IMPORT = "用户导入"
SOURCE_MANUAL = "手工补录"


@dataclass
class ExtRecord:
    """一个「院校 + 专业」的扩展信息。"""

    school: str
    major: str
    values: dict[str, str] = field(default_factory=dict)
    sources: dict[str, str] = field(default_factory=dict)
    updated_at: str = ""

    def get(self, key: str) -> str:
        """取字段值，空值统一返回“暂无数据”。"""
        value = (self.values.get(key) or "").strip()
        return value if value else EMPTY_TEXT

    def source_of(self, key: str) -> str:
        return self.sources.get(key) or "—"


class ExtStore:
    """扩展字段的 SQLite 存取。"""

    def __init__(self, filename: str = DB_FILENAME) -> None:
        self.path = os.path.join(writable_data_dir(), filename)

        # 首次运行：可写目录没有库、但程序内自带一份时，先复制过去。
        # macOS 的 .app 包内不可写，必须落到用户目录；Windows 下作为兜底。
        if not os.path.exists(self.path):
            try:
                from app.config import resource_path

                bundled = resource_path(os.path.join("data", filename))
                if os.path.exists(bundled) and os.path.abspath(bundled) != os.path.abspath(self.path):
                    os.makedirs(os.path.dirname(self.path), exist_ok=True)
                    shutil.copy2(bundled, self.path)
            except Exception:  # noqa: BLE001
                pass

        self._conn = sqlite3.connect(self.path)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        cols = ", ".join(f"{key} TEXT" for key, _ in EXT_FIELDS)
        self._conn.execute(
            f"""
            CREATE TABLE IF NOT EXISTS ext_info (
                school TEXT NOT NULL,
                major TEXT NOT NULL,
                {cols},
                sources TEXT,
                updated_at TEXT,
                PRIMARY KEY (school, major)
            )
            """
        )
        self._conn.commit()

    # ---------------- 读取 ----------------
    def load_map(self) -> dict[tuple[str, str], ExtRecord]:
        """一次性读取全部扩展记录。"""
        result: dict[tuple[str, str], ExtRecord] = {}
        cursor = self._conn.execute("SELECT * FROM ext_info")
        for row in cursor.fetchall():
            values = {key: (row[key] or "") for key, _ in EXT_FIELDS}
            try:
                sources = json.loads(row["sources"] or "{}")
            except (TypeError, ValueError):
                sources = {}
            result[(row["school"], row["major"])] = ExtRecord(
                school=row["school"],
                major=row["major"],
                values=values,
                sources=sources,
                updated_at=row["updated_at"] or "",
            )
        return result

    # ---------------- 写入 ----------------
    def upsert(self, school: str, major: str, values: dict[str, str], source: str) -> None:
        """写入或更新一条记录；只更新传入的字段，其余保留。"""
        existing = self.load_map().get((school, major))
        merged = dict(existing.values) if existing else {key: "" for key, _ in EXT_FIELDS}
        sources = dict(existing.sources) if existing else {}

        for key, value in values.items():
            if key not in merged:
                continue
            text = (value or "").strip()
            if text:
                merged[key] = text
                sources[key] = source

        cols = ", ".join(key for key, _ in EXT_FIELDS)
        placeholders = ", ".join("?" for _ in EXT_FIELDS)
        updates = ", ".join(f"{key}=excluded.{key}" for key, _ in EXT_FIELDS)
        params = [
            school,
            major,
            *[merged.get(key, "") for key, _ in EXT_FIELDS],
            json.dumps(sources, ensure_ascii=False),
            _now(),
        ]
        self._conn.execute(
            f"""
            INSERT INTO ext_info (school, major, {cols}, sources, updated_at)
            VALUES (?, ?, {placeholders}, ?, ?)
            ON CONFLICT(school, major) DO UPDATE SET
                {updates}, sources=excluded.sources, updated_at=excluded.updated_at
            """,
            params,
        )
        self._conn.commit()

    def upsert_many(self, rows: list[dict]) -> int:
        """批量写入；rows 每项含 school/major/values/source。"""
        count = 0
        for item in rows:
            school = (item.get("school") or "").strip()
            major = (item.get("major") or "").strip()
            if not school or not major:
                continue
            self.upsert(school, major, item.get("values") or {}, item.get("source") or SOURCE_IMPORT)
            count += 1
        return count

    def bulk_upsert(self, rows: list[dict], source: str) -> int:
        """大批量写入（一次事务）。

        rows 每项：{"school":..., "major":..., "values": {...}}
        与 upsert 的差别：先一次性读出现有数据，再 executemany，避免逐条全表读取。
        """
        if not rows:
            return 0

        existing = self.load_map()
        payload = []
        cols = ", ".join(key for key, _ in EXT_FIELDS)
        placeholders = ", ".join("?" for _ in EXT_FIELDS)
        updates = ", ".join(f"{key}=excluded.{key}" for key, _ in EXT_FIELDS)
        now = _now()

        for item in rows:
            school = (item.get("school") or "").strip()
            major = (item.get("major") or "").strip()
            if not school or not major:
                continue
            old = existing.get((school, major))
            merged = dict(old.values) if old else {key: "" for key, _ in EXT_FIELDS}
            sources = dict(old.sources) if old else {}
            for key, value in (item.get("values") or {}).items():
                if key not in merged:
                    continue
                text = (value or "").strip()
                if text:
                    merged[key] = text
                    sources[key] = source
            payload.append([
                school, major,
                *[merged.get(key, "") for key, _ in EXT_FIELDS],
                json.dumps(sources, ensure_ascii=False), now,
            ])

        self._conn.executemany(
            f"""
            INSERT INTO ext_info (school, major, {cols}, sources, updated_at)
            VALUES (?, ?, {placeholders}, ?, ?)
            ON CONFLICT(school, major) DO UPDATE SET
                {updates}, sources=excluded.sources, updated_at=excluded.updated_at
            """,
            payload,
        )
        self._conn.commit()
        return len(payload)

    def close(self) -> None:
        self._conn.close()


def _now() -> str:
    from datetime import datetime

    return datetime.now().strftime("%Y-%m-%d %H:%M")
