#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
核心监控模块
使用 Playwright 进行网站监控
"""

import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from playwright.sync_api import Response, sync_playwright, TimeoutError as PlaywrightTimeout

from .login_strategy import LoginStrategy, get_strategy, LOGIN_STRATEGIES


@dataclass
class MonitorResult:
    """监控结果"""

    task_id: int
    task_name: str
    url: str
    status: str  # success, failed, timeout
    http_status: Optional[int] = None
    response_time: float = 0.0  # 响应时间（秒）
    load_time: float = 0.0  # 完全加载时间（秒）
    content_hash: str = ""
    content_changed: bool = False
    screenshot: Optional[str] = None
    error: Optional[str] = None
    timestamp: str = ""
    duration: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "task_id": self.task_id,
            "task_name": self.task_name,
            "url": self.url,
            "status": self.status,
            "http_status": self.http_status,
            "response_time": self.response_time,
            "load_time": self.load_time,
            "content_hash": self.content_hash,
            "content_changed": self.content_changed,
            "screenshot": self.screenshot,
            "error": self.error,
            "timestamp": self.timestamp,
            "duration": self.duration,
        }

    def to_log_dict(self) -> Dict[str, Any]:
        """转换为日志记录字典"""
        return {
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
            "created_at": datetime.now(),
        }


class WebsiteMonitor:
    """网站监控器"""

    def __init__(self, screenshot_dir: Path, headless: bool = True):
        """
        初始化监控器

        Args:
            screenshot_dir: 截图保存目录
            headless: 是否无头模式运行浏览器
        """
        self.screenshot_dir = screenshot_dir
        self.headless = headless
        # 不再使用单例模式，而是为每个任务创建独立的浏览器实例

    def _create_browser_context(self):
        """创建一个新的浏览器和上下文"""
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
            ]
        )

        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        return playwright, browser, context

    def close(self):
        """关闭浏览器 - 这个方法保留是为了兼容性，但实际不需要做任何事情"""
        # 在新实现中，每个任务自己管理自己的浏览器实例
        pass

    def _auto_login(
        self,
        page,
        username: str,
        password: str,
        strategy: Optional[LoginStrategy] = None,
        timeout: int = 30000
    ) -> bool:
        """
        自动识别并填写登录表单

        Args:
            page: Playwright page 对象
            username: 用户名
            password: 密码
            strategy: 登录策略配置
            timeout: 超时时间

        Returns:
            是否成功登录
        """
        # 获取选择器列表
        if strategy:
            username_selectors = strategy.username_selectors
            password_selectors = strategy.password_selectors
            login_button_selectors = strategy.login_button_selectors
        else:
            # 使用默认选择器
            username_selectors = LOGIN_STRATEGIES["custom"].username_selectors
            password_selectors = LOGIN_STRATEGIES["custom"].password_selectors
            login_button_selectors = LOGIN_STRATEGIES["custom"].login_button_selectors

        try:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 正在填写登录信息...")

            # 查找用户名输入框
            username_input = None
            for selector in username_selectors:
                try:
                    locator = page.locator(selector)
                    if locator.count() > 0 and locator.first.is_visible(timeout=1000):
                        username_input = locator.first
                        print(f"  - 找到用户名输入框：{selector}")
                        break
                except Exception:
                    continue

            if username_input:
                username_input.fill(username)
            else:
                # 尝试使用 keyboard 输入
                print("  - 未找到用户名输入框，尝试 Tab 键输入")
                page.click("body")
                page.keyboard.press("Tab")
                page.keyboard.type(username)

            # 查找密码输入框
            password_input = None
            for selector in password_selectors:
                try:
                    locator = page.locator(selector)
                    if locator.count() > 0 and locator.first.is_visible(timeout=1000):
                        password_input = locator.first
                        print(f"  - 找到密码输入框：{selector}")
                        break
                except Exception:
                    continue

            if password_input:
                password_input.fill(password)
            else:
                print("  - 未找到密码输入框，尝试 Tab 键输入")
                page.keyboard.press("Tab")
                page.keyboard.type(password)

            # 等待一小段时间
            page.wait_for_timeout(500)

            # 查找并点击登录按钮
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 正在点击登录按钮...")
            login_clicked = False
            for selector in login_button_selectors:
                try:
                    locator = page.locator(selector)
                    if locator.count() > 0 and locator.first.is_visible(timeout=1000):
                        login_btn = locator.first
                        login_btn.click()
                        login_clicked = True
                        print(f"  - 找到登录按钮：{selector}")
                        break
                except Exception:
                    continue

            if not login_clicked:
                # 尝试按回车登录
                print("  - 未找到登录按钮，尝试按回车登录")
                page.keyboard.press("Enter")

            # 等待页面跳转
            page.wait_for_timeout(2000)

            return True

        except Exception as e:
            print(f"  - 登录过程出错：{e}")
            return False

    def _check_login_success(self, page, strategy: Optional[LoginStrategy] = None) -> tuple:
        """
        检查登录是否成功

        Args:
            page: Playwright page 对象
            strategy: 登录策略配置

        Returns:
            (是否成功，当前 URL, 错误信息)
        """
        current_url = page.url
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 当前 URL: {current_url}")

        # 如果有自定义成功判断条件，使用自定义条件
        if strategy and strategy.success_check:
            success_check = strategy.success_check

            # 检查 URL 不包含某些内容
            if "url_not_contains" in success_check:
                for text in success_check["url_not_contains"]:
                    if text.lower() in current_url.lower():
                        return False, current_url, "登录后 URL 仍包含登录相关路径"

            # 检查 URL 包含某些内容
            if "url_contains" in success_check:
                for text in success_check["url_contains"]:
                    if text.lower() not in current_url.lower():
                        return False, current_url, "登录后 URL 不包含预期路径"

            # 检查元素是否存在
            if "element_exists" in success_check:
                for selector in success_check["element_exists"]:
                    try:
                        element = page.query_selector(selector)
                        if element and element.is_visible():
                            return True, current_url, None
                    except:
                        continue
                return False, current_url, "未找到用户相关元素"

        # 默认判断逻辑
        # 如果 URL 不再包含 login 或者出现了用户相关元素，认为登录成功
        if "login" not in current_url.lower():
            return True, current_url, None

        # 检查是否有用户相关元素
        user_selectors = ['[class*="user"]', '.user-info', '.username', '[class*="avatar"]']
        for selector in user_selectors:
            try:
                element = page.query_selector(selector)
                if element and element.is_visible():
                    return True, current_url, None
            except:
                continue

        # 检查是否有错误提示
        error_selectors = ['.el-message--error', '.error-message', '[class*="error"]', '.alert-danger']
        for selector in error_selectors:
            try:
                error_msg = page.text_content(selector)
                if error_msg:
                    return False, current_url, f"页面错误提示：{error_msg.strip()}"
            except:
                continue

        # 如果还在登录页，认为登录失败
        if "login" in current_url.lower():
            return False, current_url, "登录后仍停留在登录页面，可能登录失败"

        return True, current_url, None

    def monitor(
        self,
        task_id: int,
        task_name: str,
        url: str,
        task_type: str = "public",
        username: Optional[str] = None,
        password: Optional[str] = None,
        timeout: int = 30,
        login_strategy: Optional[str] = None,
        previous_hash: Optional[str] = None,
        previous_screenshot: Optional[Path] = None,
    ) -> MonitorResult:
        """
        执行监控任务

        Args:
            task_id: 任务 ID
            task_name: 任务名称
            url: 监控 URL
            task_type: 任务类型 (public/login)
            username: 用户名
            password: 密码
            timeout: 超时时间（秒）
            login_strategy: 登录策略名称
            previous_hash: 之前的内容哈希
            previous_screenshot: 之前的截图路径

        Returns:
            MonitorResult 监控结果
        """
        from .content_diff import ContentDiff

        start_time = time.time()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        result = MonitorResult(
            task_id=task_id,
            task_name=task_name,
            url=url,
            status="unknown",
            timestamp=timestamp,
        )

        screenshot_path = None
        page_text = ""
        login_checked = False
        login_success: Optional[bool] = None

        try:
            # 为每个任务创建独立的浏览器实例
            playwright, browser, context = self._create_browser_context()

            page = context.new_page()
            page.set_default_timeout(timeout * 1000)

            # 获取登录策略
            strategy = None
            if login_strategy:
                strategy = get_strategy(login_strategy)

            # 记录开始时间用于性能计算
            nav_start = time.time()

            # 访问页面
            response: Optional[Response] = None

            def handle_response(res):
                nonlocal response
                if res.url == url or res.url.rstrip("/") == url.rstrip("/"):
                    response = res

            page.on("response", handle_response)

            page.goto(url, wait_until="networkidle", timeout=timeout * 1000)

            # 计算响应时间
            result.response_time = time.time() - nav_start

            # 如果是登录类型，执行自动登录
            if task_type == "login":
                login_checked = True
                if username and password:
                    self._auto_login(page, username, password, strategy, timeout * 1000)
                    page.wait_for_load_state("networkidle", timeout=timeout * 1000)

                    # 检查登录是否成功
                    login_success, current_url, login_error = self._check_login_success(page, strategy)
                    if not login_success:
                        # 登录失败，记录错误但仍然继续后续流程（截图、记录日志）
                        result.error = f"登录失败：{login_error}"
                else:
                    # 登录任务未提供账号信息，视为登录失败
                    login_success = False
                    result.error = "登录任务未提供用户名或密码"

            # 等待页面完全加载
            page.wait_for_load_state("domcontentloaded")
            result.load_time = time.time() - nav_start

            # 获取 HTTP 状态码
            if response:
                result.http_status = response.status
            else:
                # 尝试从 page 获取状态
                try:
                    result.http_status = page.evaluate("() => window.performance.getEntriesByType('navigation')[0]?.responseCode") or 200
                except:
                    result.http_status = 200

            # 获取页面文本内容
            page_text = page.content()

            # 截图
            screenshot_filename = f"screenshot_{task_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            screenshot_path = self.screenshot_dir / screenshot_filename
            page.screenshot(path=str(screenshot_path), full_page=True)
            result.screenshot = screenshot_filename

            # 计算内容哈希
            content_diff = ContentDiff()
            result.content_hash = content_diff.compute_text_hash(page_text)

            # 内容对比
            if previous_hash:
                result.content_changed = result.content_hash != previous_hash

            # 判断状态
            # 对于登录任务，优先依据登录结果
            if login_checked and login_success is False:
                result.status = "failed"
                if not result.error:
                    result.error = "登录失败"
            else:
                # 其他情况基于 HTTP 状态码
                if result.http_status and 200 <= result.http_status < 400:
                    result.status = "success"
                else:
                    result.status = "failed"
                    if not result.error:
                        result.error = f"HTTP 状态码异常：{result.http_status}"

            context.close()
            browser.close()
            playwright.stop()

        except PlaywrightTimeout as e:
            result.status = "timeout"
            result.error = f"页面加载超时：{str(e)}"

            # 尝试截图
            try:
                screenshot_filename = f"screenshot_error_{task_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                screenshot_path = self.screenshot_dir / screenshot_filename
                # 如果有 page 对象，尝试截图
            except:
                pass

        except Exception as e:
            result.status = "failed"
            result.error = f"执行异常：{str(e)}"

        # 计算总耗时
        result.duration = time.time() - start_time

        # 进行视觉对比
        if screenshot_path and previous_screenshot and previous_screenshot.exists():
            try:
                content_diff = ContentDiff()
                is_same, diff_ratio, diff_image = content_diff.compare_images(
                    screenshot_path, previous_screenshot
                )
                if not is_same:
                    result.content_changed = True
            except:
                pass

        return result

    def monitor_batch(
        self,
        tasks: List[Dict[str, Any]],
        previous_data: Optional[Dict[int, Dict]] = None,
    ) -> List[MonitorResult]:
        """
        批量执行监控任务

        Args:
            tasks: 任务列表
            previous_data: 之前的数据（用于内容对比）

        Returns:
            监控结果列表
        """
        results = []

        for task in tasks:
            previous = previous_data.get(task["id"], {}) if previous_data else {}

            result = self.monitor(
                task_id=task["id"],
                task_name=task["name"],
                url=task["url"],
                task_type=task.get("type", "public"),
                username=task.get("username"),
                password=task.get("password"),
                timeout=task.get("timeout", 30),
                login_strategy=task.get("login_strategy"),
                previous_hash=previous.get("content_hash"),
                previous_screenshot=previous.get("screenshot_path"),
            )
            results.append(result)

        return results
