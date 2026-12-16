"""Admin: Report Store products and orders."""

from __future__ import annotations

import re
from typing import Annotated, Any

from fastapi import APIRouter, Query, Response

from app.api.dependencies import AdminUser
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models.report_store import (
    FaqItem,
    LocalizedList,
    LocalizedText,
    ReportOrder,
    ReportOrderStatus,
    ReportProduct,
    ReportTemplate,
)
from app.schemas.common import ApiResponse, Paginated, build_page
from app.schemas.report_store import (
    AdminRefundIn,
    AdminReportOrderOut,
    AdminReportProductOut,
    ReportProductCreateIn,
    ReportProductUpdateIn,
)
from app.services.report_store import catalog, orders

router = APIRouter(prefix="/admin/reports", tags=["admin-report-store"])


def _apply(product: ReportProduct, body: ReportProductUpdateIn) -> None:
    if body.title is not None:
        if not body.title.en.strip():
            raise BadRequestError("An English title is required.", error_code="title_required")
        product.title = LocalizedText(**body.title.model_dump())
    if body.subtitle is not None:
        product.subtitle = LocalizedText(**body.subtitle.model_dump())
    if body.description is not None:
        product.description = LocalizedText(**body.description.model_dump())
    if body.whats_inside is not None:
        product.whats_inside = LocalizedList(**body.whats_inside.model_dump())
    if body.faq is not None:
        product.faq = [
            FaqItem(
                question=LocalizedText(**f.question.model_dump()),
                answer=LocalizedText(**f.answer.model_dump()),
            )
            for f in body.faq
        ]
    if body.price_paise is not None:
        product.price_paise = body.price_paise
    if body.price_coins is not None:
        product.price_coins = body.price_coins
    if body.clear_mrp:
        product.mrp_paise = None
    elif body.mrp_paise is not None:
        product.mrp_paise = body.mrp_paise or None
    if product.mrp_paise is not None and product.mrp_paise <= product.price_paise:
        raise BadRequestError(
            "MRP must be higher than the price, or left empty.", error_code="invalid_mrp"
        )
    if body.languages is not None:
        product.languages = list(dict.fromkeys(body.languages))
    if body.allow_unknown_time is not None:
        product.allow_unknown_time = body.allow_unknown_time
    if body.delivery_minutes is not None:
        product.delivery_minutes = body.delivery_minutes
    if body.clear_cover_image:
        product.cover_image_url = None
    elif "cover_image_url" in body.model_fields_set:
        product.cover_image_url = (body.cover_image_url or "").strip() or None
    if body.sample_pages is not None:
        product.sample_pages = [u.strip() for u in body.sample_pages if u.strip()]
    if body.template_options is not None:
        product.template_options = _check_options(product.template, body.template_options)
    if body.sort is not None:
        product.sort = body.sort
    if body.active is not None:
        product.active = body.active


def _check_options(template: ReportTemplate, options: dict[str, Any]) -> dict[str, Any]:
    if template == ReportTemplate.VARSHPHAL:
        try:
            year = int(options.get("year"))  # type: ignore[arg-type]
        except (TypeError, ValueError) as exc:
            raise BadRequestError("Varshphal needs a year.", error_code="invalid_options") from exc
        if not 2000 <= year <= 2100:
            raise BadRequestError(
                "The year must be between 2000 and 2100.", error_code="invalid_options"
            )
        return {"year": year}
    return {}


@router.get("/products", response_model=ApiResponse[list[AdminReportProductOut]])
async def list_products(_: AdminUser) -> ApiResponse[list[AdminReportProductOut]]:
    products = await ReportProduct.find_all().sort("sort").to_list()
    return ApiResponse(data=[catalog.admin_product_out(p) for p in products])


@router.post("/products", response_model=ApiResponse[AdminReportProductOut])
async def create_product(
    body: ReportProductCreateIn, _: AdminUser
) -> ApiResponse[AdminReportProductOut]:
    if await ReportProduct.find_one(ReportProduct.slug == body.slug) is not None:
        raise ConflictError("A product with this slug exists.", error_code="slug_taken")
    template = ReportTemplate(body.template)
    product = ReportProduct(
        slug=body.slug,
        template=template,
        template_options=_check_options(template, body.template_options or {}),
        title=LocalizedText(**body.title.model_dump()),
        price_paise=body.price_paise,
        couple=template == ReportTemplate.MILAN,
        active=False,
    )
    _apply(product, body.model_copy(update={"active": body.active or False}))
    await product.insert()
    return ApiResponse(message="Product created.", data=catalog.admin_product_out(product))


