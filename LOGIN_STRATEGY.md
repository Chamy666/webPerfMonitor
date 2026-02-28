# 登录策略配置说明

## 概述

webPerfMonitor 支持统一的登录策略配置，可以方便地为不同系统配置自动登录。

## 预定义登录策略

| 策略 Key | 策略名称 | 适用系统 | 说明 |
|----------|----------|----------|------|
| `edu_platform` | 教育平台通用登录 | 教育类平台 | 自动识别表单，支持常见 CMS |
| `wechat_work` | 企业微信登录 | 企业微信 | 适配企业微信登录页面 |
| `dingtalk` | 钉钉登录 | 钉钉 OA | 适配钉钉登录页面 |
| `aliyun` | 阿里云登录 | 阿里云控制台 | 适配阿里云登录 |
| `tencent_cloud` | 腾讯云登录 | 腾讯云控制台 | 适配腾讯云登录 |
| `custom` | 自定义登录 | 通用 | 自动识别表单元素 |

## 配置方式

### 方式一：通过 Web 界面配置

1. 访问 http://localhost:5000
2. 点击「添加任务」或编辑现有任务
3. 选择任务类型为「需要登录」
4. 在「登录策略」下拉框中选择合适的策略
5. 填写用户名和密码
6. 保存任务

### 方式二：通过 config.yaml 配置

```yaml
tasks:
  - name: "教育平台登录"
    url: "https://xlyyplus-dev.eduer.co/dev/xlyy/#/login"
    type: "login"
    login_strategy: "edu_platform"  # 指定登录策略
    username: "your_username"
    password: "your_password"
    schedule: "*/30 * * * *"
    enabled: true
    timeout: 30
```

## 登录策略工作原理

### 自动识别模式

系统会按以下顺序尝试识别页面元素：

1. **用户名输入框**: 依次尝试
   - `input[type="text"]`
   - `input[name="username"]`
   - `input[name="account"]`
   - `input#username`
   - `.el-input input`
   - `[placeholder*="账号"]`
   - 等候选选择器

2. **密码输入框**: 依次尝试
   - `input[type="password"]`
   - `input[name="password"]`
   - `input#password`
   - `.el-input input[type="password"]`
   - 等候选选择器

3. **登录按钮**: 依次尝试
   - `button[type="submit"]`
   - `button:has-text("登录")`
   - `.el-button--primary`
   - 等候选选择器

### 登录成功判断

系统通过以下方式判断登录是否成功：

1. URL 不再包含 "login" 关键词
2. 页面出现用户相关元素（如 `.user-info`, `.username`, `[class*="avatar"]`）
3. 没有错误提示元素

## 自定义登录策略

如果预定义策略不满足需求，可以在 `login_strategy.py` 中添加自定义策略：

```python
from web_monitor.login_strategy import LoginStrategy, add_strategy

# 创建自定义策略
custom_strategy = LoginStrategy(
    name="我的自定义登录",
    strategy_type="manual",
    url="https://example.com/login",
    selectors={
        "username": "#custom-username-input",
        "password": "#custom-password-input",
        "login_button": "#login-submit-btn",
    },
    success_check={
        "url_contains": "/dashboard",
        "element_exists": ["#user-avatar"],
    },
    timeout=30000,
)

# 添加策略
add_strategy("my_custom", custom_strategy)
```

## 故障排查

### 登录失败

1. **检查用户名密码是否正确**
2. **检查登录策略是否匹配**: 尝试其他策略或留空自动识别
3. **查看日志**: 检查 `logs/monitor.log` 查看详细错误信息
4. **调整超时时间**: 网络慢时增加 timeout 值

### 常见问题

**问题**: 登录后仍停留在登录页面

**解决**:
- 检查是否有验证码（需要人工干预）
- 检查账号是否被锁定
- 尝试增加 timeout 值

**问题**: 找不到用户名/密码输入框

**解决**:
- 使用浏览器的开发者工具检查页面元素
- 在登录策略中自定义选择器
- 检查页面是否有 iframe 嵌套

## 安全提示

1. 密码会加密存储在 `.monitor_key` 文件中
2. 请确保 `.monitor_key` 文件权限设置为仅当前用户可读写
3. 建议定期更换登录密码
4. 生产环境建议使用专门的监控账号

## 示例配置

### 教育平台登录

```yaml
- name: "教育平台登录"
  url: "https://xlyyplus-dev.eduer.co/dev/xlyy/#/login"
  type: "login"
  login_strategy: "edu_platform"
  username: "zyksgly"
  password: "a12345678-"
  schedule: "*/30 * * * *"
  timeout: 30
  thresholds:
    max_response_time: 10
    consecutive_failures: 3
```

### 企业微信登录

```yaml
- name: "企业微信"
  url: "https://work.weixin.qq.com/wework_admin/frame"
  type: "login"
  login_strategy: "wechat_work"
  username: "admin@company.com"
  password: "your_password"
  schedule: "0 * * * *"
  timeout: 30
```

### 公开页面监控（无需登录）

```yaml
- name: "官网首页"
  url: "https://www.example.com"
  type: "public"
  login_strategy: null
  schedule: "0 * * * *"
  timeout: 10
  thresholds:
    max_response_time: 5
    consecutive_failures: 3
```
