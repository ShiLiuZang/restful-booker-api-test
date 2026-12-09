# -*- coding: utf-8 -*-
"""YAML 测试数据读取与参数化构建工具。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from config.settings import DATA_DIR


def read_yaml(file_path: str | Path) -> Any:
    """读取 YAML 文件，支持传入绝对路径或相对于 data/ 的文件名。"""
    path = Path(file_path)
    if not path.is_absolute():
        path = DATA_DIR / path
    if not path.exists():
        raise FileNotFoundError(f"YAML 数据文件不存在: {path}")
    with path.open("r", encoding="utf-8") as fp:
        return yaml.safe_load(fp)


def write_yaml(file_path: str | Path, data: Any) -> Path:
    """将数据写入 YAML 文件（UTF-8，保留中文与字段顺序）。"""
    path = Path(file_path)
    if not path.is_absolute():
        path = DATA_DIR / path
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fp:
        yaml.safe_dump(data, fp, allow_unicode=True, sort_keys=False)
    return path


def load_test_cases(file_name: str, section: str | None = None) -> list[Any]:
    """加载指定 YAML 用例列表，并自动包装为带清晰用例 ID 的 pytest.param 列表。"""
    raw = read_yaml(file_name)
    cases = raw[section] if section else raw
    if not isinstance(cases, list):
        raise ValueError(f"期望 {file_name}({section}) 为 list，实际为 {type(cases).__name__}")

    params = []
    for idx, case in enumerate(cases, start=1):
        case_id = case.get("case_id", f"case_{idx:02d}")
        title = case.get("title", "")
        label = f"{case_id}-{title}" if title else case_id
        params.append(pytest.param(case, id=label))
    return params
