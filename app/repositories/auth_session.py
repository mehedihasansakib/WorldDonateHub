from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth_session import AuthSession


class AuthSessionRepository:

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        session: AuthSession,
    ) -> AuthSession:

        self.db.add(session)
        await self.db.flush()

        return session

    async def get_by_token_hash(
        self,
        token_hash: str,
    ) -> AuthSession | None:

        result = await self.db.execute(
            select(AuthSession)
            .where(
                AuthSession.refresh_token_hash == token_hash
            )
            .with_for_update()
        )

        return result.scalar_one_or_none()

    async def revoke(
        self,
        session: AuthSession,
    ) -> None:

        session.revoked_at = datetime.now(timezone.utc)

        await self.db.flush()

    async def revoke_all_for_user(
        self,
        user_id: int,
    ) -> None:

        await self.db.execute(
            update(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
            )
            .values(
                revoked_at=datetime.now(timezone.utc)
            )
        )