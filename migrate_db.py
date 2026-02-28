#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库迁移脚本
添加 login_strategy 字段到 tasks 表
"""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "monitor.db"


def migrate():
    """执行数据库迁移"""
    if not DB_PATH.exists():
        print(f"数据库不存在：{DB_PATH}")
        print("请先运行一次监控服务以创建数据库")
        return

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # 检查字段是否存在
        cursor.execute("PRAGMA table_info(tasks)")
        columns = [row[1] for row in cursor.fetchall()]

        if "login_strategy" not in columns:
            print("添加 login_strategy 字段到 tasks 表...")
            cursor.execute(
                "ALTER TABLE tasks ADD COLUMN login_strategy VARCHAR(100)"
            )
            conn.commit()
            print("迁移完成!")
        else:
            print("login_strategy 字段已存在，无需迁移")

        # 更新现有任务的 login_strategy
        print("更新现有任务的登录策略...")
        cursor.execute(
            "UPDATE tasks SET login_strategy = 'edu_platform' WHERE task_type = 'login' AND login_strategy IS NULL"
        )
        conn.commit()
        print(f"已更新 {cursor.rowcount} 个登录任务")

    except Exception as e:
        print(f"迁移失败：{e}")
        conn.rollback()
    finally:
        conn.close()


if __name__ == "__main__":
    migrate()
