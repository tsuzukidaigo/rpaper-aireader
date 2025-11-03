"""
検索サービス
"""
from typing import List, Dict
from services.embedder import Embedder
from db.vector_store import VectorStore
from core.config import settings


class Retriever:
    """ベクトル検索サービス"""
    
    def __init__(self):
        self.embedder = Embedder()
        self.vector_store = VectorStore()
    
    def retrieve(self, pdf_id: str, query: str, top_k: int = None) -> List[Dict]:
        """
        クエリに関連するドキュメントを検索
        
        Args:
            pdf_id: PDF ID
            query: 検索クエリ
            top_k: 取得する上位k件
            
        Returns:
            検索結果のリスト
        """
        if top_k is None:
            top_k = settings.top_k_retrieval
        
        # クエリを埋め込みベクトルに変換
        query_embedding = self.embedder.embed_query(query)
        
        # ベクトル検索
        results = self.vector_store.search(pdf_id, query_embedding, top_k)
        
        return results
