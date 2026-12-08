"""Seed verified roles, permissions, institutions, PACRA/ZRA services, and knowledge base."""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import ROLE_PERMISSIONS, hash_password
from app.knowledge.chunking import chunk_text
from app.models import (
    GovernmentService,
    Institution,
    KnowledgeChunk,
    KnowledgeDocument,
    KnowledgeSource,
    Permission,
    Role,
    RolePermission,
    ServiceDocument,
    ServiceFee,
    ServiceRequirement,
    SystemSetting,
    User,
)

logger = logging.getLogger(__name__)


def seed_rbac(db: Session) -> dict[str, Role]:
    """Ensure roles and permissions exist."""
    role_meta = {
        "super_admin": ("Super Admin", "Full platform, user, integration, and knowledge access"),
        "admin": ("Admin", "Manage services, knowledge base, calls, and support cases"),
        "support_agent": ("Support Agent", "View assigned cases, update status, and review call summaries"),
    }

    perm_map: dict[str, Permission] = {}
    all_perm_codes = sorted({p for perms in ROLE_PERMISSIONS.values() for p in perms})
    for code in all_perm_codes:
        perm = db.scalar(select(Permission).where(Permission.code == code))
        if not perm:
            perm = Permission(code=code, description=f"Permission: {code}")
            db.add(perm)
            db.flush()
        perm_map[code] = perm

    role_map: dict[str, Role] = {}
    for role_name, (display_name, description) in role_meta.items():
        role = db.scalar(select(Role).where(Role.name == role_name))
        if not role:
            role = Role(name=role_name, display_name=display_name, description=description)
            db.add(role)
            db.flush()
        role_map[role_name] = role

        existing_perm_ids = {
            rp.permission_id
            for rp in db.scalars(
                select(RolePermission).where(RolePermission.role_id == role.id)
            ).all()
        }
        for code in ROLE_PERMISSIONS[role_name]:
            perm = perm_map[code]
            if perm.id not in existing_perm_ids:
                db.add(RolePermission(role_id=role.id, permission_id=perm.id))

    db.flush()
    return role_map


