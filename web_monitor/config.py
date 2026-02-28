#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
配置管理模块
负责加载和管理 YAML 配置文件
"""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml
from cryptography.fernet import Fernet


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径，默认为项目根目录的 config.yaml
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config.yaml"
        self.config_path = Path(config_path)
        self.config: Dict[str, Any] = {}
        self._cipher: Optional[Fernet] = None
        self.load()

    def load(self) -> None:
        """加载配置文件"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"配置文件不存在：{self.config_path}")

        with open(self.config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f) or {}

    def save(self) -> None:
        """保存配置文件"""
        with open(self.config_path, "w", encoding="utf-8") as f:
            yaml.dump(self.config, f, allow_unicode=True, default_flow_style=False)

    def _get_cipher(self) -> Fernet:
        """获取加密解密器"""
        if self._cipher is None:
            # 生成或加载密钥
            key_path = self.config_path.parent / ".monitor_key"
            if key_path.exists():
                with open(key_path, "rb") as f:
                    key = f.read()
            else:
                key = Fernet.generate_key()
                with open(key_path, "wb") as f:
                    f.write(key)
                # 设置文件权限（仅当前用户可读写）
                os.chmod(key_path, 0o600)
            self._cipher = Fernet(key)
        return self._cipher

    def encrypt(self, text: str) -> str:
        """加密文本"""
        return self._get_cipher().encrypt(text.encode()).decode()

    def decrypt(self, text: str) -> str:
        """解密文本"""
        return self._get_cipher().decrypt(text.encode()).decode()

    @property
    def screenshot_dir(self) -> Path:
        """获取截图目录"""
        screenshot_dir = self.config.get("global", {}).get("screenshot_dir", "data/screenshots")
        path = Path(screenshot_dir)
        if not path.is_absolute():
            path = self.config_path.parent / path
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def db_path(self) -> Path:
        """获取数据库路径"""
        db_path = self.config.get("global", {}).get("db_path", "data/monitor.db")
        path = Path(db_path)
        if not path.is_absolute():
            path = self.config_path.parent / path
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def web_port(self) -> int:
        """获取 Web 服务端口"""
        return self.config.get("global", {}).get("web_port", 5000)

    @property
    def web_host(self) -> str:
        """获取 Web 服务主机"""
        return self.config.get("global", {}).get("web_host", "0.0.0.0")

    @property
    def alert_config(self) -> Dict[str, Any]:
        """获取告警配置"""
        return self.config.get("alert", {})

    def get_tasks(self) -> List[Dict[str, Any]]:
        """获取所有监控任务"""
        return self.config.get("tasks", [])

    def get_task(self, name: str) -> Optional[Dict[str, Any]]:
        """根据名称获取任务"""
        for task in self.get_tasks():
            if task.get("name") == name:
                return task
        return None

    def add_task(self, task: Dict[str, Any]) -> bool:
        """添加任务"""
        if self.get_task(task["name"]) is not None:
            return False
        self.config.setdefault("tasks", []).append(task)
        self.save()
        return True

    def update_task(self, name: str, updates: Dict[str, Any]) -> bool:
        """更新任务"""
        for i, task in enumerate(self.config.get("tasks", [])):
            if task.get("name") == name:
                self.config["tasks"][i].update(updates)
                self.save()
                return True
        return False

    def delete_task(self, name: str) -> bool:
        """删除任务"""
        tasks = self.config.get("tasks", [])
        for i, task in enumerate(tasks):
            if task.get("name") == name:
                del self.config["tasks"][i]
                self.save()
                return True
        return False

    @property
    def smtp_config(self) -> Optional[Dict[str, Any]]:
        """获取 SMTP 配置"""
        smtp = self.alert_config.get("smtp", {})
        if smtp.get("enabled", False):
            return smtp
        return None

    @property
    def dingtalk_config(self) -> Optional[Dict[str, Any]]:
        """获取钉钉配置"""
        dingtalk = self.alert_config.get("dingtalk", {})
        if dingtalk.get("enabled", False) and dingtalk.get("webhook"):
            return dingtalk
        return None

    @property
    def wechat_config(self) -> Optional[Dict[str, Any]]:
        """获取企业微信配置"""
        wechat = self.alert_config.get("wechat", {})
        if wechat.get("enabled", False) and wechat.get("webhook"):
            return wechat
        return None
