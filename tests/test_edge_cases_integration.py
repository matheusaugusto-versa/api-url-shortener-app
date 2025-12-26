"""
test_edge_cases_integration.py - Testes de edge cases e cenários extremos
Cobre: tokens em expiração, URLs próximas de expirar, múltiplos usuários, 
limites de dados, concorrência simulada e comportamentos inesperados
"""

import pytest
from fastapi import status
from datetime import datetime, timedelta
from time import sleep


@pytest.mark.edge_cases
@pytest.mark.integration
class TestTokenEdgeCases:
    """Testes para edge cases relacionados a tokens JWT"""
    
    def test_token_at_boundary_valid(self, client, test_user):
        """Teste: Token com expiração em aproximadamente 1 segundo ainda é válido"""
        from app.service.auth_service import AuthService
        
        # Cria token com expiração em 2 segundos
        token_data = {"sub": test_user["username"]}
        token = AuthService.create_access_token(token_data, expires_delta=timedelta(seconds=2))
        
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_access_token_with_custom_expiry(self, client, test_user):
        """Teste: Token com duração customizada funciona corretamente"""
        from app.service.auth_service import AuthService
        
        token_data = {"sub": test_user["username"]}
        # Token válido por 1 hora
        token = AuthService.create_access_token(token_data, expires_delta=timedelta(hours=1))
        
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_token_missing_sub_claim(self, client):
        """Teste: Token sem 'sub' claim é rejeitado"""
        from app.service.auth_service import AuthService
        
        # Token sem subject/username
        token_data = {"exp": datetime.utcnow() + timedelta(hours=1)}
        token = AuthService.create_access_token(token_data)
        
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_refresh_token_return_format(self, client, test_user, test_refresh_token):
        """Teste: Refresh token retorna campos esperados corretamente"""
        response = client.post(
            "/auth/refresh",
            json={"refresh_token": test_refresh_token}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        # Valida campos obrigatórios
        assert "access_token" in data
        assert "token_type" in data
        assert "expires_in" in data
        
        # Valida tipos e valores
        assert isinstance(data["access_token"], str)
        assert data["token_type"] == "bearer"
        assert isinstance(data["expires_in"], int)
        assert data["expires_in"] > 0


@pytest.mark.edge_cases
@pytest.mark.integration
class TestUrlExpirationEdgeCases:
    """Testes para edge cases de expiração de URLs"""
    
    def test_url_expires_today(self, client, test_user, test_access_token, url_service_mock, test_user_data):
        """Teste: URL que expira hoje ainda funciona"""
        # Cria URL com expiração de 0 dias (mas ainda hoje)
        url_data = {
            "long_url": "https://example.com/expires-today",
            "expiration_days": 1  # Mínimo válido é 1 dia
        }
        
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json=url_data
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        created_url = response.json()
        
        # URL deve estar ativa
        assert created_url["active"] is True
        
        # Redirecionamento deve funcionar
        redirect_response = client.get(
            f"/urls/redirect/{created_url['short_id']}",
            follow_redirects=False
        )
        assert redirect_response.status_code == status.HTTP_301_MOVED_PERMANENTLY
    
    def test_url_with_long_expiration(self, client, test_user, test_access_token):
        """Teste: URL com expiração muito longa (365+ dias) funciona"""
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": "https://example.com/long-lived",
                "expiration_days": 365
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
    
    def test_url_access_preserves_counter_on_redirect(self, client, url_service_mock, test_shortened_url):
        """Teste: Contador de acesso aumenta mesmo com múltiplos acessos rápidos"""
        short_id = test_shortened_url["id"]
        initial_count = test_shortened_url["access_count"]
        
        # Acessa 5 vezes
        for _ in range(5):
            response = client.get(
                f"/urls/redirect/{short_id}",
                follow_redirects=False
            )
            assert response.status_code == status.HTTP_301_MOVED_PERMANENTLY
        
        # Verifica se todos os acessos foram contados
        updated_url = url_service_mock.recuperar_por_id(short_id)
        assert updated_url["access_count"] == initial_count + 5


@pytest.mark.edge_cases
@pytest.mark.integration
class TestDataLimitEdgeCases:
    """Testes para limites de tamanho de dados"""
    
    def test_username_exactly_3_chars(self, client):
        """Teste: Username com exatamente 3 caracteres (mínimo)"""
        response = client.post(
            "/auth/register",
            json={
                "username": "abc",
                "email": "abc@example.com",
                "password": "ValidPassword123"
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["username"] == "abc"
    
    def test_username_exactly_50_chars(self, client):
        """Teste: Username com exatamente 50 caracteres (máximo)"""
        username = "a" * 50
        response = client.post(
            "/auth/register",
            json={
                "username": username,
                "email": "test50@example.com",
                "password": "ValidPassword123"
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["username"] == username
    
    def test_email_with_special_chars(self, client):
        """Teste: Email com caracteres especiais válidos"""
        response = client.post(
            "/auth/register",
            json={
                "username": "testuser",
                "email": "test+tag@example.co.uk",
                "password": "ValidPassword123"
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["email"] == "test+tag@example.co.uk"
    
    def test_password_exactly_6_chars(self, client):
        """Teste: Senha com exatamente 6 caracteres (mínimo)"""
        response = client.post(
            "/auth/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "123456"  # Exatamente 6 caracteres
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_long_url_typical_length(self, client, test_user, test_access_token):
        """Teste: URL com comprimento típico muito longo"""
        long_url = "https://example.com/" + "path/" * 100 + "resource?query=value&foo=bar&baz=qux"
        
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": long_url,
                "expiration_days": 30
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["long_url"] == long_url
    
    def test_url_with_query_parameters(self, client, test_user, test_access_token):
        """Teste: URL com múltiplos parâmetros de query"""
        long_url = "https://example.com/search?q=python&sort=date&filter=recent&limit=10&page=1"
        
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": long_url,
                "expiration_days": 30
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["long_url"] == long_url
    
    def test_url_with_fragment(self, client, test_user, test_access_token):
        """Teste: URL com fragment/anchor"""
        long_url = "https://example.com/page#section-id"
        
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": long_url,
                "expiration_days": 30
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["long_url"] == long_url


@pytest.mark.edge_cases
@pytest.mark.isolation
class TestMultiUserIsolation:
    """Testes para isolamento de dados entre múltiplos usuários"""
    
    def test_user_cannot_see_other_users_active_urls(self, client, test_user, test_access_token, test_access_token_2, test_shortened_url, test_shortened_url_other_user):
        """Teste: Usuário 1 não vê URLs ativas do Usuário 2"""
        response = client.get(
            "/urls/my-urls",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        ids = [url["id"] for url in data["urls"]]
        
        # Vê sua URL
        assert test_shortened_url["id"] in ids
        
        # NÃO vê URL de outro usuário
        assert test_shortened_url_other_user["id"] not in ids
    
    def test_user_cannot_modify_other_users_urls(self, client, test_user_2, test_access_token_2, test_shortened_url):
        """Teste: Usuário 2 não pode atualizar URL do Usuário 1"""
        short_id = test_shortened_url["id"]
        
        response = client.put(
            f"/urls/update/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token_2}"},
            json={"long_url": "https://example.com/hacked"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_user_cannot_delete_other_users_urls(self, client, test_user_2, test_access_token_2, test_shortened_url):
        """Teste: Usuário 2 não pode deletar URL do Usuário 1"""
        short_id = test_shortened_url["id"]
        
        response = client.delete(
            f"/urls/delete/{short_id}",
            headers={"Authorization": f"Bearer {test_access_token_2}"}
        )
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_users_have_independent_deleted_lists(self, client, test_user, test_user_2, test_access_token, test_access_token_2, test_shortened_url, test_shortened_url_other_user, url_service_mock, test_user_data, test_user_2_data):
        """Teste: Lista de URLs deletadas é isolada por usuário"""
        # Usuário 1 deleta sua URL
        url_service_mock.deletar_url(test_shortened_url["id"], test_user_data["username"])
        
        # Usuário 1 vê sua URL deletada
        response1 = client.get(
            "/urls/my-urls/deleted",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        assert response1.status_code == status.HTTP_200_OK
        assert len(response1.json()["urls"]) == 1
        
        # Usuário 2 NÃO vê URL deletada do Usuário 1
        response2 = client.get(
            "/urls/my-urls/deleted",
            headers={"Authorization": f"Bearer {test_access_token_2}"}
        )
        assert response2.status_code == status.HTTP_200_OK
        assert len(response2.json()["urls"]) == 0
    
    def test_different_users_same_long_url(self, client, test_user, test_user_2, test_access_token, test_access_token_2, url_service_mock, test_user_data):
        """Teste: Dois usuários podem criar encurtadas para mesma URL longa"""
        same_long_url = "https://www.example.com/shared-resource"
        
        # Usuário 1 cria
        response1 = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": same_long_url,
                "expiration_days": 30
            }
        )
        assert response1.status_code == status.HTTP_201_CREATED
        id1 = response1.json()["short_id"]
        
        # Usuário 2 cria
        response2 = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token_2}"},
            json={
                "long_url": same_long_url,
                "expiration_days": 30
            }
        )
        assert response2.status_code == status.HTTP_201_CREATED
        id2 = response2.json()["short_id"]
        
        # IDs são diferentes
        assert id1 != id2
        
        # Ambos redirecionam para mesma URL
        response1_redirect = client.get(f"/urls/redirect/{id1}", follow_redirects=False)
        response2_redirect = client.get(f"/urls/redirect/{id2}", follow_redirects=False)
        
        assert response1_redirect.status_code == status.HTTP_301_MOVED_PERMANENTLY
        assert response2_redirect.status_code == status.HTTP_301_MOVED_PERMANENTLY


@pytest.mark.edge_cases
@pytest.mark.integration
class TestConcurrencySimulation:
    """Testes para simular comportamentos de concorrência"""
    
    def test_multiple_accesses_increment_counter(self, client, url_service_mock, test_shortened_url):
        """Teste: Múltiplos acessos seguidos incrementam contador corretamente"""
        short_id = test_shortened_url["id"]
        initial_count = test_shortened_url["access_count"]
        num_accesses = 10
        
        for i in range(num_accesses):
            response = client.get(
                f"/urls/redirect/{short_id}",
                follow_redirects=False
            )
            assert response.status_code == status.HTTP_301_MOVED_PERMANENTLY
        
        # Verifica se todos foram contados
        final_url = url_service_mock.recuperar_por_id(short_id)
        assert final_url["access_count"] == initial_count + num_accesses
    
    def test_concurrent_url_creation_isolation(self, client, test_user, test_access_token, test_user_2, test_access_token_2):
        """Teste: Duas criações simultâneas de URLs (para usuários diferentes) funcionam"""
        urls = []
        
        # Usuário 1 cria URL
        response1 = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": "https://example.com/user1-url",
                "expiration_days": 30
            }
        )
        assert response1.status_code == status.HTTP_201_CREATED
        urls.append(response1.json()["short_id"])
        
        # Usuário 2 cria URL
        response2 = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token_2}"},
            json={
                "long_url": "https://example.com/user2-url",
                "expiration_days": 30
            }
        )
        assert response2.status_code == status.HTTP_201_CREATED
        urls.append(response2.json()["short_id"])
        
        # IDs são diferentes
        assert urls[0] != urls[1]
    
    def test_list_returns_consistent_state(self, client, test_user, test_access_token, test_shortened_url, test_shortened_url_2):
        """Teste: Listagem retorna estado consistente"""
        response1 = client.get(
            "/urls/my-urls",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        response2 = client.get(
            "/urls/my-urls",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        # Ambas as requisições retornam mesma quantidade de URLs
        assert response1.status_code == status.HTTP_200_OK
        assert response2.status_code == status.HTTP_200_OK
        assert len(response1.json()["urls"]) == len(response2.json()["urls"]) == 2


@pytest.mark.edge_cases
@pytest.mark.integration
class TestDatabaseStateConsistency:
    """Testes para consistência de estado do banco de dados"""
    
    def test_deleted_url_still_in_db(self, client, test_user, test_access_token, test_shortened_url, url_service_mock, test_user_data, mock_db):
        """Teste: URL deletada (soft delete) ainda existe no banco (ativa=False)"""
        short_id = test_shortened_url["id"]
        
        # Deleta
        url_service_mock.deletar_url(short_id, test_user_data["username"])
        
        # Valida que documento ainda está no banco
        doc = mock_db["shortened_urls"].find_one({"id": short_id})
        assert doc is not None
        assert doc["active"] is False
    
    def test_restored_url_active_again(self, client, test_user, test_access_token, test_shortened_url, url_service_mock, test_user_data, mock_db):
        """Teste: URL restaurada marca como ativa novamente no banco"""
        short_id = test_shortened_url["id"]
        
        # Deleta
        url_service_mock.deletar_url(short_id, test_user_data["username"])
        
        # Restaura
        url_service_mock.restaurar_url(short_id, test_user_data["username"])
        
        # Valida que documento está ativo novamente
        doc = mock_db["shortened_urls"].find_one({"id": short_id})
        assert doc is not None
        assert doc["active"] is True
    
    def test_password_is_hashed_in_database(self, client, test_user_data, mock_db):
        """Teste: Senha é armazenada hasheada no banco, não em plaintext"""
        # Registra usuário
        client.post(
            "/auth/register",
            json={
                "username": test_user_data["username"],
                "email": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        
        # Busca no banco
        doc = mock_db["users"].find_one({"username": test_user_data["username"]})
        assert doc is not None
        
        # Senha não é plaintext
        assert doc["password"] != test_user_data["password"]
        
        # Senha parece ser hash (contém caracteres esperados de hash bcrypt)
        assert len(doc["password"]) > 20
    
    def test_user_created_at_timestamp(self, client, test_user_data, mock_db):
        """Teste: Campo created_at é registrado ao criar usuário"""
        client.post(
            "/auth/register",
            json={
                "username": test_user_data["username"],
                "email": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        
        doc = mock_db["users"].find_one({"username": test_user_data["username"]})
        assert doc is not None
        assert "created_at" in doc
        assert isinstance(doc["created_at"], datetime)
    
    def test_url_created_at_and_expiration_set(self, client, test_user, test_access_token, url_service_mock, test_user_data, mock_db):
        """Teste: Campos created_at e expiration_time são registrados"""
        response = client.post(
            "/urls/shorten",
            headers={"Authorization": f"Bearer {test_access_token}"},
            json={
                "long_url": "https://example.com",
                "expiration_days": 30
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        short_id = response.json()["short_id"]
        
        doc = mock_db["shortened_urls"].find_one({"id": short_id})
        assert doc is not None
        assert "created_at" in doc
        assert "expiration_time" in doc
        assert isinstance(doc["created_at"], datetime)
        assert isinstance(doc["expiration_time"], datetime)
        
        # Expiração deve ser > criação
        assert doc["expiration_time"] > doc["created_at"]
