"""FastAPI router for 16-Zone, 32-Pada Vastu Shastra endpoints."""

from typing import Any, Literal

import asyncio
from fastapi import APIRouter, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from app.api.dependencies import OptionalUser
from app.api.v1.astrology import finalize_feature_charge, prepare_feature_charge
from app.core import cache_keys
from app.core.redis import cached_fetch
from app.schemas.astrology import KundliCalculateRequest
from app.schemas.common import ApiResponse
from app.schemas.vastu import (
    AstroVastuChartResponse,
    AstroVastuRule,
    AyadiCalculationRequest,
    AyadiCalculationResponse,
    CompassCategory,
    CompassCategoryAnalysis,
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
from app.services.astrology import vastu_astro, vastu_audit, vastu_compass, vastu_mandala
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
        audit_key = cache_keys.vastu_audit_cache_key(payload)
        data = await cached_fetch(
            audit_key,
            lambda: asyncio.to_thread(
                perform_vastu_audit,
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
            ),
            ttl_seconds=0,
            l1_ttl_seconds=120,
            use_l2=False,
            model_cls=VastuAuditResponse,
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


_PUBLIC_CATALOG_CACHE_CONTROL = "public, max-age=3600, s-maxage=86400"


@router.get(
    "/compass/padas",
    response_model=ApiResponse[list[PadaInfo]],
    summary="Get all 32 Padas overview with deities and degree ranges",
)
def get_all_padas_endpoint(
    response: Response, language: Lang = LANG_QUERY
) -> ApiResponse[list[PadaInfo]]:
    """Returns all 32 padas across North, East, South, and West quadrants."""
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
    padas = vastu_audit.all_padas(language)
    return ApiResponse(success=True, data=padas, message="All 32 padas retrieved.")


@router.get(
    "/zones",
    response_model=ApiResponse[list[VastuZoneInfo]],
    summary="Get all 16 Directional Zones with Elements, Doshas, Organs, Placements & Colors",
)
def get_all_zones_endpoint(
    response: Response, language: Lang = LANG_QUERY
) -> ApiResponse[list[VastuZoneInfo]]:
    """Returns all 16 directional zones derived from client's 115-page a0df3a72402320df.pdf and Deepak Rajput manual."""
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
    zones = vastu_audit.all_zones(language)
    return ApiResponse(success=True, data=zones, message="All 16 zones retrieved.")


@router.get(
    "/remedies",
    response_model=ApiResponse[list[VastuRemedyItem]],
    summary="Get 120 Miraculous Remedies catalog (non-demolition solutions)",
)
def get_vastu_remedies_endpoint(
    response: Response,
    category: str | None = Query(default=None, description="Optional category filter"),
    zone: str | None = Query(default=None, description="Optional 16-zone code filter, e.g. NE"),
    language: Lang = LANG_QUERY,
) -> ApiResponse[list[VastuRemedyItem]]:
    """Curated remedies plus every tip of the client's 120 Vastu Tips document (6ab2d85272f5ea7e.pdf)."""
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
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
def get_medical_vastu_endpoint(
    response: Response, language: Lang = LANG_QUERY
) -> ApiResponse[list[MedicalVastuItem]]:
    """Returns organ, disease, and elemental imbalance associations from client's 115-page medical Vastu manual."""
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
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
    response: Response,
    planet_id: str | None = Query(
        default=None, description="Optional planet filter (e.g. 'sun', 'jupiter', 'rahu')"
    ),
    language: Lang = LANG_QUERY,
) -> ApiResponse[list[AstroVastuRule]]:
    """Returns Astro-Vastu rules linking personal birth chart dasha to property directions."""
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
    data = vastu_audit.astrovastu_rules(planet_id, language)
    return ApiResponse(
        success=True, data=data, message="Astro-Vastu guidelines retrieved successfully."
    )


@router.post(
    "/astrovastu/chart",
    response_model=ApiResponse[AstroVastuChartResponse],
    summary="AstroVastu from the owner's birth chart: element balance, zones to boost, running dasha rules",
)
async def astrovastu_chart_endpoint(
    payload: KundliCalculateRequest, language: Lang = LANG_QUERY
) -> ApiResponse[AstroVastuChartResponse]:
    """Element percentages from the birth chart (Advanced Vastu, Deepak Rajput) and the dasha lords' Vastu rules."""
    try:
        key = f"av:{cache_keys.kundli_cache_key(payload)}:{language}"
        data = await cached_fetch(
            key,
            lambda: asyncio.to_thread(vastu_astro.analyse, payload, language),
            ttl_seconds=0,
            l1_ttl_seconds=120,
            use_l2=False,
            model_cls=AstroVastuChartResponse,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=f"AstroVastu failed: {exc}"
        ) from exc
    return ApiResponse(success=True, data=data, message="AstroVastu chart analysis completed.")


@router.get(
    "/devtas",
    response_model=ApiResponse[list[DevtaInfo]],
    summary="Get all 45 Energy Fields (Devtas) of Vastu Purusha Mandala",
)
def get_devtas_mandala_endpoint(
    response: Response, language: Lang = LANG_QUERY
) -> ApiResponse[list[DevtaInfo]]:
    """Returns all 45 Devtas (Center Brahma + 4 Inner + 8 Intermediate + 32 Outer Padas) localized cleanly."""
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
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
def get_vastu_therapies_endpoint(
    response: Response,
    language: Lang = LANG_QUERY,
) -> ApiResponse[list[VastuTherapyItem]]:
    """Returns all 15 non-demolition therapy modes (Dhatu helix grid, Ratnadeep 9-gems, 3 Nadis, etc.)."""
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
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
def get_vastu_goals_endpoint(
    response: Response, language: Lang = LANG_QUERY
) -> ApiResponse[list[VastuGoalChecklist]]:
    """Returns goal-specific directional investigation checklists from client's 115-page manual."""
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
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
def get_vastu_plot_guide_endpoint(
    response: Response,
    language: Lang = LANG_QUERY,
) -> ApiResponse[list[VastuPlotGuideItem]]:
    """Returns classical slope declivity, Gajaprishta/Kurmaprishta, Veedhi Shoola and 16 Vedha guidelines."""
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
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
        bundle["medical"] = [
            m.model_dump(mode="json") for m in vastu_audit.medical_catalog(payload.language)
        ]
    if payload.devtas:
        bundle["devtas"] = payload.devtas
    else:
        bundle["devtas"] = [
            d.model_dump(mode="json") for d in vastu_mandala.get_devtas_mandala(payload.language)
        ]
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


# ---------------------------------------------------------------------- live compass categories


@router.get(
    "/compass/categories",
    response_model=ApiResponse[list[CompassCategory]],
    summary="Live compass categories with their best, good and avoid zones (free)",
)
async def compass_categories_endpoint(
    response: Response,
    language: Lang = LANG_QUERY,
) -> ApiResponse[list[CompassCategory]]:
    response.headers["Cache-Control"] = _PUBLIC_CATALOG_CACHE_CONTROL
    data = [CompassCategory(**c) for c in vastu_compass.list_categories(language)]
    return ApiResponse(success=True, data=data, message=f"{len(data)} compass categories.")


def _compass_unlock_key(user_id: Any) -> str:
    """One charge unlocks every category's zone reading until midnight IST."""
    from datetime import UTC, datetime, timedelta

    ist_day = (datetime.now(UTC) + timedelta(hours=5, minutes=30)).date().isoformat()
    return f"feature:vastu_compass_unlock:{user_id}:{ist_day}"


@router.get(
    "/compass/categories/{slug}",
    response_model=ApiResponse[CompassCategoryAnalysis],
    summary="16-zone reading of one compass category (coins, once per day)",
)
async def compass_category_analysis_endpoint(
    slug: str,
    language: Lang = LANG_QUERY,
    user: OptionalUser = None,
) -> ApiResponse[CompassCategoryAnalysis]:
    from app.core.exceptions import NotFoundError
    from app.services import feature_billing
    from app.services import wallet as wallet_service

    data = vastu_compass.category_analysis(slug, language)
    if data is None:
        raise NotFoundError(
            f"Unknown compass category: {slug}", error_code="compass_category_not_found"
        )

    feature_name = "Vastu Compass Zone Analysis"
    paid_today = False
    if user is not None:
        paid_today = (
            await wallet_service._existing_transaction(_compass_unlock_key(user.id)) is not None
        )

    cost = 0 if paid_today else await prepare_feature_charge("vastu_compass", feature_name, user)
    charged = 0
    msg = "Compass zone analysis."
    if cost > 0:
        assert user is not None
        balance = await feature_billing.debit_feature(
            feature_name=feature_name,
            user_id=user.id,
            cost=cost,
            idempotency_key=_compass_unlock_key(user.id),
        )
        charged = cost
        msg += f" · {cost} coins deducted, unlocked for today (Balance: {balance})"
    return ApiResponse(
        success=True,
        data=CompassCategoryAnalysis(**data, unlock_coins=cost, coins_charged=charged),
        message=msg,
    )
