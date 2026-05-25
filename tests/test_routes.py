"""
tests/test_routes.py
Basic route smoke tests — no real Ansible calls.
"""
import pytest
from unittest.mock import patch
from app import create_app


@pytest.fixture
def client():
    app = create_app('testing')
    app.config['TESTING'] = True
    with app.test_client() as c:
        yield c


def test_index(client):
    r = client.get('/')
    assert r.status_code == 200


def test_search_empty(client):
    r = client.get('/search')
    assert r.status_code == 200


def test_api_health(client):
    r = client.get('/api/health')
    assert r.status_code == 200
    data = r.get_json()
    assert 'status' in data


def test_appserver_action_missing_body(client):
    r = client.post('/appserver/start',
                    json={},
                    content_type='application/json')
    assert r.status_code == 400


def test_appserver_invalid_action(client):
    r = client.post('/appserver/nuke',
                    json={'server_name': 'was-test-01'},
                    content_type='application/json')
    assert r.status_code == 400


@patch('app.routes.appserver.run_playbook')
def test_appserver_start_success(mock_run, client):
    mock_run.return_value = {
        'success': True, 'stdout': 'ADMU3000I: Server server1 open for e-business',
        'stderr': '', 'returncode': 0, 'playbook': 'was_appserver_start.yml',
        'timestamp': '2024-01-01T00:00:00'
    }
    r = client.post('/appserver/start',
                    json={'server_name': 'was-prod-01'},
                    content_type='application/json')
    assert r.status_code == 200
    data = r.get_json()
    assert data['success'] is True
