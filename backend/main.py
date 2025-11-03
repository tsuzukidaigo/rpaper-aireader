"""
FastAPI メインアプリケーション
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from core.config import settings
from api.routes import pdf, query

# FastAPIアプリケーション
app = FastAPI(
    title="rpaper-aireader API",
    description="AI-powered PDF Research Paper Reader",
    version="1.0.0"
)

# CORS設定
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # フロントエンドのURL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ルーターを登録
app.include_router(pdf.router)
app.include_router(query.router)


@app.get("/")
async def root():
    """ヘルスチェック"""
    return {"status": "ok", "message": "rpaper-aireader API is running"}


@app.get("/health")
async def health():
    """ヘルスチェック"""
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
