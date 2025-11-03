# バックエンド実装仕様書

**プロジェクト**: rpaper-aireader Backend  
**言語**: Python 3.11+  
**フレームワーク**: FastAPI 0.115+  
**更新日**: 2025年10月30日

---

## 1. プロジェクト構造

```
backend/
├── main.py                    # FastAPIアプリケーションエントリーポイント
├── requirements.txt           # Python依存関係
├── pyproject.toml            # プロジェクト設定 (Poetry/Rye)
│
├── api/                      # APIレイヤー
│   ├── __init__.py
│   ├── routes/               # エンドポイント定義
│   │   ├── __init__.py
│   │   ├── pdf.py           # PDF操作 (upload, delete)
│   │   ├── query.py         # 質問・回答
│   │   ├── metadata.py      # PDF情報取得
│   │   └── websocket.py     # ストリーミング
│   ├── models/              # Pydanticスキーマ
│   │   ├── __init__.py
│   │   ├── request.py       # リクエストモデル
│   │   └── response.py      # レスポンスモデル
│   └── dependencies.py      # DI (依存性注入)
│
├── services/                # ビジネスロジック
│   ├── __init__.py
│   ├── pdf_parser.py        # Docling統合
│   ├── embedder.py          # BGE-M3埋め込み
│   ├── retriever.py         # Chroma検索
│   ├── reranker.py          # BGE-Reranker
│   └── generator.py         # gpt-oss LLM
│
├── core/                    # コア機能
│   ├── __init__.py
│   ├── config.py            # 設定管理
│   ├── exceptions.py        # カスタム例外
│   ├── logging.py           # ロギング設定
│   ├── cache.py             # キャッシング
│   └── metrics.py           # メトリクス収集
│
├── db/                      # データベース
│   ├── __init__.py
│   └── vector_store.py      # Vector DB抽象化
│
└── tests/                   # テスト
    ├── __init__.py
    ├── test_pdf_parser.py
    ├── test_retriever.py
    └── test_api.py
```

---

## 2. コア設定 (`core/config.py`)

### 2.1 設定クラス

```python
from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    """アプリケーション設定"""
    
    # アプリケーション
    app_name: str = "rpaper-aireader"
    app_version: str = "1.0.0"
    debug: bool = True
    
    # サーバー
    host: str = "0.0.0.0"
    port: int = 8080
    
    # モデル
    embedding_model: str = "BAAI/bge-m3"
    reranker_model: str = "BAAI/bge-reranker-v2-m3"
    llm_model: str = "gpt-oss-20b"
    llm_base_url: str = "http://localhost:8000/v1"
    llm_api_key: str = "not-needed"
    
    # デバイス
    device: str = "mps"  # macOS: "mps", Linux: "cuda", CPU: "cpu"
    use_fp16: bool = True
    
    # Vector DB
    vector_db_type: str = "chroma"
    chroma_persist_dir: Path = Path("./data/chroma_db")
    chroma_collection_name: str = "papers"
    
    # ファイルストレージ
    upload_dir: Path = Path("./data/pdfs")
    cache_dir: Path = Path("./cache")
    model_cache_dir: Path = Path("./models")
    
    # チャンク設定
    chunk_size: int = 1024
    chunk_overlap: int = 200
    
    # 検索設定
    top_k: int = 12          # Vector検索結果数
    rerank_top_n: int = 6    # Rerank後の上位N件
    
    # LLM設定
    llm_temperature: float = 1.0
    llm_top_p: float = 1.0
    llm_max_tokens: int = 2048
    
    # キャッシュ
    enable_embedding_cache: bool = True
    enable_query_cache: bool = True
    query_cache_ttl: int = 3600  # 秒
    
    # ファイル制限
    max_file_size: int = 50 * 1024 * 1024  # 50MB
    allowed_extensions: set = {".pdf"}
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

# シングルトンインスタンス
settings = Settings()

# ディレクトリ作成
settings.upload_dir.mkdir(parents=True, exist_ok=True)
settings.cache_dir.mkdir(parents=True, exist_ok=True)
settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
```

### 2.2 環境変数 (`.env`)

```bash
# .env.example
APP_NAME=rpaper-aireader
DEBUG=true

# LLM
LLM_BASE_URL=http://localhost:8000/v1
LLM_MODEL=gpt-oss-20b

# Device
DEVICE=mps  # macOS GPU
USE_FP16=true

# Vector DB
CHROMA_PERSIST_DIR=./data/chroma_db

# Paths
UPLOAD_DIR=./data/pdfs
CACHE_DIR=./cache
```

