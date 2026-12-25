import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_client_ip, get_current_employee, get_current_user, require_roles
from app.core.security import utc_now
from app.models import (
    Attendance,
    BreakRecord,
    CompanySettings,
    Employee,
    EmployeeProjectAssignment,
    Project,
    User,
    WorkSession,
)
from app.services.audit import create_notification, log_audit

router = APIRouter(prefix="/api/attendance", tags=["Attendance & Breaks"])


def _utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Return a timezone-aware UTC datetime.

    SQLite does not persist tzinfo, so datetimes round-tripped from the
    database arrive naive (interpreted as UTC).  Normalise both naive and
    aware values to aware UTC so duration calculations never mix naive and
    aware datetimes.
    """
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _diff_seconds(end: datetime, start: Optional[datetime]) -> int:
    """Seconds between two datetimes, tolerant of naive/aware storage."""
    if start is None:
        return 0
    return int((_utc(end) - _utc(start)).total_seconds())


class StartShiftRequest(BaseModel):
    project_id: int


class BreakNoteRequest(BaseModel):
    notes: Optional[str] = None


class CorrectAttendanceRequest(BaseModel):
    status: str
    notes: str


async def _get_settings(db: AsyncSession) -> CompanySettings:
    res = await db.execute(select(CompanySettings).limit(1))
    s = res.scalar_one_or_none()
    if not s:
        s = CompanySettings()
        db.add(s)
        await db.flush()
    return s


@router.get("/current-session")
async def get_current_session(
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    ws_res = await db.execute(
        select(WorkSession)
        .where(WorkSession.employee_id == employee.id, WorkSession.status == "active")
        .order_by(desc(WorkSession.login_time))
    )
    ws = ws_res.scalar_one_or_none()
    if not ws:
        return {"active": False, "session": None, "active_break": None}

    proj_name = None
    if ws.project_id:
        p_res = await db.execute(select(Project.name).where(Project.id == ws.project_id))
        proj_name = p_res.scalar_one_or_none()

    brk_res = await db.execute(
        select(BreakRecord)
        .where(BreakRecord.work_session_id == ws.id, BreakRecord.break_end.is_(None))
        .order_by(desc(BreakRecord.break_start))
    )
    active_brk = brk_res.scalar_one_or_none()

    return {
        "active": True,
        "session": {
            "id": ws.id,
            "session_uuid": ws.session_uuid,
            "project_id": ws.project_id,
            "project_name": proj_name,
            "login_time": ws.login_time,
            "status": ws.status,
        },
        "active_break": {
            "id": active_brk.id,
            "break_start": active_brk.break_start,
        }
        if active_brk
        else None,
    }


@router.post("/start-shift")
async def start_shift(
    payload: StartShiftRequest,
    request: Request,
    employee: Employee = Depends(get_current_employee),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Rule 4 & 5: Prevent duplicate active sessions
    active_res = await db.execute(
        select(WorkSession).where(WorkSession.employee_id == employee.id, WorkSession.status == "active")
    )
    if active_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You already have an active working session. End your current shift first.",
        )

    # Verify employee is assigned to this project
    assign_res = await db.execute(
        select(EmployeeProjectAssignment).where(
            EmployeeProjectAssignment.employee_id == employee.id,
            EmployeeProjectAssignment.project_id == payload.project_id,
            EmployeeProjectAssignment.is_active == True,
        )
    )
    if not assign_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not assigned to this project.",
        )

    # Rule 2 & 3: Server-generated UTC timestamp
    now = utc_now()
    today = now.date()
    settings_obj = await _get_settings(db)

    # Determine if Late
    scheduled_start = datetime.combine(today, settings_obj.work_start_time, tzinfo=timezone.utc)
    grace_cutoff = scheduled_start + timedelta(minutes=settings_obj.grace_period_minutes)
    is_late = now > grace_cutoff
    att_status = "Late" if is_late else "Working"

    att_res = await db.execute(
        select(Attendance).where(Attendance.employee_id == employee.id, Attendance.date == today)
    )
    attendance = att_res.scalar_one_or_none()
    if not attendance:
        attendance = Attendance(
            employee_id=employee.id,
            date=today,
            status=att_status,
            login_time=now,
        )
        db.add(attendance)
        await db.flush()
    else:
        attendance.status = "Working"
        if not attendance.login_time:
            attendance.login_time = now

    session_uuid = str(uuid.uuid4())
    ws = WorkSession(
        session_uuid=session_uuid,
        employee_id=employee.id,
        attendance_id=attendance.id,
        project_id=payload.project_id,
        login_time=now,
        status="active",
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:255],
    )
    db.add(ws)

    if is_late and settings_obj.notify_on_late:
        await create_notification(
            db,
            recipient_user_id=current_user.id,
            title="Late Arrival Recorded",
            message=f"Your shift started at {now.strftime('%H:%M UTC')}, which is after the {settings_obj.grace_period_minutes}-minute grace period.",
            category="attendance",
        )

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="SHIFT_STARTED",
        entity_type="work_session",
        entity_id=session_uuid,
        new_values={"project_id": payload.project_id, "login_time": now.isoformat(), "status": att_status},
        ip_address=get_client_ip(request),
    )
    await db.commit()

    return {
        "session_uuid": session_uuid,
        "login_time": now,
        "status": att_status,
        "project_id": payload.project_id,
    }


@router.post("/end-shift")
async def end_shift(
    request: Request,
    employee: Employee = Depends(get_current_employee),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ws_res = await db.execute(
        select(WorkSession).where(WorkSession.employee_id == employee.id, WorkSession.status == "active")
    )
    ws = ws_res.scalar_one_or_none()
    if not ws:
        raise HTTPException(status_code=400, detail="No active working session found.")

    now = utc_now()

    # Close any open break automatically
    brk_res = await db.execute(
        select(BreakRecord).where(BreakRecord.work_session_id == ws.id, BreakRecord.break_end.is_(None))
    )
    open_brk = brk_res.scalar_one_or_none()
    if open_brk:
        open_brk.break_end = now
        open_brk.duration_seconds = _diff_seconds(now, open_brk.break_start)

    ws.logout_time = now
    ws.status = "closed"

    att_res = await db.execute(select(Attendance).where(Attendance.id == ws.attendance_id))
    attendance = att_res.scalar_one_or_none()
    if attendance:
        attendance.logout_time = now
        attendance.status = "Logged Out"
        # Calculate total break seconds for this attendance
        all_brks = await db.execute(
            select(BreakRecord).where(BreakRecord.attendance_id == attendance.id)
        )
        total_brk = sum(b.duration_seconds for b in all_brks.scalars().all())
        attendance.total_break_seconds = total_brk

        # Total session seconds minus break seconds
        session_secs = _diff_seconds(now, ws.login_time)
        attendance.total_work_seconds += max(0, session_secs - total_brk)

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="SHIFT_ENDED",
        entity_type="work_session",
        entity_id=ws.session_uuid,
        new_values={"logout_time": now.isoformat()},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Shift ended successfully.", "logout_time": now}


@router.post("/break/start")
async def start_break(
    payload: BreakNoteRequest,
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    ws_res = await db.execute(
        select(WorkSession).where(WorkSession.employee_id == employee.id, WorkSession.status == "active")
    )
    ws = ws_res.scalar_one_or_none()
    if not ws:
        raise HTTPException(status_code=400, detail="You must have an active shift to start a break.")

    open_brk = await db.execute(
        select(BreakRecord).where(BreakRecord.work_session_id == ws.id, BreakRecord.break_end.is_(None))
    )
    if open_brk.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="You already have an active break.")

    brk = BreakRecord(
        employee_id=employee.id,
        attendance_id=ws.attendance_id,
        work_session_id=ws.id,
        break_start=utc_now(),
        notes=payload.notes,
    )
    db.add(brk)
    await db.commit()
    return {"message": "Break started.", "break_start": brk.break_start}


@router.post("/break/end")
async def end_break(
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    brk_res = await db.execute(
        select(BreakRecord).where(BreakRecord.employee_id == employee.id, BreakRecord.break_end.is_(None))
    )
    brk = brk_res.scalar_one_or_none()
    if not brk:
        raise HTTPException(status_code=400, detail="No active break found.")

    now = utc_now()
    brk.break_end = now
    brk.duration_seconds = _diff_seconds(now, brk.break_start)

    settings_obj = await _get_settings(db)
    if brk.duration_seconds > settings_obj.permitted_break_minutes * 60:
        brk.is_excessive = True

    await db.commit()
    return {
        "message": "Break ended.",
        "duration_seconds": brk.duration_seconds,
        "is_excessive": brk.is_excessive,
    }


@router.get("/history")
async def get_attendance_history(
    employee_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Attendance, Employee).join(Employee, Attendance.employee_id == Employee.id)
    if current_user.role == "employee":
        emp_res = await db.execute(select(Employee).where(Employee.user_id == current_user.id))
        emp = emp_res.scalar_one_or_none()
        if not emp:
            return []
        query = query.where(Attendance.employee_id == emp.id)
    elif employee_id:
        query = query.where(Attendance.employee_id == employee_id)

    if start_date:
        query = query.where(Attendance.date >= start_date)
    if end_date:
        query = query.where(Attendance.date <= end_date)

    res = await db.execute(query.order_by(desc(Attendance.date)).limit(200))
    rows = res.all()
    return [
        {
            "id": att.id,
            "employee_id": emp.id,
            "employee_code": emp.employee_code,
            "employee_name": emp.full_name,
            "date": att.date,
            "status": att.status,
            "login_time": att.login_time,
            "logout_time": att.logout_time,
            "total_work_hours": round(att.total_work_seconds / 3600, 2),
            "total_break_minutes": round(att.total_break_seconds / 60, 1),
            "is_flagged_missing_logout": att.is_flagged_missing_logout,
            "notes": att.notes,
        }
        for att, emp in rows
    ]


@router.post("/{attendance_id}/correct")
async def correct_attendance(
    attendance_id: int,
    payload: CorrectAttendanceRequest,
    request: Request,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Attendance).where(Attendance.id == attendance_id))
    att = res.scalar_one_or_none()
    if not att:
        raise HTTPException(status_code=404, detail="Attendance record not found.")

    old_values = {"status": att.status, "notes": att.notes}
    att.status = payload.status
    att.notes = payload.notes
    att.is_flagged_missing_logout = False

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="ATTENDANCE_CORRECTED",
        entity_type="attendance",
        entity_id=att.id,
        old_values=old_values,
        new_values={"status": payload.status, "notes": payload.notes},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Attendance corrected and logged in audit trail."}
