from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_client_ip, get_current_user, require_roles
from app.core.security import get_password_hash
from app.models import (
    Attendance,
    Employee,
    EmployeeProjectAssignment,
    ProductivityRecord,
    Project,
    User,
)
from app.services.audit import log_audit

router = APIRouter(prefix="/api/employees", tags=["Employees"])


class CreateEmployeeRequest(BaseModel):
    employee_code: str
    email: EmailStr
    full_name: str
    password: str
    role: str = "employee"  # employee or manager
    phone: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    date_of_joining: Optional[date] = None
    manager_id: Optional[int] = None
    daily_target: int = 4000


class UpdateEmployeeRequest(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    date_of_joining: Optional[date] = None
    manager_id: Optional[int] = None
    daily_target: Optional[int] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None


@router.get("")
async def list_employees(
    search: Optional[str] = None,
    department: Optional[str] = None,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Employee, User).join(User, Employee.user_id == User.id)
    if current_user.role == "manager":
        mgr_res = await db.execute(select(Employee).where(Employee.user_id == current_user.id))
        mgr = mgr_res.scalar_one_or_none()
        if mgr:
            query = query.where(Employee.manager_id == mgr.id)
    if department:
        query = query.where(Employee.department == department)
    if search:
        like_str = f"%{search}%"
        query = query.where(
            (Employee.full_name.ilike(like_str)) | (Employee.employee_code.ilike(like_str))
        )
    res = await db.execute(query.order_by(Employee.id))
    rows = res.all()
    return [
        {
            "id": emp.id,
            "user_id": user.id,
            "employee_code": emp.employee_code,
            "full_name": emp.full_name,
            "email": user.email,
            "role": user.role,
            "phone": emp.phone,
            "department": emp.department,
            "designation": emp.designation,
            "date_of_joining": emp.date_of_joining,
            "manager_id": emp.manager_id,
            "daily_target": emp.daily_target,
            "is_active": emp.is_active,
        }
        for emp, user in rows
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_employee(
    payload: CreateEmployeeRequest,
    request: Request,
    current_user: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
):
    if payload.role not in ("employee", "manager"):
        raise HTTPException(status_code=400, detail="Role must be 'employee' or 'manager'.")

    existing = await db.execute(
        select(User).where((User.employee_code == payload.employee_code) | (User.email == payload.email))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Employee ID or email already exists.")

    user = User(
        employee_code=payload.employee_code.strip(),
        email=payload.email.strip(),
        password_hash=get_password_hash(payload.password),
        role=payload.role,
        is_active=True,
    )
    db.add(user)
    await db.flush()

    emp = Employee(
        user_id=user.id,
        employee_code=payload.employee_code.strip(),
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        department=payload.department,
        designation=payload.designation,
        date_of_joining=payload.date_of_joining,
        manager_id=payload.manager_id,
        daily_target=payload.daily_target,
        is_active=True,
    )
    db.add(emp)
    await db.flush()

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="EMPLOYEE_CREATED",
        entity_type="employee",
        entity_id=emp.id,
        new_values={"employee_code": emp.employee_code, "full_name": emp.full_name, "role": user.role},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"id": emp.id, "employee_code": emp.employee_code, "full_name": emp.full_name}


@router.get("/{employee_id}")
async def get_employee_profile(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Employee, User).join(User, Employee.user_id == User.id).where(Employee.id == employee_id)
    )
    row = res.first()
    if not row:
        raise HTTPException(status_code=404, detail="Employee not found.")
    emp, user = row

    if current_user.role == "employee" and emp.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied.")

    # Assigned projects
    proj_res = await db.execute(
        select(Project)
        .join(EmployeeProjectAssignment, Project.id == EmployeeProjectAssignment.project_id)
        .where(EmployeeProjectAssignment.employee_id == emp.id, EmployeeProjectAssignment.is_active == True)
    )
    projects = [{"id": p.id, "name": p.name, "code": p.code} for p in proj_res.scalars().all()]

    # Totals
    att_res = await db.execute(
        select(func.coalesce(func.sum(Attendance.total_work_seconds), 0)).where(Attendance.employee_id == emp.id)
    )
    total_work_seconds = att_res.scalar() or 0

    prod_res = await db.execute(
        select(func.coalesce(func.sum(ProductivityRecord.completed_count), 0)).where(
            ProductivityRecord.employee_id == emp.id
        )
    )
    total_images = prod_res.scalar() or 0

    return {
        "id": emp.id,
        "user_id": user.id,
        "employee_code": emp.employee_code,
        "full_name": emp.full_name,
        "email": user.email,
        "role": user.role,
        "phone": emp.phone,
        "department": emp.department,
        "designation": emp.designation,
        "date_of_joining": emp.date_of_joining,
        "manager_id": emp.manager_id,
        "daily_target": emp.daily_target,
        "is_active": emp.is_active,
        "assigned_projects": projects,
        "total_working_hours": round(total_work_seconds / 3600, 2),
        "total_images_completed": total_images,
    }


@router.put("/{employee_id}")
async def update_employee(
    employee_id: int,
    payload: UpdateEmployeeRequest,
    request: Request,
    current_user: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Employee, User).join(User, Employee.user_id == User.id).where(Employee.id == employee_id)
    )
    row = res.first()
    if not row:
        raise HTTPException(status_code=404, detail="Employee not found.")
    emp, user = row

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if field == "email":
            user.email = value
        elif field == "role" and value in ("employee", "manager"):
            user.role = value
        elif field == "is_active":
            user.is_active = value
            emp.is_active = value
        elif hasattr(emp, field):
            setattr(emp, field, value)

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="EMPLOYEE_UPDATED",
        entity_type="employee",
        entity_id=emp.id,
        new_values=data,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Employee updated successfully."}
