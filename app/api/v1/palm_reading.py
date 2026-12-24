"""Palm reading endpoints.

The order of operations is deliberate and matters for fairness: the photo is
scanned *before* any coins are taken, and a scan that fails the quality gates costs
nothing. Charging for a reading the system then refuses to give would be the
easiest way to lose a user's trust, and the hardest to argue with.
"""

from __future__ import annotations

import asyncio
import base64
import re
from typing import Any, Literal

from beanie import PydanticObjectId
from fastapi import APIRouter, Query, Request, Response
from loguru import logger
from pydantic import BaseModel, Field
from typing import Annotated

from app.api.dependencies import AdminUser, CurrentUser, OptionalUser
from app.core.exceptions import BadRequestError, NotFoundError, ServiceUnavailableError
from app.core.pagination import Keyset, PageQuery, keyset_page
from app.data.palm_i18n import add_palm_translations, localize_section
from app.models.palm_reading import (
    Condition,
    FEATURE_LABELS,
    PalmFeature,
    PalmReading,
    PalmRule,
    Requirement,
    UNAVAILABLE_REASONS,
)
from app.schemas.common import ApiResponse
from app.schemas.palm_reading import (
    CreaseOut,
    DualHandMatchRequest,
    DualHandMatchResponse,
    HeightPredictionRequest,
    HeightReverseCheckRequest,
    PalmReadingAvailability,
    PalmReadingOut,
    PalmRuleCreate,
    PalmRuleOut,
    PalmRuleUpdate,
    PalmScanResponse,
    QualityCheckOut,
    ReadingSectionOut,
    SkippedFeatureOut,
)
from app.services import palm_reading as palm_service
from app.services.palm_cv.dual_hand import calculate_dual_hand_synastry
from app.services.palm_cv.height_predictor import (
    build_reference_chart,
    expected_hand_length_from_height,
    normalize_gender,
    parse_safe_hand_length_cm,
    parse_safe_sample_count,
    predict_height_from_hand,
)
from app.services.palm_cv.reference_calibrator import normalize_reference_mode
from app.services.palm_cv.timeline_1year import get_palm_timeline_for_age

router = APIRouter(prefix="/palm-reading", tags=["palm-reading"])
admin_router = APIRouter(prefix="/admin/palm-reading", tags=["admin: palm-reading"])

#: Stated on the availability endpoint so the app can tell the user what makes a
#: readable photo before they take one, rather than after it is rejected.
PHOTO_GUIDANCE = [
    "Open your palm fully and hold it flat, facing the camera.",
    "Point your fingers towards the top of the frame.",
    "Fill most of the frame with your palm.",
    "Use even, indirect light. Avoid direct sun and camera flash, which flatten the lines.",
    "Hold steady until the camera has focused.",
]


def _section_out(section: Any) -> ReadingSectionOut:
    """One finding with its Bengali and Hindi wording beside the English."""
    out = ReadingSectionOut(**section.model_dump())
    for lang in ("bn", "hi"):
        out.translations[lang] = localize_section(out.model_dump(exclude={"translations"}), lang)
    out.source = localize_section(out.model_dump(exclude={"translations"}), "en")["source"]
    return out


def _translated[Shape: (PalmScanResponse, PalmReadingOut)](shape: Shape) -> Shape:
    """The same response with Bengali and Hindi beside every English text."""
    return type(shape)(**add_palm_translations(shape.model_dump()))


def _reading_out(reading: PalmReading) -> PalmReadingOut:
    out = PalmReadingOut(
        id=str(reading.id),
        hand=reading.hand,
        hand_type=reading.hand_type,
        sections=[_section_out(s) for s in reading.sections],
        skipped=[SkippedFeatureOut(**s.model_dump()) for s in reading.skipped],
        landmarks_3d=reading.landmarks_3d,
        world_landmarks_mm=reading.world_landmarks_mm,
        mount_elevations_3d=reading.mount_elevations_3d,
        palm_cup_depth_mm=reading.palm_cup_depth_mm,
        finger_flexibility_3d=reading.finger_flexibility_3d,
        finger_inclinations_3d=reading.finger_inclinations_3d,
        secondary_lines=getattr(reading, "secondary_lines", {}),
        sacred_marks=getattr(reading, "sacred_marks", []),
        timeline=getattr(reading, "timeline", []),
        skin_vitality=getattr(reading, "skin_vitality", {}),
        karmic_summary=getattr(reading, "karmic_summary", {}),
        dermatoglyphic_loops=getattr(reading, "dermatoglyphic_loops", []),
        marriage_patterns=getattr(reading, "marriage_patterns", []),
        temperament_archetype=getattr(reading, "temperament_archetype", {}),
        medical_constitution=getattr(reading, "medical_constitution", {}),
        kundli_palm_sync=getattr(reading, "kundli_palm_sync", {}),
        fingers_thumb_analysis=getattr(reading, "fingers_thumb_analysis", {}),
        timeline_1year_summary=getattr(reading, "timeline_1year_summary", {}),
        dual_hand_synastry=getattr(reading, "dual_hand_synastry", {}),
        name_vibration_insight=getattr(reading, "name_vibration_insight", {}) or {},
        height_prediction=getattr(reading, "height_prediction", {}) or {},
        foreign_travel=getattr(reading, "foreign_travel", {}) or {},
        overlay_image=reading.overlay_image,
        coins_charged=reading.coins_charged,
        quality_score=reading.quality_score,
        warnings=reading.warnings,
        created_at=reading.created_at,
    )
    return _translated(out)


