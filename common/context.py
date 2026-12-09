# -*- coding: utf-8 -*-
"""运行时上下文变量池：用于多接口链路的数据传递与 {{var}} 模板渲染。"""

from __future__ import annotations

import re
from typing import Any

_VAR_PATTERN = re.compile(r"\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}")


class TestContext:
    """轻量级运行时上下文，支持存取变量及递归替换数据结构中的 {{var}} 占位符。"""

    __test__ = False  # 防止 Pytest 将工具类误判为测试类

    def __init__(self) -> None:
        self._store: dict[str, Any] = {}

    def set(self, key: str, value: Any) -> None:
        self._store[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._store.get(key, default)

    def clear(self) -> None:
        self._store.clear()

    def as_dict(self) -> dict[str, Any]:
        return dict(self._store)

    def render(self, data: Any) -> Any:
        """递归替换 str/dict/list 中的 {{var}} 占位符。"""
        if isinstance(data, str):
            # 若整个字符串恰好是一个变量引用，保留原类型（例如 int 类型的 booking_id）
            exact = _VAR_PATTERN.fullmatch(data)
            if exact and exact.group(1) in self._store:
                return self._store[exact.group(1)]

            def _replace(match: re.Match[str]) -> str:
                var_name = match.group(1)
                if var_name not in self._store:
                    return match.group(0)
                return str(self._store[var_name])

            return _VAR_PATTERN.sub(_replace, data)

        if isinstance(data, dict):
            return {k: self.render(v) for k, v in data.items()}

        if isinstance(data, list):
            return [self.render(item) for item in data]

        return data


def extract_json_path(payload: Any, path: str) -> Any:
    """极简 JSONPath 提取器，支持 $.token、$.booking.firstname、$[0].bookingid 等常见表达式。"""
    if not path:
        return payload
    expr = path.strip()
    if expr.startswith("$."):
        expr = expr[2:]
    elif expr.startswith("$"):
        expr = expr[1:]

    current = payload
    # 解析形如 booking.firstname 或 [0].bookingid 或 items[0].name
    tokens = re.findall(r"[^.\[\]]+|\[\d+\]", expr)
    for token in tokens:
        if token.startswith("[") and token.endswith("]"):
            idx = int(token[1:-1])
            if not isinstance(current, list) or idx >= len(current):
                raise KeyError(f"路径 '{path}' 索引越界: {token}")
            current = current[idx]
        else:
            if not isinstance(current, dict) or token not in current:
                raise KeyError(f"路径 '{path}' 字段不存在: {token}")
            current = current[token]
    return current
