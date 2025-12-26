from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.service.auth_service import AuthService
from app.service.user_service import UserService
from app.service.url_shortener_service import URLShortenerService

security = HTTPBearer()

def get_user_service(request: Request) -> UserService:
    """
    Obtém a instância global de UserService da aplicação.
    """
    return request.app.state.user_service

def get_url_service(request: Request) -> URLShortenerService:
    """
    Obtém a instância global de URLShortenerService da aplicação.
    """
    return request.app.state.url_service

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    user_service: UserService = Depends(get_user_service)
):
    """
    Dependência para validar o token JWT e retornar o usuário atual
    """
    token = credentials.credentials

    # Verifica o token
    payload = AuthService.verify_token(token)

    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verifica se é um token de refresh (não deve ser usado como access token)
    if payload.get("type") == "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token não pode ser usado como access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username: str = payload.get("sub")

    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Busca o usuário no banco
    usuario = user_service.buscar_usuario_por_username(username)

    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário não encontrado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return usuario
