from pydantic_settings import BaseSettings
from pydantic import Field, field_validator
from functools import lru_cache
from typing import Optional
import os


class Settings(BaseSettings):
    """
    Configurações da aplicação com suporte a variáveis de ambiente.
    Segue padrões de desenvolvimento para produção.
    """

    # Ambiente
    ENVIRONMENT: str = Field(default="development", alias="ENV")
    DEBUG: bool = Field(default=False)

    # JWT - Segurança
    SECRET_KEY: str = Field(
        default="your-secret-key-change-this-in-production-must-be-at-least-32-chars",
        description="Chave secreta para assinar tokens JWT. Deve ter pelo menos 32 caracteres.",
    )
    ALGORITHM: str = Field(default="HS256", description="Algoritmo de criptografia JWT")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(
        default=30, ge=1, description="Tempo de expiração do token de acesso em minutos"
    )
    REFRESH_TOKEN_EXPIRE_DAYS: int = Field(
        default=7, ge=1, description="Tempo de expiração do refresh token em dias"
    )

    # MongoDB - Configurações de banco de dados
    MONGO_USER: str = Field(default="root", description="Usuário do MongoDB")
    MONGO_PASSWORD: str = Field(default="root", description="Senha do MongoDB")
    MONGO_HOST: str = Field(default="localhost", description="Host do MongoDB")
    MONGO_PORT: int = Field(default=27017, ge=1, le=65535, description="Porta do MongoDB")
    MONGO_DB: str = Field(default="url_shortener", description="Nome do banco de dados")
    MONGO_SSL: bool = Field(
        default=False, description="Usar SSL/TLS para conexão com MongoDB"
    )
    MONGO_TIMEOUT: int = Field(
        default=5000, ge=1000, description="Timeout da conexão em milissegundos"
    )

    # CORS - Segurança
    ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:3000"], description="Origins permitidos para CORS"
    )

    # API - Configurações gerais
    API_TITLE: str = Field(default="URL Shortener API", description="Título da API")
    API_VERSION: str = Field(default="1.0.0", description="Versão da API")
    API_PREFIX: str = Field(default="/api/v1", description="Prefixo das rotas da API")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        """Valida se a SECRET_KEY tem comprimento mínimo em produção."""
        if len(v) < 32:
            raise ValueError("SECRET_KEY deve ter pelo menos 32 caracteres")
        return v

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Valida se o ambiente é um dos permitidos."""
        allowed = ["development", "staging", "production"]
        if v.lower() not in allowed:
            raise ValueError(f"ENVIRONMENT deve ser um de: {', '.join(allowed)}")
        return v.lower()

    @property
    def mongo_url(self) -> str:
        """Constrói a URL de conexão do MongoDB."""
        if self.MONGO_SSL:
            scheme = "mongodb+srv"
        else:
            scheme = "mongodb"

        if self.MONGO_USER and self.MONGO_PASSWORD:
            auth = f"{self.MONGO_USER}:{self.MONGO_PASSWORD}@"
        else:
            auth = ""

        return f"{scheme}://{auth}{self.MONGO_HOST}:{self.MONGO_PORT}/{self.MONGO_DB}?connectTimeoutMS={self.MONGO_TIMEOUT}"

    def is_production(self) -> bool:
        """Verifica se a aplicação está em produção."""
        return self.ENVIRONMENT == "production"

    def is_development(self) -> bool:
        """Verifica se a aplicação está em desenvolvimento."""
        return self.ENVIRONMENT == "development"


@lru_cache()
def get_settings() -> Settings:
    """
    Retorna uma instância em cache das configurações.
    Usa cache para evitar recarregar as variáveis de ambiente múltiplas vezes.
    """
    return Settings()


# Instância global de configurações
settings = get_settings()
