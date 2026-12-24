from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.charity import Charity


class CharityRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_owner(self, user_id: int) -> Charity | None:
        result = await self.db.execute(
            select(Charity).where(
                Charity.owner_user_id == user_id
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id(self, charity_id: int) -> Charity | None:
        return await self.db.get(Charity, charity_id)

    async def get_by_registration_number(
        self, registration_number: str
    ) -> Charity | None:
        result = await self.db.execute(
            select(Charity).where(
                Charity.registration_number == registration_number
            )
        )
        return result.scalar_one_or_none()

    async def create(self, charity: Charity) -> Charity:
        self.db.add(charity)
        await self.db.flush()
        return charity

    async def get_all(self) -> list[Charity]:
        result = await self.db.execute(
            select(Charity).order_by(Charity.created_at.desc())
        )
        return list(result.scalars().all())
    
    async def update(self, charity: Charity) -> Charity:
        await self.db.flush()
        return charity