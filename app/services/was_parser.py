"""
app/services/was_parser.py
Parse raw Ansible output into structured WAS data.
"""
import re
from datetime import datetime


def parse_server_status(stdout):
    """Parse serverStatus.sh output from Ansible stdout."""
    status = {'app_servers': [], 'web_servers': [], 'node_agents': []}
    if not stdout:
        return status

    for line in stdout.split('\n'):
        upper = line.upper()
        if 'STARTED' in upper:
            if 'NODEAGENT' in upper:
                status['node_agents'].append({'name': line.strip(), 'status': 'STARTED'})
            elif 'WEB' in upper or 'IHS' in upper or 'HTTP' in upper:
                status['web_servers'].append({'name': line.strip(), 'status': 'STARTED'})
            else:
                status['app_servers'].append({'name': line.strip(), 'status': 'STARTED'})
        elif 'STOPPED' in upper:
            status['app_servers'].append({'name': line.strip(), 'status': 'STOPPED'})

    return status


def parse_log_output(stdout):
    """Parse WAS log content for errors, warnings, exceptions."""
    analysis = {'errors': [], 'warnings': [], 'exceptions': [], 'summary': {}}
    if not stdout:
        analysis['summary'] = {'total_errors': 0, 'total_warnings': 0, 'total_exceptions': 0}
        return analysis

    for line in stdout.split('\n'):
        line = line.strip()
        if not line:
            continue
        upper = line.upper()
        if 'EXCEPTION' in upper or 'EXCEPTION' in line:
            analysis['exceptions'].append(line)
        elif ('ERROR' in upper or 'E ' in line) and ('SYSERR' in upper or 'CWWKE' in line or 'ERROR' in upper):
            analysis['errors'].append(line)
        elif 'WARNING' in upper or 'WARN' in upper or 'W ' in line:
            analysis['warnings'].append(line)

    analysis['summary'] = {
        'total_errors': len(analysis['errors']),
        'total_warnings': len(analysis['warnings']),
        'total_exceptions': len(analysis['exceptions'])
    }
    return analysis


def parse_cert_output(stdout):
    """
    Parse keytool -list -v output into structured certificate records.
    """
    certs = []
    if not stdout:
        return certs

    current_cert = {}
    for line in stdout.split('\n'):
        line = line.strip()

        if line.startswith('Alias name:'):
            if current_cert:
                _finalize_cert(current_cert)
                certs.append(current_cert)
            current_cert = {'alias': line.split(':', 1)[1].strip()}

        elif line.startswith('Owner:') and current_cert:
            current_cert['owner'] = line.split(':', 1)[1].strip()

        elif line.startswith('Issuer:') and current_cert:
            current_cert['issuer'] = line.split(':', 1)[1].strip()

        elif 'Valid from:' in line and current_cert:
            # "Valid from: Mon Jan 01 00:00:00 UTC 2020 until: Mon Jan 01 00:00:00 UTC 2025"
            m = re.search(r'Valid from:\s*(.+?)\s+until:\s*(.+)', line)
            if m:
                current_cert['valid_from'] = m.group(1).strip()
                current_cert['expires'] = m.group(2).strip()
            else:
                current_cert['valid_from'] = line.split(':', 1)[1].strip()

        elif line.startswith('until:') and current_cert and 'expires' not in current_cert:
            current_cert['expires'] = line.split(':', 1)[1].strip()

        elif 'SHA256:' in line and current_cert:
            current_cert['fingerprint_sha256'] = line.split(':', 1)[1].strip()

        elif 'SHA1:' in line and current_cert:
            current_cert['fingerprint_sha1'] = line.split(':', 1)[1].strip()

        elif line.startswith('Serial number:') and current_cert:
            current_cert['serial'] = line.split(':', 1)[1].strip()

        elif 'Entry type:' in line and current_cert:
            current_cert['entry_type'] = line.split(':', 1)[1].strip()

    if current_cert:
        _finalize_cert(current_cert)
        certs.append(current_cert)

    return certs


def _finalize_cert(cert):
    """Calculate expiry status for a certificate dict in-place."""
    expires_str = cert.get('expires', '')
    cert['days_until_expiry'] = None
    cert['expired'] = False
    cert['expiring_soon'] = False

    if not expires_str:
        return

    for fmt in [
        '%a %b %d %H:%M:%S %Z %Y',
        '%a %b %d %H:%M:%S UTC %Y',
        '%Y-%m-%d',
        '%b %d, %Y',
    ]:
        try:
            exp_date = datetime.strptime(expires_str.strip(), fmt)
            days_left = (exp_date - datetime.now()).days
            cert['days_until_expiry'] = days_left
            cert['expired'] = days_left < 0
            cert['expiring_soon'] = 0 <= days_left <= 30
            return
        except ValueError:
            continue


def parse_was_version(stdout):
    """Extract WAS version string from versionInfo.sh output."""
    m = re.search(r'WebSphere Application Server\s+([\d.]+)', stdout)
    return m.group(1) if m else 'Unknown'
