"""
アプリケーション設定
"""
from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """アプリケーション設定"""
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8080
    
    # Model Paths
    llm_model_name: str = "/Users/appletd/Documents/workspace/rpaper-aireader/gpt-oss-20b/original"
    
    # Data Directories
    pdf_data_dir: Path = Path("./data/pdfs")
    chroma_db_dir: Path = Path("./data/chroma_db")
    
    # Embedding Models
    embedding_model: str = "BAAI/bge-m3"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    
    # LLM Settings
    llm_temperature: float = 0.7
    llm_max_tokens: int = 2048
    
    # Retrieval Settings
    top_k_retrieval: int = 10
    top_k_rerank: int = 5
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# ディレクトリ作成
settings.pdf_data_dir.mkdir(parents=True, exist_ok=True)
settings.chroma_db_dir.mkdir(parents=True, exist_ok=True)
