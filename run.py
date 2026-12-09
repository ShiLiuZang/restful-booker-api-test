# -*- coding: utf-8 -*-
"""一键执行入口脚本：支持环境切换、标签过滤、并发执行、失败重试、Allure 报告生成与群通知。"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from common.logger import logger
from common.notify import send_webhook_summary
from config.settings import REPORT_DIR, load_settings


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Restful-Booker Python 接口自动化测试运行器")
    parser.add_argument("--env", default="test", help="测试环境（dev / test / staging），默认 test")
    parser.add_argument("-m", "--mark", default="", help="按 Pytest marker 筛选，例如 smoke / auth / security / e2e")
    parser.add_argument("-k", "--keyword", default="", help="按用例名关键字筛选")
    parser.add_argument("-n", "--workers", default="", help="并发进程数（pytest-xdist），例如 4 或 auto")
    parser.add_argument("--reruns", type=int, default=1, help="失败自动重试次数，默认 1（0 表示不重试）")
    parser.add_argument("--reruns-delay", type=float, default=1.0, help="重试间隔秒数，默认 1.0")
    parser.add_argument("--no-allure-html", action="store_true", help="跳过 allure generate HTML 报告生成")
    return parser.parse_args()


def generate_allure_html(results_dir: Path, html_dir: Path) -> bool:
    allure_bin = shutil.which("allure") or shutil.which("allure.bat") or shutil.which("allure.cmd")
    if not allure_bin:
        logger.info("本机未检测到 allure 命令行工具，已保留原始结果目录: %s", results_dir)
        return False

    cmd = [allure_bin, "generate", str(results_dir), "-o", str(html_dir), "--clean"]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode == 0:
        logger.info("Allure HTML 报告已生成: %s", html_dir / "index.html")
        return True
    logger.warning("Allure HTML 生成失败: %s", proc.stderr.strip())
    return False


def main() -> int:
    args = parse_args()
    cfg = load_settings(args.env)

    results_dir = REPORT_DIR / "allure-results"
    html_dir = REPORT_DIR / "allure-html"
    junit_xml = REPORT_DIR / "junit.xml"
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    pytest_args: list[str] = [
        f"--env={cfg.env}",
        f"--alluredir={results_dir}",
        "--clean-alluredir",
        f"--junitxml={junit_xml}",
    ]
    if args.mark:
        pytest_args.extend(["-m", args.mark])
    if args.keyword:
        pytest_args.extend(["-k", args.keyword])
    if args.workers:
        pytest_args.extend(["-n", str(args.workers)])
    if args.reruns > 0:
        pytest_args.extend(["--reruns", str(args.reruns), "--reruns-delay", str(args.reruns_delay)])

    logger.info("启动 Pytest: %s", " ".join(pytest_args))
    exit_code = int(pytest.main(pytest_args))

    if not args.no_allure_html:
        generate_allure_html(results_dir, html_dir)

    status_text = "全部通过 (PASS)" if exit_code == 0 else f"存在失败 (exit_code={exit_code})"
    send_webhook_summary(
        webhook_url=cfg.notify_webhook_url,
        title=f"Restful-Booker 接口自动化回归 - {cfg.env}",
        summary_text=f"执行结果：{status_text}\n目标地址：{cfg.base_url}\n筛选条件：{args.mark or '全量'}",
        channel=cfg.notify_channel,
    )
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
