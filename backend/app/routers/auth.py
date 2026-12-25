from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_client_ip, get_current_user
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_password_hash,
    verify_password,
)
from app.models import Administrator, Employee, User
from app.services.audit import log_audit

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# Simple in-memory rate limiter for login attempts (max 10 attempts per 5 minutes per key)
_login_attempts: Dict[str, List[datetime]] = defaultdict(list)
MAX_ATTEMPTS = 10
WINDOW_SECONDS = 300


def _check_rate_limit(key: str) -> None:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=WINDOW_SECONDS)
    _login_attempts[key] = [t for t in _login_attempts[key] if t > cutoff]
    if len(_login_attempts[key]) >= MAX_ATTEMPTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again in 5 minutes.",
        )


def _record_failed_attempt(key: str) -> None:
    _login_attempts[key].append(datetime.now(timezone.utc))


class LoginRequest(BaseModel):
    employee_code: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


@router.post("/login")
async def login(payload: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = get_client_ip(request) or "unknown"
    rate_key = f"{ip}:{payload.employee_code.strip().upper()}"
    _check_rate_limit(rate_key)

    result = await db.execute(
        select(User).where(User.employee_code == payload.employee_code.strip())
    )
    user = result.scalar_one_or_none()
    if not user or not verify_password(payload.password, user.password_hash):
        _record_failed_attempt(rate_key)
        await log_audit(
            db,
            actor_user_id=user.id if user else None,
            action="LOGIN_FAILED",
            entity_type="user",
            entity_id=payload.employee_code,
            ip_address=ip,
        )
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Employee ID or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Contact an administrator.",
        )

    full_name = user.employee_code
    employee_id = None
    if user.role == "employee" or user.role == "manager":
        emp_res = await db.execute(select(Employee).where(Employee.user_id == user.id))
        emp = emp_res.scalar_one_or_none()
        if emp:
            full_name = emp.full_name
            employee_id = emp.id
    if user.role == "super_admin":
        adm_res = await db.execute(select(Administrator).where(Administrator.user_id == user.id))
        adm = adm_res.scalar_one_or_none()
        if adm:
            full_name = adm.full_name

    token_data = {"sub": str(user.id), "role": user.role, "employee_code": user.employee_code}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)

    await log_audit(
        db,
        actor_user_id=user.id,
        action="LOGIN_SUCCESS",
        entity_type="user",
        entity_id=user.id,
        ip_address=ip,
    )
    await db.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "employee_code": user.employee_code,
            "email": user.email,
            "role": user.role,
            "full_name": full_name,
            "employee_id": employee_id,
        },
    }


@router.post("/refresh")
async def refresh_token(payload: RefreshRequest, db: AsyncSession = Depends(get_db)):
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")
    user_id = decoded.get("sub")
    result = await db.execute(select(User).where(User.id == int(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive.")

    token_data = {"sub": str(user.id), "role": user.role, "employee_code": user.employee_code}
    return {
        "access_token": create_access_token(token_data),
        "token_type": "bearer",
    }


@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    full_name = current_user.employee_code
    employee_id = None
    emp_res = await db.execute(select(Employee).where(Employee.user_id == current_user.id))
    emp = emp_res.scalar_one_or_none()
    if emp:
        full_name = emp.full_name
        employee_id = emp.id
    else:
        adm_res = await db.execute(select(Administrator).where(Administrator.user_id == current_user.id))
        adm = adm_res.scalar_one_or_none()
        if adm:
            full_name = adm.full_name

    return {
        "id": current_user.id,
        "employee_code": current_user.employee_code,
        "email": current_user.email,
        "role": current_user.role,
        "full_name": full_name,
        "employee_id": employee_id,
        "is_active": current_user.is_active,
    }


@router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    if len(payload.new_password) < 8:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must be at least 8 characters.")
    current_user.password_hash = get_password_hash(payload.new_password)
    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="PASSWORD_CHANGED",
        entity_type="user",
        entity_id=current_user.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Password updated successfully."}
