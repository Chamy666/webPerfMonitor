#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试企业微信告警功能
验证消息是否能正常发送到企业微信
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.config import ConfigManager
from web_monitor.notifier import AlertNotifier


def test_wechat_alert():
    """测试企业微信告警功能"""
    print("=" * 60)
    print("测试企业微信告警功能")
    print("=" * 60)

    # 加载配置
    config_manager = ConfigManager()

    # 检查企业微信配置
    wechat_config = config_manager.wechat_config
    if not wechat_config or not wechat_config.get("enabled"):
        print("X 企业微信告警未启用")
        print(f"当前配置: {config_manager.config.get('alert', {}).get('wechat', {})}")
        return

    print("OK 企业微信告警已启用")
    print(f"Webhook URL: {wechat_config.get('webhook', 'N/A')[:50]}...")

    # 创建告警器
    notifier = AlertNotifier(
        smtp_config=config_manager.smtp_config,
        dingtalk_config=config_manager.dingtalk_config,
        wechat_config=wechat_config
    )

    # 测试发送告警
    print("\\n正在发送测试告警...")

    # 模拟任务失败的告警
    test_result = notifier.send_monitor_alert(
        task_name="测试任务",
        url="https://www.example.com",
        status="failed",
        error="这是一个测试错误信息",
        response_time=5.5,
        threshold=3.0,
        consecutive_failures=1
    )

    print(f"告警发送结果: {test_result}")

    if test_result.get("wechat", False):
        print("OK 企业微信告警发送成功")
    else:
        print("X 企业微信告警发送失败")

        # 尝试直接发送一个简单消息来测试
        print("\\n尝试发送简单测试消息...")
        try:
            import requests
            import json

            webhook_url = wechat_config["webhook"]
            test_message = {
                "msgtype": "text",
                "text": {
                    "content": f"网站监控系统测试消息 - {Path(__file__).parent.name}\\n时间: {config_manager.__class__.__module__}"
                }
            }

            response = requests.post(webhook_url, json=test_message, timeout=10)
            result = response.json()

            if result.get("errcode") == 0:
                print("OK 企业微信连接测试成功")
            else:
                print(f"X 企业微信连接测试失败: {result}")

        except Exception as e:
            print(f"X 企业微信连接测试异常: {e}")


def check_config():
    """检查配置文件"""
    print("\\n" + "=" * 60)
    print("检查配置文件")
    print("=" * 60)

    config_manager = ConfigManager()
    alert_config = config_manager.config.get("alert", {})

    print(f"SMTP 启用: {alert_config.get('smtp', {}).get('enabled', False)}")
    print(f"钉钉启用: {alert_config.get('dingtalk', {}).get('enabled', False)}")
    print(f"企业微信启用: {alert_config.get('wechat', {}).get('enabled', False)}")

    wechat_config = alert_config.get('wechat', {})
    if wechat_config.get('enabled'):
        print(f"企业微信 Webhook: {'已配置' if wechat_config.get('webhook') else '未配置'}")


if __name__ == "__main__":
    print("开始测试企业微信告警功能...")

    # 检查配置
    check_config()

    # 测试告警
    test_wechat_alert()

    print("\\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
    print("注意事项:")
    print("1. 确保企业微信机器人的 Webhook URL 是正确的")
    print("2. 确保机器人已被添加到企业微信群聊中")
    print("3. 如果使用了特殊字符，可能需要 URL 编码")
    print("4. 检查是否有 IP 白名单限制")