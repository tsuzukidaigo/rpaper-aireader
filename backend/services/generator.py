"""
LLM生成サービス (Transformers経由でローカルモデル使用)
"""
from typing import List, Dict
import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from core.config import settings
import logging

logger = logging.getLogger(__name__)


class Generator:
    """ローカルLLMを使用した回答生成"""
    
    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = None
        self.tokenizer = None
        
        # 遅延読み込み（初回使用時に読み込む）
        logger.info("Generator initialized (model will load on first use)")
    
    def _ensure_model_loaded(self):
        """モデルが未読み込みの場合は読み込む"""
        if self.model is None:
            logger.info("Loading model for the first time...")
            try:
                # モデルとトークナイザーを読み込み
                self.tokenizer = AutoTokenizer.from_pretrained(
                    settings.llm_model_name,
                    trust_remote_code=True
                )
                self.model = AutoModelForCausalLM.from_pretrained(
                    settings.llm_model_name,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                    device_map="auto" if self.device == "cuda" else None,
                    trust_remote_code=True
                )
                if self.device == "cpu":
                    self.model = self.model.to(self.device)
                self.model.eval()
                logger.info(f"Model loaded successfully on {self.device}")
            except Exception as e:
                logger.error(f"Failed to load model: {e}")
                self.model = "fallback"
                self.tokenizer = None
    
    def generate(
        self,
        query: str,
        context_docs: List[Dict],
        additional_context: str = None
    ) -> str:
        """
        RAGベースの回答生成
        
        Args:
            query: ユーザーのクエリ
            context_docs: 検索された関連ドキュメント
            additional_context: 追加のコンテキスト
            
        Returns:
            生成された回答
        """
        self._ensure_model_loaded()
        
        # フォールバックモード
        if self.model == "fallback":
            context_parts = []
            for i, doc in enumerate(context_docs, 1):
                page = doc['metadata'].get('page_number', 'unknown')
                text = doc['text'][:200]
                context_parts.append(f"[ページ {page}] {text}")
            
            return f"""質問: {query}

関連する文書から以下の情報が見つかりました:

{chr(10).join(context_parts)}

（注: 現在モデルが読み込み中のため、簡易的な応答です。関連ドキュメントを参照してください。）"""
        
        # コンテキストを構築
        context_parts = []
        for i, doc in enumerate(context_docs, 1):
            page = doc['metadata'].get('page_number', 'unknown')
            text = doc['text'][:500]  # 長すぎる場合は切り詰め
            context_parts.append(f"[Document {i}, Page {page}]\n{text}")
        
        context_text = "\n\n".join(context_parts)
        
        # プロンプト作成
        prompt = f"""Based on the following context from a research paper, please answer the question.

Context:
{context_text}

Question: {query}

Answer:"""
        
        # 生成
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=settings.llm_max_tokens,
                temperature=settings.llm_temperature,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
        
        # 回答を抽出
        generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # プロンプト部分を削除
        if "Answer:" in generated_text:
            answer = generated_text.split("Answer:")[-1].strip()
        else:
            answer = generated_text[len(prompt):].strip()
        
        return answer
    
    def translate(self, text: str, target_lang: str = "ja") -> str:
        """
        テキストを翻訳
        
        Args:
            text: 翻訳するテキスト
            target_lang: ターゲット言語
            
        Returns:
            翻訳されたテキスト
        """
        self._ensure_model_loaded()
        
        if self.model == "fallback":
            return f"（翻訳機能は準備中です）\n\n原文: {text}"
        
        prompt = f"Translate the following text to {target_lang}:\n\n{text}\n\nTranslation:"
        
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=1024,
                temperature=0.3,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
        
        generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        if "Translation:" in generated_text:
            translation = generated_text.split("Translation:")[-1].strip()
        else:
            translation = generated_text[len(prompt):].strip()
        
        return translation
    
    def summarize(self, texts: List[str]) -> str:
        """
        テキストを要約
        
        Args:
            texts: 要約するテキストのリスト
            
        Returns:
            要約テキスト
        """
        self._ensure_model_loaded()
        
        if self.model == "fallback":
            return "（要約機能は準備中です）"
        
        combined_text = "\n\n".join(texts)
        
        prompt = f"Summarize the following text concisely:\n\n{combined_text}\n\nSummary:"
        
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=512,
                temperature=0.5,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id
            )
        
        generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        if "Summary:" in generated_text:
            summary = generated_text.split("Summary:")[-1].strip()
        else:
            summary = generated_text[len(prompt):].strip()
        
        return summary
