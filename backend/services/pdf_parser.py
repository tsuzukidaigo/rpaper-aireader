"""
PDFパーサーサービス (Docling統合)
"""
from pathlib import Path
from typing import List, Dict
from docling.document_converter import DocumentConverter
import logging

logger = logging.getLogger(__name__)


class PDFParser:
    """Doclingを使用したPDFパーサー"""
    
    def __init__(self):
        self.converter = None
        logger.info("PDFParser initialized (converter will load on first use)")
    
    def _ensure_converter_loaded(self):
        """コンバーターが未読み込みの場合は読み込む"""
        if self.converter is None:
            logger.info("Loading Docling DocumentConverter...")
            
            # シンプルな設定で初期化（OCRはデフォルトで試みられる）
            self.converter = DocumentConverter()
            logger.info("DocumentConverter loaded successfully")
    
    def parse(self, pdf_path: Path) -> List[Dict[str, any]]:
        """
        PDFをパースしてテキストとメタデータを抽出
        
        Args:
            pdf_path: PDFファイルパス
            
        Returns:
            各ページの情報を含む辞書のリスト
        """
        self._ensure_converter_loaded()
        result = self.converter.convert(str(pdf_path))
        
        chunks = []
        
        # ドキュメントからテキストを抽出
        logger.info(f"Processing PDF with {len(result.pages) if hasattr(result, 'pages') else 0} pages")
        for page_num, page in enumerate(result.pages, start=1):
            page_text = page.text if hasattr(page, 'text') else ""
            
            if page_text.strip():
                chunks.append({
                    "page": page_num,
                    "text": page_text,
                    "metadata": {
                        "page_number": page_num,
                        "source": pdf_path.name
                    }
                })
                logger.debug(f"Page {page_num}: extracted {len(page_text)} characters")
            else:
                logger.warning(f"Page {page_num}: no text extracted")
        
        logger.info(f"Total chunks extracted: {len(chunks)}")
        return chunks
    
    def get_metadata(self, pdf_path: Path) -> Dict[str, any]:
        """
        PDFのメタデータを取得
        
        Args:
            pdf_path: PDFファイルパス
            
        Returns:
            メタデータ辞書
        """
        self._ensure_converter_loaded()
        result = self.converter.convert(str(pdf_path))
        
        metadata = {
            "filename": pdf_path.name,
            "title": getattr(result, 'title', None),
            "authors": getattr(result, 'authors', []),
            "page_count": len(result.pages) if hasattr(result, 'pages') else 0,
            "file_size": pdf_path.stat().st_size
        }
        
        return metadata