---

## 3. サービス層実装

### 3.1 PDFParser (`services/pdf_parser.py`)

```python
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.chunking import HybridChunker
from docling.datamodel.base_models import InputFormat
from pathlib import Path
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class PDFParseError(Exception):
    """PDF解析エラー"""
    pass

class PDFChunk:
    """チャンク情報"""
    def __init__(self, text: str, metadata: Dict):
        self.text = text
        self.metadata = metadata  # {page, section, pdf_id}

class PDFParser:
    """Doclingを使ったPDF解析"""
    
    def __init__(self):
        # Docling設定
        self.converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(
                    pipeline_options={
                        "do_table_structure": True,
                        "do_ocr": False,  # OCR無効化（速度優先）
                    }
                )
            }
        )
        self.chunker = HybridChunker()
        logger.info("PDFParser initialized")
    
    def parse(self, pdf_path: Path, pdf_id: str) -> List[PDFChunk]:
        """
        PDFをパースしてチャンクに分割
        
        Args:
            pdf_path: PDFファイルパス
            pdf_id: PDF識別子
            
        Returns:
            チャンクリスト
            
        Raises:
            PDFParseError: 解析失敗時
        """
        try:
            logger.info(f"Parsing PDF: {pdf_path}")
            
            # Doclingで変換
            result = self.converter.convert(pdf_path)
            doc = result.document
            
            # チャンク化
            chunks = list(self.chunker.chunk(doc))
            logger.info(f"Generated {len(chunks)} chunks from {pdf_path}")
            
            # PDFChunkオブジェクトに変換
            pdf_chunks = []
            for i, chunk in enumerate(chunks):
                metadata = {
                    "pdf_id": pdf_id,
                    "chunk_id": i,
                    "page": chunk.meta.get("page", 0),
                    "section": chunk.meta.get("section", ""),
                    "doc_items": chunk.meta.get("doc_items", []),
                }
                pdf_chunks.append(PDFChunk(text=chunk.text, metadata=metadata))
            
            return pdf_chunks
            
        except Exception as e:
            logger.error(f"Failed to parse PDF {pdf_path}: {e}")
            raise PDFParseError(f"PDF parsing failed: {str(e)}") from e
    
    def export_markdown(self, pdf_path: Path, output_path: Path):
        """PDFをMarkdownにエクスポート（デバッグ用）"""
        result = self.converter.convert(pdf_path)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result.document.export_to_markdown())
```

### 3.2 Embedder (`services/embedder.py`)

```python
from FlagEmbedding import BGEM3FlagModel
import numpy as np
from typing import List, Union
import logging
from core.config import settings
from core.cache import EmbeddingCache

logger = logging.getLogger(__name__)

class EmbeddingError(Exception):
    """埋め込み生成エラー"""
    pass

class Embedder:
    """BGE-M3埋め込みサービス"""
    
    def __init__(self):
        logger.info(f"Loading embedding model: {settings.embedding_model}")
        self.model = BGEM3FlagModel(
            settings.embedding_model,
            use_fp16=settings.use_fp16,
            device=settings.device
        )
        self.cache = EmbeddingCache(settings.cache_dir) if settings.enable_embedding_cache else None
        logger.info("Embedder initialized")
    
    def embed(self, text: Union[str, List[str]]) -> np.ndarray:
        """
        テキストを埋め込みベクトルに変換
        
        Args:
            text: 単一テキストまたはリスト
            
        Returns:
            埋め込みベクトル (shape: [n, 1024])
        """
        try:
            # 単一テキストをリストに変換
            is_single = isinstance(text, str)
            texts = [text] if is_single else text
            
            # キャッシュチェック
            embeddings = []
            texts_to_embed = []
            cache_indices = []
            
            if self.cache:
                for i, t in enumerate(texts):
                    cached = self.cache.get(t)
                    if cached is not None:
                        embeddings.append(cached)
                        cache_indices.append(i)
                    else:
                        texts_to_embed.append(t)
            else:
                texts_to_embed = texts
            
            # 未キャッシュのテキストを埋め込み
            if texts_to_embed:
                logger.debug(f"Embedding {len(texts_to_embed)} texts")
                result = self.model.encode(
                    texts_to_embed,
                    batch_size=32,
                    max_length=8192,
                    return_dense=True,
                    return_sparse=False,
                    return_colbert_vecs=False
                )
                new_embeddings = result['dense_vecs']
                
                # キャッシュに保存
                if self.cache:
                    for t, emb in zip(texts_to_embed, new_embeddings):
                        self.cache.save(t, emb)
                
                # 結果をマージ
                j = 0
                for i in range(len(texts)):
                    if i not in cache_indices:
                        embeddings.insert(i, new_embeddings[j])
                        j += 1
            
            result = np.array(embeddings)
            return result[0] if is_single else result
            
        except Exception as e:
            logger.error(f"Embedding failed: {e}")
            raise EmbeddingError(f"Failed to generate embeddings: {str(e)}") from e
    
    def embed_batch(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """バッチ埋め込み（進捗表示付き）"""
        return self.model.encode(
            texts,
            batch_size=batch_size,
            max_length=8192,
            return_dense=True,
            show_progress_bar=True
        )['dense_vecs']
```

