from pymongo import MongoClient
from pymongo.errors import PyMongoError
from datetime import datetime
from typing import Optional
from app.service.auth_service import AuthService
from app.config import settings
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class UserService:
    def __init__(self):
        try:
            mongo_uri = f"mongodb://{settings.MONGO_USER}:{settings.MONGO_PASSWORD}@{settings.MONGO_HOST}:{settings.MONGO_PORT}/"
            self.client = MongoClient(mongo_uri)
            self.db = self.client[settings.MONGO_DB]
            self.collection = self.db["users"]

            # Cria índice único para username e email
            self.collection.create_index("username", unique=True)
            self.collection.create_index("email", unique=True)

            logger.info("[+] Conectado ao MongoDB (UserService)")
        except PyMongoError as e:
            logger.error(f"[+] Erro ao conectar ao MongoDB: {e}")
            raise

    def criar_usuario(self, username: str, email: str, password: str) -> Optional[dict]:
        try:
            if self.collection.find_one({"username": username}):
                return None

            if self.collection.find_one({"email": email}):
                return None

            usuario = {
                "username": username,
                "email": email,
                "password": AuthService.hash_password(password),
                "created_at": datetime.utcnow(),
                "active": True
            }

            # Insere o usuário no MongoDB
            self.collection.insert_one(usuario)
            logger.info(f"[+] Usuário {username} criado com sucesso")
            return usuario

        except PyMongoError as e:
            logger.error(f"[+] Erro ao criar usuário: {e}")
            return None

    def buscar_usuario_por_username(self, username: str) -> Optional[dict]:
        try:
            usuario = self.collection.find_one({"username": username})
            return usuario
        except PyMongoError as e:
            logger.error(f"[+] Erro ao buscar usuário: {e}")
            return None

    def buscar_usuario_por_email(self, email: str) -> Optional[dict]:
        try:
            usuario = self.collection.find_one({"email": email})
            return usuario
        except PyMongoError as e:
            logger.error(f"[+] Erro ao buscar usuário: {e}")
            return None

    def validar_credenciais(self, username: str, password: str) -> Optional[dict]:
        usuario = self.buscar_usuario_por_username(username)

        if not usuario:
            return None

        if not AuthService.verify_password(password, usuario["password"]):
            return None

        return usuario

    def fechar_conexao(self):
        self.client.close()
        logger.info("[+] Conexão UserService fechada")
