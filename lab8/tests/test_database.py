import os
import uuid
import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from app.config import settings
from app.main import app, get_connection


@pytest.mark.skipif(not os.getenv('RUN_DB_TESTS'), reason='set RUN_DB_TESTS=1')
def test_auth_profile_and_migrations():
    schema = 'test_' + uuid.uuid4().hex
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
        conn.execute(sql.SQL('CREATE TABLE {}.users (id SERIAL PRIMARY KEY, name VARCHAR(100) NOT NULL, email VARCHAR(254) UNIQUE NOT NULL)').format(sql.Identifier(schema)))
    def connection():
        with psycopg.connect(settings.database_url, options=f'-c search_path={schema}') as conn:
            yield conn
    app.dependency_overrides[get_connection] = connection
    try:
        with TestClient(app) as client:
            data = {'name': 'Alice', 'email': 'alice@example.com', 'password': 'password123'}
            assert client.post('/api/auth/register', json=data).status_code == 201
            assert client.post('/api/auth/register', json=data).status_code == 409
            assert client.post('/api/auth/login', json={'email': data['email'], 'password': 'wrong'}).status_code == 401
            assert client.post('/api/auth/login', json={'email': data['email'], 'password': data['password']}).status_code == 200
            assert client.get('/api/profile').json()['name'] == 'Alice'
            assert client.patch('/api/profile/name', json={'expected_name': 'Alice', 'name': 'Carol'}).status_code == 200
            assert client.patch('/api/profile/name', json={'expected_name': 'Alice', 'name': 'Dave'}).status_code == 409
            assert client.put('/api/profile', json={'name': 'Bob', 'email': 'bob@example.com'}).status_code == 200
            assert client.delete('/api/profile').status_code == 204
            assert client.get('/api/profile').status_code == 401
        with psycopg.connect(settings.database_url, options=f'-c search_path={schema}') as conn:
            assert conn.execute('SELECT version FROM schema_migrations ORDER BY version').fetchall() == [(1,), (2,), (3,)]
            assert conn.execute('SELECT count(*) FROM sessions').fetchone()[0] == 0
            assert conn.execute("SELECT indexname FROM pg_indexes WHERE indexname = 'sessions_user_expires_idx'").fetchone() is not None
            assert conn.execute("SELECT indexname FROM pg_indexes WHERE indexname = 'users_email_lower_idx'").fetchone() is not None
    finally:
        app.dependency_overrides.clear()
        with psycopg.connect(settings.database_url, autocommit=True) as conn:
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
