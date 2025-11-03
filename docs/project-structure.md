# プロジェクト構造とファイル配置

**プロジェクト**: rpaper-aireader  
**更新日**: 2025年10月30日

---

## 1. 完全なディレクトリ構造

```
rpaper-aireader/
│
├── README.md                          # プロジェクト概要
├── LICENSE                            # ライセンス
├── .gitignore                         # Git除外設定
├── start-all.sh                       # 統合起動スクリプト
│
├── docs/                              # 設計ドキュメント
│   ├── architecture.md                # システムアーキテクチャ
│   ├── backend-spec.md                # バックエンド実装仕様
│   ├── frontend-spec.md               # フロントエンド実装仕様
│   ├── api-spec.yaml                  # OpenAPI仕様
│   ├── deployment.md                  # デプロイ手順
│   └── project-structure.md           # この文書
│
├── backend/                           # Pythonバックエンド
│   ├── main.py                        # FastAPIエントリーポイント
│   ├── requirements.txt               # Python依存関係
│   ├── pyproject.toml                 # プロジェクト設定
│   ├── .env                           # 環境変数（Git除外）
│   ├── .env.example                   # 環境変数テンプレート
│   │
│   ├── api/                           # APIレイヤー
│   │   ├── __init__.py
│   │   ├── routes/                    # エンドポイント
│   │   │   ├── __init__.py
│   │   │   ├── pdf.py                 # PDF操作
│   │   │   ├── query.py               # 質問応答
│   │   │   ├── metadata.py            # メタデータ
│   │   │   └── websocket.py           # WebSocketストリーミング
│   │   ├── models/                    # Pydanticスキーマ
│   │   │   ├── __init__.py
│   │   │   ├── request.py             # リクエストモデル
│   │   │   └── response.py            # レスポンスモデル
│   │   └── dependencies.py            # 依存性注入
│   │
│   ├── services/                      # ビジネスロジック
│   │   ├── __init__.py
│   │   ├── pdf_parser.py              # Docling PDF解析
│   │   ├── embedder.py                # BGE-M3埋め込み
│   │   ├── retriever.py               # Chroma検索
│   │   ├── reranker.py                # BGE-Reranker
│   │   └── generator.py               # gpt-oss生成
│   │
│   ├── core/                          # コア機能
│   │   ├── __init__.py
│   │   ├── config.py                  # 設定管理
│   │   ├── exceptions.py              # カスタム例外
│   │   ├── logging.py                 # ロギング
│   │   ├── cache.py                   # キャッシング
│   │   └── metrics.py                 # メトリクス
│   │
│   ├── db/                            # データベース
│   │   ├── __init__.py
│   │   └── vector_store.py            # Vector DB抽象化
│   │
│   └── tests/                         # テスト
│       ├── __init__.py
│       ├── conftest.py                # pytest設定
│       ├── test_pdf_parser.py
│       ├── test_embedder.py
│       ├── test_retriever.py
│       └── test_api.py
│
├── frontend/                          # Next.js フロントエンド
│   ├── public/
│   │   ├── pdf.worker.min.js          # PDF.js worker
│   │   └── favicon.ico
│   │
│   ├── app/
│   │   ├── layout.tsx                 # ルートレイアウト
│   │   ├── page.tsx                   # トップページ
│   │   ├── providers.tsx              # React Query等のProvider
│   │   ├── globals.css                # グローバルCSS
│   │   ├── pdf/
│   │   │   └── [id]/
│   │   │       └── page.tsx           # 個別PDF表示
│   │   └── api/                       # API Routes (プロキシ)
│   │       ├── upload/
│   │       │   └── route.ts
│   │       └── query/
│   │           └── route.ts
│   │
│   ├── src/
│   │   │
│   │   ├── components/                # UIコンポーネント
│   │   │   ├── Layout/
│   │   │   │   ├── Header.tsx
│   │   │   │   ├── Sidebar.tsx
│   │   │   │   └── MainLayout.tsx
│   │   │   │
│   │   │   ├── PDFViewer/
│   │   │   │   ├── PDFViewer.tsx
│   │   │   │   ├── PDFPage.tsx
│   │   │   │   ├── TextSelectionLayer.tsx
│   │   │   │   ├── HighlightLayer.tsx
│   │   │   │   └── PDFControls.tsx
│   │   │   │
│   │   │   ├── ChatPanel/
│   │   │   │   ├── ChatPanel.tsx
│   │   │   │   ├── MessageList.tsx
│   │   │   │   ├── Message.tsx
│   │   │   │   ├── InputBox.tsx
│   │   │   │   ├── SourceCard.tsx
│   │   │   │   └── StreamingMessage.tsx
│   │   │   │
│   │   │   ├── Upload/
│   │   │   │   ├── UploadButton.tsx
│   │   │   │   ├── UploadModal.tsx
│   │   │   │   └── ProgressBar.tsx
│   │   │   │
│   │   │   ├── PDFList/
│   │   │   │   ├── PDFList.tsx
│   │   │   │   └── PDFListItem.tsx
│   │   │   │
│   │   │   └── ui/                    # shadcn/ui
│   │   │       ├── button.tsx
│   │   │       ├── card.tsx
│   │   │       ├── input.tsx
│   │   │       ├── textarea.tsx
│   │   │       └── ...
│   │   │
│   │   ├── hooks/                     # カスタムフック
│   │   │   ├── useUpload.ts
│   │   │   ├── useQuery.ts
│   │   │   ├── useWebSocket.ts
│   │   │   ├── usePDFViewer.ts
│   │   │   ├── useTextSelection.ts
│   │   │   └── useHighlight.ts
│   │   │
│   │   ├── services/                  # API通信
│   │   │   ├── api.ts                 # Axios instance
│   │   │   ├── pdfService.ts          # PDF API
│   │   │   └── queryService.ts        # Query API
│   │   │
│   │   ├── stores/                    # Zustand stores
│   │   │   ├── usePDFStore.ts         # PDF状態
│   │   │   ├── useChatStore.ts        # チャット履歴
│   │   │   └── useUIStore.ts          # UI状態
│   │   │
│   │   ├── types/                     # TypeScript型定義
│   │   │   ├── pdf.ts
│   │   │   ├── query.ts
│   │   │   └── api.ts
│   │   │
│   │   └── lib/                       # ユーティリティ
│   │       ├── utils.ts
│   │       ├── pdfUtils.ts
│   │       └── highlightUtils.ts
│   │
│   ├── package.json                   # Node.js依存関係
│   ├── package-lock.json
│   ├── tsconfig.json                  # TypeScript設定
│   ├── tsconfig.node.json
│   ├── vite.config.ts                 # Vite設定
│   ├── tailwind.config.js             # Tailwind CSS設定
│   ├── postcss.config.js
│   ├── .env                           # 環境変数（Git除外）
│   └── .env.example                   # 環境変数テンプレート
│
├── data/                              # データストレージ（Git除外）
│   ├── pdfs/                          # アップロードPDF
│   │   └── .gitkeep
│   └── chroma_db/                     # Chromaベクトルdb
│       └── .gitkeep
│
├── cache/                             # キャッシュ（Git除外）
│   ├── embeddings/                    # 埋め込みキャッシュ
│   └── .gitkeep
│
└── models/                            # ダウンロード済みモデル（Git除外）
    ├── hub/                           # HuggingFace cache
    │   ├── models--BAAI--bge-m3/
    │   └── models--BAAI--bge-reranker-v2-m3/
    └── gpt-oss-20b/                   # LLMモデル
```