def _safe_float(raw: Any, default: float) -> float:
    try:
        val = float(raw)
        return val if val == val and abs(val) != float("inf") else default
    except (TypeError, ValueError):
        return default


def _birth_certainty(sent: Any) -> dict[str, bool]:
    """Whether the birth time and place came from the user or are our defaults.

    The rising sign depends on both, so results that need it are withheld rather
    than worked out for noon in Kolkata.
    """

    def said_no(key: str) -> bool:
        value = sent.get(key)
        return value is False or str(value).strip().lower() in ("false", "0", "no")

    return {
        "birth_time_known": bool(sent.get("birth_time")) and not said_no("birth_time_known"),
        "birth_place_known": sent.get("latitude") not in (None, "")
        and sent.get("longitude") not in (None, "")
        and not said_no("birth_place_known"),
    }


async def _read_image_payload(request: Request) -> tuple[bytes, dict | None]:
    """Accept the image and optional birth details as multipart, JSON base64, or raw body."""
    content_type = request.headers.get("content-type", "")
    birth_details: dict | None = None

    if "multipart/form-data" in content_type:
        form = await request.form()
        field = form.get("file") or form.get("image")
        if form.get("birth_date"):
            birth_details = {
                "birth_date": str(form.get("birth_date")),
                "birth_time": str(form.get("birth_time") or "12:00"),
                "latitude": _safe_float(form.get("latitude"), 22.5726),
                "longitude": _safe_float(form.get("longitude"), 88.3639),
                "timezone_offset": _safe_float(form.get("timezone_offset"), 5.5),
                **_birth_certainty(form),
            }
        if form.get("name"):
            cleaned_name = str(form.get("name")).strip()
            if cleaned_name:
                if not birth_details:
                    birth_details = {}
                birth_details["name"] = cleaned_name
        if form.get("language"):
            if not birth_details:
                birth_details = {}
            birth_details["language"] = str(form.get("language"))
        if form.get("gender"):
            if not birth_details:
                birth_details = {}
            birth_details["gender"] = str(form.get("gender"))
        if form.get("hand_length_cm"):
            parsed_cm = parse_safe_hand_length_cm(form.get("hand_length_cm"))
            if parsed_cm is not None:
                if not birth_details:
                    birth_details = {}
                birth_details["hand_length_cm"] = parsed_cm
        if form.get("burst_hand_length_cm"):
            parsed_burst = parse_safe_hand_length_cm(form.get("burst_hand_length_cm"))
            if parsed_burst is not None:
                if not birth_details:
                    birth_details = {}
                birth_details["burst_hand_length_cm"] = parsed_burst
        if form.get("burst_sample_count"):
            parsed_count = parse_safe_sample_count(form.get("burst_sample_count"))
            if parsed_count is not None:
                if not birth_details:
                    birth_details = {}
                birth_details["burst_sample_count"] = parsed_count
        if form.get("measurement_source"):
            if not birth_details:
                birth_details = {}
            birth_details["measurement_source"] = str(form.get("measurement_source")).strip()
        if form.get("reference_object"):
            if not birth_details:
                birth_details = {}
            birth_details["reference_object"] = normalize_reference_mode(
                str(form.get("reference_object"))
            )
        if field is not None and hasattr(field, "read"):
            data = await field.read()  # type: ignore[union-attr]
            return data, birth_details
        if isinstance(field, str):
            value = field.split(",", 1)[1] if "," in field else field
            try:
                return base64.b64decode(value), birth_details
            except Exception:
                raise BadRequestError("That image could not be decoded.", error_code="invalid_base64")
        raise BadRequestError("No image was included.", error_code="missing_image")

    if "application/json" in content_type:
        try:
            body = await request.json()
        except Exception:
            raise BadRequestError("The request body was not valid JSON.", error_code="invalid_json")
        value = body.get("image") or body.get("image_base64")
        if body.get("birth_details") and isinstance(body.get("birth_details"), dict):
            birth_details = dict(body.get("birth_details"))
            if birth_details.get("birth_date"):
                birth_details |= {
                    "birth_time": str(birth_details.get("birth_time") or "12:00"),
                    "latitude": _safe_float(birth_details.get("latitude"), 22.5726),
                    "longitude": _safe_float(birth_details.get("longitude"), 88.3639),
                    "timezone_offset": _safe_float(birth_details.get("timezone_offset"), 5.5),
                    **_birth_certainty(birth_details),
                }
        elif body.get("birth_date"):
            birth_details = {
                "birth_date": str(body.get("birth_date")),
                "birth_time": str(body.get("birth_time") or "12:00"),
                "latitude": _safe_float(body.get("latitude"), 22.5726),
                "longitude": _safe_float(body.get("longitude"), 88.3639),
                "timezone_offset": _safe_float(body.get("timezone_offset"), 5.5),
                **_birth_certainty(body),
            }
        has_meta = (
            body.get("name")
            or body.get("language")
            or body.get("gender")
            or body.get("hand_length_cm") is not None
            or body.get("burst_hand_length_cm") is not None
            or body.get("burst_sample_count") is not None
            or body.get("measurement_source")
            or body.get("reference_object")
        )
        if has_meta:
            if not birth_details:
                birth_details = {}
            if body.get("name") and not birth_details.get("name"):
                cleaned_name = str(body.get("name")).strip()
                if cleaned_name:
                    birth_details["name"] = cleaned_name
            if body.get("language") and not birth_details.get("language"):
                birth_details["language"] = str(body.get("language"))
            if body.get("gender") and not birth_details.get("gender"):
                birth_details["gender"] = str(body.get("gender"))
            if body.get("hand_length_cm") is not None and birth_details.get("hand_length_cm") is None:
                parsed_cm = parse_safe_hand_length_cm(body.get("hand_length_cm"))
                if parsed_cm is not None:
                    birth_details["hand_length_cm"] = parsed_cm
            if (
                body.get("burst_hand_length_cm") is not None
                and birth_details.get("burst_hand_length_cm") is None
            ):
                parsed_burst = parse_safe_hand_length_cm(body.get("burst_hand_length_cm"))
                if parsed_burst is not None:
                    birth_details["burst_hand_length_cm"] = parsed_burst
            if (
                body.get("burst_sample_count") is not None
                and birth_details.get("burst_sample_count") is None
            ):
                parsed_count = parse_safe_sample_count(body.get("burst_sample_count"))
                if parsed_count is not None:
                    birth_details["burst_sample_count"] = parsed_count
            if body.get("measurement_source") and not birth_details.get("measurement_source"):
                birth_details["measurement_source"] = str(body.get("measurement_source")).strip()
            if body.get("reference_object") and not birth_details.get("reference_object"):
                birth_details["reference_object"] = normalize_reference_mode(
                    str(body.get("reference_object"))
                )
        if not isinstance(value, str) or not value:
            raise BadRequestError(
                "Send the photo as 'image' in the JSON body.", error_code="missing_image"
            )
        if "," in value:
            value = value.split(",", 1)[1]
        try:
            return base64.b64decode(value), birth_details
        except Exception:
            raise BadRequestError("That image could not be decoded.", error_code="invalid_base64")

    raw = await request.body()
    return raw, None


