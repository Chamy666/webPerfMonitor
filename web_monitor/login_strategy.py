#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
登录策略模块
支持多种系统的自动登录策略配置
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum


class LoginStrategyType(Enum):
    """登录策略类型"""
    AUTO = "auto"           # 自动识别表单
    MANUAL = "manual"       # 手动配置选择器
    SCRIPT = "script"       # 自定义 JS 脚本


@dataclass
class SelectorConfig:
    """元素选择器配置"""
    username: str = 'input[placeholder="用户名"]'
    password: str = 'input[placeholder="密码"]'
    login_button: str = 'button[text="登录"]'
    submit_method: str = "click"  # click 或 enter


@dataclass
class LoginStrategy:
    """登录策略配置"""
    name: str                           # 策略名称
    strategy_type: str = "auto"         # 策略类型：auto, manual, script
    url: str = ""                       # 登录页面 URL
    selectors: Optional[Dict] = None    # 自定义选择器
    script: Optional[str] = None        # 自定义登录脚本
    success_check: Optional[Dict] = None  # 成功判断条件
    timeout: int = 30000                # 超时时间（毫秒）

    # 自动识别时的候选选择器
    username_selectors: List[str] = field(default_factory=lambda: [
        'input[type="text"]',
        'input[name="username"]',
        'input[name="account"]',
        'input[name="email"]',
        'input#username',
        'input#account',
        'input#email',
        '.el-input input[type="text"]',
        '[placeholder*="账号"]',
        '[placeholder*="用户名"]',
        '[placeholder*="邮箱"]',
        '[placeholder*="phone"]',
        '[placeholder*="手机号"]',
    ])

    password_selectors: List[str] = field(default_factory=lambda: [
        'input[type="password"]',
        'input[name="password"]',
        'input#password',
        '.el-input input[type="password"]',
        '[placeholder*="密码"]',
    ])

    login_button_selectors: List[str] = field(default_factory=lambda: [
        'button[type="submit"]',
        'button:has-text("登录")',
        'button:has-text("登陆")',
        'button:has-text("Login")',
        'button:has-text("Sign in")',
        '.el-button--primary',
        'input[type="submit"]',
        '[class*="login-btn"]',
        '[class*="submit"]',
        '[type="submit"]',
    ])


# 预定义的登录策略
LOGIN_STRATEGIES = {
    # 教育平台
    "edu_platform": LoginStrategy(
        name="教育平台通用登录",
        strategy_type="auto",
        url="https://xlyyplus-dev.eduer.co/dev/xlyy/#/login",
        timeout=30000,
        success_check={
            "url_not_contains": ["login"],
            "element_exists": ['[class*="user"]', '.user-info', '.username']
        }
    ),

    # 企业微信
    "wechat_work": LoginStrategy(
        name="企业微信登录",
        strategy_type="auto",
        url="https://work.weixin.qq.com/wework_admin/frame",
        timeout=30000,
    ),

    # 钉钉
    "dingtalk": LoginStrategy(
        name="钉钉登录",
        strategy_type="auto",
        url="https://oa.dingtalk.com/",
        timeout=30000,
    ),

    # 阿里云
    "aliyun": LoginStrategy(
        name="阿里云登录",
        strategy_type="auto",
        url="https://signin.aliyun.com/",
        timeout=30000,
    ),

    # 腾讯云
    "tencent_cloud": LoginStrategy(
        name="腾讯云登录",
        strategy_type="auto",
        url="https://cloud.tencent.com/login",
        timeout=30000,
    ),

    # 自定义策略
    "custom": LoginStrategy(
        name="自定义登录",
        strategy_type="manual",
    ),
}


def get_strategy(name: str) -> Optional[LoginStrategy]:
    """获取指定名称的登录策略"""
    return LOGIN_STRATEGIES.get(name)


def create_custom_strategy(
    name: str,
    url: str,
    username_selector: str = None,
    password_selector: str = None,
    login_button_selector: str = None,
    success_url_contains: str = None,
    timeout: int = 30000,
) -> LoginStrategy:
    """创建自定义登录策略"""
    selectors = {}
    if username_selector:
        selectors["username"] = username_selector
    if password_selector:
        selectors["password"] = password_selector
    if login_button_selector:
        selectors["login_button"] = login_button_selector

    success_check = {}
    if success_url_contains:
        success_check["url_contains"] = success_url_contains

    return LoginStrategy(
        name=name,
        strategy_type="manual",
        url=url,
        selectors=selectors if selectors else None,
        success_check=success_check if success_check else None,
        timeout=timeout,
    )


def add_strategy(name: str, strategy: LoginStrategy) -> None:
    """添加新的登录策略"""
    LOGIN_STRATEGIES[name] = strategy


def list_strategies() -> List[Dict[str, Any]]:
    """列出所有登录策略"""
    return [
        {
            "key": key,
            "name": strategy.name,
            "type": strategy.strategy_type,
            "url": strategy.url,
            "timeout": strategy.timeout,
        }
        for key, strategy in LOGIN_STRATEGIES.items()
    ]
