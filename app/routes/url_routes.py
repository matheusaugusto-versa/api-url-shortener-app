from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from app.models.url_models import URLInput
from app.service.url_shortener_service import URLShortenerService
from app.dependencies import get_current_user, get_url_service
import logging

router = APIRouter(prefix="/urls", tags=["URLs"])

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

@router.post("/shorten", status_code=status.HTTP_201_CREATED)
async def criar_url_encurtada(
    url_input: URLInput,
    usuario = Depends(get_current_user),
    url_service: URLShortenerService = Depends(get_url_service)
):
    """
    Cria uma nova URL encurtada

    Requer: Bearer token no header Authorization

    Body:
    - long_url (string): URL longa a ser encurtada
    - expiration_days (int, opcional): Dias até expiração (padrão: 30)
    """
    try:
        logger.info(f"[+] Criando URL encurtada para usuário: {usuario['username']}")
        resultado = url_service.criar_url_encurtada(
            url_input.long_url,
            usuario["username"],
            url_input.expiration_days
        )
        return {
            "short_id": resultado["id"],
            "long_url": resultado["long_url"],
            "expiration_time": resultado["expiration_time"],
            "access_count": resultado["access_count"],
            "active": resultado["active"]
        }
    except Exception as e:
        logger.error(f"[+] Erro ao criar URL: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao criar URL: {str(e)}"
        )

@router.get("/redirect/{short_id}")
async def recuperar_url(
    short_id: str,
    url_service: URLShortenerService = Depends(get_url_service)
):
    """
    Recupera a URL longa pelo ID curto e incrementa o contador de acessos
    (Não requer autenticação - URLs públicas)

    Path:
    - short_id (string): ID curto da URL
    """
    try:
        url_data = url_service.recuperar_por_id(short_id)
        if not url_data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="URL não encontrada ou foi deletada"
            )
        logger.info(f"[+] Redirecionando para URL longa: {url_data['long_url']}")
        return RedirectResponse(
            url=url_data["long_url"],
            status_code=status.HTTP_301_MOVED_PERMANENTLY
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao recuperar URL: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao recuperar URL: {str(e)}"
        )

@router.get("/my-urls")
async def listar_urls_do_usuario(
    usuario = Depends(get_current_user),
    url_service: URLShortenerService = Depends(get_url_service)
):
    """
    Lista todas as URLs ativas do usuário autenticado

    Requer: Bearer token no header Authorization
    """
    try:
        urls = url_service.recuperar_todas_ativas_do_usuario(usuario["username"])
        logger.info(f"[+] Listando URLs ativas para usuário: {usuario['username']}")
        return {
            "total": len(urls),
            "status": "ativas",
            "urls": [
                {
                    "id": url["id"],
                    "long_url": url["long_url"],
                    "access_count": url["access_count"],
                    "expiration_time": url["expiration_time"],
                    "created_at": url["created_at"],
                    "active": url["active"]
                }
                for url in urls
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao listar URLs: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao listar URLs: {str(e)}"
        )

@router.get("/my-urls/deleted")
async def listar_urls_deletadas_do_usuario(
    usuario = Depends(get_current_user),
    url_service: URLShortenerService = Depends(get_url_service)
):
    """
    Lista todas as URLs deletadas do usuário autenticado

    Requer: Bearer token no header Authorization
    """
    try:
        urls = url_service.recuperar_todas_deletadas_do_usuario(usuario["username"])
        logger.info(f"[+] Listando URLs deletadas para usuário: {usuario['username']}")
        return {
            "total": len(urls),
            "status": "deletadas",
            "urls": [
                {
                    "id": url["id"],
                    "long_url": url["long_url"],
                    "access_count": url["access_count"],
                    "expiration_time": url["expiration_time"],
                    "created_at": url["created_at"],
                    "deleted_at": url.get("deleted_at"),
                    "active": url["active"]
                }
                for url in urls
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao listar URLs deletadas: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao listar URLs deletadas: {str(e)}"
        )

@router.put("/update/{short_id}")
async def atualizar_url(
    short_id: str,
    url_input: URLInput,
    usuario = Depends(get_current_user),
    url_service: URLShortenerService = Depends(get_url_service)
):
    """
    Atualiza a URL longa de um registro existente
    (Apenas URLs ativas do usuário autenticado)

    Requer: Bearer token no header Authorization

    Path:
    - short_id (string): ID curto da URL

    Body:
    - long_url (string): Nova URL longa
    """
    try:
        sucesso = url_service.atualizar_url(
            short_id,
            url_input.long_url,
            usuario["username"]
        )
        logger.info(f"[+] Atualizando URL {short_id} para usuário: {usuario['username']}")
        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="URL não encontrada, foi deletada ou não pertence a você"
            )
        return {"message": "URL atualizada com sucesso", "short_id": short_id}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao atualizar URL: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao atualizar URL: {str(e)}"
        )

@router.delete("/delete/{short_id}")
async def deletar_url(
    short_id: str,
    usuario = Depends(get_current_user),
    url_service: URLShortenerService = Depends(get_url_service)
):
    """
    Deleta logicamente uma URL encurtada
    (Marca como inativa, não remove do banco)

    Requer: Bearer token no header Authorization

    Path:
    - short_id (string): ID curto da URL
    """
    try:
        sucesso = url_service.deletar_url(short_id, usuario["username"])
        logger.info(f"[+] Deletando URL {short_id} para usuário: {usuario['username']}")
        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="URL não encontrada, já foi deletada ou não pertence a você"
            )
        return {
            "message": "URL deletada logicamente com sucesso",
            "short_id": short_id,
            "note": "A URL foi marcada como inativa e pode ser restaurada"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao deletar URL: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao deletar URL: {str(e)}"
        )

@router.post("/restore/{short_id}")
async def restaurar_url(
    short_id: str,
    usuario = Depends(get_current_user),
    url_service: URLShortenerService = Depends(get_url_service)
):
    """
    Restaura uma URL deletada logicamente

    Requer: Bearer token no header Authorization

    Path:
    - short_id (string): ID curto da URL
    """
    try:
        sucesso = url_service.restaurar_url(short_id, usuario["username"])
        logger.info(f"[+] Restaurando URL {short_id} para usuário: {usuario['username']}")
        if not sucesso:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="URL não encontrada, já está ativa ou não pertence a você"
            )
        return {
            "message": "URL restaurada com sucesso",
            "short_id": short_id
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[+] Erro ao restaurar URL: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao restaurar URL: {str(e)}"
        )