---

## 2. 設定ファイルテンプレート

### 2.1 Backend: `pyproject.toml`

```toml
[project]
name = "rpaper-aireader-backend"
version = "1.0.0"
description = "AI-powered PDF research paper reader backend"
authors = [
    {name = "Your Name", email = "your.email@example.com"}
]
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.31.0",
    "python-multipart>=0.0.12",
    "websockets>=13.1",
    "docling>=2.5.0",
    "FlagEmbedding>=1.2.11",
    "chromadb>=0.5.15",
    "langchain-chroma>=0.1.4",
    "openai>=1.54.4",
    "pydantic>=2.9.2",
    "pydantic-settings>=2.6.1",
    "python-dotenv>=1.0.1",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.3",
    "pytest-asyncio>=0.24.0",
    "httpx>=0.27.2",
    "black>=24.10.0",
    "ruff>=0.7.0",
]

[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.build_meta"

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.black]
line-length = 100
target-version = ["py311"]
```

### 2.2 Backend: `requirements.txt`

```txt
# Web Framework
fastapi==0.115.0
uvicorn[standard]==0.31.0
python-multipart==0.0.12
websockets==13.1

# PDF Processing
docling==2.5.0
docling-core==2.3.0

# Embeddings & Retrieval
FlagEmbedding==1.2.11
sentence-transformers==3.2.1

# Vector DB
chromadb==0.5.15
langchain-chroma==0.1.4
langchain-community==0.3.7

# LLM
openai==1.54.4

# Utilities
pydantic==2.9.2
pydantic-settings==2.6.1
python-dotenv==1.0.1
numpy==1.26.4

# Development
pytest==8.3.3
pytest-asyncio==0.24.0
httpx==0.27.2
black==24.10.0
ruff==0.7.0
```

