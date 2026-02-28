#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
多任务并发测试脚本
验证修复后的监控器可以同时处理登录和公开页面任务
"""

import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.monitor import WebsiteMonitor
from web_monitor.config import ConfigManager


def test_task(task_id, task_name, url, task_type, username=None, password=None, timeout=10):
    """测试单个任务"""
    print(f"[{task_name}] 开始执行...")

    config_manager = ConfigManager()
    monitor = WebsiteMonitor(config_manager.screenshot_dir)

    try:
        result = monitor.monitor(
            task_id=task_id,
            task_name=task_name,
            url=url,
            task_type=task_type,
            username=username,
            password=password,
            timeout=timeout,
        )

        print(f"[{task_name}] 完成 - 状态: {result.status}, 响应时间: {result.response_time:.2f}s, 加载时间: {result.load_time:.2f}s")

        if result.error:
            print(f"[{task_name}] 错误: {result.error}")

        return result

    except Exception as e:
        print(f"[{task_name}] 异常: {str(e)}")
        return None
    finally:
        monitor.close()  # 确保浏览器关闭


def run_concurrent_test():
    """运行并发测试"""
    print("=" * 70)
    print("多任务并发执行测试")
    print("=" * 70)

    tasks = [
        (1, "百度首页", "https://www.baidu.com", "public", None, None, 15),
        (2, "必应搜索", "https://www.bing.com", "public", None, None, 15),
        (3, "登录模拟", "https://httpbin.org/get", "login", "test_user", "test_pass", 15),  # 使用公共页面测试登录流程
    ]

    start_time = time.time()

    # 使用线程池同时执行多个任务
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = []

        for task_params in tasks:
            future = executor.submit(test_task, *task_params)
            futures.append(future)

        # 等待所有任务完成
        for future in futures:
            future.result()

    total_time = time.time() - start_time
    print(f"\n所有任务完成，总耗时: {total_time:.2f}秒")


def run_sequential_test():
    """运行顺序测试，对比时间"""
    print("\n" + "=" * 70)
    print("顺序执行测试（对比用）")
    print("=" * 70)

    tasks = [
        (1, "百度首页", "https://www.baidu.com", "public", None, None, 15),
        (2, "必应搜索", "https://www.bing.com", "public", None, None, 15),
        (3, "登录模拟", "https://httpbin.org/get", "login", "test_user", "test_pass", 15),
    ]

    start_time = time.time()

    for task_params in tasks:
        test_task(*task_params)

    total_time = time.time() - start_time
    print(f"\n所有任务完成，总耗时: {total_time:.2f}秒")


if __name__ == "__main__":
    print("开始测试 webPerfMonitor 多任务并发执行能力...")

    # 运行并发测试
    run_concurrent_test()

    # 运行顺序测试（用于时间对比）
    run_sequential_test()

    print("\n" + "=" * 70)
    print("测试完成！")
    print("并发执行的优势：")
    print("- 每个任务都有独立的浏览器实例")
    print("- 任务之间互不影响")
    print("- 可以同时执行多个监控任务")
    print("- 错误的任务不会影响其他任务")
    print("=" * 70)