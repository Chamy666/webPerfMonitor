# 网站监控工具

轻量级网站监控解决方案，基于 Playwright 实现自动化监控、截图存档、内容对比和异常告警。

## 功能特性

- **定时监控**: 支持 Cron 表达式灵活调度
- **登录检测**: 自动识别表单完成登录操作，支持多种系统登录策略
- **性能监控**: HTTP 状态、响应时间、加载时间检测
- **内容对比**: 页面文本哈希和截图视觉差异对比
- **截图存档**: 每次检测自动截图保存
- **异常告警**: 支持邮件、钉钉、企业微信通知
- **Web 管理**: 简洁的 Web 界面管理监控任务

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. 配置监控任务

编辑 `config.yaml` 文件，添加监控任务：

```yaml
tasks:
  - name: "官网首页"
    url: "https://example.com"
    type: "public"
    schedule: "0 * * * *"  # 每小时
    enabled: true
    timeout: 10
    thresholds:
      max_response_time: 5
      consecutive_failures: 3

  - name: "教育平台登录"
    url: "https://xlyyplus-dev.eduer.co/dev/xlyy/#/login"
    type: "login"
    login_strategy: "edu_platform"  # 登录策略
    username: "your_username"
    password: "your_password"
    schedule: "*/30 * * * *"  # 每 30 分钟
    enabled: true
    timeout: 30
```

### 3. 配置告警通知（可选）

在 `config.yaml` 中配置告警方式：

```yaml
alert:
  smtp:
    enabled: true
    server: "smtp.example.com"
    port: 587
    username: "alert@example.com"
    password: "your_password"
    from_addr: "alert@example.com"
    to_addrs: ["admin@example.com"]

  dingtalk:
    enabled: true
    webhook: "https://oapi.dingtalk.com/robot/send?access_token=xxx"

  wechat:
    enabled: false
    webhook: "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"
```

### 4. 启动服务

**启动 Web 管理界面**:
```bash
python run_web.py
```
访问 http://localhost:5000

**启动后台监控服务**:
```bash
python run_monitor.py
```

## 登录策略

系统预定义了多种登录策略，用于匹配不同系统的登录页面：

| 策略名称 | 说明 | 适用系统 |
|----------|------|----------|
| `edu_platform` | 教育平台通用登录 | 教育类平台 |
| `wechat_work` | 企业微信登录 | 企业微信 |
| `dingtalk` | 钉钉登录 | 钉钉 OA |
| `aliyun` | 阿里云登录 | 阿里云控制台 |
| `tencent_cloud` | 腾讯云登录 | 腾讯云控制台 |
| `custom` | 自定义登录 | 自动识别表单 |

在 Web 界面添加登录任务时，可以选择对应的登录策略，或留空让系统自动识别。

## 目录结构

```
project/
├── web_monitor/
│   ├── __init__.py         # 包初始化
│   ├── config.py           # 配置管理
│   ├── database.py         # 数据库操作
│   ├── monitor.py          # 核心监控逻辑
│   ├── content_diff.py     # 内容对比
│   ├── notifier.py         # 告警通知
│   └── web_app.py          # Web 应用
├── templates/              # HTML 模板
├── static/                 # 静态资源
│   ├── css/style.css
│   └── js/charts.js
├── data/
│   ├── monitor.db          # SQLite 数据库
│   └── screenshots/        # 截图存档
├── config.yaml             # 配置文件
├── requirements.txt        # Python 依赖
├── run_web.py              # Web 界面启动
├── run_monitor.py          # 监控服务启动
└── README.md               # 说明文档
```

## Cron 表达式示例

| 表达式 | 说明 |
|--------|------|
| `*/30 * * * *` | 每 30 分钟 |
| `0 * * * *` | 每小时整点 |
| `0 9 * * *` | 每天上午 9 点 |
| `0 9 * * 1-5` | 工作日每天上午 9 点 |
| `0 0 1 * *` | 每月 1 号零点 |

## API 接口

### 获取任务统计
```
GET /api/task/{task_id}/stats?hours=24
```

### 获取所有任务
```
GET /api/tasks
```

### 手动执行任务
```
POST /task/{task_id}/run
```

## 告警规则

- **连续失败告警**: 当任务连续失败次数达到设定阈值时触发
- **响应时间告警**: 响应时间超过设定阈值时记录（可配置告警）
- **内容变更告警**: 检测到页面内容发生变化时触发

## 技术栈

- **浏览器自动化**: Playwright
- **Web 框架**: Flask
- **数据库**: SQLite + SQLAlchemy
- **调度器**: APScheduler
- **图表**: Chart.js
- **UI 框架**: Bootstrap 5

## 注意事项

1. 首次运行需要安装 Playwright 浏览器
2. 密码等敏感信息会加密存储在项目根目录的 `.monitor_key` 文件中
3. 截图和日志会占用磁盘空间，建议定期清理
4. 生产环境建议使用反向代理（如 Nginx）部署 Web 界面

## 许可证

MIT License
