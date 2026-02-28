#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
监控服务启动脚本
使用 APScheduler 按照 Cron 表达式定时执行监控任务
"""

import sys
import time
import logging
from datetime import datetime
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from web_monitor.config import ConfigManager
from web_monitor.database import DatabaseManager
from web_monitor.monitor import WebsiteMonitor
from web_monitor.notifier import AlertNotifier


# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Path(__file__).parent / "logs" / "monitor.log", encoding="utf-8")
    ]
)
logger = logging.getLogger(__name__)


class MonitorService:
    """监控服务"""

    def __init__(self):
        """初始化监控服务"""
        # 确保日志目录存在
        log_dir = Path(__file__).parent / "logs"
        log_dir.mkdir(exist_ok=True)

        # 加载配置
        self.config_manager = ConfigManager()
        self.db_manager = DatabaseManager(self.config_manager.db_path)
        self.monitor = WebsiteMonitor(self.config_manager.screenshot_dir)
        self.notifier = AlertNotifier(
            smtp_config=self.config_manager.smtp_config,
            dingtalk_config=self.config_manager.dingtalk_config,
            wechat_config=self.config_manager.wechat_config,
        )
        self.scheduler = BlockingScheduler()

        # 任务调度映射
        self.task_schedules = {}

    def sync_task_to_config(self, task):
        """将数据库任务同步到配置文件"""
        config_task = {
            "name": task.name,
            "url": task.url,
            "type": task.task_type,
            "username": task.username,
            "password": task.password,
            "schedule": task.schedule,
            "enabled": task.enabled,
            "timeout": task.timeout,
            "thresholds": {
                "max_response_time": task.max_response_time,
                "consecutive_failures": task.consecutive_failures,
            }
        }

        # 检查是否已存在
        existing = self.config_manager.get_task(task.name)
        if existing:
            self.config_manager.update_task(task.name, config_task)
        else:
            self.config_manager.add_task(config_task)

    def run_monitor_task(self, task_id: int):
        """执行监控任务"""
        task = self.db_manager.get_task(task_id)
        if not task or not task.enabled:
            return

        logger.info(f"开始执行监控任务：{task.name} (ID: {task.id})")

        try:
            # 获取上一次的监控数据
            last_log = self.db_manager.get_recent_logs(task.id, 1)
            previous_data = {}
            if last_log:
                log = last_log[0]
                previous_data = {
                    "content_hash": log.content_hash,
                    "screenshot_path": self.config_manager.screenshot_dir / log.screenshot if log.screenshot else None,
                }

            # 执行监控
            result = self.monitor.monitor(
                task_id=task.id,
                task_name=task.name,
                url=task.url,
                task_type=task.task_type,
                username=task.username,
                password=task.password,
                timeout=task.timeout,
                login_strategy=task.login_strategy,
                previous_hash=previous_data.get("content_hash"),
                previous_screenshot=previous_data.get("screenshot_path"),
            )

            # 保存日志
            self.db_manager.add_log(result.to_log_dict())

            # 记录结果
            logger.info(f"任务 {task.name} 执行完成 - 状态：{result.status}, "
                       f"响应时间：{result.response_time:.2f}s, "
                       f"加载时间：{result.load_time:.2f}s")

            if result.error:
                logger.warning(f"任务 {task.name} 错误：{result.error}")

            # 检查是否需要告警
            if result.status != "success":
                consecutive_failures = self.db_manager.get_consecutive_failures(task.id)
                if consecutive_failures >= task.consecutive_failures:
                    logger.warning(f"任务 {task.name} 连续失败 {consecutive_failures} 次，发送告警")
                    self.notifier.send_monitor_alert(
                        task_name=task.name,
                        url=task.url,
                        status=result.status,
                        error=result.error,
                        response_time=result.response_time,
                        threshold=task.max_response_time,
                        consecutive_failures=consecutive_failures,
                    )

            # 检查内容变更
            if result.content_changed:
                logger.info(f"任务 {task.name} 检测到内容变更")
                self.notifier.send_content_change_alert(
                    task_name=task.name,
                    url=task.url,
                    diff_ratio=0,
                )

        except Exception as e:
            logger.error(f"任务 {task.name} 执行异常：{e}", exc_info=True)

    def schedule_task(self, task):
        """为任务创建调度"""
        if not task.enabled:
            return

        # 解析 Cron 表达式
        parts = task.schedule.split()
        if len(parts) == 5:
            minute, hour, day, month, day_of_week = parts
        else:
            # 默认每小时执行
            minute, hour, day, month, day_of_week = "0", "*", "*", "*", "*"

        try:
            trigger = CronTrigger(
                minute=minute,
                hour=hour,
                day=day,
                month=month,
                day_of_week=day_of_week,
            )

            # 移除已存在的任务
            job_id = f"task_{task.id}"
            if self.scheduler.get_job(job_id):
                self.scheduler.remove_job(job_id)

            # 添加新任务
            self.scheduler.add_job(
                self.run_monitor_task,
                trigger=trigger,
                args=[task.id],
                id=job_id,
                name=task.name,
                replace_existing=True,
            )

            logger.info(f"已调度任务：{task.name} (Cron: {task.schedule})")

        except Exception as e:
            logger.error(f"调度任务 {task.name} 失败：{e}")

    def load_tasks(self):
        """加载并调度所有任务"""
        tasks = self.db_manager.get_enabled_tasks()

        for task in tasks:
            self.schedule_task(task)

            # 同步到配置文件
            self.sync_task_to_config(task)

        logger.info(f"已加载 {len(tasks)} 个启用状态的任务")

    def run(self):
        """启动监控服务"""
        logger.info("=" * 50)
        logger.info("网站监控服务启动")
        logger.info(f"配置路径：{self.config_manager.config_path}")
        logger.info(f"数据库路径：{self.config_manager.db_path}")
        logger.info(f"截图目录：{self.config_manager.screenshot_dir}")
        logger.info("=" * 50)

        # 加载任务
        self.load_tasks()

        # 启动调度器
        logger.info("调度器启动，按 Ctrl+C 停止")
        try:
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("监控服务已停止")
            self.monitor.close()


def main():
    """主函数"""
    service = MonitorService()
    service.run()


if __name__ == "__main__":
    main()
