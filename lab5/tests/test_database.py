import os
import uuid
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from app.config import settings
from app.main import app, get_connection


@pytest.fixture
def client():
    if not os.getenv('RUN_DB_TESTS'):
        pytest.skip('set RUN_DB_TESTS=1 to run PostgreSQL integration tests')
    schema = 'test_' + uuid.uuid4().hex
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))

    def connection():
        with psycopg.connect(settings.database_url, options=f'-c search_path={schema}') as conn:
            yield conn

    app.dependency_overrides[get_connection] = connection
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_connection, None)
        with psycopg.connect(settings.database_url, autocommit=True) as conn:
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))


def test_real_database_crud_and_constraints(client):
    alice = {'name': 'Alice', 'email': 'ALICE@example.com'}
    created = client.post('/api/users', json=alice)
    assert created.status_code == 201
    assert created.headers['location'] == '/api/users/1'
    assert created.json()['email'] == 'alice@example.com'
    assert client.post('/api/users', json=alice).status_code == 409
    assert client.get('/api/users').json() == [created.json()]
    assert client.get('/api/users/1').json() == created.json()
    updated = client.put('/api/users/1', json={'name': 'Bob', 'email': 'bob@example.com'})
    assert updated.status_code == 200
    assert updated.json()['name'] == 'Bob'
    assert client.delete('/api/users/1').status_code == 204
    assert client.get('/api/users/1').status_code == 404
    assert client.get('/api/users').json() == []
