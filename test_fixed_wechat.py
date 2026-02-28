#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试修复后的企业微信告警功能
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.config import ConfigManager
from web_monitor.notifier import AlertNotifier


def test_fixed_wechat_alert():
    """测试修复后的企业微信告警功能"""
    print("=" * 60)
    print("测试修复后的企业微信告警功能")
    print("=" * 60)

    # 加载配置
    config_manager = ConfigManager()

    # 检查企业微信配置
    wechat_config = config_manager.wechat_config
    if not wechat_config or not wechat_config.get("enabled"):
        print("X 企业微信告警未启用")
        return

    print("OK 企业微信告警已启用")

    # 创建告警器
    notifier = AlertNotifier(
        smtp_config=config_manager.smtp_config,
        dingtalk_config=config_manager.dingtalk_config,
        wechat_config=wechat_config
    )

    # 测试发送任务失败告警
    print("\\n正在发送任务失败告警测试...")

    test_result = notifier.send_monitor_alert(
        task_name="教育平台登录",
        url="https://xlyyplus-dev.eduer.co/dev/xlyy/#/login",
        status="failed",
        error="登录失败：用户名或密码错误",
        response_time=2.5,
        threshold=5.0,
        consecutive_failures=3
    )

    print(f"告警发送结果: {test_result}")

    if test_result.get("wechat", False):
        print("OK 企业微信告警发送成功")
    else:
        print("X 企业微信告警发送失败")

    # 测试发送内容变更告警
    print("\\n正在发送内容变更告警测试...")

    change_result = notifier.send_content_change_alert(
        task_name="官网首页",
        url="https://www.example.com",
        diff_ratio=15.5
    )

    print(f"内容变更告警发送结果: {change_result}")

    if change_result.get("wechat", False):
        print("OK 企业微信内容变更告警发送成功")
    else:
        print("X 企业微信内容变更告警发送失败")


def test_direct_wechat_message():
    """直接测试企业微信消息发送"""
    print("\\n" + "=" * 60)
    print("直接测试企业微信消息发送")
    print("=" * 60)

    config_manager = ConfigManager()
    wechat_config = config_manager.wechat_config

    if not wechat_config or not wechat_config.get("enabled"):
        print("X 企业微信未启用")
        return

    try:
        import requests

        webhook_url = wechat_config["webhook"]

        # 发送简单的文本消息
        test_message = {
            "msgtype": "text",
            "text": {
                "content": f"网站监控系统连接测试\\n时间: {Path(__file__).parent.name}\\n测试时间: {config_manager.__class__.__module__}"
            }
        }

        print(f"正在向 Webhook 发送测试消息: {webhook_url[:50]}...")

        response = requests.post(webhook_url, json=test_message, timeout=10)
        result = response.json()

        print(f"HTTP 状态码: {response.status_code}")
        print(f"响应内容: {result}")

        if result.get("errcode") == 0:
            print("OK 企业微信连接测试成功")
        else:
            print(f"X 企业微信连接测试失败 - 错误码: {result.get('errcode')}, 信息: {result.get('errmsg')}")

    except Exception as e:
        print(f"X 企业微信连接测试异常: {e}")


if __name__ == "__main__":
    print("开始测试修复后的企业微信告警功能...")

    # 直接测试企业微信连接
    test_direct_wechat_message()

    # 测试告警功能
    test_fixed_wechat_alert()

    print("\\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)
    print("如果企业微信告警仍然无法正常工作，请检查：")
    print("1. 机器人是否已添加到企业微信群聊中")
    print("2. Webhook URL 是否正确")
    print("3. 企业微信机器人的安全设置")
    print("4. 网络连接是否正常")