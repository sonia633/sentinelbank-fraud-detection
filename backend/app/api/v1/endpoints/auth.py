"""Authentication endpoints: register, login, refresh, current user."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import (
    REFRESH_TOKEN_TYPE,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.enums import UserRole
from app.models.user import Role, User
from app.schemas.auth import Token, TokenRefresh, UserOut, UserRegister
from app.services.audit_service import record_audit

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _issue_tokens(user: User) -> Token:
    return Token(
        access_token=create_access_token(user.id, user.role.name),
        refresh_token=create_refresh_token(user.id, user.role.name),
    )


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, request: Request, db: Session = Depends(get_db)):
    existing = db.scalar(select(User).where(User.email == payload.email))
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")

    role = db.scalar(select(Role).where(Role.name == payload.role.value))
    if role is None:
        role = Role(name=payload.role.value, description=payload.role.value)
        db.add(role)
        db.flush()

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role_id=role.id,
        is_superuser=payload.role == UserRole.ADMINISTRATOR,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    record_audit(
        db, user_id=user.id, action="user.register", entity_type="user",
        entity_id=user.id, ip_address=request.client.host if request.client else None,
    )
    return UserOut(
        id=user.id, email=user.email, full_name=user.full_name,
        is_active=user.is_active, role=user.role.name, created_at=user.created_at,
    )


@router.post("/login", response_model=Token)
def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.email == form_data.username))
    if user is None or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "User account is disabled")

    user.last_login = datetime.now(timezone.utc)
    db.commit()
    record_audit(
        db, user_id=user.id, action="user.login", entity_type="user", entity_id=user.id,
        ip_address=request.client.host if request.client else None,
    )
    return _issue_tokens(user)


@router.post("/refresh", response_model=Token)
def refresh_token(payload: TokenRefresh, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if decoded is None or decoded.get("type") != REFRESH_TOKEN_TYPE:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
    user = db.get(User, int(decoded["sub"]))
    if user is None or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found or inactive")
    return _issue_tokens(user)


@router.get("/me", response_model=UserOut)
def me(current: User = Depends(get_current_user)):
    return UserOut(
        id=current.id, email=current.email, full_name=current.full_name,
        is_active=current.is_active, role=current.role.name,
        created_at=current.created_at, last_login=current.last_login,
    )
