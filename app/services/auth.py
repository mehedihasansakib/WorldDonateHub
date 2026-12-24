from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
    get_refresh_token_expiry,
    verify_password,
)

from app.models.auth_session import AuthSession
from app.repositories.user import UserRepository
from app.repositories.auth_session import AuthSessionRepository
from app.schemas.user import UserLogin
from app.models.user import User

class AuthService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repository = UserRepository(db)
        self.session_repository = AuthSessionRepository(db)

    def generate_token_pair(self, user_id: int) -> dict:

        refresh_token = create_refresh_token()

        return {
            "access_token": create_access_token(user_id),
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }

    async def login(self, data: UserLogin) -> dict:

        user = await self.user_repository.get_by_email(
            str(data.email).lower()
        )

        if not user or not verify_password(
            data.password,
            user.hashed_password,
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive",
            )

        tokens = self.generate_token_pair(user.id)

        session = AuthSession(
            user_id=user.id,
            refresh_token_hash=hash_refresh_token(
                tokens["refresh_token"]
            ),
            expires_at=get_refresh_token_expiry(),
        )

        try:
            await self.session_repository.create(session)
            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise

        return tokens

    async def refresh(self, refresh_token: str) -> dict:

        token_hash = hash_refresh_token(refresh_token)

        try:
            session = await self.session_repository.get_by_token_hash(
                token_hash
            )

            if session is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid refresh token",
                )

            if session.revoked_at is not None:
                # Possible reuse of an already rotated token.
                await self.session_repository.revoke_all_for_user(
                    session.user_id
                )

                await self.db.commit()

                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Refresh token reuse detected. Please log in again.",
                )

            now = datetime.now(timezone.utc)

            if session.expires_at <= now:
                await self.session_repository.revoke(session)
                await self.db.commit()

                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Refresh token has expired",
                )
                
            user = await self.db.get(User, session.user_id)

            if user is None or not user.is_active:
                await self.session_repository.revoke(session)
                await self.db.commit()

                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Account is unavailable",
                )

            tokens = self.generate_token_pair(user.id)

            await self.session_repository.revoke(session)

            new_session = AuthSession(
                user_id=user.id,
                refresh_token_hash=hash_refresh_token(
                    tokens["refresh_token"]
                ),
                expires_at=get_refresh_token_expiry(),
            )

            await self.session_repository.create(new_session)

            await self.db.commit()

            return tokens

        except HTTPException:
            raise

        except Exception:
            await self.db.rollback()
            raise

    async def logout(self, refresh_token: str) -> None:

        token_hash = hash_refresh_token(refresh_token)

        try:
            session = await self.session_repository.get_by_token_hash(
                token_hash
            )

            if session is not None and session.revoked_at is None:
                await self.session_repository.revoke(session)

            await self.db.commit()

        except Exception:
            await self.db.rollback()
            raise