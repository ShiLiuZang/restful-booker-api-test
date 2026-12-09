# -*- coding: utf-8 -*-
"""配置加载模块：支持多环境切换（YAML + 环境变量覆盖）。"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

# 项目根目录
ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT_DIR / "config" / "config.yaml"
DATA_DIR = ROOT_DIR / "data"
LOG_DIR = ROOT_DIR / "logs"
REPORT_DIR = ROOT_DIR / "reports"


@dataclass(frozen=True)
class Settings:
    """运行环境配置对象。"""

    env: str
    base_url: str
    timeout: int
    retry_total: int
    retry_backoff: float
    username: str
    password: str
    notify_webhook_url: str = ""
    notify_channel: str = "feishu"


def _load_raw_config() -> dict[str, Any]:
    with CONFIG_FILE.open("r", encoding="utf-8") as fp:
        return yaml.safe_load(fp) or {}


def load_settings(env: str | None = None) -> Settings:
    """加载指定环境配置，优先使用入参，其次环境变量 TEST_ENV，最后 config.yaml 默认值。"""
    raw = _load_raw_config()
    target_env = (env or os.getenv("TEST_ENV") or raw.get("default_env") or "test").strip().lower()
    envs = raw.get("environments", {})
    if target_env not in envs:
        available = ", ".join(envs.keys())
        raise ValueError(f"未知测试环境 '{target_env}'，可选环境：{available}")

    env_cfg = envs[target_env]
    auth_cfg = env_cfg.get("auth", {})
    notify_cfg = raw.get("notify", {})

    return Settings(
        env=target_env,
        base_url=os.getenv("BASE_URL", env_cfg["base_url"]).rstrip("/"),
        timeout=int(os.getenv("REQUEST_TIMEOUT", env_cfg.get("timeout", 15))),
        retry_total=int(env_cfg.get("retry_total", 2)),
        retry_backoff=float(env_cfg.get("retry_backoff", 0.5)),
        username=os.getenv("AUTH_USERNAME", auth_cfg.get("username", "admin")),
        password=os.getenv("AUTH_PASSWORD", auth_cfg.get("password", "password123")),
        notify_webhook_url=os.getenv("NOTIFY_WEBHOOK_URL", notify_cfg.get("webhook_url", "")),
        notify_channel=os.getenv("NOTIFY_CHANNEL", notify_cfg.get("channel", "feishu")),
    )


# 模块级默认配置实例，便于直接导入；若需动态切环境可调用 load_settings(env)
settings = load_settings()
