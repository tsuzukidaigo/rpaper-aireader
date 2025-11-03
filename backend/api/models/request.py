"""
リクエストモデル
"""
from pydantic import BaseModel
from typing import Optional


class QueryRequest(BaseModel):
    """質問リクエスト"""
    pdf_id: str
    query: str
    context: Optional[str] = None


class TranslateRequest(BaseModel):
    """翻訳リクエスト"""
    text: str
    target_lang: str = "ja"


class SummarizeRequest(BaseModel):
    """要約リクエスト"""
    pdf_id: str
    start_page: Optional[int] = None
    end_page: Optional[int] = None