### 2.3 Backend: `.env.example`

```bash
# Application
APP_NAME=rpaper-aireader
DEBUG=true

# Server
HOST=0.0.0.0
PORT=8080

# Models
EMBEDDING_MODEL=BAAI/bge-m3
RERANKER_MODEL=BAAI/bge-reranker-v2-m3
LLM_MODEL=gpt-oss-20b
LLM_BASE_URL=http://localhost:8000/v1
LLM_API_KEY=not-needed

# Device (macOS)
DEVICE=mps
USE_FP16=true

# Vector DB
VECTOR_DB_TYPE=chroma
CHROMA_PERSIST_DIR=../data/chroma_db
CHROMA_COLLECTION_NAME=papers

# Paths
UPLOAD_DIR=../data/pdfs
CACHE_DIR=../cache
MODEL_CACHE_DIR=../models

# Chunking
CHUNK_SIZE=1024
CHUNK_OVERLAP=200

# Retrieval
TOP_K=12
RERANK_TOP_N=6

# LLM
LLM_TEMPERATURE=1.0
LLM_TOP_P=1.0
LLM_MAX_TOKENS=2048

# Cache
ENABLE_EMBEDDING_CACHE=true
ENABLE_QUERY_CACHE=true
QUERY_CACHE_TTL=3600

# File limits
MAX_FILE_SIZE=52428800
```

### 2.4 Frontend: `package.json`

```json
{
  "name": "rpaper-aireader-frontend",
  "version": "1.0.0",
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "next lint",
    "format": "prettier --write \"app/**/*.{ts,tsx,css}\" \"src/**/*.{ts,tsx,css}\""
  },
  "dependencies": {
    "next": "^14.2.15",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "zustand": "^4.5.5",
    "@tanstack/react-query": "^5.56.2",
    "axios": "^1.7.7",
    "pdfjs-dist": "^4.7.76",
    "nanoid": "^5.0.7"
  },
  "devDependencies": {
    "@types/node": "^22.8.4",
    "@types/react": "^18.3.11",
    "@types/react-dom": "^18.3.1",
    "typescript": "^5.6.3",
    "tailwindcss": "^3.4.13",
    "postcss": "^8.4.47",
    "autoprefixer": "^10.4.20",
    "@tailwindcss/typography": "^0.5.15",
    "eslint": "^9.13.0",
    "eslint-config-next": "^14.2.15",
    "prettier": "^3.3.3"
  }
}
```

### 2.5 Frontend: `tsconfig.json`

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,

    /* Bundler mode */
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",

    /* Linting */
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,

    /* Path mapping */
    "baseUrl": ".",
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["src"]
}
```

### 2.6 Frontend: `next.config.js`

```javascript
/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: 'http://localhost:8080/api/:path*',
      },
    ];
  },
  webpack: (config) => {
    // PDF.js worker対応
    config.resolve.alias.canvas = false;
    return config;
  },
};

