"""Hybrid RAG retrieval engine over published & verified knowledge chunks."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.knowledge.embeddings import cosine_similarity, generate_embedding
from app.models import Institution, KnowledgeChunk, KnowledgeDocument

_STOPWORDS = {
    "the", "a", "an", "and", "or", "is", "are", "to", "of", "in", "for",
    "on", "with", "how", "do", "i", "what", "can", "you", "my", "me", "please",
    "want", "need", "about", "get", "does", "it", "be", "from", "zambia",
}

_SYNONYMS: dict[str, set[str]] = {
    "company": {"incorporation", "incorporate", "limited", "ltd", "pacra", "form"},
    "incorporate": {"company", "incorporation", "limited", "pacra", "form"},
    "business": {"name", "sole", "proprietorship", "partnership", "company", "pacra"},
    "tpin": {"tax", "taxpayer", "identification", "zra", "number", "taxonline"},
    "tax": {"tpin", "vat", "paye", "turnover", "income", "zra"},
    "fee": {"fees", "cost", "price", "tariff", "zmw", "kwacha", "pay"},
    "cost": {"fee", "fees", "tariff", "zmw", "kwacha"},
    "document": {"documents", "nrc", "passport", "sketch", "map", "certificate", "form"},
    "documents": {"document", "nrc", "passport", "sketch", "map", "certificate", "form"},
}


@dataclass
class RetrievedKnowledgeHit:
    chunk_id: str
    document_id: str
    title: str
    content: str
    score: float
    source_url: Optional[str]
    verification_status: str
    last_verified_at: Optional[str]
    institution_id: Optional[str]
    service_id: Optional[str]

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "title": self.title,
            "content": self.content,
            "score": round(self.score, 4),
            "source_url": self.source_url,
            "verification_status": self.verification_status,
            "last_verified_at": self.last_verified_at,
            "institution_id": self.institution_id,
            "service_id": self.service_id,
        }


def _tokenize(text: str) -> set[str]:
    tokens = set(re.findall(r"[a-z0-9]{2,}", text.lower()))
    return {t for t in tokens if t not in _STOPWORDS}


def _lexical_score(query: str, title: str, content: str) -> float:
    q_tokens = _tokenize(query)
    if not q_tokens:
        return 0.0
    expanded: set[str] = set(q_tokens)
    for tok in q_tokens:
        expanded.update(_SYNONYMS.get(tok, set()))

    title_tokens = _tokenize(title)
    body_tokens = _tokenize(content)
    doc_tokens = title_tokens | body_tokens
    if not doc_tokens:
        return 0.0

    direct_overlap = len(q_tokens & doc_tokens) / max(len(q_tokens), 1)
    synonym_overlap = len(expanded & doc_tokens) / max(len(expanded), 1)
    title_boost = 0.2 if (q_tokens & title_tokens) else 0.0
    return min(1.0, 0.55 * direct_overlap + 0.35 * synonym_overlap + title_boost)


async def retrieve_knowledge(
    db: Session,
    query: str,
    *,
    institution_code: Optional[str] = None,
    service_id: Optional[str] = None,
    top_k: int = 5,
    min_score: float = 0.15,
    verified_only: bool = False,
) -> List[RetrievedKnowledgeHit]:
    """
    Search published knowledge chunks using semantic cosine similarity (when embeddings exist)
    combined with lexical/synonym relevance, filtering by institution/service and verification.
    """
    stmt = (
        select(KnowledgeChunk)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .options(joinedload(KnowledgeChunk.document))
        .where(KnowledgeDocument.is_published.is_(True))
    )

    if verified_only:
        stmt = stmt.where(KnowledgeDocument.verification_status == "verified")
    else:
        stmt = stmt.where(KnowledgeDocument.verification_status != "outdated")

    if institution_code:
        inst = db.scalar(select(Institution).where(Institution.code == institution_code.upper()))
        if inst:
            stmt = stmt.where(KnowledgeDocument.institution_id == inst.id)

    if service_id:
        stmt = stmt.where(KnowledgeDocument.service_id == service_id)

    chunks = db.scalars(stmt).all()
    if not chunks:
        return []

    query_embedding, _ = await generate_embedding(query)

    hits: List[RetrievedKnowledgeHit] = []
    for chunk in chunks:
        doc = chunk.document
        lex = _lexical_score(query, doc.title, chunk.content)
        sem = 0.0
        if query_embedding and chunk.embedding_vector:
            sem = max(0.0, cosine_similarity(query_embedding, chunk.embedding_vector))
            combined = 0.65 * sem + 0.35 * lex
        else:
            combined = lex

        # Prioritize verified documents slightly over pending_review
        if doc.verification_status == "verified":
            combined = min(1.0, combined + 0.05)

        if combined >= min_score:
            hits.append(
                RetrievedKnowledgeHit(
                    chunk_id=str(chunk.id),
                    document_id=str(doc.id),
                    title=doc.title,
                    content=chunk.content,
                    score=combined,
                    source_url=doc.source_url,
                    verification_status=doc.verification_status,
                    last_verified_at=(
                        doc.last_verified_at.isoformat() if doc.last_verified_at else None
                    ),
                    institution_id=str(doc.institution_id) if doc.institution_id else None,
                    service_id=str(doc.service_id) if doc.service_id else None,
                )
            )

    hits.sort(key=lambda h: h.score, reverse=True)
    return hits[:top_k]