@router.get(
    "/availability",
    response_model=ApiResponse[PalmReadingAvailability],
    summary="Whether palm reading is available, and what it costs",
)
async def availability(user: CurrentUser) -> ApiResponse[PalmReadingAvailability]:
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service

    platform = await settings_service.get_settings()
    wallet = await wallet_service.get_or_create_wallet(user.id)
    cost = platform.palm_reading_coins

    return ApiResponse(
        message="Palm reading availability",
        data=PalmReadingAvailability(
            enabled=platform.palm_reading_enabled,
            coins_required=cost,
            wallet_balance=wallet.balance_coins,
            can_afford=wallet.balance_coins >= cost,
            requires=PHOTO_GUIDANCE,
        ),
    )


@router.post(
    "/scan",
    response_model=ApiResponse[PalmScanResponse],
    summary="Scan a palm photo and produce a reading",
)
async def scan(user: CurrentUser, request: Request) -> ApiResponse[PalmScanResponse]:
    """Scan a palm and read it.

    Nothing is charged unless a reading is actually produced. A photo that cannot
    be read comes back with the reason and the balance untouched.
    """
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service

    raw, birth_details = await _read_image_payload(request)
    if not raw:
        raise BadRequestError("No photo was received.", error_code="empty_image")

    platform = await settings_service.get_settings()
    if not platform.palm_reading_enabled:
        raise ServiceUnavailableError(
            "Palm reading is not available right now.", error_code="palm_reading_disabled"
        )

    wallet = await wallet_service.get_or_create_wallet(user.id)
    cost = platform.palm_reading_coins
    if cost > 0 and wallet.balance_coins < cost:
        raise BadRequestError(
            f"A palm reading costs {cost} coins and your balance is {wallet.balance_coins}.",
            error_code="insufficient_coins",
        )

    try:
        from app.services.palm_cv import execute_scan
    except ImportError as exc:
        logger.exception("palm CV dependencies missing")
        raise ServiceUnavailableError(
            "The palm scanning service is missing a system library. Please contact support.",
            error_code="cv_dependencies_missing",
        ) from exc

    user_gender = getattr(getattr(user, "gender", None), "value", getattr(user, "gender", None))
    if isinstance(user_gender, str) and user_gender.lower() in {"male", "female"}:
        if birth_details is None:
            birth_details = {"gender": user_gender.lower()}
        elif not birth_details.get("gender"):
            birth_details["gender"] = user_gender.lower()

    result = await asyncio.to_thread(execute_scan, raw, birth_details=birth_details)

    # A rejected photo is a normal outcome, not an error, and it is free.
    if result.status != "ok":
        return ApiResponse(
            message=result.message or "That photo could not be read.",
            data=_translated(PalmScanResponse(
                scan_id=result.scan_id,
                status=result.status,
                message=result.message,
                hand_detected=result.hand_detected,
                handedness=result.handedness,
                quality_score=float((result.quality or {}).get("score", 0.0)),
                quality_checks=[
                    QualityCheckOut(**c) for c in (result.quality or {}).get("checks", [])
                ],
                processing_ms=result.processing_ms,
                warnings=result.warnings,
                wallet_balance=wallet.balance_coins,
            )),
        )

    scan_dict = result.as_dict()
    rules = await palm_service.load_rules()
    sections, skipped = palm_service.build_reading(scan_dict, rules)

    from app.services.astrology.numerology_engine import generate_name_vibration_insight
    subject_name = (
        (birth_details.get("name") if birth_details else None)
        or (birth_details.get("full_name") if birth_details else None)
        or getattr(user, "numerology_name", None)
        or getattr(user, "full_name", None)
        or getattr(user, "first_name", None)
        or ""
    )
    req_lang = (
        (birth_details.get("language") if birth_details else None)
        or getattr(user, "preferred_language", None)
        or request.headers.get("accept-language", "bn")
        or "bn"
    )
    chosen_lang = "bn"
    if "hi" in req_lang.lower():
        chosen_lang = "hi"
    elif "en" in req_lang.lower():
        chosen_lang = "en"

    name_vibration = generate_name_vibration_insight(subject_name, language=chosen_lang)

    if not sections:
        # A scan that passes the gates but matches no rule is a fault on our side,
        # not the user's, so it is not charged for either.
        return ApiResponse(
            message=(
                "The photo was readable but no reading could be produced from it. "
                "You have not been charged."
            ),
            data=_translated(PalmScanResponse(
                scan_id=result.scan_id,
                status="rejected",
                message="No rule matched this hand.",
                hand_detected=True,
                handedness=result.handedness,
                quality_score=float(result.quality.get("score", 0.0)),
                overlay_image=result.overlay_image,
                processing_ms=result.processing_ms,
                wallet_balance=wallet.balance_coins,
                warnings=result.warnings,
            )),
        )

    charged = 0
    if cost > 0:
        from app.models.enums import TransactionReason

        await wallet_service.debit(
            user_id=user.id,
            amount_coins=cost,
            reason=TransactionReason.CONSULTATION,
            # Keyed on the scan, so a retried request cannot charge twice.
            idempotency_key=f"palm-reading:{result.scan_id}",
            note="Palm reading scan",
        )
        charged = cost
        wallet = await wallet_service.get_or_create_wallet(user.id)

    reading = PalmReading(
        user_id=user.id,
        hand=result.handedness or "unknown",
        measurements=result.measurements,
        hand_type=result.hand_type,
        creases=result.creases,
        crease_relationships=result.crease_relationships,
        landmarks_3d=result.landmarks_3d,
        world_landmarks_mm=result.world_landmarks_mm,
        mount_elevations_3d=result.mount_elevations_3d,
        palm_cup_depth_mm=result.palm_cup_depth_mm,
        finger_flexibility_3d=result.finger_flexibility_3d,
        finger_inclinations_3d=result.finger_inclinations_3d,
        secondary_lines=result.secondary_lines,
        sacred_marks=result.sacred_marks,
        timeline=result.timeline,
        skin_vitality=result.skin_vitality,
        karmic_summary=result.karmic_summary,
        dermatoglyphic_loops=result.dermatoglyphic_loops,
        marriage_patterns=result.marriage_patterns,
        temperament_archetype=result.temperament_archetype,
        medical_constitution=result.medical_constitution,
        kundli_palm_sync=result.kundli_palm_sync,
        fingers_thumb_analysis=result.fingers_thumb_analysis,
        timeline_1year_summary=result.timeline_1year_summary,
        dual_hand_synastry=result.dual_hand_synastry,
        name_vibration_insight=name_vibration,
        height_prediction=result.height_prediction,
        foreign_travel=result.foreign_travel,
        sections=sections,
        skipped=skipped,
        overlay_image=result.overlay_image,
        coins_charged=charged,
        quality_score=float(result.quality.get("score", 1.0)),
        warnings=result.warnings,
        pipeline_version=result.pipeline_version,
    )
    await reading.insert()

    return ApiResponse(
        message=f"Palm read: {len(sections)} findings from your {result.handedness or ''} hand.",
        data=_translated(PalmScanResponse(
            scan_id=result.scan_id,
            status="ok",
            hand_detected=True,
            handedness=result.handedness,
            quality_score=float(result.quality.get("score", 1.0)),
            quality_checks=[QualityCheckOut(**c) for c in result.quality.get("checks", [])],
            hand_type=result.hand_type,
            measurements=result.measurements,
            measurement_details=result.measurement_details,
            creases=[CreaseOut(**c) for c in result.creases.values()],
            crease_relationships=result.crease_relationships,
            sections=[_section_out(s) for s in sections],
            skipped=[SkippedFeatureOut(**s.model_dump()) for s in skipped],
            landmarks_3d=result.landmarks_3d,
            world_landmarks_mm=result.world_landmarks_mm,
            mount_elevations_3d=result.mount_elevations_3d,
            palm_cup_depth_mm=result.palm_cup_depth_mm,
            finger_flexibility_3d=result.finger_flexibility_3d,
            finger_inclinations_3d=result.finger_inclinations_3d,
            secondary_lines=result.secondary_lines,
            sacred_marks=result.sacred_marks,
            timeline=result.timeline,
            skin_vitality=result.skin_vitality,
            karmic_summary=result.karmic_summary,
            dermatoglyphic_loops=result.dermatoglyphic_loops,
            marriage_patterns=result.marriage_patterns,
            temperament_archetype=result.temperament_archetype,
            medical_constitution=result.medical_constitution,
            kundli_palm_sync=result.kundli_palm_sync,
            fingers_thumb_analysis=result.fingers_thumb_analysis,
            timeline_1year_summary=result.timeline_1year_summary,
            dual_hand_synastry=result.dual_hand_synastry,
            name_vibration_insight=name_vibration,
            height_prediction=result.height_prediction,
            foreign_travel=result.foreign_travel,
            overlay_image=result.overlay_image,
            response_image=result.response_image,
            coins_charged=charged,
            wallet_balance=wallet.balance_coins,
            processing_ms=result.processing_ms,
            warnings=result.warnings,
            reading_id=str(reading.id),
        )),
    )


