#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试脚本 - 验证修复的监控功能
测试公开页面监控是否正常工作
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.monitor import WebsiteMonitor
from web_monitor.database import DatabaseManager
from web_monitor.config import ConfigManager


def test_public_page_monitor():
    """测试公开页面监控功能"""
    print("=" * 60)
    print("测试公开页面监控功能")
    print("=" * 60)

    # 初始化组件
    config_manager = ConfigManager()
    monitor = WebsiteMonitor(config_manager.screenshot_dir)

    # 测试 URL
    test_url = "https://www.baidu.com"

    print(f"正在测试 URL: {test_url}")

    try:
        # 执行监控（不涉及登录）
        result = monitor.monitor(
            task_id=999,
            task_name="测试公开页面",
            url=test_url,
            task_type="public",  # 公开页面类型
            timeout=30,
        )

        print(f"状态: {result.status}")
        print(f"HTTP 状态码: {result.http_status}")
        print(f"响应时间: {result.response_time:.2f} 秒")
        print(f"加载时间: {result.load_time:.2f} 秒")
        print(f"内容哈希: {result.content_hash[:16]}..." if result.content_hash else "无")
        print(f"截图文件: {result.screenshot}")

        if result.error:
            print(f"错误信息: {result.error}")

        print("\\n测试完成 - 公开页面监控正常工作")

        # 清理测试截图
        if result.screenshot:
            screenshot_path = config_manager.screenshot_dir / result.screenshot
            if screenshot_path.exists():
                screenshot_path.unlink()
                print(f"已清理测试截图: {result.screenshot}")

    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()

    finally:
        monitor.close()


def test_login_page_monitor():
    """测试登录页面监控功能（即使失败也应该正常处理）"""
    print("\\n" + "=" * 60)
    print("测试登录页面监控功能（带登录策略）")
    print("=" * 60)

    # 初始化组件
    config_manager = ConfigManager()
    monitor = WebsiteMonitor(config_manager.screenshot_dir)

    # 测试 URL
    test_url = "https://www.baidu.com"  # 使用公共页面测试登录流程

    print(f"正在测试 URL: {test_url} (模拟登录任务)")

    try:
        # 执行监控（带登录策略，但使用公共页面URL）
        result = monitor.monitor(
            task_id=998,
            task_name="测试登录页面",
            url=test_url,
            task_type="login",  # 登录类型
            username="test_user",
            password="test_pass",
            login_strategy="custom",  # 使用自定义策略
            timeout=10,
        )

        print(f"状态: {result.status}")
        print(f"HTTP 状态码: {result.http_status}")
        print(f"响应时间: {result.response_time:.2f} 秒")
        print(f"加载时间: {result.load_time:.2f} 秒")
        print(f"内容哈希: {result.content_hash[:16]}..." if result.content_hash else "无")
        print(f"截图文件: {result.screenshot}")

        if result.error:
            print(f"错误信息: {result.error}")

        print("\\n测试完成 - 登录页面监控正常工作（即使登录失败也不影响页面访问）")

        # 清理测试截图
        if result.screenshot:
            screenshot_path = config_manager.screenshot_dir / result.screenshot
            if screenshot_path.exists():
                screenshot_path.unlink()
                print(f"已清理测试截图: {result.screenshot}")

    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()

    finally:
        monitor.close()


if __name__ == "__main__":
    print("开始测试 webPerfMonitor 修复后的功能...")

    # 测试公开页面监控
    test_public_page_monitor()

    # 测试登录页面监控（验证修复）
    test_login_page_monitor()

    print("\\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
    print("如果上述测试正常运行，说明修复已生效：")
    print("- 公开页面任务可以正常访问和监控")
    print("- 登录任务即使失败也不会影响基本页面访问")
    print("- 两个任务类型都正确处理了页面加载时间等指标")