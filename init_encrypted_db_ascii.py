#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
初始化加密数据库
"""

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.database import DatabaseManager
from web_monitor.config import ConfigManager


def init_encrypted_db():
    """初始化加密数据库"""
    print("=" * 60)
    print("初始化加密数据库")
    print("=" * 60)

    # 初始化配置管理器（会自动创建加密密钥）
    config_manager = ConfigManager()

    # 初始化数据库
    db_manager = DatabaseManager(config_manager.db_path)

    print(f"数据库路径: {config_manager.db_path}")
    print(f"密钥文件: {config_manager.config_path.parent / '.monitor_key'}")

    # 从配置文件同步任务
    config_tasks = config_manager.get_tasks()
    print(f"从配置文件中加载了 {len(config_tasks)} 个任务")

    # 清理并重新添加任务
    db_tasks = db_manager.get_all_tasks()
    for task in db_tasks:
        try:
            db_manager.delete_task(task.id)
        except Exception as e:
            print(f"删除旧任务失败: {e}")

    for task in config_tasks:
        try:
            # 在添加任务时，密码会自动加密
            db_task = {
                "name": task["name"],
                "url": task["url"],
                "task_type": task.get("type", "public"),
                "username": task.get("username"),
                "password": task.get("password"),  # 这里会自动加密
                "login_strategy": task.get("login_strategy"),
                "schedule": task.get("schedule", "0 * * * *"),
                "enabled": task.get("enabled", True),
                "timeout": task.get("timeout", 30),
                "max_response_time": task.get("thresholds", {}).get("max_response_time", 10),
                "consecutive_failures": task.get("thresholds", {}).get("consecutive_failures", 3),
            }

            result = db_manager.add_task(db_task)
            if result:
                print(f"  OK 添加任务: {task['name']}")
            else:
                print(f"  X 添加任务失败: {task['name']}")

        except Exception as e:
            print(f"  X 添加任务失败 {task['name']}: {e}")

    # 验证任务已正确加密
    final_tasks = db_manager.get_all_tasks()
    print(f"\\n最终数据库中有 {len(final_tasks)} 个任务")

    for task in final_tasks:
        print(f"  - 任务: {task.name}")
        print(f"    类型: {task.task_type}")
        print(f"    用户名: {task.username}")
        print(f"    密码状态: {'已加密' if task._password else '无密码'}")
        if task.password:  # 这里会自动解密
            print(f"    解密密码长度: {len(task.password) if task.password else 0} 字符")

    print("\\n" + "=" * 60)
    print("数据库加密初始化完成！")
    print("密码现在已加密存储在数据库中")
    print("=" * 60)


if __name__ == "__main__":
    init_encrypted_db()