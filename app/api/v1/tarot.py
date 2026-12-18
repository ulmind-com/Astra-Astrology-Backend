"""FastAPI router for Tarot Card Reading and Chrono-Astrological Resonance Engine."""

import asyncio
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query, Response, status
from loguru import logger
from pydantic import BaseModel, Field

from app.api.dependencies import CurrentUser, OptionalUser
from app.api.v1.astrology import finalize_feature_charge, prepare_feature_charge
from app.models.tarot_reading import TarotReading
from app.schemas.common import ApiResponse
from app.schemas.tarot import (
    DailyTarotRequest,
    SpreadConfig,
    TarotCardSchema,
    TarotDrawRequest,
    TarotDrawResponse,
    TarotHistoryItem,
    TarotProfileResonanceResponse,
)
from app.services.tarot import (
    draw_tarot_spread,
    get_all_cards,
    get_all_spreads,
    get_card_by_id,
    get_daily_tarot_card,
    get_spread_by_id,
)
from app.services.tarot.engine import resolve_user_cosmic_profile

router = APIRouter(prefix="/tarot", tags=["Tarot"])


@router.get(
    "/deck",
    response_model=ApiResponse[list[TarotCardSchema]],
    summary="Get complete Tarot deck with optional filtering",
)
async def get_deck_endpoint(
    arcana: str | None = Query(default=None, description="Filter by arcana: 'major' or 'minor'"),
    suit: str | None = Query(default=None, description="Filter by suit: 'wands', 'cups', 'swords', 'pentacles'"),
    element: str | None = Query(default=None, description="Filter by element: 'fire', 'water', 'air', 'earth'"),
    yes_no: str | None = Query(default=None, description="Filter by upright polarity: 'yes', 'no', or 'maybe'"),
    q: str | None = Query(default=None, description="Search card name, astrology, graha, or keywords"),
    lang: Literal["en", "bn", "hi"] = Query(default="en", description="Response language: 'en', 'bn', or 'hi'"),
) -> ApiResponse[list[TarotCardSchema]]:
    """Return canonical 78-card Tarot deck."""
    cards = get_all_cards(arcana=arcana, suit=suit, element=element, yes_no=yes_no, q=q, lang=lang)
    return ApiResponse(
        success=True,
        message=f"Retrieved {len(cards)} tarot cards.",
        data=cards,
    )


@router.get(
    "/cards/{card_id}",
    response_model=ApiResponse[TarotCardSchema],
    summary="Get details of a specific Tarot card",
)
async def get_card_endpoint(
    card_id: str,
    lang: Literal["en", "bn", "hi"] = Query(default="en", description="Response language: 'en', 'bn', or 'hi'"),
) -> ApiResponse[TarotCardSchema]:
    """Return card details by unique ID."""
    card = get_card_by_id(card_id, lang=lang)
    if not card:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tarot card with ID '{card_id}' not found.",
        )
    return ApiResponse(
        success=True,
        message="Card retrieved successfully.",
        data=card,
    )


@router.get(
    "/spreads",
    response_model=ApiResponse[list[SpreadConfig]],
    summary="Get all available Tarot spread archetypes",
)
async def get_spreads_endpoint() -> ApiResponse[list[SpreadConfig]]:
    """Return all spread layouts (Daily, Past-Present-Future, Love, Career, Celtic Cross, etc.)."""
    spreads = get_all_spreads()
    return ApiResponse(
        success=True,
        message=f"Retrieved {len(spreads)} tarot spreads.",
        data=spreads,
    )


@router.get(
    "/spreads/{spread_id}",
    response_model=ApiResponse[SpreadConfig],
    summary="Get specific spread configuration by ID",
)
async def get_spread_details_endpoint(spread_id: str) -> ApiResponse[SpreadConfig]:
    """Return detailed spread architecture and position descriptions."""
    spread = get_spread_by_id(spread_id)
    if not spread:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tarot spread with ID '{spread_id}' not found.",
        )
    return ApiResponse(
        success=True,
        message="Spread details retrieved successfully.",
        data=spread,
    )


