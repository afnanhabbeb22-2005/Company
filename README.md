# COMPANY WORKFORCE MANAGEMENT SYSTEM

A full-stack Employee Attendance, Project Management, and Productivity Tracking System built with **FastAPI**, **SQLAlchemy**, **React**, **Tailwind CSS**, and **Recharts**.

## Features
- **Role-Based Access Control**: Super Admin, Manager, and Employee roles with JWT authentication.
- **Server-Timestamped Attendance**: Start/End shift, break tracking, late arrival detection, duplicate active session prevention, and audited manager corrections.
- **Project Management**: Create/archive projects, assign employees, and restrict employee views to assigned projects.
- **Hourly & Daily Productivity Tracking**: Configurable daily targets (default 4,000 images), hourly submissions with duplicate prevention, OCR API ingestion endpoint, and real-time progress charts.
- **Reports & Exports**: Export attendance and productivity reports to CSV, Excel (`.xlsx`), and PDF.
- **Strict Real Data Policy**: Zero dummy data; starts empty except for the initialized Super Admin account.

## Quick Start

### 1. Backend Setup
```bash
cp .env.example .env
# Edit .env with your database URL, SECRET_KEY, and initial admin credentials

backend\.venv\Scripts\python.exe backend\init_admin.py
cd backend
..\backend\.venv\Scripts\uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** and sign in with your initialized Super Admin credentials (`ADMIN001` / `ChangeMe123!` by default in `.env.example`).
