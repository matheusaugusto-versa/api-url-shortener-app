"""
conftest.py - Configuração e fixtures compartilhadas para testes de integração
Implementa isolamento de banco de dados com mongomock, fixtures reutilizáveis 
e dados de teste parametrizados.
"""

import pytest
from starlette.testclient import TestClient
from datetime import datetime, timedelta
from typing import Dict, Optional
from unittest.mock import patch, MagicMock
import mongomock
from app.config import settings
from app.service.auth_service import AuthService

# IMPORTANTE: Não importamos app.main aqui para evitar execução prematura do lifespan
# A importação será feita dentro do fixture client() quando MongoClient já estiver mockado


# =====================================================================
# ISOLAMENTO DE BANCO DE DADOS - MONGOMOCK
# =====================================================================

@pytest.fixture(scope="function")
def mock_mongo_client():
    """
    Fixture que fornece um cliente MongoDB mockado (mongomock) para cada teste.
    Scope: function - cria um novo cliente para cada teste, garantindo isolamento.
    """
    client = mongomock.MongoClient()
    yield client
    # Cleanup: fecha a conexão e limpa o cliente
    client.close()


@pytest.fixture(scope="function")
def mock_db(mock_mongo_client):
    """
    Fixture que fornece um banco de dados mockado isolado para cada teste.
    Cria as collections necessárias (users, shortened_urls).
    """
    db = mock_mongo_client[settings.MONGO_DB]
    
    # Cria índices únicos para simular comportamento real do MongoDB
    db["users"].create_index("username", unique=True)
    db["users"].create_index("email", unique=True)
    
    yield db
    
    # Cleanup: deleta todas as collections após o teste
    db["users"].drop()
    db["shortened_urls"].drop()


# =====================================================================
# SERVIÇOS COM DB MOCKADO
# =====================================================================

@pytest.fixture(scope="function")
def user_service_mock(mock_db):
    """
    Fixture que fornece um UserService com banco de dados mockado.
    """
    with patch('app.service.user_service.MongoClient') as mock_client:
        mock_client_instance = MagicMock()
        mock_client_instance.__getitem__.return_value = mock_db
        mock_client.return_value = mock_client_instance
        
        # Importa aqui para usar o MongoClient mockado
        from app.service.user_service import UserService
        
        service = UserService()
        service.db = mock_db
        service.collection = mock_db["users"]
        yield service


@pytest.fixture(scope="function")
def url_service_mock(mock_db):
    """
    Fixture que fornece um URLShortenerService com banco de dados mockado.
    """
    with patch('app.service.url_shortener_service.MongoClient') as mock_client:
        mock_client_instance = MagicMock()
        mock_client_instance.__getitem__.return_value = mock_db
        mock_client_instance.admin.command.return_value = None  # Mock do ping
        mock_client.return_value = mock_client_instance
        
        # Importa aqui para usar o MongoClient mockado
        from app.service.url_shortener_service import URLShortenerService
        
        service = URLShortenerService()
        service.db = mock_db
        service.collection = mock_db["shortened_urls"]
        yield service


# =====================================================================
# TEST CLIENT - CLIENTE HTTP PARA TESTES  
# =====================================================================

@pytest.fixture(scope="function", autouse=False)
def client(mock_db):
    """
    Fixture que fornece um TestClient do FastAPI com MongoDB mockado.
    Estratégia: Mocka MongoClient ANTES de importar a app, cria TestClient
    e gerencia seu lifecycle manualmente com context manager.
    """
    # Inicia os patches ANTES de importar app.main
    patcher_user = patch('app.service.user_service.MongoClient')
    patcher_url = patch('app.service.url_shortener_service.MongoClient')
    
    mock_user_client = patcher_user.start()
    mock_url_client = patcher_url.start()
    
    try:
        # Configura os mocks para retornar o banco mockado
        mock_user_client.return_value.__getitem__.return_value = mock_db
        mock_user_client.return_value.admin.command.return_value = {"ok": 1}
        
        mock_url_client.return_value.__getitem__.return_value = mock_db
        mock_url_client.return_value.admin.command.return_value = {"ok": 1}
        
        # AGORA importa a app com os patches já ativos
        from app.main import app
        
        # Cria o TestClient COM context manager para ativar o lifespan
        with TestClient(app) as test_client:
            yield test_client
        
    finally:
        # Para os patches
        patcher_user.stop()
        patcher_url.stop()


# =====================================================================
# FIXTURES DE DADOS DE TESTE REUTILIZÁVEIS
# =====================================================================

@pytest.fixture(scope="function")
def test_user_data():
    """
    Fixture que fornece dados de usuário de teste.
    Pode ser customizado via parametrização pytest.
    """
    return {
        "username": "testuser",
        "email": "testuser@example.com",
        "password": "TestPassword123"
    }


@pytest.fixture(scope="function")
def test_user_2_data():
    """
    Fixture que fornece dados de segundo usuário de teste para testes multi-user.
    """
    return {
        "username": "testuser2",
        "email": "testuser2@example.com",
        "password": "TestPassword456"
    }


