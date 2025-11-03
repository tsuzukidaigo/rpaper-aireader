# フロントエンド実装仕様書

**プロジェクト**: rpaper-aireader Frontend  
**フレームワーク**: Next.js 14 (App Router) + TypeScript  
**更新日**: 2025年10月30日

---

## 1. 技術スタック

| カテゴリ | 技術 | 用途 |
|---------|------|------|
| **コアフレームワーク** | Next.js 14.2+ (App Router) | フルスタックReact |
| **言語** | TypeScript 5.0+ | 型安全性 |
| **PDF表示** | PDF.js 4.0+ | PDF描画・テキスト選択 |
| **状態管理** | Zustand 4.5+ | グローバル状態 |
| **サーバー状態** | TanStack Query (React Query) 5.0+ | API通信・キャッシュ |
| **ルーティング** | Next.js App Router | ファイルベースルーティング |
| **スタイリング** | Tailwind CSS 3.4+ | ユーティリティCSS |
| **UIコンポーネント** | shadcn/ui | アクセシブルなコンポーネント |
| **WebSocket** | native WebSocket API | ストリーミング |
| **ビルドツール** | Next.js (内蔵Turbopack) | 高速開発 |

---

## 2. プロジェクト構造

```
frontend/
├── public/
│   ├── pdf.worker.min.js      # PDF.js worker
│   └── favicon.ico
│
├── app/
│   ├── layout.tsx             # ルートレイアウト
│   ├── page.tsx               # トップページ
│   ├── pdf/
│   │   └── [id]/
│   │       └── page.tsx       # PDF表示ページ
│   ├── api/                   # API Routes
│   │   ├── upload/
│   │   │   └── route.ts
│   │   └── query/
│   │       └── route.ts
│   └── globals.css
│
├── src/
│   │
│   ├── components/            # UIコンポーネント
│   │   ├── Layout/
│   │   │   ├── Header.tsx
│   │   │   ├── Sidebar.tsx
│   │   │   └── MainLayout.tsx
│   │   │
│   │   ├── PDFViewer/
│   │   │   ├── PDFViewer.tsx           # PDFビューアメイン
│   │   │   ├── PDFPage.tsx             # 単一ページ描画
│   │   │   ├── TextSelectionLayer.tsx  # テキスト選択
│   │   │   ├── HighlightLayer.tsx      # 引用ハイライト
│   │   │   └── PDFControls.tsx         # ズーム・ページ操作
│   │   │
│   │   ├── ChatPanel/
│   │   │   ├── ChatPanel.tsx           # チャットUI
│   │   │   ├── MessageList.tsx         # メッセージリスト
│   │   │   ├── Message.tsx             # 単一メッセージ
│   │   │   ├── InputBox.tsx            # 質問入力
│   │   │   ├── SourceCard.tsx          # 引用元カード
│   │   │   └── StreamingMessage.tsx    # ストリーミング表示
│   │   │
│   │   ├── Upload/
│   │   │   ├── UploadButton.tsx
│   │   │   ├── UploadModal.tsx
│   │   │   └── ProgressBar.tsx
│   │   │
│   │   ├── PDFList/
│   │   │   ├── PDFList.tsx
│   │   │   └── PDFListItem.tsx
│   │   │
│   │   └── ui/                # shadcn/ui components
│   │       ├── button.tsx
│   │       ├── card.tsx
│   │       ├── input.tsx
│   │       └── ...
│   │
│   ├── hooks/                 # カスタムフック
│   │   ├── useUpload.ts
│   │   ├── useQuery.ts
│   │   ├── useWebSocket.ts
│   │   ├── usePDFViewer.ts
│   │   ├── useTextSelection.ts
│   │   └── useHighlight.ts
│   │
│   ├── services/              # API通信
│   │   ├── api.ts            # Axios instance
│   │   ├── pdfService.ts     # PDF操作API
│   │   └── queryService.ts   # 質問API
│   │
│   ├── stores/               # Zustand stores
│   │   ├── usePDFStore.ts    # PDF状態
│   │   ├── useChatStore.ts   # チャット履歴
│   │   └── useUIStore.ts     # UI状態
│   │
│   ├── types/                # 型定義
│   │   ├── pdf.ts
│   │   ├── query.ts
│   │   └── api.ts
│   │
│   └── lib/                  # ユーティリティ
│       ├── utils.ts
│       ├── pdfUtils.ts
│       └── highlightUtils.ts
│
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.js
└── .env.example
```

