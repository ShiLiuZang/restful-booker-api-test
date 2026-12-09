# -*- coding: utf-8 -*-
"""预订查询筛选、全量修改、内容协商与异常边界回归测试。"""

from __future__ import annotations

import copy
from typing import Any

import allure
import pytest

from apis.booking_api import BookingApi
from common.assertion import ApiAssertion
from common.yaml_util import load_test_cases


@allure.epic("Restful-Booker 接口自动化测试")
@allure.feature("预订查询、全量更新与异常边界")
class TestBookingCrudAndBoundary:
    """覆盖列表多条件筛选、XML 协商、PUT/PATCH 业务边界与 400/404/405 异常校验。"""

    @pytest.mark.booking
    @pytest.mark.regression
    @allure.story("列表多条件筛选查询（GET /booking）")
    @pytest.mark.parametrize("case", load_test_cases("booking_data.yaml", "query_filter_cases"))
    def test_query_booking_ids(
        self,
        booking_api: BookingApi,
        created_booking: dict[str, Any],  # 确保环境中至少存在一条匹配 Jim Brown 的数据
        case: dict[str, Any],
    ) -> None:
        allure.dynamic.title(f"{case['case_id']}: {case['title']}")
        resp = booking_api.get_booking_ids(**case.get("params", {}))
        ApiAssertion.assert_rules(resp, case["expected"])

    @pytest.mark.booking
    @pytest.mark.regression
    @allure.story("内容协商（Accept: application/xml）")
    @allure.title("GET-XML-01: 请求头 Accept 为 application/xml 时返回 XML 格式预订详情")
    def test_get_booking_as_xml(
        self,
        booking_api: BookingApi,
        created_booking: dict[str, Any],
    ) -> None:
        resp = booking_api.get_booking(created_booking["booking_id"], accept="application/xml")
        ApiAssertion.assert_status_code(resp, 200)
        ApiAssertion.assert_text_contains(resp, "<booking>")

    @pytest.mark.booking
    @pytest.mark.regression
    @allure.story("查询异常边界（404）")
    @pytest.mark.parametrize("case", load_test_cases("booking_data.yaml", "invalid_get_id_cases"))
    def test_get_booking_invalid_id(self, booking_api: BookingApi, case: dict[str, Any]) -> None:
        allure.dynamic.title(f"{case['case_id']}: {case['title']}")
        resp = booking_api.get_booking(case["booking_id"])
        ApiAssertion.assert_status_code(resp, int(case["expected_status"]))

    @pytest.mark.booking
    @pytest.mark.regression
    @allure.story("全量更新与必填字段校验（PUT /booking/{id}）")
    @allure.title("PUT-01: 有效 Token 全量修改预订成功并校验全部字段更新")
    def test_put_full_update_success(
        self,
        booking_api: BookingApi,
        auth_token: str,
        created_booking: dict[str, Any],
        booking_dataset: dict[str, Any],
    ) -> None:
        payload = copy.deepcopy(booking_dataset["updated_booking_payload"])
        resp = booking_api.update_booking(created_booking["booking_id"], payload, token=auth_token)
        ApiAssertion.assert_status_code(resp, 200)
        ApiAssertion.assert_json_schema(resp, booking_dataset["booking_detail_schema"])
        ApiAssertion.assert_json_path(resp, "$.firstname", payload["firstname"])
        ApiAssertion.assert_json_path(resp, "$.lastname", payload["lastname"])
        ApiAssertion.assert_json_path(resp, "$.totalprice", payload["totalprice"])

    @pytest.mark.booking
    @pytest.mark.regression
    @allure.story("全量更新与必填字段校验（PUT /booking/{id}）")
    @allure.title("PUT-02: 全量修改缺少必填字段 lastname 返回 400")
    def test_put_missing_required_field(
        self,
        booking_api: BookingApi,
        auth_token: str,
        created_booking: dict[str, Any],
        booking_dataset: dict[str, Any],
    ) -> None:
        payload = copy.deepcopy(booking_dataset["updated_booking_payload"])
        payload.pop("lastname")
        resp = booking_api.update_booking(created_booking["booking_id"], payload, token=auth_token)
        ApiAssertion.assert_status_code(resp, 400)

    @pytest.mark.booking
    @pytest.mark.regression
    @allure.story("局部更新空对象边界（PATCH /booking/{id}）")
    @allure.title("PATCH-01: 局部修改传入空对象 {} 返回 200 且原字段不被清空")
    def test_patch_empty_object_preserves_data(
        self,
        booking_api: BookingApi,
        auth_token: str,
        created_booking: dict[str, Any],
    ) -> None:
        resp = booking_api.partial_update_booking(created_booking["booking_id"], {}, token=auth_token)
        ApiAssertion.assert_status_code(resp, 200)
        ApiAssertion.assert_json_path(resp, "$.firstname", created_booking["payload"]["firstname"])
        ApiAssertion.assert_json_path(resp, "$.lastname", created_booking["payload"]["lastname"])

    @pytest.mark.booking
    @pytest.mark.regression
    @allure.story("不存在资源的写操作边界（405）")
    @pytest.mark.parametrize("case", load_test_cases("booking_data.yaml", "nonexistent_write_cases"))
    def test_write_nonexistent_booking_returns_405(
        self,
        booking_api: BookingApi,
        auth_token: str,
        booking_dataset: dict[str, Any],
        case: dict[str, Any],
    ) -> None:
        allure.dynamic.title(f"{case['case_id']}: {case['title']}")
        method = case["method"].upper()
        booking_id = case["booking_id"]

        if method == "PUT":
            resp = booking_api.update_booking(
                booking_id,
                copy.deepcopy(booking_dataset["updated_booking_payload"]),
                token=auth_token,
            )
        elif method == "PATCH":
            resp = booking_api.partial_update_booking(
                booking_id,
                copy.deepcopy(booking_dataset["partial_update_payload"]),
                token=auth_token,
            )
        elif method == "DELETE":
            resp = booking_api.delete_booking(booking_id, token=auth_token)
        else:
            raise ValueError(f"不支持的方法: {method}")

        ApiAssertion.assert_status_code(resp, int(case["expected_status"]))

    @pytest.mark.booking
    @pytest.mark.regression
    @allure.story("创建预订异常请求体校验（400）")
    @allure.title("POST-ERR-01: 创建预订传入非法 JSON 格式返回 400")
    def test_create_booking_invalid_raw_json(self, booking_api: BookingApi) -> None:
        resp = booking_api.create_booking_raw("{broken_json")
        ApiAssertion.assert_status_code(resp, 400)
