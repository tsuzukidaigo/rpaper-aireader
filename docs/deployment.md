# デプロイ・環境構築手順書

**プロジェクト**: rpaper-aireader  
**対象環境**: macOS (Mac Studio)  
**更新日**: 2025年10月30日

---

## 1. 必要な環境

### 1.1 ハードウェア要件

| コンポーネント | 最小要件 | 推奨要件 |
|-------------|---------|---------|
| **CPU** | Apple M1/M2 | Apple M2 Ultra以上 |
| **メモリ** | 16GB | 32GB以上 |
| **ストレージ** | 50GB空き | 100GB以上 |
| **GPU（Metal）** | 16GB VRAM相当 | 24GB以上 |

### 1.2 ソフトウェア要件

| ソフトウェア | バージョン | インストール方法 |
|------------|----------|---------------|
| **macOS** | 13.0+ (Ventura) | - |
| **Homebrew** | Latest | `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"` |
| **Python** | 3.11+ | `brew install python@3.11` |
| **Node.js** | 20.x LTS | `brew install node@20` |
| **Git** | Latest | `brew install git` |

---

## 2. プロジェクトセットアップ

### 2.1 リポジトリクローン（または作成）

```bash
# 新規プロジェクト作成の場合
mkdir -p ~/Projects/rpaper-aireader
cd ~/Projects/rpaper-aireader
git init

# 既存リポジトリの場合
git clone <repository-url> rpaper-aireader
cd rpaper-aireader
```

### 2.2 ディレクトリ構造作成

```bash
# ベースディレクトリ作成
mkdir -p backend frontend docs data/{pdfs,chroma_db} cache models

# Backendディレクトリ
mkdir -p backend/{api/{routes,models},services,core,db,tests}

# Frontendディレクトリ
mkdir -p frontend/{public,src/{components,hooks,services,stores,types,lib}}
```

---

## 3. Backend環境構築

### 3.1 Python仮想環境

```bash
cd backend

# 仮想環境作成
python3.11 -m venv venv

# 有効化
source venv/bin/activate

# pipアップグレード
pip install --upgrade pip setuptools wheel
```

### 3.2 依存パッケージインストール

#### `requirements.txt` 作成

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
```

#### インストール実行

```bash
pip install -r requirements.txt
```

### 3.3 環境変数設定

`.env`ファイル作成:

```bash
cat > .env << 'EOF'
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
EOF
```

---

## 4. モデルダウンロード

### 4.1 BGE-M3（埋め込みモデル）

```bash
# Pythonで自動ダウンロード（初回実行時）
python3 << 'EOF'
from FlagEmbedding import BGEM3FlagModel
import os

os.environ['HF_HOME'] = os.path.expanduser('~/Projects/rpaper-aireader/models')
model = BGEM3FlagModel('BAAI/bge-m3', use_fp16=True)
print("BGE-M3 downloaded successfully")
EOF
```

**サイズ**: 約2.3GB  
**保存先**: `~/Projects/rpaper-aireader/models/hub/models--BAAI--bge-m3`

### 4.2 BGE-Reranker v2-m3

```bash
python3 << 'EOF'
from FlagEmbedding import FlagReranker
import os

os.environ['HF_HOME'] = os.path.expanduser('~/Projects/rpaper-aireader/models')
model = FlagReranker('BAAI/bge-reranker-v2-m3', use_fp16=True)
print("BGE-Reranker downloaded successfully")
EOF
```

**サイズ**: 約1.8GB

### 4.3 gpt-oss-20b（LLM）

#### Option 1: vLLM（推奨）

```bash
# vLLMインストール（macOS Metal対応版）
# 注意: 2025年10月時点でmacOS対応は実験的
pip install vllm==0.6.3

# モデルダウンロード
huggingface-cli download openai/gpt-oss-20b \
  --local-dir ~/Projects/rpaper-aireader/models/gpt-oss-20b \
  --local-dir-use-symlinks False
```

**サイズ**: 約11GB（量子化済み）

#### Option 2: Ollama（より簡単）

```bash
# Ollamaインストール
brew install ollama

# Ollamaサーバー起動（別ターミナル）
ollama serve

# gpt-oss-20bダウンロード
ollama pull gpt-oss:20b
```

**サイズ**: 約11GB

---

## 5. LLMサーバー起動

### 5.1 vLLM起動（Option 1）

```bash
# 別ターミナルで実行
cd ~/Projects/rpaper-aireader
source backend/venv/bin/activate

