"""Text chunking and PDF/document text extraction utilities."""

from io import BytesIO
from typing import List
from pypdf import PdfReader


def chunk_text(text: str, max_chars: int = 600, overlap: int = 100) -> List[str]:
    """Split text into overlapping sentence/word-aware chunks."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: List[str] = []
    start = 0
    length = len(cleaned)
    while start < length:
        end = min(start + max_chars, length)
        if end < length:
            split_pos = cleaned.rfind(". ", start, end)
            if split_pos == -1 or split_pos <= start + max_chars // 3:
                split_pos = cleaned.rfind(" ", start, end)
            if split_pos > start:
                end = split_pos + 1
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= length:
            break
        start = max(end - overlap, start + 1)
    return chunks


def extract_text_from_pdf(raw_bytes: bytes) -> str:
    """Extract plain text from uploaded PDF bytes."""
    reader = PdfReader(BytesIO(raw_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(p.strip() for p in pages if p.strip())
