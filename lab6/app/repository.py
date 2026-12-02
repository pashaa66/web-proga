from psycopg.rows import dict_row
from .models import User, UserOut


class UserRepository:
    def __init__(self, connection):
        self.connection = connection

    def init_schema(self):
        with self.connection.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_xact_lock(60001)')
            cursor.execute('CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY)')
            cursor.execute('SELECT version FROM schema_migrations')
            applied = {row[0] for row in cursor.fetchall()}
            if 1 not in applied:
                cursor.execute('''CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY, name VARCHAR(100) NOT NULL,
                    email VARCHAR(254) NOT NULL UNIQUE)''')
                cursor.execute('INSERT INTO schema_migrations (version) VALUES (%s)', (1,))
            if 2 not in applied:
                cursor.execute('ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash TEXT')
                cursor.execute('''CREATE TABLE IF NOT EXISTS sessions (
                    token_hash CHAR(64) PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    expires_at TIMESTAMPTZ NOT NULL)''')
                cursor.execute('INSERT INTO schema_migrations (version) VALUES (%s)', (2,))
        self.connection.commit()

    def list(self) -> list[UserOut]:
        with self.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute('SELECT id, name, email FROM users ORDER BY id')
            return [UserOut(**row) for row in cursor.fetchall()]

    def get(self, user_id: int) -> UserOut | None:
        with self.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute('SELECT id, name, email FROM users WHERE id = %s', (user_id,))
            row = cursor.fetchone()
            return UserOut(**row) if row else None

    def create(self, user: User) -> UserOut:
        with self.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute('INSERT INTO users (name, email) VALUES (%s, %s) RETURNING id, name, email', (user.name, user.email))
            row = cursor.fetchone()
        self.connection.commit()
        return UserOut(**row)

    def update(self, user_id: int, user: User) -> UserOut:
        with self.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute('UPDATE users SET name = %s, email = %s WHERE id = %s RETURNING id, name, email', (user.name, user.email, user_id))
            row = cursor.fetchone()
        self.connection.commit()
        return UserOut(**row) if row else None

    def delete(self, user_id: int) -> bool:
        with self.connection.cursor() as cursor:
            cursor.execute('DELETE FROM users WHERE id = %s', (user_id,))
            deleted = cursor.rowcount > 0
        self.connection.commit()
        return deleted
