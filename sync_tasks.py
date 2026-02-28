#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
同步数据库任务与配置文件
使数据库中的任务与配置文件保持一致
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.database import DatabaseManager
from web_monitor.config import ConfigManager


def sync_tasks_to_db():
    """同步配置文件中的任务到数据库"""
    print("=" * 60)
    print("同步配置文件中的任务到数据库")
    print("=" * 60)

    # 初始化组件
    config_manager = ConfigManager()
    db_manager = DatabaseManager(config_manager.db_path)

    # 获取配置文件中的任务
    config_tasks = config_manager.get_tasks()
    print(f"配置文件中定义了 {len(config_tasks)} 个任务:")
    for i, task in enumerate(config_tasks, 1):
        print(f"  {i}. {task['name']} - {task['url']} - {'启用' if task.get('enabled', True) else '禁用'}")

    # 获取数据库中的任务
    db_tasks = db_manager.get_all_tasks()
    print(f"\\n数据库中存在 {len(db_tasks)} 个任务:")
    for i, task in enumerate(db_tasks, 1):
        print(f"  {i}. {task.name} - {task.url} - {'启用' if task.enabled else '禁用'}")

    # 清理数据库中的所有任务（除了我们想要保留的）
    print("\\n正在清理数据库中的任务...")
    for task in db_tasks:
        # 保留那些在配置文件中存在的任务
        task_exists_in_config = any(t['name'] == task.name for t in config_tasks)
        if not task_exists_in_config:
            print(f"  删除不在配置中的任务: {task.name}")
            try:
                db_manager.delete_task(task.id)
            except Exception as e:
                print(f"    删除失败: {e}")

    # 重新同步配置文件中的任务到数据库
    print("\\n重新同步配置文件中的任务到数据库...")

    # 先删除数据库中所有任务
    all_db_tasks = db_manager.get_all_tasks()
    for task in all_db_tasks:
        try:
            db_manager.delete_task(task.id)
        except Exception as e:
            print(f"删除任务失败 {task.name}: {e}")

    # 重新添加配置文件中的任务
    for task in config_tasks:
        try:
            db_task = {
                "name": task["name"],
                "url": task["url"],
                "task_type": task.get("type", "public"),
                "username": task.get("username"),
                "password": task.get("password"),
                "login_strategy": task.get("login_strategy"),
                "schedule": task.get("schedule", "0 * * * *"),
                "enabled": task.get("enabled", True),
                "timeout": task.get("timeout", 30),
                "max_response_time": task.get("thresholds", {}).get("max_response_time", 10),
                "consecutive_failures": task.get("thresholds", {}).get("consecutive_failures", 3),
            }

            result = db_manager.add_task(db_task)
            if result:
                print(f"  ✓ 添加任务: {task['name']}")
            else:
                print(f"  ✗ 添加任务失败: {task['name']}")

        except Exception as e:
            print(f"  ✗ 添加任务失败 {task['name']}: {e}")

    # 验证同步结果
    final_tasks = db_manager.get_all_tasks()
    print(f"\\n同步完成后，数据库中最终有 {len(final_tasks)} 个任务:")
    for i, task in enumerate(final_tasks, 1):
        print(f"  {i}. {task.name} - {task.url} - {'启用' if task.enabled else '禁用'}")

    print("\\n" + "=" * 60)
    print("同步完成！")
    print("数据库现在与配置文件完全一致")
    print("=" * 60)


if __name__ == "__main__":
    sync_tasks_to_db()