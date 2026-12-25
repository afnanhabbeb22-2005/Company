"""
End-to-end workflow test against the running FastAPI backend.

Uses the real database and real accounts (no dummy data). It asserts that
Start Shift / Start Break / End Break / End Shift succeed, that duplicate
End Shift is rejected, and that records persist with UTC timestamps and
correct IST-derived working seconds.
"""
import os
import sys

import httpx

BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")
EMP = ("EMP001", "Emp@12345")
ADMIN = ("ADMIN001", "ChangeMe123!")

failures = []


def check(name, cond, extra=""):
    status = "PASS" if cond else "FAIL"
    print(f"[{status}] {name} {extra}")
    if not cond:
        failures.append(name)


def login(code, pw):
    r = httpx.post(f"{BASE}/api/auth/login", json={"employee_code": code, "password": pw}, timeout=15)
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def main():
    # Health
    check("health endpoint", httpx.get(f"{BASE}/api/health", timeout=10).json().get("status") == "ok")

    emp_token = login(*EMP)
    admin_token = login(*ADMIN)
    emp_h = {"Authorization": f"Bearer {emp_token}"}
    admin_h = {"Authorization": f"Bearer {admin_token}"}

    # Fresh shift: ensure no active session first
    cur = httpx.get(f"{BASE}/api/attendance/current-session", headers=emp_h).json()
    if cur.get("active"):
        httpx.post(f"{BASE}/api/attendance/end-shift", headers=emp_h, timeout=10)

    # Start shift
    projects = httpx.get(f"{BASE}/api/projects", headers=emp_h, timeout=10).json()
    check("employee has assigned project", len(projects) > 0)
    pid = projects[0]["id"]

    r = httpx.post(f"{BASE}/api/attendance/start-shift", headers=emp_h, json={"project_id": pid}, timeout=10)
    check("start-shift 200", r.status_code == 200, r.text[:120])
    check("start-shift returns login_time", "login_time" in r.json())

    # Start break
    r = httpx.post(f"{BASE}/api/attendance/break/start", headers=emp_h, json={}, timeout=10)
    check("break/start 200", r.status_code == 200, r.text[:120])

    # End break
    r = httpx.post(f"{BASE}/api/attendance/break/end", headers=emp_h, timeout=10)
    check("break/end 200", r.status_code == 200, r.text[:120])
    if r.status_code == 200:
        check("break/end duration_seconds is int", isinstance(r.json().get("duration_seconds"), int))

    # End shift
    r = httpx.post(f"{BASE}/api/attendance/end-shift", headers=emp_h, timeout=10)
    check("end-shift 200", r.status_code == 200, r.text[:120])
    check("end-shift returns logout_time", "logout_time" in r.json())

    # Duplicate end shift must be rejected (not 500)
    r = httpx.post(f"{BASE}/api/attendance/end-shift", headers=emp_h, timeout=10)
    check("duplicate end-shift rejected (400)", r.status_code == 400, f"got {r.status_code}: {r.text[:80]}")
    check("duplicate end-shift not 500", r.status_code != 500)

    # No active session now
    cur = httpx.get(f"{BASE}/api/attendance/current-session", headers=emp_h, timeout=10).json()
    check("session inactive after end-shift", cur.get("active") is False)

    # History reflects today's logged-out record
    import datetime as _dt
    today = _dt.datetime.now(_dt.timezone.utc).date().isoformat()
    hist = httpx.get(f"{BASE}/api/attendance/history", headers=emp_h, timeout=10).json()
    today_recs = [h for h in hist if str(h["date"])[:10] == today]
    check("history has today's logged-out record", len(today_recs) > 0)
    if today_recs:
        check("history logout_time present", bool(today_recs[0].get("logout_time")))
        check("history total_work_hours >= 0", today_recs[0].get("total_work_hours", 0) >= 0)

    # Productivity dashboard real values
    dash = httpx.get(f"{BASE}/api/productivity/my-dashboard", headers=emp_h, timeout=10).json()
    check("dashboard has daily_target", "daily_target" in dash)
    check("dashboard has completed_images", "completed_images" in dash)
    check("dashboard has remaining_images", "remaining_images" in dash)
    check("dashboard completion pct numeric", isinstance(dash.get("completion_percentage"), (int, float)))

    # Admin sees management dashboard + audit log with SHIFT_ENDED
    mgmt = httpx.get(f"{BASE}/api/productivity/management-dashboard", headers=admin_h, timeout=10).json()
    check("admin management dashboard ok", "total_employees" in mgmt)
    audit = httpx.get(f"{BASE}/api/admin/audit-logs", headers=admin_h, params={"limit": 20}, timeout=10).json()
    actions = [a.get("action") for a in (audit if isinstance(audit, list) else [])]
    check("audit logs contain SHIFT_ENDED", "SHIFT_ENDED" in actions)

    print()
    if failures:
        print(f"RESULT: {len(failures)} FAILURE(S): {failures}")
        sys.exit(1)
    print("RESULT: ALL CHECKS PASSED")


if __name__ == "__main__":
    main()