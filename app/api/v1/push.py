"""The App tells us which phone to notify, in which language and time zone."""

from fastapi import APIRouter

from app.api.dependencies import SignedInOrAnonymous
from app.schemas.common import MessageResponse
from app.schemas.push import PushDeviceInput
from app.services.push import devices

router = APIRouter(prefix="/push", tags=["phone notifications"])


@router.post("/devices", response_model=MessageResponse, summary="Register this phone")
async def register_phone(payload: PushDeviceInput, user: SignedInOrAnonymous) -> MessageResponse:
    """Signed in, the phone becomes that person's; otherwise it is nobody's."""
    await devices.register(
        payload.token,
        user_id=user.id if user else None,
        platform=payload.platform,
        language=payload.language,
        timezone=payload.timezone,
    )
    return MessageResponse(message="Phone registered.")
