from datetime import time
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_client_ip, get_current_user, require_roles
from app.core.security import get_password_hash
from app.models import Administrator, AuditLog, CompanySettings, Notification, User
from app.services.audit import log_audit

router = APIRouter(prefix="/api/admin", tags=["Admin & Settings"])


class SettingsUpdate(BaseModel):
    company_name: Optional[str] = None
    timezone: Optional[str] = None
    work_start_time: Optional[str] = None  # "09:00"
    work_end_time: Optional[str] = None    # "18:00"
    grace_period_minutes: Optional[int] = None
    default_daily_target: Optional[int] = None
    permitted_break_minutes: Optional[int] = None
    shift_hours: Optional[int] = None
    notify_on_login: Optional[bool] = None
    notify_on_logout: Optional[bool] = None
    notify_on_late: Optional[bool] = None
    notify_on_missing_logout: Optional[bool] = None
    notify_on_target_achieved: Optional[bool] = None
    notify_on_hourly_miss: Optional[bool] = None


class CreateAdminRequest(BaseModel):
    employee_code: str
    email: EmailStr
    full_name: str
    password: str
    department: Optional[str] = None
    permissions_note: Optional[str] = None


@router.get("/settings")
async def get_company_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(CompanySettings).limit(1))
    settings_obj = res.scalar_one_or_none()
    if not settings_obj:
        settings_obj = CompanySettings()
        db.add(settings_obj)
        await db.commit()
        await db.refresh(settings_obj)
    return {
        "id": settings_obj.id,
        "company_name": settings_obj.company_name,
        "timezone": settings_obj.timezone,
        "work_start_time": settings_obj.work_start_time.strftime("%H:%M"),
        "work_end_time": settings_obj.work_end_time.strftime("%H:%M"),
        "grace_period_minutes": settings_obj.grace_period_minutes,
        "default_daily_target": settings_obj.default_daily_target,
        "permitted_break_minutes": settings_obj.permitted_break_minutes,
        "shift_hours": settings_obj.shift_hours,
        "notify_on_login": settings_obj.notify_on_login,
        "notify_on_logout": settings_obj.notify_on_logout,
        "notify_on_late": settings_obj.notify_on_late,
        "notify_on_missing_logout": settings_obj.notify_on_missing_logout,
        "notify_on_target_achieved": settings_obj.notify_on_target_achieved,
        "notify_on_hourly_miss": settings_obj.notify_on_hourly_miss,
    }


@router.put("/settings")
async def update_company_settings(
    payload: SettingsUpdate,
    request: Request,
    current_user: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(CompanySettings).limit(1))
    settings_obj = res.scalar_one_or_none()
    if not settings_obj:
        settings_obj = CompanySettings()
        db.add(settings_obj)

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if field in ("work_start_time", "work_end_time") and value is not None:
            parts = value.split(":")
            setattr(settings_obj, field, time(int(parts[0]), int(parts[1])))
        else:
            setattr(settings_obj, field, value)

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="SETTINGS_UPDATED",
        entity_type="company_settings",
        entity_id=settings_obj.id,
        new_values=data,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Company settings updated."}


@router.get("/administrators")
async def list_administrators(
    current_user: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Administrator, User)
        .join(User, Administrator.user_id == User.id)
        .order_by(Administrator.id)
    )
    rows = res.all()
    return [
        {
            "id": adm.id,
            "user_id": user.id,
            "employee_code": user.employee_code,
            "email": user.email,
            "full_name": adm.full_name,
            "department": adm.department,
            "is_active": user.is_active,
            "created_at": adm.created_at,
        }
        for adm, user in rows
    ]


@router.post("/administrators", status_code=status.HTTP_201_CREATED)
async def create_administrator(
    payload: CreateAdminRequest,
    request: Request,
    current_user: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(
        select(User).where((User.employee_code == payload.employee_code) | (User.email == payload.email))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Employee code or email already exists.")

    user = User(
        employee_code=payload.employee_code.strip(),
        email=payload.email.strip(),
        password_hash=get_password_hash(payload.password),
        role="super_admin",
        is_active=True,
    )
    db.add(user)
    await db.flush()

    adm = Administrator(
        user_id=user.id,
        full_name=payload.full_name.strip(),
        department=payload.department,
        permissions_note=payload.permissions_note,
    )
    db.add(adm)
    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="ADMIN_CREATED",
        entity_type="administrator",
        entity_id=user.employee_code,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Administrator created.", "employee_code": user.employee_code}


@router.get("/audit-logs")
async def get_audit_logs(
    limit: int = 100,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(min(limit, 500)))
    logs = res.scalars().all()
    return [
        {
            "id": l.id,
            "actor_user_id": l.actor_user_id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "old_values": l.old_values,
            "new_values": l.new_values,
            "ip_address": l.ip_address,
            "created_at": l.created_at,
        }
        for l in logs
    ]


@router.get("/notifications")
async def get_my_notifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Notification)
        .where(Notification.recipient_user_id == current_user.id)
        .order_by(desc(Notification.created_at))
        .limit(50)
    )
    items = res.scalars().all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in items
    ]


@router.post("/notifications/{notif_id}/read")
async def mark_notification_read(
    notif_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Notification).where(
            Notification.id == notif_id,
            Notification.recipient_user_id == current_user.id,
        )
    )
    notif = res.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    await db.commit()
    return {"message": "Marked as read."}
