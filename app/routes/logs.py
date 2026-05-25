"""app/routes/logs.py"""
from flask import Blueprint, render_template, request, jsonify
from app.services.ansible_runner import run_playbook
from app.services.was_parser import parse_log_output

logs_bp = Blueprint('logs', __name__)


@logs_bp.route('/', methods=['GET'])
def page():
    return render_template('logs.html')


@logs_bp.route('/analyze', methods=['POST'])
def analyze():
    data = request.get_json()
    server_name = data.get('server_name', '').strip()
    if not server_name:
        return jsonify({'success': False, 'message': 'server_name is required'}), 400

    result = run_playbook(
        'was_log_analysis.yml',
        extra_vars={
            'target_host': server_name,
            'was_profile': data.get('profile', 'AppSrv01'),
            'log_type': data.get('log_type', 'SystemOut'),
            'tail_lines': data.get('lines', 500),
        },
        limit=server_name
    )

    analysis = parse_log_output(result['stdout'])

    return jsonify({
        'success': result['success'],
        'analysis': analysis,
        'raw_output': result['stdout'],
        'errors': result['stderr'],
        'timestamp': result['timestamp']
    })
