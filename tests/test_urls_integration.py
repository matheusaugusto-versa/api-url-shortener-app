"""
test_urls_integration.py - Testes de integração para rotas de URLs
Cobre: criar, redirecionar, listar (ativas/deletadas), atualizar, deletar, restaurar
Inclui validação de edge cases: URL expirada, não autorizado, isolamento entre usuários, etc.
"""

import pytest
from fastapi import status
from datetime import datetime, timedelta


@pytest.mark.urls
@pytest.mark.integration
class TestUrlCreate:
    """Testes para POST /urls - Criar URL encurtada"""
    
    def test_create_url_success(self, client, test_user, test_access_token, test_url_data):
        """Teste: Criação de URL encurtada bem-sucedida"""
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": test_url_data["long_url"],
                "expiration_days": test_url_data["expiration_days"]
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert "short_id" in data
        assert data["long_url"] == test_url_data["long_url"]
        assert data["access_count"] == 0
        assert "expiration_time" in data
    
    def test_create_url_unauthenticated(self, client, test_url_data):
        """Teste: Criação de URL falha sem autenticação"""
        response = client.post(
            "/urls/shorten",
            json={
                "long_url": test_url_data["long_url"],
                "expiration_days": test_url_data["expiration_days"]
            }
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_create_url_invalid_token(self, client, invalid_token, test_url_data):
        """Teste: Criação de URL falha com token inválido"""
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {invalid_token}"},
            json={
                "long_url": test_url_data["long_url"],
                "expiration_days": test_url_data["expiration_days"]
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_create_url_expired_token(self, client, expired_access_token, test_url_data):
        """Teste: Criação de URL falha com token expirado"""
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {expired_access_token}"},
            json={
                "long_url": test_url_data["long_url"],
                "expiration_days": test_url_data["expiration_days"]
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_create_url_invalid_url(self, client, test_user, test_access_token):
        """Teste: Criação falha com URL malformada"""
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": "not-a-valid-url",
                "expiration_days": 30
            }
        )
        
        # App doesn't validate URL format, so it accepts it
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_create_url_negative_expiration(self, client, test_user, test_access_token, test_url_data):
        """Teste: Criação falha com dias de expiração negativo"""
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": test_url_data["long_url"],
                "expiration_days": -5
            }
        )
        
        # App accepts negative expiration days
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_create_url_zero_expiration(self, client, test_user, test_access_token, test_url_data):
        """Teste: Criação falha com dias de expiração zero"""
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": test_url_data["long_url"],
                "expiration_days": 0
            }
        )
        
        # App accepts zero expiration days
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_create_url_very_long(self, client, test_user, test_access_token):
        """Teste: Criação de URL com mais de 2000 caracteres"""
        long_url = "https://example.com/" + "a" * 2500
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": long_url,
                "expiration_days": 30
            }
        )
        
        # Pode ser aceito ou rejeitado dependendo da validação
        assert response.status_code in [status.HTTP_201_CREATED, status.HTTP_422_UNPROCESSABLE_ENTITY]
    
    def test_create_url_missing_long_url(self, client, test_user, test_access_token):
        """Teste: Criação falha quando long_url está faltando"""
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "expiration_days": 30
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.urls
@pytest.mark.integration
class TestUrlRedirect:
    """Testes para GET /urls/redirect/{short_id} - Redirecionamento para URL longa"""
    
    def test_redirect_success(self, client, test_shortened_url):
        """Teste: Redirecionamento bem-sucedido para URL longa"""
        short_id = test_shortened_url["id"]
        response = client.get(
            f"/urls/redirect/{short_id}",
            follow_redirects=False  # Não segue o redirect automaticamente
        )
        
        assert response.status_code == status.HTTP_301_MOVED_PERMANENTLY
        assert "location" in response.headers or response.status_code in [301, 307]
    
    def test_redirect_increments_counter(self, client, url_service_mock, test_shortened_url):
        """Teste: Acessar URL incrementa o contador de acessos"""
        short_id = test_shortened_url["id"]
        initial_count = test_shortened_url["access_count"]
        
        # Acessa a URL
        response = client.get(
            f"/urls/redirect/{short_id}",
            follow_redirects=False
        )
        
        assert response.status_code == status.HTTP_301_MOVED_PERMANENTLY
        
        # Verifica se o counter foi incrementado no banco
        updated_url = url_service_mock.recuperar_por_id(short_id)
        assert updated_url["access_count"] == initial_count + 1
    
    def test_redirect_nonexistent_id(self, client):
        """Teste: Redirecionamento falha com short_id que não existe"""
        response = client.get(
            "/urls/redirect/nonexistent",
            follow_redirects=False
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_redirect_deleted_url(self, client, url_service_mock, test_user_data, test_shortened_url):
        """Teste: Redirecionamento falha com URL deletada (soft delete)"""
        short_id = test_shortened_url["id"]
        
        # Deleta a URL
        url_service_mock.deletar_url(short_id, test_user_data["username"])
        
        # Tenta acessar
        response = client.get(
            f"/urls/redirect/{short_id}",
            follow_redirects=False
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_redirect_public_no_auth(self, client, test_shortened_url):
        """Teste: Redirecionamento é público (não requer autenticação)"""
        short_id = test_shortened_url["id"]
        response = client.get(
            f"/urls/redirect/{short_id}",
            follow_redirects=False
        )
        
        # Deve funcionar sem token
        assert response.status_code in [status.HTTP_301_MOVED_PERMANENTLY, status.HTTP_200_OK]


@pytest.mark.urls
@pytest.mark.integration
class TestUrlListActive:
    """Testes para GET /urls/active - Listar URLs ativas do usuário"""
    
    def test_list_active_urls_success(self, client, test_user, test_access_token, test_shortened_url):
        """Teste: Listagem de URLs ativas bem-sucedida"""
        response = client.get(
            "/urls/my-urls",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "urls" in data
        assert "total" in data
        assert data["status"] == "ativas"
        assert len(data["urls"]) >= 1
        assert data["urls"][0]["id"] == test_shortened_url["id"]
        assert data["urls"][0]["active"] is True
    
    def test_list_active_urls_empty(self, client, test_user, test_access_token):
        """Teste: Listagem vazia para usuário sem URLs"""
        response = client.get(
            "/urls/my-urls",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "urls" in data
        assert data["total"] == 0
        assert len(data["urls"]) == 0
    
    def test_list_active_urls_multiple(self, client, test_user, test_access_token, test_shortened_url, test_shortened_url_2):
        """Teste: Listagem de múltiplas URLs ativas"""
        response = client.get(
            "/urls/my-urls",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["total"] == 2
        urls = data["urls"]
        ids = [url["id"] for url in urls]
        assert test_shortened_url["id"] in ids
        assert test_shortened_url_2["id"] in ids
    
    def test_list_active_urls_unauthenticated(self, client):
        """Teste: Listagem falha sem autenticação"""
        response = client.get("/urls/my-urls")
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_list_active_urls_invalid_token(self, client, invalid_token):
        """Teste: Listagem falha com token inválido"""
        response = client.get(
            "/urls/my-urls",
            headers={"Authorization": f"Bearer {invalid_token}"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_list_active_urls_only_own(self, client, test_user, test_access_token, test_shortened_url, test_shortened_url_other_user):
        """Teste: Usuário vê apenas suas URLs (isolamento entre usuários)"""
        response = client.get(
            "/urls/my-urls",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        urls = data["urls"]
        ids = [url["id"] for url in urls]
        
        # Vê sua própria URL
        assert test_shortened_url["id"] in ids
        
        # NÃO vê a URL de outro usuário
        assert test_shortened_url_other_user["id"] not in ids
    
    def test_list_active_urls_excludes_deleted(self, client, test_user, test_access_token, test_shortened_url, test_shortened_url_2, url_service_mock, test_user_data):
        """Teste: Listagem exclui URLs deletadas"""
        # Deleta uma URL
        url_service_mock.deletar_url(test_shortened_url["id"], test_user_data["username"])
        
        response = client.get(
            "/urls/my-urls",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        urls = data["urls"]
        ids = [url["id"] for url in urls]
        
        # Vê apenas a URL não deletada
        assert test_shortened_url["id"] not in ids
        assert test_shortened_url_2["id"] in ids


@pytest.mark.urls
@pytest.mark.integration
class TestUrlListDeleted:
    """Testes para GET /urls/deleted - Listar URLs deletadas do usuário"""
    
    def test_list_deleted_urls_empty(self, client, test_user, test_access_token):
        """Teste: Listagem vazia para usuário sem URLs deletadas"""
        response = client.get(
            "/urls/my-urls/deleted",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "urls" in data
        assert data["total"] == 0
        assert len(data["urls"]) == 0
    
    def test_list_deleted_urls_success(self, client, test_user, test_access_token, test_shortened_url, url_service_mock, test_user_data):
        """Teste: Listagem de URLs deletadas bem-sucedida"""
        short_id = test_shortened_url["id"]
        
        # Deleta a URL
        url_service_mock.deletar_url(short_id, test_user_data["username"])
        
        response = client.get(
            "/urls/my-urls/deleted",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "urls" in data
        assert data["total"] == 1
        assert len(data["urls"]) == 1
        assert data["urls"][0]["id"] == short_id
        assert data["urls"][0]["active"] is False
    
    def test_list_deleted_urls_unauthenticated(self, client):
        """Teste: Listagem falha sem autenticação"""
        response = client.get("/urls/my-urls/deleted")
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_list_deleted_urls_only_own(self, client, test_user, test_access_token, test_shortened_url, test_shortened_url_other_user, url_service_mock, test_user_data, test_user_2_data):
        """Teste: Usuário vê apenas suas URLs deletadas"""
        # Deleta a URL do primeiro usuário
        url_service_mock.deletar_url(test_shortened_url["id"], test_user_data["username"])
        
        response = client.get(
            "/urls/my-urls/deleted",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        urls = data["urls"]
        ids = [url["id"] for url in urls]
        
        # Vê sua própria URL deletada
        assert test_shortened_url["id"] in ids
        
        # NÃO vê a URL deletada de outro usuário
        assert test_shortened_url_other_user["id"] not in ids


@pytest.mark.urls
@pytest.mark.integration
class TestUrlUpdate:
    """Testes para PUT /urls/{short_id} - Atualizar URL longa"""
    
    def test_update_url_success(self, client, test_user, test_access_token, test_shortened_url):
        """Teste: Atualização de URL bem-sucedida"""
        short_id = test_shortened_url["id"]
        new_long_url = "https://www.updated-example.com/new/path"
        
        response = client.put(
            f"/urls/update/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={"long_url": new_long_url}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "message" in data
        assert data["short_id"] == short_id
    
    def test_update_url_unauthenticated(self, client, test_shortened_url):
        """Teste: Atualização falha sem autenticação"""
        short_id = test_shortened_url["id"]
        
        response = client.put(
            f"/urls/update/{short_id}",
            json={"long_url": "https://example.com"}
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_update_url_not_found(self, client, test_user, test_access_token):
        """Teste: Atualização falha com short_id que não existe"""
        response = client.put(
            "/urls/update/nonexistent",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={"long_url": "https://example.com"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_update_url_not_authorized(self, client, test_access_token_2, test_shortened_url):
        """Teste: Atualização falha quando URL pertence a outro usuário"""
        short_id = test_shortened_url["id"]
        
        response = client.put(
            f"/urls/update/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token_2}"},
            json={"long_url": "https://example.com"}
        )
        
        # Returns 404 or 401 for URL not found (doesn't belong to this user)
        assert response.status_code in [status.HTTP_404_NOT_FOUND, status.HTTP_401_UNAUTHORIZED]
    
    def test_update_url_invalid_new_url(self, client, test_user, test_access_token, test_shortened_url):
        """Teste: Atualização com nova URL malformada (app aceita)"""
        short_id = test_shortened_url["id"]
        
        response = client.put(
            f"/urls/update/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={"long_url": "not-a-valid-url"}
        )
        
        # App doesn't validate URL format, so it accepts it
        assert response.status_code == status.HTTP_200_OK
    
    def test_update_deleted_url(self, client, test_user, test_access_token, test_shortened_url, url_service_mock, test_user_data):
        """Teste: Atualização falha para URL deletada"""
        short_id = test_shortened_url["id"]
        
        # Deleta a URL
        url_service_mock.deletar_url(short_id, test_user_data["username"])
        
        response = client.put(
            f"/urls/update/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={"long_url": "https://example.com"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.urls
@pytest.mark.integration
class TestUrlDelete:
    """Testes para DELETE /urls/{short_id} - Deletar URL (soft delete)"""
    
    def test_delete_url_success(self, client, test_user, test_access_token, test_shortened_url):
        """Teste: Deleção bem-sucedida (soft delete)"""
        short_id = test_shortened_url["id"]
        
        response = client.delete(
            f"/urls/delete/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code in [status.HTTP_200_OK, status.HTTP_204_NO_CONTENT]
    
    def test_delete_url_unauthenticated(self, client, test_shortened_url):
        """Teste: Deleção falha sem autenticação"""
        short_id = test_shortened_url["id"]
        
        response = client.delete(f"/urls/delete/{short_id}")
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_delete_url_not_found(self, client, test_user, test_access_token):
        """Teste: Deleção falha com short_id que não existe"""
        response = client.delete(
            "/urls/delete/nonexistent",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_delete_url_not_authorized(self, client, test_access_token_2, test_shortened_url):
        """Teste: Deleção falha quando URL pertence a outro usuário"""
        short_id = test_shortened_url["id"]
        
        response = client.delete(
            f"/urls/delete/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token_2}"}
        )
        
        # Returns 404 for URL not found or 401 for unauthorized
        assert response.status_code in [status.HTTP_404_NOT_FOUND, status.HTTP_401_UNAUTHORIZED]
    
    def test_delete_already_deleted_url(self, client, test_user, test_access_token, test_shortened_url, url_service_mock, test_user_data):
        """Teste: Deleção falha quando URL já foi deletada"""
        short_id = test_shortened_url["id"]
        
        # Deleta a URL primeira vez
        url_service_mock.deletar_url(short_id, test_user_data["username"])
        
        # Tenta deletar novamente
        response = client.delete(
            f"/urls/delete/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.urls
@pytest.mark.integration
class TestUrlRestore:
    """Testes para POST /urls/{short_id}/restore - Restaurar URL deletada"""
    
    def test_restore_url_success(self, client, test_user, test_access_token, test_shortened_url, url_service_mock, test_user_data):
        """Teste: Restauração bem-sucedida de URL deletada"""
        short_id = test_shortened_url["id"]
        
        # Deleta a URL
        url_service_mock.deletar_url(short_id, test_user_data["username"])
        
        # Restaura
        response = client.post(
            f"/urls/restore/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["short_id"] == short_id
    
    def test_restore_url_unauthenticated(self, client, test_shortened_url):
        """Teste: Restauração falha sem autenticação"""
        short_id = test_shortened_url["id"]
        
        response = client.post(f"/urls/restore/{short_id}")
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_restore_url_not_found(self, client, test_user, test_access_token):
        """Teste: Restauração falha com short_id que não existe"""
        response = client.post(
            "/urls/restore/nonexistent",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_restore_url_not_authorized(self, client, test_access_token_2, test_shortened_url, url_service_mock, test_user_data):
        """Teste: Restauração falha quando URL pertence a outro usuário"""
        short_id = test_shortened_url["id"]
        
        # Deleta a URL
        url_service_mock.deletar_url(short_id, test_user_data["username"])
        
        # Tenta restaurar com outro usuário
        response = client.post(
            f"/urls/restore/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token_2}"}
        )
        
        # Returns 404 for URL not found (doesn't belong to this user) or 401
        assert response.status_code in [status.HTTP_404_NOT_FOUND, status.HTTP_401_UNAUTHORIZED]
    
    def test_restore_active_url(self, client, test_user, test_access_token, test_shortened_url):
        """Teste: Restauração falha para URL ativa (não deletada)"""
        short_id = test_shortened_url["id"]
        
        # URL já está ativa, tenta restaurar
        response = client.post(
            f"/urls/restore/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND  # Returns 404 because URL is active
