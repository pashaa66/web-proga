import hashlib
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from app.main import app, get_repository, password_hash


def test_password_hash_is_salted_and_verifiable():
    first = password_hash('correct horse')
    second = password_hash('correct horse')
    assert first != second
    assert password_hash('correct horse', first.split('$')[0]) == first
    assert password_hash('wrong', first.split('$')[0]) != first


def test_login_profile_logout():
    repo = MagicMock()
    cursor = repo.connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.side_effect = [
        {'id': 1, 'password_hash': password_hash('password123')},
        {'id': 1, 'name': 'Alice', 'email': 'alice@example.com'},
    ]
    app.dependency_overrides[get_repository] = lambda: repo
    try:
        with TestClient(app) as client:
            assert client.get('/api/profile').status_code == 401
            login = client.post('/api/auth/login', json={'email': 'alice@example.com', 'password': 'password123'})
            assert login.status_code == 200
            assert 'httponly' in login.headers['set-cookie'].lower()
            token = client.cookies['session']
            insert = cursor.execute.call_args_list[1]
            assert insert.args[1][0] == hashlib.sha256(token.encode()).hexdigest()
            assert client.get('/api/profile').json()['name'] == 'Alice'
            assert client.post('/api/auth/logout').status_code == 204
            assert client.get('/api/profile').status_code == 401
    finally:
        app.dependency_overrides.clear()
