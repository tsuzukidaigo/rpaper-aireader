"""
ベクトルストア (Chroma DB)
"""
from typing import List, Dict, Optional
from pathlib import Path
import chromadb
from chromadb.config import Settings as ChromaSettings
from core.config import settings


class VectorStore:
    """Chroma DBを使用したベクトルストア"""
    
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=str(settings.chroma_db_dir),
            settings=ChromaSettings(anonymized_telemetry=False)
        )
    
    def create_collection(self, pdf_id: str):
        """
        PDF用のコレクションを作成
        
        Args:
            pdf_id: PDF ID
        """
        collection_name = f"pdf_{pdf_id}"
        
        # 既存コレクションがあれば削除
        try:
            self.client.delete_collection(collection_name)
        except:
            pass
        
        return self.client.create_collection(
            name=collection_name,
            metadata={"pdf_id": pdf_id}
        )
    
    def add_documents(
        self,
        pdf_id: str,
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict]
    ):
        """
        ドキュメントをコレクションに追加
        
        Args:
            pdf_id: PDF ID
            texts: テキストのリスト
            embeddings: 埋め込みベクトルのリスト
            metadatas: メタデータのリスト
        """
        collection = self.client.get_collection(f"pdf_{pdf_id}")
        
        ids = [f"{pdf_id}_{i}" for i in range(len(texts))]
        
        collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas
        )
    
    def search(
        self,
        pdf_id: str,
        query_embedding: List[float],
        top_k: int = 10
    ) -> List[Dict]:
        """
        ベクトル検索
        
        Args:
            pdf_id: PDF ID
            query_embedding: クエリの埋め込みベクトル
            top_k: 取得する上位k件
            
        Returns:
            検索結果のリスト
        """
        collection = self.client.get_collection(f"pdf_{pdf_id}")
        
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"]
        )
        
        # 結果を整形
        documents = []
        for i in range(len(results['documents'][0])):
            documents.append({
                "text": results['documents'][0][i],
                "metadata": results['metadatas'][0][i],
                "score": 1.0 - results['distances'][0][i]  # 距離をスコアに変換
            })
        
        return documents
    
    def delete_collection(self, pdf_id: str):
        """
        コレクションを削除
        
        Args:
            pdf_id: PDF ID
        """
        try:
            self.client.delete_collection(f"pdf_{pdf_id}")
        except:
            pass
