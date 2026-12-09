# -*- coding: utf-8 -*-
"""Pytest 全局配置与公共 Fixture：环境切换、HTTP 客户端、全局鉴权与测试数据自动清理。"""

from __future__ import annotations

import copy
from typing import Any, Generator

import allure
import pytest

from apis.auth_api import AuthApi
from apis.booking_api import BookingApi
from common.context import TestContext
from common.logger import logger
from common.request_util import HttpClient
from common.yaml_util import read_yaml
from config.settings import Settings, load_settings


def pytest_addoption(parser: pytest.Parser) -> None:
    """新增命令行参数 --env，支持 `pytest --env=staging` 切换环境。"""
    parser.addoption(
        "--env",
        action="store",
        default=None,
        help="指定测试环境（dev / test / staging），默认读取 config/config.yaml",
    )


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """让控制台中的中文参数化用例 ID 正常显示，避免被转义成 \\uXXXX。"""
    for item in items:
        item.name = item.name.encode("utf-8").decode("unicode_escape")
        item._nodeid = item.nodeid.encode("utf-8").decode("unicode_escape")


@pytest.fixture(scope="session")
def env_settings(request: pytest.FixtureRequest) -> Settings:
    """会话级环境配置。"""
    env_name = request.config.getoption("--env")
    cfg = load_settings(env_name)
    logger.info("当前运行环境: env=%s | base_url=%s", cfg.env, cfg.base_url)
    return cfg


@pytest.fixture(scope="session")
def http_client(env_settings: Settings) -> Generator[HttpClient, None, None]:
    """会话级 HTTP 客户端，自动复用 TCP 连接并在全部用例结束后关闭。"""
    client = HttpClient(env_settings)
    yield client
    client.close()


@pytest.fixture(scope="session")
def auth_api(http_client: HttpClient) -> AuthApi:
    """认证模块 API 实例。"""
    return AuthApi(http_client)


@pytest.fixture(scope="session")
def booking_api(http_client: HttpClient) -> BookingApi:
    """预订模块 API 实例。"""
    return BookingApi(http_client)


@pytest.fixture(scope="session")
def auth_token(auth_api: AuthApi, env_settings: Settings) -> str:
    """会话级鉴权 Token：整轮测试只登录一次，避免重复鉴权开销。"""
    resp = auth_api.create_token(
        {"username": env_settings.username, "password": env_settings.password}
    )
    assert resp.status_code == 200, f"前置登录失败: status={resp.status_code}, body={resp.text}"
    token = resp.json().get("token")
    assert token, f"登录响应未返回 token: {resp.text}"
    return token


@pytest.fixture(scope="session")
def booking_dataset() -> dict[str, Any]:
    """读取预订模块公共测试数据。"""
    return read_yaml("booking_data.yaml")


@pytest.fixture(scope="function")
def test_context() -> TestContext:
    """用例级上下文变量池，确保每条用例之间变量完全隔离。"""
    return TestContext()


@pytest.fixture(scope="function")
def created_booking(
    booking_api: BookingApi,
    auth_token: str,
    booking_dataset: dict[str, Any],
) -> Generator[dict[str, Any], None, None]:
    """前置造数据 + 后置自动清理夹具：无论用例成功还是失败，都会自动 DELETE 清理测试预订。"""
    payload = copy.deepcopy(booking_dataset["default_booking_payload"])
    with allure.step("前置准备：创建一条独立的测试预订数据"):
        resp = booking_api.create_booking(payload)
        assert resp.status_code == 200, f"前置创建预订失败: {resp.status_code} {resp.text}"
        body = resp.json()
        booking_id = body["bookingid"]
        logger.info("前置造数据成功: booking_id=%s", booking_id)

    yield {"booking_id": booking_id, "payload": payload, "response_body": body}

    with allure.step(f"后置清理：删除测试预订 booking_id={booking_id}"):
        del_resp = booking_api.delete_booking(booking_id, token=auth_token)
        # 201 表示清理成功；405 表示用例自身已删除该记录，均视为清理完成
        if del_resp.status_code not in (201, 405):
            logger.warning("后置清理 booking_id=%s 返回异常状态码: %s", booking_id, del_resp.status_code)
