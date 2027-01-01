"""Mounts every v1 router under a single API router."""

from fastapi import APIRouter

from app.api.v1 import (
    admin_abuse_reports,
    admin_astrologers,
    admin_course,
    admin_live,
    admin_purohits,
    admin_push,
    admin_reports,
    admin_settings,
    admin_shop,
    admin_wallets,
    ai_astrologer,
    appointments,
    astrologers,
    astrology,
    auth,
    calls,
    chats,
    cms,
    course,
    earnings,
    face_reading,
    health,
    mcp,
    milan,
    numerology,
    palm_reading,
    passkeys,
    purohits,
    push,
    reports,
    reviews,
    shop,
    support,
    tarot,
    users,
    vastu,
    wallet,
    whiteboard,
    ws,
)

api_router = APIRouter()

api_router.include_router(ai_astrologer.router)

api_router.include_router(ws.router)
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(astrologers.router)
api_router.include_router(appointments.router)
api_router.include_router(astrology.router)
api_router.include_router(admin_astrologers.router)
api_router.include_router(admin_abuse_reports.router)
api_router.include_router(wallet.router)
api_router.include_router(admin_live.router)
api_router.include_router(admin_push.router)
api_router.include_router(push.router)
api_router.include_router(admin_wallets.router)
api_router.include_router(admin_settings.router)
api_router.include_router(calls.router)
api_router.include_router(calls.maintenance_router)
api_router.include_router(calls.webhook_router)
# The guest routes go first: their literal paths would otherwise be captured
# by /milan/{room_id}/... and a guest's check-in would be asked for a bearer
# token they do not have.
api_router.include_router(milan.guest_router)
api_router.include_router(milan.router)
api_router.include_router(milan.maintenance_router)
api_router.include_router(chats.router)
api_router.include_router(chats.maintenance_router)
api_router.include_router(astrologers.maintenance_router)
api_router.include_router(face_reading.router)
api_router.include_router(face_reading.admin_router)
api_router.include_router(palm_reading.router)
api_router.include_router(palm_reading.admin_router)
api_router.include_router(reviews.router)
api_router.include_router(reviews.admin_router)
api_router.include_router(earnings.router)
api_router.include_router(earnings.unified_router)
api_router.include_router(earnings.admin_router)
api_router.include_router(wallet.webhook_router)
api_router.include_router(numerology.router)
api_router.include_router(vastu.router)
api_router.include_router(cms.router)
api_router.include_router(passkeys.router)
api_router.include_router(tarot.router)
api_router.include_router(support.router)
api_router.include_router(support.admin_router)
api_router.include_router(whiteboard.router)
api_router.include_router(admin_shop.router)
api_router.include_router(shop.router)
api_router.include_router(admin_course.router)
api_router.include_router(course.router)
api_router.include_router(admin_purohits.router)
api_router.include_router(purohits.router)
api_router.include_router(reports.router)
api_router.include_router(admin_reports.router)
api_router.include_router(mcp.router)
