"""app/routes/main.py"""
from flask import Blueprint, render_template, request
from app.services.ansible_runner import ping_host, gather_facts, run_playbook
from app.services.was_parser import parse_server_status

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    return render_template('index.html')


@main_bp.route('/search', methods=['GET'])
def search():
    server_name = request.args.get('server', '').strip()
    if not server_name:
        return render_template('search.html', result=None)

    linux_status = gather_facts(
        server_name,
        filters='ansible_distribution,ansible_memfree_mb,ansible_memtotal_mb,'
                'ansible_processor_cores,ansible_uptime_seconds,ansible_hostname,ansible_kernel'
    )

    was_result = run_playbook(
        'check_was_status.yml',
        extra_vars={'target_server': server_name},
        limit=server_name
    )
    was_status = parse_server_status(was_result['stdout'])

    return render_template(
        'search.html',
        server_name=server_name,
        linux_status=linux_status,
        was_status=was_status,
        was_raw=was_result
    )
