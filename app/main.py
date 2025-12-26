from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Optional
from app.service.url_shortener_service import URLShortenerService
from app.service.user_service import UserService
from app.routes.auth_routes import router as auth_router
from app.routes.url_routes import router as url_router
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gerencia o ciclo de vida da aplicação
    Startup: Cria as conexões com MongoDB
    Shutdown: Fecha as conexões
    """
    logger.info("=" * 60)
    logger.info("[+] Iniciando aplicação...")
    logger.info("=" * 60)

    try:
        # Cria as instâncias dos serviços e armazena no app.state
        app.state.url_service = URLShortenerService()
        app.state.user_service = UserService()
        logger.info("\n[+] Aplicação iniciada com sucesso!")
        logger.info("=" * 60 + "\n")
    except Exception as e:
        logger.error(f"\n[+] Erro ao inicializar aplicação: {e}")
        logger.error("=" * 60 + "\n")
        raise

    yield

    # SHUTDOWN
    logger.info("\n" + "=" * 60)
    logger.info("[-] Encerrando aplicação...")
    logger.info("=" * 60)

    try:
        app.state.url_service.fechar_conexao()
        app.state.user_service.fechar_conexao()
        logger.info("[+] Aplicação encerrada com sucesso!")
        logger.info("=" * 60 + "\n")
    except Exception as e:
        logger.error(f"[+] Erro ao encerrar aplicação: {e}")
        logger.error("=" * 60 + "\n")


app = FastAPI(
    title="URL Shortener API",
    description="API para encurtar URLs com autenticação JWT",
    version="3.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, especifique os domínios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(url_router)

@app.get("/")
async def root():
    """Rota raiz da API"""
    return {
        "message": "Bem-vindo à API de Encurtador de URLs com Autenticação JWT",
        "version": "3.0.0",
        "endpoints": {
            "Autenticação": {
                "POST /auth/register": "Registrar novo usuário",
                "POST /auth/login": "Fazer login e obter tokens",
                "POST /auth/refresh": "Renovar access token",
                "GET /auth/me": "Obter dados do usuário autenticado"
            },
            "URLs": {
                "POST /urls/shorten": "Criar URL encurtada (requer autenticação)",
                "GET /urls/redirect/{short_id}": "Recuperar URL longa (público)",
                "GET /urls/my-urls": "Listar URLs ativas do usuário (requer autenticação)",
                "GET /urls/my-urls/deleted": "Listar URLs deletadas do usuário (requer autenticação)",
                "PUT /urls/update/{short_id}": "Atualizar URL (requer autenticação)",
                "DELETE /urls/delete/{short_id}": "Deletar URL logicamente (requer autenticação)",
                "POST /urls/restore/{short_id}": "Restaurar URL deletada (requer autenticação)"
            }
        }
    }

@app.get("/health")
async def health_check(request):
    """Verificar saúde da aplicação"""
    try:
        db_status = request.app.state.url_service.client.admin.command('ping')
        if db_status.get("ok") != 1:
            return {
                "message": "Problema na conexão com o banco de dados"
            }
    except Exception as e:
        logger.error(f"[+] Erro ao verificar saúde da aplicação: {e}")
        return {
            "message": "Problema na conexão com o banco de dados",
            "error": str(e)
        }
    
    return {
        "message": "Aplicação está funcionando corretamente"
    }
