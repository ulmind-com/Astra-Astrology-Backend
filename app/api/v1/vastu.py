"""FastAPI router for 16-Zone, 32-Pada Vastu Shastra endpoints."""

from typing import Any, Literal

import asyncio
from fastapi import APIRouter, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from app.api.dependencies import OptionalUser
from app.api.v1.astrology import finalize_feature_charge, prepare_feature_charge
from app.schemas.astrology import KundliCalculateRequest
from app.schemas.common import ApiResponse
from app.schemas.vastu import (
    AstroVastuChartResponse,
    AstroVastuRule,
    AyadiCalculationRequest,
    AyadiCalculationResponse,
    DevtaInfo,
    GramarambhaRequest,
    GramarambhaResponse,
    MedicalVastuItem,
    PadaInfo,
    VastuAuditRequest,
    VastuAuditResponse,
    VastuGoalChecklist,
    VastuPlotGuideItem,
    VastuRemedyItem,
    VastuTherapyItem,
    VastuZoneInfo,
)
from app.services.astrology import vastu_astro, vastu_audit, vastu_mandala
from app.services.astrology.vastu_engine import calculate_ayadi_shadvarga, perform_vastu_audit

router = APIRouter(prefix="/vastu", tags=["Vastu Shastra"])

Lang = Literal["en", "bn", "hi"]
LANG_QUERY = Query(default="bn", description="Response language: en, bn or hi")


@router.post(
    "/audit",
    response_model=ApiResponse[VastuAuditResponse],
    summary="Perform complete 360° Vastu Audit (32-Pada Entrance + 20+ Room Placements)",
)
async def audit_vastu_endpoint(
    payload: VastuAuditRequest,
    user: OptionalUser = None,
) -> ApiResponse[VastuAuditResponse]:
    """Audits property entrance and room placements based strictly on 374-page Rahul Pandat Vastu documents."""
    cost = await prepare_feature_charge("vastu", "Vastu Audit", user)
    try:
        data = perform_vastu_audit(
            main_entrance_degree=payload.main_entrance_degree,
            placements=payload.placements,
            property_type=payload.property_type,
            language=payload.language,
            cuts=payload.cuts,
            centre_open=payload.centre_open,
            extensions=payload.extensions,
            focus_goal=payload.focus_goal,
            zone_colors=payload.zone_colors,
            plot_shape=payload.plot_shape,
            plot_slope=payload.plot_slope,
        )
        charged, balance = await finalize_feature_charge("vastu", "Vastu Audit", user, cost)
        msg = "Vastu audit executed successfully."
        if charged > 0:
            msg += f" · {charged} coins deducted (Balance: {balance})"
        return ApiResponse(success=True, data=data, message=msg)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Vastu audit failed: {str(exc)}",
        ) from exc


@router.get(
    "/compass/resolve",
    response_model=ApiResponse[PadaInfo],
    summary="Resolve any compass degree (0-359.99°) to exact 32-Pada deity & life effects",
)
def resolve_compass_degree_endpoint(
    degree: float = Query(..., ge=0.0, lt=360.0, description="Compass degree 0-359.99"),
    language: Lang = LANG_QUERY,
) -> ApiResponse[PadaInfo]:
    """Finds exact Pada (1-32) and deity for any compass degree with N5 centered at 0° North."""
    pada = vastu_audit.resolve_pada(degree, language)
    return ApiResponse(success=True, data=pada, message="Pada resolved successfully.")


@router.get(
    "/compass/padas",
    response_model=ApiResponse[list[PadaInfo]],
    summary="Get all 32 Padas overview with deities and degree ranges",
)
def get_all_padas_endpoint(language: Lang = LANG_QUERY) -> ApiResponse[list[PadaInfo]]:
    """Returns all 32 padas across North, East, South, and West quadrants."""
    padas = vastu_audit.all_padas(language)
    return ApiResponse(success=True, data=padas, message="All 32 padas retrieved.")


@router.get(
    "/zones",
    response_model=ApiResponse[list[VastuZoneInfo]],
    summary="Get all 16 Directional Zones with Elements, Doshas, Organs, Placements & Colors",
)
def get_all_zones_endpoint(language: Lang = LANG_QUERY) -> ApiResponse[list[VastuZoneInfo]]:
    """Returns all 16 directional zones derived from client's 115-page a0df3a72402320df.pdf and Deepak Rajput manual."""
    zones = vastu_audit.all_zones(language)
    return ApiResponse(success=True, data=zones, message="All 16 zones retrieved.")


