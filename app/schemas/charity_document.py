from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.charity_document import DocumentStatus


class DocumentResponse(BaseModel):
    id: int
    charity_id: int
    uploaded_by: int
    document_type: str
    original_filename: str
    content_type: str
    file_size: int
    status: DocumentStatus
    rejection_reason: str | None
    reviewed_by: int | None
    reviewed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DocumentReview(BaseModel):
    status: DocumentStatus
    rejection_reason: str | None = Field(
        default=None, max_length=2000
    )