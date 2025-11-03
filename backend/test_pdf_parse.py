"""
PDFパーサーのテスト
"""
import sys
from pathlib import Path

# PDFファイルのパスを引数から取得
if len(sys.argv) < 2:
    print("Usage: python test_pdf_parse.py <pdf_file>")
    sys.exit(1)

pdf_path = Path(sys.argv[1])
if not pdf_path.exists():
    print(f"Error: File not found: {pdf_path}")
    sys.exit(1)

print(f"Testing PDF: {pdf_path}")
print(f"File size: {pdf_path.stat().st_size / 1024:.2f} KB")
print("-" * 60)

# PDFパーサーをインポートして実行
from services.pdf_parser import PDFParser

parser = PDFParser()
print("Parsing PDF...")
chunks = parser.parse(pdf_path)

print(f"\nTotal chunks extracted: {len(chunks)}")
print("-" * 60)

for i, chunk in enumerate(chunks[:3], 1):  # 最初の3チャンクを表示
    print(f"\nChunk {i}:")
    print(f"Page: {chunk['page']}")
    print(f"Text length: {len(chunk['text'])} characters")
    print(f"Text preview: {chunk['text'][:200]}...")
    print("-" * 60)

if len(chunks) == 0:
    print("\nWARNING: No text extracted from PDF!")
    print("This PDF might be image-only or corrupted.")
