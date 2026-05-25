from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
import subprocess
import os
import json
import re
from datetime import datetime
from pathlib import Path

app = Flask(__name__)
app.secret_key = 'websphere-manager-secret-key-2024'

# Configuration
ANSIBLE_PLAYBOOKS_DIR = os.environ.get('ANSIBLE_PLAYBOOKS_DIR', '/opt/ansible/playbooks')
ANSIBLE_INVENTORY = os.environ.get('ANSIBLE_INVENTORY', '/opt/ansible/inventory/hosts')
LOG_BASE_DIR = os.environ.get('LOG_BASE_DIR', '/opt/IBM/WebSphere/AppServer/profiles')
TRUST_STORE_BASE = os.environ.get('TRUST_STORE_BASE', '/opt/IBM/WebSphere/AppServer/profiles')


def run_ansible_playbook(playbook, extra_vars=None, limit=None):
    """Execute an Ansible playbook and return results."""
    cmd = ['ansible-playbook', playbook, '-i', ANSIBLE_INVENTORY]
    if extra_vars:
        cmd.extend(['-e', json.dumps(extra_vars)])
    if limit:
        cmd.extend(['--limit', limit])
    cmd.append('-v')

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300,
            cwd=ANSIBLE_PLAYBOOKS_DIR
        )
        return {
            'success': result.returncode == 0,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode
        }
    except subprocess.TimeoutExpired:
        return {'success': False, 'stdout': '', 'stderr': 'Playbook timed out after 300 seconds', 'returncode': -1}
    except FileNotFoundError:
        return {'success': False, 'stdout': '', 'stderr': 'ansible-playbook not found', 'returncode': -1}
    except Exception as e:
        return {'success': False, 'stdout': '', 'stderr': str(e), 'returncode': -1}


def run_ansible_adhoc(host, module, args=''):
    """Run an ad-hoc Ansible command."""
    cmd = ['ansible', host, '-i', ANSIBLE_INVENTORY, '-m', module]
    if args:
        cmd.extend(['-a', args])
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return {
            'success': result.returncode == 0,
            'stdout': result.stdout,
            'stderr': result.stderr
        }
    except Exception as e:
        return {'success': False, 'stdout': '', 'stderr': str(e)}


# ─── Routes ────────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')


@app.route('/search', methods=['GET', 'POST'])
def search():
    server_name = request.args.get('server', '') or request.form.get('server', '')
    if not server_name:
        return render_template('search.html', result=None)

    # Check WAS server status via Ansible
    was_result = run_ansible_playbook(
        os.path.join(ANSIBLE_PLAYBOOKS_DIR, 'check_was_status.yml'),
        extra_vars={'target_server': server_name},
        limit=server_name
    )

    # Check Linux server status via Ansible ping
    linux_result = run_ansible_adhoc(server_name, 'ping')

    # Check system facts
    facts_result = run_ansible_adhoc(server_name, 'setup', 'filter=ansible_distribution,ansible_memfree_mb,ansible_memtotal_mb,ansible_processor_cores,ansible_uptime_seconds')

    was_status = parse_was_status(was_result['stdout'])
    linux_status = parse_linux_status(linux_result, facts_result)

    return render_template('search.html',
                           server_name=server_name,
                           was_status=was_status,
                           linux_status=linux_status,
                           was_raw=was_result,
                           linux_raw=linux_result)


def parse_was_status(stdout):
    """Parse WAS status from ansible playbook output."""
    status = {'app_servers': [], 'web_servers': [], 'node_agents': []}
    if not stdout:
        return status
    # Parse common WAS status patterns
    lines = stdout.split('\n')
    for line in lines:
        if 'STARTED' in line.upper():
            if 'WebSphere_Portal' in line or 'server' in line.lower():
                status['app_servers'].append({'name': line.strip(), 'status': 'STARTED'})
        elif 'STOPPED' in line.upper():
            status['app_servers'].append({'name': line.strip(), 'status': 'STOPPED'})
    return status


def parse_linux_status(ping_result, facts_result):
    """Parse Linux server status from Ansible results."""
    status = {
        'reachable': ping_result['success'],
        'os': 'Unknown',
        'memory_total_mb': 0,
        'memory_free_mb': 0,
        'cpu_cores': 0,
        'uptime_seconds': 0
    }
    if facts_result['success'] and facts_result['stdout']:
        try:
            # Try to parse ansible facts from stdout
            stdout = facts_result['stdout']
            if 'ansible_distribution' in stdout:
                match = re.search(r'"ansible_distribution":\s*"([^"]+)"', stdout)
                if match:
                    status['os'] = match.group(1)
            if 'ansible_memtotal_mb' in stdout:
                match = re.search(r'"ansible_memtotal_mb":\s*(\d+)', stdout)
                if match:
                    status['memory_total_mb'] = int(match.group(1))
            if 'ansible_memfree_mb' in stdout:
                match = re.search(r'"ansible_memfree_mb":\s*(\d+)', stdout)
                if match:
                    status['memory_free_mb'] = int(match.group(1))
        except Exception:
            pass
    return status


