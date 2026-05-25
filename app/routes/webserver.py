"""app/routes/webserver.py"""
from flask import Blueprint, render_template, request, jsonify
from app.services.ansible_runner import run_playbook

webserver_bp = Blueprint('webserver', __name__)


@webserver_bp.route('/', methods=['GET'])
def page():
    return render_template('appserver.html')


@webserver_bp.route('/<action>', methods=['POST'])
def action(action):
    if action not in ('start', 'stop', 'restart'):
        return jsonify({'success': False, 'message': f'Invalid action: {action}'}), 400

    data = request.get_json()
    server_name = data.get('server_name', '').strip()
    if not server_name:
        return jsonify({'success': False, 'message': 'server_name is required'}), 400

    result = run_playbook(
        f'ihs_webserver_{action}.yml',
        extra_vars={
            'target_host': server_name,
            'webserver_name': data.get('webserver_name', 'webserver1'),
        },
        limit=server_name
    )

    return jsonify({
        'success': result['success'],
        'message': f'Web Server {action} {"completed" if result["success"] else "failed"}',
        'output': result['stdout'],
        'errors': result['stderr'],
        'timestamp': result['timestamp']
    })
