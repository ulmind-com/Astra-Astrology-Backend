"""When phones are notified, what they are told, and how it went."""

from fastapi import APIRouter

from app.api.dependencies import AdminUser
from app.schemas.common import ApiResponse
from app.schemas.push import (
    PushOverview,
    PushPreviewInput,
    PushPreviewOut,
    PushSettingsPatch,
    PushTestInput,
    PushTestOut,
)
from app.services.push import admin as push_admin
from app.services.push import schedule

router = APIRouter(prefix="/admin/push", tags=["admin: phone notifications"])


@router.get("", response_model=ApiResponse[PushOverview], summary="Settings, reach and results")
async def read(_: AdminUser) -> ApiResponse[PushOverview]:
    return ApiResponse(data=await push_admin.overview())


@router.patch("", response_model=ApiResponse[PushOverview], summary="Change times and switches")
async def change(payload: PushSettingsPatch, admin: AdminUser) -> ApiResponse[PushOverview]:
    await schedule.change_settings(payload.model_dump(exclude_none=True), admin_id=admin.id)
    return ApiResponse(message="Notifications saved.", data=await push_admin.overview())


@router.post("/preview", response_model=ApiResponse[PushPreviewOut], summary="Read before sending")
async def preview(payload: PushPreviewInput, _: AdminUser) -> ApiResponse[PushPreviewOut]:
    return ApiResponse(data=await push_admin.preview(payload))


@router.post("/test", response_model=ApiResponse[PushTestOut], summary="Send one to an account")
async def test(payload: PushTestInput, _: AdminUser) -> ApiResponse[PushTestOut]:
    return ApiResponse(data=await push_admin.send_test(payload))
