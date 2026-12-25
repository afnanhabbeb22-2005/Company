from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_client_ip, get_current_employee, get_current_user, require_roles
from app.core.security import utc_now
from app.models import (
    Attendance,
    CompanySettings,
    Employee,
    EmployeeProjectAssignment,
    ProductivityRecord,
    Project,
    User,
    WorkSession,
)
from app.services.audit import create_notification, log_audit

router = APIRouter(prefix="/api/productivity", tags=["Productivity & Dashboards"])


class SubmitProductivityRequest(BaseModel):
    project_id: int
    reporting_period: str  # e.g. "09:00-10:00"
    completed_count: int
    notes: Optional[str] = None


class OcrIngestRequest(BaseModel):
    employee_code: str
    project_code: str
    target_date: date
    reporting_period: str
    completed_count: int


async def _get_shift_hours(db: AsyncSession) -> int:
    res = await db.execute(select(CompanySettings.shift_hours).limit(1))
    val = res.scalar_one_or_none()
    return val if val and val > 0 else 8


@router.post("/submit", status_code=status.HTTP_201_CREATED)
async def submit_hourly_productivity(
    payload: SubmitProductivityRequest,
    request: Request,
    employee: Employee = Depends(get_current_employee),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.completed_count < 0:
        raise HTTPException(status_code=400, detail="Completed count cannot be negative.")

    # Verify project assignment
    assign_res = await db.execute(
        select(EmployeeProjectAssignment).where(
            EmployeeProjectAssignment.employee_id == employee.id,
            EmployeeProjectAssignment.project_id == payload.project_id,
            EmployeeProjectAssignment.is_active == True,
        )
    )
    if not assign_res.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="You are not assigned to this project.")

    today = utc_now().date()

    # Prevent duplicate submission for same employee, project, date, reporting_period
    dup_res = await db.execute(
        select(ProductivityRecord).where(
            ProductivityRecord.employee_id == employee.id,
            ProductivityRecord.project_id == payload.project_id,
            ProductivityRecord.date == today,
            ProductivityRecord.reporting_period == payload.reporting_period,
        )
    )
    if dup_res.scalar_one_or_none():
        raise HTTPException(
            status_code=400,
            detail=f"Productivity for {payload.reporting_period} on this project has already been submitted today.",
        )

    shift_hours = await _get_shift_hours(db)
    hourly_target = max(1, employee.daily_target // shift_hours)

    ws_res = await db.execute(
        select(WorkSession.id).where(WorkSession.employee_id == employee.id, WorkSession.status == "active")
    )
    active_ws_id = ws_res.scalar_one_or_none()

    record = ProductivityRecord(
        employee_id=employee.id,
        project_id=payload.project_id,
        work_session_id=active_ws_id,
        date=today,
        reporting_period=payload.reporting_period,
        target_count=hourly_target,
        completed_count=payload.completed_count,
        source="manual",
        status="submitted",
        submitted_at=utc_now(),
        notes=payload.notes,
    )
    db.add(record)
    await db.flush()

    if payload.completed_count < hourly_target:
        await create_notification(
            db,
            recipient_user_id=current_user.id,
            title="Hourly Target Below Goal",
            message=f"You recorded {payload.completed_count} images for {payload.reporting_period} (Target: {hourly_target}).",
            category="productivity",
        )

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="PRODUCTIVITY_SUBMITTED",
        entity_type="productivity_record",
        entity_id=record.id,
        new_values={
            "project_id": payload.project_id,
            "period": payload.reporting_period,
            "completed_count": payload.completed_count,
        },
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"id": record.id, "message": "Hourly productivity recorded.", "target_count": hourly_target}


