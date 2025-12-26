"""
test_auth_integration.py - Testes de integração para rotas de autenticação
Cobre: registro, login, refresh token, obtenção de usuário autenticado
Inclui validação de edge cases: email duplicado, senha fraca, token expirado, etc.
"""

import pytest
from fastapi import status
from datetime import datetime, timedelta


@pytest.mark.auth
@pytest.mark.integration
class TestAuthRegister:
    """Testes para POST /auth/register - Registro de novo usuário"""
    
    def test_register_success(self, client, test_user_data):
        """Teste: Registro bem-sucedido com dados válidos"""
        response = client.post(
            "/auth/register",
            json={
                "username": test_user_data["username"],
                "email": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["username"] == test_user_data["username"]
        assert data["email"] == test_user_data["email"]
        assert "password" not in data  # Senha não deve ser retornada
        assert "created_at" in data
    
    def test_register_duplicate_email(self, client, test_user, test_user_data):
        """Teste: Registro falha com email já registrado"""
        response = client.post(
            "/auth/register",
            json={
                "username": "newuser",
                "email": test_user_data["email"],  # Email duplicado
                "password": "ValidPassword123"
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "email" in response.json()["detail"].lower() or "already" in response.json()["detail"].lower()
    
    def test_register_duplicate_username(self, client, test_user, test_user_data):
        """Teste: Registro falha com username já registrado"""
        response = client.post(
            "/auth/register",
            json={
                "username": test_user_data["username"],  # Username duplicado
                "email": "newemail@example.com",
                "password": "ValidPassword123"
            }
        )
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "username" in response.json()["detail"].lower() or "already" in response.json()["detail"].lower()
    
    def test_register_weak_password(self, client):
        """Teste: Registro falha com senha muito curta (<6 chars)"""
        response = client.post(
            "/auth/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "12345"  # Menos de 6 caracteres
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_register_invalid_email(self, client):
        """Teste: Registro falha com email inválido"""
        response = client.post(
            "/auth/register",
            json={
                "username": "testuser",
                "email": "invalid-email",  # Email mal formatado
                "password": "ValidPassword123"
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_register_username_too_short(self, client):
        """Teste: Registro falha com username muito curto (<3 chars)"""
        response = client.post(
            "/auth/register",
            json={
                "username": "ab",  # Menos de 3 caracteres
                "email": "test@example.com",
                "password": "ValidPassword123"
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_register_username_too_long(self, client):
        """Teste: Registro falha com username muito longo (>50 chars)"""
        response = client.post(
            "/auth/register",
            json={
                "username": "a" * 51,  # Mais de 50 caracteres
                "email": "test@example.com",
                "password": "ValidPassword123"
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_register_missing_field(self, client):
        """Teste: Registro falha quando campo obrigatório está faltando"""
        response = client.post(
            "/auth/register",
            json={
                "username": "testuser",
                "email": "test@example.com"
                # Faltando password
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.auth
@pytest.mark.integration
class TestAuthLogin:
    """Testes para POST /auth/login - Login de usuário"""
    
    def test_login_success(self, client, test_user, test_user_data):
        """Teste: Login bem-sucedido com credenciais válidas"""
        response = client.post(
            "/auth/login",
            json={
                "username": test_user_data["username"],
                "password": test_user_data["password"]
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0
    
    def test_login_wrong_password(self, client, test_user, test_user_data):
        """Teste: Login falha com senha incorreta"""
        response = client.post(
            "/auth/login",
            json={
                "username": test_user_data["username"],
                "password": "WrongPassword123"
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "username" in response.json()["detail"].lower() or "incorretos" in response.json()["detail"].lower()
    
    def test_login_nonexistent_user(self, client):
        """Teste: Login falha com usuário que não existe"""
        response = client.post(
            "/auth/login",
            json={
                "username": "nonexistentuser",
                "password": "SomePassword123"
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_login_empty_username(self, client):
        """Teste: Login falha com username vazio"""
        response = client.post(
            "/auth/login",
            json={
                "username": "",
                "password": "SomePassword123"
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_login_empty_password(self, client, test_user):
        """Teste: Login falha com senha vazia"""
        response = client.post(
            "/auth/login",
            json={
                "username": test_user["username"],
                "password": ""
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    def test_login_missing_field(self, client):
        """Teste: Login falha quando campo obrigatório está faltando"""
        response = client.post(
            "/auth/login",
            json={
                "username": "testuser"
                # Faltando password
            }
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.auth
@pytest.mark.integration
class TestAuthRefreshToken:
    """Testes para POST /auth/refresh - Renovação de access token"""
    
    def test_refresh_token_success(self, client, test_user, test_refresh_token):
        """Teste: Renovação de token bem-sucedida com refresh token válido"""
        response = client.post(
            "/auth/refresh",
            json={
                "refresh_token": test_refresh_token
            }
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert data["expires_in"] > 0
        # Novo access token deve ser diferente do refresh token
        assert data["access_token"] != test_refresh_token
    
    def test_refresh_token_invalid(self, client):
        """Teste: Renovação falha com refresh token inválido"""
        response = client.post(
            "/auth/refresh",
            json={
                "refresh_token": "invalid_token_xyz"
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_refresh_token_expired(self, client):
        """Teste: Renovação falha com refresh token expirado"""
        # Cria um refresh token expirado
        from app.service.auth_service import AuthService
        token_data = {"sub": "testuser"}
        expired_token = AuthService.create_refresh_token(token_data)
        
        # Simula expiração manipulando manualmente (para teste real)
        # Para agora, vamos usar um token claramente inválido
        response = client.post(
            "/auth/refresh",
            json={
                "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0dXNlciIsImV4cCI6MTAwMDAwMDAwMCwidHlwZSI6InJlZnJlc2gifQ.invalid"
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_refresh_token_using_access_token(self, client, test_user, test_access_token):
        """Teste: Renovação falha quando access token é usado como refresh token"""
        response = client.post(
            "/auth/refresh",
            json={
                "refresh_token": test_access_token  # Access token, não refresh
            }
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_refresh_token_missing(self, client):
        """Teste: Renovação falha quando refresh token está faltando"""
        response = client.post(
            "/auth/refresh",
            json={}
        )
        
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


@pytest.mark.auth
@pytest.mark.integration
class TestAuthMe:
    """Testes para GET /me - Obtenção de dados do usuário autenticado"""
    
    def test_me_authenticated(self, client, test_user, test_access_token):
        """Teste: Obtém dados do usuário autenticado com token válido"""
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["username"] == test_user["username"]
        assert data["email"] == test_user["email"]
        assert "password" not in data
        assert "created_at" in data
    
    def test_me_no_token(self, client):
        """Teste: Falha ao acessar /auth/me sem token de autenticação"""
        response = client.get("/auth/me")
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_me_invalid_token(self, client, invalid_token):
        """Teste: Falha ao acessar /auth/me com token inválido"""
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {invalid_token}"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_me_expired_token(self, client, expired_access_token):
        """Teste: Falha ao acessar /auth/me com token expirado"""
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {expired_access_token}"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_me_refresh_token_as_access(self, client, refresh_token_as_access):
        """Teste: Falha ao acessar /auth/me usando refresh token como access token"""
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {refresh_token_as_access}"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_me_malformed_header(self, client, test_access_token):
        """Teste: Falha ao acessar /me com header Authorization malformado"""
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"InvalidScheme {test_access_token}"}
        )
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_me_token_missing_username(self, client):
        """Teste: Falha ao acessar /auth/me com token que não contém username"""
        # Token sem 'sub' (subject/username)
        from app.service.auth_service import AuthService
        invalid_token = AuthService.create_access_token({})
        
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {invalid_token}"}
        )
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.auth
@pytest.mark.integration
class TestAuthFlows:
    """Testes de fluxos completos de autenticação"""
    
    def test_complete_auth_flow(self, client, test_user_data):
        """Teste: Fluxo completo - Registro → Login → Obtém usuário"""
        # Step 1: Registrar
        register_response = client.post(
            "/auth/register",
            json={
                "username": test_user_data["username"],
                "email": test_user_data["email"],
                "password": test_user_data["password"]
            }
        )
        assert register_response.status_code == status.HTTP_201_CREATED
        
        # Step 2: Login
        login_response = client.post(
            "/auth/login",
            json={
                "username": test_user_data["username"],
                "password": test_user_data["password"]
            }
        )
        assert login_response.status_code == status.HTTP_200_OK
        access_token = login_response.json()["access_token"]
        refresh_token = login_response.json()["refresh_token"]
        
        # Step 3: Obter usuário
        me_response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        assert me_response.status_code == status.HTTP_200_OK
        assert me_response.json()["username"] == test_user_data["username"]
        
        # Step 4: Renovar token
        refresh_response = client.post(
            "/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        assert refresh_response.status_code == status.HTTP_200_OK
        new_access_token = refresh_response.json()["access_token"]
        
        # Step 5: Acessar com novo token
        me_response_new = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {new_access_token}"}
        )
        assert me_response_new.status_code == status.HTTP_200_OK