@router.post(
    "/draw",
    response_model=ApiResponse[TarotDrawResponse],
    summary="Perform a Chrono-Astrological Tarot draw",
)
async def perform_tarot_draw_endpoint(
    payload: TarotDrawRequest,
    user: OptionalUser = None,
) -> ApiResponse[TarotDrawResponse]:
    """Perform an authentic Tarot reading with astrological harmony, elemental dignities, and Vedic remedy."""
    cost = await prepare_feature_charge("tarot", "Tarot Reading", user)
    try:
        effective_payload = payload
        if user is not None and (not payload.user_moon_sign or not payload.active_dasha_lord):
            prof = resolve_user_cosmic_profile(user)
            if prof["has_birth_profile"]:
                effective_payload = payload.model_copy(
                    update={
                        "user_moon_sign": payload.user_moon_sign or prof["moon_sign"],
                        "active_dasha_lord": payload.active_dasha_lord or prof["mahadasha"],
                    }
                )
        reading = draw_tarot_spread(effective_payload)
        await finalize_feature_charge("tarot", "Tarot Reading", user, cost)

        if user is not None:
            try:
                doc = TarotReading(
                    user_id=user.id,
                    draw_id=reading.draw_id,
                    spread_id=reading.spread_id,
                    spread_name=reading.spread_name,
                    category=reading.category,
                    language=reading.language,
                    question=reading.question,
                    user_moon_sign=payload.user_moon_sign,
                    active_dasha_lord=payload.active_dasha_lord,
                    favorable_score=reading.favorable_score,
                    divine_verdict=reading.divine_verdict,
                    predicted_timeframe=reading.predicted_timeframe,
                    auspicious_day=reading.auspicious_day,
                    auspicious_color=reading.auspicious_color,
                    cards_summary=[
                        {
                            "id": c.card.id,
                            "name": c.card.name,
                            "orientation": c.orientation,
                            "position_title": c.position_title,
                        }
                        for c in reading.drawn_cards
                    ],
                    karmic_synthesis=reading.karmic_synthesis,
                    reading_payload=reading.model_dump(),
                )
                await doc.insert()
            except Exception as db_exc:
                logger.warning("tarot history insert skipped: {}", db_exc)

        return ApiResponse(
            success=True,
            message="Tarot draw completed with cosmic harmonic resonance.",
            data=reading,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tarot draw failed: {str(exc)}",
        )


@router.get(
    "/random",
    response_model=ApiResponse[TarotDrawResponse],
    summary="Draw a random single Tarot card (Yes/No & quick guidance)",
)
async def random_tarot_card_endpoint(
    category: Literal["general", "love", "career", "finance", "health", "spiritual"] = Query(default="general"),
    lang: Literal["en", "bn", "hi"] = Query(default="en"),
    question: str | None = Query(default=None, max_length=300),
) -> ApiResponse[TarotDrawResponse]:
    """Quick 1-card Yes/No or random oracle draw."""
    reading = draw_tarot_spread(
        TarotDrawRequest(
            spread_id="daily_guidance",
            category=category,
            language=lang,
            question=question,
        )
    )
    return ApiResponse(
        success=True,
        message="Random Tarot card drawn.",
        data=reading,
    )


@router.post(
    "/daily",
    response_model=ApiResponse[TarotDrawResponse],
    summary="Get daily guidance Tarot card",
)
async def get_daily_tarot_endpoint(
    payload: DailyTarotRequest,
    user: OptionalUser = None,
) -> ApiResponse[TarotDrawResponse]:
    """Get the daily divine Tarot guidance card for today or specified date."""
    try:
        effective_payload = payload
        if user is not None and not payload.moon_sign:
            prof = resolve_user_cosmic_profile(user)
            if prof["has_birth_profile"] and prof["moon_sign"]:
                effective_payload = payload.model_copy(update={"moon_sign": prof["moon_sign"]})
        daily_reading = get_daily_tarot_card(effective_payload)
        return ApiResponse(
            success=True,
            message="Daily Tarot guidance calculated successfully.",
            data=daily_reading,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Daily tarot calculation failed: {str(exc)}",
        )