@router.post("/ocr-ingest")
async def ocr_ingest_productivity(
    payload: OcrIngestRequest,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    emp_res = await db.execute(select(Employee).where(Employee.employee_code == payload.employee_code))
    emp = emp_res.scalar_one_or_none()
    proj_res = await db.execute(select(Project).where(Project.code == payload.project_code))
    proj = proj_res.scalar_one_or_none()
    if not emp or not proj:
        raise HTTPException(status_code=404, detail="Employee or Project not found.")

    shift_hours = await _get_shift_hours(db)
    hourly_target = max(1, emp.daily_target // shift_hours)

    record = ProductivityRecord(
        employee_id=emp.id,
        project_id=proj.id,
        date=payload.target_date,
        reporting_period=payload.reporting_period,
        target_count=hourly_target,
        completed_count=payload.completed_count,
        source="ocr_api",
        status="approved",
        submitted_at=utc_now(),
    )
    db.add(record)
    await db.commit()
    return {"message": "OCR productivity ingested.", "id": record.id}


@router.get("/my-dashboard")
async def get_employee_dashboard(
    employee: Employee = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db),
):
    today = utc_now().date()
    week_ago = today - timedelta(days=6)
    month_ago = today - timedelta(days=29)

    # Today's productivity records
    today_res = await db.execute(
        select(ProductivityRecord, Project.name)
        .join(Project, ProductivityRecord.project_id == Project.id)
        .where(ProductivityRecord.employee_id == employee.id, ProductivityRecord.date == today)
        .order_by(ProductivityRecord.reporting_period)
    )
    today_rows = today_res.all()
    completed_today = sum(r.completed_count for r, _ in today_rows)
    daily_target = employee.daily_target
    remaining = max(0, daily_target - completed_today)
    completion_pct = round((completed_today / daily_target) * 100, 1) if daily_target > 0 else 0.0

    hourly_breakdown = [
        {
            "id": r.id,
            "period": r.reporting_period,
            "project_name": proj_name,
            "target": r.target_count,
            "completed": r.completed_count,
            "underperforming": r.completed_count < r.target_count,
        }
        for r, proj_name in today_rows
    ]

    # Today's attendance
    att_res = await db.execute(
        select(Attendance).where(Attendance.employee_id == employee.id, Attendance.date == today)
    )
    att = att_res.scalar_one_or_none()
    working_hours = round(att.total_work_seconds / 3600, 2) if att else 0.0

    # Weekly history (last 7 days)
    weekly_res = await db.execute(
        select(ProductivityRecord.date, func.sum(ProductivityRecord.completed_count))
        .where(ProductivityRecord.employee_id == employee.id, ProductivityRecord.date >= week_ago)
        .group_by(ProductivityRecord.date)
        .order_by(ProductivityRecord.date)
    )
    weekly_history = [{"date": str(d), "completed": int(c or 0)} for d, c in weekly_res.all()]

    # Monthly total
    monthly_res = await db.execute(
        select(func.coalesce(func.sum(ProductivityRecord.completed_count), 0))
        .where(ProductivityRecord.employee_id == employee.id, ProductivityRecord.date >= month_ago)
    )
    monthly_total = int(monthly_res.scalar() or 0)

    return {
        "employee_code": employee.employee_code,
        "full_name": employee.full_name,
        "daily_target": daily_target,
        "completed_images": completed_today,
        "remaining_images": remaining,
        "completion_percentage": completion_pct,
        "working_hours": working_hours,
        "attendance_status": att.status if att else "Not Logged In",
        "login_time": att.login_time if att else None,
        "hourly_breakdown": hourly_breakdown,
        "weekly_history": weekly_history,
        "monthly_total_images": monthly_total,
    }


@router.get("/management-dashboard")
async def get_management_dashboard(
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    today = utc_now().date()

    emp_query = select(Employee).where(Employee.is_active == True)
    if current_user.role == "manager":
        mgr_res = await db.execute(select(Employee).where(Employee.user_id == current_user.id))
        mgr = mgr_res.scalar_one_or_none()
        if mgr:
            emp_query = emp_query.where(Employee.manager_id == mgr.id)

    emps = (await db.execute(emp_query)).scalars().all()
    total_employees = len(emps)
    emp_ids = [e.id for e in emps]

    if not emp_ids:
        return {
            "total_employees": 0,
            "present_today": 0,
            "currently_working": 0,
            "absent_today": 0,
            "logged_out_today": 0,
            "total_images_today": 0,
            "total_daily_target": 0,
            "target_achievement_percentage": 0.0,
            "monitoring_table": [],
            "project_productivity": [],
            "hourly_trend": [],
        }

    # Attendance today
    att_res = await db.execute(
        select(Attendance).where(Attendance.employee_id.in_(emp_ids), Attendance.date == today)
    )
    atts = {a.employee_id: a for a in att_res.scalars().all()}

    present_today = len(atts)
    currently_working = sum(1 for a in atts.values() if a.status in ("Working", "Late", "Present"))
    logged_out_today = sum(1 for a in atts.values() if a.status == "Logged Out")
    absent_today = max(0, total_employees - present_today)

    # Today's productivity per employee
    prod_res = await db.execute(
        select(ProductivityRecord.employee_id, func.coalesce(func.sum(ProductivityRecord.completed_count), 0))
        .where(ProductivityRecord.employee_id.in_(emp_ids), ProductivityRecord.date == today)
        .group_by(ProductivityRecord.employee_id)
    )
    prod_by_emp = {eid: int(cnt) for eid, cnt in prod_res.all()}

    total_images_today = sum(prod_by_emp.values())
    total_daily_target = sum(e.daily_target for e in emps)
    achievement_pct = round((total_images_today / total_daily_target) * 100, 1) if total_daily_target > 0 else 0.0

    # Active sessions for project name
    ws_res = await db.execute(
        select(WorkSession.employee_id, Project.name)
        .join(Project, WorkSession.project_id == Project.id)
        .where(WorkSession.employee_id.in_(emp_ids), WorkSession.status == "active")
    )
    active_proj_by_emp = {eid: pname for eid, pname in ws_res.all()}

    monitoring_table = []
    for e in emps:
        att = atts.get(e.id)
        completed = prod_by_emp.get(e.id, 0)
        status_label = att.status if att else "Absent"
        if completed >= e.daily_target and e.daily_target > 0:
            perf_status = "Achieved"
        elif status_label == "Absent":
            perf_status = "Absent"
        elif completed == 0:
            perf_status = status_label
        else:
            perf_status = status_label
        monitoring_table.append({
            "employee_id": e.id,
            "employee_code": e.employee_code,
            "employee_name": e.full_name,
            "project": active_proj_by_emp.get(e.id, "-"),
            "login_time": att.login_time if att else None,
            "images_completed": completed,
            "daily_target": e.daily_target,
            "status": perf_status,
        })

    # Project-wise productivity today
    proj_prod_res = await db.execute(
        select(Project.name, func.coalesce(func.sum(ProductivityRecord.completed_count), 0))
        .join(ProductivityRecord, Project.id == ProductivityRecord.project_id)
        .where(ProductivityRecord.employee_id.in_(emp_ids), ProductivityRecord.date == today)
        .group_by(Project.name)
    )
    project_productivity = [{"project": name, "completed": int(cnt)} for name, cnt in proj_prod_res.all()]

    # Hourly trend today
    hourly_res = await db.execute(
        select(ProductivityRecord.reporting_period, func.coalesce(func.sum(ProductivityRecord.completed_count), 0))
        .where(ProductivityRecord.employee_id.in_(emp_ids), ProductivityRecord.date == today)
        .group_by(ProductivityRecord.reporting_period)
        .order_by(ProductivityRecord.reporting_period)
    )
    hourly_trend = [{"period": period, "completed": int(cnt)} for period, cnt in hourly_res.all()]

    return {
        "total_employees": total_employees,
        "present_today": present_today,
        "currently_working": currently_working,
        "absent_today": absent_today,
        "logged_out_today": logged_out_today,
        "total_images_today": total_images_today,
        "total_daily_target": total_daily_target,
        "target_achievement_percentage": achievement_pct,
        "monitoring_table": monitoring_table,
        "project_productivity": project_productivity,
        "hourly_trend": hourly_trend,
    }