@router.get(
    "/mine",
    response_model=ApiResponse[list[PalmReadingOut]],
    summary="Your past palm readings",
)
async def mine(
    user: CurrentUser, response: Response, page: PageQuery
) -> ApiResponse[list[PalmReadingOut]]:
    """Newest first. Without paging, the latest 50 (each reading is large)."""
    result = await keyset_page(
        PalmReading,
        [PalmReading.user_id == user.id],
        Keyset(field="created_at", direction=-1, scope="palm:mine"),
        page,
        legacy_cap=50,
    )
    result.apply_headers(response)
    readings = result.items
    return ApiResponse(
        message=f"{len(readings)} reading(s)",
        data=[_reading_out(r) for r in readings],
    )


@router.get(
    "/mine/{reading_id}",
    response_model=ApiResponse[PalmReadingOut],
    summary="One past palm reading",
)
async def one(reading_id: PydanticObjectId, user: CurrentUser) -> ApiResponse[PalmReadingOut]:
    reading = await PalmReading.get(reading_id)
    if reading is None or reading.user_id != user.id:
        raise NotFoundError("That reading could not be found.", error_code="reading_not_found")
    return ApiResponse(message="Palm reading", data=_reading_out(reading))


class PalmPdfRequest(BaseModel):
    reading_id: str | None = None
    scan_data: dict[str, Any] | None = None
    subject_name: str | None = Field(default=None, max_length=80)
    language: Literal["en", "bn", "hi"] = "en"


