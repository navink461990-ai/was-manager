"""app/routes/certificate.py"""
from flask import Blueprint, render_template, request, jsonify, current_app
from app.services.ansible_runner import run_playbook
from app.services.was_parser import parse_cert_output

certificate_bp = Blueprint('certificate', __name__)


@certificate_bp.route('/', methods=['GET'])
def page():
    return render_template('certificate.html')


@certificate_bp.route('/verify', methods=['POST'])
def verify():
    data = request.get_json()
    server_name = data.get('server_name', '').strip()
    if not server_name:
        return jsonify({'success': False, 'message': 'server_name is required'}), 400

    profile = data.get('profile', 'AppSrv01')
    trust_store_path = data.get('trust_store_path', '').strip()
    if not trust_store_path:
        base = current_app.config.get('TRUST_STORE_BASE', '/opt/IBM/WebSphere/AppServer/profiles')
        trust_store_path = f'{base}/{profile}/etc/trust.p12'

    result = run_playbook(
        'was_cert_verify.yml',
        extra_vars={
            'target_host': server_name,
            'trust_store_path': trust_store_path,
            'store_password': data.get('store_password', 'WebAS'),
            'was_profile': profile,
        },
        limit=server_name
    )

    certificates = parse_cert_output(result['stdout'])

    return jsonify({
        'success': result['success'],
        'certificates': certificates,
        'raw_output': result['stdout'],
        'errors': result['stderr'],
        'timestamp': result['timestamp']
    })
