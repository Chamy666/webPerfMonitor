#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
重置数据库 - 清除旧的明文密码记录
"""

import os
from pathlib import Path

# 删除现有的数据库文件
db_path = Path("data/monitor.db")
if db_path.exists():
    os.remove(db_path)
    print(f"已删除旧数据库文件: {db_path}")
else:
    print(f"数据库文件不存在: {db_path}")

# 删除密钥文件以便重新生成
key_path = Path(".monitor_key")
if key_path.exists():
    os.remove(key_path)
    print(f"已删除旧密钥文件: {key_path}")
else:
    print(f"密钥文件不存在: {key_path}")

print("\\n数据库和密钥文件已重置")
print("下次启动服务时将创建新的加密数据库")