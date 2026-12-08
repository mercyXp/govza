"""Knowledge document ingestion and re-indexing."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse
import uuid
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.knowledge.chunking import chunk_text
from app.knowledge.embeddings import generate_embedding
from app.models import KnowledgeChunk, KnowledgeDocument, KnowledgeSource


async def ingest_knowledge_document(
    db: Session,
    *,
    title: str,
    raw_content: str,
    category: str = "guidance",
    source_url: Optional[str] = None,
    institution_id: Optional[uuid.UUID] = None,
    service_id: Optional[uuid.UUID] = None,
    verification_status: str = "pending_review",
    is_published: bool = False,
) -> KnowledgeDocument:
    """Create a knowledge document, link/create its source, chunk it, and generate embeddings."""
    source_id: Optional[uuid.UUID] = None
    if source_url:
        existing_src = db.scalar(select(KnowledgeSource).where(KnowledgeSource.url == source_url))
        if existing_src:
            source_id = existing_src.id
        else:
            domain = urlparse(source_url).netloc.lower() or "unknown"
            is_official = domain.endswith("pacra.org.zm") or domain.endswith("zra.org.zm") or domain.endswith(".gov.zm")
            src = KnowledgeSource(
                institution_id=institution_id,
                title=f"Source: {title}",
                url=source_url,
                domain=domain,
                source_type="official_guidance" if is_official else "external_reference",
                is_official=is_official,
                verification_status="verified" if is_official else "pending_review",
                last_verified_at=datetime.now(timezone.utc) if is_official else None,
            )
            db.add(src)
            db.flush()
            source_id = src.id

    doc = KnowledgeDocument(
        institution_id=institution_id,
        service_id=service_id,
        source_id=source_id,
        title=title,
        category=category,
        raw_content=raw_content,
        source_url=source_url,
        verification_status=verification_status,
        is_published=is_published,
        last_verified_at=(
            datetime.now(timezone.utc) if verification_status == "verified" else None
        ),
        metadata_json={
            "institution_id": str(institution_id) if institution_id else None,
            "service_id": str(service_id) if service_id else None,
        },
    )
    db.add(doc)
    db.flush()

    await rebuild_document_chunks(db, doc)
    return doc


async def rebuild_document_chunks(db: Session, doc: KnowledgeDocument) -> int:
    """Delete old chunks for a document and create freshly embedded chunks."""
    for old_chunk in list(doc.chunks):
        db.delete(old_chunk)
    db.flush()

    pieces = chunk_text(doc.raw_content, max_chars=550, overlap=90)
    for idx, piece in enumerate(pieces):
        vec, model_name = await generate_embedding(piece)
        db.add(
            KnowledgeChunk(
                document_id=doc.id,
                chunk_index=idx,
                content=piece,
                token_count=len(piece.split()),
                embedding_model=model_name,
                embedding_vector=vec,
                metadata_json={
                    "title": doc.title,
                    "source_url": doc.source_url,
                    "verification_status": doc.verification_status,
                },
            )
        )
    db.flush()
    return len(pieces)
