"""
埋め込みサービス (BGE-M3)
"""
from typing import List
from FlagEmbedding import BGEM3FlagModel
from core.config import settings
import logging

logger = logging.getLogger(__name__)


class Embedder:
    """BGE-M3を使用した埋め込み生成"""
    
    def __init__(self):
        self.model = None
        logger.info("Embedder initialized (model will load on first use)")
    
    def _ensure_model_loaded(self):
        """モデルが未読み込みの場合は読み込む"""
        if self.model is None:
            logger.info("Loading BGE-M3 embedding model...")
            self.model = BGEM3FlagModel(
                settings.embedding_model,
                use_fp16=True
            )
            logger.info("BGE-M3 model loaded successfully")
    
    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        複数のテキストを埋め込みベクトルに変換
        
        Args:
            texts: テキストのリスト
            
        Returns:
            埋め込みベクトルのリスト
        """
        self._ensure_model_loaded()
        embeddings = self.model.encode(
            texts,
            batch_size=12,
            max_length=8192
        )['dense_vecs']
        
        return embeddings.tolist()
    
    def embed_query(self, query: str) -> List[float]:
        """
        クエリを埋め込みベクトルに変換
        
        Args:
            query: クエリテキスト
            
        Returns:
            埋め込みベクトル
        """
        self._ensure_model_loaded()
        embedding = self.model.encode(
            [query],
            batch_size=1,
            max_length=8192
        )['dense_vecs'][0]
        
        return embedding.tolist()
