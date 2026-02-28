#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
内容对比模块
负责检测页面内容变更
"""

import hashlib
from pathlib import Path
from typing import Dict, Optional, Tuple

from PIL import Image, ImageChops


class ContentDiff:
    """内容对比器"""

    @staticmethod
    def compute_text_hash(text: str) -> str:
        """
        计算文本的 MD5 哈希值

        Args:
            text: 要计算哈希的文本

        Returns:
            MD5 哈希字符串（32 位十六进制）
        """
        # 规范化文本（去除多余空白）
        normalized = " ".join(text.split())
        return hashlib.md5(normalized.encode("utf-8")).hexdigest()

    @staticmethod
    def compute_image_hash(image_path: Path) -> str:
        """
        计算图片的感知哈希（pHash 简化版）

        Args:
            image_path: 图片文件路径

        Returns:
            哈希字符串
        """
        try:
            with Image.open(image_path) as img:
                # 转换为灰度图并调整大小
                img = img.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
                pixels = list(img.getdata())
                avg = sum(pixels) / len(pixels)
                # 生成二进制哈希
                binary = "".join("1" if p > avg else "0" for p in pixels)
                # 转换为十六进制
                return hex(int(binary, 2))[2:].zfill(256)
        except Exception as e:
            return ""

    @staticmethod
    def compare_images(
        image1_path: Path, image2_path: Path
    ) -> Tuple[bool, float, Optional[Path]]:
        """
        对比两张图片的差异

        Args:
            image1_path: 第一张图片路径
            image2_path: 第二张图片路径

        Returns:
            (是否相同，差异百分比，差异图路径)
        """
        try:
            with Image.open(image1_path) as img1, Image.open(image2_path) as img2:
                # 调整大小一致
                img2 = img2.resize(img1.size, Image.Resampling.LANCZOS)

                # 转换为 RGB
                img1 = img1.convert("RGB")
                img2 = img2.convert("RGB")

                # 计算差异
                diff = ImageChops.difference(img1, img2)
                diff_gray = diff.convert("L")

                # 计算差异像素比例
                pixels = list(diff_gray.getdata())
                diff_pixels = sum(1 for p in pixels if p > 10)  # 阈值
                total_pixels = len(pixels)
                diff_ratio = diff_pixels / total_pixels if total_pixels > 0 else 0

                # 判断是否显著差异（超过 5% 认为有变化）
                is_same = diff_ratio < 0.05

                # 保存差异图（可选）
                diff_path = None
                if not is_same:
                    diff_path = image1_path.parent / f"diff_{image1_path.name}"
                    # 将差异可视化
                    diff_color = Image.new("RGB", img1.size, (255, 255, 255))
                    diff_color.paste(diff, (0, 0))
                    diff_color.save(diff_path)

                return is_same, diff_ratio * 100, diff_path

        except Exception as e:
            return False, 100.0, None

    @staticmethod
    def extract_page_text(html_content: str) -> str:
        """
        从 HTML 中提取纯文本

        Args:
            html_content: HTML 内容

        Returns:
            纯文本内容
        """
        import re

        # 移除 script 和 style 标签
        text = re.sub(r"<script[^>]*>.*?</script>", "", html_content, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
        # 移除 HTML 标签
        text = re.sub(r"<[^>]+>", "", text)
        # 移除多余空白
        text = " ".join(text.split())
        return text

    def compare_content(
        self,
        current_text: str,
        previous_hash: Optional[str],
        current_screenshot: Optional[Path] = None,
        previous_screenshot: Optional[Path] = None,
    ) -> Dict:
        """
        综合对比内容变更

        Args:
            current_text: 当前页面文本
            previous_hash: 之前的文本哈希
            current_screenshot: 当前截图路径
            previous_screenshot: 之前截图路径

        Returns:
            对比结果字典
        """
        result = {
            "text_changed": False,
            "visual_changed": False,
            "current_hash": self.compute_text_hash(current_text),
            "diff_ratio": 0.0,
            "diff_image": None,
        }

        # 文本对比
        if previous_hash:
            result["text_changed"] = result["current_hash"] != previous_hash

        # 视觉对比
        if current_screenshot and previous_screenshot and previous_screenshot.exists():
            is_same, diff_ratio, diff_image = self.compare_images(
                current_screenshot, previous_screenshot
            )
            result["visual_changed"] = not is_same
            result["diff_ratio"] = diff_ratio
            result["diff_image"] = diff_image

        # 综合判断是否变更
        result["changed"] = result["text_changed"] or result["visual_changed"]

        return result