### 3.3 Retriever (`services/retriever.py`)

```python
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from typing import List, Dict, Optional
import logging
from core.config import settings

logger = logging.getLogger(__name__)

class RetrievalError(Exception):
    """検索エラー"""
    pass

class SearchResult:
    """検索結果"""
    def __init__(self, text: str, metadata: Dict, score: float):
        self.text = text
        self.metadata = metadata
        self.score = score

class Retriever:
    """Chroma Vector検索サービス"""
    
    def __init__(self):
        logger.info("Initializing Retriever with Chroma")
        
        # LangChain互換の埋め込み
        self.embedding_function = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={'device': settings.device},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # Chroma初期化
        self.db = Chroma(
            collection_name=settings.chroma_collection_name,
            embedding_function=self.embedding_function,
            persist_directory=str(settings.chroma_persist_dir)
        )
        logger.info("Retriever initialized")
    
    def add_documents(self, texts: List[str], metadatas: List[Dict]) -> List[str]:
        """
        ドキュメントをVector DBに追加
        
        Args:
            texts: テキストリスト
            metadatas: メタデータリスト
            
        Returns:
            生成されたID
        """
        try:
            logger.info(f"Adding {len(texts)} documents to Chroma")
            ids = self.db.add_texts(texts=texts, metadatas=metadatas)
            return ids
        except Exception as e:
            logger.error(f"Failed to add documents: {e}")
            raise RetrievalError(f"Failed to add documents: {str(e)}") from e
    
    def search(
        self,
        query: str,
        k: int = None,
        filter: Optional[Dict] = None
    ) -> List[SearchResult]:
        """
        類似検索
        
        Args:
            query: 検索クエリ
            k: 取得件数
            filter: メタデータフィルタ（例: {"pdf_id": "abc"}）
            
        Returns:
            検索結果リスト
        """
        try:
            k = k or settings.top_k
            logger.debug(f"Searching for: {query[:50]}... (k={k})")
            
            results = self.db.similarity_search_with_score(
                query=query,
                k=k,
                filter=filter
            )
            
            search_results = [
                SearchResult(
                    text=doc.page_content,
                    metadata=doc.metadata,
                    score=float(score)
                )
                for doc, score in results
            ]
            
            logger.info(f"Found {len(search_results)} results")
            return search_results
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise RetrievalError(f"Search failed: {str(e)}") from e
    
    def delete_by_filter(self, filter: Dict):
        """フィルタに一致するドキュメントを削除"""
        try:
            collection = self.db._collection
            collection.delete(where=filter)
            logger.info(f"Deleted documents with filter: {filter}")
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            raise RetrievalError(f"Failed to delete: {str(e)}") from e
```

### 3.4 Reranker (`services/reranker.py`)

