"""Authentication, RBAC, password recovery, and user management endpoints."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, record_audit_log, require_permission
from app.core.config import get_settings
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.db.session import get_db
from app.models import Role, User
from app.schemas import (
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RefreshRequest,
    TokenResponse,
    UserCreateRequest,
    UserOut,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _to_user_out(user: User) -> UserOut:
    return UserOut(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else "support_agent",
        is_active=user.is_active,
        last_login_at=user.last_login_at,
    )


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(
        select(User).options(joinedload(User.role)).where(User.email == payload.email.lower())
    )
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    user.last_login_at = datetime.now(timezone.utc)
    role_name = user.role.name if user.role else "support_agent"
    access = create_token(str(user.id), role_name, token_type="access")
    refresh = create_token(str(user.id), role_name, token_type="refresh")
    record_audit_log(
        db,
        actor=user,
        action="auth.login",
        entity_type="user",
        entity_id=str(user.id),
        request=request,
    )
    db.commit()
    return TokenResponse(access_token=access, refresh_token=refresh, user=_to_user_out(user))


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type.")

    user = db.scalar(
        select(User)
        .options(joinedload(User.role))
        .where(User.id == uuid.UUID(str(decoded["sub"])))
    )
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User unavailable.")

    role_name = user.role.name if user.role else "support_agent"
    access = create_token(str(user.id), role_name, token_type="access")
    refresh = create_token(str(user.id), role_name, token_type="refresh")
    return TokenResponse(access_token=access, refresh_token=refresh, user=_to_user_out(user))


@router.post("/logout")
async def logout(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    record_audit_log(
        db,
        actor=user,
        action="auth.logout",
        entity_type="user",
        entity_id=str(user.id),
        request=request,
    )
    db.commit()
    return {"message": "Logged out."}


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
    return _to_user_out(user)


@router.post("/password-reset-request")
async def request_password_reset(payload: PasswordResetRequest, db: Session = Depends(get_db)):
    """
    Generate a short-lived password reset token for an active admin user.
    In production without outbound email configured, token is stored hashed and admins recover via CLI.
    """
    settings = get_settings()
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    response: dict = {
        "message": "If an active account exists for that email, a password reset procedure has been initiated."
    }
    if user and user.is_active:
        raw_token = secrets.token_urlsafe(24)
        user.reset_token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        db.commit()
        if settings.app_env == "development":
            response["dev_reset_token"] = raw_token
    return response


@router.post("/password-reset-confirm")
async def confirm_password_reset(payload: PasswordResetConfirmRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not user.reset_token_hash or not user.reset_token_expires_at:
        raise HTTPException(status_code=400, detail="Invalid or expired reset request.")

    expires = user.reset_token_expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if datetime.now(timezone.utc) > expires:
        raise HTTPException(status_code=400, detail="Reset token has expired.")

    candidate_hash = hashlib.sha256(payload.reset_token.encode()).hexdigest()
    if not secrets.compare_digest(candidate_hash, user.reset_token_hash):
        raise HTTPException(status_code=400, detail="Invalid reset token.")

    user.password_hash = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    db.commit()
    return {"message": "Password updated successfully."}


@router.get("/users")
async def list_users(
    _actor: User = Depends(require_permission("users:read")),
    db: Session = Depends(get_db),
):
    users = db.scalars(select(User).options(joinedload(User.role)).order_by(User.created_at.desc())).all()
    return [_to_user_out(u) for u in users]


@router.post("/users", response_model=UserOut, status_code=201)
async def create_user(
    payload: UserCreateRequest,
    request: Request,
    actor: User = Depends(require_permission("users:write")),
    db: Session = Depends(get_db),
):
    if db.scalar(select(User).where(User.email == payload.email.lower())):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    role = db.scalar(select(Role).where(Role.name == payload.role_name))
    if not role:
        raise HTTPException(status_code=400, detail="Invalid role.")

    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()
    record_audit_log(
        db,
        actor=actor,
        action="user.create",
        entity_type="user",
        entity_id=str(user.id),
        details={"email": user.email, "role": role.name},
        request=request,
    )
    db.commit()
    db.refresh(user)
    user.role = role
    return _to_user_out(user)
