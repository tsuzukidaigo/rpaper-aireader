# システムアーキテクチャ設計書

**プロジェクト**: rpaper-aireader  
**バージョン**: 1.0  
**更新日**: 2025年10月30日  
**対象環境**: macOS（Mac Studio）、ローカル実行、認証なし

---

## 1. 概要

研究論文PDF向けAI読解支援ツール。Moonlight風の「選択→即説明・翻訳・要約」をローカルで実現。

### 1.1 設計方針

- **完全ローカル実行**: 機密論文対応、インターネット不要
- **軽量構成**: 16GB VRAM環境で動作（gpt-oss-20b）
- **シンプルなスタック**: macOS標準環境、Docker不使用も可
- **拡張性**: LangChain抽象化でVector DB移行容易

### 1.2 技術スタック

| レイヤー | 技術 | 理由 |
|---------|------|------|
| **フロントエンド** | Next.js 14 (App Router) + TypeScript + PDF.js | SSR/SSG対応、将来の拡張性 |
| **バックエンド** | FastAPI (Python 3.11+) | 非同期、OpenAPI自動生成 |
| **PDF解析** | Docling 2.x | 表・数式対応、チャンク化内蔵 |
| **埋め込み** | BGE-M3 (FlagEmbedding) | 多言語、8192トークン対応 |
| **Vector DB** | Chroma (PersistentClient) | メタデータフィルタ、移行容易 |
| **Reranker** | BGE-Reranker v2-m3 | 検索精度向上 |
| **LLM** | gpt-oss-20b (vLLM) | 16GB動作、Apache 2.0 |
| **抽象化層** | LangChain | DB移行の逃げ道 |

---

## 2. システム構成図

```
┌─────────────────────────────────────────────────────────────────┐
│                          macOS (Mac Studio)                      │
│                                                                   │
│  ┌─────────────────┐         ┌──────────────────────────────┐  │
│  │   Frontend      │  HTTP   │      Backend (FastAPI)        │  │
│  │ Next.js+PDF.js  │◄────────┤  Port: 8080                   │  │
│  │   Port: 3000    │         │                                │  │
│  └─────────────────┘         │  ┌─────────────────────────┐  │  │
│                               │  │  API Layer              │  │  │
│                               │  │  - /api/upload          │  │  │
│                               │  │  - /api/query           │  │  │
│                               │  │  - /api/pdf/:id/*       │  │  │
│                               │  │  - /ws/stream           │  │  │
│                               │  └──────────┬──────────────┘  │  │
│                               │             │                  │  │
│                               │  ┌──────────▼──────────────┐  │  │
│                               │  │  Services Layer         │  │  │
│                               │  │                         │  │  │
│                               │  │  PDFParser (Docling)    │  │  │
│                               │  │       ▼                 │  │  │
│                               │  │  Embedder (BGE-M3)      │  │  │
│                               │  │       ▼                 │  │  │
│                               │  │  Retriever (Chroma)     │  │  │
│                               │  │       ▼                 │  │  │
│                               │  │  Reranker (BGE-v2-m3)   │  │  │
│                               │  │       ▼                 │  │  │
│                               │  │  Generator (gpt-oss)    │  │  │
│                               │  └─────────────────────────┘  │  │
│                               └──────────────────────────────┘  │
│                                                                   │
│  ┌─────────────────┐         ┌──────────────────────────────┐  │
│  │  vLLM Server    │  HTTP   │       Chroma DB              │  │
│  │  gpt-oss-20b    │         │  PersistentClient            │  │
│  │  Port: 8000     │         │  Path: ./data/chroma_db      │  │
│  │  VRAM: 16GB     │         │                              │  │
│  └─────────────────┘         └──────────────────────────────┘  │
│                                                                   │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │  File System                                                │ │
│  │  - ./data/pdfs/          : アップロードされたPDF           │ │
│  │  - ./data/chroma_db/     : ベクトルDB永続化                │ │
│  │  - ./models/             : ダウンロード済みモデル         │ │
│  │  - ./cache/              : 埋め込みキャッシュ             │ │
│  └────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. データフロー

### 3.1 PDF取り込みフロー

```
[ユーザー] → [Frontend: PDFアップロード]
                     ↓ POST /api/upload (multipart/form-data)
            [Backend: API Layer]
                     ↓
            [PDFParser (Docling)]
                     ↓ DoclingDocument
            [HybridChunker]
                     ↓ List[Chunk] (text, metadata: page, section)
            [Embedder (BGE-M3)]
                     ↓ List[Vector(1024-dim)]
            [Chroma via LangChain]
                     ↓ collection.add(embeddings, documents, metadatas)
            [応答: {pdf_id, pages, status}]
                     ↓
            [Frontend: 完了通知]