```python
from FlagEmbedding import FlagReranker
from typing import List, Tuple
import logging
from core.config import settings
from services.retriever import SearchResult

logger = logging.getLogger(__name__)

class RerankError(Exception):
    """Rerankエラー"""
    pass

class Reranker:
    """BGE-Reranker v2-m3サービス"""
    
    def __init__(self):
        logger.info(f"Loading reranker model: {settings.reranker_model}")
        self.model = FlagReranker(
            settings.reranker_model,
            use_fp16=settings.use_fp16,
            device=settings.device
        )
        logger.info("Reranker initialized")
    
    def rerank(
        self,
        query: str,
        results: List[SearchResult],
        top_n: int = None
    ) -> List[SearchResult]:
        """
        検索結果をrerankして上位N件を返す
        
        Args:
            query: 検索クエリ
            results: 検索結果
            top_n: 返す件数
            
        Returns:
            Rerank後の結果
        """
        try:
            top_n = top_n or settings.rerank_top_n
            
            if not results:
                return []
            
            logger.debug(f"Reranking {len(results)} results")
            
            # (query, passage)のペアを作成
            pairs = [(query, r.text) for r in results]
            
            # スコア計算
            scores = self.model.compute_score(pairs, normalize=True)
            
            # スコアでソート
            scored_results = list(zip(scores, results))
            scored_results.sort(key=lambda x: x[0], reverse=True)
            
            # 上位N件
            top_results = [
                SearchResult(
                    text=r.text,
                    metadata=r.metadata,
                    score=float(score)  # Rerankスコアで上書き
                )
                for score, r in scored_results[:top_n]
            ]
            
            logger.info(f"Reranked to top {len(top_results)} results")
            return top_results
            
        except Exception as e:
            logger.error(f"Reranking failed: {e}")
            raise RerankError(f"Reranking failed: {str(e)}") from e
```

### 3.5 Generator (`services/generator.py`)

```python
from openai import OpenAI
from typing import List, Iterator, Dict
import logging
from core.config import settings
from services.retriever import SearchResult

logger = logging.getLogger(__name__)

class LLMError(Exception):
    """LLM推論エラー"""
    pass

class Generator:
    """gpt-oss LLM生成サービス"""
    
    def __init__(self):
        logger.info(f"Initializing LLM client: {settings.llm_base_url}")
        self.client = OpenAI(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key
        )
        self.model = settings.llm_model
        logger.info("Generator initialized")
    
    def _build_prompt(self, query: str, sources: List[SearchResult]) -> str:
        """プロンプト構築"""
        context_parts = []
        for i, src in enumerate(sources, 1):
            page = src.metadata.get('page', '?')
            section = src.metadata.get('section', '')
            context_parts.append(
                f"[引用{i}, p{page}] {src.text}"
            )
        
        context = "\n\n".join(context_parts)
        
        prompt = f"""あなたは研究論文読解の専門家です。以下の抜粋だけを根拠に、質問に簡潔に答えてください。

【回答形式】
1. まず1文で要点を述べる
2. 次に箇条書き3点以内で補足
3. 最後に引用元ページの一覧（例: [p3, p5]）

【注意】
- 抜粋にない情報は推測しない
- わからない場合は「抜粋からは判断できません」と述べる
- 必ず引用元を明記

<抜粋>
{context}
</抜粋>

質問: {query}"""
        
        return prompt
    
    def generate(
        self,
        query: str,
        sources: List[SearchResult],
        stream: bool = False
    ):
        """
        回答生成
        
        Args:
            query: 質問
            sources: 検索結果
            stream: ストリーミング有効化
            
        Returns:
            stream=False: 完全な回答文字列
            stream=True: トークンのIterator
        """
        try:
            prompt = self._build_prompt(query, sources)
            
            logger.debug(f"Generating answer for: {query[:50]}...")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=settings.llm_temperature,
                top_p=settings.llm_top_p,
                max_tokens=settings.llm_max_tokens,
                stream=stream
            )
            
            if stream:
                return self._stream_response(response)
            else:
                answer = response.choices[0].message.content
                logger.info("Answer generated successfully")
                return answer
                
        except Exception as e:
            logger.error(f"Generation failed: {e}")
            raise LLMError(f"LLM generation failed: {str(e)}") from e
    
    def _stream_response(self, response) -> Iterator[str]:
        """ストリーミングレスポンスを処理"""
        for chunk in response:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
```

---

## 4. キャッシュ実装 (`core/cache.py`)

```python
import hashlib
import numpy as np
from pathlib import Path
from typing import Optional
import pickle
import logging

logger = logging.getLogger(__name__)

class EmbeddingCache:
    """埋め込みキャッシュ"""
    
    def __init__(self, cache_dir: Path):
        self.cache_dir = Path(cache_dir) / "embeddings"
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Embedding cache initialized: {self.cache_dir}")
    
    def _get_hash(self, text: str) -> str:
        """テキストのハッシュ値を計算"""
        return hashlib.md5(text.encode('utf-8')).hexdigest()
    
    def get(self, text: str) -> Optional[np.ndarray]:
        """キャッシュから取得"""
        text_hash = self._get_hash(text)
        cache_file = self.cache_dir / f"{text_hash}.npy"
        
        if cache_file.exists():
            return np.load(cache_file)
        return None
    
    def save(self, text: str, embedding: np.ndarray):
        """キャッシュに保存"""
        text_hash = self._get_hash(text)
        cache_file = self.cache_dir / f"{text_hash}.npy"
        np.save(cache_file, embedding)
```

