// Restful-Booker 接口自动化测试 - Jenkins 声明式流水线
// 同时兼容 Linux 节点（含 Docker 版 Jenkins）和 Windows 节点。

pipeline {
    agent any

    // 「Build with Parameters」页面上的可选参数
    parameters {
        choice(name: 'TEST_ENV', choices: ['test', 'dev', 'staging'], description: '测试环境')
        string(name: 'MARK', defaultValue: '', description: 'Pytest marker 过滤，留空 = 全量（如 smoke / auth / security / e2e）')
        string(name: 'WORKERS', defaultValue: '', description: '并发进程数（pytest-xdist），留空 = 串行（如 4 / auto）')
        booleanParam(name: 'PUBLISH_ALLURE', defaultValue: true, description: '发布 Allure 报告（需要安装 Allure Jenkins 插件）')
    }

    // 每天北京时间 08:00 左右定时全量回归（H 表示由 Jenkins 打散具体分钟，避免整点扎堆）
    triggers {
        cron('''TZ=Asia/Shanghai
H 8 * * *''')
    }

    options {
        buildDiscarder(logRotator(numToKeepStr: '20'))  // 只保留最近 20 次构建
        timeout(time: 30, unit: 'MINUTES')               // 超过 30 分钟自动终止
        disableConcurrentBuilds()                        // 同一个 Job 不并发跑，避免互相清空报告目录
        timestamps()                                     // 控制台日志加时间戳（Timestamper 插件）
    }

    environment {
        // 让 Python 统一输出 UTF-8，避免控制台中文乱码
        PYTHONUTF8 = '1'
        PYTHONIOENCODING = 'utf-8'
    }

    stages {
        stage('准备 Python 环境') {
            steps {
                script {
                    // 可在「系统管理 → 系统配置 → 全局属性 → 环境变量」里设置 PYTHON_BIN 指定解释器路径
                    def py = env.PYTHON_BIN ?: (isUnix() ? 'python3' : 'python')
                    runCmd("${py} --version")
                    runCmd("${py} -m venv .venv")
                    runCmd("${venvPython()} -m pip install --upgrade pip -q")
                    runCmd("${venvPython()} -m pip install -r requirements.txt -q")
                }
            }
        }

        stage('执行接口测试') {
            steps {
                script {
                    def cmd = "${venvPython()} run.py --env ${params.TEST_ENV} --reruns 1 --no-allure-html"
                    if (params.MARK?.trim()) {
                        cmd += " -m \"${params.MARK.trim()}\""
                    }
                    if (params.WORKERS?.trim()) {
                        cmd += " -n ${params.WORKERS.trim()}"
                    }

                    // 如需群通知：在「凭据」中添加 Secret text，ID 为 notify-webhook-url，
                    // 然后把下面这行改为：
                    // withCredentials([string(credentialsId: 'notify-webhook-url', variable: 'NOTIFY_WEBHOOK_URL')]) { code = runCmd(cmd, true) }
                    def code = runCmd(cmd, true)

                    // Pytest 退出码：0 全部通过；1 有用例失败；5 没有匹配到用例；其他为执行异常
                    if (code == 0) {
                        echo '全部用例通过'
                    } else if (code == 1) {
                        unstable('存在失败用例，构建标记为 UNSTABLE（黄色）')
                    } else if (code == 5) {
                        unstable("没有匹配到任何用例，请检查 MARK 参数：${params.MARK}")
                    } else {
                        error("Pytest 执行异常，exit code = ${code}")
                    }
                }
            }
        }
    }

    post {
        always {
            // 用例结果趋势图、失败用例列表
            junit testResults: 'reports/junit.xml', allowEmptyResults: true
            // 原始报告和日志，可在构建页面下载
            archiveArtifacts artifacts: 'reports/**, logs/**', allowEmptyArchive: true
            script {
                if (params.PUBLISH_ALLURE) {
                    allure results: [[path: 'reports/allure-results']]
                }
            }
        }
    }
}

// 虚拟环境中的 Python 路径（Linux 与 Windows 不同）
def venvPython() {
    return isUnix() ? '.venv/bin/python' : '.venv\\Scripts\\python.exe'
}

// 根据节点系统选择 sh 或 bat 执行命令
def runCmd(String cmd, boolean returnStatus = false) {
    if (isUnix()) {
        return sh(script: cmd, returnStatus: returnStatus)
    }
    return bat(script: cmd, returnStatus: returnStatus)
}
