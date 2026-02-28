#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
告警通知模块
支持邮件、钉钉、企业微信机器人通知
"""

import smtplib
import hmac
import hashlib
import base64
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.header import Header
from datetime import datetime
from typing import Any, Dict, List, Optional

import requests


class AlertNotifier:
    """告警通知器"""

    def __init__(
        self,
        smtp_config: Optional[Dict] = None,
        dingtalk_config: Optional[Dict] = None,
        wechat_config: Optional[Dict] = None,
    ):
        """
        初始化通知器

        Args:
            smtp_config: SMTP 配置
            dingtalk_config: 钉钉配置
            wechat_config: 企业微信配置
        """
        self.smtp_config = smtp_config
        self.dingtalk_config = dingtalk_config
        self.wechat_config = wechat_config

    def send_alert(
        self,
        title: str,
        content: str,
        task_name: str = "",
        alert_type: str = "error",
    ) -> Dict[str, bool]:
        """
        发送告警通知

        Args:
            title: 告警标题
            content: 告警内容
            task_name: 任务名称
            alert_type: 告警类型 (error, warning, info)

        Returns:
            发送结果字典
        """
        results = {
            "email": False,
            "dingtalk": False,
            "wechat": False,
        }

        # 发送邮件
        if self.smtp_config:
            try:
                self._send_email(title, content, task_name, alert_type)
                results["email"] = True
            except Exception as e:
                print(f"邮件发送失败：{e}")

        # 发送钉钉
        if self.dingtalk_config:
            try:
                self._send_dingtalk(title, content, task_name, alert_type)
                results["dingtalk"] = True
            except Exception as e:
                print(f"钉钉发送失败：{e}")

        # 发送企业微信
        if self.wechat_config:
            try:
                self._send_wechat(title, content, task_name, alert_type)
                results["wechat"] = True
            except Exception as e:
                print(f"企业微信发送失败：{e}")

        return results

    def _send_email(
        self,
        title: str,
        content: str,
        task_name: str,
        alert_type: str,
    ) -> bool:
        """发送邮件"""
        config = self.smtp_config

        msg = MIMEMultipart("alternative")
        msg["From"] = Header(config["from_addr"], "utf-8")
        msg["To"] = Header(", ".join(config["to_addrs"]), "utf-8")
        msg["Subject"] = Header(f"[{alert_type.upper()}] {title}", "utf-8")

        # 文本内容
        text_content = f"""
网站监控告警通知

任务名称：{task_name}
告警类型：{alert_type.upper()}
告警时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

告警内容：
{content}

---
此邮件由网站监控系统自动发送
"""

        # HTML 内容
        color_map = {
            "error": "#dc3545",
            "warning": "#ffc107",
            "info": "#17a2b8",
        }
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
        .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
        .header {{ background: {color_map.get(alert_type, '#6c757d')}; color: white; padding: 20px; border-radius: 8px 8px 0 0; }}
        .content {{ background: #f8f9fa; padding: 20px; border-radius: 0 0 8px 8px; }}
        .info {{ background: white; padding: 15px; margin: 15px 0; border-radius: 4px; border-left: 4px solid {color_map.get(alert_type, '#6c757d')}; }}
        .footer {{ text-align: center; margin-top: 20px; color: #6c757d; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h2>🔔 网站监控告警</h2>
        </div>
        <div class="content">
            <div class="info">
                <strong>任务名称：</strong>{task_name}<br>
                <strong>告警类型：</strong>{alert_type.upper()}<br>
                <strong>告警时间：</strong>{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
            </div>
            <div>
                <h3>告警内容</h3>
                <p>{content.replace(chr(10), '<br>')}</p>
            </div>
        </div>
        <div class="footer">
            此邮件由网站监控系统自动发送
        </div>
    </div>
</body>
</html>
"""

        msg.attach(MIMEText(text_content, "plain", "utf-8"))
        msg.attach(MIMEText(html_content, "html", "utf-8"))

        # 发送邮件
        server = None
        try:
            if config.get("use_tls", True):
                server = smtplib.SMTP_SSL(config["server"], config["port"])
            else:
                server = smtplib.SMTP(config["server"], config["port"])

            server.login(config["username"], config["password"])
            server.sendmail(config["from_addr"], config["to_addrs"], msg.as_string())
            return True
        finally:
            if server:
                server.quit()

    def _send_dingtalk(
        self,
        title: str,
        content: str,
        task_name: str,
        alert_type: str,
    ) -> bool:
        """发送钉钉消息"""
        config = self.dingtalk_config
        webhook = config["webhook"]
        secret = config.get("secret")

        # 签名计算
        if secret:
            timestamp = str(round(datetime.now().timestamp() * 1000))
            sign_str = f"{timestamp}\n{secret}"
            sign = hmac.new(
                secret.encode(), sign_str.encode(), digestmod=hashlib.sha256
            ).digest()
            sign = urllib.parse.quote_plus(base64.b64encode(sign))
            webhook = f"{webhook}&timestamp={timestamp}&sign={sign}"

        # 构建消息
        color_map = {
            "error": "#FF0000",
            "warning": "#FFA500",
            "info": "#008000",
        }

        data = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": f"""## {title}
