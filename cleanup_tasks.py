#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
清理数据库中的冗余任务
删除重复或不需要的任务
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.database import DatabaseManager
from web_monitor.config import ConfigManager


def cleanup_database_tasks():
    """清理数据库中的冗余任务"""
    print("=" * 60)
    print("清理数据库中的冗余任务")
    print("=" * 60)

    # 初始化组件
    config_manager = ConfigManager()
    db_manager = DatabaseManager(config_manager.db_path)

    # 获取所有任务
    tasks = db_manager.get_all_tasks()

    print(f"当前数据库中共有 {len(tasks)} 个任务:")
    for i, task in enumerate(tasks, 1):
        print(f"  {i}. {task.name} - {task.url} - {'启用' if task.enabled else '禁用'}")

    # 识别重复或不需要的任务
    tasks_to_remove = []

    # 查找名为"官网首页"的任务
    for task in tasks:
        if task.name == "官网首页":
            tasks_to_remove.append(task)
            print(f"\\n找到冗余任务: {task.name}")
            print(f"  URL: {task.url}")
            print(f"  将被删除...")

    # 删除指定任务
    removed_count = 0
    for task in tasks_to_remove:
        try:
            if db_manager.delete_task(task.id):
                print(f"  ✓ 已删除任务: {task.name} (ID: {task.id})")
                removed_count += 1
            else:
                print(f"  ✗ 删除失败: {task.name}")
        except Exception as e:
            print(f"  ✗ 删除失败 {task.name}: {e}")

    print(f"\\n共删除了 {removed_count} 个冗余任务")

    # 重新获取并显示剩余任务
    remaining_tasks = db_manager.get_all_tasks()
    print(f"\\n清理后剩余 {len(remaining_tasks)} 个任务:")
    for i, task in enumerate(remaining_tasks, 1):
        print(f"  {i}. {task.name} - {task.url} - {'启用' if task.enabled else '禁用'}")

    print("\\n" + "=" * 60)
    print("清理完成！")
    print("下次重启服务时，将使用配置文件中的任务配置同步到数据库")
    print("=" * 60)


if __name__ == "__main__":
    cleanup_database_tasks()