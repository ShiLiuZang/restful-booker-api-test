# 基于官方 Jenkins LTS（JDK 21），使用国内镜像加速并安装 Python 3 运行环境
FROM docker.1ms.run/jenkins/jenkins:lts-jdk21

USER root

# 切换 Debian 软件源为清华镜像，加快 apt 安装速度
RUN sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g; s|security.debian.org|mirrors.tuna.tsinghua.edu.cn|g' \
        /etc/apt/sources.list /etc/apt/sources.list.d/* 2>/dev/null || true \
    && apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-venv python3-pip libatomic1 \
    && rm -rf /var/lib/apt/lists/*

USER jenkins
