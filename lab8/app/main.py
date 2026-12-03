import hashlib
import hmac
import secrets

import psycopg
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from psycopg.rows import dict_row

from .config import settings
from .models import User, UserOut
from .repository import UserRepository
from .service import UserService

app = FastAPI(title='Secure reverse-proxied application', version='8.0.0')
app.add_middleware(
    CORSMiddleware,
    allow_origins=['https://localhost:8443'],
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
    allow_headers=['Content-Type'],
)


def get_connection():
    with psycopg.connect(settings.database_url) as connection:
        yield connection


def get_repository(connection=Depends(get_connection)):
    repository = UserRepository(connection)
    repository.init_schema()
    return repository


def get_service(repository=Depends(get_repository)):
    return UserService(repository)


class Registration(User):
    password: str = Field(min_length=8, max_length=128)


class RenameProfile(BaseModel):
    expected_name: str = Field(min_length=2, max_length=100)
    name: str = Field(min_length=2, max_length=100)


class Login(BaseModel):
    email: str = Field(min_length=6, max_length=254)
    password: str = Field(min_length=1, max_length=128)


def password_hash(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1).hex()
    return f'{salt}${digest}'


def current_user(session: str | None = Cookie(default=None), repository=Depends(get_repository)):
    if not session:
        raise HTTPException(401, 'Authentication required')
    token_hash = hashlib.sha256(session.encode()).hexdigest()
    with repository.connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute('''SELECT u.id, u.name, u.email FROM sessions s
                          JOIN users u ON u.id = s.user_id
                          WHERE s.token_hash = %s AND s.expires_at > now()''', (token_hash,))
        user = cursor.fetchone()
    if not user:
        raise HTTPException(401, 'Invalid or expired session')
    return UserOut(**user)


@app.get('/')
def root():
    return {'message': 'Authentication and profiles'}


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.post('/api/auth/register', response_model=UserOut, status_code=201)
def register(data: Registration, repository=Depends(get_repository)):
    try:
        with repository.connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute('INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s) RETURNING id, name, email',
                           (data.name, data.email, password_hash(data.password)))
            user = cursor.fetchone()
        repository.connection.commit()
        return user
    except psycopg.errors.UniqueViolation:
        repository.connection.rollback()
        raise HTTPException(409, 'Email is already registered')


@app.post('/api/auth/login')
def login(data: Login, response: Response, repository=Depends(get_repository)):
    with repository.connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute('SELECT id, password_hash FROM users WHERE email = %s', (data.email.strip().lower(),))
        user = cursor.fetchone()
        stored = user['password_hash'] if user else None
        if not stored or not hmac.compare_digest(stored, password_hash(data.password, stored.split('$')[0])):
            raise HTTPException(401, 'Invalid credentials')
        token = secrets.token_urlsafe(32)
        cursor.execute("INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (%s, %s, now() + interval '1 day')",
                       (hashlib.sha256(token.encode()).hexdigest(), user['id']))
    repository.connection.commit()
    response.set_cookie('session', token, httponly=True, samesite='lax', secure=settings.cookie_secure, max_age=86400)
    return {'message': 'Logged in'}


@app.post('/api/auth/logout', status_code=204)
def logout(response: Response, session: str | None = Cookie(default=None), repository=Depends(get_repository)):
    if session:
        repository.connection.execute('DELETE FROM sessions WHERE token_hash = %s', (hashlib.sha256(session.encode()).hexdigest(),))
        repository.connection.commit()
    response.delete_cookie('session')


@app.get('/api/profile', response_model=UserOut)
def profile(user: UserOut = Depends(current_user)):
    return user


@app.put('/api/profile', response_model=UserOut)
def update_profile(data: User, user: UserOut = Depends(current_user), service: UserService = Depends(get_service)):
    return service.update_user(user.id, data)


@app.patch('/api/profile/name', response_model=UserOut)
def rename_profile(data: RenameProfile, user: UserOut = Depends(current_user), repository=Depends(get_repository)):
    validated = User(name=data.name, email=user.email)
    result = repository.rename_if_current(user.id, data.expected_name, validated.name)
    if result is None:
        raise HTTPException(409, 'Profile changed; reload and retry')
    return result


@app.delete('/api/profile', status_code=204)
def delete_profile(user: UserOut = Depends(current_user), service: UserService = Depends(get_service)):
    service.delete_user(user.id)
    return Response(status_code=204)