def bootstrap_admin(db: Session, roles: dict[str, Role]) -> User | None:
    """Create initial Super Admin from environment variables if no Super Admin exists."""
    settings = get_settings()
    if not settings.admin_email or not settings.admin_initial_password:
        logger.info("ADMIN_EMAIL or ADMIN_INITIAL_PASSWORD not set; skipping admin bootstrap.")
        return None

    existing = db.scalar(select(User).where(User.email == settings.admin_email.lower()))
    if existing:
        return existing

    if settings.app_env == "production" and len(settings.admin_initial_password) < 12:
        raise ValueError("ADMIN_INITIAL_PASSWORD must be at least 12 characters in production.")

    user = User(
        email=settings.admin_email.lower(),
        full_name=settings.admin_full_name or "GovZa Super Admin",
        password_hash=hash_password(settings.admin_initial_password),
        role_id=roles["super_admin"].id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    logger.info("Bootstrapped initial super_admin user for %s", user.email)
    return user


def seed_default_settings(db: Session) -> None:
    """Insert baseline system settings if absent."""
    settings = get_settings()
    defaults = {
        "agent_config": {
            "ai_provider": settings.ai_provider,
            "ai_model": settings.ai_model,
            "greeting": settings.agent_default_greeting,
            "voice": settings.twilio_tts_voice,
            "tts_provider": settings.twilio_tts_provider,
            "transcription_provider": settings.twilio_transcription_provider,
            "language": settings.twilio_language,
            "max_turns": settings.agent_max_turns,
            "escalation_enabled": True,
            "sms_require_consent": True,
            "custom_instructions": (
                "Speak clearly, warmly, and concisely for telephone callers in Zambia. "
                "Keep responses short enough to listen to comfortably over a phone call."
            ),
        },
        "retention_policy": {
            "retention_days": settings.data_retention_days,
            "store_raw_audio": False,
            "mask_caller_numbers_in_ui": True,
        },
    }
    for key, val in defaults.items():
        existing = db.scalar(select(SystemSetting).where(SystemSetting.key == key))
        if not existing:
            db.add(SystemSetting(key=key, value_json=val, description=f"Default {key}"))
    db.flush()


def seed_pacra_and_zra(db: Session) -> None:
    """Seed verified PACRA and ZRA institutions, services, and knowledge documents."""
    now = datetime.now(timezone.utc)
    review_date = (now + timedelta(days=90)).date()

    # 1. Institutions
    pacra = db.scalar(select(Institution).where(Institution.code == "PACRA"))
    if not pacra:
        pacra = Institution(
            code="PACRA",
            name="Patents and Companies Registration Agency",
            short_name="PACRA",
            description=(
                "Statutory body responsible for business name registration, company incorporation, "
                "intellectual property, and corporate compliance filings in Zambia."
            ),
            official_website="https://www.pacra.org.zm",
            contact_phone="+260 211 255151",
            contact_email="info@pacra.org.zm",
            headquarters_address="PACRA House, Plot No. 8471, Haile Selassie Avenue, Longacres, Lusaka",
            is_active=True,
        )
        db.add(pacra)
        db.flush()

    zra = db.scalar(select(Institution).where(Institution.code == "ZRA"))
    if not zra:
        zra = Institution(
            code="ZRA",
            name="Zambia Revenue Authority",
            short_name="ZRA",
            description=(
                "National revenue administration responsible for Taxpayer Identification Number (TPIN) "
                "issuance, domestic tax registration, customs, and taxpayer compliance in Zambia."
            ),
            official_website="https://www.zra.org.zm",
            contact_phone="4111 (Toll-Free Call Centre)",
            contact_email="advice@zra.org.zm",
            headquarters_address="Revenue House, Kabwe Roundabout, Lusaka",
            is_active=True,
        )
        db.add(zra)
        db.flush()

    # 2. Official Sources
    sources_data = [
        (
            pacra.id,
            "PACRA Official Website & Online Portal",
            "https://www.pacra.org.zm",
            "pacra.org.zm",
            "official_portal",
        ),
        (
            pacra.id,
            "PACRA Business Registration & Statutory Forms",
            "https://www.pacra.org.zm/business-registration",
            "pacra.org.zm",
            "official_guidance",
        ),
        (
            zra.id,
            "ZRA Official Portal & TaxOnline",
            "https://www.zra.org.zm",
            "zra.org.zm",
            "official_portal",
        ),
        (
            zra.id,
            "ZRA TPIN & Tax Type Registration Guidelines",
            "https://www.zra.org.zm/tpin-registration/",
            "zra.org.zm",
            "official_guidance",
        ),
    ]
    sources_by_url: dict[str, KnowledgeSource] = {}
    for inst_id, title, url, domain, stype in sources_data:
        src = db.scalar(select(KnowledgeSource).where(KnowledgeSource.url == url))
        if not src:
            src = KnowledgeSource(
                institution_id=inst_id,
                title=title,
                url=url,
                domain=domain,
                source_type=stype,
                is_official=True,
                verification_status="verified",
                last_verified_at=now,
            )
            db.add(src)
            db.flush()
        sources_by_url[url] = src

    # 3. Services
    if db.scalar(select(GovernmentService).where(GovernmentService.slug == "company-incorporation")):
        return

    # Service A: PACRA Company Incorporation
    company_inc = GovernmentService(
        institution_id=pacra.id,
        slug="company-incorporation",
        name="Private Company Limited by Shares Incorporation",
        category="Business Registration",
        description=(
            "Incorporating a private limited company under the Companies Act No. 10 of 2017 creates "
            "a separate legal entity distinct from its owners (shareholders) and managed by directors."
        ),
        plain_language_summary=(
            "A limited company is a separate legal business entity. It protects personal assets with "
            "limited liability, can have one or more directors and shareholders, and requires formal "
            "PACRA registration forms and share capital details."
        ),
        eligibility=(
            "At least one director (18 years or older) and shareholder(s). Both Zambian citizens "
            "with an NRC and eligible foreign nationals with valid passports may incorporate."
        ),
        procedure_summary=(
            "1. Clear your proposed company name (Companies Form 1). "
            "2. Optionally reserve the cleared name if not incorporating immediately (Companies Form 2). "
            "3. Prepare director, shareholder, registered office, and share capital details. "
            "4. Submit the Application for Incorporation (Companies Form 3) via PACRA online portal or office. "
            "5. Pay statutory fees via supported mobile money or bank payment advice. "
            "6. Receive your digital Certificate of Incorporation; ZRA TPIN is normally interfaced automatically."
        ),
        estimated_processing_time="1 to 3 working days online once name clearance and documents are complete",
        official_website="https://www.pacra.org.zm",
        official_application_link="https://www.pacra.org.zm",
        contact_information="PACRA Call Centre / info@pacra.org.zm / +260 211 255151",
        notes_and_limitations=(
            "GovZa provides guided preparation only and cannot submit PACRA applications or collect fees. "
            "Total incorporation fee depends on declared nominal share capital."
        ),
        verification_status="verified",
        is_published=True,
        last_verified_at=now,
        next_review_date=review_date,
    )
    db.add(company_inc)
    db.flush()

    for idx, (title, desc, applies_to) in enumerate(
        [
            ("Name Clearance (Companies Form 1)", "Submit up to three proposed company names to confirm availability and compliance.", "All applicants"),
            ("Name Reservation (Optional, Form 2)", "Reserve a cleared company name for a holding period before submitting incorporation.", "If delaying incorporation"),
            ("Directors & Shareholders Details", "Provide full legal names, residential addresses, nationalities, and NRC or passport numbers.", "All directors and shareholders"),
            ("Registered Office & Share Capital", "Specify a physical registered office address in Zambia and nominal share capital distribution.", "All companies"),
            ("Application for Incorporation (Form 3)", "Complete and submit Companies Form 3 through PACRA portal or walk-in service centre.", "All applicants"),
            ("Post-Incorporation ZRA Tax Setup", "Verify automatic TPIN generation with ZRA and activate required tax types on TaxOnline.", "All new companies"),
        ],
        start=1,
    ):
        db.add(
            ServiceRequirement(
                service_id=company_inc.id,
                title=title,
                description=desc,
                step_number=idx,
                sort_order=idx,
                is_mandatory=(idx != 2),
                applies_to=applies_to,
                source_url="https://www.pacra.org.zm",
                verification_status="verified",
            )
        )

    for idx, (doc_name, desc, mandatory, cond) in enumerate(
        [
            ("National Registration Card (NRC) or Passport", "Valid ID copies for all proposed directors and shareholders.", True, None),
            ("Cleared Company Name Notice", "Approved Companies Form 1 name clearance confirmation.", True, None),
            ("Completed Companies Form 3", "Application for incorporation specifying directors, secretary, and shareholding.", True, None),
            ("Declaration of Compliance & Articles", "Standard or bespoke Articles of Association if adopting custom governance.", False, "Required if not using standard model articles"),
            ("Physical Registered Office Address", "Street/plot address in Zambia for official statutory notices.", True, None),
        ],
        start=1,
    ):
        db.add(
            ServiceDocument(
                service_id=company_inc.id,
                document_name=doc_name,
                description=desc,
                is_mandatory=mandatory,
                applicable_condition=cond,
                sort_order=idx,
                source_url="https://www.pacra.org.zm",
            )
        )

    for fee_name, cat, amt, variable, notes, status in [
        (
            "Name Clearance (Companies Form 1)",
            "statutory",
            Decimal("120.00"),
            False,
            "Official PACRA name clearance fee; confirm latest tariff on pacra.org.zm before payment.",
            "verified",
        ),
        (
            "Name Reservation (Companies Form 2, Optional)",
            "statutory",
            Decimal("213.33"),
            False,
            "Applies only if reserving a cleared name before incorporation.",
            "verified",
        ),
        (
            "Company Incorporation Base Fee (Companies Form 3)",
            "statutory",
            Decimal("1266.67"),
            True,
            "Starts from ZMW 1,266.67 and scales upward based on declared nominal share capital. Confirm exact total on PACRA portal.",
            "verified",
        ),
    ]:
        db.add(
            ServiceFee(
                service_id=company_inc.id,
                fee_name=fee_name,
                fee_category=cat,
                amount=amt,
                currency="ZMW",
                fee_notes=notes,
                is_variable=variable,
                verification_status=status,
                source_url="https://www.pacra.org.zm",
                last_verified_at=now,
            )
        )

    # Service B: PACRA Business Name Registration
    biz_name = GovernmentService(
        institution_id=pacra.id,
        slug="business-name-registration",
        name="Business Name Registration (Sole Proprietorship / Partnership)",
        category="Business Registration",
        description=(
            "Registration of a trading name under the Registration of Business Names Act for "
            "sole proprietors and partnerships operating in Zambia."
        ),
        plain_language_summary=(
            "A Business Name is the simplest and lowest-cost way to register a sole proprietorship "
            "or partnership. Unlike a limited company, the owner and the business are legally the same person."
        ),
        eligibility="Individuals aged 18 years or older (Zambian citizens with NRC or eligible residents).",
        procedure_summary=(
            "1. Run a Business Name clearance check on PACRA portal. "
            "2. Complete BN Form III with proprietor/partner details and nature of business. "
            "3. Submit identification documents and pay the statutory fee. "
            "4. Receive your Certificate of Registration of Business Name."
        ),
        estimated_processing_time="1 to 2 working days online",
        official_website="https://www.pacra.org.zm",
        official_application_link="https://www.pacra.org.zm",
        contact_information="PACRA Call Centre / info@pacra.org.zm / +260 211 255151",
        notes_and_limitations=(
            "Business Name registration does not create limited liability. Exact current Business Name "
            "tariff should be confirmed directly on the PACRA portal."
        ),
        verification_status="verified",
        is_published=True,
        last_verified_at=now,
        next_review_date=review_date,
    )
    db.add(biz_name)
    db.flush()

    for idx, (title, desc, _step) in enumerate(
        [
            ("Business Name Clearance", "Check that your desired trading name is unique and not misleading.", 1),
            ("Owner or Partner Identification", "Prepare NRC or Passport details for the sole proprietor or all partners.", 2),
            ("Complete BN Form III", "Provide business address, commencement date, and principal business activities.", 3),
            ("Submit & Pay via PACRA Portal", "Submit application online or at a PACRA office and verify current fee.", 4),
        ],
        start=1,
    ):
        db.add(
            ServiceRequirement(
                service_id=biz_name.id,
                title=title,
                description=desc,
                step_number=idx,
                sort_order=idx,
                is_mandatory=True,
                source_url="https://www.pacra.org.zm",
                verification_status="verified",
            )
        )

    for idx, (doc_name, desc, _ord) in enumerate(
        [
            ("National Registration Card (NRC) or Passport", "Valid ID of sole proprietor or all partners.", 1),
            ("Completed BN Form III", "Application for Registration of a Business Name.", 2),
            ("Business Physical & Postal Address", "Location details where the business operates.", 3),
        ],
        start=1,
    ):
        db.add(
            ServiceDocument(
                service_id=biz_name.id,
                document_name=doc_name,
                description=desc,
                is_mandatory=True,
                sort_order=idx,
                source_url="https://www.pacra.org.zm",
            )
        )

    # Intentionally unverified fee so AI test #3 ("unverified fees") is demonstrably grounded!
    db.add(
        ServiceFee(
            service_id=biz_name.id,
            fee_name="Business Name Registration Tariff (BN Form III)",
            fee_category="statutory",
            amount=None,
            currency="ZMW",
            fee_notes="Fee not currently verified. Please confirm with the relevant institution (PACRA).",
            is_variable=False,
            verification_status="unverified",
            source_url="https://www.pacra.org.zm",
            last_verified_at=None,
        )
    )

    # Service C: Business Name vs Limited Company Comparison
    comparison_svc = GovernmentService(
        institution_id=pacra.id,
        slug="business-name-vs-limited-company",
        name="Choosing Between a Business Name and a Limited Company",
        category="Business Advisory",
        description=(
            "Comparison guide explaining legal structure, liability, governance, and registration "
            "differences between a PACRA Business Name and a Private Limited Company."
        ),
        plain_language_summary=(
            "Choose a Business Name if you are starting small as a sole owner or partnership with simpler "
            "compliance. Choose a Limited Company if you want personal asset protection, multiple investors, "
            "or corporate contracts."
        ),
        eligibility="Any entrepreneur deciding how to structure a new business in Zambia.",
        procedure_summary=(
            "1. Assess personal liability risk and growth plans. "
            "2. Decide whether investors or shareholders will own shares. "
            "3. Choose Business Name (simpler, personal liability) or Limited Company (separate entity, Form 1 & Form 3)."
        ),
        estimated_processing_time="Immediate guidance; registration takes 1 to 3 working days",
        official_website="https://www.pacra.org.zm",
        official_application_link="https://www.pacra.org.zm",
        contact_information="PACRA / info@pacra.org.zm",
        notes_and_limitations="GovZa provides informational guidance only and not formal legal advice.",
        verification_status="verified",
        is_published=True,
        last_verified_at=now,
        next_review_date=review_date,
    )
    db.add(comparison_svc)
    db.flush()

    # Service D: ZRA TPIN Registration
    tpin_svc = GovernmentService(
        institution_id=zra.id,
        slug="tpin-registration",
        name="TPIN Registration (Taxpayer Identification Number)",
        category="Tax Registration",
        description=(
            "Registration with the Zambia Revenue Authority (ZRA) for a unique 10-digit Taxpayer "
            "Identification Number required for tax filings, banking, property transfers, and business dealings."
        ),
        plain_language_summary=(
            "A TPIN is a free 10-digit tax number from ZRA. Individuals can apply online with an NRC "
            "and address sketch map, while new PACRA-registered businesses usually get a TPIN automatically "
            "through the PACRA-ZRA system link."
        ),
        eligibility="Individuals (citizens with NRC or foreign nationals with passport/permit) and registered businesses.",
        procedure_summary=(
            "1. Determine whether you are registering as an individual or business. "
            "2. If newly registered at PACRA, check if ZRA automatically generated your business TPIN. "
            "3. Otherwise visit www.zra.org.zm and select Fast Track TPIN Registration or TaxOnline. "
            "4. Upload required ID and residential/business sketch map. "
            "5. Receive your 10-digit TPIN certificate free of charge."
        ),
        estimated_processing_time="Same day to 2 working days online",
        official_website="https://www.zra.org.zm",
        official_application_link="https://www.zra.org.zm",
        contact_information="ZRA Call Centre: 4111 | Email: advice@zra.org.zm",
        notes_and_limitations="Do not read your NRC number, TPIN, or TaxOnline password aloud on a voice call.",
        verification_status="verified",
        is_published=True,
        last_verified_at=now,
        next_review_date=review_date,
    )
    db.add(tpin_svc)
    db.flush()

    for idx, (title, desc, applies_to) in enumerate(
        [
            ("Determine Applicant Category", "Identify whether you need an Individual TPIN or a Business/Company TPIN.", "All applicants"),
            ("Check PACRA-ZRA Automatic Interface", "Businesses incorporated via PACRA normally receive an auto-generated TPIN.", "New companies & business names"),
            ("Apply via ZRA Fast Track / TaxOnline", "Complete the online TPIN application on www.zra.org.zm or at a ZRA office.", "Individuals & manual setups"),
            ("Upload ID & Location Sketch Map", "Provide valid NRC (or passport/permit) plus a clear sketch map of your physical address.", "All applicants"),
        ],
        start=1,
    ):
        db.add(
            ServiceRequirement(
                service_id=tpin_svc.id,
                title=title,
                description=desc,
                step_number=idx,
                sort_order=idx,
                is_mandatory=True,
                applies_to=applies_to,
                source_url="https://www.zra.org.zm",
                verification_status="verified",
            )
        )

    for idx, (doc_name, desc, mandatory, cond) in enumerate(
        [
            ("National Registration Card (NRC)", "Required for Zambian citizen individual TPIN applications.", True, "Zambian citizens"),
            ("Valid Passport & Immigration Permit", "Required for foreign nationals applying for an individual TPIN.", False, "Foreign nationals"),
            ("Physical Address Sketch Map", "Clear sketch map showing residential or business location.", True, None),
            ("PACRA Certificate & Directors' IDs", "Required when setting up or confirming a business entity TPIN.", False, "Businesses & companies"),
            ("Proof of Fixed Business Place (Utility Bill)", "Supporting proof of business premises where applicable.", False, "Business TPIN setup"),
        ],
        start=1,
    ):
        db.add(
            ServiceDocument(
                service_id=tpin_svc.id,
                document_name=doc_name,
                description=desc,
                is_mandatory=mandatory,
                applicable_condition=cond,
                sort_order=idx,
                source_url="https://www.zra.org.zm",
            )
        )

    db.add(
        ServiceFee(
            service_id=tpin_svc.id,
            fee_name="TPIN Registration Fee",
            fee_category="statutory",
            amount=Decimal("0.00"),
            currency="ZMW",
            fee_notes="TPIN registration with ZRA is free of charge.",
            is_variable=False,
            verification_status="verified",
            source_url="https://www.zra.org.zm",
            last_verified_at=now,
        )
    )

    # Service E: ZRA Tax Type Registration & Compliance
    tax_reg = GovernmentService(
        institution_id=zra.id,
        slug="zra-tax-registration",
        name="Business Tax Registration & Taxpayer Account Guidance",
        category="Tax Compliance",
        description=(
            "Guidance on adding tax types (Turnover Tax, Income Tax, PAYE, VAT) to an existing TPIN "
            "and managing your ZRA TaxOnline account."
        ),
        plain_language_summary=(
            "After obtaining a TPIN, businesses register for the specific taxes that match their turnover "
            "and staffing—such as Turnover Tax, Income Tax, PAYE for employees, or VAT."
        ),
        eligibility="Registered individuals or businesses holding an active ZRA TPIN.",
        procedure_summary=(
            "1. Log into ZRA TaxOnline using your TPIN credentials. "
            "2. Navigate to profile amendments and select the relevant tax type. "
            "3. Upload supporting documents (especially for voluntary VAT registration). "
            "4. Submit for ZRA verification and monitor return filing deadlines."
        ),
        estimated_processing_time="2 to 5 working days depending on tax type verification",
        official_website="https://www.zra.org.zm",
        official_application_link="https://www.zra.org.zm",
        contact_information="ZRA Call Centre: 4111 | Email: advice@zra.org.zm",
        notes_and_limitations="GovZa does not offer tax advisory guarantees; confirm thresholds directly with ZRA.",
        verification_status="verified",
        is_published=True,
        last_verified_at=now,
        next_review_date=review_date,
    )
    db.add(tax_reg)
    db.flush()

    for idx, (title, desc, _step) in enumerate(
        [
            ("Hold an Active TPIN", "Ensure your individual or business TPIN is active before adding tax obligations.", 1),
            ("Identify Applicable Tax Types", "Determine whether Turnover Tax, Income Tax, PAYE (if employing staff), or VAT applies.", 2),
            ("Amend Profile on ZRA TaxOnline", "Request tax type activation via TaxOnline and upload supporting documents.", 3),
        ],
        start=1,
    ):
        db.add(
            ServiceRequirement(
                service_id=tax_reg.id,
                title=title,
                description=desc,
                step_number=idx,
                sort_order=idx,
                is_mandatory=True,
                source_url="https://www.zra.org.zm",
                verification_status="verified",
            )
        )

    for idx, (doc_name, desc, cond) in enumerate(
        [
            ("PACRA Certificate of Incorporation/Registration", "Proof of registered business entity.", "Businesses"),
            ("Proof of Fixed Place of Business & Tenancy/Ownership", "Utility bill and lease/ownership proof.", "Voluntary VAT registration"),
            ("3 Months Business Bank Statements & Business Plan", "Latest bank statements and projected cash flows.", "Voluntary VAT registration"),
        ],
        start=1,
    ):
        db.add(
            ServiceDocument(
                service_id=tax_reg.id,
                document_name=doc_name,
                description=desc,
                is_mandatory=False,
                applicable_condition=cond,
                sort_order=idx,
                source_url="https://www.zra.org.zm",
            )
        )

    db.add(
        ServiceFee(
            service_id=tax_reg.id,
            fee_name="ZRA Tax Type Registration",
            fee_category="statutory",
            amount=Decimal("0.00"),
            currency="ZMW",
            fee_notes="Registering tax types on TaxOnline is free of charge.",
            is_variable=False,
            verification_status="verified",
            source_url="https://www.zra.org.zm",
            last_verified_at=now,
        )
    )

    # 4. Knowledge Documents + Chunks
    kb_docs = [
        (
            pacra.id,
            company_inc.id,
            sources_by_url["https://www.pacra.org.zm"].id,
            "PACRA Private Limited Company Incorporation Guide",
            "Business Registration",
            "https://www.pacra.org.zm",
            (
                "Incorporating a Private Company Limited by Shares in Zambia is governed by the Companies Act "
                "No. 10 of 2017 and administered by PACRA (Patents and Companies Registration Agency). "
                "Step 1: Apply for Name Clearance using Companies Form 1 (verified fee ZMW 120.00) to confirm "
                "your proposed company name is unique. Step 2 (optional): Reserve the cleared name using "
                "Companies Form 2 (verified fee ZMW 213.33). Step 3: Submit Companies Form 3 (Application for "
                "Incorporation) online via pacra.org.zm or at a PACRA office with director and shareholder NRCs "
                "or passports, a registered office address in Zambia, and declared nominal share capital. "
                "The incorporation base fee starts from ZMW 1,266.67 and scales with declared nominal share capital. "
                "Once incorporated, PACRA issues a digital Certificate of Incorporation and interfaces with ZRA "
                "for company TPIN generation."
            ),
        ),
        (
            pacra.id,
            biz_name.id,
            sources_by_url["https://www.pacra.org.zm/business-registration"].id,
            "PACRA Business Name Registration Guide",
            "Business Registration",
            "https://www.pacra.org.zm",
            (
                "Business Name registration in Zambia is governed by the Registration of Business Names Act "
                "and suits sole proprietors and partnerships. Applicants must be 18 years or older. "
                "Process: Run a name clearance check, complete BN Form III with owner or partner NRC/passport "
                "details, business physical address, and business activities, then submit through PACRA. "
                "Current Business Name registration fees are not verified in this record and must be confirmed "
                "directly on pacra.org.zm."
            ),
        ),
        (
            pacra.id,
            comparison_svc.id,
            sources_by_url["https://www.pacra.org.zm/business-registration"].id,
            "Difference Between a Business Name and a Limited Company in Zambia",
            "Business Advisory",
            "https://www.pacra.org.zm",
            (
                "A Business Name (sole proprietorship or partnership) is simpler to register and maintain, "
                "but the business is not legally separate from the owner—the owner has personal liability. "
                "A Private Limited Company is a separate legal person with limited liability for shareholders, "
                "formal director governance, share capital, and annual statutory returns under the Companies Act."
            ),
        ),
        (
            zra.id,
            tpin_svc.id,
            sources_by_url["https://www.zra.org.zm/tpin-registration/"].id,
            "ZRA TPIN Registration Requirements & Process",
            "Tax Registration",
            "https://www.zra.org.zm",
            (
                "A ZRA Taxpayer Identification Number (TPIN) is a unique 10-digit number required for tax "
                "dealings, opening bank accounts, trading, and property transfers in Zambia. TPIN registration "
                "is free (ZMW 0.00). Zambian citizens applying as individuals need a valid NRC and a clear sketch "
                "map of their residential address via ZRA Fast Track TPIN Registration on zra.org.zm. Foreign "
                "nationals require a valid passport, immigration permit, and address sketch map. Companies and "
                "business names registered through PACRA usually receive an auto-generated TPIN via the PACRA-ZRA "
                "systemic interface; supporting business setup documents include PACRA certificate, directors' "
                "NRCs/passports, proof of fixed business place such as a utility bill, and a location sketch map."
            ),
        ),
        (
            zra.id,
            tax_reg.id,
            sources_by_url["https://www.zra.org.zm"].id,
            "ZRA Tax Types and TaxOnline Registration Guidance",
            "Tax Compliance",
            "https://www.zra.org.zm",
            (
                "Once you hold a TPIN, you can add tax types on the ZRA TaxOnline portal (profile amendments) "
                "free of charge. Common business taxes include Turnover Tax, Income Tax, PAYE (for employers), "
                "and Value Added Tax (VAT). Voluntary VAT registration requires proof of a fixed place of business "
                "(utility bill), sketch map, proof of ownership or tenancy, latest 3 months business bank statements, "
                "business plan and projected cash flows, and PACRA certificate. ZRA Call Centre: 4111 or advice@zra.org.zm."
            ),
        ),
    ]

    for inst_id, svc_id, src_id, title, cat, src_url, content in kb_docs:
        doc = KnowledgeDocument(
            institution_id=inst_id,
            service_id=svc_id,
            source_id=src_id,
            title=title,
            category=cat,
            raw_content=content,
            source_url=src_url,
            verification_status="verified",
            is_published=True,
            last_verified_at=now,
            next_review_date=review_date,
            metadata_json={"institution_id": str(inst_id), "service_id": str(svc_id)},
        )
        db.add(doc)
        db.flush()

        for idx, chunk in enumerate(chunk_text(content, max_chars=500, overlap=80)):
            db.add(
                KnowledgeChunk(
                    document_id=doc.id,
                    chunk_index=idx,
                    content=chunk,
                    token_count=len(chunk.split()),
                    embedding_model="lexical-fallback-v1",
                    embedding_vector=None,
                    metadata_json={
                        "title": title,
                        "source_url": src_url,
                        "verification_status": "verified",
                    },
                )
            )

    db.flush()


def run_seed(db: Session) -> None:
    """Run all idempotent seeders."""
    roles = seed_rbac(db)
    bootstrap_admin(db, roles)
    seed_default_settings(db)
    seed_pacra_and_zra(db)
    db.commit()
