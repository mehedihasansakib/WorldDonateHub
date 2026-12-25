from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.admin import router as admin_router
from app.api.v1.charities import router as charity_router
from app.api.v1.admin_charities import router as admin_charities_router
from app.api.v1.charity_documents import router as charity_documents_router
from app.api.v1.campaigns import router as campaigns_router
from app.api.v1.admin_campaigns import router as admin_campaigns_router
from app.api.v1.donations import router as donations_router
from app.api.v1.payments import router as payments_router
from app.api.v1.stripe_webhooks import router as stripe_webhooks_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(admin_router)
api_router.include_router(charity_router)
api_router.include_router(admin_charities_router)
api_router.include_router(charity_documents_router)
api_router.include_router(campaigns_router)
api_router.include_router(admin_campaigns_router)
api_router.include_router(donations_router)
api_router.include_router(payments_router)
api_router.include_router(stripe_webhooks_router)


@api_router.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "application": "DonateHub"
    }