```

**処理時間目安** (10ページ論文):
- Docling解析: ~10秒
- チャンク化: ~1秒
- 埋め込み生成: ~5秒 (バッチ処理)
- Chroma保存: ~1秒
- **合計**: 約17秒

### 3.2 質問・回答フロー (RAG)

```
[ユーザー: テキスト選択 + 質問]
                     ↓ POST /api/query {question, pdf_id, selection}
            [Backend: API Layer]
                     ↓
            [Embedder: 質問を埋め込み]
                     ↓ query_vector
            [Retriever: Chroma検索]
                     ↓ similarity_search(query_vector, k=12, filter={pdf_id})
                     ↓ 上位12チャンク取得
            [Reranker: BGE-Reranker]
                     ↓ compute_score([(question, chunk.text) for chunk in results])
                     ↓ 上位6チャンクに絞り込み
            [Generator: プロンプト構築]
                     ↓ context = "\n\n".join([f"[p{page}] {text}" for chunk])
                     ↓ prompt = system + context + question
            [vLLM (gpt-oss-20b)]
                     ↓ HTTP POST http://localhost:8000/v1/chat/completions
                     ↓ response with citations
            [応答: {answer, sources: [{page, text, score}]}]
                     ↓
            [Frontend: 回答表示 + 引用ハイライト]
