"""Report Store: buy a personalised PDF report for rupees.

Catalogue reads are public. Buying, checking and downloading need a signed-in
user; every order is visible only to its buyer (and admins).
"""

from __future__ import annotations

import re
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Response

from app.api.dependencies import CurrentUser
from app.models.report_store import PAID_STATES, ReportOrder, ReportOrderStatus
from app.schemas.common import ApiResponse, Paginated, build_page
from app.schemas.report_store import (
    RazorpayVerifyIn,
    ReportCheckoutIn,
    ReportCheckoutOut,
    ReportOrderDataOut,
    ReportOrderOut,
    ReportProductOut,
)
from app.services.report_store import catalog, orders

router = APIRouter(prefix="/reports", tags=["report-store"])

Lang = Literal["en", "bn", "hi"]


@router.get("/products", response_model=ApiResponse[list[ReportProductOut]])
async def list_products(
    lang: Annotated[Lang, Query()] = "en",
) -> ApiResponse[list[ReportProductOut]]:
    products = await catalog.list_active()
    return ApiResponse(data=[catalog.product_out(p, lang) for p in products])


@router.get("/products/{slug}", response_model=ApiResponse[ReportProductOut])
async def get_product(
    slug: str, lang: Annotated[Lang, Query()] = "en"
) -> ApiResponse[ReportProductOut]:
    return ApiResponse(data=catalog.product_out(await catalog.get_active(slug), lang))


@router.post("/checkout", response_model=ApiResponse[ReportCheckoutOut])
async def checkout(body: ReportCheckoutIn, user: CurrentUser) -> ApiResponse[ReportCheckoutOut]:
    """Opens an order and a Razorpay order for it. Nothing is charged here."""
    return ApiResponse(message="Order created.", data=await orders.checkout(user, body))


@router.post("/orders/{order_id}/verify", response_model=ApiResponse[ReportOrderOut])
async def verify_payment(
    order_id: str, body: RazorpayVerifyIn, user: CurrentUser
) -> ApiResponse[ReportOrderOut]:
    order = await orders.verify(
        user,
        order_id,
        rzp_order_id=body.razorpay_order_id,
        rzp_payment_id=body.razorpay_payment_id,
        signature=body.razorpay_signature,
    )
    return ApiResponse(
        data=orders.order_out(order, queue_position=await orders.queue_position(order))
    )


@router.get("/orders", response_model=ApiResponse[Paginated[ReportOrderOut]])
async def my_orders(
    user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> ApiResponse[Paginated[ReportOrderOut]]:
    """Orders that were paid (ready, preparing or refunded), newest first."""
    query = ReportOrder.find(
        ReportOrder.user_id == user.id,
        {"status": {"$in": [s.value for s in (*PAID_STATES, ReportOrderStatus.REFUNDED)]}},
        {"user_deleted_at": None},
    )
    total = await query.count()
    items = await query.sort("-created_at").skip((page - 1) * limit).limit(limit).to_list()
    return ApiResponse(data=build_page([orders.order_out(o) for o in items], total, page, limit))


@router.get("/orders/{order_id}", response_model=ApiResponse[ReportOrderOut])
async def get_order(order_id: str, user: CurrentUser) -> ApiResponse[ReportOrderOut]:
    order = await orders.get_owned(order_id, user)
    if order.status in (ReportOrderStatus.CREATED, ReportOrderStatus.PAYMENT_FAILED):
        # The buyer is waiting on this page: check the gateway instead of the webhook.
        order = await orders.reconcile(order)
    elif order.status == ReportOrderStatus.GENERATING:
        order = await orders.advance(order)
    return ApiResponse(
        data=orders.order_out(order, queue_position=await orders.queue_position(order))
    )


@router.get("/orders/{order_id}/data", response_model=ApiResponse[ReportOrderDataOut])
async def get_order_data(order_id: str, user: CurrentUser) -> ApiResponse[ReportOrderDataOut]:
    order = await orders.get_owned(order_id, user)
    data = await orders.get_data(order)
    order = await ReportOrder.get(order.id) or order
    return ApiResponse(
        data=ReportOrderDataOut(
            order=orders.order_out(order),
            report_data=data,
        )
    )


@router.get("/orders/{order_id}/download", response_class=Response)
async def download(order_id: str, user: CurrentUser) -> Response:
    order = await orders.get_owned(order_id, user)
    data, filename = await orders.download(order)
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", filename)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{safe}"',
            "Cache-Control": "private, no-store",
        },
    )


@router.delete("/orders/{order_id}", response_model=ApiResponse[dict[str, object]])
async def delete_order(order_id: str, user: CurrentUser) -> ApiResponse[dict[str, object]]:
    """Soft-delete a user's saved report from their Saved Reports list."""
    order = await orders.soft_delete_owned(order_id, user)
    return ApiResponse(
        message="Saved report deleted.",
        data={"deleted": True, "id": str(order.id)},
    )
