from pymongo import MongoClient
from pymongo.errors import PyMongoError
from datetime import datetime, timedelta
from typing import Optional, List
from app.config import settings
from nanoid import generate
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class URLShortenerService:
    def __init__(self):
        try:
            mongo_uri = f"mongodb://{settings.MONGO_USER}:{settings.MONGO_PASSWORD}@{settings.MONGO_HOST}:{settings.MONGO_PORT}/"
            self.client = MongoClient(mongo_uri)
            self.db = self.client[settings.MONGO_DB]
            self.collection = self.db["shortened_urls"]

            # Testa a conexão
            self.client.admin.command('ping')
            logger.info("[+] Conectado ao MongoDB (URLShortenerService)")

        except PyMongoError as e:
            logger.error(f"[+] Erro ao conectar ao MongoDB: {e}")
            raise

    def criar_url_encurtada(
        self,
        long_url: str,
        username: str,
        expiration_days: int = 30
    ) -> dict:
        try:
            url_data = {
                "id": generate(size=8),
                "long_url": long_url,
                "username": username,
                "expiration_time": datetime.utcnow() + timedelta(days=expiration_days),
                "access_count": 0,
                "active": True,
                "created_at": datetime.utcnow()
            }

            # Insere o documento no MongoDB
            self.collection.insert_one(url_data)
            logger.info(f"[+] URL encurtada criada com ID: {url_data['id']} por {username}")
            return url_data

        except PyMongoError as e:
            logger.error(f"[+] Erro ao inserir URL: {e}")
            raise

    def recuperar_por_id(self, short_id: str) -> Optional[dict]:
        try:
            url_data = self.collection.find_one({
                "id": short_id,
                "active": True
            })

            if url_data:
                self.collection.update_one(
                    {"id": short_id},
                    {"$inc": {"access_count": 1}}
                )
                logger.info(f"[+] URL encontrada: {url_data['long_url']}")
            else:
                logger.warning(f"[+] URL com ID {short_id} não encontrada ou foi deletada")

            return url_data

        except PyMongoError as e:
            logger.error(f"[+] Erro ao recuperar URL: {e}")
            raise

    def recuperar_todas_ativas_do_usuario(self, username: str) -> List[dict]:
        """
        Recupera todas as URLs ativas do usuário

        Args:
            username: Username do usuário

        Returns:
            Lista com todos os documentos ativos do usuário
        """
        try:
            urls = list(self.collection.find({
                "username": username,
                "active": True
            }))
            logger.info(f"[+] Total de URLs ativas de {username}: {len(urls)}")
            return urls

        except PyMongoError as e:
            logger.error(f"[+] Erro ao recuperar URLs ativas: {e}")
            raise

    def recuperar_todas_deletadas_do_usuario(self, username: str) -> List[dict]:
        try:
            urls = list(self.collection.find({
                "username": username,
                "active": False
            }))
            logger.info(f"[+] Total de URLs deletadas de {username}: {len(urls)}")
            return urls

        except PyMongoError as e:
            logger.error(f"[+] Erro ao recuperar URLs deletadas: {e}")
            raise

    def atualizar_url(self, short_id: str, long_url: str, username: str) -> bool:
        try:
            resultado = self.collection.update_one(
                {"id": short_id, "active": True, "username": username},
                {"$set": {"long_url": long_url, "updated_at": datetime.utcnow()}}
            )

            if resultado.matched_count > 0:
                logger.info(f"[+] URL {short_id} atualizada com sucesso")
                return True
            else:
                logger.warning(f"[+] URL {short_id} não encontrada ou não pertence ao usuário")
                return False

        except PyMongoError as e:
            logger.error(f"[+] Erro ao atualizar URL: {e}")
            raise

    def deletar_url(self, short_id: str, username: str) -> bool:
        try:
            resultado = self.collection.update_one(
                {"id": short_id, "active": True, "username": username},
                {
                    "$set": {
                        "active": False,
                        "deleted_at": datetime.utcnow()
                    }
                }
            )

            if resultado.matched_count > 0:
                logger.info(f"[+] URL {short_id} deletada logicamente com sucesso")
                return True
            else:
                logger.warning(f"[+] URL {short_id} não encontrada ou não pertence ao usuário")
                return False

        except PyMongoError as e:
            logger.error(f"[+] Erro ao deletar URL: {e}")
            raise

    def restaurar_url(self, short_id: str, username: str) -> bool:
        try:
            resultado = self.collection.update_one(
                {"id": short_id, "active": False, "username": username},
                {
                    "$set": {
                        "active": True,
                        "restored_at": datetime.utcnow()
                    },
                    "$unset": {"deleted_at": ""}
                }
            )

            if resultado.matched_count > 0:
                logger.info(f"[+] URL {short_id} restaurada com sucesso")
                return True
            else:
                logger.warning(f"[+] URL {short_id} não encontrada ou não pertence ao usuário")
                return False

        except PyMongoError as e:
            logger.error(f"[+] Erro ao restaurar URL: {e}")
            raise

    def fechar_conexao(self):
        try:
            self.client.close()
            logger.info("[+] Conexão URLShortenerService fechada")
        except PyMongoError as e:
            logger.error(f"[+] Erro ao fechar conexão: {e}")
