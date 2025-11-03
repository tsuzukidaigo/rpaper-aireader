"""
リランカーサービス (BGE-Reranker)
"""
from typing import List, Dict, Tuple
from FlagEmbedding import FlagReranker
from core.config import settings
import logging

logger = logging.getLogger(__name__)


class Reranker:
    """BGE-Rerankerを使用したリランキング"""
    
    def __init__(self):
        self.model = None
        logger.info("Reranker initialized (model will load on first use)")
    
    def _ensure_model_loaded(self):
        """モデルが未読み込みの場合は読み込む"""
        if self.model is None:
            logger.info("Loading BGE-Reranker model...")
            self.model = FlagReranker(
                settings.reranker_model,
                use_fp16=True
            )
            logger.info("BGE-Reranker model loaded successfully")
    
    def rerank(
        self,
        query: str,
        documents: List[Dict],
        top_k: int = None
    ) -> List[Dict]:
        """
        検索結果をリランキング
        
        Args:
            query: クエリテキスト
            documents: 検索結果のリスト
            top_k: 取得する上位k件
            
        Returns:
            リランキングされた結果のリスト
        """
        self._ensure_model_loaded()
        
        if top_k is None:
            top_k = settings.top_k_rerank
        
        if not documents:
            return []
        
        # クエリとドキュメントのペアを作成
        pairs = [[query, doc['text']] for doc in documents]
        
        # リランキングスコアを計算
        scores = self.model.compute_score(pairs, normalize=True)
        
        # スコアが単一の値の場合はリストに変換
        if isinstance(scores, float):
            scores = [scores]
        
        # スコアでソート
        ranked_docs = []
        for i, score in enumerate(scores):
            doc = documents[i].copy()
            doc['rerank_score'] = float(score)
            ranked_docs.append(doc)
        
        ranked_docs.sort(key=lambda x: x['rerank_score'], reverse=True)
        
        return ranked_docs[:top_k]