def _palm_pdf_response(pdf_bytes: bytes, subject_name: str) -> Response:
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "", subject_name.replace(" ", "_"))[:40] or "Seeker"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="DivinLink_Palmistry_{safe_name}.pdf"',
            "Cache-Control": "private, no-store",
        },
    )


@router.get(
    "/mine/{reading_id}/pdf",
    response_class=Response,
    summary="Download formatted A4 Palmistry & Samudrika PDF dossier for a saved reading",
)
async def download_palm_pdf_by_id(
    reading_id: PydanticObjectId,
    user: CurrentUser,
    language: Literal["en", "bn", "hi"] = Query(default="en"),
    name: str | None = Query(default=None, max_length=80),
) -> Response:
    from app.services.report_store.palm_pdf import generate_palmistry_pdf

    reading = await PalmReading.get(reading_id)
    if reading is None or reading.user_id != user.id:
        raise NotFoundError("That reading could not be found.", error_code="reading_not_found")
    reading_dict = _reading_out(reading).model_dump(mode="json")
    subject = (name or getattr(user, "full_name", None) or "Seeker").strip() or "Seeker"
    pdf_bytes = await asyncio.to_thread(
        generate_palmistry_pdf, reading_dict, subject_name=subject, lang=language
    )
    return _palm_pdf_response(pdf_bytes, subject)


