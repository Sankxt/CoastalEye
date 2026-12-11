from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.audit_log import AuditLog

class AuditRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def log_action(self, log_entry: AuditLog) -> AuditLog:
        self.session.add(log_entry)
        await self.session.commit()
        await self.session.refresh(log_entry)
        return log_entry

    async def get_logs(
        self,
        limit: int = 100,
        skip: int = 0,
    ) -> List[AuditLog]:
        statement = (
            select(AuditLog)
            .order_by(desc(AuditLog.created_at), desc(AuditLog.id))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_entity_logs(
        self,
        target_entity: str,
        entity_id: str,
    ) -> List[AuditLog]:
        statement = (
            select(AuditLog)
            .where(AuditLog.target_entity == target_entity)
            .where(AuditLog.entity_id == entity_id)
            .order_by(desc(AuditLog.created_at))
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())
