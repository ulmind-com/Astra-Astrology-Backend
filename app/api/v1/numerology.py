"""FastAPI router for Vedic, Chaldean, Name, and Mobile Numerology endpoints."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.api.dependencies import OptionalUser
from app.api.v1.astrology import (
    _capture_request,
    finalize_feature_charge,
    prepare_feature_charge,
)
from app.schemas.common import ApiResponse
from app.schemas.numerology import (
    BusinessNumerologyRequest,
    BusinessNumerologyResponse,
    CoupleNumerologyRequest,
    CoupleNumerologyResponse,
    MobileAnalysisResponse,
    MobileCompareRequest,
    MobileCompareResponse,
    MobileCorrectionRequest,
    MobileCorrectionResponse,
    MobilePinAuditRequest,
    MobilePinAuditResponse,
    MulankProfile,
    NameAnalysisResponse,
    NameCorrectionRequest,
    NameCorrectionResponse,
    NumerologyCalculateRequest,
    NumerologyCalculateResponse,
    OptionalBirthDate,
    VehicleBankAuditRequest,
    VehicleBankAuditResponse,
)
from app.services.astrology.numerology_engine import (
    MULANK_MASTER,
    audit_vehicle_bank_numerology,
    build_mulank_profile,
    calculate_couple_compatibility,
    calculate_full_numerology,
    calculate_mobile_numerology,
    calculate_name_numerology,
    compare_mobile_numbers,
    correct_mobile_number,
    correct_name_spelling,
    evaluate_business_numerology,
    evaluate_mobile_pin,
)

router = APIRouter(prefix="/numerology", tags=["Numerology"])


def _bad_input(exc: ValueError) -> HTTPException:
    """The engine's own message, already in the caller's language."""
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


class NameOnlyRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    mulank: int = Field(default=1, ge=1, le=9)
    bhagyank: int = Field(default=1, ge=1, le=9)
    calling_names_count: int = Field(
        default=1, ge=1, le=10, description="Number of pet/calling names native is addressed by"
    )
    birth_date: OptionalBirthDate = Field(
        default=None, description="Optional birth date YYYY-MM-DD for dasha/sutra checks"
    )
    language: Literal["en", "bn", "hi"] = Field(default="bn")


class MobileOnlyRequest(BaseModel):
    mobile_number: str = Field(..., min_length=10, max_length=20)
    mulank: int = Field(default=1, ge=1, le=9)
    bhagyank: int = Field(default=1, ge=1, le=9)
    birth_date: OptionalBirthDate = Field(default=None, description="Optional birth date YYYY-MM-DD for resonance")
    language: Literal["en", "bn", "hi"] = Field(default="bn")


@router.post(
    "/calculate",
    response_model=ApiResponse[NumerologyCalculateResponse],
    summary="Calculate complete Vedic & Chaldean Numerology (Lo Shu Grid, Dasha, Name, Mobile)",
)
async def calculate_numerology_endpoint(
    payload: NumerologyCalculateRequest,
    user: OptionalUser = None,
    *,
    req: Annotated[Request | None, Depends(_capture_request)] = None,
) -> ApiResponse[NumerologyCalculateResponse]:
    """Calculates end-to-end Numerology report with Preview-Lock gating for unpaid/guest views."""
    from app.core.exceptions import ServiceUnavailableError
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service

    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "numerology"):
        raise ServiceUnavailableError(
            "Numerology is currently unavailable.", error_code="feature_disabled"
        )

    num_coins = 0 if preview_gate.is_pytest_auto_bypass() else feature_pricing.feature_coins(platform, "numerology")
    pdf_coins = 0 if preview_gate.is_pytest_auto_bypass() else feature_pricing.feature_coins(platform, "numerology_pdf")
    lock_on = bool(getattr(platform, "preview_lock_enabled", True))

    ukey = preview_gate.numerology_unlock_key(user.id, payload) if user is not None else None
    paid_before = bool(ukey and await wallet_service._existing_transaction(ukey) is not None)
    need_preview = (
        lock_on
        and num_coins > 0
        and not paid_before
        and (user is None or bool(payload.preview_mode))
    )

    remaining_guest: int | None = None
    if need_preview and user is None:
        limit = int(getattr(platform, "guest_preview_limit_per_hour", 5))
        remaining_guest = await preview_gate.enforce_guest_preview_limit(
            req,
            tool="numerology",
            chart_sig=preview_gate.numerology_chart_signature(payload),
            limit_per_hour=limit,
        )

    cost = 0
    if not need_preview and not paid_before:
        cost = await prepare_feature_charge("numerology", "Numerology", user)

    try:
        data = calculate_full_numerology(
            full_name=payload.full_name,
            birth_date_str=payload.birth_date,
            gender=payload.gender,
            mobile_number=payload.mobile_number,
            prediction_year=payload.prediction_year,
            calling_names_count=payload.calling_names_count,
            calling_names=payload.calling_names,
            language=payload.language,
        )
    except HTTPException:
        raise
    except ValueError as exc:
        raise _bad_input(exc) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Numerology calculation failed: {str(exc)}",
        ) from exc

    if need_preview:
        redacted = preview_gate.redact_numerology_preview(
            data,
            unlock_coins=num_coins,
            pdf_coins=pdf_coins,
            guest_previews_remaining=remaining_guest,
        )
        return ApiResponse(success=True, data=redacted, message="Numerology preview generated.")

    balance: int | None = None
    charged = 0
    if cost > 0 and user is not None and ukey is not None:
        from app.services.feature_billing import debit_feature

        balance = await debit_feature(
            feature_name="Numerology",
            user_id=user.id,
            cost=cost,
            idempotency_key=ukey,
        )
        charged = cost

    full_out = data.model_copy(
        update={
            "is_preview": False,
            "is_locked": False,
            "unlock_coins": 0,
            "pdf_coins": pdf_coins,
            "locked_sections": [],
            "coins_spent": charged,
            "wallet_balance": balance,
        }
    )
    msg = "Numerology analysis generated successfully."
    if charged > 0:
        msg += f" · {charged} coins deducted (Balance: {balance})"
    return ApiResponse(success=True, data=full_out, message=msg)


@router.post(
    "/unlock",
    response_model=ApiResponse[NumerologyCalculateResponse],
    summary="Unlock full Numerology report (idempotent per native profile + options)",
)
async def unlock_numerology_endpoint(
    payload: NumerologyCalculateRequest,
    user: OptionalUser = None,
) -> ApiResponse[NumerologyCalculateResponse]:
    from app.core.exceptions import ServiceUnavailableError
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.feature_billing import check_feature_access, debit_feature

    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "numerology"):
        raise ServiceUnavailableError(
            "Numerology is currently unavailable.", error_code="feature_disabled"
        )

    pdf_coins = feature_pricing.feature_coins(platform, "numerology_pdf")
    ukey = preview_gate.numerology_unlock_key(user.id, payload) if user is not None else None
    paid_before = bool(ukey and await wallet_service._existing_transaction(ukey) is not None)
    cost = 0 if paid_before else await check_feature_access("numerology", "Numerology", user)

    try:
        data = calculate_full_numerology(
            full_name=payload.full_name,
            birth_date_str=payload.birth_date,
            gender=payload.gender,
            mobile_number=payload.mobile_number,
            prediction_year=payload.prediction_year,
            calling_names_count=payload.calling_names_count,
            calling_names=payload.calling_names,
            language=payload.language,
        )
    except ValueError as exc:
        raise _bad_input(exc) from exc

    balance: int | None = None
    if cost > 0 and user is not None and ukey is not None:
        balance = await debit_feature(
            feature_name="Numerology",
            user_id=user.id,
            cost=cost,
            idempotency_key=ukey,
        )

    full_out = data.model_copy(
        update={
            "is_preview": False,
            "is_locked": False,
            "unlock_coins": 0,
            "pdf_coins": pdf_coins,
            "locked_sections": [],
            "coins_spent": cost,
            "wallet_balance": balance,
        }
    )
    msg = "Full Numerology report unlocked."
    if cost > 0:
        msg += f" · {cost} coins deducted (Balance: {balance})"
    return ApiResponse(success=True, data=full_out, message=msg)


@router.post(
    "/pdf",
    response_class=Response,
    summary="Generate & Download Numerology PDF Dossier (billed separately via `numerology_pdf`)",
)
async def download_numerology_pdf_endpoint(
    payload: NumerologyCalculateRequest,
    user: OptionalUser = None,
) -> Response:
    import asyncio
    from datetime import date as dt_date

    from app.core.exceptions import ServiceUnavailableError
    from app.models.report_store import ReportPerson
    from app.services import feature_pricing, preview_gate
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service
    from app.services.feature_billing import check_feature_access, debit_feature
    from app.services.report_store import numerology_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    platform = await settings_service.get_settings()
    if not feature_pricing.feature_enabled(platform, "numerology_pdf"):
        raise ServiceUnavailableError(
            "Numerology PDF is currently unavailable.", error_code="feature_disabled"
        )

    pkey = preview_gate.numerology_pdf_billing_key(user.id, payload) if user is not None else None
    paid_before = bool(pkey and await wallet_service._existing_transaction(pkey) is not None)
    cost = 0 if paid_before else await check_feature_access("numerology_pdf", "Numerology PDF Report", user)

    bd = dt_date.fromisoformat(payload.birth_date)  # a real date: the schema checked it

    person = ReportPerson(
        name=payload.full_name,
        gender=payload.gender,
        day=bd.day,
        month=bd.month,
        year=bd.year,
        hour=12,
        minute=0,
        time_known=False,
        mobile=payload.mobile_number,
    )
    opts = {
        "calling_names_count": payload.calling_names_count,
        "calling_names": payload.calling_names,
        "prediction_year": payload.prediction_year,
    }
    try:
        num_data = await asyncio.to_thread(
            numerology_pdf.build_numerology_data,
            person,
            payload.mobile_number,
            payload.language,
            year=payload.prediction_year,
            options=opts,
        )
    except ValueError as exc:
        raise _bad_input(exc) from exc
    pdf_bytes = await asyncio.to_thread(
        numerology_pdf.render_numerology_pdf_from_data,
        person,
        payload.language,
        num_data,
    )

    if cost > 0 and user is not None and pkey is not None:
        await debit_feature(
            feature_name="Numerology PDF Report",
            user_id=user.id,
            cost=cost,
            idempotency_key=pkey,
        )

    return pdf_response(pdf_bytes, "Numerology", payload.full_name)


@router.post(
    "/name",
    response_model=ApiResponse[NameAnalysisResponse],
    summary="Analyze Name Numerology (Chaldean compound 1-100, syllables, letter sound vibrations)",
)
def analyze_name_endpoint(payload: NameOnlyRequest) -> ApiResponse[NameAnalysisResponse]:
    """Analyzes a name using Chaldean letter vibrations, negative syllable detection, and 4-tier harmony."""
    try:
        data = calculate_name_numerology(
            name=payload.name,
            mulank=payload.mulank,
            bhagyank=payload.bhagyank,
            birth_date_str=payload.birth_date or "",
            calling_names_count=payload.calling_names_count,
            language=payload.language,
        )
        return ApiResponse(
            success=True, data=data, message="Name numerology analyzed successfully."
        )
    except ValueError as exc:
        raise _bad_input(exc) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Name analysis failed: {str(exc)}",
        ) from exc


@router.post(
    "/mobile",
    response_model=ApiResponse[MobileAnalysisResponse],
    summary="Analyze Mobile Number (King Number, 60%/40% pairs, Sepharial grid & 16 L-shapes)",
)
def analyze_mobile_endpoint(payload: MobileOnlyRequest) -> ApiResponse[MobileAnalysisResponse]:
    """Audits a 10-digit mobile number using consecutive conjunctions, 60%/40% rule, and Sepharial grid."""
    try:
        data = calculate_mobile_numerology(
            payload.mobile_number,
            payload.mulank,
            payload.bhagyank,
            payload.birth_date or "",
            language=payload.language,
        )
        return ApiResponse(
            success=True, data=data, message="Mobile numerology audited successfully."
        )
    except ValueError as exc:
        raise _bad_input(exc) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Mobile analysis failed: {str(exc)}",
        ) from exc


@router.get(
    "/profile/{number}",
    response_model=ApiResponse[MulankProfile],
    summary="Get 20-field master profile for a Mulank (1-9)",
)
def get_mulank_profile_endpoint(
    number: int,
    language: Literal["en", "bn", "hi"] = Query(default="bn"),
) -> ApiResponse[MulankProfile]:
    """Retrieves full 20-field master profile for Mulank number from client document NEW NUMRO.docx."""
    if number not in MULANK_MASTER:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Number must be between 1 and 9."
        )
    profile = build_mulank_profile(number, language)
    return ApiResponse(success=True, data=profile, message="Profile retrieved successfully.")


@router.post(
    "/name/correct",
    response_model=ApiResponse[NameCorrectionResponse],
    summary="Audit a name and suggest spellings on name numbers that suit the person",
)
def correct_name_endpoint(payload: NameCorrectionRequest) -> ApiResponse[NameCorrectionResponse]:
    """Audits the present spelling and suggests spellings that suit the birth numbers."""
    try:
        data = correct_name_spelling(
            payload.name,
            payload.mulank,
            payload.bhagyank,
            payload.target_compound,
            payload.language,
            birth_date=payload.birth_date.isoformat() if payload.birth_date else None,
            calling_names_count=payload.calling_names_count,
            correction_mode=payload.correction_mode,
        )
        return ApiResponse(
            success=True, data=data, message="Name spelling harmonized successfully."
        )
    except ValueError as exc:
        # Raised with a message in the caller's own language.
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post(
    "/mobile/compare",
    response_model=ApiResponse[MobileCompareResponse],
    summary="Compare 2 to 6 mobile SIM numbers under 60%/40% dominance pair evaluation",
)
def compare_mobile_endpoint(payload: MobileCompareRequest) -> ApiResponse[MobileCompareResponse]:
    """Audits multiple mobile numbers, identifies best number and assigns grades (A+, A, B, C, D)."""
    try:
        data = compare_mobile_numbers(
            payload.numbers,
            payload.mulank,
            payload.bhagyank,
            payload.profession,
            payload.birth_date,
            language=payload.language,
        )
        return ApiResponse(success=True, data=data, message="Mobile numbers compared successfully.")
    except ValueError as exc:
        raise _bad_input(exc) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Mobile comparison failed: {str(exc)}",
        ) from exc


@router.post(
    "/mobile-correction",
    response_model=ApiResponse[MobileCorrectionResponse],
    summary="Suggest corrected lucky mobile numbers (Last-4 & Last-6) + non-change remedies",
)
def correct_mobile_endpoint(
    payload: MobileCorrectionRequest,
) -> ApiResponse[MobileCorrectionResponse]:
    """Generates lucky replacement mobile suffixes and non-change remedies."""
    try:
        data = correct_mobile_number(
            payload.mobile_number,
            payload.mulank,
            payload.bhagyank,
            birth_date=payload.birth_date,
            profession=payload.profession,
            target_goal=payload.target_goal,
            language=payload.language,
        )
        return ApiResponse(
            success=True, data=data, message="Mobile correction suggestions generated."
        )
    except ValueError as exc:
        raise _bad_input(exc) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Mobile correction failed: {str(exc)}",
        ) from exc


@router.post(
    "/business",
    response_model=ApiResponse[BusinessNumerologyResponse],
    summary="Evaluate Business / Brand Name Numerology (Industry suitability score & Founder harmony)",
)
def evaluate_business_endpoint(
    payload: BusinessNumerologyRequest,
) -> ApiResponse[BusinessNumerologyResponse]:
    """Evaluates business brand name Chaldean compound, industry fit, and founder birth harmony."""
    try:
        data = evaluate_business_numerology(
            payload.brand_name,
            payload.industry,
            payload.owner_mulank,
            payload.owner_bhagyank,
            language=payload.language,
        )
        return ApiResponse(
            success=True, data=data, message="Business numerology evaluated successfully."
        )
    except ValueError as exc:
        raise _bad_input(exc) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Business evaluation failed: {str(exc)}",
        ) from exc


@router.post(
    "/vehicle-bank",
    response_model=ApiResponse[VehicleBankAuditResponse],
    summary="Audit Vehicle License Plate or Bank Account Numerology for safety and wealth retention",
)
def audit_vehicle_bank_endpoint(
    payload: VehicleBankAuditRequest,
) -> ApiResponse[VehicleBankAuditResponse]:
    """Performs accident risk and wealth retention audit on vehicle plate or bank account digits."""
    try:
        data = audit_vehicle_bank_numerology(
            payload.input_string,
            payload.audit_type,
            payload.mulank,
            payload.bhagyank,
            language=payload.language,
        )
        return ApiResponse(
            success=True, data=data, message=f"{payload.audit_type.title()} audited successfully."
        )
    except ValueError as exc:
        raise _bad_input(exc) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Vehicle/Bank audit failed: {str(exc)}",
        ) from exc


@router.post(
    "/compatibility",
    response_model=ApiResponse[CoupleNumerologyResponse],
    summary="Evaluate Partner / Couple Numerology Compatibility & Mutual Grid Fulfillment",
)
def couple_compatibility_endpoint(
    payload: CoupleNumerologyRequest,
) -> ApiResponse[CoupleNumerologyResponse]:
    """Evaluates 9x9 Driver/Destiny friendship & mutual Vedic grid missing-digit compensation."""
    try:
        data = calculate_couple_compatibility(
            partner_a_name=payload.partner_a_name,
            partner_a_dob=payload.partner_a_dob,
            partner_b_name=payload.partner_b_name,
            partner_b_dob=payload.partner_b_dob,
            profession=payload.profession,
            language=payload.language,
        )
        return ApiResponse(
            success=True, data=data, message="Couple compatibility evaluated successfully."
        )
    except ValueError as exc:
        raise _bad_input(exc) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Compatibility evaluation failed: {str(exc)}",
        ) from exc


@router.post(
    "/pin-audit",
    response_model=ApiResponse[MobilePinAuditResponse],
    summary="Audit an existing 4-digit or 6-digit Mobile / ATM PIN",
)
def audit_mobile_pin_endpoint(
    payload: MobilePinAuditRequest,
) -> ApiResponse[MobilePinAuditResponse]:
    """Audits a 4/6-digit Mobile or ATM PIN against Driver/Destiny totals and DOB missing numbers."""
    try:
        data = evaluate_mobile_pin(
            pin=payload.pin,
            mulank=payload.mulank,
            bhagyank=payload.bhagyank,
            birth_date=payload.birth_date,
            language=payload.language,
        )
        return ApiResponse(success=True, data=data, message="Mobile/ATM PIN audited successfully.")
    except ValueError as exc:
        raise _bad_input(exc) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"PIN audit failed: {str(exc)}",
        ) from exc