@router.get(
    "/remedies",
    response_model=ApiResponse[list[VastuRemedyItem]],
    summary="Get 120 Miraculous Remedies catalog (non-demolition solutions)",
)
def get_vastu_remedies_endpoint(
    category: str | None = Query(default=None, description="Optional category filter"),
    zone: str | None = Query(default=None, description="Optional 16-zone code filter, e.g. NE"),
    language: Lang = LANG_QUERY,
) -> ApiResponse[list[VastuRemedyItem]]:
    """Curated remedies plus every tip of the client's 120 Vastu Tips document (6ab2d85272f5ea7e.pdf)."""
    remedies = vastu_audit.all_remedies(category, zone, language)
    return ApiResponse(success=True, data=remedies, message="Remedies retrieved successfully.")


@router.post(
    "/ayadi",
    response_model=ApiResponse[AyadiCalculationResponse],
    summary="Calculate Classical Ayadi Shadvarga parameters (Aaya, Dhana, Rina, Longevity, Nakshatra)",
)
def calculate_ayadi_endpoint(
    payload: AyadiCalculationRequest,
) -> ApiResponse[AyadiCalculationResponse]:
    """Computes Vedic Aaya, income-to-debt ratio, and structure longevity based on plot dimensions."""
    data = calculate_ayadi_shadvarga(
        length=payload.length,
        width=payload.width,
        unit=payload.unit,
        language=payload.language,
        owner_nakshatra=payload.owner_nakshatra,
    )
    return ApiResponse(success=True, data=data, message="Ayadi calculation completed successfully.")


@router.get(
    "/medical",
    response_model=ApiResponse[list[MedicalVastuItem]],
    summary="Get Medical Vastu and pathology diagnostics catalog",
)
def get_medical_vastu_endpoint(language: Lang = LANG_QUERY) -> ApiResponse[list[MedicalVastuItem]]:
    """Returns organ, disease, and elemental imbalance associations from client's 115-page medical Vastu manual."""
    data = vastu_audit.medical_catalog(language)
    return ApiResponse(
        success=True, data=data, message="Medical Vastu catalog retrieved successfully."
    )


@router.get(
    "/astrovastu",
    response_model=ApiResponse[list[AstroVastuRule]],
    summary="Get Astro-Vastu planetary activation rules and directional guidelines",
)
def get_astrovastu_endpoint(
    planet_id: str | None = Query(
        default=None, description="Optional planet filter (e.g. 'sun', 'jupiter', 'rahu')"
    ),
    language: Lang = LANG_QUERY,
) -> ApiResponse[list[AstroVastuRule]]:
    """Returns Astro-Vastu rules linking personal birth chart dasha to property directions."""
    data = vastu_audit.astrovastu_rules(planet_id, language)
    return ApiResponse(
        success=True, data=data, message="Astro-Vastu guidelines retrieved successfully."
    )


@router.post(
    "/astrovastu/chart",
    response_model=ApiResponse[AstroVastuChartResponse],
    summary="AstroVastu from the owner's birth chart: element balance, zones to boost, running dasha rules",
)
def astrovastu_chart_endpoint(
    payload: KundliCalculateRequest, language: Lang = LANG_QUERY
) -> ApiResponse[AstroVastuChartResponse]:
    """Element percentages from the birth chart (Advanced Vastu, Deepak Rajput) and the dasha lords' Vastu rules."""
    try:
        data = vastu_astro.analyse(payload, language)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"AstroVastu failed: {exc}") from exc
    return ApiResponse(success=True, data=data, message="AstroVastu chart analysis completed.")


@router.get(
    "/devtas",
    response_model=ApiResponse[list[DevtaInfo]],
    summary="Get all 45 Energy Fields (Devtas) of Vastu Purusha Mandala",
)
def get_devtas_mandala_endpoint(language: Lang = LANG_QUERY) -> ApiResponse[list[DevtaInfo]]:
    """Returns all 45 Devtas (Center Brahma + 4 Inner + 8 Intermediate + 32 Outer Padas) localized cleanly."""
    data = vastu_mandala.get_devtas_mandala(language)
    return ApiResponse(success=True, data=data, message="All 45 Vastu Mandala Devtas retrieved.")


@router.post(
    "/gramarambha",
    response_model=ApiResponse[GramarambhaResponse],
    summary="Calculate Classical Gramarambha city/town compatibility with resident name",
)
def calculate_gramarambha_endpoint(
    payload: GramarambhaRequest,
) -> ApiResponse[GramarambhaResponse]:
    """Computes city-to-owner Vastu harmony via Kakini, Muhurta Chintamani and Vastu Pradeepa."""
    data = vastu_mandala.calculate_gramarambha(
        person_name=payload.person_name,
        city_name=payload.city_name,
        language=payload.language,
    )
    return ApiResponse(success=True, data=data, message="Gramarambha city compatibility computed.")


@router.get(
    "/therapies",
    response_model=ApiResponse[list[VastuTherapyItem]],
    summary="Get 15 Deepak Rajput Vastu Remedy Therapies & 3 Nadis (Ida, Pingala, Sushumna)",
)
def get_vastu_therapies_endpoint(language: Lang = LANG_QUERY) -> ApiResponse[list[VastuTherapyItem]]:
    """Returns all 15 non-demolition therapy modes (Dhatu helix grid, Ratnadeep 9-gems, 3 Nadis, etc.)."""
    return ApiResponse(
        success=True,
        data=vastu_mandala.get_therapies_catalog(language),
        message="15 Vastu therapies retrieved.",
    )


