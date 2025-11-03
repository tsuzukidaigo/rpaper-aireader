# rpaper-aireader 実装設計書サマリー

**作成日**: 2025年10月30日  
**環境**: macOS (Mac Studio)、ローカル実行、認証なし  
**目的**: init.txtの構想を実装可能な設計書へ昇華

---

## 📋 設計書一覧

すべての設計書は`docs/`ディレクトリに配置されています:

1. **[architecture.md](./architecture.md)** - システムアーキテクチャ全体像
2. **[backend-spec.md](./backend-spec.md)** - Pythonバックエンド実装仕様
3. **[api-spec.yaml](./api-spec.yaml)** - OpenAPI形式のREST API仕様
4. **[frontend-spec.md](./frontend-spec.md)** - React/TypeScriptフロントエンド仕様
5. **[deployment.md](./deployment.md)** - macOS環境構築・デプロイ手順
6. **[project-structure.md](./project-structure.md)** - ディレクトリ構造と設定ファイル

---

## 🎯 設計の要点

### 技術スタック確定

| レイヤー | 採用技術 | 理由 |
|---------|---------|------|
| **PDF解析** | Docling単独 | GROBID/Nougat不要、全機能統合 |
| **埋め込み** | BGE-M3 | 多言語8192トークン対応 |
| **Vector DB** | Chroma (LangChain経由) | 開発容易、将来Faiss移行可 |
| **Reranker** | BGE-Reranker v2-m3 | 検索精度向上 |
| **LLM** | gpt-oss-20b (Ollama) | 16GB動作、macOS最適 |
| **Backend** | FastAPI + Python 3.11 | 非同期、型安全 |
| **Frontend** | Next.js 14 (App Router) + PDF.js | SSR/SSG対応、将来の拡張性 |

### アーキテクチャ概要

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│  Frontend   │ ◄─HTTP─► │   Backend    │ ◄─HTTP─► │   Ollama    │
│Next.js+PDF.js│        │   FastAPI    │         │ gpt-oss-20b │
│  Port 3000  │         │   Port 8080  │         │  Port 11434 │
└─────────────┘         └───────┬──────┘         └─────────────┘
                                │
                                ▼
                        ┌───────────────┐
                        │  Chroma DB    │
                        │  (永続化)      │
                        └───────────────┘
```

### データフロー

**1. PDF取り込み (17秒/10ページ)**
```
PDF → Docling解析 → HybridChunker → BGE-M3埋め込み → Chroma保存
```

**2. 質問応答 (5-7秒)**
```
質問 → BGE-M3埋め込み → Chroma検索(12件) → BGE-Reranker(6件) → gpt-oss-20b生成 → 回答+引用
```

---

## 🚀 実装開始手順

### Phase 1: 環境構築 (1日)

```bash
# 1. プロジェクト初期化
mkdir -p ~/Projects/rpaper-aireader
cd ~/Projects/rpaper-aireader

# 2. ディレクトリ作成（project-structure.md参照）
mkdir -p backend frontend docs data/{pdfs,chroma_db} cache models

# 3. Backend環境
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt  # backend-spec.md参照

# 4. Frontend環境
cd ../frontend
npm install  # project-structure.md参照

# 5. Ollama + gpt-oss-20b
brew install ollama
ollama pull gpt-oss:20b
```

### Phase 2: Backend実装 (3-5日)

**優先順位**:
1. `core/config.py` - 設定管理
2. `services/pdf_parser.py` - Docling統合
3. `services/embedder.py` - BGE-M3
4. `db/vector_store.py` - Chroma (LangChain)
5. `services/retriever.py` - 検索
6. `services/reranker.py` - BGE-Reranker
7. `services/generator.py` - Ollama統合
8. `api/routes/` - FastAPIエンドポイント

**検証コマンド**:
```bash
# サーバー起動
uvicorn main:app --reload

# OpenAPIドキュメント確認
open http://localhost:8080/docs
```

### Phase 3: Frontend実装 (3-5日)

**優先順位**:
1. `stores/` - Zustand状態管理
2. `services/api.ts` - Axios設定
3. `components/PDFViewer/` - PDF.js統合
4. `components/ChatPanel/` - チャットUI
5. `hooks/useQuery.ts` - React Query
6. `hooks/useWebSocket.ts` - ストリーミング
7. レイアウト・スタイリング

**検証コマンド**:
```bash
npm run dev
open http://localhost:3000
```

### Phase 4: 統合テスト (2日)

1. PDFアップロード → インデックス作成
2. 質問 → 回答生成 → 引用表示
3. テキスト選択 → コンテキスト付き質問
4. ストリーミング回答
5. エラーハンドリング

---

## 📊 実装進捗管理

### MVP (Minimum Viable Product) チェックリスト

#### Backend
- [ ] PDF解析（Docling）
- [ ] チャンク化（HybridChunker）
- [ ] 埋め込み生成（BGE-M3）
- [ ] Vector DB保存（Chroma）
- [ ] 検索（Retriever）
- [ ] Rerank（BGE-Reranker）
- [ ] LLM生成（Ollama gpt-oss-20b）
- [ ] `/api/upload` エンドポイント
- [ ] `/api/query` エンドポイント
- [ ] エラーハンドリング

#### Frontend
- [ ] PDFビューア（PDF.js）
- [ ] テキスト選択
- [ ] チャットパネル
- [ ] 質問送信
- [ ] 回答表示
- [ ] 引用元表示
- [ ] ハイライト機能
- [ ] React Query統合
- [ ] Zustand状態管理

#### 統合
- [ ] Backend起動（Port 8080）
- [ ] Ollama起動（Port 11434）
- [ ] Frontend起動（Port 3000）
- [ ] エンドツーエンド動作確認

---

## 🔧 設定ファイルクイックリファレンス

### Backend `.env`
```bash
LLM_BASE_URL=http://localhost:11434/v1  # Ollama
DEVICE=mps                              # macOS GPU
CHROMA_PERSIST_DIR=../data/chroma_db
UPLOAD_DIR=../data/pdfs
```

### Frontend `.env`
```bash
VITE_API_URL=http://localhost:8080
VITE_WS_URL=ws://localhost:8080
```

---

## 📈 パフォーマンス目標

| 処理 | 目標時間 | 備考 |
|-----|---------|------|
| PDF取り込み (10ページ) | 15-20秒 | Docling解析含む |
| クエリ応答 | 5-7秒 | 検索+生成 |
| ストリーミング初回トークン | 1-2秒 | WebSocket |

---

## 🎓 次のアクション

1. **今すぐ**: `deployment.md`の「環境構築」セクションを実行
2. **明日**: `backend-spec.md`を参照してコア機能実装開始
3. **3日後**: `api-spec.yaml`でAPI動作確認
4. **1週間後**: `frontend-spec.md`でUI実装開始
5. **2週間後**: MVP完成・デモ

---

## 📚 参考リンク

- Docling: https://docling-project.github.io/docling/
- BGE-M3: https://huggingface.co/BAAI/bge-m3
- gpt-oss: https://github.com/openai/gpt-oss
- Ollama: https://ollama.com/
- Chroma: https://www.trychroma.com/
- React Query: https://tanstack.com/query/

---

**すべての設計書が完成しました。実装を開始してください！** 🚀
