#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Web 管理界面启动脚本
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.web_app import create_app


def main():
    """启动 Web 服务"""
    print("=" * 60)
    print("网站监控工具 - Web 管理界面")
    print("=" * 60)

    # 创建应用
    config_path = project_root / "config.yaml"
    app = create_app(str(config_path))

    # 获取配置
    from web_monitor.config import ConfigManager
    config = ConfigManager(str(config_path))

    host = config.web_host
    port = config.web_port

    print(f"工作目录：{project_root}")
    print(f"访问地址：http://{host if host != '0.0.0.0' else 'localhost'}:{port}")
    print("=" * 60)
    print("按 Ctrl+C 停止服务")
    print("=" * 60)

    # 启动服务
    app.run(host=host, port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
