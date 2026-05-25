"""app/routes/fixpack.py"""
from flask import Blueprint, render_template, request, jsonify
from app.services.ansible_runner import run_playbook

fixpack_bp = Blueprint('fixpack', __name__)


@fixpack_bp.route('/', methods=['GET'])
def page():
    return render_template('fixpack.html')


@fixpack_bp.route('/install', methods=['POST'])
def install():
    data = request.get_json()
    server_name = data.get('server_name', '').strip()
    fixpack_path = data.get('fixpack_path', '').strip()

    if not server_name or not fixpack_path:
        return jsonify({'success': False, 'message': 'server_name and fixpack_path are required'}), 400

    result = run_playbook(
        'was_fixpack_install.yml',
        extra_vars={
            'target_host': server_name,
            'fixpack_path': fixpack_path,
            'was_home': data.get('was_home', '/opt/IBM/WebSphere/AppServer'),
            'imcl_path': data.get('imcl_path', '/opt/IBM/InstallationManager/eclipse/tools/imcl'),
        },
        limit=server_name
    )

    return jsonify({
        'success': result['success'],
        'message': f'Fixpack installation {"completed" if result["success"] else "failed"}',
        'output': result['stdout'],
        'errors': result['stderr'],
        'timestamp': result['timestamp']
    })
