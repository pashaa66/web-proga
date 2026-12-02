from fastapi import HTTPException
from psycopg import errors
from .models import User, UserOut
from .repository import UserRepository


class UserService:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    def list_users(self):
        return self.repository.list()

    def get_user(self, user_id: int) -> UserOut:
        user = self.repository.get(user_id)
        if user is None:
            raise HTTPException(404, 'User not found')
        return user

    def create_user(self, user: User) -> UserOut:
        try:
            return self.repository.create(user)
        except errors.UniqueViolation:
            self.repository.connection.rollback()
            raise HTTPException(409, 'Email is already registered')

    def update_user(self, user_id: int, user: User) -> UserOut:
        self.get_user(user_id)
        try:
            updated = self.repository.update(user_id, user)
            if updated is None:
                raise HTTPException(404, 'User not found')
            return updated
        except errors.UniqueViolation:
            self.repository.connection.rollback()
            raise HTTPException(409, 'Email is already registered')

    def delete_user(self, user_id: int):
        self.get_user(user_id)
        if not self.repository.delete(user_id):
            raise HTTPException(404, 'User not found')
