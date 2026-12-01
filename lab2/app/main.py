import os
from itertools import count

from fastapi import FastAPI, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

app = FastAPI(title='Users CRUD API', version='2.0.0')
users: dict[int, 'UserOut'] = {}
user_ids = count(1)


class User(BaseModel):
    name: str = Field(min_length=1)
    email: str = Field(min_length=1)


class UserOut(User):
    id: int


def get_user(user_id: int) -> UserOut:
    user = users.get(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail='User not found')
    return user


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
    user_id = next(user_ids)
    saved = UserOut(id=user_id, **user.model_dump())
    users[user_id] = saved
    response.headers['Location'] = f'/api/users/{user_id}'
    return saved


@app.get('/api/users/{user_id}', response_model=UserOut, responses={404: {'description': 'User not found'}})
def read_user(user_id: int):
    return get_user(user_id)


@app.put('/api/users/{user_id}', response_model=UserOut, responses={404: {'description': 'User not found'}})
def update_user(user_id: int, user: User):
    get_user(user_id)
    saved = UserOut(id=user_id, **user.model_dump())
    users[user_id] = saved
    return saved


@app.delete('/api/users/{user_id}', status_code=status.HTTP_204_NO_CONTENT, responses={404: {'description': 'User not found'}})
def delete_user(user_id: int):
    get_user(user_id)
    del users[user_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.api_route('/debug', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH'])
async def debug(request: Request):
    body = await request.body()
    return {
        'method': request.method,
        'path': request.url.path,
        'headers': dict(request.headers),
        'body': body.decode(),
    }
