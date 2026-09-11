import asyncio
import os
import sys

# Ensure backend root is on Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlmodel import select
from app.core.database import async_session_maker, init_db
from app.core.security import get_password_hash
from app.models.user import User
from app.models.role import UserRole

async def create_super_admin(email: str, password: str, full_name: str):
    await init_db()
    async with async_session_maker() as session:
        statement = select(User).where(User.email == email.lower())
        result = await session.execute(statement)
        existing = result.scalar_one_or_none()
        if existing:
            print(f"❌ User with email {email} already exists.")
            return

        admin_user = User(
            email=email.lower(),
            hashed_password=get_password_hash(password),
            full_name=full_name,
            role=UserRole.SUPER_ADMIN,
            trust_score=100.0
        )
        session.add(admin_user)
        await session.commit()
        print(f"✅ Super Admin user {email} created successfully.")

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python create_admin.py <email> <password> <full_name>")
        sys.exit(1)
    asyncio.run(create_super_admin(sys.argv[1], sys.argv[2], sys.argv[3]))
