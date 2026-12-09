# -*- coding: utf-8 -*-
"""健康检查与认证模块 API 封装（GET /ping, POST /auth）。"""

from __future__ import annotations

from typing import Any

import requests

from apis.base_api import BaseApi


class AuthApi(BaseApi):
    """Restful-Booker 健康检查与认证接口。"""

    def ping(self) -> requests.Response:
        """健康检查接口 GET /ping（预期 201 Created）。"""
        return self.client.request("GET", "/ping")

    def create_token(self, payload: dict[str, Any]) -> requests.Response:
        """登录获取 Token 接口 POST /auth。"""
        headers = {"Content-Type": "application/json"}
        return self.client.request("POST", "/auth", headers=headers, json_body=payload)

    def create_token_raw(self, raw_body: str, content_type: str = "application/json") -> requests.Response:
        """发送原始字符串请求体（用于测试非法 JSON 等异常场景）。"""
        headers = {"Content-Type": content_type}
        return self.client.request("POST", "/auth", headers=headers, data=raw_body)
