#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库模块
使用 SQLite 存储监控任务和日志
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
    func,
)
from sqlalchemy.orm import declarative_base, sessionmaker

# 导入配置管理器以使用加密功能
from .config import ConfigManager

Base = declarative_base()


class Task(Base):
    """监控任务表"""

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), unique=True, nullable=False)
    url = Column(Text, nullable=False)
    task_type = Column(String(50), nullable=False, default="public")  # public 或 login
    _username = Column("username", String(255), nullable=True)
    _password = Column("password", String(512), nullable=True)  # 加密存储
    login_strategy = Column(String(100), nullable=True)  # 登录策略名称
    schedule = Column(String(100), nullable=False, default="0 * * * *")  # Cron 表达式
    enabled = Column(Boolean, default=True)
    timeout = Column(Integer, default=30)  # 超时时间（秒）
    max_response_time = Column(Float, default=10.0)  # 最大响应时间阈值
    consecutive_failures = Column(Integer, default=3)  # 连续失败告警阈值
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._config_manager = None

    @property
    def username(self):
        """获取用户名"""
        return self._username

    @username.setter
    def username(self, value):
        """设置用户名"""
        self._username = value

    @property
    def password(self):
        """获取解密后的密码"""
        if self._password:
            try:
                # 获取配置管理器实例进行解密
                if not hasattr(self, '_config_manager') or self._config_manager is None:
                    config_path = Path(__file__).parent.parent / "config.yaml"
                    self._config_manager = ConfigManager(str(config_path))
                return self._config_manager.decrypt(self._password)
            except:
                # 如果解密失败，返回原始密码
                return self._password
        return None

    @password.setter
    def password(self, value):
        """设置加密后的密码"""
        if value:
            try:
                # 获取配置管理器实例进行加密
                if not hasattr(self, '_config_manager') or self._config_manager is None:
                    config_path = Path(__file__).parent.parent / "config.yaml"
                    self._config_manager = ConfigManager(str(config_path))
                self._password = self._config_manager.encrypt(value)
            except:
                # 如果加密失败，直接存储原始值
                self._password = value
        else:
            self._password = None

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "type": self.task_type,
            "username": self.username,
            "password": self.password,  # 返回解密后的密码
            "login_strategy": self.login_strategy,
            "schedule": self.schedule,
            "enabled": self.enabled,
            "timeout": self.timeout,
            "max_response_time": self.max_response_time,
            "consecutive_failures": self.consecutive_failures,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class MonitorLog(Base):
    """监控日志表"""

    __tablename__ = "monitor_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, nullable=False)
    task_name = Column(String(255), nullable=False)  # 冗余存储，便于查询
    status = Column(String(20), nullable=False)  # success, failed, timeout
    http_status = Column(Integer, nullable=True)
    response_time = Column(Float, nullable=True)  # 秒
    load_time = Column(Float, nullable=True)  # 完全加载时间
    content_hash = Column(String(64), nullable=True)  # MD5 哈希
    content_changed = Column(Boolean, default=False)  # 内容是否变更
    screenshot = Column(String(512), nullable=True)  # 截图文件名
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.now, index=True)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "task_id": self.task_id,
            "task_name": self.task_name,
            "status": self.status,
            "http_status": self.http_status,
            "response_time": self.response_time,
            "load_time": self.load_time,
            "content_hash": self.content_hash,
            "content_changed": self.content_changed,
            "screenshot": self.screenshot,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class DatabaseManager:
    """数据库管理器"""

    def __init__(self, db_path: Path):
        """
        初始化数据库

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self.engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
            echo=False,
        )
        self.SessionLocal = sessionmaker(bind=self.engine)
        self.init_tables()

    def init_tables(self) -> None:
        """初始化数据库表"""
        Base.metadata.create_all(self.engine)

    def get_session(self):
        """获取数据库会话"""
        return self.SessionLocal()

    # Task 相关操作
    def add_task(self, task_data: Dict[str, Any]) -> Optional[Task]:
        """添加任务"""
        session = self.get_session()
        try:
            # 创建任务对象
            task = Task()

            # 设置任务属性，特别处理密码字段
            for key, value in task_data.items():
                if hasattr(task, key):
                    if key == 'password':
                        # 设置密码时自动加密
                        setattr(task, key, value)
                    else:
                        setattr(task, key, value)

            session.add(task)
            session.commit()
            session.refresh(task)
            return task
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_task(self, task_id: int) -> Optional[Task]:
        """获取任务"""
        session = self.get_session()
        try:
            return session.query(Task).filter(Task.id == task_id).first()
        finally:
            session.close()

    def get_task_by_name(self, name: str) -> Optional[Task]:
        """根据名称获取任务"""
        session = self.get_session()
        try:
            return session.query(Task).filter(Task.name == name).first()
        finally:
            session.close()

    def get_all_tasks(self) -> List[Task]:
        """获取所有任务"""
        session = self.get_session()
        try:
            return session.query(Task).order_by(Task.created_at.desc()).all()
        finally:
            session.close()

    def get_enabled_tasks(self) -> List[Task]:
        """获取所有启用的任务"""
        session = self.get_session()
        try:
            return session.query(Task).filter(Task.enabled == True).all()
        finally:
            session.close()

    def update_task(self, task_id: int, updates: Dict[str, Any]) -> bool:
        """更新任务"""
        session = self.get_session()
        try:
            task = session.query(Task).filter(Task.id == task_id).first()
            if task:
                for key, value in updates.items():
                    if hasattr(task, key):
                        if key == 'password':
                            # 特殊处理密码字段，设置时自动加密
                            setattr(task, key, value)
                        else:
                            setattr(task, key, value)
                session.commit()
                return True
            return False
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def delete_task(self, task_id: int) -> bool:
        """删除任务"""
        session = self.get_session()
        try:
            task = session.query(Task).filter(Task.id == task_id).first()
            if task:
                # 同时删除相关日志
                session.query(MonitorLog).filter(MonitorLog.task_id == task_id).delete()
                session.delete(task)
                session.commit()
                return True
            return False
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    # MonitorLog 相关操作
    def add_log(self, log_data: Dict[str, Any]) -> MonitorLog:
        """添加监控日志"""
        session = self.get_session()
        try:
            log = MonitorLog(**log_data)
            session.add(log)
            session.commit()
            session.refresh(log)
            return log
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_logs(
        self,
        task_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[MonitorLog]:
        """获取监控日志"""
        session = self.get_session()
        try:
            query = session.query(MonitorLog)
            if task_id:
                query = query.filter(MonitorLog.task_id == task_id)
            return query.order_by(MonitorLog.created_at.desc()).limit(limit).offset(offset).all()
        finally:
            session.close()

    def get_recent_logs(self, task_id: int, limit: int = 10) -> List[MonitorLog]:
        """获取最近日志"""
        session = self.get_session()
        try:
            return (
                session.query(MonitorLog)
                .filter(MonitorLog.task_id == task_id)
                .order_by(MonitorLog.created_at.desc())
                .limit(limit)
                .all()
            )
        finally:
            session.close()

    def get_statistics(
        self, task_id: int, hours: int = 24
    ) -> Dict[str, Any]:
        """获取统计信息"""
        session = self.get_session()
        try:
            from datetime import timedelta

            since = datetime.now() - timedelta(hours=hours)

            logs = (
                session.query(MonitorLog)
                .filter(MonitorLog.task_id == task_id)
                .filter(MonitorLog.created_at >= since)
                .all()
            )

            if not logs:
                return {
                    "total": 0,
                    "success": 0,
                    "failed": 0,
                    "success_rate": 0,
                    "avg_response_time": 0,
                    "avg_load_time": 0,
                }

            total = len(logs)
            success = sum(1 for l in logs if l.status == "success")
            failed = total - success
            avg_response = sum(l.response_time or 0 for l in logs) / total
            avg_load = sum(l.load_time or 0 for l in logs) / total

            return {
                "total": total,
                "success": success,
                "failed": failed,
                "success_rate": round(success / total * 100, 2) if total > 0 else 0,
                "avg_response_time": round(avg_response, 3),
                "avg_load_time": round(avg_load, 3),
            }
        finally:
            session.close()

    def get_consecutive_failures(self, task_id: int) -> int:
        """获取连续失败次数"""
        session = self.get_session()
        try:
            logs = (
                session.query(MonitorLog)
                .filter(MonitorLog.task_id == task_id)
                .order_by(MonitorLog.created_at.desc())
                .limit(10)
                .all()
            )

            count = 0
            for log in logs:
                if log.status != "success":
                    count += 1
                else:
                    break
            return count
        finally:
            session.close()

    def get_content_changes(self, task_id: int, limit: int = 20) -> List[MonitorLog]:
        """获取内容变更记录"""
        session = self.get_session()
        try:
            return (
                session.query(MonitorLog)
                .filter(MonitorLog.task_id == task_id)
                .filter(MonitorLog.content_changed == True)
                .order_by(MonitorLog.created_at.desc())
                .limit(limit)
                .all()
            )
        finally:
            session.close()
