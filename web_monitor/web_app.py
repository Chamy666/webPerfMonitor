#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Web 管理界面
基于 Flask 的监控管理应用
"""

import os
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import (
    Flask,
    jsonify,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_from_directory,
)

from .config import ConfigManager
from .database import DatabaseManager
from .monitor import WebsiteMonitor
from .notifier import AlertNotifier
from .login_strategy import list_strategies


def create_app(config_path: Optional[str] = None) -> Flask:
    """创建 Flask 应用"""

    app = Flask(
        __name__,
        template_folder=str(Path(__file__).parent.parent / "templates"),
        static_folder=str(Path(__file__).parent.parent / "static"),
    )
    app.secret_key = os.urandom(24)

    # 初始化配置管理器
    config_manager = ConfigManager(config_path)

    # 初始化数据库
    db_manager = DatabaseManager(config_manager.db_path)

    # 初始化监控器
    monitor = WebsiteMonitor(config_manager.screenshot_dir)

    # 初始化通知器
    notifier = AlertNotifier(
        smtp_config=config_manager.smtp_config,
        dingtalk_config=config_manager.dingtalk_config,
        wechat_config=config_manager.wechat_config,
    )

    # 同步配置中的任务到数据库
    def sync_tasks():
        """将配置文件中的任务同步到数据库"""
        config_tasks = config_manager.get_tasks()
        db_tasks = {t.name: t for t in db_manager.get_all_tasks()}

        for task in config_tasks:
            if task["name"] not in db_tasks:
                # 添加新任务
                db_manager.add_task({
                    "name": task["name"],
                    "url": task["url"],
                    "task_type": task.get("type", "public"),
                    "username": task.get("username"),
                    "password": task.get("password"),
                    "schedule": task.get("schedule", "0 * * * *"),
                    "enabled": task.get("enabled", True),
                    "timeout": task.get("timeout", 30),
                    "max_response_time": task.get("thresholds", {}).get("max_response_time", 10),
                    "consecutive_failures": task.get("thresholds", {}).get("consecutive_failures", 3),
                })

    sync_tasks()

    @app.route("/")
    def index():
        """首页 - 任务列表"""
        tasks = db_manager.get_all_tasks()
        return render_template("index.html", tasks=tasks)

    @app.route("/task/add", methods=["GET", "POST"])
    def add_task():
        """添加任务"""
        if request.method == "POST":
            data = request.form

            # 检查任务名是否已存在
            if db_manager.get_task_by_name(data["name"]):
                flash("任务名已存在", "error")
                return redirect(url_for("add_task"))

            db_manager.add_task({
                "name": data["name"],
                "url": data["url"],
                "task_type": data.get("type", "public"),
                "username": data.get("username"),
                "password": data.get("password"),
                "login_strategy": data.get("login_strategy"),
                "schedule": data.get("schedule", "0 * * * *"),
                "enabled": "enabled" in data,
                "timeout": int(data.get("timeout", 30)),
                "max_response_time": float(data.get("max_response_time", 10)),
                "consecutive_failures": int(data.get("consecutive_failures", 3)),
            })

            flash("任务添加成功", "success")
            return redirect(url_for("index"))

        return render_template("task_form.html", task=None, login_strategies=list_strategies())

    @app.route("/task/<int:task_id>/edit", methods=["GET", "POST"])
    def edit_task(task_id: int):
        """编辑任务"""
        task = db_manager.get_task(task_id)
        if not task:
            flash("任务不存在", "error")
            return redirect(url_for("index"))

        if request.method == "POST":
            data = request.form

            db_manager.update_task(task_id, {
                "name": data["name"],
                "url": data["url"],
                "task_type": data.get("type", "public"),
                "username": data.get("username"),
                "password": data.get("password"),
                "login_strategy": data.get("login_strategy"),
                "schedule": data.get("schedule", "0 * * * *"),
                "enabled": "enabled" in data,
                "timeout": int(data.get("timeout", 30)),
                "max_response_time": float(data.get("max_response_time", 10)),
                "consecutive_failures": int(data.get("consecutive_failures", 3)),
            })

            flash("任务更新成功", "success")
            return redirect(url_for("index"))

        return render_template("task_form.html", task=task, login_strategies=list_strategies())

    @app.route("/task/<int:task_id>/delete", methods=["POST"])
    def delete_task(task_id: int):
        """删除任务"""
        task = db_manager.get_task(task_id)
        if task:
            db_manager.delete_task(task_id)
            flash(f"任务 '{task.name}' 已删除", "success")
        else:
            flash("任务不存在", "error")

        return redirect(url_for("index"))

    @app.route("/task/<int:task_id>/toggle", methods=["POST"])
    def toggle_task(task_id: int):
        """切换任务启用状态"""
        task = db_manager.get_task(task_id)
        if task:
            db_manager.update_task(task_id, {"enabled": not task.enabled})
            status = "启用" if not task.enabled else "禁用"
            flash(f"任务已{status}", "success")
        else:
            flash("任务不存在", "error")

        return redirect(url_for("index"))

    @app.route("/task/<int:task_id>/run", methods=["POST"])
    def run_task(task_id: int):
        """手动执行任务"""
        task = db_manager.get_task(task_id)
        if not task:
            return jsonify({"success": False, "error": "任务不存在"}), 404

        try:
            # 获取上一次的监控数据
            last_log = db_manager.get_recent_logs(task_id, 1)
            previous_data = {}
            if last_log:
                log = last_log[0]
                previous_data = {
                    "content_hash": log.content_hash,
                    "screenshot_path": config_manager.screenshot_dir / log.screenshot if log.screenshot else None,
                }

            # 执行监控
            result = monitor.monitor(
                task_id=task.id,
                task_name=task.name,
                url=task.url,
                task_type=task.task_type,
                username=task.username,
                password=task.password,
                timeout=task.timeout,
                previous_hash=previous_data.get("content_hash"),
                previous_screenshot=previous_data.get("screenshot_path"),
            )

            # 保存日志
            db_manager.add_log(result.to_log_dict())

            # 检查是否需要告警
            if result.status != "success":
                consecutive_failures = db_manager.get_consecutive_failures(task_id)
                if consecutive_failures >= task.consecutive_failures:
                    notifier.send_monitor_alert(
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
                notifier.send_content_change_alert(
                    task_name=task.name,
                    url=task.url,
                    diff_ratio=0,  # 这里可以传递实际的差异比例
                )

            return jsonify({
                "success": True,
                "result": result.to_dict(),
            })

        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route("/task/<int:task_id>")
    def task_detail(task_id: int):
        """任务详情"""
        task = db_manager.get_task(task_id)
        if not task:
            flash("任务不存在", "error")
            return redirect(url_for("index"))

        # 获取统计信息
        stats_24h = db_manager.get_statistics(task_id, 24)
        stats_7d = db_manager.get_statistics(task_id, 168)

        # 获取最近日志
        recent_logs = db_manager.get_recent_logs(task_id, 10)

        # 获取内容变更记录
        content_changes = db_manager.get_content_changes(task_id, 10)

        # 获取连续失败次数
        consecutive_failures = db_manager.get_consecutive_failures(task_id)

        return render_template(
            "task_detail.html",
            task=task,
            stats_24h=stats_24h,
            stats_7d=stats_7d,
            recent_logs=recent_logs,
            content_changes=content_changes,
            consecutive_failures=consecutive_failures,
        )

    @app.route("/task/<int:task_id>/history")
    def task_history(task_id: int):
        """任务历史"""
        task = db_manager.get_task(task_id)
        if not task:
            flash("任务不存在", "error")
            return redirect(url_for("index"))

        page = request.args.get("page", 1, type=int)
        per_page = 50
        offset = (page - 1) * per_page

        logs = db_manager.get_logs(task_id, limit=per_page, offset=offset)
        total = db_manager.get_session().query(
            db_manager.get_session().bind.execute(
                f"SELECT COUNT(*) FROM monitor_logs WHERE task_id = {task_id}"
            )
        ).scalar()

        return render_template(
            "history.html",
            task=task,
            logs=logs,
            page=page,
            total=total,
            per_page=per_page,
        )

    @app.route("/api/task/<int:task_id>/stats")
    def task_stats(task_id: int):
        """获取任务统计 API"""
        hours = request.args.get("hours", 24, type=int)
        stats = db_manager.get_statistics(task_id, hours)

        # 获取用于图表的数据
        logs = db_manager.get_logs(task_id, limit=100)
        logs.reverse()  # 按时间正序排列

        chart_data = {
            "labels": [],
            "response_times": [],
            "load_times": [],
            "statuses": [],
        }

        for log in logs[-50:]:  # 最新 50 条
            chart_data["labels"].append(log.created_at.strftime("%m-%d %H:%M"))
            chart_data["response_times"].append(log.response_time or 0)
            chart_data["load_times"].append(log.load_time or 0)
            chart_data["statuses"].append(1 if log.status == "success" else 0)

        stats["chart_data"] = chart_data
        return jsonify(stats)

    @app.route("/api/tasks")
    def api_tasks():
        """获取所有任务 API"""
        tasks = db_manager.get_all_tasks()
        return jsonify([
            {
                **task.to_dict(),
                "consecutive_failures": db_manager.get_consecutive_failures(task.id),
                "stats": db_manager.get_statistics(task.id, 24),
            }
            for task in tasks
        ])

    @app.route("/favicon.ico")
    def favicon():
        """返回空图标，避免 404"""
        return '', 204

    @app.route("/screenshot/<filename>")
    def serve_screenshot(filename: str):
        """提供截图文件"""
        return send_from_directory(config_manager.screenshot_dir, filename)

    @app.route("/settings", methods=["GET", "POST"])
    def settings():
        """设置页面"""
        if request.method == "POST":
            # 更新配置
            config = config_manager.config

            # SMTP 配置
            config.setdefault("alert", {}).setdefault("smtp", {})
            config["alert"]["smtp"]["enabled"] = "smtp_enabled" in request.form
            config["alert"]["smtp"]["server"] = request.form.get("smtp_server", "")
            config["alert"]["smtp"]["port"] = int(request.form.get("smtp_port", 587))
            config["alert"]["smtp"]["username"] = request.form.get("smtp_username", "")
            if request.form.get("smtp_password"):
                config["alert"]["smtp"]["password"] = config_manager.encrypt(
                    request.form.get("smtp_password")
                )
            config["alert"]["smtp"]["from_addr"] = request.form.get("smtp_from", "")
            config["alert"]["smtp"]["to_addrs"] = [
                addr.strip() for addr in request.form.get("smtp_to", "").split(",")
            ]

            # 钉钉配置
            config.setdefault("alert", {}).setdefault("dingtalk", {})
            config["alert"]["dingtalk"]["enabled"] = "dingtalk_enabled" in request.form
            config["alert"]["dingtalk"]["webhook"] = request.form.get("dingtalk_webhook", "")
            config["alert"]["dingtalk"]["secret"] = request.form.get("dingtalk_secret", "")

            # 企业微信配置
            config.setdefault("alert", {}).setdefault("wechat", {})
            config["alert"]["wechat"]["enabled"] = "wechat_enabled" in request.form
            config["alert"]["wechat"]["webhook"] = request.form.get("wechat_webhook", "")

            config_manager.save()
            flash("设置已保存", "success")

            # 重新初始化通知器
            notifier.smtp_config = config_manager.smtp_config
            notifier.dingtalk_config = config_manager.dingtalk_config
            notifier.wechat_config = config_manager.wechat_config

        return render_template("settings.html", config=config_manager.config)

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", error="页面不存在"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("error.html", error="服务器内部错误"), 500

    return app
