# -*- coding: utf-8 -*-
"""统一 HTTP 请求客户端：封装 Session、自动重试、结构化日志与 Allure 附件。"""

from __future__ import annotations

import json
from typing import Any

import allure
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from common.logger import logger
from config.settings import Settings


class HttpClient:
    """基于 requests.Session 的统一 HTTP 请求层。"""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.base_url = settings.base_url.rstrip("/")
        self.timeout = settings.timeout
        self.session = requests.Session()

        retry = Retry(
            total=settings.retry_total,
            connect=settings.retry_total,
            read=settings.retry_total,
            backoff_factor=settings.retry_backoff,
            status_forcelist=(502, 503, 504),
            allowed_methods=frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry, pool_connections=16, pool_maxsize=16)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def _build_url(self, path: str) -> str:
        if path.startswith(("http://", "https://")):
            return path
        return f"{self.base_url}/{path.lstrip('/')}"

    @staticmethod
    def _mask_headers(headers: dict[str, Any] | None) -> dict[str, Any]:
        """脱敏日志与报告中的敏感鉴权头（保留前几位便于排查，不暴露完整密钥）。"""
        if not headers:
            return {}
        masked: dict[str, Any] = {}
        for k, v in headers.items():
            lower_k = k.lower()
            val_str = str(v)
            if lower_k in {"authorization", "cookie"} and len(val_str) > 12:
                masked[k] = f"{val_str[:12]}***"
            else:
                masked[k] = v
        return masked

    @staticmethod
    def _format_body(response: requests.Response) -> str:
        try:
            return json.dumps(response.json(), ensure_ascii=False, indent=2)
        except ValueError:
            text = response.text
            return text if len(text) <= 2000 else f"{text[:2000]}... (truncated, total {len(text)} chars)"

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, Any] | None = None,
        json_body: Any = None,
        data: Any = None,
        timeout: int | None = None,
        attach_allure: bool = True,
    ) -> requests.Response:
        """发送 HTTP 请求并自动记录日志和 Allure 附件。"""
        method_upper = method.upper()
        url = self._build_url(path)

        # 过滤掉值为 None 的 query 参数，防止误传空参数
        clean_params = {k: v for k, v in (params or {}).items() if v is not None} or None

        req_kwargs: dict[str, Any] = {
            "params": clean_params,
            "headers": headers,
            "timeout": timeout or self.timeout,
        }
        if json_body is not None:
            req_kwargs["json"] = json_body
        elif data is not None:
            req_kwargs["data"] = data

        logger.info(">>> %s %s | params=%s | headers=%s", method_upper, url, clean_params, self._mask_headers(headers))
        response = self.session.request(method_upper, url, **req_kwargs)
        elapsed_ms = response.elapsed.total_seconds() * 1000
        logger.info("<<< %s %s | status=%s | elapsed=%.1fms", method_upper, url, response.status_code, elapsed_ms)

        if attach_allure:
            req_snapshot = {
                "method": method_upper,
                "url": response.request.url,
                "headers": self._mask_headers(dict(response.request.headers)),
                "json": json_body,
                "data": data if isinstance(data, str) else None,
            }
            resp_snapshot = {
                "status_code": response.status_code,
                "elapsed_ms": round(elapsed_ms, 2),
                "headers": dict(response.headers),
                "body": self._format_body(response),
            }
            allure.attach(
                json.dumps(req_snapshot, ensure_ascii=False, indent=2),
                name=f"Request: {method_upper} {path}",
                attachment_type=allure.attachment_type.JSON,
            )
            allure.attach(
                json.dumps(resp_snapshot, ensure_ascii=False, indent=2),
                name=f"Response: {response.status_code} ({elapsed_ms:.0f}ms)",
                attachment_type=allure.attachment_type.JSON,
            )

        return response

    def close(self) -> None:
        self.session.close()
