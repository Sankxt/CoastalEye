from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.prediction import PredictionRecord
from app.models.risk_assessment import RiskZone
from app.models.role import HazardType
from app.utils.time import utc_now

class PredictionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_prediction(self, record: PredictionRecord) -> PredictionRecord:
        self.session.add(record)
        await self.session.commit()
        await self.session.refresh(record)
        return record

    async def save_predictions(
        self,
        records: List[PredictionRecord],
    ) -> List[PredictionRecord]:
        self.session.add_all(records)
        await self.session.commit()
        return records

    async def get_latest_predictions(
        self, 
        hazard_type: Optional[HazardType] = None, 
        limit: int = 50
    ) -> List[PredictionRecord]:
        statement = select(PredictionRecord).order_by(desc(PredictionRecord.timestamp))
        if hazard_type:
            statement = statement.where(PredictionRecord.hazard_type == hazard_type)
        statement = statement.limit(limit)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_all_risk_zones(self) -> List[RiskZone]:
        statement = select(RiskZone)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def upsert_risk_zone(self, zone: RiskZone) -> RiskZone:
        zone.updated_at = utc_now()
        self.session.add(zone)
        await self.session.commit()
        await self.session.refresh(zone)
        return zone
