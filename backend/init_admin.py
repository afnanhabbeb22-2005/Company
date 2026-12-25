import asyncio
import os
import sys
from dotenv import load_dotenv
from sqlalchemy import select

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import AsyncSessionLocal, Base, engine
from app.core.security import get_password_hash
from app.models import Administrator, CompanySettings, User

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))


async def init_first_admin():
    admin_id = os.getenv("INITIAL_ADMIN_ID", "ADMIN001")
    admin_email = os.getenv("INITIAL_ADMIN_EMAIL", "admin@company.com")
    admin_name = os.getenv("INITIAL_ADMIN_NAME", "System Administrator")
    admin_password = os.getenv("INITIAL_ADMIN_PASSWORD", "ChangeMe123!")

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Ensure default company settings exist
        s_res = await db.execute(select(CompanySettings).limit(1))
        if not s_res.scalar_one_or_none():
            db.add(CompanySettings())

        # Check if any super_admin already exists
        existing = await db.execute(select(User).where(User.role == "super_admin"))
        if existing.scalar_one_or_none():
            print("A Super Admin account already exists. Skipping creation.")
            await db.commit()
            return

        user = User(
            employee_code=admin_id,
            email=admin_email,
            password_hash=get_password_hash(admin_password),
            role="super_admin",
            is_active=True,
        )
        db.add(user)
        await db.flush()

        adm = Administrator(
            user_id=user.id,
            full_name=admin_name,
            department="Administration",
            permissions_note="Initial Super Administrator",
        )
        db.add(adm)
        await db.commit()
        print(f"Initial Super Admin created: {admin_id} ({admin_email})")


if __name__ == "__main__":
    asyncio.run(init_first_admin())
