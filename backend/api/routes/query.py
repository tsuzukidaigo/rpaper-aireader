"""
クエリAPI
"""
from fastapi import APIRouter, HTTPException

from api.models.request import QueryRequest, TranslateRequest, SummarizeRequest
from api.models.response import QueryResponse, TranslateResponse, SummarizeResponse, Source
from services.retriever import Retriever
from services.reranker import Reranker
from services.generator import Generator

router = APIRouter(prefix="/api", tags=["query"])

# サービスの初期化
retriever = Retriever()
reranker = Reranker()
generator = Generator()


@router.post("/query", response_model=QueryResponse)
async def query_pdf(request: QueryRequest):
    """PDFに対して質問応答"""
    
    try:
        # 関連ドキュメントを検索
        retrieved_docs = retriever.retrieve(request.pdf_id, request.query)
        
        if not retrieved_docs:
            raise HTTPException(status_code=404, detail="関連するドキュメントが見つかりません")
        
        # リランキング
        reranked_docs = reranker.rerank(request.query, retrieved_docs)
        
        # 回答を生成
        answer = generator.generate(
            query=request.query,
            context_docs=reranked_docs,
            additional_context=request.context
        )
        
        # ソースを整形
        sources = []
        for doc in reranked_docs[:3]:  # 上位3つのソースを返す
            sources.append(Source(
                page=doc['metadata'].get('page_number', 0),
                text=doc['text'][:200],  # 最初の200文字
                score=doc.get('rerank_score', 0.0)
            ))
        
        return QueryResponse(
            answer=answer,
            sources=sources
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"クエリ処理エラー: {str(e)}")


@router.post("/translate", response_model=TranslateResponse)
async def translate_text(request: TranslateRequest):
    """テキストを翻訳"""
    
    try:
        translated = generator.translate(request.text, request.target_lang)
        
        return TranslateResponse(
            translated_text=translated
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"翻訳エラー: {str(e)}")


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize_section(request: SummarizeRequest):
    """セクションを要約"""
    
    try:
        # TODO: ページ範囲を指定して要約する実装
        # 現在は簡易実装
        summary = "要約機能は開発中です"
        
        return SummarizeResponse(
            summary=summary
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"要約エラー: {str(e)}")
