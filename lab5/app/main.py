import logging
from typing import Annotated
import psycopg
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import Field
from starlette.exceptions import HTTPException as StarletteHTTPException
from .config import settings
from .models import User, UserOut
from .repository import UserRepository
from .service import UserService

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
logger = logging.getLogger('users-api')
app = FastAPI(title='Users CRUD API', version='4.0.0')


def get_connection():
    connection = psycopg.connect(settings.database_url)
    try:
        yield connection
    finally:
        connection.close()


def get_repository(connection=Depends(get_connection)):
    repository = UserRepository(connection)
    repository.init_schema()
    return repository


def get_service(repository=Depends(get_repository)):
    return UserService(repository)


def error(code: str, message: str, details=None):
    result = {'error': {'code': code, 'message': message}}
    if details is not None:
        result['error']['details'] = details
    return result


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [{'location': e['loc'], 'message': e['msg'], 'type': e['type']} for e in exc.errors()]
    return JSONResponse(status_code=422, content=jsonable_encoder(error('VALIDATION_ERROR', 'Request validation failed', details)))


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    code = 'NOT_FOUND' if exc.status_code == 404 else 'CONFLICT' if exc.status_code == 409 else 'HTTP_ERROR'
    return JSONResponse(status_code=exc.status_code, content=error(code, str(exc.detail)))


@app.get('/')
def root():
    return {'message': 'Hello from Docker!', 'db_host': settings.db_host}


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.get('/api/users', response_model=list[UserOut])
def list_users(service: UserService = Depends(get_service)):
    return service.list_users()


@app.post('/api/users', response_model=UserOut, status_code=201)
def create_user(user: User, response: Response, service: UserService = Depends(get_service)):
    saved = service.create_user(user)
    response.headers['Location'] = f'/api/users/{saved.id}'
    return saved


UserId = Annotated[int, Field(gt=0)]


@app.get('/api/users/{user_id}', response_model=UserOut)
def read_user(user_id: UserId, service: UserService = Depends(get_service)):
    return service.get_user(user_id)


@app.put('/api/users/{user_id}', response_model=UserOut)
def update_user(user_id: UserId, user: User, service: UserService = Depends(get_service)):
    return service.update_user(user_id, user)


@app.delete('/api/users/{user_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: UserId, service: UserService = Depends(get_service)):
    service.delete_user(user_id)
    return Response(status_code=204)
