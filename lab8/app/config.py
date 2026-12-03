import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    db_host: str = os.getenv('DB_HOST', 'localhost')
    db_port: int = int(os.getenv('DB_PORT', '5432'))
    db_name: str = os.getenv('POSTGRES_DB', 'mydb')
    db_user: str = os.getenv('POSTGRES_USER', 'user')
    db_password: str = os.getenv('POSTGRES_PASSWORD', 'pass')
    cookie_secure: bool = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'

    @property
    def database_url(self) -> str:
        return f'postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}'


settings = Settings()