- **任务名称**: {task_name}
- **告警类型**: {alert_type.upper()}
- **告警时间**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

---
**告警内容**:
{content}
""",
            },
            "at": {"isAtAll": True},
        }

        response = requests.post(webhook, json=data, timeout=10)
        result = response.json()
        return result.get("errcode") == 0

    def _send_wechat(
        self,
        title: str,
        content: str,
        task_name: str,
        alert_type: str,
    ) -> bool:
        """发送企业微信消息"""
        config = self.wechat_config
        webhook = config["webhook"]

        # 使用 text 格式，因为 markdown 格式可能导致错误
        data = {
            "msgtype": "text",
            "text": {
                "content": f"""【网站监控告警通知】

时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
任务名称：{task_name}
告警类型：{alert_type.upper()}
标题：{title}

详细信息：
{content}
"""
            }
        }

        response = requests.post(webhook, json=data, timeout=10)
        result = response.json()
        return result.get("errcode") == 0

    def send_monitor_alert(
        self,
        task_name: str,
        url: str,
        status: str,
        error: str,
        response_time: Optional[float] = None,
        threshold: Optional[float] = None,
        consecutive_failures: int = 1,
    ) -> Dict[str, bool]:
        """
        发送监控告警

        Args:
            task_name: 任务名称
            url: 监控 URL
            status: 状态
            error: 错误信息
            response_time: 响应时间
            threshold: 阈值
            consecutive_failures: 连续失败次数

        Returns:
            发送结果
        """
        alert_type = "error" if status in ["failed", "timeout"] else "warning"

        content_parts = [
            f"监控 URL: {url}",
            f"当前状态: {status}",
            f"连续失败: {consecutive_failures} 次",
        ]

        if response_time is not None:
            content_parts.append(f"响应时间: {response_time:.2f} 秒")

        if threshold is not None:
            content_parts.append(f"响应阈值: {threshold} 秒")

        if error:
            content_parts.append(f"错误信息: {error}")

        title = f"监控告警 - {task_name}"
        content = "\\n".join(content_parts)

        return self.send_alert(title, content, task_name, alert_type)

    def send_content_change_alert(
        self,
        task_name: str,
        url: str,
        diff_ratio: float,
    ) -> Dict[str, bool]:
        """
        发送内容变更告警

        Args:
            task_name: 任务名称
            url: 监控 URL
            diff_ratio: 差异百分比

        Returns:
            发送结果
        """
        title = f"内容变更 - {task_name}"
        content = f"""
**监控 URL**: `{url}`
**变更检测**: 页面内容发生变化
**差异比例**: {diff_ratio:.2f}%

请及时检查页面内容是否正常。
"""

        return self.send_alert(title, content, task_name, "info")
