"""Request and response shapes for the Report Store."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

Lang = Literal["en", "bn", "hi"]


class ReportPersonIn(BaseModel):
    """Birth details for one person. Place must come from the geocoder."""

    name: str = Field(min_length=1, max_length=80)
    gender: Literal["male", "female", "other"] = "male"
    day: int = Field(ge=1, le=31)
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=1900, le=2100)
    #: False when the buyer does not know the exact time; 12:00 is then used.
    time_known: bool = True
    hour: int | None = Field(default=None, ge=0, le=23, description="24-hour clock")
    minute: int | None = Field(default=None, ge=0, le=59)
    #: Required for every report except numerology (checked at checkout).
    place: str | None = Field(default=None, min_length=2, max_length=200)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    timezone_name: str | None = Field(
        default=None, min_length=3, max_length=64, description="IANA zone of the birth place"
    )
    #: Numerology only. Spaces, dashes and a +91 / 0 prefix are accepted.
    mobile_number: str | None = Field(default=None, max_length=20)

    @field_validator("name", "place")
    @classmethod
    def _strip(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = " ".join(v.split())
        if not v:
            raise ValueError("must not be empty")
        return v

    @field_validator("mobile_number")
    @classmethod
    def _mobile(cls, v: str | None) -> str | None:
        if v is None or not v.strip():
            return None
        digits = "".join(ch for ch in v if ch.isdigit())
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        elif len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]
        if len(digits) != 10:
            raise ValueError("Enter a 10-digit mobile number.")
        return digits

    @property
    def has_place(self) -> bool:
        return bool(
            self.place
            and self.latitude is not None
            and self.longitude is not None
            and self.timezone_name
        )

    @model_validator(mode="after")
    def _check(self) -> ReportPersonIn:
        try:
            born = date(self.year, self.month, self.day)
        except ValueError as exc:
            raise ValueError("The date of birth does not exist.") from exc
        if born > datetime.now(UTC).date() + timedelta(days=1):
            raise ValueError("The date of birth is in the future.")
        if self.time_known:
            if self.hour is None or self.minute is None:
                raise ValueError("Enter the time of birth, or tick that it is not known.")
        else:
            self.hour, self.minute = 12, 0
        return self


class ReportCheckoutIn(BaseModel):
    product_slug: str = Field(min_length=1, max_length=80)
    language: Lang = "en"
    person: ReportPersonIn
    partner: ReportPersonIn | None = None
    email: EmailStr | None = Field(
        default=None, description="Where to send the report; defaults to the account email"
    )


class RazorpayVerifyIn(BaseModel):
    razorpay_order_id: str = Field(min_length=1, max_length=64)
    razorpay_payment_id: str = Field(min_length=1, max_length=64)
    razorpay_signature: str = Field(min_length=1, max_length=256)


class FaqOut(BaseModel):
    question: str
    answer: str


class ReportProductOut(BaseModel):
    slug: str
    template: str
    title: str
    subtitle: str
    description: str
    whats_inside: list[str]
    faq: list[FaqOut]
    price_paise: int
    mrp_paise: int | None
    #: Above 0: the report is bought with wallet coins (price_paise is then ignored).
    price_coins: int = 0
    languages: list[str]
    couple: bool
    allow_unknown_time: bool
    delivery_minutes: int
    cover_image_url: str | None
    sample_pages: list[str]
    options: dict[str, Any]


class ReportPersonOut(BaseModel):
    name: str
    gender: str
    birth: str  # "DD/MM/YYYY HH:MM" in the birth place's time
    time_known: bool
    place: str
    mobile: str | None = None


class ReportOrderOut(BaseModel):
    id: str
    order_number: str
    product_slug: str
    template: str
    title: str
    language: str
    email: str
    person: ReportPersonOut
    partner: ReportPersonOut | None
    amount_paise: int
    currency: str
    status: str
    #: What the buyer should read: paid, preparing, ready, refunded…
    stage: str
    queue_position: int | None = None
    created_at: datetime
    paid_at: datetime | None
    ready_at: datetime | None
    refunded_at: datetime | None
    can_download: bool
    filename: str | None
    report_bytes: int = 0
    amount_coins: int = 0
    coins_charged: bool = False


class ReportOrderDataOut(BaseModel):
    order: ReportOrderOut
    report_data: dict[str, Any]


class ReportCheckoutOut(BaseModel):
    order: ReportOrderOut
    #: True when an earlier attempt with the same details turned out to be paid:
    #: do not open Razorpay again, show the order.
    already_paid: bool = False
    razorpay_order_id: str | None = None
    razorpay_key_id: str | None = None
    amount_paise: int
    amount_coins: int = 0
    currency: str = "INR"
    name: str
    description: str
    prefill: dict[str, str] = Field(default_factory=dict)


# ---------------------------------------------------------------- admin


class LocalizedTextIn(BaseModel):
    en: str = Field(default="", max_length=2000)
    bn: str = Field(default="", max_length=2000)
    hi: str = Field(default="", max_length=2000)


class LocalizedListIn(BaseModel):
    en: list[str] = Field(default_factory=list, max_length=20)
    bn: list[str] = Field(default_factory=list, max_length=20)
    hi: list[str] = Field(default_factory=list, max_length=20)


class FaqIn(BaseModel):
    question: LocalizedTextIn
    answer: LocalizedTextIn


class ReportProductUpdateIn(BaseModel):
    """Everything an admin may change. Omitted fields stay as they are."""

    title: LocalizedTextIn | None = None
    subtitle: LocalizedTextIn | None = None
    description: LocalizedTextIn | None = None
    whats_inside: LocalizedListIn | None = None
    faq: list[FaqIn] | None = Field(default=None, max_length=20)
    #: 0 makes the report free: no payment step, delivered straight away.
    price_paise: int | None = Field(default=None, ge=0, le=10_000_000)
    mrp_paise: int | None = Field(default=None, ge=0, le=10_000_000)
    #: Wallet coins; above 0 the report is bought with coins instead of Razorpay.
    price_coins: int | None = Field(default=None, ge=0, le=1_000_000)
    clear_mrp: bool = False
    languages: list[Lang] | None = Field(default=None, min_length=1)
    allow_unknown_time: bool | None = None
    delivery_minutes: int | None = Field(default=None, ge=5, le=7 * 24 * 60)
    clear_cover_image: bool = False
    cover_image_url: str | None = Field(default=None, max_length=500)
    sample_pages: list[str] | None = Field(default=None, max_length=12)
    template_options: dict[str, Any] | None = None
    active: bool | None = None
    sort: int | None = Field(default=None, ge=0, le=10_000)


class AdminReportProductOut(BaseModel):
    id: str
    slug: str
    template: str
    template_options: dict[str, Any]
    title: dict[str, str]
    subtitle: dict[str, str]
    description: dict[str, str]
    whats_inside: dict[str, list[str]]
    faq: list[dict[str, Any]]
    price_paise: int
    mrp_paise: int | None
    price_coins: int = 0
    languages: list[str]
    couple: bool
    allow_unknown_time: bool
    delivery_minutes: int
    cover_image_url: str | None
    sample_pages: list[str]
    active: bool
    sort: int
    updated_at: datetime


class AdminReportOrderOut(ReportOrderOut):
    user_id: str
    razorpay_order_id: str | None
    razorpay_payment_id: str | None
    payment_method: str | None
    verified_via: str | None
    attempts: int
    job_id: str | None
    error_code: str | None
    failure_reason: str | None
    file_bytes: int
    email_sent_at: datetime | None
    downloads: int
    refund_id: str | None
    refund_reason: str | None
    refund_error: str | None
    updated_at: datetime


class ReportProductCreateIn(ReportProductUpdateIn):
    slug: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,60}$")
    template: Literal["kundli", "lal_kitab", "milan", "varshphal", "numerology"]
    title: LocalizedTextIn  # type: ignore[assignment]
    price_paise: int = Field(ge=0, le=10_000_000)  # type: ignore[assignment]


class AdminRefundIn(BaseModel):
    reason: str = Field(min_length=3, max_length=300)
