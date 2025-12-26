from fastapi import APIRouter, HTTPException, status, Depends, Request
from app.models.user_models import UserRegister, UserLogin, UserResponse
from app.models.token_models import TokenResponse, TokenRefresh
from app.service.auth_service import AuthService
from app.service.user_service import UserService
from app.dependencies import get_current_user, get_user_service
from datetime import timedelta
from app.config import settings
import logging


logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Autenticação"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def registrar_usuario(
    user_data: UserRegister,
    user_service: UserService = Depends(get_user_service)
):
    """
    Registra um novo usuário

    Body:
    - username (string): Nome de usuário único
    - email (string): Email único
    - password (string): Senha
    """
    try:
        logger.info(f"[+] Tentando registrar usuário: {user_data.username}")

        # Verifica se username já existe
        if user_service.buscar_usuario_por_username(user_data.username):
            logger.warning(f"[+] Username já existe: {user_data.username}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username já existe"
            )

        # Verifica se email já existe
        if user_service.buscar_usuario_por_email(user_data.email):
            logger.warning(f"[+] Email já existe: {user_data.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email já existe"
            )

        # Cria o usuário
        usuario = user_service.criar_usuario(
            user_data.username,
            user_data.email,
            user_data.password
        )

        if not usuario:
            logger.error(f"[+] Erro ao criar usuário: {user_data.username}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Erro ao criar usuário"
            )

        logger.info(f"[+] Usuário criado com sucesso: {user_data.username}")

        return {
            "username": usuario["username"],
            "email": usuario["email"],
            "created_at": usuario["created_at"]
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao registrar usuário: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao registrar usuário: {str(e)}"
        )

@router.post("/login", response_model=TokenResponse)
async def login(
    user_data: UserLogin,
    user_service: UserService = Depends(get_user_service)
):
    """
    Faz login e retorna tokens JWT

    Body:
    - username (string): Nome de usuário
    - password (string): Senha
    """
    try:
        logger.info(f"[+] Tentando fazer login: {user_data.username}")
        logger.debug(f"--> Username: {user_data.username}, Password length: {len(user_data.password)}")

        # Valida as credenciais
        usuario = user_service.validar_credenciais(
            user_data.username,
            user_data.password
        )

        if not usuario:
            logger.warning(f"[+] Credenciais inválidas para: {user_data.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Username ou senha incorretos"
            )

        logger.info(f"[+] Credenciais validadas para: {user_data.username}")

        # Cria os tokens
        access_token_expires = timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
        access_token = AuthService.create_access_token(
            data={"sub": usuario["username"]},
            expires_delta=access_token_expires
        )

        refresh_token = AuthService.create_refresh_token(
            data={"sub": usuario["username"]}
        )

        expires_in = AuthService.get_token_expiry_time()

        logger.info(f"[+] Tokens criados para: {usuario['username']}")

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": expires_in
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao fazer login: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao fazer login: {str(e)}"
        )

@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    token_data: TokenRefresh,
    user_service: UserService = Depends(get_user_service)
):
    """
    Renova o access token usando o refresh token

    Body:
    - refresh_token (string): Token de refresh
    """
    try:
        logger.info("[+] Tentando renovar token")

        # Verifica o refresh token
        payload = AuthService.verify_token(token_data.refresh_token)

        if payload is None:
            logger.warning("[+] Refresh token inválido ou expirado")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token inválido ou expirado"
            )

        # Verifica se é realmente um refresh token
        if payload.get("type") != "refresh":
            logger.warning("[+] Token não é um refresh token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido"
            )

        username: str = payload.get("sub")

        if username is None:
            logger.warning("[+] Username não encontrado no token")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido"
            )

        # Verifica se o usuário ainda existe
        usuario = user_service.buscar_usuario_por_username(username)

        if not usuario:
            logger.warning(f"[+] Usuário não encontrado: {username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuário não encontrado"
            )

        # Cria novo access token
        access_token_expires = timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
        new_access_token = AuthService.create_access_token(
            data={"sub": username},
            expires_delta=access_token_expires
        )

        # Cria novo refresh token
        new_refresh_token = AuthService.create_refresh_token(
            data={"sub": username}
        )

        expires_in = AuthService.get_token_expiry_time()

        logger.info(f"[+] Token renovado para: {username}")

        return {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "bearer",
            "expires_in": expires_in
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao renovar token: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao renovar token: {str(e)}"
        )

@router.get("/me", response_model=UserResponse)
async def obter_usuario_atual(usuario = Depends(get_current_user)):
    """
    Retorna os dados do usuário autenticado

    Requer: Bearer token no header Authorization
    """
    try:
        logger.info(f"[+] Obtendo dados do usuário: {usuario['username']}")

        return {
            "username": usuario["username"],
            "email": usuario["email"],
            "created_at": usuario.get("created_at")
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao obter dados do usuário: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao obter dados do usuário: {str(e)}"
        )
