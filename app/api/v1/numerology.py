"""FastAPI router for Vedic, Chaldean, Name, and Mobile Numerology endpoints."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.api.dependencies import OptionalUser
from app.api.v1.astrology import finalize_feature_charge, prepare_feature_charge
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


class NameOnlyRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    mulank: int = Field(default=1, ge=1, le=9)
    bhagyank: int = Field(default=1, ge=1, le=9)
    calling_names_count: int = Field(
        default=1, ge=1, le=10, description="Number of pet/calling names native is addressed by"
    )
    birth_date: str = Field(
        default="", description="Optional birth date YYYY-MM-DD for dasha/sutra checks"
    )
    language: Literal["en", "bn", "hi"] = Field(default="bn")


class MobileOnlyRequest(BaseModel):
    mobile_number: str = Field(..., min_length=10, max_length=20)
    mulank: int = Field(default=1, ge=1, le=9)
    bhagyank: int = Field(default=1, ge=1, le=9)
    birth_date: str = Field(default="", description="Optional birth date YYYY-MM-DD for resonance")
    language: Literal["en", "bn", "hi"] = Field(default="bn")


@router.post(
    "/calculate",
    response_model=ApiResponse[NumerologyCalculateResponse],
    summary="Calculate complete Vedic & Chaldean Numerology (Lo Shu Grid, Dasha, Name, Mobile)",
)
async def calculate_numerology_endpoint(
    payload: NumerologyCalculateRequest,
    user: OptionalUser = None,
) -> ApiResponse[NumerologyCalculateResponse]:
    """Calculates end-to-end Numerology report based strictly on client's authoritative resource documents."""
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
        charged, balance = await finalize_feature_charge("numerology", "Numerology", user, cost)
        msg = "Numerology analysis generated successfully."
        if charged > 0:
            msg += f" · {charged} coins deducted (Balance: {balance})"
        return ApiResponse(success=True, data=data, message=msg)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Numerology calculation failed: {str(exc)}",
        ) from exc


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
            birth_date_str=payload.birth_date,
            calling_names_count=payload.calling_names_count,
            language=payload.language,
        )
        return ApiResponse(
            success=True, data=data, message="Name numerology analyzed successfully."
        )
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
            payload.birth_date,
            language=payload.language,
        )
        return ApiResponse(
            success=True, data=data, message="Mobile numerology audited successfully."
        )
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
    summary="Harmonize and correct name spelling to royal Chaldean compounds (19, 23, 37, 41, 46, 55)",
)
def correct_name_endpoint(payload: NameCorrectionRequest) -> ApiResponse[NameCorrectionResponse]:
    """Generates 1-click auspicious spelling alternatives and filters negative syllables."""
    try:
        data = correct_name_spelling(
            payload.name,
            payload.mulank,
            payload.bhagyank,
            payload.target_compound,
            payload.language,
        )
        return ApiResponse(
            success=True, data=data, message="Name spelling harmonized successfully."
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Name correction failed: {str(exc)}",
        ) from exc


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
    """Generates lucky replacement mobile suffixes and non-change remedies per 01/02/03.pdf."""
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
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Compatibility evaluation failed: {str(exc)}",
        ) from exc


@router.post(
    "/pin-audit",
    response_model=ApiResponse[MobilePinAuditResponse],
    summary="Audit an existing 4-digit or 6-digit Mobile / ATM PIN (03.pdf pp.169-174)",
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
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"PIN audit failed: {str(exc)}",
        ) from exc
