from unittest.mock import Mock
import pytest
from fastapi import HTTPException
from app.models import User, UserOut
from app.service import UserService


def user():
    return User(name='Alice', email='alice@example.com')


def test_create_delegates_to_repository():
    repo = Mock()
    repo.create.return_value = UserOut(id=1, **user().model_dump())
    result = UserService(repo).create_user(user())
    assert result.id == 1
    repo.create.assert_called_once_with(user())


def test_get_missing_raises_404():
    repo = Mock()
    repo.get.return_value = None
    with pytest.raises(HTTPException) as exc:
        UserService(repo).get_user(42)
    assert exc.value.status_code == 404


def test_update_checks_existing_user():
    repo = Mock()
    repo.get.return_value = None
    with pytest.raises(HTTPException) as exc:
        UserService(repo).update_user(42, user())
    assert exc.value.status_code == 404
    repo.update.assert_not_called()


def test_delete_returns_not_found_when_delete_fails():
    repo = Mock()
    repo.get.return_value = UserOut(id=1, **user().model_dump())
    repo.delete.return_value = False
    with pytest.raises(HTTPException) as exc:
        UserService(repo).delete_user(1)
    assert exc.value.status_code == 404
