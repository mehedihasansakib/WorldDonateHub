from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.schemas.user import UserCreate
from app.repositories.user import UserRepository
from app.core.security import hash_password

from app.core.security import verify_password, create_access_token
from app.schemas.user import UserLogin

class UserService:

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = UserRepository(db)

    async def register(
        self,
        data: UserCreate
    ) -> User:

        email = str(data.email).lower()

        existing_user = await self.repository.get_by_email(
            email
        )

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered"
            )

        user = User(
            full_name=data.full_name,
            email=email,
            hashed_password=hash_password(data.password),
            role=UserRole.DONOR
        )

        try:
            return await self.repository.create(user)

        except IntegrityError as exc:
            await self.db.rollback()

            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Unable to register this email"
            ) from exc
            
    
    async def login(
        self,
        data: UserLogin
    ) -> str:

        user = await self.repository.get_by_email(
            str(data.email).lower()
        )

        if not user or not verify_password(
            data.password,
            user.hashed_password
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is inactive"
            )

        return create_access_token(user.id)