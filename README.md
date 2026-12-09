# Restful-Booker 接口自动化测试框架（Python + Requests + Pytest + Allure）

基于 `Python + Requests + Pytest + Allure + YAML + JSONSchema` 构建的企业级分层接口自动化测试框架，完整覆盖 **Restful-Booker**（`https://restful-booker.herokuapp.com`）的健康检查、认证模块、7 步端到端业务闭环、鉴权防越权以及查询/边界异常回归。

---

## 分层架构设计

```text
Text-dev/
├── config/                     # 配置层：多环境 URL / 账号 / 超时 / 重试配置
│   ├── config.yaml
│   └── settings.py
├── common/                     # 公共工具层：请求客户端、断言、日志、上下文、YAML、通知
│   ├── request_util.py         #   requests.Session + 重试 + 鉴权头脱敏 + Allure 附件
│   ├── assertion.py            #   统一断言 + JSON Schema 校验 + YAML 规则断言
│   ├── context.py              #   运行时变量池 + {{var}} 渲染 + JSONPath 提取
│   ├── yaml_util.py            #   YAML 读取与 pytest.param 数据驱动加载
│   ├── logger.py               #   控制台 + logs/api_test.log 滚动日志
│   └── notify.py               #   飞书 / 钉钉 / 企业微信 Webhook 汇总通知
├── apis/                       # 业务接口封装层（用例不直接写 URL 与 HTTP 细节）
│   ├── base_api.py
│   ├── auth_api.py             #   GET /ping, POST /auth
│   └── booking_api.py          #   GET/POST/PUT/PATCH/DELETE /booking
├── data/                       # 数据驱动层（YAML 用例数据 + JSON Schema）
│   ├── auth_data.yaml          #   13 条认证正向/异常/边界/SQL 注入用例
│   └── booking_data.yaml       #   查询筛选、403 鉴权矩阵、404/405 边界、Schema
├── testcases/                  # 业务测试层（Pytest + Allure 标注）
│   ├── test_health_and_auth.py #   健康检查 + 13 条认证参数化回归
│   ├── test_booking_e2e.py     #   7 步完整生命周期业务闭环 + 兜底清理
│   ├── test_booking_security.py#   7 条 403 鉴权矩阵 + 有效 BasicAuth 200
│   └── test_booking_crud_and_boundary.py  # 筛选/XML/PUT/PATCH/400/404/405
├── conftest.py                 # 全局 Fixture（--env 切换、session 级 token、自动造数与清理）
├── pytest.ini                  # Pytest 扫描路径与 marker 注册
├── run.py                      # 一键启动脚本（环境/标签/并发/重试/Allure 报告）
└── .github/workflows/
    └── api-test.yml            # GitHub Actions CI（Push/PR/每日定时回归 + 报告归档）
```

---

## 快速开始

### 1. 安装依赖
```powershell
pip install -r requirements.txt
```

### 2. 运行测试
```powershell
# 运行全量自动化回归（自动输出 Allure 原始结果与 JUnit XML）
python run.py

# 只跑核心冒烟测试（健康检查 + 7 步端到端闭环）
python run.py -m smoke

# 只跑鉴权防越权安全专项
python run.py -m security

# 4 进程并发提速运行 + 失败自动重试 1 次
python run.py -n 4 --reruns 1

# 直接使用 pytest 切换环境运行
pytest --env=test -m auth
```

### 3. 查看 Allure 报告（如本机已安装 Allure CLI）
```powershell
allure serve reports/allure-results
```
