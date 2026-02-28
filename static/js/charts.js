/**
 * 网站监控工具 - 图表和交互脚本
 */

// 全局图表实例
const charts = {};

/**
 * 创建响应时间趋势图
 * @param {string} canvasId - Canvas 元素 ID
 * @param {object} data - 图表数据
 */
function createResponseChart(canvasId, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;

    const chart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.labels,
            datasets: [
                {
                    label: '响应时间 (s)',
                    data: data.responseTimes,
                    borderColor: '#4e73df',
                    backgroundColor: 'rgba(78, 115, 223, 0.1)',
                    tension: 0.4,
                    fill: true
                },
                {
                    label: '加载时间 (s)',
                    data: data.loadTimes,
                    borderColor: '#1cc88a',
                    backgroundColor: 'rgba(28, 200, 138, 0.1)',
                    tension: 0.4,
                    fill: true
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    mode: 'index',
                    intersect: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: '时间 (秒)'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: '时间'
                    }
                }
            }
        }
    });

    charts[canvasId] = chart;
    return chart;
}

/**
 * 创建状态分布饼图
 * @param {string} canvasId - Canvas 元素 ID
 * @param {object} data - 统计数据
 */
function createStatusChart(canvasId, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;

    const chart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['成功', '失败', '超时'],
            datasets: [{
                data: [data.success, data.failed, data.timeout],
                backgroundColor: [
                    '#1cc88a',
                    '#e74a3b',
                    '#f6c23e'
                ],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });

    charts[canvasId] = chart;
    return chart;
}

/**
 * 销毁图表
 * @param {string} canvasId - Canvas 元素 ID
 */
function destroyChart(canvasId) {
    if (charts[canvasId]) {
        charts[canvasId].destroy();
        delete charts[canvasId];
    }
}

/**
 * 刷新图表数据
 * @param {string} canvasId - Canvas 元素 ID
 * @param {object} newData - 新数据
 */
function updateChartData(canvasId, newData) {
    const chart = charts[canvasId];
    if (chart) {
        chart.data.labels = newData.labels;
        chart.data.datasets[0].data = newData.responseTimes;
        chart.data.datasets[1].data = newData.loadTimes;
        chart.update();
    }
}

/**
 * 格式化时间显示
 * @param {number} seconds - 秒数
 * @returns {string} 格式化后的时间字符串
 */
function formatDuration(seconds) {
    if (seconds === null || seconds === undefined) return '-';
    if (seconds < 1) return (seconds * 1000).toFixed(0) + 'ms';
    if (seconds < 60) return seconds.toFixed(2) + 's';

    const mins = Math.floor(seconds / 60);
    const secs = (seconds % 60).toFixed(0);
    return mins + 'm ' + secs + 's';
}

/**
 * 格式化百分比
 * @param {number} value - 数值
 * @param {number} total - 总数
 * @returns {string} 格式化后的百分比
 */
function formatPercentage(value, total) {
    if (total === 0) return '0%';
    return ((value / total) * 100).toFixed(1) + '%';
}

/**
 * 获取状态对应的 CSS 类
 * @param {string} status - 状态
 * @returns {string} CSS 类名
 */
function getStatusClass(status) {
    switch (status) {
        case 'success': return 'status-success';
        case 'timeout': return 'status-timeout';
        default: return 'status-failed';
    }
}

/**
 * 获取状态对应的图标
 * @param {string} status - 状态
 * @returns {string} Bootstrap Icons 类名
 */
function getStatusIcon(status) {
    switch (status) {
        case 'success': return 'bi-check-circle-fill';
        case 'timeout': return 'bi-clock-fill';
        default: return 'bi-x-circle-fill';
    }
}

/**
 * 自动刷新页面数据
 * @param {number} interval - 刷新间隔（毫秒）
 * @param {function} callback - 刷新回调
 */
function autoRefresh(interval, callback) {
    setInterval(callback, interval);
}

/**
 * 显示加载动画
 * @param {string} elementId - 元素 ID
 */
function showLoading(elementId) {
    const el = document.getElementById(elementId);
    if (el) {
        el.innerHTML = '<span class="loading-spinner"></span>';
    }
}

/**
 * 隐藏加载动画
 * @param {string} elementId - 元素 ID
 * @param {string} content - 要显示的内容
 */
function hideLoading(elementId, content) {
    const el = document.getElementById(elementId);
    if (el) {
        el.innerHTML = content;
    }
}

/**
 * 复制到剪贴板
 * @param {string} text - 要复制的文本
 */
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showToast('已复制到剪贴板');
    }).catch(err => {
        console.error('复制失败:', err);
    });
}

/**
 * 显示 Toast 提示
 * @param {string} message - 提示信息
 * @param {string} type - 类型 (success, error, warning, info)
 */
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `alert alert-${type} flash-message alert-dismissible fade show`;
    toast.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    toast.style.position = 'fixed';
    toast.style.top = '80px';
    toast.style.right = '20px';
    toast.style.zIndex = '1050';
    toast.style.minWidth = '300px';

    document.body.appendChild(toast);

    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 150);
    }, 3000);
}

/**
 * 确认对话框
 * @param {string} message - 确认信息
 * @returns {Promise<boolean>} 用户选择结果
 */
function confirm(message) {
    return new Promise((resolve) => {
        if (window.confirm(message)) {
            resolve(true);
        } else {
            resolve(false);
        }
    });
}

// 导出为全局函数
window.createResponseChart = createResponseChart;
window.createStatusChart = createStatusChart;
window.destroyChart = destroyChart;
window.updateChartData = updateChartData;
window.formatDuration = formatDuration;
window.formatPercentage = formatPercentage;
window.getStatusClass = getStatusClass;
window.getStatusIcon = getStatusIcon;
window.autoRefresh = autoRefresh;
window.showLoading = showLoading;
window.hideLoading = hideLoading;
window.copyToClipboard = copyToClipboard;
window.showToast = showToast;
window.confirm = confirm;
