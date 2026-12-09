# -*- coding: utf-8 -*-
"""测试结果群通知工具：支持飞书 / 钉钉 / 企业微信 Webhook，未配置时静默跳过。"""

from __future__ import annotations

import requests

from common.logger import logger


def send_webhook_summary(
    webhook_url: str,
    title: str,
    summary_text: str,
    channel: str = "feishu",
    timeout: int = 10,
) -> bool:
    """发送测试汇总通知；未配置 webhook_url 时直接跳过并返回 False。"""
    if not webhook_url:
        logger.info("未配置 NOTIFY_WEBHOOK_URL，跳过测试结果通知。")
        return False

    channel_lower = channel.lower()
    if channel_lower == "feishu":
        payload = {
            "msg_type": "text",
            "content": {"text": f"[{title}]\n{summary_text}"},
        }
    elif channel_lower == "dingtalk":
        payload = {
            "msgtype": "markdown",
            "markdown": {"title": title, "text": f"### {title}\n{summary_text}"},
        }
    elif channel_lower == "wecom":
        payload = {
            "msgtype": "markdown",
            "markdown": {"content": f"### {title}\n{summary_text}"},
        }
    else:
        raise ValueError(f"不支持的通知渠道: {channel}")

    try:
        resp = requests.post(webhook_url, json=payload, timeout=timeout)
        resp.raise_for_status()
        logger.info("测试结果通知发送成功（channel=%s）", channel_lower)
        return True
    except requests.RequestException as exc:
        logger.warning("测试结果通知发送失败（忽略不影响测试退出码）: %s", exc)
        return False
