import asyncio
from decimal import Decimal

import stripe
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.donation import Donation, DonationStatus
from app.models.user import User


class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_checkout_session(
        self,
        donation_id: int,
        current_user: User,
    ):
        donation = await self.db.get(Donation, donation_id)

        if donation is None or donation.donor_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Donation not found",
            )

        if donation.status != DonationStatus.PENDING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This donation cannot be paid",
            )

        if donation.checkout_session_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A checkout session already exists for this donation",
            )

        # This first version intentionally supports USD only.
        if donation.currency.upper() != "USD":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only USD payments are supported currently",
            )

        amount_in_cents = int(
            donation.amount * Decimal("100")
        )

        if amount_in_cents <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid donation amount",
            )

        stripe.api_key = settings.STRIPE_SECRET_KEY

        try:
            checkout_session = await asyncio.to_thread(
                stripe.checkout.Session.create,
                mode="payment",
                payment_method_types=["card"],
                line_items=[
                    {
                        "price_data": {
                            "currency": "usd",
                            "product_data": {
                                "name": "DonateHub Donation",
                            },
                            "unit_amount": amount_in_cents,
                        },
                        "quantity": 1,
                    }
                ],
                client_reference_id=str(donation.id),
                metadata={
                    "donation_id": str(donation.id),
                },
                success_url=(
                    f"{settings.FRONTEND_SUCCESS_URL}"
                    "?session_id={CHECKOUT_SESSION_ID}"
                ),
                cancel_url=settings.FRONTEND_CANCEL_URL,
                idempotency_key=f"donation-{donation.id}",
            )

        except Exception as exc:
            # Do not expose Stripe's internal error details to clients.
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Unable to create payment session",
            ) from exc

        donation.checkout_session_id = checkout_session.id

        try:
            await self.db.commit()
        except Exception:
            await self.db.rollback()
            raise

        return {
            "checkout_url": checkout_session.url,
            "checkout_session_id": checkout_session.id,
        }