@router.post(
    "/pdf",
    response_class=Response,
    summary="Generate formatted A4 Palmistry PDF dossier from live or saved scan",
)
async def generate_palm_pdf_endpoint(
    payload: PalmPdfRequest,
    user: CurrentUser,
) -> Response:
    from app.services.report_store.palm_pdf import generate_palmistry_pdf

    merged: dict[str, Any] = {}
    if payload.reading_id:
        try:
            oid = PydanticObjectId(payload.reading_id)
            doc = await PalmReading.get(oid)
            if doc is None or doc.user_id != user.id:
                raise NotFoundError(
                    "That reading could not be found.", error_code="reading_not_found"
                )
            merged = _reading_out(doc).model_dump(mode="json")
        except NotFoundError:
            raise
        except Exception:
            pass
    if isinstance(payload.scan_data, dict):
        merged.update({k: v for k, v in payload.scan_data.items() if v is not None})
    if not merged:
        raise BadRequestError("No palm reading or scan payload provided.", error_code="empty_scan")
    subject = (
        payload.subject_name or getattr(user, "full_name", None) or "Seeker"
    ).strip() or "Seeker"
    pdf_bytes = await asyncio.to_thread(
        generate_palmistry_pdf, merged, subject_name=subject, lang=payload.language
    )
    return _palm_pdf_response(pdf_bytes, subject)


class DualPalmPdfRequest(BaseModel):
    dual_data: dict[str, Any]
    subject_name: str | None = Field(default=None, max_length=80)
    language: Literal["en", "bn", "hi"] = "en"


@router.post(
    "/dual-match/pdf",
    response_class=Response,
    summary="Generate A4 Dual-Hand Prarabdha vs Purushartha Synastry PDF Dossier",
)
async def generate_dual_palm_pdf_endpoint(
    payload: DualPalmPdfRequest,
    user: CurrentUser,
) -> Response:
    from app.services.report_store.palm_pdf import generate_dual_palm_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    subject = (payload.subject_name or getattr(user, "full_name", None) or "Seeker").strip() or "Seeker"
    pdf_bytes = await asyncio.to_thread(
        generate_dual_palm_pdf, payload.dual_data, subject_name=subject, lang=payload.language
    )
    return pdf_response(pdf_bytes, "DualHandSynastry", subject)


@router.post(
    "/height-prediction",
    response_model=ApiResponse[dict[str, Any]],
    summary="Calculate or recalibrate physical height from hand length (cm) and gender",
)
async def height_prediction(
    payload: HeightPredictionRequest,
    user: OptionalUser = None,
) -> ApiResponse[dict[str, Any]]:
    effective_gender = payload.gender
    if not effective_gender and user is not None:
        ug = getattr(getattr(user, "gender", None), "value", getattr(user, "gender", None))
        if isinstance(ug, str) and ug.lower() in {"male", "female"}:
            effective_gender = ug.lower()
    prediction = predict_height_from_hand(
        hand_length_cm=payload.hand_length_cm,
        gender=effective_gender,
        measurement_source_override=payload.measurement_source,
    )
    return ApiResponse(
        message="Biometric height prediction computed from hand length.",
        data=prediction,
    )


@router.post(
    "/height-reverse-check",
    response_model=ApiResponse[dict[str, Any]],
    summary="Reverse check expected hand length (cm) from known physical height",
)
async def height_reverse_check(
    payload: HeightReverseCheckRequest,
    user: OptionalUser = None,
) -> ApiResponse[dict[str, Any]]:
    effective_gender = payload.gender
    if not effective_gender and user is not None:
        ug = getattr(getattr(user, "gender", None), "value", getattr(user, "gender", None))
        if isinstance(ug, str) and ug.lower() in {"male", "female"}:
            effective_gender = ug.lower()
    norm_gender = normalize_gender(effective_gender) or "male"
    reverse_data = expected_hand_length_from_height(
        height_ft=payload.height_ft,
        height_in=payload.height_in,
        gender=norm_gender,
    )
    if payload.scanned_hand_length_cm is not None:
        reverse_data["scanned_hand_length_cm"] = round(float(payload.scanned_hand_length_cm), 2)
        reverse_data["delta_cm"] = round(
            float(payload.scanned_hand_length_cm) - float(reverse_data["expected_hand_length_cm"]),
            2,
        )
    return ApiResponse(
        message="Reverse hand-length check computed from known height.",
        data=reverse_data,
    )


@router.get(
    "/height-chart",
    response_model=ApiResponse[dict[str, Any]],
    summary="Reference biometric chart mapping hand length (cm) and gender to height",
)
async def height_chart() -> ApiResponse[dict[str, Any]]:
    return ApiResponse(
        message="Samudrika biometric hand-length to height reference chart",
        data=build_reference_chart(),
    )


@router.get(
    "/timeline-age",
    response_model=ApiResponse[dict[str, Any]],
    summary="High-precision 1-year resolution age timeline forecast",
)
async def timeline_age(
    age: int = 28,
    gender: str = "male",
) -> ApiResponse[dict[str, Any]]:
    year = get_palm_timeline_for_age(age=age, gender=gender)
    forecast = add_palm_translations({"timeline_1year_summary": year})["timeline_1year_summary"]
    return ApiResponse(
        message=f"Ayur Nirnay 1-Year Timeline forecast for age {age}",
        data=forecast,
    )