---

## 3. 型定義 (`types/`)

### 3.1 PDF関連 (`types/pdf.ts`)

```typescript
export interface PDFInfo {
  pdf_id: string;
  filename: string;
  pages: number;
  upload_date: string;
}

export interface PDFMetadata extends PDFInfo {
  chunks: number;
  file_size: number;
  sections: Section[];
}

export interface Section {
  name: string;
  page: number;
}

export interface TextSelection {
  text: string;
  pageNumber: number;
  rect: DOMRect;
}

export interface Highlight {
  page: number;
  text: string;
  color: string;
  id: string;
}
```

### 3.2 クエリ関連 (`types/query.ts`)

```typescript
export interface QueryRequest {
  question: string;
  pdf_id: string;
  context?: string;
  top_k?: number;
  top_n?: number;
}

export interface QueryResponse {
  answer: string;
  sources: Source[];
  metrics?: QueryMetrics;
}

export interface Source {
  text: string;
  page: number;
  section?: string;
  score: number;
}

export interface QueryMetrics {
  embedding_time: number;
  retrieval_time: number;
  rerank_time: number;
  generation_time: number;
  total_time: number;
}

export interface Message {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  sources?: Source[];
  timestamp: Date;
  streaming?: boolean;
}
```

---

## 4. 状態管理 (Zustand)

### 4.1 PDF Store (`stores/usePDFStore.ts`)

```typescript
import { create } from 'zustand';
import { PDFInfo, PDFMetadata, TextSelection } from '@/types/pdf';

interface PDFState {
  // PDF一覧
  pdfs: PDFInfo[];
  setPdfs: (pdfs: PDFInfo[]) => void;
  
  // 選択中のPDF
  selectedPdf: PDFMetadata | null;
  setSelectedPdf: (pdf: PDFMetadata | null) => void;
  
  // ビューア状態
  currentPage: number;
  totalPages: number;
  scale: number;
  setCurrentPage: (page: number) => void;
  setScale: (scale: number) => void;
  
  // テキスト選択
  textSelection: TextSelection | null;
  setTextSelection: (selection: TextSelection | null) => void;
  
  // ハイライト
  highlights: Highlight[];
  addHighlight: (highlight: Highlight) => void;
  clearHighlights: () => void;
}

export const usePDFStore = create<PDFState>((set) => ({
  pdfs: [],
  setPdfs: (pdfs) => set({ pdfs }),
  
  selectedPdf: null,
  setSelectedPdf: (pdf) => set({ 
    selectedPdf: pdf,
    totalPages: pdf?.pages || 0,
    currentPage: 1,
  }),
  
  currentPage: 1,
  totalPages: 0,
  scale: 1.0,
  setCurrentPage: (page) => set({ currentPage: page }),
  setScale: (scale) => set({ scale }),
  
  textSelection: null,
  setTextSelection: (selection) => set({ textSelection: selection }),
  
  highlights: [],
  addHighlight: (highlight) => set((state) => ({
    highlights: [...state.highlights, highlight],
  })),
  clearHighlights: () => set({ highlights: [] }),
}));
```

### 4.2 Chat Store (`stores/useChatStore.ts`)

```typescript
import { create } from 'zustand';
import { Message } from '@/types/query';

interface ChatState {
  messages: Message[];
  addMessage: (message: Message) => void;
  updateMessage: (id: string, content: string) => void;
  clearMessages: () => void;
  
  isStreaming: boolean;
  setIsStreaming: (streaming: boolean) => void;
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [],
  
  addMessage: (message) => set((state) => ({
    messages: [...state.messages, message],
  })),
  
  updateMessage: (id, content) => set((state) => ({
    messages: state.messages.map((msg) =>
      msg.id === id ? { ...msg, content } : msg
    ),
  })),
  
  clearMessages: () => set({ messages: [] }),
  
  isStreaming: false,
  setIsStreaming: (streaming) => set({ isStreaming: streaming }),
}));
```

