"""
レスポンスモデル
"""
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime


class Source(BaseModel):
    """引用ソース"""
    page: int
    text: str
    score: float


class QueryResponse(BaseModel):
    """質問レスポンス"""
    answer: str
    sources: List[Source]


class PDFMetadata(BaseModel):
    """PDFメタデータ"""
    pdf_id: str
    filename: str
    title: Optional[str] = None
    authors: Optional[List[str]] = None
    upload_date: datetime
    pages: int
    size: int


class PDFListResponse(BaseModel):
    """PDF一覧レスポンス"""
    pdfs: List[PDFMetadata]


class UploadResponse(BaseModel):
    """アップロードレスポンス"""
    pdf_id: str
    filename: str
    message: str


class TranslateResponse(BaseModel):
    """翻訳レスポンス"""
    translated_text: str


class SummarizeResponse(BaseModel):
    """要約レスポンス"""
    summary: str
