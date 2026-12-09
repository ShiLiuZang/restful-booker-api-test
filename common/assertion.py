# -*- coding: utf-8 -*-
"""公共断言工具：封装常见接口断言与 YAML 规则驱动断言，提供清晰报错信息。"""

from __future__ import annotations

from typing import Any

import allure
import jsonschema
import requests

from common.context import extract_json_path


class ApiAssertion:
    """面向接口自动化的链式/声明式断言工具。"""

    @staticmethod
    def assert_status_code(response: requests.Response, expected: int) -> None:
        with allure.step(f"断言 HTTP 状态码 == {expected}"):
            actual = response.status_code
            assert actual == expected, (
                f"状态码断言失败: 预期 {expected}, 实际 {actual} | "
                f"URL={response.request.url} | Body={response.text[:300]}"
            )

    @staticmethod
    def assert_text_equals(response: requests.Response, expected: str) -> None:
        with allure.step(f"断言响应文本 == {expected!r}"):
            assert response.text == expected, f"响应文本不一致: 预期 {expected!r}, 实际 {response.text!r}"

    @staticmethod
    def assert_text_contains(response: requests.Response, substring: str) -> None:
        with allure.step(f"断言响应文本包含 {substring!r}"):
            assert substring in response.text, f"响应文本未包含 {substring!r} | 实际: {response.text[:300]}"

    @staticmethod
    def assert_response_time(response: requests.Response, max_ms: float) -> None:
        elapsed_ms = response.elapsed.total_seconds() * 1000
        with allure.step(f"断言响应耗时 <= {max_ms}ms (实际 {elapsed_ms:.1f}ms)"):
            assert elapsed_ms <= max_ms, f"响应超时: 预期 <= {max_ms}ms, 实际 {elapsed_ms:.1f}ms"

    @staticmethod
    def assert_json_schema(response: requests.Response, schema: dict[str, Any]) -> None:
        with allure.step("断言 JSON Schema 结构合法"):
            body = response.json()
            jsonschema.validate(instance=body, schema=schema)

    @staticmethod
    def assert_json_path(response: requests.Response, path: str, expected: Any) -> None:
        with allure.step(f"断言 JSON 字段 {path} == {expected!r}"):
            body = response.json()
            actual = extract_json_path(body, path)
            assert actual == expected, f"字段 {path} 断言失败: 预期 {expected!r}, 实际 {actual!r}"

    @classmethod
    def assert_rules(cls, response: requests.Response, rules: dict[str, Any]) -> None:
        """根据 YAML 中的 expected 字典批量执行断言。"""
        if "status_code" in rules:
            cls.assert_status_code(response, int(rules["status_code"]))

        if "text_equals" in rules:
            cls.assert_text_equals(response, str(rules["text_equals"]))

        if "text_contains" in rules:
            cls.assert_text_contains(response, str(rules["text_contains"]))

        if "max_elapsed_ms" in rules:
            cls.assert_response_time(response, float(rules["max_elapsed_ms"]))

        json_rules = rules.get("json", [])
        if json_rules:
            body = response.json()
            for rule in json_rules:
                path = rule["path"]
                op = rule.get("op", "eq")
                expected = rule.get("value")
                with allure.step(f"断言 JSON {path} ({op}) {expected if expected is not None else ''}"):
                    if op == "not_exists":
                        try:
                            val = extract_json_path(body, path)
                        except KeyError:
                            continue
                        raise AssertionError(f"预期字段 {path} 不存在，但实际值为 {val!r}")

                    actual = extract_json_path(body, path)
                    if op == "eq":
                        assert actual == expected, f"{path}: 预期 {expected!r}, 实际 {actual!r}"
                    elif op == "ne":
                        assert actual != expected, f"{path}: 预期不等于 {expected!r}, 实际 {actual!r}"
                    elif op == "exists":
                        assert actual is not None, f"{path}: 预期存在且非 None"
                    elif op == "not_empty":
                        assert actual not in (None, "", [], {}), f"{path}: 预期非空，实际 {actual!r}"
                    elif op == "contains":
                        assert expected in actual, f"{path}: 预期包含 {expected!r}, 实际 {actual!r}"
                    elif op == "is_list":
                        assert isinstance(actual, list), f"{path}: 预期 list, 实际 {type(actual).__name__}"
                    elif op == "empty_list":
                        assert isinstance(actual, list) and len(actual) == 0, f"{path}: 预期空列表，实际 {actual!r}"
                    elif op == "min_len":
                        assert len(actual) >= int(expected), f"{path}: 预期长度 >= {expected}, 实际 {len(actual)}"
                    else:
                        raise ValueError(f"不支持的断言操作符: {op}")
