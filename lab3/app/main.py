import logging
import os
import re
from itertools import count
from typing import Annotated

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger('users-api')

app = FastAPI(title='Users CRUD API', version='3.0.0')
users: dict[int, 'UserOut'] = {}
user_ids = count(1)


class User(BaseModel):
    model_config = ConfigDict(extra='forbid')

    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=6, max_length=254)

    @field_validator('name', mode='before')
    @classmethod
    def strip_name(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator('name')
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r"[\wА-Яа-яЁё .'-]+", value, re.UNICODE):
            raise ValueError('name contains unsupported characters')
        return value

    @field_validator('email')
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', value):
            raise ValueError('email must be a valid email address')
        return value


class UserOut(User):
    id: int


def error(code: str, message: str, details=None) -> dict:
    result = {'error': {'code': code, 'message': message}}
    if details is not None:
        result['error']['details'] = details
    return result


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning('validation error %s %s: %s', request.method, request.url.path, [e['type'] for e in exc.errors()])
    details = [{'location': e['loc'], 'message': e['msg'], 'type': e['type']} for e in exc.errors()]
    return JSONResponse(status_code=422, content=jsonable_encoder(error('VALIDATION_ERROR', 'Request validation failed', details)))


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.info('http error %s %s: %s', request.method, request.url.path, exc.detail)
    code = 'NOT_FOUND' if exc.status_code == 404 else 'CONFLICT' if exc.status_code == 409 else 'HTTP_ERROR'
    return JSONResponse(status_code=exc.status_code, content=error(code, str(exc.detail)))


@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    logger.exception('unhandled error %s %s', request.method, request.url.path)
    return JSONResponse(status_code=500, content=error('INTERNAL_ERROR', 'Internal server error'))


def get_user(user_id: int) -> UserOut:
    user = users.get(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail='User not found')
    return user


def ensure_unique_email(email: str, current_id: int | None = None):
    if any(user.email == email and user.id != current_id for user in users.values()):
        raise HTTPException(status_code=409, detail='Email is already registered')


@app.get('/')
def root():
    return {'message': 'Hello from Docker!', 'db_host': os.getenv('DB_HOST')}


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.get('/api/users', response_model=list[UserOut])
def list_users():
    return list(users.values())


@app.post('/api/users', response_model=UserOut, status_code=201)
def create_user(user: User, response: Response):
    ensure_unique_email(user.email)
    user_id = next(user_ids)
    saved = UserOut(id=user_id, **user.model_dump())
    users[user_id] = saved
    response.headers['Location'] = f'/api/users/{user_id}'
    return saved


UserId = Annotated[int, Field(gt=0)]


@app.get('/api/users/{user_id}', response_model=UserOut)
def read_user(user_id: UserId):
    return get_user(user_id)


@app.put('/api/users/{user_id}', response_model=UserOut)
def update_user(user_id: UserId, user: User):
    get_user(user_id)
    ensure_unique_email(user.email, user_id)
    saved = UserOut(id=user_id, **user.model_dump())
    users[user_id] = saved
    return saved


@app.delete('/api/users/{user_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: UserId):
    get_user(user_id)
    del users[user_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.api_route('/debug', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH'])
async def debug(request: Request):
    body = await request.body()
    return {'method': request.method, 'path': request.url.path, 'headers': dict(request.headers), 'body': body.decode()}
