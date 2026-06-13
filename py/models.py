from pydantic import BaseModel, field_validator
from typing import Optional

# User models

class UserRegister(BaseModel):
    username: str
    email: str
    password: str

    @field_validator("password")
    def validate_password(cls, value):
        if len(value) < 6:
            raise ValueError("Password must be at least 6 characters")
        if len(value) > 72:
            raise ValueError("Password cannot exceed 72 characters")
        return value

class UserLogin(BaseModel):
    username: str
    password: str

# Post model
class Post(BaseModel):
    title: str
    content: str

# Token model
class Token(BaseModel):
    access_token: str
    token_type: str