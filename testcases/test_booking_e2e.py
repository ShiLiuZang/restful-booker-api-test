# -*- coding: utf-8 -*-
"""预订全生命周期 7 步端到端业务闭环测试（健康检查 -> 登录 -> 创建 -> 查询 -> 局部修改 -> 删除 -> 二次查询404）。"""

from __future__ import annotations

import copy
from typing import Any

import allure
import pytest

from apis.auth_api import AuthApi
from apis.booking_api import BookingApi
from common.assertion import ApiAssertion
from common.context import TestContext, extract_json_path
from config.settings import Settings


@allure.epic("Restful-Booker 接口自动化测试")
@allure.feature("预订核心业务闭环")
class TestBookingLifecycleE2E:
    """端到端主链路回归，对应线上冒烟核心场景。"""

    @pytest.mark.smoke
    @pytest.mark.e2e
    @pytest.mark.regression
    @allure.story("预订全生命周期 7 步闭环")
    @allure.title("E2E-01: 健康检查 -> 登录 -> 创建 -> 查询 -> PATCH修改 -> 删除 -> 二次查询确认404")
    @allure.severity(allure.severity_level.BLOCKER)
    def test_booking_full_lifecycle(
        self,
        auth_api: AuthApi,
        booking_api: BookingApi,
        env_settings: Settings,
        booking_dataset: dict[str, Any],
        test_context: TestContext,
    ) -> None:
        create_payload = copy.deepcopy(booking_dataset["default_booking_payload"])
        patch_payload = copy.deepcopy(booking_dataset["partial_update_payload"])
        detail_schema = booking_dataset["booking_detail_schema"]

        with allure.step("Step 1: 健康检查 GET /ping"):
            ping_resp = auth_api.ping()
            ApiAssertion.assert_status_code(ping_resp, 201)
            ApiAssertion.assert_text_equals(ping_resp, "Created")

        with allure.step("Step 2: 登录 POST /auth 提取 token"):
            auth_resp = auth_api.create_token(
                {"username": env_settings.username, "password": env_settings.password}
            )
            ApiAssertion.assert_status_code(auth_resp, 200)
            token = extract_json_path(auth_resp.json(), "$.token")
            assert token, "token 不能为空"
            test_context.set("token", token)

        with allure.step("Step 3: 创建预订 POST /booking 提取 booking_id"):
            create_resp = booking_api.create_booking(create_payload)
            ApiAssertion.assert_status_code(create_resp, 200)
            booking_id = extract_json_path(create_resp.json(), "$.bookingid")
            ApiAssertion.assert_json_path(create_resp, "$.booking.firstname", create_payload["firstname"])
            ApiAssertion.assert_json_path(create_resp, "$.booking.totalprice", create_payload["totalprice"])
            test_context.set("booking_id", booking_id)

        try:
            with allure.step("Step 4: 查询预订详情 GET /booking/{id} 并校验 JSON Schema"):
                get_resp = booking_api.get_booking(test_context.get("booking_id"))
                ApiAssertion.assert_status_code(get_resp, 200)
                ApiAssertion.assert_json_schema(get_resp, detail_schema)
                ApiAssertion.assert_json_path(get_resp, "$.firstname", create_payload["firstname"])
                ApiAssertion.assert_json_path(get_resp, "$.bookingdates.checkin", create_payload["bookingdates"]["checkin"])

            with allure.step("Step 5: 局部修改预订 PATCH /booking/{id} 并验证未改字段保留"):
                patch_resp = booking_api.partial_update_booking(
                    test_context.get("booking_id"),
                    patch_payload,
                    token=test_context.get("token"),
                )
                ApiAssertion.assert_status_code(patch_resp, 200)
                ApiAssertion.assert_json_path(patch_resp, "$.firstname", patch_payload["firstname"])
                ApiAssertion.assert_json_path(patch_resp, "$.totalprice", patch_payload["totalprice"])
                ApiAssertion.assert_json_path(patch_resp, "$.lastname", create_payload["lastname"])

            with allure.step("Step 6: 删除预订 DELETE /booking/{id}（预期 201 Created）"):
                del_resp = booking_api.delete_booking(
                    test_context.get("booking_id"),
                    token=test_context.get("token"),
                )
                ApiAssertion.assert_status_code(del_resp, 201)
                ApiAssertion.assert_text_equals(del_resp, "Created")
                test_context.set("deleted", True)

            with allure.step("Step 7: 二次查询确认已删除（预期 404 Not Found）"):
                verify_resp = booking_api.get_booking(test_context.get("booking_id"))
                ApiAssertion.assert_status_code(verify_resp, 404)
        finally:
            # 兜底清理：若中间步骤失败未执行到 Step 6，仍自动清理测试数据
            if not test_context.get("deleted") and test_context.get("booking_id"):
                booking_api.delete_booking(test_context.get("booking_id"), token=test_context.get("token"))
