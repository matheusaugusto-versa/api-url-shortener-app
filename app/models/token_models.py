from pydantic import BaseModel


class TokenResponse(BaseModel):
    """Modelo para resposta de token"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

class TokenRefresh(BaseModel):
    """Modelo para refresh de token"""
    refresh_token: str

