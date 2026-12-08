"""Administrative knowledge-base CRUD, document ingestion, verification, and RAG search."""

from datetime import datetime, timezone
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import record_audit_log, require_permission
from app.db.session import get_db
from app.knowledge.chunking import extract_text_from_pdf
from app.knowledge.ingestion import ingest_knowledge_document, rebuild_document_chunks
from app.knowledge.retrieval import retrieve_knowledge
from app.models import KnowledgeDocument, KnowledgeSource, User
from app.schemas import KnowledgeDocumentCreate, KnowledgeDocumentUpdate, KnowledgeSearchRequest

router = APIRouter(prefix="/api/v1/admin/knowledge", tags=["admin-knowledge"])


def _serialize_doc(doc: KnowledgeDocument) -> dict:
    return {
        "id": str(doc.id),
        "title": doc.title,
        "category": doc.category,
        "raw_content": doc.raw_content,
        "source_url": doc.source_url,
        "institution_id": str(doc.institution_id) if doc.institution_id else None,
        "service_id": str(doc.service_id) if doc.service_id else None,
        "verification_status": doc.verification_status,
        "is_published": doc.is_published,
        "last_verified_at": doc.last_verified_at.isoformat() if doc.last_verified_at else None,
        "next_review_date": doc.next_review_date.isoformat() if doc.next_review_date else None,
        "chunk_count": len(doc.chunks) if doc.chunks is not None else 0,
        "created_at": doc.created_at.isoformat(),
        "updated_at": doc.updated_at.isoformat(),
    }


@router.get("/documents")
async def list_knowledge_documents(
    verification_status: Optional[str] = None,
    _actor: User = Depends(require_permission("knowledge:read")),
    db: Session = Depends(get_db),
):
    stmt = (
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.chunks))
        .order_by(KnowledgeDocument.updated_at.desc())
    )
    if verification_status:
        stmt = stmt.where(KnowledgeDocument.verification_status == verification_status)
    docs = db.scalars(stmt).unique().all()
    return [_serialize_doc(d) for d in docs]


@router.post("/documents", status_code=201)
async def create_knowledge_document(
    payload: KnowledgeDocumentCreate,
    request: Request,
    actor: User = Depends(require_permission("knowledge:write")),
    db: Session = Depends(get_db),
):
    doc = await ingest_knowledge_document(
        db,
        title=payload.title,
        raw_content=payload.raw_content,
        category=payload.category,
        source_url=payload.source_url,
        institution_id=uuid.UUID(payload.institution_id) if payload.institution_id else None,
        service_id=uuid.UUID(payload.service_id) if payload.service_id else None,
        verification_status=payload.verification_status,
        is_published=payload.is_published,
    )
    record_audit_log(
        db, actor=actor, action="knowledge.create", entity_type="knowledge_document", entity_id=str(doc.id), request=request
    )
    db.commit()
    loaded = db.scalar(
        select(KnowledgeDocument).options(joinedload(KnowledgeDocument.chunks)).where(KnowledgeDocument.id == doc.id)
    )
    return _serialize_doc(loaded)


@router.post("/import-file", status_code=201)
async def import_knowledge_file(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(...),
    category: str = Form("guidance"),
    source_url: Optional[str] = Form(None),
    institution_id: Optional[str] = Form(None),
    actor: User = Depends(require_permission("knowledge:write")),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    filename = (file.filename or "").lower()
    if filename.endswith(".pdf"):
        text = extract_text_from_pdf(raw)
    else:
        text = raw.decode("utf-8", errors="ignore")

    if len(text.strip()) < 10:
        raise HTTPException(status_code=400, detail="Uploaded file contained insufficient text.")

    doc = await ingest_knowledge_document(
        db,
        title=title,
        raw_content=text,
        category=category,
        source_url=source_url,
        institution_id=uuid.UUID(institution_id) if institution_id else None,
        verification_status="pending_review",
        is_published=False,
    )
    record_audit_log(
        db, actor=actor, action="knowledge.import_file", entity_type="knowledge_document", entity_id=str(doc.id), request=request
    )
    db.commit()
    loaded = db.scalar(
        select(KnowledgeDocument).options(joinedload(KnowledgeDocument.chunks)).where(KnowledgeDocument.id == doc.id)
    )
    return _serialize_doc(loaded)


@router.patch("/documents/{doc_id}")
async def update_knowledge_document(
    doc_id: str,
    payload: KnowledgeDocumentUpdate,
    request: Request,
    actor: User = Depends(require_permission("knowledge:write")),
    db: Session = Depends(get_db),
):
    doc = db.scalar(
        select(KnowledgeDocument)
        .options(joinedload(KnowledgeDocument.chunks))
        .where(KnowledgeDocument.id == uuid.UUID(doc_id))
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Knowledge document not found.")

    updates = payload.model_dump(exclude_unset=True)
    content_changed = "raw_content" in updates and updates["raw_content"] != doc.raw_content
    for field, val in updates.items():
        setattr(doc, field, val)
    if updates.get("verification_status") == "verified":
        doc.last_verified_at = datetime.now(timezone.utc)

    if content_changed or "verification_status" in updates:
        await rebuild_document_chunks(db, doc)

    record_audit_log(
        db, actor=actor, action="knowledge.update", entity_type="knowledge_document", entity_id=str(doc.id), details=updates, request=request
    )
    db.commit()
    db.refresh(doc)
    return _serialize_doc(doc)


@router.delete("/documents/{doc_id}")
async def delete_knowledge_document(
    doc_id: str,
    request: Request,
    actor: User = Depends(require_permission("knowledge:write")),
    db: Session = Depends(get_db),
):
    doc = db.get(KnowledgeDocument, uuid.UUID(doc_id))
    if not doc:
        raise HTTPException(status_code=404, detail="Knowledge document not found.")
    record_audit_log(
        db, actor=actor, action="knowledge.delete", entity_type="knowledge_document", entity_id=str(doc.id), request=request
    )
    db.delete(doc)
    db.commit()
    return {"deleted": True}


@router.get("/sources")
async def list_knowledge_sources(
    _actor: User = Depends(require_permission("knowledge:read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(KnowledgeSource).order_by(KnowledgeSource.domain)).all()
    return [
        {
            "id": str(s.id),
            "title": s.title,
            "url": s.url,
            "domain": s.domain,
            "source_type": s.source_type,
            "is_official": s.is_official,
            "verification_status": s.verification_status,
            "last_verified_at": s.last_verified_at.isoformat() if s.last_verified_at else None,
        }
        for s in rows
    ]


@router.post("/search")
async def search_knowledge_endpoint(
    payload: KnowledgeSearchRequest,
    _actor: User = Depends(require_permission("knowledge:read")),
    db: Session = Depends(get_db),
):
    hits = await retrieve_knowledge(
        db,
        payload.query,
        institution_code=payload.institution_code,
        top_k=payload.top_k,
        verified_only=payload.verified_only,
    )
    return {"query": payload.query, "hits": [h.to_dict() for h in hits]}
