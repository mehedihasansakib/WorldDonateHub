import hashlib
import uuid
from pathlib import Path

import aiofiles

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.charity import CharityStatus
from app.models.charity_document import (
    CharityDocument,
    DocumentStatus,
)
from app.models.user import User
from app.repositories.charity import CharityRepository

from datetime import datetime, timezone

from app.models.user import UserRole
from app.schemas.charity_document import DocumentReview


ALLOWED_DOCUMENTS = {
    "registration_certificate",
    "identity_document",
    "authorization_document",
}

ALLOWED_CONTENT_TYPES = {
    "application/pdf": (".pdf", b"%PDF-"),
    "image/jpeg": (".jpg", b"\xff\xd8\xff"),
    "image/png": (".png", b"\x89PNG\r\n\x1a\n"),
}


class CharityDocumentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.charity_repository = CharityRepository(db)

    async def upload_document(
        self,
        document_type: str,
        file: UploadFile,
        current_user: User,
    ) -> CharityDocument:

        if document_type not in ALLOWED_DOCUMENTS:
            raise HTTPException(
                status_code=400,
                detail="Unsupported document type",
            )

        charity = await self.charity_repository.get_by_owner(
            current_user.id
        )

        if charity is None:
            raise HTTPException(
                status_code=404,
                detail="Charity application not found",
            )

        if charity.status != CharityStatus.PENDING:
            raise HTTPException(
                status_code=400,
                detail="Documents can only be uploaded while the charity application is pending",
            )

        content_type = file.content_type

        if content_type not in ALLOWED_CONTENT_TYPES:
            raise HTTPException(
                status_code=400,
                detail="Only PDF, JPEG and PNG files are allowed",
            )

        extension, signature = ALLOWED_CONTENT_TYPES[content_type]

        storage_key = f"{uuid.uuid4().hex}{extension}"
        upload_dir = Path(settings.UPLOAD_DIR).resolve()
        upload_dir.mkdir(parents=True, exist_ok=True)

        destination = upload_dir / storage_key

        size = 0
        digest = hashlib.sha256()
        header = bytearray()

        try:
            async with aiofiles.open(destination, "wb") as output:
                while chunk := await file.read(64 * 1024):
                    size += len(chunk)

                    if size > settings.MAX_UPLOAD_SIZE:
                        raise HTTPException(
                            status_code=413,
                            detail="File exceeds the 5 MB limit",
                        )

                    if len(header) < len(signature):
                        header.extend(
                            chunk[:len(signature) - len(header)]
                        )

                    digest.update(chunk)
                    await output.write(chunk)

            if not bytes(header).startswith(signature):
                raise HTTPException(
                    status_code=400,
                    detail="File content does not match its declared type",
                )

            document = CharityDocument(
                charity_id=charity.id,
                uploaded_by=current_user.id,
                document_type=document_type,
                original_filename=Path(
                    file.filename or "document"
                ).name[:255],
                storage_key=storage_key,
                content_type=content_type,
                file_size=size,
                sha256_hash=digest.hexdigest(),
                status=DocumentStatus.PENDING,
            )

            self.db.add(document)
            await self.db.commit()
            await self.db.refresh(document)

            return document

        except Exception:
            await self.db.rollback()

            if destination.exists():
                destination.unlink()

            raise

        finally:
            await file.close()

    async def get_my_documents(
        self,
        current_user: User,
    ) -> list[CharityDocument]:

        charity = await self.charity_repository.get_by_owner(
            current_user.id
        )

        if charity is None:
            raise HTTPException(
                status_code=404,
                detail="Charity application not found",
            )

        from sqlalchemy import select

        result = await self.db.execute(
            select(CharityDocument)
            .where(CharityDocument.charity_id == charity.id)
            .order_by(CharityDocument.created_at.desc())
        )

        return list(result.scalars().all())
    
async def list_all_documents(self) -> list[CharityDocument]:
    from sqlalchemy import select

    result = await self.db.execute(
        select(CharityDocument).order_by(
            CharityDocument.created_at.desc()
        )
    )

    return list(result.scalars().all())


async def review_document(
    self,
    document_id: int,
    data: DocumentReview,
    admin: User,
) -> CharityDocument:

    if data.status not in {
        DocumentStatus.APPROVED,
        DocumentStatus.REJECTED,
    }:
        raise HTTPException(
            status_code=400,
            detail="Document can only be approved or rejected",
        )

    if (
        data.status == DocumentStatus.REJECTED
        and not (data.rejection_reason and data.rejection_reason.strip())
    ):
        raise HTTPException(
            status_code=400,
            detail="A rejection reason is required",
        )

    document = await self.db.get(
        CharityDocument, document_id
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found",
        )

    if document.status != DocumentStatus.PENDING:
        raise HTTPException(
            status_code=409,
            detail="This document has already been reviewed",
        )

    document.status = data.status
    document.rejection_reason = (
        data.rejection_reason.strip()
        if data.status == DocumentStatus.REJECTED
        and data.rejection_reason
        else None
    )
    document.reviewed_by = admin.id
    document.reviewed_at = datetime.now(timezone.utc)

    try:
        await self.db.commit()
        await self.db.refresh(document)
        return document
    except Exception:
        await self.db.rollback()
        raise