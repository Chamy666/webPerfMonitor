#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
检查当前任务配置和告警阈值
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.config import ConfigManager
from web_monitor.database import DatabaseManager


def check_task_configs():
    """检查任务配置"""
    print("=" * 60)
    print("检查任务配置和告警阈值")
    print("=" * 60)

    config_manager = ConfigManager()
    db_manager = DatabaseManager(config_manager.db_path)

    # 获取所有任务
    tasks = db_manager.get_all_tasks()

    print(f"共找到 {len(tasks)} 个任务:")

    for i, task in enumerate(tasks, 1):
        print(f"\\n任务 {i}: {task.name}")
        print(f"  - URL: {task.url}")
        print(f"  - 类型: {task.task_type}")
        print(f"  - 启用: {task.enabled}")
        print(f"  - 调度: {task.schedule}")
        print(f"  - 超时: {task.timeout}秒")
        print(f"  - 最大响应时间: {task.max_response_time}秒")
        print(f"  - 连续失败阈值: {task.consecutive_failures}次")
        print(f"  - 登录策略: {task.login_strategy or 'None'}")

        # 获取该任务的最近失败次数
        consecutive_failures = db_manager.get_consecutive_failures(task.id)
        print(f"  - 当前连续失败次数: {consecutive_failures}次")

        if consecutive_failures >= task.consecutive_failures:
            print(f"  - [告警] 达到告警阈值 ({task.consecutive_failures}次)，应该发送告警")
        else:
            remaining = task.consecutive_failures - consecutive_failures
            print(f"  - [未告警] 还需 {remaining} 次失败才触发告警")


def check_alert_config():
    """检查告警配置"""
    print("\\n" + "=" * 60)
    print("检查告警配置")
    print("=" * 60)

    config_manager = ConfigManager()
    alert_config = config_manager.config.get("alert", {})

    print(f"SMTP 邮件告警: {'启用' if alert_config.get('smtp', {}).get('enabled') else '禁用'}")
    print(f"钉钉告警: {'启用' if alert_config.get('dingtalk', {}).get('enabled') else '禁用'}")
    print(f"企业微信告警: {'启用' if alert_config.get('wechat', {}).get('enabled') else '禁用'}")


if __name__ == "__main__":
    check_task_configs()
    check_alert_config()

    print("\\n" + "=" * 60)
    print("重要说明:")
    print("=" * 60)
    print("告警触发条件:")
    print("1. 任务状态为 'failed' 或 'timeout'")
    print("2. 连续失败次数 >= 配置的阈值 (默认3次)")
    print("3. 告警功能必须在配置文件中启用")
    print("\\n如果您没有收到告警，可能是因为:")
    print("- 任务失败次数还未达到阈值")
    print("- 任务配置中阈值设置过高")
    print("- 任务尚未达到连续失败的条件")