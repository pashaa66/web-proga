import pytest
from fastapi.testclient import TestClient
from app.main import app, get_service
from app.models import User, UserOut


class FakeService:
    def __init__(self):
        self.users = {}
        self.next_id = 1

    def list_users(self):
        return list(self.users.values())

    def create_user(self, user):
        if any(item.email == user.email for item in self.users.values()):
            from fastapi import HTTPException
            raise HTTPException(409, 'Email is already registered')
        saved = UserOut(id=self.next_id, **user.model_dump())
        self.users[self.next_id] = saved
        self.next_id += 1
        return saved

    def get_user(self, user_id):
        if user_id not in self.users:
            from fastapi import HTTPException
            raise HTTPException(404, 'User not found')
        return self.users[user_id]

    def update_user(self, user_id, user):
        self.get_user(user_id)
        saved = UserOut(id=user_id, **user.model_dump())
        self.users[user_id] = saved
        return saved

    def delete_user(self, user_id):
        self.get_user(user_id)
        del self.users[user_id]


@pytest.fixture
def client():
    service = FakeService()
    app.dependency_overrides[get_service] = lambda: service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_crud_scenario(client):
    payload = {'name': 'Alice', 'email': 'ALICE@example.com'}
    created = client.post('/api/users', json=payload)
    assert created.status_code == 201
    assert created.json()['email'] == 'alice@example.com'
    user_id = created.json()['id']
    assert client.get(f'/api/users/{user_id}').status_code == 200
    updated = client.put(f'/api/users/{user_id}', json={'name': 'Alicia', 'email': 'a@example.com'})
    assert updated.status_code == 200
    assert client.delete(f'/api/users/{user_id}').status_code == 204
    assert client.get(f'/api/users/{user_id}').status_code == 404


def test_validation_and_conflict(client):
    assert client.post('/api/users', json={'name': 'X', 'email': 'bad'}).status_code == 422
    client.post('/api/users', json={'name': 'Alice', 'email': 'a@example.com'})
    duplicate = client.post('/api/users', json={'name': 'Bob', 'email': 'A@EXAMPLE.COM'})
    assert duplicate.status_code == 409


def test_id_boundaries(client):
    assert client.get('/api/users/0').status_code == 422
    assert client.get('/api/users/999').status_code == 404
