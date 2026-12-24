from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    UploadFile,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.charity_document import DocumentResponse, DocumentReview
from app.services.charity_document import CharityDocumentService


router = APIRouter(
    prefix="/charity-documents",
    tags=["Charity Documents"],
)


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=201,
)
async def upload_charity_document(
    document_type: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = CharityDocumentService(db)

    return await service.upload_document(
        document_type,
        file,
        current_user,
    )


@router.get(
    "/my-documents",
    response_model=list[DocumentResponse],
)
async def get_my_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = CharityDocumentService(db)
    return await service.get_my_documents(current_user)


@router.get(
    "/admin/all",
    response_model=list[DocumentResponse],
)
async def list_all_documents(
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    service = CharityDocumentService(db)
    return await service.list_all_documents()


@router.patch(
    "/admin/{document_id}/review",
    response_model=DocumentResponse,
)
async def review_document(
    document_id: int,
    data: DocumentReview,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    service = CharityDocumentService(db)

    return await service.review_document(
        document_id,
        data,
        admin,
    )