# -*- coding: utf-8 -*-
"""健康检查与认证模块全量回归测试（1 条健康检查 + 13 条 YAML 数据驱动认证用例）。"""

from __future__ import annotations

from typing import Any

import allure
import pytest

from apis.auth_api import AuthApi
from common.assertion import ApiAssertion
from common.yaml_util import load_test_cases

_SEVERITY_MAP = {
    "blocker": allure.severity_level.BLOCKER,
    "critical": allure.severity_level.CRITICAL,
    "normal": allure.severity_level.NORMAL,
    "minor": allure.severity_level.MINOR,
    "trivial": allure.severity_level.TRIVIAL,
}


@allure.epic("Restful-Booker 接口自动化测试")
@allure.feature("健康检查与认证模块")
class TestHealthAndAuth:
    """覆盖 /ping 与 /auth 的正向、负向、边界及安全校验。"""

    @pytest.mark.smoke
    @pytest.mark.auth
    @pytest.mark.regression
    @allure.story("服务健康检查")
    @allure.title("PING-01: GET /ping 服务存活检查返回 201 Created")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_health_check_ping(self, auth_api: AuthApi) -> None:
        resp = auth_api.ping()
        ApiAssertion.assert_status_code(resp, 201)
        ApiAssertion.assert_text_equals(resp, "Created")
        ApiAssertion.assert_response_time(resp, 5000)

    @pytest.mark.auth
    @pytest.mark.regression
    @allure.story("登录获取 Token（JSON 参数化全量校验）")
    @pytest.mark.parametrize("case", load_test_cases("auth_data.yaml", "auth_json_cases"))
    def test_auth_json_matrix(self, auth_api: AuthApi, case: dict[str, Any]) -> None:
        allure.dynamic.title(f"{case['case_id']}: {case['title']}")
        allure.dynamic.tag(case.get("category", "常规"))
        allure.dynamic.severity(_SEVERITY_MAP.get(case.get("severity", "normal"), allure.severity_level.NORMAL))

        resp = auth_api.create_token(case["payload"])
        ApiAssertion.assert_rules(resp, case["expected"])

    @pytest.mark.auth
    @pytest.mark.regression
    @allure.story("登录获取 Token（原始非法请求体校验）")
    @pytest.mark.parametrize("case", load_test_cases("auth_data.yaml", "auth_raw_cases"))
    def test_auth_invalid_raw_json(self, auth_api: AuthApi, case: dict[str, Any]) -> None:
        allure.dynamic.title(f"{case['case_id']}: {case['title']}")
        allure.dynamic.tag(case.get("category", "负向"))

        resp = auth_api.create_token_raw(case["raw_body"])
        ApiAssertion.assert_rules(resp, case["expected"])
