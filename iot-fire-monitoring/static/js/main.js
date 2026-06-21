/* ============================================================
   智慧消防监控系统 - 全局JavaScript
   ============================================================ */

// ---------- 全局变量 ----------
const API_BASE = '/api';
let alertCheckInterval = null;
let lastAlertCount = 0;

// ---------- 工具函数 ----------
function formatTime(dateStr) {
    if (!dateStr) return '-';
    const d = new Date(dateStr);
    return d.toLocaleString('zh-CN');
}

function updateClock() {
    const now = new Date();
    const el = document.getElementById('currentTime');
    if (el) {
        el.textContent = now.toLocaleString('zh-CN', {
            year: 'numeric', month: '2-digit', day: '2-digit',
            hour: '2-digit', minute: '2-digit', second: '2-digit'
        });
    }
}
setInterval(updateClock, 1000);
updateClock();

// ---------- 通用API请求 ----------
async function apiGet(path) {
    try {
        const resp = await fetch(API_BASE + path);
        return await resp.json();
    } catch (e) {
        console.error('API请求失败:', e);
        return { code: -1, message: e.message };
    }
}

async function apiPost(path, data) {
    try {
        const resp = await fetch(API_BASE + path, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        return await resp.json();
    } catch (e) {
        console.error('API请求失败:', e);
        return { code: -1, message: e.message };
    }
}

async function apiPut(path, data) {
    try {
        const resp = await fetch(API_BASE + path, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        return await resp.json();
    } catch (e) {
        console.error('API请求失败:', e);
        return { code: -1, message: e.message };
    }
}

// ---------- 状态标签渲染 ----------
function renderStatusBadge(status) {
    const map = {
        'online': 'badge-online',
        'offline': 'badge-offline',
        'normal': 'badge-normal',
        'warning': 'badge-warning',
        'alarm': 'badge-alarm',
        'critical': 'badge-critical'
    };
    const cls = map[status] || 'badge-offline';
    const label = {
        'online': '在线', 'offline': '离线',
        'normal': '正常', 'warning': '预警',
        'alarm': '报警', 'critical': '严重'
    }[status] || status;
    return `<span class="badge ${cls}">${label}</span>`;
}

// ---------- 告警检测与弹窗 ----------
async function checkAlerts() {
    try {
        const resp = await apiGet('/alerts?is_handled=false&limit=10');
        if (resp.code === 0 && resp.data.length > 0) {
            const unhandledAlerts = resp.data;
            if (unhandledAlerts.length > lastAlertCount) {
                // 有新告警
                showAlertModal(unhandledAlerts);
                playAlertSound();
            }
            lastAlertCount = unhandledAlerts.length;
        }
    } catch (e) {
        console.error('告警检测失败:', e);
    }
}

function showAlertModal(alerts) {
    const modal = document.getElementById('alertModal');
    const body = document.getElementById('alertModalBody');
    if (!modal || !body) return;

    body.innerHTML = alerts.map(a => `
        <div class="alert-item ${a.alert_level === 'critical' ? 'critical' : ''}">
            <strong>${a.device_name || a.device_id}</strong><br>
            ${a.alert_message}<br>
            <small>${a.created_at}</small>
        </div>
    `).join('');

    modal.style.display = 'flex';
}

function closeAlertModal() {
    document.getElementById('alertModal').style.display = 'none';
}

function playAlertSound() {
    const audio = document.getElementById('alertSound');
    if (audio) {
        audio.play().catch(() => {});
    }
}

// 启动告警检测
alertCheckInterval = setInterval(checkAlerts, 10000);
checkAlerts();

// ---------- 表格数据行渲染 ----------
function renderDataRow(data, deviceType) {
    let rowClass = '';
    if (data.is_abnormal) {
        rowClass = data.smoke_status === 'alarm' ? 'row-critical' : 'row-warning';
    }

    if (deviceType === 'smoke') {
        return `
            <tr class="${rowClass}">
                <td>${data.device_id}</td>
                <td>${data.smoke_concentration ?? '-'} ppm</td>
                <td>${renderStatusBadge(data.smoke_status || 'normal')}</td>
                <td>${data.battery_level ?? '-'}%</td>
                <td>${data.is_abnormal ? '<span class="text-danger">异常</span>' : '<span class="text-success">正常</span>'}</td>
                <td>${data.timestamp || '-'}</td>
            </tr>`;
    } else {
        return `
            <tr class="${rowClass}">
                <td>${data.device_id}</td>
                <td>${data.temperature ?? '-'} °C</td>
                <td>${data.humidity ?? '-'} %</td>
                <td>${data.battery_level ?? '-'}%</td>
                <td>${data.is_abnormal ? '<span class="text-danger">异常</span>' : '<span class="text-success">正常</span>'}</td>
                <td>${data.timestamp || '-'}</td>
            </tr>`;
    }
}

// ---------- 通知提示 ----------
function showToast(message, type = 'info') {
    // 简单的控制台提示
    console.log(`[${type.toUpperCase()}] ${message}`);
    // 可以使用临时元素显示
    const toast = document.createElement('div');
    toast.style.cssText = `
        position: fixed; top: 80px; right: 20px; padding: 12px 20px;
        background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : '#3b82f6'};
        color: #fff; border-radius: 8px; z-index: 9999;
        font-size: 14px; box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    `;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}