---

## 5. API通信 (React Query)

### 5.1 サービス層 (`services/queryService.ts`)

```typescript
import axios from 'axios';
import { QueryRequest, QueryResponse } from '@/types/query';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8080',
  timeout: 60000,
});

export const queryService = {
  async query(request: QueryRequest): Promise<QueryResponse> {
    const { data } = await api.post<QueryResponse>('/api/query', request);
    return data;
  },
  
  async translate(text: string, pdfId: string): Promise<{ translated: string }> {
    const { data } = await api.post('/api/translate', {
      text,
      pdf_id: pdfId,
      target_language: 'ja',
    });
    return data;
  },
};
```

### 5.2 カスタムフック (`hooks/useQuery.ts`)

```typescript
import { useMutation } from '@tanstack/react-query';
import { queryService } from '@/services/queryService';
import { QueryRequest } from '@/types/query';
import { useChatStore } from '@/stores/useChatStore';
import { nanoid } from 'nanoid';

export function useQuery() {
  const { addMessage } = useChatStore();
  
  const mutation = useMutation({
    mutationFn: (request: QueryRequest) => queryService.query(request),
    
    onMutate: (request) => {
      // ユーザーメッセージを追加
      addMessage({
        id: nanoid(),
        type: 'user',
        content: request.question,
        timestamp: new Date(),
      });
    },
    
    onSuccess: (response) => {
      // アシスタントメッセージを追加
      addMessage({
        id: nanoid(),
        type: 'assistant',
        content: response.answer,
        sources: response.sources,
        timestamp: new Date(),
      });
    },
    
    onError: (error) => {
      console.error('Query failed:', error);
      addMessage({
        id: nanoid(),
        type: 'assistant',
        content: 'エラー: 回答の生成に失敗しました。',
        timestamp: new Date(),
      });
    },
  });
  
  return mutation;
}
```

---

## 6. PDF.js統合

### 6.1 PDFビューア (`components/PDFViewer/PDFViewer.tsx`)

```typescript
import { useEffect, useRef, useState } from 'react';
import * as pdfjsLib from 'pdfjs-dist';
import { PDFPage } from './PDFPage';
import { TextSelectionLayer } from './TextSelectionLayer';
import { HighlightLayer } from './HighlightLayer';
import { usePDFStore } from '@/stores/usePDFStore';

// PDF.js worker設定
pdfjsLib.GlobalWorkerOptions.workerSrc = '/pdf.worker.min.js';

interface PDFViewerProps {
  pdfUrl: string;
}

export function PDFViewer({ pdfUrl }: PDFViewerProps) {
  const [pdfDoc, setPdfDoc] = useState<pdfjsLib.PDFDocumentProxy | null>(null);
  const { currentPage, scale, setSelectedPdf } = usePDFStore();
  const containerRef = useRef<HTMLDivElement>(null);
  
  useEffect(() => {
    const loadPdf = async () => {
      const loadingTask = pdfjsLib.getDocument(pdfUrl);
      const doc = await loadingTask.promise;
      setPdfDoc(doc);
      
      // メタデータ更新
      setSelectedPdf({
        pdf_id: extractPdfId(pdfUrl),
        filename: extractFilename(pdfUrl),
        pages: doc.numPages,
        // ... その他のメタデータ
      });
    };
    
    loadPdf();
  }, [pdfUrl]);
  
  if (!pdfDoc) {
    return <div>Loading PDF...</div>;
  }
  
  return (
    <div ref={containerRef} className="pdf-viewer">
      <PDFPage
        page={pdfDoc._pdfInfo.numPages >= currentPage ? currentPage : 1}
        scale={scale}
        pdfDoc={pdfDoc}
      />
      <TextSelectionLayer containerRef={containerRef} />
      <HighlightLayer />
    </div>
  );
}
```

### 6.2 テキスト選択 (`hooks/useTextSelection.ts`)