---

## 5. 例外処理 (`core/exceptions.py`)

```python
class RPaperException(Exception):
    """ベース例外"""
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

class PDFParseError(RPaperException):
    """PDF解析失敗"""
    pass

class EmbeddingError(RPaperException):
    """埋め込み生成失敗"""
    pass

class RetrievalError(RPaperException):
    """検索失敗"""
    pass

class RerankError(RPaperException):
    """Rerank失敗"""
    pass

class LLMError(RPaperException):
    """LLM推論失敗"""
    pass

class FileValidationError(RPaperException):
    """ファイル検証失敗"""
    pass
```

---

## 6. ロギング (`core/logging.py`)

```python
import logging
import sys
from pathlib import Path

def setup_logging(log_level: str = "INFO", log_file: Path = None):
    """ロギング設定"""
    
    # フォーマッター
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # コンソールハンドラ
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    
    handlers = [console_handler]
    
    # ファイルハンドラ（オプション）
    if log_file:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        handlers.append(file_handler)
    
    # ルートロガー設定
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        handlers=handlers
    )
    
    # サードパーティログを抑制
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
```

---

## 7. メトリクス (`core/metrics.py`)

```python
from dataclasses import dataclass, asdict
from time import time
from typing import Optional
import logging

logger = logging.getLogger(__name__)

@dataclass
class QueryMetrics:
    """クエリパフォーマンスメトリクス"""
    query: str
    pdf_id: str
    embedding_time: float
    retrieval_time: float
    rerank_time: float
    generation_time: float
    total_time: float
    num_chunks_retrieved: int
    num_chunks_reranked: int
    
    def log(self):
        """メトリクスをログ出力"""
        logger.info(f"Query metrics: {asdict(self)}")

class MetricsCollector:
    """メトリクス収集"""
    
    def __init__(self):
        self.start_time = None
        self.timings = {}
    
    def start(self):
        """計測開始"""
        self.start_time = time()
        self.timings = {}
    
    def mark(self, phase: str):
        """フェーズの時間を記録"""
        if self.start_time is None:
            raise ValueError("Call start() first")
        self.timings[phase] = time() - self.start_time
    
    def get_elapsed(self, phase: str) -> float:
        """フェーズ間の経過時間を取得"""
        phases = list(self.timings.keys())
        if phase not in phases:
            return 0.0
        
        idx = phases.index(phase)
        if idx == 0:
            return self.timings[phase]
        else:
            return self.timings[phase] - self.timings[phases[idx-1]]
```

---

## 8. 依存性注入 (`api/dependencies.py`)

```python
from functools import lru_cache
from services.pdf_parser import PDFParser
from services.embedder import Embedder
from services.retriever import Retriever
from services.reranker import Reranker
from services.generator import Generator

# シングルトンインスタンス（起動時に1回のみ初期化）
_pdf_parser = None
_embedder = None
_retriever = None
_reranker = None
_generator = None

def get_pdf_parser() -> PDFParser:
    global _pdf_parser
    if _pdf_parser is None:
        _pdf_parser = PDFParser()
    return _pdf_parser

def get_embedder() -> Embedder:
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder

def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever

def get_reranker() -> Reranker:
    global _reranker
    if _reranker is None:
        _reranker = Reranker()
    return _reranker

def get_generator() -> Generator:
    global _generator
    if _generator is None:
        _generator = Generator()
    return _generator
```

---

## 9. まとめ

このバックエンド仕様により以下が実現されます:

✅ **明確なレイヤー分離**: API → Services → DB  
✅ **エラーハンドリング**: カスタム例外で詳細なエラー情報  
✅ **キャッシング**: 埋め込みの再計算を回避  
✅ **メトリクス**: パフォーマンス計測と最適化  
✅ **DI**: シングルトンでモデルの重複ロード防止  
✅ **LangChain抽象化**: Vector DB移行容易

**次のステップ**: `api-spec.yaml`でAPIエンドポイントの詳細を定義。
