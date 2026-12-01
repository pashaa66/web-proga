import re
from pydantic import BaseModel, ConfigDict, Field, field_validator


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
