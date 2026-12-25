from decimal import Decimal

import stripe
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.campaign import Campaign
from app.models.donation import Donation, DonationStatus
from app.models.payment_event import PaymentEvent
from sqlalchemy.exc import IntegrityError


async def process_stripe_event(
    db: AsyncSession,
    event,
):
    event_id = event["id"]
    event_type = event["type"]
    session_data = event["data"]["object"]

    try:
        # Keep event recording and payment updates in one transaction.
        async with db.begin():
            existing_event = await db.scalar(
                select(PaymentEvent).where(
                    PaymentEvent.stripe_event_id == event_id
                )
            )

            if existing_event:
                return {"message": "Event already processed"}

            db.add(
                PaymentEvent(
                    stripe_event_id=event_id,
                    event_type=event_type,
                )
            )

            if event_type not in {
                "checkout.session.completed",
                "checkout.session.async_payment_succeeded",
                "checkout.session.expired",
            }:
                return {"message": "Event recorded"}

            metadata = session_data.get("metadata") or {}
            donation_id = metadata.get("donation_id")

            if not donation_id:
                return {"message": "No donation associated with event"}

            donation = await db.scalar(
                select(Donation)
                .where(Donation.id == int(donation_id))
                .with_for_update()
            )

            if donation is None:
                return {"message": "Donation not found"}

            # Confirm this event belongs to the stored Checkout Session.
            if donation.checkout_session_id != session_data.get("id"):
                return {"message": "Checkout session mismatch"}

            if event_type == "checkout.session.expired":
                if donation.status == DonationStatus.PENDING:
                    donation.status = DonationStatus.FAILED

                return {"message": "Checkout session expired"}

            # Do not treat an unpaid completed session as successful.
            if session_data.get("payment_status") != "paid":
                return {"message": "Payment is not completed"}

            expected_amount = int(
                donation.amount * Decimal("100")
            )

            if (
                session_data.get("amount_total") != expected_amount
                or session_data.get("currency", "").lower()
                != donation.currency.lower()
            ):
                raise HTTPException(
                    status_code=400,
                    detail="Payment amount or currency mismatch",
                )

            # Only process the first successful transition.
            if donation.status == DonationStatus.SUCCEEDED:
                return {"message": "Donation already successful"}

            if donation.status != DonationStatus.PENDING:
                return {"message": "Donation is not pending"}

            campaign = await db.scalar(
                select(Campaign)
                .where(Campaign.id == donation.campaign_id)
                .with_for_update()
            )

            if campaign is None:
                raise HTTPException(
                    status_code=404,
                    detail="Campaign not found",
                )

            donation.status = DonationStatus.SUCCEEDED
            donation.payment_provider = "stripe"
            donation.payment_intent_id = session_data.get(
                "payment_intent"
            )

            campaign.raised_amount = (
                campaign.raised_amount + donation.amount
            )

        return {"message": "Payment event processed"}

    except IntegrityError:
        await db.rollback()
        return {"message": "Event already processed"}

    except Exception:
        await db.rollback()
        raise

async def verify_stripe_event(
    payload: bytes,
    signature: str | None,
):
    if not settings.STRIPE_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=500,
            detail="Stripe webhook is not configured",
        )

    try:
        return stripe.Webhook.construct_event(
            payload=payload,
            sig_header=signature,
            secret=settings.STRIPE_WEBHOOK_SECRET,
        )
    except (ValueError, stripe.SignatureVerificationError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid Stripe webhook signature",
        ) from exc