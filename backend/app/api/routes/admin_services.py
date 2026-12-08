"""Administrative CRUD routes for institutions, services, requirements, documents, and fees."""

from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import record_audit_log, require_permission
from app.db.session import get_db
from app.models import (
    GovernmentService,
    Institution,
    ServiceDocument,
    ServiceFee,
    ServiceRequirement,
    User,
)
from app.schemas import (
    InstitutionCreate,
    InstitutionUpdate,
    ServiceCreate,
    ServiceDocumentIn,
    ServiceFeeIn,
    ServiceRequirementIn,
    ServiceUpdate,
)

router = APIRouter(prefix="/api/v1/admin", tags=["admin-services"])


def _serialize_service(svc: GovernmentService) -> dict:
    return {
        "id": str(svc.id),
        "institution_id": str(svc.institution_id),
        "institution_code": svc.institution.code if svc.institution else None,
        "institution_name": svc.institution.name if svc.institution else None,
        "slug": svc.slug,
        "name": svc.name,
        "category": svc.category,
        "description": svc.description,
        "plain_language_summary": svc.plain_language_summary,
        "eligibility": svc.eligibility,
        "procedure_summary": svc.procedure_summary,
        "estimated_processing_time": svc.estimated_processing_time,
        "official_website": svc.official_website,
        "official_application_link": svc.official_application_link,
        "contact_information": svc.contact_information,
        "notes_and_limitations": svc.notes_and_limitations,
        "verification_status": svc.verification_status,
        "is_published": svc.is_published,
        "last_verified_at": svc.last_verified_at.isoformat() if svc.last_verified_at else None,
        "next_review_date": svc.next_review_date.isoformat() if svc.next_review_date else None,
        "requirements": [
            {
                "id": str(r.id),
                "title": r.title,
                "description": r.description,
                "step_number": r.step_number,
                "sort_order": r.sort_order,
                "is_mandatory": r.is_mandatory,
                "applies_to": r.applies_to,
                "source_url": r.source_url,
                "verification_status": r.verification_status,
            }
            for r in svc.requirements
        ],
        "documents": [
            {
                "id": str(d.id),
                "document_name": d.document_name,
                "description": d.description,
                "is_mandatory": d.is_mandatory,
                "applicable_condition": d.applicable_condition,
                "sort_order": d.sort_order,
                "source_url": d.source_url,
            }
            for d in svc.documents
        ],
        "fees": [
            {
                "id": str(f.id),
                "fee_name": f.fee_name,
                "fee_category": f.fee_category,
                "amount": str(f.amount) if f.amount is not None else None,
                "currency": f.currency,
                "fee_notes": f.fee_notes,
                "is_variable": f.is_variable,
                "verification_status": f.verification_status,
                "source_url": f.source_url,
                "last_verified_at": f.last_verified_at.isoformat() if f.last_verified_at else None,
            }
            for f in svc.fees
        ],
    }


