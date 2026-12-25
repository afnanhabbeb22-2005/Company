from datetime import date
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_client_ip, get_current_employee, get_current_user, require_roles
from app.models import Employee, EmployeeProjectAssignment, ProductivityRecord, Project, User
from app.services.audit import log_audit

router = APIRouter(prefix="/api/projects", tags=["Projects"])


class CreateProjectRequest(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    daily_target: int = 4000
    deadline: Optional[date] = None


class UpdateProjectRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    daily_target: Optional[int] = None
    deadline: Optional[date] = None
    status: Optional[str] = None


class AssignEmployeesRequest(BaseModel):
    employee_ids: List[int]


@router.get("")
async def list_projects(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "employee":
        emp_res = await db.execute(select(Employee).where(Employee.user_id == current_user.id))
        emp = emp_res.scalar_one_or_none()
        if not emp:
            return []
        res = await db.execute(
            select(Project)
            .join(EmployeeProjectAssignment, Project.id == EmployeeProjectAssignment.project_id)
            .where(
                EmployeeProjectAssignment.employee_id == emp.id,
                EmployeeProjectAssignment.is_active == True,
                Project.status == "active",
            )
            .order_by(Project.id)
        )
        projects = res.scalars().all()
    else:
        res = await db.execute(select(Project).order_by(Project.id))
        projects = res.scalars().all()

    output = []
    for p in projects:
        emp_count_res = await db.execute(
            select(func.count(EmployeeProjectAssignment.id)).where(
                EmployeeProjectAssignment.project_id == p.id,
                EmployeeProjectAssignment.is_active == True,
            )
        )
        prod_res = await db.execute(
            select(func.coalesce(func.sum(ProductivityRecord.completed_count), 0)).where(
                ProductivityRecord.project_id == p.id
            )
        )
        output.append({
            "id": p.id,
            "name": p.name,
            "code": p.code,
            "description": p.description,
            "daily_target": p.daily_target,
            "deadline": p.deadline,
            "status": p.status,
            "assigned_employees_count": emp_count_res.scalar() or 0,
            "total_completed_images": prod_res.scalar() or 0,
            "created_at": p.created_at,
        })
    return output


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: CreateProjectRequest,
    request: Request,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(
        select(Project).where((Project.name == payload.name) | (Project.code == payload.code))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Project name or code already exists.")

    proj = Project(
        name=payload.name.strip(),
        code=payload.code.strip().upper(),
        description=payload.description,
        daily_target=payload.daily_target,
        deadline=payload.deadline,
        status="active",
        created_by=current_user.id,
    )
    db.add(proj)
    await db.flush()

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="PROJECT_CREATED",
        entity_type="project",
        entity_id=proj.id,
        new_values={"name": proj.name, "code": proj.code},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"id": proj.id, "name": proj.name, "code": proj.code}


@router.put("/{project_id}")
async def update_project(
    project_id: int,
    payload: UpdateProjectRequest,
    request: Request,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Project).where(Project.id == project_id))
    proj = res.scalar_one_or_none()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")

    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(proj, field, value)

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="PROJECT_UPDATED",
        entity_type="project",
        entity_id=proj.id,
        new_values=data,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Project updated."}


@router.delete("/{project_id}")
async def archive_project(
    project_id: int,
    request: Request,
    current_user: User = Depends(require_roles("super_admin")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Project).where(Project.id == project_id))
    proj = res.scalar_one_or_none()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")
    proj.status = "archived"
    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="PROJECT_ARCHIVED",
        entity_type="project",
        entity_id=proj.id,
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Project archived."}


@router.post("/{project_id}/assign")
async def assign_employees_to_project(
    project_id: int,
    payload: AssignEmployeesRequest,
    request: Request,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(Project).where(Project.id == project_id))
    proj = res.scalar_one_or_none()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found.")

    for emp_id in payload.employee_ids:
        existing_res = await db.execute(
            select(EmployeeProjectAssignment).where(
                EmployeeProjectAssignment.employee_id == emp_id,
                EmployeeProjectAssignment.project_id == project_id,
            )
        )
        existing = existing_res.scalar_one_or_none()
        if existing:
            existing.is_active = True
            existing.assigned_by = current_user.id
        else:
            db.add(
                EmployeeProjectAssignment(
                    employee_id=emp_id,
                    project_id=project_id,
                    assigned_by=current_user.id,
                    is_active=True,
                )
            )

    await log_audit(
        db,
        actor_user_id=current_user.id,
        action="PROJECT_EMPLOYEES_ASSIGNED",
        entity_type="project",
        entity_id=project_id,
        new_values={"employee_ids": payload.employee_ids},
        ip_address=get_client_ip(request),
    )
    await db.commit()
    return {"message": "Employees assigned to project."}


@router.get("/{project_id}/employees")
async def get_project_employees(
    project_id: int,
    current_user: User = Depends(require_roles("super_admin", "manager")),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(
        select(Employee)
        .join(EmployeeProjectAssignment, Employee.id == EmployeeProjectAssignment.employee_id)
        .where(
            EmployeeProjectAssignment.project_id == project_id,
            EmployeeProjectAssignment.is_active == True,
        )
    )
    emps = res.scalars().all()
    return [{"id": e.id, "employee_code": e.employee_code, "full_name": e.full_name, "department": e.department} for e in emps]
