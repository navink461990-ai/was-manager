"""
app/services/ansible_runner.py
Wraps ansible-playbook and ansible ad-hoc execution.
"""
import subprocess
import json
import re
from datetime import datetime
from flask import current_app


def run_playbook(playbook_name, extra_vars=None, limit=None):
    """
    Execute an Ansible playbook from the configured playbooks directory.
    Returns a dict with success, stdout, stderr, returncode.
    """
    import os
    playbook_path = os.path.join(
        current_app.config['ANSIBLE_PLAYBOOKS_DIR'], playbook_name
    )
    inventory = current_app.config['ANSIBLE_INVENTORY']

    cmd = ['ansible-playbook', playbook_path, '-i', inventory]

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
            timeout=current_app.config.get('ANSIBLE_TIMEOUT', 300)
        )
        return {
            'success': result.returncode == 0,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode,
            'playbook': playbook_name,
            'timestamp': datetime.utcnow().isoformat()
        }
    except subprocess.TimeoutExpired:
        return {
            'success': False,
            'stdout': '',
            'stderr': f'Playbook timed out after {current_app.config.get("ANSIBLE_TIMEOUT", 300)}s',
            'returncode': -1,
            'playbook': playbook_name,
            'timestamp': datetime.utcnow().isoformat()
        }
    except FileNotFoundError:
        return {
            'success': False,
            'stdout': '',
            'stderr': 'ansible-playbook binary not found. Is Ansible installed?',
            'returncode': -1,
            'playbook': playbook_name,
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        return {
            'success': False,
            'stdout': '',
            'stderr': str(e),
            'returncode': -1,
            'playbook': playbook_name,
            'timestamp': datetime.utcnow().isoformat()
        }


def run_adhoc(host, module, args=''):
    """
    Run an Ansible ad-hoc command against a host.
    """
    inventory = current_app.config['ANSIBLE_INVENTORY']
    cmd = ['ansible', host, '-i', inventory, '-m', module]
    if args:
        cmd.extend(['-a', args])

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        return {
            'success': result.returncode == 0,
            'stdout': result.stdout,
            'stderr': result.stderr,
            'returncode': result.returncode
        }
    except subprocess.TimeoutExpired:
        return {'success': False, 'stdout': '', 'stderr': 'Timed out', 'returncode': -1}
    except Exception as e:
        return {'success': False, 'stdout': '', 'stderr': str(e), 'returncode': -1}


def ping_host(host):
    """Quick reachability check using ansible ping module."""
    result = run_adhoc(host, 'ping')
    return result['success']


def gather_facts(host, filters=None):
    """
    Gather system facts from a host.
    Returns parsed dict of selected facts.
    """
    filter_str = f'filter={filters}' if filters else ''
    result = run_adhoc(host, 'setup', filter_str)

    facts = {
        'reachable': result['success'],
        'os': 'Unknown',
        'memory_total_mb': 0,
        'memory_free_mb': 0,
        'cpu_cores': 0,
        'uptime_seconds': 0
    }

    if result['success'] and result['stdout']:
        stdout = result['stdout']
        parsers = {
            'os': r'"ansible_distribution":\s*"([^"]+)"',
            'os_version': r'"ansible_distribution_version":\s*"([^"]+)"',
            'memory_total_mb': r'"ansible_memtotal_mb":\s*(\d+)',
            'memory_free_mb': r'"ansible_memfree_mb":\s*(\d+)',
            'cpu_cores': r'"ansible_processor_cores":\s*(\d+)',
            'uptime_seconds': r'"ansible_uptime_seconds":\s*(\d+)',
            'hostname': r'"ansible_hostname":\s*"([^"]+)"',
            'kernel': r'"ansible_kernel":\s*"([^"]+)"',
        }
        for key, pattern in parsers.items():
            m = re.search(pattern, stdout)
            if m:
                val = m.group(1)
                facts[key] = int(val) if val.isdigit() else val

    return facts