```typescript
import { useEffect } from 'react';
import { usePDFStore } from '@/stores/usePDFStore';

export function useTextSelection(containerRef: React.RefObject<HTMLElement>) {
  const { setTextSelection, currentPage } = usePDFStore();
  
  useEffect(() => {
    const handleSelection = () => {
      const selection = window.getSelection();
      if (!selection || selection.isCollapsed) {
        setTextSelection(null);
        return;
      }
      
      const text = selection.toString().trim();
      if (!text) return;
      
      const range = selection.getRangeAt(0);
      const rect = range.getBoundingClientRect();
      
      setTextSelection({
        text,
        pageNumber: currentPage,
        rect,
      });
    };
    
    document.addEventListener('mouseup', handleSelection);
    return () => document.removeEventListener('mouseup', handleSelection);
  }, [currentPage, setTextSelection]);
}
```

### 6.3 ハイライト (`components/PDFViewer/HighlightLayer.tsx`)

```typescript
import { usePDFStore } from '@/stores/usePDFStore';

export function HighlightLayer() {
  const { highlights, currentPage } = usePDFStore();
  
  const pageHighlights = highlights.filter((h) => h.page === currentPage);
  
  return (
    <div className="highlight-layer absolute inset-0 pointer-events-none">
      {pageHighlights.map((highlight) => (
        <div
          key={highlight.id}
          className="highlight"
          style={{
            position: 'absolute',
            backgroundColor: highlight.color,
            opacity: 0.3,
            // 座標計算は実装で調整
          }}
        />
      ))}
    </div>
  );
}
```

---

## 7. WebSocketストリーミング

### 7.1 WebSocketフック (`hooks/useWebSocket.ts`)

```typescript
import { useEffect, useRef, useState } from 'react';
import { useChatStore } from '@/stores/useChatStore';
import { nanoid } from 'nanoid';

interface UseWebSocketOptions {
  url: string;
  onToken: (token: string) => void;
  onSources: (sources: any[]) => void;
  onDone: () => void;
}

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const { addMessage, updateMessage, setIsStreaming } = useChatStore();
  
  const connect = () => {
    const ws = new WebSocket('ws://localhost:8080/ws/stream');
    
    ws.onopen = () => {
      setIsConnected(true);
      console.log('WebSocket connected');
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      
      if (data.type === 'token') {
        // トークンを追加
        const currentId = wsRef.current?.currentMessageId;
        if (currentId) {
          updateMessage(currentId, (prev) => prev + data.data);
        }
      } else if (data.type === 'sources') {
        // 引用元を追加
        // TODO: メッセージにsourcesを追加
      } else if (data.type === 'done') {
        setIsStreaming(false);
      }
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
    
    ws.onclose = () => {
      setIsConnected(false);
      console.log('WebSocket disconnected');
    };
    
    wsRef.current = ws;
  };
  
  const sendQuery = (question: string, pdfId: string) => {
    if (!wsRef.current || !isConnected) return;
    
    // ユーザーメッセージ
    addMessage({
      id: nanoid(),
      type: 'user',
      content: question,
      timestamp: new Date(),
    });
    
    // アシスタントメッセージ（空）
    const assistantId = nanoid();
    addMessage({
      id: assistantId,
      type: 'assistant',
      content: '',
      timestamp: new Date(),
      streaming: true,
    });
    
    wsRef.current.currentMessageId = assistantId;
    setIsStreaming(true);
    
    // クエリ送信
    wsRef.current.send(JSON.stringify({ question, pdf_id: pdfId }));
  };
  
  useEffect(() => {
    return () => {
      wsRef.current?.close();
    };
  }, []);
  
  return { connect, sendQuery, isConnected };
}
```

---

## 8. UIコンポーネント実装

### 8.1 チャットパネル (`components/ChatPanel/ChatPanel.tsx`)

