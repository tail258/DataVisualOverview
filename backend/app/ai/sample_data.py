from __future__ import annotations

import csv
import io
import json
from typing import Any, Literal


MAX_SAMPLE_ROWS = 50
MAX_SAMPLE_FIELDS = 30
MAX_SAMPLE_BYTES = 64 * 1024


def _validate_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if not rows:
        raise ValueError("样例数据至少需要一行记录")
    if len(rows) > MAX_SAMPLE_ROWS:
        raise ValueError(f"样例数据最多允许 {MAX_SAMPLE_ROWS} 行")

    first_fields = list(rows[0])
    if not first_fields:
        raise ValueError("样例数据至少需要一个字段")
    if len(first_fields) > MAX_SAMPLE_FIELDS:
        raise ValueError(f"样例数据最多允许 {MAX_SAMPLE_FIELDS} 个字段")
    if any(not isinstance(name, str) or not name.strip() for name in first_fields):
        raise ValueError("样例数据字段名不能为空")

    expected_fields = set(first_fields)
    for row in rows:
        if not isinstance(row, dict) or set(row) != expected_fields:
            raise ValueError("样例数据每一行必须包含相同字段")
    return rows


def parse_sample_data(
    data_format: Literal["csv", "json"], content: str
) -> list[dict[str, Any]]:
    if len(content.encode("utf-8")) > MAX_SAMPLE_BYTES:
        raise ValueError(f"样例数据不能超过 {MAX_SAMPLE_BYTES // 1024} KB")
    if not content.strip():
        raise ValueError("样例数据不能为空")

    if data_format == "json":
        try:
            value = json.loads(content)
        except json.JSONDecodeError as error:
            raise ValueError(f"JSON 样例数据格式错误：{error.msg}") from error
        if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
            raise ValueError("JSON 样例数据必须是对象数组")
        return _validate_rows(value)

    if data_format == "csv":
        try:
            reader = csv.DictReader(io.StringIO(content))
            if not reader.fieldnames or any(
                field is None or not field.strip() for field in reader.fieldnames
            ):
                raise ValueError("CSV 必须包含非空表头")
            if len(set(reader.fieldnames)) != len(reader.fieldnames):
                raise ValueError("CSV 字段名不能重复")
            rows = [dict(row) for row in reader]
        except csv.Error as error:
            raise ValueError(f"CSV 样例数据格式错误：{error}") from error
        return _validate_rows(rows)

    raise ValueError("样例数据格式只能是 csv 或 json")