@router.get("/institutions")
async def list_institutions(
    _actor: User = Depends(require_permission("services:read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(select(Institution).order_by(Institution.code)).all()
    return [
        {
            "id": str(i.id),
            "code": i.code,
            "name": i.name,
            "short_name": i.short_name,
            "description": i.description,
            "official_website": i.official_website,
            "contact_phone": i.contact_phone,
            "contact_email": i.contact_email,
            "headquarters_address": i.headquarters_address,
            "is_active": i.is_active,
        }
        for i in rows
    ]


@router.post("/institutions", status_code=201)
async def create_institution(
    payload: InstitutionCreate,
    request: Request,
    actor: User = Depends(require_permission("services:write")),
    db: Session = Depends(get_db),
):
    code = payload.code.upper().strip()
    if db.scalar(select(Institution).where(Institution.code == code)):
        raise HTTPException(status_code=409, detail="Institution code already exists.")
    inst = Institution(
        code=code,
        name=payload.name,
        short_name=payload.short_name,
        description=payload.description,
        official_website=payload.official_website,
        contact_phone=payload.contact_phone,
        contact_email=payload.contact_email,
        headquarters_address=payload.headquarters_address,
    )
    db.add(inst)
    db.flush()
    record_audit_log(
        db, actor=actor, action="institution.create", entity_type="institution", entity_id=str(inst.id), request=request
    )
    db.commit()
    return {"id": str(inst.id), "code": inst.code, "name": inst.name}


@router.patch("/institutions/{institution_id}")
async def update_institution(
    institution_id: str,
    payload: InstitutionUpdate,
    request: Request,
    actor: User = Depends(require_permission("services:write")),
    db: Session = Depends(get_db),
):
    inst = db.get(Institution, uuid.UUID(institution_id))
    if not inst:
        raise HTTPException(status_code=404, detail="Institution not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(inst, field, val)
    record_audit_log(
        db, actor=actor, action="institution.update", entity_type="institution", entity_id=str(inst.id), request=request
    )
    db.commit()
    return {"id": str(inst.id), "code": inst.code, "name": inst.name, "is_active": inst.is_active}


@router.get("/services")
async def list_services_admin(
    _actor: User = Depends(require_permission("services:read")),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(GovernmentService)
        .options(
            joinedload(GovernmentService.institution),
            joinedload(GovernmentService.requirements),
            joinedload(GovernmentService.documents),
            joinedload(GovernmentService.fees),
        )
        .order_by(GovernmentService.name)
    ).unique().all()
    return [_serialize_service(s) for s in rows]


@router.post("/services", status_code=201)
async def create_service(
    payload: ServiceCreate,
    request: Request,
    actor: User = Depends(require_permission("services:write")),
    db: Session = Depends(get_db),
):
    inst = db.get(Institution, uuid.UUID(payload.institution_id))
    if not inst:
        raise HTTPException(status_code=404, detail="Institution not found.")

    svc = GovernmentService(
        institution_id=inst.id,
        slug=payload.slug.lower().strip(),
        name=payload.name,
        category=payload.category,
        description=payload.description,
        plain_language_summary=payload.plain_language_summary,
        eligibility=payload.eligibility,
        procedure_summary=payload.procedure_summary,
        estimated_processing_time=payload.estimated_processing_time,
        official_website=payload.official_website,
        official_application_link=payload.official_application_link,
        contact_information=payload.contact_information,
        notes_and_limitations=payload.notes_and_limitations,
        verification_status=payload.verification_status,
        is_published=payload.is_published,
        next_review_date=payload.next_review_date,
        last_verified_at=datetime.now(timezone.utc) if payload.verification_status == "verified" else None,
        verified_by_user_id=actor.id if payload.verification_status == "verified" else None,
    )
    db.add(svc)
    db.flush()

    for r in payload.requirements:
        db.add(ServiceRequirement(service_id=svc.id, **r.model_dump()))
    for d in payload.documents:
        db.add(ServiceDocument(service_id=svc.id, **d.model_dump()))
    for f in payload.fees:
        db.add(
            ServiceFee(
                service_id=svc.id,
                **f.model_dump(),
                last_verified_at=datetime.now(timezone.utc) if f.verification_status == "verified" else None,
            )
        )

    record_audit_log(
        db, actor=actor, action="service.create", entity_type="service", entity_id=str(svc.id), request=request
    )
    db.commit()

    loaded = db.scalar(
        select(GovernmentService)
        .options(
            joinedload(GovernmentService.institution),
            joinedload(GovernmentService.requirements),
            joinedload(GovernmentService.documents),
            joinedload(GovernmentService.fees),
        )
        .where(GovernmentService.id == svc.id)
    )
    return _serialize_service(loaded)


@router.patch("/services/{service_id}")
async def update_service(
    service_id: str,
    payload: ServiceUpdate,
    request: Request,
    actor: User = Depends(require_permission("services:write")),
    db: Session = Depends(get_db),
):
    svc = db.get(GovernmentService, uuid.UUID(service_id))
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found.")
    updates = payload.model_dump(exclude_unset=True)
    for field, val in updates.items():
        setattr(svc, field, val)
    if updates.get("verification_status") == "verified":
        svc.last_verified_at = datetime.now(timezone.utc)
        svc.verified_by_user_id = actor.id

    record_audit_log(
        db, actor=actor, action="service.update", entity_type="service", entity_id=str(svc.id), details=updates, request=request
    )
    db.commit()
    loaded = db.scalar(
        select(GovernmentService)
        .options(
            joinedload(GovernmentService.institution),
            joinedload(GovernmentService.requirements),
            joinedload(GovernmentService.documents),
            joinedload(GovernmentService.fees),
        )
        .where(GovernmentService.id == svc.id)
    )
    return _serialize_service(loaded)


@router.delete("/services/{service_id}")
async def delete_service(
    service_id: str,
    request: Request,
    actor: User = Depends(require_permission("services:write")),
    db: Session = Depends(get_db),
):
    svc = db.get(GovernmentService, uuid.UUID(service_id))
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found.")
    record_audit_log(
        db, actor=actor, action="service.delete", entity_type="service", entity_id=str(svc.id), details={"slug": svc.slug}, request=request
    )
    db.delete(svc)
    db.commit()
    return {"deleted": True}


@router.post("/services/{service_id}/requirements", status_code=201)
async def add_requirement(
    service_id: str,
    payload: ServiceRequirementIn,
    actor: User = Depends(require_permission("services:write")),
    db: Session = Depends(get_db),
):
    svc = db.get(GovernmentService, uuid.UUID(service_id))
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found.")
    req = ServiceRequirement(service_id=svc.id, **payload.model_dump())
    db.add(req)
    db.commit()
    return {"id": str(req.id), "title": req.title}


@router.post("/services/{service_id}/documents", status_code=201)
async def add_document(
    service_id: str,
    payload: ServiceDocumentIn,
    actor: User = Depends(require_permission("services:write")),
    db: Session = Depends(get_db),
):
    svc = db.get(GovernmentService, uuid.UUID(service_id))
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found.")
    doc = ServiceDocument(service_id=svc.id, **payload.model_dump())
    db.add(doc)
    db.commit()
    return {"id": str(doc.id), "document_name": doc.document_name}


@router.post("/services/{service_id}/fees", status_code=201)
async def add_fee(
    service_id: str,
    payload: ServiceFeeIn,
    request: Request,
    actor: User = Depends(require_permission("services:write")),
    db: Session = Depends(get_db),
):
    svc = db.get(GovernmentService, uuid.UUID(service_id))
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found.")
    fee = ServiceFee(
        service_id=svc.id,
        **payload.model_dump(),
        last_verified_at=datetime.now(timezone.utc) if payload.verification_status == "verified" else None,
    )
    db.add(fee)
    db.flush()
    record_audit_log(
        db, actor=actor, action="service_fee.create", entity_type="service_fee", entity_id=str(fee.id), request=request
    )
    db.commit()
    return {"id": str(fee.id), "fee_name": fee.fee_name, "verification_status": fee.verification_status}