@router.get(
    "/goals",
    response_model=ApiResponse[list[VastuGoalChecklist]],
    summary="Get 8 Career & Life Goal Vastu Investigation Checklists (incl. Age 40+ Marmasthan)",
)
def get_vastu_goals_endpoint(language: Lang = LANG_QUERY) -> ApiResponse[list[VastuGoalChecklist]]:
    """Returns goal-specific directional investigation checklists from client's 115-page manual."""
    return ApiResponse(
        success=True,
        data=vastu_mandala.get_goal_checklists(language),
        message="Goal checklists retrieved.",
    )


@router.get(
    "/plot-guide",
    response_model=ApiResponse[list[VastuPlotGuideItem]],
    summary="Get Essentials of Vastu Plot Slope, Veedhi Shoola & Door Vedha Guide",
)
def get_vastu_plot_guide_endpoint(language: Lang = LANG_QUERY) -> ApiResponse[list[VastuPlotGuideItem]]:
    """Returns classical slope declivity, Gajaprishta/Kurmaprishta, Veedhi Shoola and 16 Vedha guidelines."""
    return ApiResponse(
        success=True,
        data=vastu_mandala.get_plot_vedha_guide(language),
        message="Plot slope & Veedhi Shoola guide retrieved.",
    )


class VastuPdfRequest(BaseModel):
    audit_request: VastuAuditRequest | None = None
    audit: dict[str, Any] | None = None
    ayadi_request: AyadiCalculationRequest | None = None
    ayadi: dict[str, Any] | None = None
    astrovastu: dict[str, Any] | None = None
    gramarambha: dict[str, Any] | None = None
    medical: list[dict[str, Any]] | None = None
    devtas: list[dict[str, Any]] | None = None
    remedies: list[dict[str, Any]] | None = None
    subject_name: str = Field(default="Property Owner", max_length=100)
    language: Lang = "en"


@router.post(
    "/pdf",
    response_class=Response,
    summary="Generate complete A4 MahaVastu, Ayadi & Remedies PDF Dossier",
)
async def generate_vastu_pdf_endpoint(
    payload: VastuPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.pdf_helpers import pdf_response
    from app.services.report_store.vastu_pdf import generate_vastu_pdf

    bundle: dict[str, Any] = {}
    if payload.audit_request is not None:
        req = payload.audit_request.model_copy(update={"language": payload.language})
        bundle["audit"] = perform_vastu_audit(
            main_entrance_degree=req.main_entrance_degree,
            placements=req.placements,
            property_type=req.property_type,
            language=req.language,
            cuts=req.cuts,
            centre_open=req.centre_open,
            extensions=req.extensions,
            focus_goal=req.focus_goal,
            zone_colors=req.zone_colors,
            plot_shape=req.plot_shape,
            plot_slope=req.plot_slope,
        ).model_dump(mode="json")
        bundle["main_entrance_degree"] = req.main_entrance_degree
        bundle["property_type"] = req.property_type
    elif payload.audit:
        bundle["audit"] = payload.audit

    if payload.ayadi_request is not None:
        areq = payload.ayadi_request.model_copy(update={"language": payload.language})
        bundle["ayadi"] = calculate_ayadi_shadvarga(
            length=areq.length,
            width=areq.width,
            unit=areq.unit,
            language=areq.language,
            owner_nakshatra=areq.owner_nakshatra,
        ).model_dump(mode="json")
    elif payload.ayadi:
        bundle["ayadi"] = payload.ayadi

    if payload.astrovastu:
        bundle["astrovastu"] = payload.astrovastu
    if payload.gramarambha:
        bundle["gramarambha"] = payload.gramarambha
    if payload.medical:
        bundle["medical"] = payload.medical
    else:
        bundle["medical"] = [m.model_dump(mode="json") for m in vastu_audit.medical_catalog(payload.language)]
    if payload.devtas:
        bundle["devtas"] = payload.devtas
    else:
        bundle["devtas"] = [d.model_dump(mode="json") for d in vastu_mandala.get_devtas_mandala(payload.language)]
    if payload.remedies:
        bundle["remedies"] = payload.remedies

    if not any(bundle.get(k) for k in ("audit", "ayadi", "astrovastu", "gramarambha")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide Vastu audit, Ayadi, AstroVastu, or Gramarambha data to generate PDF.",
        )

    pdf_bytes = await asyncio.to_thread(
        generate_vastu_pdf, bundle, subject_name=payload.subject_name, lang=payload.language
    )
    return pdf_response(pdf_bytes, "Vastu", payload.subject_name)
