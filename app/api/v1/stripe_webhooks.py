from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.stripe_webhook import (
    process_stripe_event,
    verify_stripe_event,
)


router = APIRouter(
    prefix="/webhooks",
    tags=["Payment Webhooks"],
)


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(
        default=None,
        alias="Stripe-Signature",
    ),
    db: AsyncSession = Depends(get_db),
):
    payload = await request.body()

    event = await verify_stripe_event(
        payload=payload,
        signature=stripe_signature,
    )

    result = await process_stripe_event(
        db=db,
        event=event,
    )

    return {"received": True, **result}