# vLLMサーバー起動
vllm serve ~/Projects/rpaper-aireader/models/gpt-oss-20b \
  --host 0.0.0.0 \
  --port 8000 \
  --device mps \
  --dtype float16 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.85
```

**メモリ使用量**: 約16GB VRAM

### 5.2 Ollama起動（Option 2）

```bash
# バックグラウンドで起動
ollama serve &

# 動作確認
curl http://localhost:11434/api/generate -d '{
  "model": "gpt-oss:20b",
  "prompt": "Hello",
  "stream": false
}'
```

**Backend側の`.env`を修正**:

```bash
# Ollama使用時
LLM_BASE_URL=http://localhost:11434/v1
```

---

## 6. Backendサーバー起動

### 6.1 開発モード

```bash
cd ~/Projects/rpaper-aireader/backend
source venv/bin/activate

# Uvicornで起動
uvicorn main:app --host 0.0.0.0 --port 8080 --reload
```

**アクセス**:
- API: http://localhost:8080
- ドキュメント: http://localhost:8080/docs

### 6.2 本番モード

```bash
# Gunicorn + Uvicorn workers
gunicorn main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8080 \
  --timeout 120 \
  --access-logfile -
```

---

## 7. Frontend環境構築

### 7.1 Node.jsパッケージインストール

```bash
cd ~/Projects/rpaper-aireader/frontend

# Next.jsプロジェクト作成（初回のみ）
npx create-next-app@latest . \
  --typescript \
  --tailwind \
  --app \
  --no-src-dir \
  --import-alias "@/*"

# 追加依存パッケージインストール
npm install \
  zustand@4.5.5 \
  @tanstack/react-query@5.56.2 \
  axios@1.7.7 \
  pdfjs-dist@4.7.76 \
  nanoid@5.0.7

# shadcn/ui
npx shadcn@latest init
npx shadcn@latest add button card input textarea
```

### 7.2 `.env`設定

```bash
cat > .env << 'EOF'
VITE_API_URL=http://localhost:8080
VITE_WS_URL=ws://localhost:8080
EOF
```

### 7.3 PDF.js workerコピー

```bash
# public/にworkerファイルをコピー
cp node_modules/pdfjs-dist/build/pdf.worker.min.js public/
```

---

## 8. Frontend起動

### 8.1 開発モード

```bash
cd ~/Projects/rpaper-aireader/frontend

npm run dev
```

**アクセス**: http://localhost:3000

### 8.2 本番ビルド

```bash
# ビルド
npm run build

# プレビュー
npm run preview

# 本番サーブ（Nginxなど）
npx serve -s dist -l 3000
```

---

## 9. 統合起動スクリプト

### 9.1 `start-all.sh`（開発用）

```bash
cat > ~/Projects/rpaper-aireader/start-all.sh << 'EOF'
#!/bin/bash

# rpaper-aireader 統合起動スクリプト

PROJECT_ROOT="$HOME/Projects/rpaper-aireader"
cd "$PROJECT_ROOT"

echo "🚀 Starting rpaper-aireader..."

# 1. Ollama起動
echo "📦 Starting Ollama..."
ollama serve &
OLLAMA_PID=$!
sleep 5

# 2. Backend起動
echo "🐍 Starting Backend..."
cd backend
source venv/bin/activate
uvicorn main:app --host 0.0.0.0 --port 8080 --reload &
BACKEND_PID=$!
cd ..

# 3. Frontend起動
echo "⚛️  Starting Frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo "✅ All services started!"
echo "   - Ollama:   http://localhost:11434"
echo "   - Backend:  http://localhost:8080"
echo "   - Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop all services"

# シグナルハンドリング
trap "kill $OLLAMA_PID $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM

wait
EOF

chmod +x ~/Projects/rpaper-aireader/start-all.sh
```

### 9.2 起動

```bash
~/Projects/rpaper-aireader/start-all.sh
```

---

## 10. macOS固有の設定

### 10.1 Metal Performance Shaders (MPS)

macOSのGPUアクセラレーションを有効化:

```bash
# Pythonで確認
python3 << 'EOF'
import torch
print("MPS available:", torch.backends.mps.is_available())
print("MPS built:", torch.backends.mps.is_built())
EOF
```

### 10.2 メモリ管理

macOSでは大規模モデル実行時にメモリ不足になる可能性があります:

```bash
# Swapを確認
sysctl vm.swapusage