```typescript
import { MessageList } from './MessageList';
import { InputBox } from './InputBox';
import { useChatStore } from '@/stores/useChatStore';
import { usePDFStore } from '@/stores/usePDFStore';
import { useQuery } from '@/hooks/useQuery';

export function ChatPanel() {
  const { messages } = useChatStore();
  const { selectedPdf, textSelection } = usePDFStore();
  const queryMutation = useQuery();
  
  const handleSubmit = (question: string) => {
    if (!selectedPdf) return;
    
    queryMutation.mutate({
      question,
      pdf_id: selectedPdf.pdf_id,
      context: textSelection?.text,
    });
  };
  
  return (
    <div className="chat-panel flex flex-col h-full">
      <div className="messages flex-1 overflow-y-auto p-4">
        <MessageList messages={messages} />
      </div>
      <div className="input-area p-4 border-t">
        <InputBox
          onSubmit={handleSubmit}
          disabled={!selectedPdf || queryMutation.isPending}
          placeholder={
            textSelection
              ? `"${textSelection.text.slice(0, 30)}..." について質問`
              : 'PDFについて質問してください'
          }
        />
      </div>
    </div>
  );
}
```

### 8.2 入力ボックス (`components/ChatPanel/InputBox.tsx`)

```typescript
import { useState, KeyboardEvent } from 'react';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';

interface InputBoxProps {
  onSubmit: (question: string) => void;
  disabled?: boolean;
  placeholder?: string;
}

export function InputBox({ onSubmit, disabled, placeholder }: InputBoxProps) {
  const [input, setInput] = useState('');
  
  const handleSubmit = () => {
    if (!input.trim()) return;
    onSubmit(input);
    setInput('');
  };
  
  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };
  
  return (
    <div className="flex gap-2">
      <Textarea
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={handleKeyDown}
        placeholder={placeholder}
        disabled={disabled}
        className="flex-1"
        rows={3}
      />
      <Button
        onClick={handleSubmit}
        disabled={disabled || !input.trim()}
      >
        送信
      </Button>
    </div>
  );
}
```

---

## 9. レイアウト

### 9.1 ルートレイアウト (`app/layout.tsx`)

```typescript
import type { Metadata } from 'next';
import { Inter } from 'next/font/google';
import './globals.css';
import { Providers } from './providers';

const inter = Inter({ subsets: ['latin'] });

export const metadata: Metadata = {
  title: 'rpaper-aireader',
  description: 'AI-powered PDF research paper reader',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja">
      <body className={inter.className}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
```

### 9.2 トップページ (`app/page.tsx`)

```typescript
'use client';
import { PDFViewer } from '@/components/PDFViewer/PDFViewer';
import { ChatPanel } from '@/components/ChatPanel/ChatPanel';
import { usePDFStore } from '@/stores/usePDFStore';
import { Header } from '@/components/Layout/Header';
import { Sidebar } from '@/components/Layout/Sidebar';

export default function Home() {
  const { selectedPdf } = usePDFStore();
  
  return (
    <div className="flex flex-col h-screen">
      <Header />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar />
        <main className="flex-1 overflow-hidden">
          <div className="flex h-full">
            {/* PDF表示エリア（60%） */}
            <div className="w-3/5 border-r">
              {selectedPdf ? (
                <PDFViewer pdfUrl={`/api/pdf/${selectedPdf.pdf_id}/content`} />
              ) : (
                <div className="flex items-center justify-center h-full">
                  PDFを選択してください
                </div>
              )}
            </div>
            
            {/* チャットエリア（40%） */}
            <div className="w-2/5">
              <ChatPanel />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}
```

---

## 10. 環境設定

### 10.1 `.env.example`

```bash
VITE_API_URL=http://localhost:8080
VITE_WS_URL=ws://localhost:8080
```

### 10.2 `next.config.js`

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

---

## 11. まとめ

このフロントエンド仕様により以下が実現されます:

✅ **PDF.js統合**: テキスト選択・ハイライト  
✅ **Zustand状態管理**: グローバル状態の一元管理  
✅ **React Query**: API通信・キャッシュ  
✅ **WebSocketストリーミング**: リアルタイム回答表示  
✅ **TypeScript**: 型安全な開発  
✅ **Tailwind CSS**: 迅速なスタイリング

**次のステップ**: `deployment.md`で環境構築手順を定義。
