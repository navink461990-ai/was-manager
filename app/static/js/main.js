// WAS Manager - Main JS

function showModal(title, content) {
    document.getElementById('modal-title').textContent = title;
    document.getElementById('modal-output').textContent = content;
    document.getElementById('output-modal').classList.remove('hidden');
}

function closeModal() {
    document.getElementById('output-modal').classList.add('hidden');
}

function setLoading(btn, loading) {
    if (loading) {
        btn.dataset.origText = btn.innerHTML;
        btn.innerHTML = '<span class="loader"></span> Running...';
        btn.disabled = true;
    } else {
        btn.innerHTML = btn.dataset.origText || btn.innerHTML;
        btn.disabled = false;
    }
}

async function apiPost(url, data, btn) {
    if (btn) setLoading(btn, true);
    try {
        const resp = await fetch(url, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        const json = await resp.json();
        return json;
    } catch (e) {
        return {success: false, message: e.message, output: '', errors: e.message};
    } finally {
        if (btn) setLoading(btn, false);
    }
}

// App Server Actions
async function appServerAction(action, btn) {
    const serverName = document.getElementById('as-server')?.value;
    const profile = document.getElementById('as-profile')?.value || 'AppSrv01';
    const cell = document.getElementById('as-cell')?.value || '';

    if (!serverName) { alert('Please enter a server name'); return; }

    const result = await apiPost(`/appserver/${action}`, {server_name: serverName, profile, cell}, btn);
    const output = `[${action.toUpperCase()}] ${result.message}\n\n${result.output || ''}\n${result.errors ? '--- STDERR ---\n' + result.errors : ''}`;
    showModal(`App Server ${action.charAt(0).toUpperCase() + action.slice(1)}`, output);
    updateStatusIndicator('as-status', result.success);
}

// Web Server Actions
async function webServerAction(action, btn) {
    const serverName = document.getElementById('ws-server')?.value;
    const wsName = document.getElementById('ws-name')?.value || 'webserver1';

    if (!serverName) { alert('Please enter a server name'); return; }

    const result = await apiPost(`/webserver/${action}`, {server_name: serverName, webserver_name: wsName}, btn);
    const output = `[${action.toUpperCase()}] ${result.message}\n\n${result.output || ''}\n${result.errors ? '--- STDERR ---\n' + result.errors : ''}`;
    showModal(`Web Server ${action.charAt(0).toUpperCase() + action.slice(1)}`, output);
    updateStatusIndicator('ws-status', result.success);
}

// Backup
async function runBackup(btn) {
    const serverName = document.getElementById('bk-server')?.value;
    const profile = document.getElementById('bk-profile')?.value || 'AppSrv01';
    const backupDir = document.getElementById('bk-dir')?.value || '/opt/backups/websphere';
    const label = document.getElementById('bk-label')?.value || '';

    if (!serverName) { alert('Please enter a server name'); return; }

    const result = await apiPost('/backup', {server_name: serverName, profile, backup_dir: backupDir, label}, btn);
    const output = `[BACKUP] ${result.message}\n${result.backup_path ? 'Saved to: ' + result.backup_path : ''}\n\n${result.output || ''}\n${result.errors ? '--- STDERR ---\n' + result.errors : ''}`;
    showModal('Backup Result', output);
}

// Fixpack
async function installFixpack(btn) {
    const serverName = document.getElementById('fp-server')?.value;
    const fixpackPath = document.getElementById('fp-path')?.value;
    const wasHome = document.getElementById('fp-home')?.value || '/opt/IBM/WebSphere/AppServer';
    const imclPath = document.getElementById('fp-imcl')?.value || '/opt/IBM/InstallationManager/eclipse/tools/imcl';

    if (!serverName || !fixpackPath) { alert('Server name and fixpack path are required'); return; }

    const result = await apiPost('/fixpack', {server_name: serverName, fixpack_path: fixpackPath, was_home: wasHome, imcl_path: imclPath}, btn);
    const output = `[FIXPACK] ${result.message}\n\n${result.output || ''}\n${result.errors ? '--- STDERR ---\n' + result.errors : ''}`;
    showModal('Fixpack Installation', output);
}

// Log Analysis
async function analyzeLogs(btn) {
    const serverName = document.getElementById('log-server')?.value;
    const profile = document.getElementById('log-profile')?.value || 'AppSrv01';
    const logType = document.getElementById('log-type')?.value || 'SystemOut';
    const lines = document.getElementById('log-lines')?.value || 500;

    if (!serverName) { alert('Please enter a server name'); return; }

    const result = await apiPost('/logs/analyze', {server_name: serverName, profile, log_type: logType, lines: parseInt(lines)}, btn);

    const container = document.getElementById('log-results');
    if (!container) return;

    if (result.success && result.analysis) {
        const a = result.analysis;
        container.innerHTML = `
            <div class="grid-3" style="margin-bottom:16px">
                <div class="stat-card red">
                    <div class="stat-label">ERRORS</div>
                    <div class="stat-value">${a.summary.total_errors}</div>
                </div>
                <div class="stat-card yellow">
                    <div class="stat-label">WARNINGS</div>
                    <div class="stat-value">${a.summary.total_warnings}</div>
                </div>
                <div class="stat-card accent">
                    <div class="stat-label">EXCEPTIONS</div>
                    <div class="stat-value">${a.summary.total_exceptions}</div>
                </div>
            </div>
            ${a.errors.length ? '<div class="card-title">ERRORS</div>' + a.errors.map(e => `<div class="log-line log-error">${escHtml(e)}</div>`).join('') : ''}
            ${a.warnings.length ? '<div class="card-title" style="margin-top:12px">WARNINGS</div>' + a.warnings.map(w => `<div class="log-line log-warn">${escHtml(w)}</div>`).join('') : ''}
            ${a.exceptions.length ? '<div class="card-title" style="margin-top:12px">EXCEPTIONS</div>' + a.exceptions.map(ex => `<div class="log-line log-exception">${escHtml(ex)}</div>`).join('') : ''}
        `;
    } else {
        container.innerHTML = `<div class="log-line log-error">${escHtml(result.errors || 'Analysis failed')}</div>`;
    }
}

// Certificate Verify
async function verifyCert(btn) {
    const serverName = document.getElementById('cert-server')?.value;
    const trustPath = document.getElementById('cert-path')?.value;
    const password = document.getElementById('cert-pass')?.value || 'WebAS';
    const profile = document.getElementById('cert-profile')?.value || 'AppSrv01';

    if (!serverName) { alert('Please enter a server name'); return; }

    const result = await apiPost('/certificate/verify', {server_name: serverName, trust_store_path: trustPath, store_password: password, profile}, btn);

    const container = document.getElementById('cert-results');
    if (!container) return;

    if (result.success && result.certificates && result.certificates.length) {
        container.innerHTML = result.certificates.map(cert => {
            const cls = cert.expired ? 'expired' : cert.expiring_soon ? 'expiring' : 'valid';
            const badgeCls = cert.expired ? 'badge-red' : cert.expiring_soon ? 'badge-yellow' : 'badge-green';
            const statusTxt = cert.expired ? 'EXPIRED' : cert.expiring_soon ? 'EXPIRING SOON' : 'VALID';
            return `
                <div class="cert-card ${cls}">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
                        <div class="cert-alias">${escHtml(cert.alias || 'Unknown')}</div>
                        <span class="badge ${badgeCls}">${statusTxt}</span>
                    </div>
                    <div class="cert-field">Owner: <span>${escHtml(cert.owner || '-')}</span></div>
                    <div class="cert-field">Validity: <span>${escHtml(cert.validity || '-')}</span></div>
                    <div class="cert-field">Expires: <span>${escHtml(cert.expires || '-')}</span></div>
                    ${cert.days_until_expiry !== undefined ? `<div class="cert-field">Days Until Expiry: <span style="color:${cert.expired ? 'var(--red)' : cert.expiring_soon ? 'var(--yellow)' : 'var(--green)'}">${cert.days_until_expiry}</span></div>` : ''}
                    ${cert.fingerprint ? `<div class="cert-field" style="margin-top:8px;word-break:break-all">SHA256: <span style="font-size:10px">${escHtml(cert.fingerprint)}</span></div>` : ''}
                </div>
            `;
        }).join('');
    } else {
        container.innerHTML = `<div class="output-block">${escHtml(result.raw_output || result.errors || 'No certificate data returned')}</div>`;
    }
}

function updateStatusIndicator(id, success) {
    const el = document.getElementById(id);
    if (!el) return;
    el.className = 'badge ' + (success ? 'badge-green' : 'badge-red');
    el.textContent = success ? '● COMPLETED' : '● FAILED';
}

function escHtml(str) {
    return String(str).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

// Keyboard shortcut: Escape to close modal
document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeModal();
});