```

**処理時間目安**:
- 埋め込み: ~0.2秒
- Chroma検索: ~0.5秒
- Reranking: ~1秒
- LLM生成: ~3-5秒 (トークン/秒依存)
- **合計**: 約5-7秒

### 3.3 ストリーミング回答フロー (WebSocket)

```
[ユーザー] → [Frontend: WebSocket接続 ws://localhost:8080/ws/stream]
                     ↓ {question, pdf_id}
            [Backend: 検索フェーズ]
                     ↓ Retriever + Reranker (同上)
            [Backend: 生成フェーズ]
                     ↓ vLLM stream=True
                     ↓ for token in stream:
                     ↓     ws.send({type: "token", data: token})
                     ↓ ws.send({type: "sources", data: sources})
            [Frontend: リアルタイム表示]
```

---

## 4. コンポーネント詳細

### 4.1 Backend: FastAPI Application

```python
# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="rpaper-aireader API", version="1.0.0")

# CORS設定 (ローカル開発用)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ルーター登録
from api.routes import pdf, query, metadata
app.include_router(pdf.router, prefix="/api")
app.include_router(query.router, prefix="/api")
app.include_router(metadata.router, prefix="/api")
```

**起動コマンド**:
```bash
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

### 4.2 Vector DB: Chroma with LangChain

```python
# db/vector_store.py
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from chromadb.config import Settings

class VectorStore:
    def __init__(self, persist_directory: str = "./data/chroma_db"):
        self.embeddings = HuggingFaceEmbeddings(
            model_name="BAAI/bge-m3",
            model_kwargs={'device': 'mps'},  # macOS GPU
            encode_kwargs={'normalize_embeddings': True}
        )
        self.db = Chroma(
            persist_directory=persist_directory,
            embedding_function=self.embeddings,
            client_settings=Settings(anonymized_telemetry=False)
        )
    
    def add_documents(self, texts: List[str], metadatas: List[dict]):
        """チャンクを追加"""
        self.db.add_texts(texts=texts, metadatas=metadatas)
    
    def similarity_search(self, query: str, k: int = 12, filter: dict = None):
        """類似検索"""
        return self.db.similarity_search(query, k=k, filter=filter)
```

**メタデータフィルタ例**:
```python
# 特定PDFのみ検索
results = vector_store.similarity_search(
    query="この研究の貢献は？",
    k=12,
    filter={"pdf_id": "abc123"}
)
```

**移行計画** (Chroma → Faiss):
```python
# LangChain抽象化で切替容易
from langchain_community.vectorstores import FAISS

# 設定ファイルでDB種別を切替
if config.vector_db == "chroma":
    db = Chroma(...)
elif config.vector_db == "faiss":
    db = FAISS(...)
```

### 4.3 LLM: vLLM Server

**起動コマンド** (macOS):
```bash
# vLLMインストール (Metal対応ビルド)
pip install vllm==0.6.3 --extra-index-url https://pypi.org/simple

# gpt-oss-20bサーバー起動
vllm serve openai/gpt-oss-20b \
  --host 0.0.0.0 \
  --port 8000 \
  --device mps \
  --dtype float16 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.9
```

**注意**: macOSのMetal Performance Shaders (MPS) 対応は実験的。CUDA環境推奨。

**代替案** (Ollama):
```bash
# Ollamaでgpt-oss-20b実行
ollama pull gpt-oss:20b
ollama serve
```

### 4.4 Frontend: Next.js + PDF.js

```typescript
// app/page.tsx
'use client';
import { PDFViewer } from '@/components/PDFViewer';
import { ChatPanel } from '@/components/ChatPanel';
import { useState } from 'react';

export default function Home() {
  const [selectedPdf, setSelectedPdf] = useState<string | null>(null);
  const [selectedText, setSelectedText] = useState<string>("");
  
  return (
    <div className="app-container">
      <PDFViewer 
        pdfId={selectedPdf}
        onTextSelection={(text) => setSelectedText(text)}
      />
      <ChatPanel 
        pdfId={selectedPdf}
        initialQuestion={selectedText}
      />
    </div>
  );
}
```

---

## 5. 非同期処理とパフォーマンス

### 5.1 バックエンド非同期化

```python
# services/retriever.py
import asyncio
from concurrent.futures import ThreadPoolExecutor

class AsyncRetriever:
    def __init__(self):
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    async def retrieve_and_rerank(self, query: str, pdf_id: str):
        # Vector検索 (同期処理をスレッドで実行)
        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            self.executor,
            self.vector_store.similarity_search,
            query, 12, {"pdf_id": pdf_id}
        )
        
        # Reranking (CPU集約的処理)
        scores = await loop.run_in_executor(
            self.executor,
            self._compute_scores,
            query, results
        )
        
        return self._select_top_n(results, scores, n=6)
```

### 5.2 キャッシング戦略

```python
# core/cache.py
from functools import lru_cache
import hashlib

class EmbeddingCache:
    def __init__(self, cache_dir: str = "./cache"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
    
    def get_cached_embedding(self, text: str) -> Optional[np.ndarray]:
        """テキストの埋め込みをキャッシュから取得"""
        text_hash = hashlib.md5(text.encode()).hexdigest()
        cache_file = self.cache_dir / f"{text_hash}.npy"
        if cache_file.exists():
            return np.load(cache_file)
        return None
    
    def save_embedding(self, text: str, embedding: np.ndarray):
        """埋め込みをキャッシュに保存"""
        text_hash = hashlib.md5(text.encode()).hexdigest()
        cache_file = self.cache_dir / f"{text_hash}.npy"
        np.save(cache_file, embedding)
```

### 5.3 バッチ処理

```python
# services/embedder.py
class Embedder:
    def embed_batch(self, texts: List[str], batch_size: int = 32):
        """大量テキストをバッチで埋め込み"""
        embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            batch_embeddings = self.model.encode(
                batch,
                batch_size=batch_size,
                normalize_embeddings=True,
                show_progress_bar=True
            )
            embeddings.extend(batch_embeddings)
        return embeddings
```

---

## 6. エラーハンドリング

### 6.1 サービス層例外

```python
# core/exceptions.py
class RPaperException(Exception):
    """ベース例外"""
    pass

class PDFParseError(RPaperException):
    """PDF解析失敗"""
    pass

class EmbeddingError(RPaperException):
    """埋め込み生成失敗"""
    pass

class LLMError(RPaperException):
    """LLM推論失敗"""
    pass
```

### 6.2 APIエラーレスポンス

```python
# api/routes/query.py
from fastapi import HTTPException

@router.post("/query")
async def query_pdf(request: QueryRequest):
    try:
        result = await query_service.process(request)
        return result
    except LLMError as e:
        raise HTTPException(status_code=503, detail=f"LLM service unavailable: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
```

### 6.3 フロントエンドエラー表示

```typescript
// hooks/useQuery.ts
export function useQuery() {
  const queryPdf = async (question: string) => {
    try {
      const response = await fetch('/api/query', {
        method: 'POST',
        body: JSON.stringify({ question }),
      });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail);
      }
      return await response.json();
    } catch (error) {
      toast.error(`エラー: ${error.message}`);
      throw error;
    }
  };
  return { queryPdf };
}
```

---

## 7. セキュリティとプライバシー

### 7.1 ローカル実行の利点

- **データ外部送信なし**: PDF、質問、回答すべてローカル
- **認証不要**: 単一ユーザー想定
- **ファイアウォール内**: 外部アクセス不可

### 7.2 ファイルアップロード制限

```python
# api/routes/pdf.py
from fastapi import UploadFile, File

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

@router.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    # ファイルサイズチェック
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(400, "File too large (max 50MB)")
    
    # MIME typeチェック
    if file.content_type != "application/pdf":
        raise HTTPException(400, "Only PDF files allowed")
    
    # 保存
    pdf_path = UPLOAD_DIR / f"{uuid4()}.pdf"
    with open(pdf_path, "wb") as f:
        f.write(content)
    
    return {"pdf_id": pdf_path.stem}
```

---

## 8. モニタリングとログ

### 8.1 構造化ログ

```python
# core/logging.py
import structlog

logger = structlog.get_logger()

# 使用例
logger.info("pdf_parsed", pdf_id=pdf_id, pages=num_pages, duration=elapsed)
logger.error("llm_error", error=str(e), query=query[:100])
```

### 8.2 メトリクス収集

```python
# core/metrics.py
from dataclasses import dataclass
from time import time

@dataclass
class QueryMetrics:
    embedding_time: float
    retrieval_time: float
    rerank_time: float
    generation_time: float
    total_time: float
    
    def log(self):
        logger.info("query_metrics", **self.__dict__)
```

---

## 9. スケーラビリティ

### 9.1 現行構成の限界

- **同時処理**: FastAPIの非同期で数十リクエスト/秒
- **PDF数**: Chroma永続化で数千～数万文書
- **メモリ**: BGE-M3 (2GB) + gpt-oss-20b (16GB) = 18GB VRAM

### 9.2 将来の拡張オプション

1. **Vector DBスケール**: Chroma → Faiss (数百万ベクトル)
2. **LLMスケール**: gpt-oss-20b → gpt-oss-120b (80GB GPU)
3. **マルチユーザー化**: JWT認証 + PostgreSQL (ユーザーPDF管理)
4. **分散処理**: Celery + Redis (バックグラウンドタスク)

---

## 10. 開発・本番環境

### 10.1 開発環境 (macOS)

```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8080

# Frontend
cd frontend
npm install
npm run dev  # Port 3000

# Ollama (別ターミナル)
ollama serve
ollama run gpt-oss:20b
```

### 10.2 本番環境 (同じくmacOS)

```bash
# Supervisor/systemdでプロセス管理
# Backend: Gunicorn + Uvicorn workers
gunicorn main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8080

# Frontend: ビルド後Nginx/Caddy配信
npm run build
npx serve -s build -l 3000

# vLLM: 常駐サービス化
# systemd unit file作成 (Linux) or launchd (macOS)
```

### 10.3 Chromaサーバーモード (将来)

```bash
# Chromaをサーバーとして起動
chroma run --path ./data/chroma_db --port 8001

# Pythonクライアント
import chromadb
client = chromadb.HttpClient(host="localhost", port=8001)
```

---

## 11. まとめ

このアーキテクチャは以下を実現します:

✅ **ローカル完結**: macOS上で全処理  
✅ **軽量動作**: 16GB VRAMで実用的な速度  
✅ **柔軟な拡張**: LangChain抽象化で将来の移行容易  
✅ **シンプル構成**: Docker不要、最小限の依存関係  
✅ **Moonlight体験**: 選択→即回答、引用ハイライト

**次のステップ**: 各コンポーネントの詳細実装仕様を`backend-spec.md`、`api-spec.yaml`等で定義。
