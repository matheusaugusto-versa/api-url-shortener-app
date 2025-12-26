"""
test_root_integration.py - Testes para a rota raiz da API
Cobre: GET / para documentação e comportamentos de rotas não encontradas
"""

import pytest
from fastapi import status


@pytest.mark.integration
class TestRootEndpoint:
    """Testes para GET / - Endpoint raiz"""
    
    def test_root_endpoint_success(self, client):
        """Teste: GET / retorna documentação dos endpoints disponíveis"""
        response = client.get("/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        # Valida estrutura básica de resposta
        assert isinstance(data, dict)
        assert "message" in data or "endpoints" in data or "documentation" in data
    
    def test_root_endpoint_includes_auth_routes(self, client):
        """Teste: Documentação inclui rotas de autenticação"""
        response = client.get("/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        # Converte resposta para string para buscar
        response_str = str(data).lower()
        assert "auth" in response_str or "login" in response_str or "register" in response_str
    
    def test_root_endpoint_includes_url_routes(self, client):
        """Teste: Documentação inclui rotas de URLs"""
        response = client.get("/")
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        
        # Converte resposta para string para buscar
        response_str = str(data).lower()
        assert "url" in response_str or "redirect" in response_str or "shorten" in response_str
    
    def test_root_endpoint_no_authentication_required(self, client):
        """Teste: GET / é acessível sem autenticação"""
        response = client.get("/")
        
        # Sem token, deve funcionar
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.integration
class TestNonExistentRoutes:
    """Testes para rotas não encontradas (404)"""
    
    def test_nonexistent_get_route(self, client):
        """Teste: GET para rota inexistente retorna 404"""
        response = client.get("/nonexistent-route")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_nonexistent_post_route(self, client):
        """Teste: POST para rota inexistente retorna 404"""
        response = client.post("/nonexistent-route", json={})
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_nonexistent_put_route(self, client):
        """Teste: PUT para rota inexistente retorna 404"""
        response = client.put("/nonexistent-route", json={})
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_nonexistent_delete_route(self, client):
        """Teste: DELETE para rota inexistente retorna 404"""
        response = client.delete("/nonexistent-route")
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_wrong_method_for_route(self, client):
        """Teste: Método HTTP incorreto para rota existente retorna 405"""
        # GET /auth/login não existe (apenas POST)
        response = client.get("/auth/login")
        
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
    
    def test_deeply_nested_nonexistent_route(self, client):
        """Teste: Rota aninhada inexistente retorna 404"""
        response = client.get("/urls/some/nested/path")
        
        # Pode ser 404 ou 404 (dependendo da implementação)
        assert response.status_code in [status.HTTP_404_NOT_FOUND, status.HTTP_404_NOT_FOUND]
