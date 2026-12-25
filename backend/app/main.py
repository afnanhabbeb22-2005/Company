from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import Base, engine
from app.routers import admin, attendance, auth, employees, productivity, projects, reports

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables if they do not exist (schema only, zero dummy data)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Workforce & Productivity Management System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(employees.router)
app.include_router(projects.router)
app.include_router(attendance.router)
app.include_router(productivity.router)
app.include_router(reports.router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}