# Activity Monitorで監視
open -a "Activity Monitor"
```

**対策**:
- 不要なアプリケーションを終了
- GPU memory utilizationを0.85以下に設定
- gpt-oss-20bの代わりにOllamaの量子化版を使用

### 10.3 ファイアウォール設定

```bash
# ポート8080, 8000を許可（必要に応じて）
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --add $(which uvicorn)
sudo /usr/libexec/ApplicationFirewall/socketfilterfw --unblock $(which uvicorn)
```

---

## 11. トラブルシューティング

### 11.1 vLLMがmacOSで動かない

**症状**: `vllm serve`でエラー

**対策**:
```bash
# Ollamaに切り替え
ollama serve
ollama pull gpt-oss:20b

# .envを修正
LLM_BASE_URL=http://localhost:11434/v1
```

### 11.2 ChromaDBの永続化エラー

**症状**: `chroma_db`に保存されない

**対策**:
```bash
# ディレクトリ権限確認
ls -la data/chroma_db

# 再作成
rm -rf data/chroma_db
mkdir -p data/chroma_db
```

### 11.3 PDF.js workerエラー

**症状**: Frontend起動時に`pdf.worker`が見つからない

**対策**:
```bash
cd frontend
cp node_modules/pdfjs-dist/build/pdf.worker.min.js public/

# vite.config.tsで明示的に設定
# publicDir: 'public'
```

### 11.4 メモリ不足

**症状**: モデルロード時にクラッシュ

**対策**:
```bash
# 1. Ollamaの量子化モデル使用
ollama pull gpt-oss:20b-q4  # 約6GBに削減

# 2. バッチサイズ削減
# backend/core/config.py
EMBEDDING_BATCH_SIZE=16  # デフォルト32から削減
```

---

## 12. systemd/launchdでサービス化（本番）

### 12.1 launchd設定（macOS）

#### Backend用 plist

```bash
cat > ~/Library/LaunchAgents/com.rpaper.backend.plist << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.rpaper.backend</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/YOUR_USER/Projects/rpaper-aireader/backend/venv/bin/uvicorn</string>
        <string>main:app</string>
        <string>--host</string>
        <string>0.0.0.0</string>
        <string>--port</string>
        <string>8080</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/YOUR_USER/Projects/rpaper-aireader/backend</string>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/tmp/rpaper-backend.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/rpaper-backend-error.log</string>
</dict>
</plist>
EOF

# 読み込み
launchctl load ~/Library/LaunchAgents/com.rpaper.backend.plist

# 確認
launchctl list | grep rpaper
```

---

## 13. パフォーマンスチューニング

### 13.1 推奨設定（Mac Studio M2 Ultra, 64GB RAM）

```bash
# .env
DEVICE=mps
USE_FP16=true
LLM_GPU_MEMORY_UTILIZATION=0.9

# Chromaバッチサイズ
CHROMA_BATCH_SIZE=1000

# Uvicorn workers
UVICORN_WORKERS=4
```

### 13.2 ベンチマーク

```bash
# PDFアップロード（10ページ）
# 期待値: 15-20秒

# クエリ応答
# 期待値: 5-7秒
```

---

## 14. バックアップ

```bash
# Vector DBバックアップ
tar -czf chroma_backup_$(date +%Y%m%d).tar.gz data/chroma_db/

# PDFバックアップ
tar -czf pdfs_backup_$(date +%Y%m%d).tar.gz data/pdfs/
```

---

## 15. まとめチェックリスト

✅ Python 3.11+インストール済み  
✅ Node.js 20.x インストール済み  
✅ Backend依存パッケージインストール済み  
✅ Frontend依存パッケージインストール済み  
✅ BGE-M3, BGE-Rerankerダウンロード済み  
✅ gpt-oss-20b (Ollama)ダウンロード済み  
✅ `.env`ファイル設定済み  
✅ Ollamaサーバー起動  
✅ Backendサーバー起動（http://localhost:8080）  
✅ Frontendサーバー起動（http://localhost:3000）  
✅ 動作確認: PDFアップロード→質問→回答表示

**次のステップ**: `project-structure.md`で完全なファイル構成とテンプレートを定義。
