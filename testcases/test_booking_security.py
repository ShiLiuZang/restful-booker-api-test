# -*- coding: utf-8 -*-
"""预订鉴权与防越权专项回归测试（覆盖未鉴权/伪造Token/错误BasicAuth 403，以及有效 BasicAuth 200）。"""

from __future__ import annotations

import copy
from typing import Any

import allure
import pytest

from apis.booking_api import BookingApi
from common.assertion import ApiAssertion
from common.yaml_util import load_test_cases
from config.settings import Settings


@allure.epic("Restful-Booker 接口自动化测试")
@allure.feature("鉴权与防越权安全模块")
class TestBookingSecurity:
    """验证 PUT / PATCH / DELETE 写接口的权限控制边界。"""

    @pytest.mark.security
    @pytest.mark.regression
    @allure.story("非法或缺失凭据写操作拦截（403）")
    @pytest.mark.parametrize("case", load_test_cases("booking_data.yaml", "unauthorized_matrix_cases"))
    def test_unauthorized_write_operations_blocked(
        self,
        booking_api: BookingApi,
        created_booking: dict[str, Any],
        booking_dataset: dict[str, Any],
        case: dict[str, Any],
    ) -> None:
        allure.dynamic.title(f"{case['case_id']}: {case['title']}")
        booking_id = created_booking["booking_id"]
        method = case["method"].upper()
        auth_mode = case["auth_mode"]

        auth_kwargs: dict[str, Any] = {}
        if auth_mode == "invalid_token":
            auth_kwargs["token"] = "invalid_fake_token_12345"
        elif auth_mode == "invalid_basic":
            auth_kwargs["basic_credentials"] = ("admin", "wrong_password")

        if method == "PUT":
            payload = copy.deepcopy(booking_dataset["updated_booking_payload"])
            resp = booking_api.update_booking(booking_id, payload, **auth_kwargs)
        elif method == "PATCH":
            payload = copy.deepcopy(booking_dataset["partial_update_payload"])
            resp = booking_api.partial_update_booking(booking_id, payload, **auth_kwargs)
        elif method == "DELETE":
            resp = booking_api.delete_booking(booking_id, **auth_kwargs)
        else:
            raise ValueError(f"不支持的测试方法: {method}")

        ApiAssertion.assert_status_code(resp, int(case["expected_status"]))

    @pytest.mark.security
    @pytest.mark.regression
    @allure.story("有效 BasicAuth 替代 Cookie 鉴权")
    @allure.title("SEC-08: PUT 携带有效 BasicAuth 全量更新成功（200）")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_put_with_valid_basic_auth(
        self,
        booking_api: BookingApi,
        created_booking: dict[str, Any],
        booking_dataset: dict[str, Any],
        env_settings: Settings,
    ) -> None:
        booking_id = created_booking["booking_id"]
        payload = copy.deepcopy(booking_dataset["basic_auth_update_payload"])

        resp = booking_api.update_booking(
            booking_id,
            payload,
            basic_credentials=(env_settings.username, env_settings.password),
        )
        ApiAssertion.assert_status_code(resp, 200)
        ApiAssertion.assert_json_path(resp, "$.firstname", payload["firstname"])
        ApiAssertion.assert_json_path(resp, "$.totalprice", payload["totalprice"])
