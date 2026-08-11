/**
 * Steam余额刷刷乐 — 前端交互逻辑
 * Yue_ShuaShuaLe v0.1
 */

// ── API 请求封装 ──
async function apiFetch(path, options = {}) {
    const res = await fetch(path, {
        headers: { 'Accept': 'application/json' },
        ...options,
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
}

// ── 工具函数 ──
function formatRatio(ratio) {
    if (!ratio || ratio >= 100) return '-';
    return ratio.toFixed(3);
}

function formatPrice(price) {
    if (!price || price === 0) return '-';
    return '¥' + Number(price).toFixed(2);
}

// ── 通用工具（行内展开详情用）──
function esc(str) {
    const div = document.createElement('div');
    div.textContent = String(str ?? '');
    return div.innerHTML;
}

function fmtTime(ts) {
    if (!ts) return '-';
    const d = new Date(ts * 1000);
    const pad = n => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

// ── 自动刷新状态检测 ──
async function checkUpdatingStatus() {
    try {
        const data = await apiFetch('/api/stats');
        const el = document.querySelector('.stat-item:first-child .stat-value');
        if (el && data.items_updated > 0) {
            el.textContent = data.items_updated;
        }
    } catch (e) {
        // ignore
    }
}

// ── 页面初始化 ──
document.addEventListener('DOMContentLoaded', () => {
    console.log('Steam余额刷刷乐 已加载');

    // 如果在首页，定期刷新状态
    if (document.querySelector('.index-page')) {
        setInterval(checkUpdatingStatus, 30000);
    }
});