@router.post(
    "/dual-match",
    response_model=ApiResponse[DualHandMatchResponse],
    summary="Bilateral dual-hand synastry (Prarabdha vs Purushartha Karma Evolution)",
)
async def dual_match(
    payload: DualHandMatchRequest,
    user: CurrentUser,
) -> ApiResponse[DualHandMatchResponse]:
    left_dict = {"measurements": payload.left_hand_measurements or {}}
    right_dict = {"measurements": payload.right_hand_measurements or {}}
    _MAX_IMAGE_BYTES = 5 * 1024 * 1024

    if payload.left_hand_image and not payload.left_hand_measurements:
        val = payload.left_hand_image
        if "," in val:
            val = val.split(",", 1)[1]
        if len(val) > (_MAX_IMAGE_BYTES * 4 // 3) + 16:
            raise BadRequestError("Left hand image exceeds 5 MB limit.", error_code="image_too_large")
        try:
            left_bytes = base64.b64decode(val, validate=True)
            if len(left_bytes) > _MAX_IMAGE_BYTES:
                raise BadRequestError("Left hand image exceeds 5 MB limit.", error_code="image_too_large")
            from app.services.palm_cv import execute_scan

            left_scan = await asyncio.to_thread(execute_scan, left_bytes)
            if left_scan and getattr(left_scan, "status", None) == "ok" and getattr(left_scan, "measurements", None):
                left_dict["measurements"] = left_scan.measurements
        except BadRequestError:
            raise
        except Exception as e:
            logger.debug(f"Left hand image scan fallback in dual-match: {e}")

    if payload.right_hand_image and not payload.right_hand_measurements:
        val = payload.right_hand_image
        if "," in val:
            val = val.split(",", 1)[1]
        if len(val) > (_MAX_IMAGE_BYTES * 4 // 3) + 16:
            raise BadRequestError("Right hand image exceeds 5 MB limit.", error_code="image_too_large")
        try:
            right_bytes = base64.b64decode(val, validate=True)
            if len(right_bytes) > _MAX_IMAGE_BYTES:
                raise BadRequestError("Right hand image exceeds 5 MB limit.", error_code="image_too_large")
            from app.services.palm_cv import execute_scan

            right_scan = await asyncio.to_thread(execute_scan, right_bytes)
            if right_scan and getattr(right_scan, "status", None) == "ok" and getattr(right_scan, "measurements", None):
                right_dict["measurements"] = right_scan.measurements
        except BadRequestError:
            raise
        except Exception as e:
            logger.debug(f"Right hand image scan fallback in dual-match: {e}")

    res = await asyncio.to_thread(
        calculate_dual_hand_synastry,
        left_hand_data=left_dict,
        right_hand_data=right_dict,
        primary_handedness=payload.primary_handedness,
    )
    return ApiResponse(
        message="Bilateral dual-hand synastry completed successfully",
        data=DualHandMatchResponse(**res),
    )


def _palm_rule_out(r: PalmRule) -> PalmRuleOut:
    return PalmRuleOut(
        id=str(r.id),
        feature=r.feature,
        option=r.option,
        label=r.label,
        meaning=r.meaning,
        area=r.area,
        source=r.source,
        requires=r.requires or [],
        conditions=[c.model_dump() for c in r.conditions],
        priority=r.priority,
        is_default=r.is_default,
        enabled=r.enabled,
        reviewed=r.reviewed,
    )


# -------------------------------------------------------------------- admin
@admin_router.get(
    "/rules",
    response_model=ApiResponse[list[PalmRuleOut]],
    summary="List all palm reading rules with optional filters",
)
async def list_palm_rules(
    admin: AdminUser,
    feature: Annotated[str | None, Query()] = None,
    area: Annotated[str | None, Query()] = None,
    enabled: Annotated[bool | None, Query()] = None,
    reviewed: Annotated[bool | None, Query()] = None,
    search: Annotated[str | None, Query()] = None,
) -> ApiResponse[list[PalmRuleOut]]:
    """List palm reading rules for admin inspection, filtering and tuning."""
    count = await PalmRule.count()
    if count == 0:
        await palm_service.load_rules()

    query_filters: list[Any] = []
    if feature:
        query_filters.append(PalmRule.feature == feature)
    if area:
        query_filters.append(PalmRule.area == area)
    if enabled is not None:
        query_filters.append(PalmRule.enabled == enabled)
    if reviewed is not None:
        query_filters.append(PalmRule.reviewed == reviewed)

    if query_filters:
        rules_query = PalmRule.find(*query_filters)
    else:
        rules_query = PalmRule.find_all()

    rules = await rules_query.sort(+PalmRule.feature, -PalmRule.priority, +PalmRule.option).to_list()

    if search:
        search_lower = search.strip().lower()
        rules = [
            r for r in rules
            if search_lower in r.label.lower()
            or search_lower in r.option.lower()
            or search_lower in r.meaning.lower()
            or (r.area and search_lower in r.area.lower())
            or any(search_lower in c.metric.lower() for c in r.conditions)
        ]

    return ApiResponse(
        message=f"{len(rules)} rule(s) fetched.",
        data=[_palm_rule_out(r) for r in rules],
    )


@admin_router.get(
    "/meta",
    response_model=ApiResponse[dict[str, Any]],
    summary="Palm rules taxonomy: features, requirements, and categories",
)
async def palm_rules_meta(admin: AdminUser) -> ApiResponse[dict[str, Any]]:
    features = [
        {"value": f.value, "label": FEATURE_LABELS.get(f, f.value.replace("_", " ").title())}
        for f in PalmFeature
    ]
    requirements = [
        {"value": r.value, "label": r.value.replace("_", " ").title(), "reason": UNAVAILABLE_REASONS.get(r, "")}
        for r in Requirement
    ]
    distinct_areas = await PalmRule.distinct("area")
    valid_areas = sorted([a for a in distinct_areas if a])

    return ApiResponse(
        message="Palm rules metadata fetched.",
        data={
            "features": features,
            "feature_labels": {f.value: FEATURE_LABELS.get(f, f.value) for f in PalmFeature},
            "requirements": requirements,
            "areas": valid_areas,
        },
    )


@admin_router.post(
    "/rules",
    response_model=ApiResponse[PalmRuleOut],
    summary="Create a new custom palm reading rule",
)
async def create_palm_rule(
    payload: PalmRuleCreate,
    admin: AdminUser,
) -> ApiResponse[PalmRuleOut]:
    existing = await PalmRule.find_one(
        PalmRule.feature == payload.feature,
        PalmRule.option == payload.option,
    )
    if existing is not None:
        raise BadRequestError(
            f"Rule for feature '{payload.feature}' with option '{payload.option}' already exists.",
            error_code="rule_already_exists",
        )

    conditions = [Condition(**c) for c in payload.conditions]
    rule = PalmRule(
        feature=payload.feature,
        option=payload.option,
        label=payload.label,
        meaning=payload.meaning,
        area=payload.area,
        source=payload.source,
        requires=payload.requires or [Requirement.GEOMETRY.value],
        conditions=conditions,
        priority=payload.priority,
        is_default=payload.is_default,
        enabled=payload.enabled,
        reviewed=payload.reviewed,
    )
    await rule.insert()
    return ApiResponse(
        message="Palm reading rule created successfully.",
        data=_palm_rule_out(rule),
    )


@admin_router.get(
    "/rules/{rule_id}",
    response_model=ApiResponse[PalmRuleOut],
    summary="Get single palm rule by ID",
)
async def get_palm_rule(
    rule_id: PydanticObjectId,
    admin: AdminUser,
) -> ApiResponse[PalmRuleOut]:
    rule = await PalmRule.get(rule_id)
    if rule is None:
        raise NotFoundError("Rule not found.", error_code="rule_not_found")
    return ApiResponse(message="Rule fetched.", data=_palm_rule_out(rule))


@admin_router.patch(
    "/rules/{rule_id}",
    response_model=ApiResponse[PalmRuleOut],
    summary="Update palm rule wording, thresholds, or settings",
)
async def update_palm_rule(
    rule_id: PydanticObjectId,
    payload: PalmRuleUpdate,
    admin: AdminUser,
) -> ApiResponse[PalmRuleOut]:
    rule = await PalmRule.get(rule_id)
    if rule is None:
        raise NotFoundError("Rule not found.", error_code="rule_not_found")

    changes = payload.model_dump(exclude_unset=True)
    if "conditions" in changes and changes["conditions"] is not None:
        rule.conditions = [Condition(**c) for c in changes.pop("conditions")]
    else:
        changes.pop("conditions", None)

    for field, value in changes.items():
        if value is not None:
            setattr(rule, field, value)

    await rule.save()
    return ApiResponse(message="Palm rule updated successfully.", data=_palm_rule_out(rule))


@admin_router.delete(
    "/rules/{rule_id}",
    response_model=ApiResponse[dict[str, Any]],
    summary="Delete a palm rule",
)
async def delete_palm_rule(
    rule_id: PydanticObjectId,
    admin: AdminUser,
) -> ApiResponse[dict[str, Any]]:
    rule = await PalmRule.get(rule_id)
    if rule is None:
        raise NotFoundError("Rule not found.", error_code="rule_not_found")
    await rule.delete()
    return ApiResponse(
        message="Palm rule deleted successfully.",
        data={"id": str(rule_id), "deleted": True},
    )


@admin_router.post(
    "/rules/seed",
    response_model=ApiResponse[dict[str, Any]],
    summary="Seed or synchronize default Vedic chirology rules",
)
async def seed_palm_rules(
    admin: AdminUser,
    force: bool = False,
) -> ApiResponse[dict[str, Any]]:
    stats = await palm_service.seed_rules(force=force)
    return ApiResponse(
        message=f"Seeded: {stats['created']} created, {stats['updated']} updated, {stats['skipped']} skipped.",
        data=stats,
    )

