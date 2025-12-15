from pymongo import MongoClient
from datetime import datetime
from typing import Optional, List, Dict, Any
import logging
from app.config import settings

logger = logging.getLogger(__name__)


class LogService:
    def __init__(self):
        try:
            self.client = MongoClient(f"mongodb://{settings.mongodb_host}:{settings.mongodb_port}/")
            self.db = self.client[settings.mongodb_db]
            self.collection = self.db["usage_logs"]
            logger.info(f"Conectado ao MongoDB em {settings.mongodb_host}:{settings.mongodb_port}")
        except Exception as e:
            logger.error(f"Erro ao conectar ao MongoDB: {str(e)}")
            self.client = None
            self.db = None
            self.collection = None
    
    async def save_log(
        self,
        request_id: str,
        user_id: str,
        timestamp: datetime,
        query: Optional[str],
        result: Any
    ):
        """
        Salva um log de uso da ferramenta.
        
        Args:
            request_id: UUID da requisição
            user_id: ID do usuário
            timestamp: Timestamp da requisição
            query: Query enviada (opcional)
            result: Resultado retornado
        """
        if self.collection is None:
            logger.warning("MongoDB não disponível, log não será salvo")
            return
        
        try:
            log_entry = {
                "request_id": request_id,
                "user_id": user_id,
                "timestamp": timestamp,
                "query": query,
                "result": result
            }
            
            self.collection.insert_one(log_entry)
            logger.info(f"Log salvo para request_id: {request_id}")
        except Exception as e:
            logger.error(f"Erro ao salvar log: {str(e)}")
    
    async def get_logs(
        self,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Busca logs de uso.
        
        Args:
            user_id: Filtrar por user_id (opcional)
            request_id: Filtrar por request_id (opcional)
            limit: Limite de resultados
        
        Returns:
            Lista de logs
        """
        if self.collection is None:
            logger.warning("MongoDB não disponível, retornando lista vazia")
            return []
        
        try:
            query = {}
            if user_id:
                query["user_id"] = user_id
            if request_id:
                query["request_id"] = request_id
            
            cursor = self.collection.find(query).sort("timestamp", -1).limit(limit)
            logs = []
            
            for doc in cursor:
                doc["_id"] = str(doc["_id"])
                if isinstance(doc.get("timestamp"), datetime):
                    doc["timestamp"] = doc["timestamp"].isoformat()
                logs.append(doc)
            
            return logs
        except Exception as e:
            logger.error(f"Erro ao buscar logs: {str(e)}")
            return []

