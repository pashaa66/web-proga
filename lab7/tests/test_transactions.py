import os
import uuid
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest
from psycopg import sql
from app.config import settings
from app.repository import UserRepository


@pytest.mark.skipif(not os.getenv('RUN_DB_TESTS'), reason='set RUN_DB_TESTS=1')
def test_concurrency_and_rollback():
    schema = 'test_' + uuid.uuid4().hex
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
    options = f'-c search_path={schema}'
    try:
        with psycopg.connect(settings.database_url, options=options) as conn:
            UserRepository(conn).init_schema()
            user_id = conn.execute("INSERT INTO users (name, email) VALUES ('Alice', 'alice@example.com') RETURNING id").fetchone()[0]
            conn.commit()
            with pytest.raises(psycopg.errors.UniqueViolation):
                with conn.transaction():
                    conn.execute("UPDATE users SET name = 'Rolled back' WHERE id = %s", (user_id,))
                    conn.execute("INSERT INTO users (name, email) VALUES ('Other', 'alice@example.com')")
            assert conn.execute('SELECT name FROM users WHERE id = %s', (user_id,)).fetchone()[0] == 'Alice'

        def rename(name):
            with psycopg.connect(settings.database_url, options=options) as conn:
                return UserRepository(conn).rename_if_current(user_id, 'Alice', name)

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(rename, ['Bob', 'Carol']))
        assert sum(result is not None for result in results) == 1
    finally:
        with psycopg.connect(settings.database_url, autocommit=True) as conn:
            conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
