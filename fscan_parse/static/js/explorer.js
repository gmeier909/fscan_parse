// Explorer：左侧导航栏 + 主内容区
let currentCategory = null;

function loadCategory(catName) {
    currentCategory = catName;
    const data = window._allCategories[catName] || [];

    // 更新侧栏高亮
    document.querySelectorAll('.sidebar-item').forEach(el => {
        el.classList.toggle('active', el.dataset.category === catName);
    });

    const main = document.getElementById('explorer-content');

    if (!data || data.length === 0) {
        main.innerHTML = `<div class="empty-state"><h3>无数据</h3></div>`;
        return;
    }

    const isCred = catName.includes('_cred');
    const isWeb = catName === 'web_title';
    const isPort = catName === 'open_port';
    const isNetInfo = catName === 'net_info';
    const isHostInfo = catName === 'host_info';

    let rows = '';
    data.forEach(item => {
        if (isWeb) {
            rows += `<tr>
                <td><a href="${esc(item.url)}" target="_blank" class="text-accent">${esc(item.url)}</a></td>
                <td>${item.code || ''}</td>
                <td>${esc(item.title || '无标题')}</td>
                <td>${item.len || ''}</td>
                <td>
                    <button class="btn btn-outline btn-sm" onclick="copyText('${escJs(item.url)}')">复制URL</button>
                    <a href="${esc(item.url)}" target="_blank" class="btn btn-primary btn-sm">前往 →</a>
                </td>
            </tr>`;
        } else if (isPort) {
            rows += `<tr>
                <td><span class="text-accent cursor-copy" onclick="copyText('${escJs(item.ip)}')" title="点击复制">${esc(item.ip)}</span></td>
                <td>${item.port}</td>
                <td><button class="btn btn-outline btn-sm" onclick="copyText('${escJs(item.ip + ':' + item.port)}')">复制</button></td>
            </tr>`;
        } else if (isCred) {
            const pwdDisplay = item.password ? esc(item.password) : '<span style="color:var(--text-muted);font-style:italic;">（空密码）</span>';
            rows += `<tr>
                <td><span class="text-accent" style="cursor:pointer;" onclick="copyText('${escJs(item.ip)}')" title="点击复制">${esc(item.ip)}</span></td>
                <td>${item.port || ''}</td>
                <td>${esc(item.username || '')}</td>
                <td>${pwdDisplay}</td>
                <td><button class="btn btn-outline btn-sm" onclick="copyText('${escJs(item.ip + ':' + (item.port || ''))}')">复制IP</button></td>
            </tr>`;
        } else if (isNetInfo) {
            rows += `<tr>
                <td><span class="text-accent cursor-copy" onclick="copyText('${escJs(item.ip)}')" title="点击复制">${esc(item.ip)}</span></td>
                <td>${esc((item.interfaces || []).join(', '))}</td>
                <td><button class="btn btn-outline btn-sm" onclick="copyText('${escJs(item.ip)}')">复制IP</button></td>
            </tr>`;
        } else if (isHostInfo) {
            rows += `<tr>
                <td><span class="text-accent cursor-copy" onclick="copyText('${escJs(item.ip)}')" title="点击复制">${esc(item.ip)}</span></td>
                <td>${esc(item.hostname || '')}</td>
                <td>${esc(item.os_version || '')}</td>
                <td><button class="btn btn-outline btn-sm" onclick="copyText('${escJs(item.ip)}')">复制IP</button></td>
            </tr>`;
        } else {
            // 通用：漏洞类
            rows += `<tr>
                <td><span class="text-accent cursor-copy" onclick="copyText('${escJs(item.ip)}')" title="点击复制">${esc(item.ip)}</span></td>
                <td>${esc(item.os_version || item.desc || item.cve || '')}</td>
                <td><button class="btn btn-outline btn-sm" onclick="copyText('${escJs(item.ip)}')">复制IP</button></td>
            </tr>`;
        }
    });

    // 获取分类中文名
    const catNameMap = {
        'open_port': '开放端口',
        'ms17_010': 'MS17-010',
        'doublepulsar': 'DoublePulsar',
        'smbghost': 'SmbGhost',
        'web_title': '网站标题',
        'host_info': '主机信息',
        'net_info': '网卡信息',
    };
    let displayName = catNameMap[catName] || catName.replace('_cred', '').toUpperCase() + ' 凭据';

    // 提取所有IP（用于一键复制全部）
    let allIps = [];
    if (isWeb) {
        allIps = data.map(d => d.url).filter(Boolean);
    } else {
        allIps = data.map(d => d.ip).filter(Boolean);
    }

    let colHeaders = '';
    if (isWeb) {
        colHeaders = '<th>URL</th><th>状态码</th><th>标题</th><th>长度</th><th>操作</th>';
    } else if (isPort) {
        colHeaders = '<th>IP</th><th>端口</th><th>操作</th>';
    } else if (isCred) {
        colHeaders = '<th>IP</th><th>端口</th><th>用户名</th><th>密码</th><th>操作</th>';
    } else if (isNetInfo) {
        colHeaders = '<th>IP</th><th>网卡</th><th>操作</th>';
    } else if (isHostInfo) {
        colHeaders = '<th>IP</th><th>主机名</th><th>操作系统</th><th>操作</th>';
    } else {
        colHeaders = '<th>IP</th><th>详情</th><th>操作</th>';
    }

    main.innerHTML = `
        <div class="card">
            <div class="card-header flex justify-between items-center">
                <span>${displayName}</span>
                <span class="badge">${data.length} 条</span>
            </div>
            <div class="explorer-toolbar">
                <button class="btn btn-outline btn-sm" onclick="copyAllIps()" id="btn-copy-all">📋 一键复制全部</button>
                <span class="text-muted text-sm">共 ${data.length} 条 | 点击 IP 可单独复制</span>
            </div>
            <div class="table-container">
                <table>
                    <thead><tr>${colHeaders}</tr></thead>
                    <tbody>${rows}</tbody>
                </table>
            </div>
        </div>
    `;
}

function copyText(text) {
    navigator.clipboard.writeText(text).then(() => {
        showToast('已复制: ' + (text.length > 40 ? text.substring(0,40) + '...' : text));
    }).catch(() => {
        // Fallback
        const ta = document.createElement('textarea');
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        document.body.removeChild(ta);
        showToast('已复制');
    });
}

function copyAllIps() {
    if (!currentCategory) return;
    const data = window._allCategories[currentCategory] || [];
    const isWeb = currentCategory === 'web_title';
    const items = isWeb
        ? data.map(d => d.url).filter(Boolean)
        : data.map(d => d.ip).filter(Boolean);
    copyText(items.join('\n'));
}

function showToast(msg) {
    const existing = document.querySelector('.copy-toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = 'copy-toast';
    toast.textContent = msg;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 2000);
}

function esc(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = String(str);
    return div.innerHTML;
}

function escJs(str) {
    if (!str) return '';
    return String(str).replace(/\\/g, '\\\\').replace(/'/g, "\\'").replace(/"/g, '\\"');
}

// 初始化：加载第一个分类
(function() {
    const names = window._categoryNames || [];
    if (names.length > 0) {
        loadCategory(names[0]);
    }
})();
