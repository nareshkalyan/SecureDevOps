from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8)


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool

class Config:
        from_attributes = True

class UserLogin(BaseModel):
    username_or_email: str
    password: str