module.exports = nextConfig;
```

### 2.7 Frontend: `tailwind.config.js`

```javascript
/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f0f9ff',
          100: '#e0f2fe',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
        },
      },
    },
  },
  plugins: [
    require('@tailwindcss/typography'),
  ],
}
```

### 2.8 Frontend: `.env.example`

```bash
VITE_API_URL=http://localhost:8080
VITE_WS_URL=ws://localhost:8080
```

### 2.9 `.gitignore`

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
ENV/
.venv

# Node
node_modules/
dist/
build/
*.local

# Environment
.env
.env.local

# IDE
.vscode/
.idea/
*.swp
*.swo
.DS_Store

# Data & Cache
data/pdfs/*
!data/pdfs/.gitkeep
data/chroma_db/*
!data/chroma_db/.gitkeep
cache/*
!cache/.gitkeep
models/*
!models/.gitkeep

# Logs
*.log
logs/

# OS
Thumbs.db
```

### 2.10 `README.md`

```markdown
# rpaper-aireader

研究論文PDF向けAI読解支援ツール。Moonlight風の「選択→即説明・翻訳・要約」をローカルで実現。

## 特徴

- 🔒 **完全ローカル実行**: データ外部送信なし
- 📄 **PDF解析**: Doclingで表・数式を正確に抽出
- 🤖 **RAG**: BGE-M3 + Chroma + gpt-oss-20b
- 💬 **チャットUI**: ストリーミング応答対応
- 🎯 **引用ハイライト**: 回答根拠を明示

## 必要環境

- macOS 13.0+ (Mac Studio推奨)
- Python 3.11+
- Node.js 20.x
- 16GB以上のメモリ

## クイックスタート

### 1. 依存関係インストール

```bash
# Backend
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
```

### 2. モデルダウンロード

```bash
# Ollama (推奨)
brew install ollama
ollama pull gpt-oss:20b

# BGE-M3, BGE-Rerankerは初回実行時に自動ダウンロード
```

### 3. 起動

```bash
# ルートディレクトリで
./start-all.sh
```

アクセス: http://localhost:3000

## ドキュメント

- [アーキテクチャ](docs/architecture.md)
- [バックエンド仕様](docs/backend-spec.md)
- [フロントエンド仕様](docs/frontend-spec.md)
- [API仕様](docs/api-spec.yaml)
- [デプロイ手順](docs/deployment.md)

## ライセンス

Apache 2.0
```

---

## 3. 初期セットアップコマンド

### 3.1 プロジェクト初期化スクリプト

```bash
#!/bin/bash
# init-project.sh

set -e

PROJECT_ROOT="$HOME/Projects/rpaper-aireader"
cd "$PROJECT_ROOT"

echo "🚀 Initializing rpaper-aireader project..."

# 1. ディレクトリ作成
echo "📁 Creating directory structure..."
mkdir -p backend/{api/{routes,models},services,core,db,tests}
mkdir -p frontend/{public,src/{components/{Layout,PDFViewer,ChatPanel,Upload,PDFList,ui},hooks,services,stores,types,lib}}
mkdir -p docs data/{pdfs,chroma_db} cache models

# .gitkeep作成
touch data/pdfs/.gitkeep data/chroma_db/.gitkeep cache/.gitkeep models/.gitkeep

# 2. Backend setup
echo "🐍 Setting up backend..."
cd backend
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# 3. Frontend setup
echo "⚛️  Setting up frontend..."
cd ../frontend
npm install

# 4. モデルダウンロード
echo "📦 Downloading models..."
ollama pull gpt-oss:20b

echo "✅ Project initialized successfully!"
echo "Next steps:"
echo "  1. Copy .env.example to .env and configure"
echo "  2. Run ./start-all.sh to start all services"
```

---

## 4. まとめ

この構造により以下が実現されます:

✅ **明確な分離**: Backend（Python）とFrontend（TypeScript）  
✅ **環境管理**: `.env`で設定一元化  
✅ **再現性**: `requirements.txt`と`package.json`で依存管理  
✅ **拡張性**: サービス・コンポーネントの独立性  
✅ **Git管理**: データ・キャッシュは除外

**実装開始**: この構造に従ってコードを配置し、`docs/`の設計書を参照しながら実装を進めてください。
