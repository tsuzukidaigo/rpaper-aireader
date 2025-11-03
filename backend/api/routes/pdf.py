"""
PDF管理API
"""
from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
import shutil
import uuid
from datetime import datetime
from typing import List
import logging

from core.config import settings
from api.models.response import UploadResponse, PDFMetadata, PDFListResponse
from services.pdf_parser import PDFParser
from services.embedder import Embedder
from db.vector_store import VectorStore

router = APIRouter(prefix="/api", tags=["pdf"])
logger = logging.getLogger(__name__)

# サービスの初期化
pdf_parser = PDFParser()
embedder = Embedder()
vector_store = VectorStore()

# PDFメタデータの保存用（簡易実装）
pdf_metadata_store = {}


@router.post("/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    """PDFをアップロードして処理"""
    
    # ファイルタイプチェック
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="PDFファイルのみアップロード可能です")
    
    # 一意のIDを生成
    pdf_id = str(uuid.uuid4())
    
    # ファイルを保存
    pdf_path = settings.pdf_data_dir / f"{pdf_id}.pdf"
    with open(pdf_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        # PDFをパース
        logger.info(f"Parsing PDF: {pdf_id}, filename: {file.filename}")
        chunks = pdf_parser.parse(pdf_path)
        logger.info(f"Parsed {len(chunks)} chunks from PDF")
        
        # チャンクが空の場合のエラー
        if not chunks:
            logger.error(f"No chunks extracted from PDF: {file.filename}")
            if pdf_path.exists():
                pdf_path.unlink()
            raise HTTPException(
                status_code=400, 
                detail="このPDFからテキストを抽出できませんでした。スキャンされた画像のみのPDFの可能性があります。テキストベースのPDFをアップロードしてください。"
            )
        
        # メタデータを取得
        logger.info("Getting PDF metadata")
        metadata = pdf_parser.get_metadata(pdf_path)
        
        # メタデータを保存
        pdf_metadata_store[pdf_id] = {
            "pdf_id": pdf_id,
            "filename": file.filename,
            "title": metadata.get("title"),
            "authors": metadata.get("authors"),
            "upload_date": datetime.now(),
            "pages": metadata.get("page_count", 0),
            "size": metadata.get("file_size", 0)
        }
        
        # ベクトルストアにコレクションを作成
        logger.info("Creating vector store collection")
        vector_store.create_collection(pdf_id)
        
        # テキストを埋め込みベクトルに変換
        texts = [chunk['text'] for chunk in chunks]
        metadatas = [chunk['metadata'] for chunk in chunks]
        
        # 空のテキストリストをチェック
        if not texts:
            logger.error("No text extracted from PDF")
            raise HTTPException(status_code=400, detail="PDFからテキストを抽出できませんでした。画像のみのPDFの可能性があります。")
        
        logger.info(f"Embedding {len(texts)} documents")
        embeddings = embedder.embed_documents(texts)
        logger.info("Embeddings created successfully")
        
        # ベクトルストアに追加
        logger.info("Adding documents to vector store")
        vector_store.add_documents(pdf_id, texts, embeddings, metadatas)
        logger.info("Upload completed successfully")
        
        return UploadResponse(
            pdf_id=pdf_id,
            filename=file.filename,
            message="PDFのアップロードと処理が完了しました"
        )
        
    except Exception as e:
        # エラー時はファイルを削除
        logger.error(f"Error processing PDF: {str(e)}", exc_info=True)
        if pdf_path.exists():
            pdf_path.unlink()
        raise HTTPException(status_code=500, detail=f"PDF処理エラー: {str(e)}")


@router.get("/pdfs", response_model=PDFListResponse)
async def list_pdfs():
    """アップロード済みPDFの一覧を取得"""
    return PDFListResponse(pdfs=list(pdf_metadata_store.values()))


@router.get("/pdf/{pdf_id}", response_model=PDFMetadata)
async def get_pdf_metadata(pdf_id: str):
    """特定のPDFのメタデータを取得"""
    if pdf_id not in pdf_metadata_store:
        raise HTTPException(status_code=404, detail="PDFが見つかりません")
    
    return pdf_metadata_store[pdf_id]


@router.delete("/pdf/{pdf_id}")
async def delete_pdf(pdf_id: str):
    """PDFを削除"""
    if pdf_id not in pdf_metadata_store:
        raise HTTPException(status_code=404, detail="PDFが見つかりません")
    
    # ファイルを削除
    pdf_path = settings.pdf_data_dir / f"{pdf_id}.pdf"
    if pdf_path.exists():
        pdf_path.unlink()
    
    # ベクトルストアから削除
    vector_store.delete_collection(pdf_id)
    
    # メタデータを削除
    del pdf_metadata_store[pdf_id]
    
    return {"message": "PDFを削除しました"}
