"""Report Store: personalised PDF reports sold for rupees.

A `ReportProduct` is what the catalogue shows. A `ReportOrder` is one purchase:
the buyer's birth details, the money, the PDF build and the delivered file.
The order is written before the buyer is sent to Razorpay, so a payment that
the browser never reports is still tied to something and can be settled from
the webhook or the gateway.

See docs/REPORT-STORE-PLAN.md.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

import pymongo
from beanie import Indexed, PydanticObjectId
from pydantic import BaseModel, Field

from app.models.base import TimestampedDocument


class ReportTemplate(StrEnum):
    """Which builder makes the PDF."""

    KUNDLI = "kundli"
    LAL_KITAB = "lal_kitab"
    MILAN = "milan"
    VARSHPHAL = "varshphal"
    NUMEROLOGY = "numerology"


class ReportOrderStatus(StrEnum):
    CREATED = "created"  # Razorpay order opened, not paid
    PAYMENT_FAILED = "payment_failed"  # the last attempt failed; the buyer may retry
    EXPIRED = "expired"  # never paid
    PAID = "paid"  # money captured, PDF not queued yet
    GENERATING = "generating"  # PDF job queued or running
    READY = "ready"  # PDF stored; downloadable
    REFUND_PENDING = "refund_pending"  # the PDF could not be made; refund asked for
    REFUNDED = "refunded"  # Razorpay confirmed the refund
    FAILED = "failed"  # a free (₹0) order whose report could not be made; nothing to refund


#: States in which money has been taken and not returned.
PAID_STATES = (
    ReportOrderStatus.PAID,
    ReportOrderStatus.GENERATING,
    ReportOrderStatus.READY,
    ReportOrderStatus.REFUND_PENDING,
)
#: States that may still turn into a paid order.
UNPAID_STATES = (
    ReportOrderStatus.CREATED,
    ReportOrderStatus.PAYMENT_FAILED,
    ReportOrderStatus.EXPIRED,
)


class LocalizedText(BaseModel):
    en: str = ""
    bn: str = ""
    hi: str = ""

    def get(self, lang: str) -> str:
        return getattr(self, lang, "") or self.en


class LocalizedList(BaseModel):
    en: list[str] = Field(default_factory=list)
    bn: list[str] = Field(default_factory=list)
    hi: list[str] = Field(default_factory=list)

    def get(self, lang: str) -> list[str]:
        return getattr(self, lang, None) or self.en


class FaqItem(BaseModel):
    question: LocalizedText
    answer: LocalizedText


class ReportProduct(TimestampedDocument):
    slug: Indexed(str, unique=True)  # type: ignore[valid-type]
    template: ReportTemplate
    #: Options the builder reads, e.g. {"year": 2027} for Varshphal.
    template_options: dict[str, Any] = Field(default_factory=dict)

    title: LocalizedText
    subtitle: LocalizedText = Field(default_factory=LocalizedText)
    description: LocalizedText = Field(default_factory=LocalizedText)
    whats_inside: LocalizedList = Field(default_factory=LocalizedList)
    faq: list[FaqItem] = Field(default_factory=list)

    #: 0 = free: the order skips payment and is built straight away.
    price_paise: int = Field(ge=0)
    #: Wallet coins taken when the report is ready. Above 0 it wins over
    #: price_paise: the buyer pays from their wallet, not through Razorpay.
    price_coins: int = Field(default=0, ge=0)
    #: A price the product really sold at; shown struck through only if higher.
    mrp_paise: int | None = None
    languages: list[str] = Field(default_factory=lambda: ["en", "bn", "hi"])
    #: Kundli Milan needs two people.
    couple: bool = False
    #: Whether a buyer may tick "I don't know my exact birth time".
    allow_unknown_time: bool = False
    #: What the product page promises, in minutes.
    delivery_minutes: int = 30
    cover_image_url: str | None = None
    sample_pages: list[str] = Field(default_factory=list)
    active: bool = False
    sort: int = 0

    class Settings:
        name = "report_products"
        indexes = [pymongo.IndexModel([("active", 1), ("sort", 1)])]


class ReportPerson(BaseModel):
    """Birth details as validated when the order was opened."""

    name: str
    gender: str = "male"
    day: int
    month: int
    year: int
    hour: int
    minute: int
    #: False when the buyer ticked "I don't know my exact birth time" (12:00 used).
    time_known: bool = True
    #: Empty for numerology, which needs no birth place.
    place: str = ""
    latitude: float = 0.0
    longitude: float = 0.0
    timezone_name: str = "Asia/Kolkata"
    #: Offset at the birth instant, hours east of UTC.
    timezone: float = 5.5
    #: 10-digit mobile number, for the numerology report only.
    mobile: str | None = None
    #: Seconds and chart settings chosen on the Kundli Matching screen; store orders use the defaults.
    second: int = 0
    ayanamsa: str = "lahiri"
    house_system: str = "placidus"


class ReportOrder(TimestampedDocument):
    order_number: Indexed(str, unique=True)  # type: ignore[valid-type]
    user_id: Indexed(PydanticObjectId)  # type: ignore[valid-type]

    product_id: PydanticObjectId
    product_slug: str
    template: ReportTemplate
    template_options: dict[str, Any] = Field(default_factory=dict)
    title: str  # in the order's language, as shown at checkout

    person: ReportPerson
    partner: ReportPerson | None = None
    language: str = "en"
    email: str
    #: Same buyer + product + inputs -> same key; reuses an unpaid order on a double click.
    input_key: str | None = None

    # Money, frozen when the order was opened.
    amount_paise: int = Field(ge=0)  # 0 for a free or coin report
    currency: str = "INR"
    #: Wallet coins this order costs; taken once, when the report is ready.
    amount_coins: int = Field(default=0, ge=0)
    coins_charged_at: datetime | None = None
    coins_refunded_at: datetime | None = None
    razorpay_order_id: str | None = None
    razorpay_payment_id: str | None = None
    payment_method: str | None = None
    verified_via: str | None = None
    paid_at: datetime | None = None
    failure_reason: str | None = None

    status: ReportOrderStatus = ReportOrderStatus.CREATED

    # Generation.
    job_id: str | None = None
    attempts: int = 0
    error_code: str | None = None
    generating_since: datetime | None = None

    # Saved report snapshot (pure JSON in MongoDB; zero stored PDF binary).
    report_data: dict[str, Any] | None = None
    report_schema_version: int = 1
    report_bytes: int = 0

    # Legacy file fields (kept optional only for pre-migration orders; unused for new orders).
    file_public_id: str | None = None
    file_bytes: int = 0
    filename: str | None = None
    ready_at: datetime | None = None
    email_sent_at: datetime | None = None
    email_attempts: int = 0
    email_claimed_at: datetime | None = None
    downloads: int = 0

    # User-triggered soft hide from Saved Reports (preserves ledger/admin audit).
    user_deleted_at: datetime | None = None

    # Refund.
    refund_id: str | None = None
    refund_reason: str | None = None
    refund_requested_at: datetime | None = None
    refund_attempts: int = 0
    refund_claimed_at: datetime | None = None
    refund_error: str | None = None
    refunded_at: datetime | None = None

    class Settings:
        name = "report_orders"
        indexes = [
            pymongo.IndexModel([("user_id", 1), ("created_at", -1)]),
            pymongo.IndexModel([("status", 1), ("updated_at", 1)]),
            pymongo.IndexModel(
                [("razorpay_order_id", 1)],
                unique=True,
                partialFilterExpression={"razorpay_order_id": {"$type": "string"}},
                name="razorpay_order_id_unique",
            ),
            pymongo.IndexModel([("razorpay_payment_id", 1)], sparse=True),
            pymongo.IndexModel([("job_id", 1)], sparse=True),
            pymongo.IndexModel([("user_id", 1), ("input_key", 1), ("created_at", -1)]),
        ]
