"""app/routes/backup.py"""
from flask import Blueprint, render_template, request, jsonify
from datetime import datetime
from app.services.ansible_runner import run_playbook

backup_bp = Blueprint('backup', __name__)


@backup_bp.route('/', methods=['GET'])
def page():
    return render_template('backup.html')


@backup_bp.route('/run', methods=['POST'])
def run():
    data = request.get_json()
    server_name = data.get('server_name', '').strip()
    if not server_name:
        return jsonify({'success': False, 'message': 'server_name is required'}), 400

    profile = data.get('profile', 'AppSrv01')
    backup_dir = data.get('backup_dir', '/opt/backups/websphere')
    label = data.get('label') or datetime.now().strftime('%Y%m%d_%H%M%S')

    result = run_playbook(
        'was_backup_profile.yml',
        extra_vars={
            'target_host': server_name,
            'was_profile': profile,
            'backup_dir': backup_dir,
            'backup_label': label,
        },
        limit=server_name
    )

    return jsonify({
        'success': result['success'],
        'message': f'Backup {"completed" if result["success"] else "failed"}',
        'backup_path': f'{backup_dir}/{profile}_{label}.zip' if result['success'] else None,
        'output': result['stdout'],
        'errors': result['stderr'],
        'timestamp': result['timestamp']
    })
