"""app/routes/api.py — JSON API endpoints."""
from flask import Blueprint, request, jsonify
from app.services.ansible_runner import ping_host, gather_facts

api_bp = Blueprint('api', __name__)


@api_bp.route('/status/quick', methods=['POST'])
def quick_status():
    """Lightweight ping check."""
    data = request.get_json()
    server_name = data.get('server_name', '').strip()
    if not server_name:
        return jsonify({'success': False, 'message': 'server_name is required'}), 400

    reachable = ping_host(server_name)
    return jsonify({'reachable': reachable, 'server': server_name})


@api_bp.route('/status/full', methods=['POST'])
def full_status():
    """Full Linux facts check."""
    data = request.get_json()
    server_name = data.get('server_name', '').strip()
    if not server_name:
        return jsonify({'success': False, 'message': 'server_name is required'}), 400

    facts = gather_facts(server_name)
    return jsonify({'server': server_name, 'facts': facts})


@api_bp.route('/health', methods=['GET'])
def health():
    """Jump server health check endpoint."""
    import subprocess
    try:
        result = subprocess.run(['ansible', '--version'], capture_output=True, text=True, timeout=5)
        ansible_ok = result.returncode == 0
        ansible_version = result.stdout.split('\n')[0] if ansible_ok else 'not found'
    except Exception:
        ansible_ok = False
        ansible_version = 'not found'

    return jsonify({
        'status': 'ok',
        'ansible': {'available': ansible_ok, 'version': ansible_version}
    })
