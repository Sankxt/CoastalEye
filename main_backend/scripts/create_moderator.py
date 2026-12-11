import asyncio
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlmodel import select
from app.core.database import async_session_maker, init_db
from app.core.security import get_password_hash
from app.models.user import User
from app.models.role import UserRole


async def create_moderator(email: str, password: str, full_name: str) -> None:
    await init_db()
    async with async_session_maker() as session:
        statement = select(User).where(User.email == email.strip().lower())
        result = await session.execute(statement)
        existing = result.scalar_one_or_none()

        if existing:
            if existing.role != UserRole.MODERATOR:
                existing.role = UserRole.MODERATOR
            existing.is_active = True
            existing.hashed_password = get_password_hash(password)
            existing.full_name = full_name.strip()
            existing.updated_at = datetime.now()
            session.add(existing)
            await session.commit()
            print(f"Moderator account {email.strip().lower()} was updated.")
            return

        now = datetime.now()
        moderator = User(
            email=email.strip().lower(),
            hashed_password=get_password_hash(password),
            full_name=full_name.strip(),
            role=UserRole.MODERATOR,
            is_active=True,
            trust_score=90.0,
            created_at=now,
            updated_at=now,
        )
        session.add(moderator)
        await session.commit()
        print(f"Moderator account {email.strip().lower()} created.")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python scripts/create_moderator.py <email> <password> <full_name>")
        sys.exit(1)
    asyncio.run(create_moderator(sys.argv[1], sys.argv[2], sys.argv[3]))
