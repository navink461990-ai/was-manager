"""app/routes/appserver.py"""
from flask import Blueprint, render_template, request, jsonify
from app.services.ansible_runner import run_playbook

appserver_bp = Blueprint('appserver', __name__)


@appserver_bp.route('/', methods=['GET'])
def page():
    return render_template('appserver.html')


@appserver_bp.route('/<action>', methods=['POST'])
def action(action):
    if action not in ('start', 'stop', 'restart'):
        return jsonify({'success': False, 'message': f'Invalid action: {action}'}), 400

    data = request.get_json()
    server_name = data.get('server_name', '').strip()
    if not server_name:
        return jsonify({'success': False, 'message': 'server_name is required'}), 400

    result = run_playbook(
        f'was_appserver_{action}.yml',
        extra_vars={
            'target_host': server_name,
            'was_profile': data.get('profile', 'AppSrv01'),
            'was_cell': data.get('cell', ''),
        },
        limit=server_name
    )

    return jsonify({
        'success': result['success'],
        'message': f'App Server {action} {"completed" if result["success"] else "failed"}',
        'output': result['stdout'],
        'errors': result['stderr'],
        'timestamp': result['timestamp']
    })
