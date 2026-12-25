import csv
import io
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import require_roles
from app.models import Attendance, Employee, ProductivityRecord, Project, User

router = APIRouter(prefix="/api/reports", tags=["Reports & Exports"])


async def _fetch_report_rows(
    db: AsyncSession,
    start_date: Optional[date],
    end_date: Optional[date],
    employee_id: Optional[int],
    department: Optional[str],
):
    query = select(Attendance, Employee).join(Employee, Attendance.employee_id == Employee.id)
    if start_date:
        query = query.where(Attendance.date >= start_date)
    if end_date:
        query = query.where(Attendance.date <= end_date)
    if employee_id:
        query = query.where(Attendance.employee_id == employee_id)
    if department:
        query = query.where(Employee.department == department)

    res = await db.execute(query.order_by(desc(Attendance.date)).limit(500))
    rows = res.all()

    report_data = []
    for att, emp in rows:
        prod_res = await db.execute(
            select(func.coalesce(func.sum(ProductivityRecord.completed_count), 0)).where(
                ProductivityRecord.employee_id == emp.id,
                ProductivityRecord.date == att.date,
            )
        )
        completed = int(prod_res.scalar() or 0)
        pct = round((completed / emp.daily_target) * 100, 1) if emp.daily_target > 0 else 0.0
        report_data.append({
            "date": str(att.date),
            "employee_code": emp.employee_code,
            "employee_name": emp.full_name,
            "department": emp.department or "-",
            "status": att.status,
            "login_time": att.login_time.strftime("%H:%M:%S") if att.login_time else "-",
            "logout_time": att.logout_time.strftime("%H:%M:%S") if att.logout_time else "-",
            "work_hours": round(att.total_work_seconds / 3600, 2),
            "completed_images": completed,
            "daily_target": emp.daily_target,
            "achievement_pct": pct,
        })
    return report_data


@router.get("/summary")
async def get_report_summary(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    employee_id: Optional[int] = None,
    department: Optional[str] = None,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    return await _fetch_report_rows(db, start_date, end_date, employee_id, department)


@router.get("/export/csv")
async def export_csv(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    employee_id: Optional[int] = None,
    department: Optional[str] = None,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    rows = await _fetch_report_rows(db, start_date, end_date, employee_id, department)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Date", "Employee ID", "Name", "Department", "Status",
        "Login Time", "Logout Time", "Work Hours", "Completed Images", "Daily Target", "Achievement %"
    ])
    for r in rows:
        writer.writerow([
            r["date"], r["employee_code"], r["employee_name"], r["department"], r["status"],
            r["login_time"], r["logout_time"], r["work_hours"], r["completed_images"],
            r["daily_target"], f"{r['achievement_pct']}%"
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=workforce_report.csv"},
    )


@router.get("/export/excel")
async def export_excel(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    employee_id: Optional[int] = None,
    department: Optional[str] = None,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    rows = await _fetch_report_rows(db, start_date, end_date, employee_id, department)
    wb = Workbook()
    ws = wb.active
    ws.title = "Workforce Report"
    ws.append([
        "Date", "Employee ID", "Name", "Department", "Status",
        "Login Time", "Logout Time", "Work Hours", "Completed Images", "Daily Target", "Achievement %"
    ])
    for r in rows:
        ws.append([
            r["date"], r["employee_code"], r["employee_name"], r["department"], r["status"],
            r["login_time"], r["logout_time"], r["work_hours"], r["completed_images"],
            r["daily_target"], r["achievement_pct"]
        ])
    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=workforce_report.xlsx"},
    )


@router.get("/export/pdf")
async def export_pdf(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    employee_id: Optional[int] = None,
    department: Optional[str] = None,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    rows = await _fetch_report_rows(db, start_date, end_date, employee_id, department)
    stream = io.BytesIO()
    c = canvas.Canvas(stream, pagesize=letter)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(40, 760, "Workforce Attendance & Productivity Report")
    c.setFont("Helvetica", 9)
    y = 730
    c.drawString(40, y, "Date | Emp ID | Name | Status | Hours | Images / Target | %")
    y -= 15
    for r in rows[:40]:
        line = f"{r['date']} | {r['employee_code']} | {r['employee_name'][:18]} | {r['status']} | {r['work_hours']}h | {r['completed_images']}/{r['daily_target']} | {r['achievement_pct']}%"
        c.drawString(40, y, line)
        y -= 14
        if y < 50:
            c.showPage()
            y = 750
    c.save()
    stream.seek(0)
    return StreamingResponse(
        stream,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=workforce_report.pdf"},
    )