@router.patch("/products/{slug}", response_model=ApiResponse[AdminReportProductOut])
async def update_product(
    slug: str, body: ReportProductUpdateIn, _: AdminUser
) -> ApiResponse[AdminReportProductOut]:
    product = await ReportProduct.find_one(ReportProduct.slug == slug)
    if product is None:
        raise NotFoundError("Product not found.", error_code="report_not_found")
    _apply(product, body)
    await product.save()
    return ApiResponse(message="Product updated.", data=catalog.admin_product_out(product))


@router.get("/orders", response_model=ApiResponse[Paginated[AdminReportOrderOut]])
async def list_orders(
    _: AdminUser,
    status: Annotated[ReportOrderStatus | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=120)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> ApiResponse[Paginated[AdminReportOrderOut]]:
    filters: dict[str, Any] = {}
    if status is not None:
        filters["status"] = status.value
    if q and q.strip():
        needle = re.escape(q.strip())
        filters["$or"] = [
            {"order_number": {"$regex": needle, "$options": "i"}},
            {"email": {"$regex": needle, "$options": "i"}},
            {"person.name": {"$regex": needle, "$options": "i"}},
            {"razorpay_payment_id": q.strip()},
            {"razorpay_order_id": q.strip()},
        ]
    query = ReportOrder.find(filters)
    total = await query.count()
    items = await query.sort("-created_at").skip((page - 1) * limit).limit(limit).to_list()
    return ApiResponse(
        data=build_page([orders.admin_order_out(o) for o in items], total, page, limit)
    )


async def _order(order_id: str, admin: Any) -> ReportOrder:
    return await orders.get_owned(order_id, admin)


@router.get("/orders/{order_id}", response_model=ApiResponse[AdminReportOrderOut])
async def get_order(order_id: str, admin: AdminUser) -> ApiResponse[AdminReportOrderOut]:
    return ApiResponse(data=orders.admin_order_out(await _order(order_id, admin)))


@router.post("/orders/{order_id}/reconcile", response_model=ApiResponse[AdminReportOrderOut])
async def reconcile(order_id: str, admin: AdminUser) -> ApiResponse[AdminReportOrderOut]:
    """Asks Razorpay whether an unpaid order was paid, and settles it if so."""
    order = await orders.reconcile(await _order(order_id, admin))
    return ApiResponse(data=orders.admin_order_out(order))


@router.post("/orders/{order_id}/regenerate", response_model=ApiResponse[AdminReportOrderOut])
async def regenerate(order_id: str, admin: AdminUser) -> ApiResponse[AdminReportOrderOut]:
    order = await _order(order_id, admin)
    if order.status not in (
        ReportOrderStatus.READY,
        ReportOrderStatus.GENERATING,
        ReportOrderStatus.PAID,
        ReportOrderStatus.FAILED,
    ):
        raise BadRequestError(
            "Only a paid order can be rebuilt.", error_code="regenerate_not_allowed"
        )
    order = await orders.queue_generation(order, force=True)
    return ApiResponse(message="Rebuild queued.", data=orders.admin_order_out(order))


@router.post("/orders/{order_id}/resend-email", response_model=ApiResponse[AdminReportOrderOut])
async def resend_email(order_id: str, admin: AdminUser) -> ApiResponse[AdminReportOrderOut]:
    order = await _order(order_id, admin)
    if order.status != ReportOrderStatus.READY:
        raise BadRequestError("The report is not ready.", error_code="report_not_ready")
    await ReportOrder.get_pymongo_collection().update_one(
        {"_id": order.id},
        {"$set": {"email_sent_at": None, "email_attempts": 0, "email_claimed_at": None}},
    )
    order = await ReportOrder.get(order.id) or order
    sent = await orders.send_ready_email(order, None)
    order = await ReportOrder.get(order.id) or order
    return ApiResponse(
        message="Email sent." if sent else "Email could not be sent.",
        data=orders.admin_order_out(order),
    )


@router.post("/orders/{order_id}/refund", response_model=ApiResponse[AdminReportOrderOut])
async def refund(
    order_id: str, body: AdminRefundIn, admin: AdminUser
) -> ApiResponse[AdminReportOrderOut]:
    order = await orders.start_refund(await _order(order_id, admin), reason=body.reason, admin=True)
    return ApiResponse(message="Refund requested.", data=orders.admin_order_out(order))


@router.get("/orders/{order_id}/download", response_class=Response)
async def download(order_id: str, admin: AdminUser) -> Response:
    data, filename = await orders.download(await _order(order_id, admin))
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", filename)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{safe}"',
            "Cache-Control": "private, no-store",
        },
    )
