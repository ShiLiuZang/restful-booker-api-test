# -*- coding: utf-8 -*-
"""预订业务模块 API 封装（/booking CRUD + 鉴权方式封装）。"""

from __future__ import annotations

import base64
from typing import Any

import requests

from apis.base_api import BaseApi


class BookingApi(BaseApi):
    """Restful-Booker 预订管理接口集合。"""

    @staticmethod
    def build_auth_headers(
        *,
        token: str | None = None,
        basic_credentials: tuple[str, str] | None = None,
        raw_authorization: str | None = None,
        accept: str = "application/json",
        content_type: str | None = "application/json",
    ) -> dict[str, str]:
        """构造统一请求头，支持 Cookie Token、Basic Auth 或无鉴权测试。"""
        headers: dict[str, str] = {}
        if accept:
            headers["Accept"] = accept
        if content_type:
            headers["Content-Type"] = content_type
        if token is not None:
            headers["Cookie"] = f"token={token}"
        if raw_authorization is not None:
            headers["Authorization"] = raw_authorization
        elif basic_credentials is not None:
            user, pwd = basic_credentials
            encoded = base64.b64encode(f"{user}:{pwd}".encode("utf-8")).decode("ascii")
            headers["Authorization"] = f"Basic {encoded}"
        return headers

    def get_booking_ids(
        self,
        *,
        firstname: str | None = None,
        lastname: str | None = None,
        checkin: str | None = None,
        checkout: str | None = None,
        extra_params: dict[str, Any] | None = None,
    ) -> requests.Response:
        """查询预订 ID 列表 GET /booking（自动忽略未传入的筛选条件）。"""
        params: dict[str, Any] = {
            "firstname": firstname,
            "lastname": lastname,
            "checkin": checkin,
            "checkout": checkout,
        }
        if extra_params:
            params.update(extra_params)
        return self.client.request("GET", "/booking", params=params)

    def get_booking(self, booking_id: int | str, accept: str = "application/json") -> requests.Response:
        """查询单条预订详情 GET /booking/{id}。"""
        headers = {"Accept": accept} if accept else None
        return self.client.request("GET", f"/booking/{booking_id}", headers=headers)

    def create_booking(self, payload: dict[str, Any], accept: str = "application/json") -> requests.Response:
        """创建预订 POST /booking。"""
        headers = {"Content-Type": "application/json", "Accept": accept}
        return self.client.request("POST", "/booking", headers=headers, json_body=payload)

    def create_booking_raw(self, raw_body: str, content_type: str = "application/json") -> requests.Response:
        """发送原始字符串请求体创建预订（用于非法 JSON 异常测试）。"""
        headers = {"Content-Type": content_type, "Accept": "application/json"}
        return self.client.request("POST", "/booking", headers=headers, data=raw_body)

    def update_booking(
        self,
        booking_id: int | str,
        payload: dict[str, Any],
        *,
        token: str | None = None,
        basic_credentials: tuple[str, str] | None = None,
        raw_authorization: str | None = None,
    ) -> requests.Response:
        """全量更新预订 PUT /booking/{id}。"""
        headers = self.build_auth_headers(
            token=token,
            basic_credentials=basic_credentials,
            raw_authorization=raw_authorization,
        )
        return self.client.request("PUT", f"/booking/{booking_id}", headers=headers, json_body=payload)

    def partial_update_booking(
        self,
        booking_id: int | str,
        payload: dict[str, Any],
        *,
        token: str | None = None,
        basic_credentials: tuple[str, str] | None = None,
        raw_authorization: str | None = None,
    ) -> requests.Response:
        """局部更新预订 PATCH /booking/{id}。"""
        headers = self.build_auth_headers(
            token=token,
            basic_credentials=basic_credentials,
            raw_authorization=raw_authorization,
        )
        return self.client.request("PATCH", f"/booking/{booking_id}", headers=headers, json_body=payload)

    def delete_booking(
        self,
        booking_id: int | str,
        *,
        token: str | None = None,
        basic_credentials: tuple[str, str] | None = None,
        raw_authorization: str | None = None,
    ) -> requests.Response:
        """删除预订 DELETE /booking/{id}（靶场成功返回 201 Created）。"""
        headers = self.build_auth_headers(
            token=token,
            basic_credentials=basic_credentials,
            raw_authorization=raw_authorization,
            accept="",
            content_type="application/json",
        )
        return self.client.request("DELETE", f"/booking/{booking_id}", headers=headers)
