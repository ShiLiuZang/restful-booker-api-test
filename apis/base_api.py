# -*- coding: utf-8 -*-
"""业务接口基类：所有模块 API 类均继承自 BaseApi，复用同一个 HttpClient。"""

from __future__ import annotations

from common.request_util import HttpClient


class BaseApi:
    """API 封装层基类。"""

    def __init__(self, client: HttpClient) -> None:
        self.client = client