@pytest.fixture(scope="function")
def test_user(user_service_mock, test_user_data):
    """
    Fixture que cria um usuário real no banco de dados mockado.
    Retorna o usuário criado.
    """
    user = user_service_mock.criar_usuario(
        test_user_data["username"],
        test_user_data["email"],
        test_user_data["password"]
    )
    return user


@pytest.fixture(scope="function")
def test_user_2(user_service_mock, test_user_2_data):
    """
    Fixture que cria um segundo usuário real no banco de dados mockado.
    """
    user = user_service_mock.criar_usuario(
        test_user_2_data["username"],
        test_user_2_data["email"],
        test_user_2_data["password"]
    )
    return user


@pytest.fixture(scope="function")
def test_access_token(test_user_data):
    """
    Fixture que gera um access token JWT válido para o usuário de teste.
    Pode ser customizado via parametrização pytest.
    """
    token_data = {"sub": test_user_data["username"]}
    token = AuthService.create_access_token(token_data)
    return token


@pytest.fixture(scope="function")
def test_refresh_token(test_user_data):
    """
    Fixture que gera um refresh token JWT válido para o usuário de teste.
    """
    token_data = {"sub": test_user_data["username"]}
    token = AuthService.create_refresh_token(token_data)
    return token


@pytest.fixture(scope="function")
def test_access_token_2(test_user_2_data):
    """
    Fixture que gera um access token JWT válido para o segundo usuário de teste.
    """
    token_data = {"sub": test_user_2_data["username"]}
    token = AuthService.create_access_token(token_data)
    return token


@pytest.fixture(scope="function")
def test_url_data():
    """
    Fixture que fornece dados de URL para teste.
    Pode ser customizado via parametrização pytest.
    """
    return {
        "long_url": "https://www.example.com/very/long/url/path",
        "expiration_days": 30
    }


@pytest.fixture(scope="function")
def test_url_data_alt():
    """
    Fixture que fornece dados alternativos de URL para teste (ex: testes multi-URL).
    """
    return {
        "long_url": "https://www.another-example.com/different/path",
        "expiration_days": 15
    }


@pytest.fixture(scope="function")
def test_shortened_url(url_service_mock, test_user_data, test_url_data):
    """
    Fixture que cria uma URL encurtada real no banco de dados mockado.
    Retorna a URL criada com seu ID curto.
    """
    url = url_service_mock.criar_url_encurtada(
        test_url_data["long_url"],
        test_user_data["username"],
        test_url_data["expiration_days"]
    )
    return url


@pytest.fixture(scope="function")
def test_shortened_url_2(url_service_mock, test_user_data, test_url_data_alt):
    """
    Fixture que cria uma segunda URL encurtada real no banco de dados mockado.
    """
    url = url_service_mock.criar_url_encurtada(
        test_url_data_alt["long_url"],
        test_user_data["username"],
        test_url_data_alt["expiration_days"]
    )
    return url


@pytest.fixture(scope="function")
def test_shortened_url_other_user(url_service_mock, test_user_2_data, test_url_data):
    """
    Fixture que cria uma URL encurtada para o segundo usuário.
    Útil para testes de isolamento de dados entre usuários.
    """
    url = url_service_mock.criar_url_encurtada(
        test_url_data["long_url"],
        test_user_2_data["username"],
        test_url_data["expiration_days"]
    )
    return url


# =====================================================================
# FIXTURES AUXILIARES PARA CASOS ESPECIAIS
# =====================================================================

@pytest.fixture(scope="function")
def expired_access_token():
    """
    Fixture que gera um access token JWT com expiração no passado (inválido).
    Usado para testar rejeição de tokens expirados.
    """
    token_data = {"sub": "testuser"}
    # Cria token com expiração no passado
    token = AuthService.create_access_token(
        token_data,
        expires_delta=timedelta(seconds=-10)  # Expirou há 10 segundos
    )
    return token


@pytest.fixture(scope="function")
def invalid_token():
    """
    Fixture que fornece um token JWT inválido (manipulado).
    Usado para testar rejeição de tokens corrupto.
    """
    return "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalid_payload.invalid_signature"


@pytest.fixture(scope="function")
def refresh_token_as_access():
    """
    Fixture que gera um refresh token e o tenta usar como access token.
    Usado para testar validação de tipo de token.
    """
    token_data = {"sub": "testuser"}
    token = AuthService.create_refresh_token(token_data)
    return token


# =====================================================================
# MARCADORES CUSTOMIZADOS PARA CATEGORIZAR TESTES
# =====================================================================

def pytest_configure(config):
    """
    Registra marcadores customizados para categorizar testes.
    """
    config.addinivalue_line(
        "markers", "auth: marca testes de autenticação"
    )
    config.addinivalue_line(
        "markers", "urls: marca testes de CRUD de URLs"
    )
    config.addinivalue_line(
        "markers", "edge_cases: marca testes de casos extremos"
    )
    config.addinivalue_line(
        "markers", "isolation: marca testes de isolamento de dados"
    )
    config.addinivalue_line(
        "markers", "integration: marca testes de integração"
    )
