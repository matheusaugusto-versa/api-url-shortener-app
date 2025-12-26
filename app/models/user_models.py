from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class UserRegister(BaseModel):
    """Modelo para registro de usuário"""
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)

    class Config:
        json_schema_extra = {
            "example": {
                "username": "joao_silva",
                "email": "joao@example.com",
                "password": "senha123"
            }
        }

class UserLogin(BaseModel):
    """Modelo para login"""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)

    class Config:
        json_schema_extra = {
            "example": {
                "username": "joao_silva",
                "password": "senha123"
            }
        }

class UserResponse(BaseModel):
    """Modelo para resposta de usuário"""
    id: Optional[str] = None
    username: str
    email: str
    created_at: Optional[datetime] = None