@router.get(
    "/profile-resonance",
    response_model=ApiResponse[TarotProfileResonanceResponse],
    summary="Resolve signed-in user's Moon Sign & active Mahadasha for auto-attunement",
)
async def get_profile_resonance_endpoint(
    user: OptionalUser = None,
) -> ApiResponse[TarotProfileResonanceResponse]:
    """Return user's computed Moon Sign & active Vimshottari Mahadasha from saved BirthDetails."""
    prof = resolve_user_cosmic_profile(user)
    return ApiResponse(
        success=True,
        message="Cosmic resonance resolved.",
        data=TarotProfileResonanceResponse(**prof),
    )


class TarotPdfRequest(BaseModel):
    draw_data: dict[str, Any] | None = None
    draw_request: TarotDrawRequest | None = None
    subject_name: str = Field(default="Seeker", max_length=80)
    language: Literal["en", "bn", "hi"] = "en"


@router.post(
    "/pdf",
    response_class=Response,
    summary="Generate complete A4 Tarot Spread & Remedial PDF Dossier",
)
async def generate_tarot_pdf_endpoint(
    payload: TarotPdfRequest,
    user: OptionalUser = None,
) -> Response:
    from app.services.report_store.pdf_helpers import pdf_response
    from app.services.report_store.tarot_pdf import generate_tarot_pdf

    data = payload.draw_data
    if data is None and payload.draw_request is not None:
        req = payload.draw_request.model_copy(update={"language": payload.language})
        data = draw_tarot_spread(req).model_dump(mode="json")
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Draw cards first or provide tarot draw_request.",
        )
    subj = payload.subject_name or (getattr(user, "full_name", None) if user else None) or "Seeker"
    pdf_bytes = await asyncio.to_thread(
        generate_tarot_pdf, data, subject_name=subj, lang=payload.language
    )
    return pdf_response(pdf_bytes, "Tarot", subj)


@router.get(
    "/history",
    response_model=ApiResponse[list[TarotHistoryItem]],
    summary="Get authenticated user's saved Tarot journal history",
)
async def get_tarot_history_endpoint(
    user: CurrentUser,
    limit: int = Query(default=20, ge=1, le=50),
) -> ApiResponse[list[TarotHistoryItem]]:
    """Return user's past Tarot draws newest-first."""
    try:
        rows = (
            await TarotReading.find(TarotReading.user_id == user.id)
            .sort(-TarotReading.created_at)
            .limit(limit)
            .to_list()
        )
        items = [
            TarotHistoryItem(
                draw_id=r.draw_id,
                spread_id=r.spread_id,
                spread_name=r.spread_name,
                category=r.category,
                language=r.language,
                question=r.question,
                favorable_score=r.favorable_score,
                divine_verdict=r.divine_verdict,
                predicted_timeframe=r.predicted_timeframe,
                auspicious_day=r.auspicious_day,
                cards_summary=r.cards_summary,
                karmic_synthesis=r.karmic_synthesis,
                created_at=r.created_at.isoformat(),
                reading_payload=r.reading_payload,
            )
            for r in rows
        ]
        return ApiResponse(success=True, message="Tarot history retrieved.", data=items)
    except Exception as exc:
        logger.warning("tarot history query failed: {}", exc)
        return ApiResponse(success=True, message="Tarot history retrieved.", data=[])


@router.delete(
    "/history/{draw_id}",
    response_model=ApiResponse[dict[str, bool]],
    summary="Delete a saved Tarot reading from user's journal",
)
async def delete_tarot_history_endpoint(
    draw_id: str,
    user: CurrentUser,
) -> ApiResponse[dict[str, bool]]:
    """Delete a specific saved Tarot reading owned by the user."""
    doc = await TarotReading.find_one(
        TarotReading.user_id == user.id, TarotReading.draw_id == draw_id
    )
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved Tarot reading not found.",
        )
    await doc.delete()
    return ApiResponse(success=True, message="Reading deleted.", data={"deleted": True})
