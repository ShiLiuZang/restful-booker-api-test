# 基于官方 Jenkins LTS（JDK 21），额外安装 Python 3 运行环境
FROM jenkins/jenkins:lts-jdk21

USER root

# 安装 Python 3、venv 和 pip（Debian 系镜像）
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv python3-pip \
    && rm -rf /var/lib/apt/lists/*

USER jenkins

# 预装常用插件：流水线、Git、JUnit、时间戳、凭据绑定、Allure 报告
RUN jenkins-plugin-cli --plugins \
    workflow-aggregator \
    git \
    junit \
    timestamper \
    credentials-binding \
    allure-jenkins-plugin