@app.route('/appserver/<action>', methods=['POST'])
def appserver_action(action):
    """Start/Stop/Restart WAS Application Server."""
    data = request.get_json()
    server_name = data.get('server_name')
    profile = data.get('profile', 'AppSrv01')
    cell = data.get('cell', '')

    valid_actions = ['start', 'stop', 'restart']
    if action not in valid_actions:
        return jsonify({'success': False, 'message': f'Invalid action: {action}'})

    playbook = os.path.join(ANSIBLE_PLAYBOOKS_DIR, f'was_appserver_{action}.yml')
    result = run_ansible_playbook(
        playbook,
        extra_vars={
            'target_host': server_name,
            'was_profile': profile,
            'was_cell': cell,
            'action': action
        },
        limit=server_name
    )

    return jsonify({
        'success': result['success'],
        'message': f'App Server {action} {"completed" if result["success"] else "failed"}',
        'output': result['stdout'],
        'errors': result['stderr']
    })


@app.route('/webserver/<action>', methods=['POST'])
def webserver_action(action):
    """Start/Stop/Restart Web Server (IHS)."""
    data = request.get_json()
    server_name = data.get('server_name')
    webserver_name = data.get('webserver_name', 'webserver1')

    valid_actions = ['start', 'stop', 'restart']
    if action not in valid_actions:
        return jsonify({'success': False, 'message': f'Invalid action: {action}'})

    playbook = os.path.join(ANSIBLE_PLAYBOOKS_DIR, f'ihs_webserver_{action}.yml')
    result = run_ansible_playbook(
        playbook,
        extra_vars={
            'target_host': server_name,
            'webserver_name': webserver_name,
            'action': action
        },
        limit=server_name
    )

    return jsonify({
        'success': result['success'],
        'message': f'Web Server {action} {"completed" if result["success"] else "failed"}',
        'output': result['stdout'],
        'errors': result['stderr']
    })


@app.route('/backup', methods=['POST'])
def backup():
    """Take backup of WAS Application Server profile."""
    data = request.get_json()
    server_name = data.get('server_name')
    profile = data.get('profile', 'AppSrv01')
    backup_dir = data.get('backup_dir', '/opt/backups/websphere')
    backup_label = data.get('label', datetime.now().strftime('%Y%m%d_%H%M%S'))

    playbook = os.path.join(ANSIBLE_PLAYBOOKS_DIR, 'was_backup_profile.yml')
    result = run_ansible_playbook(
        playbook,
        extra_vars={
            'target_host': server_name,
            'was_profile': profile,
            'backup_dir': backup_dir,
            'backup_label': backup_label
        },
        limit=server_name
    )

    return jsonify({
        'success': result['success'],
        'message': f'Backup {"completed" if result["success"] else "failed"}',
        'backup_path': f'{backup_dir}/{profile}_{backup_label}.zip' if result['success'] else None,
        'output': result['stdout'],
        'errors': result['stderr']
    })


@app.route('/fixpack', methods=['POST'])
def fixpack():
    """Install WAS Fixpack."""
    data = request.get_json()
    server_name = data.get('server_name')
    fixpack_path = data.get('fixpack_path')
    was_home = data.get('was_home', '/opt/IBM/WebSphere/AppServer')
    imcl_path = data.get('imcl_path', '/opt/IBM/InstallationManager/eclipse/tools/imcl')

    if not fixpack_path:
        return jsonify({'success': False, 'message': 'Fixpack path is required'})

    playbook = os.path.join(ANSIBLE_PLAYBOOKS_DIR, 'was_fixpack_install.yml')
    result = run_ansible_playbook(
        playbook,
        extra_vars={
            'target_host': server_name,
            'fixpack_path': fixpack_path,
            'was_home': was_home,
            'imcl_path': imcl_path
        },
        limit=server_name
    )

    return jsonify({
        'success': result['success'],
        'message': f'Fixpack installation {"completed" if result["success"] else "failed"}',
        'output': result['stdout'],
        'errors': result['stderr']
    })


