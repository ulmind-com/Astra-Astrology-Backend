"""Who is on the website and the App right now."""

from fastapi import APIRouter

from app.api.dependencies import AdminUser
from app.schemas.common import ApiResponse
from app.schemas.live_usage import LiveUsersOut
from app.services import live_usage

router = APIRouter(prefix="/admin/live-users", tags=["admin: live users"])


@router.get("", response_model=ApiResponse[LiveUsersOut], summary="People here right now")
async def live_users(_: AdminUser) -> ApiResponse[LiveUsersOut]:
    return ApiResponse(data=await live_usage.live_users())