@app.route('/logs/analyze', methods=['POST'])
def analyze_logs():
    """Analyze WAS logs for errors and warnings."""
    data = request.get_json()
    server_name = data.get('server_name')
    profile = data.get('profile', 'AppSrv01')
    log_type = data.get('log_type', 'SystemOut')
    lines = data.get('lines', 500)

    playbook = os.path.join(ANSIBLE_PLAYBOOKS_DIR, 'was_log_analysis.yml')
    result = run_ansible_playbook(
        playbook,
        extra_vars={
            'target_host': server_name,
            'was_profile': profile,
            'log_type': log_type,
            'tail_lines': lines
        },
        limit=server_name
    )

    log_analysis = parse_log_output(result['stdout'])

    return jsonify({
        'success': result['success'],
        'analysis': log_analysis,
        'raw_output': result['stdout'],
        'errors': result['stderr']
    })


def parse_log_output(stdout):
    """Parse log output for errors, warnings, and info."""
    analysis = {
        'errors': [],
        'warnings': [],
        'exceptions': [],
        'summary': {}
    }
    if not stdout:
        return analysis

    lines = stdout.split('\n')
    for line in lines:
        if 'E ' in line and ('SystemErr' in line or 'ERROR' in line.upper()):
            analysis['errors'].append(line.strip())
        elif 'W ' in line and 'WARNING' in line.upper():
            analysis['warnings'].append(line.strip())
        elif 'Exception' in line or 'exception' in line:
            analysis['exceptions'].append(line.strip())

    analysis['summary'] = {
        'total_errors': len(analysis['errors']),
        'total_warnings': len(analysis['warnings']),
        'total_exceptions': len(analysis['exceptions'])
    }
    return analysis


@app.route('/certificate/verify', methods=['POST'])
def verify_certificate():
    """Verify trust.p12 certificate on a WAS server."""
    data = request.get_json()
    server_name = data.get('server_name')
    trust_store_path = data.get('trust_store_path', '')
    store_password = data.get('store_password', 'WebAS')
    profile = data.get('profile', 'AppSrv01')

    if not trust_store_path:
        trust_store_path = f'{TRUST_STORE_BASE}/{profile}/etc/trust.p12'

    playbook = os.path.join(ANSIBLE_PLAYBOOKS_DIR, 'was_cert_verify.yml')
    result = run_ansible_playbook(
        playbook,
        extra_vars={
            'target_host': server_name,
            'trust_store_path': trust_store_path,
            'store_password': store_password,
            'was_profile': profile
        },
        limit=server_name
    )

    cert_info = parse_cert_output(result['stdout'])

    return jsonify({
        'success': result['success'],
        'certificates': cert_info,
        'raw_output': result['stdout'],
        'errors': result['stderr']
    })


def parse_cert_output(stdout):
    """Parse keytool output for certificate details."""
    certs = []
    if not stdout:
        return certs

    current_cert = {}
    lines = stdout.split('\n')
    for line in lines:
        if 'Alias name:' in line:
            if current_cert:
                certs.append(current_cert)
            current_cert = {'alias': line.split(':', 1)[1].strip()}
        elif 'Owner:' in line and current_cert:
            current_cert['owner'] = line.split(':', 1)[1].strip()
        elif 'Valid from:' in line and current_cert:
            current_cert['validity'] = line.split(':', 1)[1].strip()
        elif 'until:' in line and current_cert:
            current_cert['expires'] = line.split(':', 1)[1].strip()
            # Check expiry
            try:
                exp_str = current_cert['expires'].strip()
                # Try to parse common keytool date formats
                for fmt in ['%a %b %d %H:%M:%S %Z %Y', '%Y-%m-%d']:
                    try:
                        exp_date = datetime.strptime(exp_str, fmt)
                        days_left = (exp_date - datetime.now()).days
                        current_cert['days_until_expiry'] = days_left
                        current_cert['expired'] = days_left < 0
                        current_cert['expiring_soon'] = 0 <= days_left <= 30
                        break
                    except ValueError:
                        continue
            except Exception:
                pass
        elif 'SHA256:' in line and current_cert:
            current_cert['fingerprint'] = line.split(':', 1)[1].strip()

    if current_cert:
        certs.append(current_cert)

    return certs


@app.route('/appserver')
def appserver_page():
    return render_template('appserver.html')

@app.route('/webserver')
def webserver_page():
    return render_template('appserver.html')

@app.route('/backup')
def backup_page():
    return render_template('backup.html')

@app.route('/fixpack')
def fixpack_page():
    return render_template('fixpack.html')

@app.route('/logs')
def logs_page():
    return render_template('logs.html')

@app.route('/certificate')
def certificate_page():
    return render_template('certificate.html')


@app.route('/api/status/quick', methods=['POST'])
def quick_status():
    """Quick server reachability check."""
    data = request.get_json()
    server_name = data.get('server_name')

    result = run_ansible_adhoc(server_name, 'ping')
    return jsonify({
        'reachable': result['success'],
        'server': server_name
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
