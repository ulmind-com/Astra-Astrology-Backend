import asyncio
import base64
import json
import re
from typing import Annotated, Any, Literal

from beanie import PydanticObjectId
from bson import ObjectId
from fastapi import APIRouter, Query, Request, Response, status
from loguru import logger
from pydantic import BaseModel, Field

from app.api.dependencies import AdminUser, CurrentUser, OptionalUser
from app.core.exceptions import BadRequestError, NotFoundError, ServiceUnavailableError
from app.core.pagination import PageQuery
from app.data.face_course_moles import POINTS as _CHART_POINTS
from app.models.enums import TransactionReason
from app.models.face_reading import Condition, FaceReading, FaceRule
from app.schemas.common import ApiResponse
from app.schemas.face_reading import (
    CoupleFaceMatchRequest,
    CoupleFaceMatchResponse,
    FaceReadingAvailability,
    FaceReadingOut,
    FaceScanResponse,
    HeadPoseOut,
    HouseZoneCorrelation,
    KundliFaceSyncOut,
    MeasurementDetailOut,
    MoleInterpretRequest,
    PanchaMahabhutaOut,
    QualityChecksOut,
    ReadingSectionOut,
    RuleOut,
    RuleUpdate,
    SubmitReadingRequest,
    TraitInterpretRequest,
    TriZoneAnalysisOut,
    TriZoneEraDetail,
)
from app.data.face_measure_names import measure_names
from app.services import face_reading as service
from app.services.face_cv.birth_rectification import evaluate_birth_time_rectification
from app.services.face_cv.face_details import build_details, enrich_insights
from app.services.face_cv.couple_matching import calculate_couple_face_compatibility
from app.services.face_cv.timeline_100 import get_timeline_forecast_for_age
from app.services.face_reading_kundli import synchronize_face_with_kundli, with_sign_names

router = APIRouter(prefix="/face-reading", tags=["face reading"])




def _out(reading: FaceReading, *, long: bool = True) -> FaceReadingOut:
    sections = [service.localize(s.model_dump()) for s in reading.sections]
    return FaceReadingOut(
        id=str(reading.id),
        sections=[ReadingSectionOut(**s) for s in sections],
        coins_charged=reading.coins_charged,
        quality=reading.quality,
        created_at=reading.created_at,
        tri_zone_analysis=reading.tri_zone_analysis,
        pancha_mahabhuta=reading.pancha_mahabhuta,
        kundli_sync=with_sign_names(reading.kundli_sync),
        subject_name=getattr(reading, "subject_name", None),
        name_vibration_insight=getattr(reading, "name_vibration_insight", {}) or {},
        face_insights=enrich_insights(reading.face_insights) if long else reading.face_insights,
        face_details=build_details(
            {
                "measurements": reading.measurements,
                "sections": sections,
                "pancha_mahabhuta": reading.pancha_mahabhuta,
                "face_insights": reading.face_insights,
            },
            reading.measurement_version,
        )
        if long
        else None,
        self_traits=reading.self_traits,
    )


# Parts of a scan kept with the reading but not in `FaceReadingOut`; the PDF of
# a saved reading needs them.
_SAVED_SCAN_FIELDS = (
    "forehead_lines_count",
    "forehead_lines_shastra",
    "detected_moles",
    "ayurvedic_prakriti",
    "timeline_100_summary",
    "birth_rectification",
    "measurements",
    "measurement_version",
)


def _for_pdf(reading: FaceReading) -> dict[str, Any]:
    data = _out(reading).model_dump(mode="json")
    return data | {k: getattr(reading, k) for k in _SAVED_SCAN_FIELDS if getattr(reading, k)}


@router.get(
    "/availability",
    response_model=ApiResponse[FaceReadingAvailability],
    summary="What a reading costs, and whether it is on",
)
async def availability(user: CurrentUser) -> ApiResponse[FaceReadingAvailability]:
    """Asked before the camera opens, so nobody is charged by surprise."""
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service

    platform = await settings_service.get_settings()
    wallet = await wallet_service.get_or_create_wallet(user.id)

    return ApiResponse(
        message="Availability fetched.",
        data=FaceReadingAvailability(
            enabled=platform.face_reading_enabled,
            coins=platform.face_reading_coins,
            balance_coins=wallet.balance_coins,
            can_afford=wallet.balance_coins >= platform.face_reading_coins,
            min_quality=service.MIN_QUALITY,
        ),
    )


@router.post(
    "",
    response_model=ApiResponse[FaceReadingOut],
    status_code=status.HTTP_201_CREATED,
    summary="Read a face from its measurements",
)
async def submit(
    payload: SubmitReadingRequest, user: CurrentUser
) -> ApiResponse[FaceReadingOut]:
    """Takes ratios, not a photograph.

    The face is measured on the device and never leaves it. What arrives here
    is about twenty numbers, each already relative to the subject's own face.
    """
    reading = await service.create(
        user=user,
        measurements=payload.measurements,
        quality=payload.quality,
        birth_details=payload.birth_details,
    )
    return ApiResponse(message="Your reading is ready.", data=_out(reading))


@router.post(
    "/scan",
    response_model=ApiResponse[FaceScanResponse],
    summary="Robust MediaPipe + OpenCV facial scanning and Samudrik Shastra reading",
)
async def scan(user: CurrentUser, request: Request) -> ApiResponse[FaceScanResponse]:
    """Processes an image through the production MediaPipe + OpenCV 3D scanning pipeline.

    Stages:
        A - Image validation, orientation correction, OpenCV decoding
        B & D - Face detection, quality checks, pose estimation (yaw/pitch/roll)
        E - 23 geometric biometric ratios strictly bounded in [0.0, 10.0]
        G - Visualization overlay generation with biometric mesh
        H - Samudrik Shastra interpretation & coin debit (only when quality is acceptable)
    """
    from app.services import settings as settings_service
    from app.services import wallet as wallet_service

    content_type = request.headers.get("content-type", "")
    _reject_oversized_body(request)
    raw_bytes: bytes = b""
    birth_details: dict[str, Any] | None = None
    explicit_name: str | None = None
    explicit_lang: str | None = None
    explicit_gender: str | None = None

    if "multipart/form-data" in content_type:
        form = await request.form()
        file_field = form.get("file")
        if file_field and hasattr(file_field, "read"):
            raw_bytes = await file_field.read()
        elif "image" in form and isinstance(form["image"], str):
            val = form["image"]
            if "," in val:
                val = val.split(",", 1)[1]
            try:
                raw_bytes = base64.b64decode(val)
            except Exception:
                raise BadRequestError("Invalid base64 payload.", error_code="invalid_base64")
        bd_raw = form.get("birth_details")
        if bd_raw and isinstance(bd_raw, str):
            try:
                birth_details = json.loads(bd_raw)
            except Exception:
                pass
        if isinstance(form.get("name"), str):
            explicit_name = str(form.get("name"))
        if isinstance(form.get("language"), str):
            explicit_lang = str(form.get("language"))
        if isinstance(form.get("gender"), str):
            explicit_gender = str(form.get("gender")).strip().lower()
    elif "application/json" in content_type:
        try:
            body = await request.json()
        except Exception:
            raise BadRequestError("Invalid JSON body.", error_code="invalid_json")
        val = body.get("image") or body.get("image_base64")
        if not val or not isinstance(val, str):
            raise BadRequestError(
                "Missing 'image' or 'image_base64' string in JSON body.",
                error_code="missing_image",
            )
        if "," in val:
            val = val.split(",", 1)[1]
        try:
            raw_bytes = base64.b64decode(val)
        except Exception:
            raise BadRequestError("Invalid base64 string.", error_code="invalid_base64")
        birth_details = body.get("birth_details")
        if isinstance(body.get("name"), str):
            explicit_name = str(body.get("name"))
        if isinstance(body.get("language"), str):
            explicit_lang = str(body.get("language"))
        if isinstance(body.get("gender"), str):
            explicit_gender = str(body.get("gender")).strip().lower()
    else:
        raw_bytes = await request.body()

    if not raw_bytes:
        raise BadRequestError("Empty image payload received.", error_code="empty_image")

    # Preliminary setting & wallet verification
    platform = await settings_service.get_settings()
    if not platform.face_reading_enabled:
        raise ServiceUnavailableError(
            "Face reading is not available right now.",
            error_code="face_reading_disabled",
        )

    wallet = await wallet_service.get_or_create_wallet(user.id)
    if platform.face_reading_coins > 0 and wallet.balance_coins < platform.face_reading_coins:
        raise BadRequestError(
            f"You need {platform.face_reading_coins} coins for a face reading, "
            f"but your balance is {wallet.balance_coins}.",
            error_code="insufficient_coins",
        )

    # Execute Computer Vision Pipeline
    try:
        from app.services.face_cv import QualityStatus, execute_scan_pipeline
    except ImportError as e:
        logger.exception("Face CV dependencies failed to import: {}", e)
        raise ServiceUnavailableError(
            "Facial scanning service is missing system runtime libraries (libGL). "
            "Please contact support.",
            error_code="cv_dependencies_missing",
        )

    try:
        if explicit_gender not in ("male", "female") and isinstance(birth_details, dict):
            bd_gender = str(birth_details.get("gender") or "").strip().lower()
            explicit_gender = bd_gender if bd_gender in ("male", "female") else None
        cv_result = await asyncio.to_thread(
            execute_scan_pipeline,
            raw_bytes,
            gender=explicit_gender,
            age=_age_from_birth_details(birth_details),
        )
    except ValueError as e:
        raise BadRequestError(str(e), error_code="invalid_image")
    except Exception:
        logger.exception("Face CV scan failed unexpectedly")
        raise ServiceUnavailableError(
            "The face scan could not be completed. Please try again; no coins were charged.",
            error_code="scan_failed",
        )


    pose_out = None
    if cv_result.head_pose:
        hp = cv_result.head_pose
        pose_out = HeadPoseOut(
            yaw=round(float(hp.get("yaw", hp.get("yaw_deg", 0.0))), 2),
            pitch=round(float(hp.get("pitch", hp.get("pitch_deg", 0.0))), 2),
            roll=round(float(hp.get("roll", hp.get("roll_deg", 0.0))), 2),
            is_frontal=bool(hp.get("is_frontal", True)),
        )

    qc = cv_result.quality_checks or {}
    cov_ratio = float(qc.get("face_coverage_pct", qc.get("face_coverage_ratio", 0.0) * 100.0))
    checks_out = QualityChecksOut(
        is_valid=bool(qc.get("is_valid", cv_result.status != QualityStatus.REJECTED)),
        status=str(qc.get("status", cv_result.status.value)),
        face_count=int(qc.get("face_count", 1)),
        face_coverage_pct=round(cov_ratio, 2),
        blur_score=round(float(qc.get("blur_score", qc.get("sharpness_score", 0.0))), 2),
        brightness_mean=round(float(qc.get("brightness_mean", 0.0)), 2),
        contrast_std=round(float(qc.get("contrast_std", 0.0)), 2),
        lighting_symmetry_ratio=round(float(qc.get("lighting_symmetry_ratio", 1.0)), 3),
        head_pose=pose_out,
        issues=list(qc.get("issues", [])),
        recommendations=list(qc.get("recommendations", [])),
    )

    # When image is rejected, do NOT charge and do NOT generate a reading
    if cv_result.status == QualityStatus.REJECTED:
        return ApiResponse(
            message=cv_result.error_message or "Image quality did not meet scanning requirements.",
            data=FaceScanResponse(
                scan_id=cv_result.scan_id,
                status=QualityStatus.REJECTED.value,
                quality_score=cv_result.quality_score,
                quality_checks=checks_out,
                head_pose=pose_out,
                measurements={},
                measurement_details={},
                measurement_status="rejected",
                visualization_image=None,
                reading=None,
                coins_charged=0,
                landmark_mapping_version=cv_result.landmark_mapping_version,
                model_version=cv_result.model_version,
                processing_duration_ms=cv_result.processing_duration_ms,
                warnings=cv_result.warnings,
                error_message=cv_result.error_message,
            ),
        )

    # For ACCEPTED or RETAKE_RECOMMENDED: Compose astrology reading and debit coins
    sections = await service.compose(cv_result.measurements)
    if not sections:
        raise ServiceUnavailableError(
            "Face reading rules are currently unavailable. Please try again shortly.",
            error_code="rules_unavailable",
        )

    kundli_sync_dict = None
    birth_rect_dict = None
    if service.has_birth_details_for_kundli(birth_details):
        kundli_sync_dict = synchronize_face_with_kundli(
            birth_data=birth_details or {},
            measurements=cv_result.measurements,
            tri_zone=cv_result.tri_zone_analysis,
            mahabhuta=cv_result.pancha_mahabhuta,
        )
        # The birth-time check needs a chart that was actually computed and a
        # birth time the user actually entered.
        tob = str((birth_details or {}).get("tob") or "").strip()
        if kundli_sync_dict and kundli_sync_dict.get("sync_available") and tob:
            birth_rect_dict = evaluate_birth_time_rectification(
                birth_lagna_sign=str(kundli_sync_dict.get("ascendant_sign") or ""),
                lagna_lord=str(kundli_sync_dict.get("ascendant_lord") or ""),
                measurements=cv_result.measurements,
                ascendant_degree=kundli_sync_dict.get("ascendant_degree"),
            )

    from app.services.astrology.numerology_engine import generate_name_vibration_insight
    subject_name, chosen_lang = service.resolve_subject_name_and_lang(
        user,
        birth_details=birth_details,
        explicit_name=explicit_name,
        explicit_lang=explicit_lang,
        accept_language=request.headers.get("accept-language"),
    )

    name_vib = generate_name_vibration_insight(subject_name, language=chosen_lang)

    reading = FaceReading(
        user_id=user.id,
        measurements=cv_result.measurements,
        measurement_version=cv_result.landmark_mapping_version,
        sections=sections,
        coins_charged=platform.face_reading_coins,
        quality=round(cv_result.quality_score, 3),
        tri_zone_analysis=cv_result.tri_zone_analysis,
        pancha_mahabhuta=cv_result.pancha_mahabhuta,
        kundli_sync=kundli_sync_dict,
        subject_name=subject_name or None,
        name_vibration_insight=name_vib,
        face_insights=cv_result.face_insights,
        forehead_lines_count=cv_result.forehead_lines_count,
        forehead_lines_shastra=cv_result.forehead_lines_shastra,
        # Only moles the scan is sure of; the rest wait for the person's word.
        detected_moles=[m for m in cv_result.detected_moles if m.get("preselected")],
        ayurvedic_prakriti=cv_result.ayurvedic_prakriti or None,
        timeline_100_summary=cv_result.timeline_100_summary or None,
        birth_rectification=birth_rect_dict,
    )
    await reading.insert()

    if platform.face_reading_coins > 0:
        try:
            await wallet_service.debit(
                user_id=user.id,
                amount_coins=platform.face_reading_coins,
                reason=TransactionReason.CONSULTATION,
                idempotency_key=f"face-reading:{reading.id}",
                note="Face reading scan",
            )
        except Exception:
            await reading.delete()
            raise

    details_out = {
        k: MeasurementDetailOut(
            name=v.get("name", k),
            value=v.get("value", 0.0),
            description=v.get("description", ""),
            formula=v.get("formula", ""),
            landmarks_used=v.get("landmarks_used", []),
            status=v.get("status", "available"),
            **measure_names(k),
        )
        for k, v in cv_result.measurement_details.items()
    }

    reading_out = _out(reading)
    tri_zone_out = TriZoneAnalysisOut(**cv_result.tri_zone_analysis) if cv_result.tri_zone_analysis else None
    mahabhuta_out = PanchaMahabhutaOut(**cv_result.pancha_mahabhuta) if cv_result.pancha_mahabhuta else None
    kundli_sync_out = KundliFaceSyncOut(**kundli_sync_dict) if kundli_sync_dict else None

    return ApiResponse(
        message="Face scanning complete and reading generated.",
        data=FaceScanResponse(
            scan_id=cv_result.scan_id,
            status=cv_result.status.value,
            quality_score=cv_result.quality_score,
            quality_checks=checks_out,
            head_pose=pose_out,
            measurements=cv_result.measurements,
            measurement_details=details_out,
            measurement_status=(
                "valid" if cv_result.status == QualityStatus.ACCEPTED else "retake_recommended"
            ),
            visualization_image=cv_result.visualization_image,
            reading=reading_out,
            coins_charged=reading.coins_charged,
            forehead_lines_count=cv_result.forehead_lines_count,
            forehead_lines_data=cv_result.forehead_lines_data,
            forehead_lines_shastra=cv_result.forehead_lines_shastra,
            tri_zone_analysis=tri_zone_out,
            pancha_mahabhuta=mahabhuta_out,
            kundli_sync=kundli_sync_out,
            detected_moles=_moles_for_client(cv_result.detected_moles, explicit_gender),
            mole_detection=cv_result.mole_detection,
            mole_anchors=cv_result.mole_anchors,
            ayurvedic_prakriti=cv_result.ayurvedic_prakriti,
            timeline_100_summary=cv_result.timeline_100_summary,
            birth_rectification=birth_rect_dict,
            face_insights=reading_out.face_insights,
            subject_name=subject_name or None,
            name_vibration_insight=name_vib,
            landmark_mapping_version=cv_result.landmark_mapping_version,
            model_version=cv_result.model_version,
            processing_duration_ms=cv_result.processing_duration_ms,
            warnings=cv_result.warnings,
            error_message=None,
        ),
    )


# multipart/base64 overhead on top of the 15 MB image limit
MAX_SCAN_BODY_BYTES = 22 * 1024 * 1024


def _reject_oversized_body(request: Request) -> None:
    """Refuse an oversized upload from its header, before reading it."""
    try:
        length = int(request.headers.get("content-length") or 0)
    except ValueError:
        length = 0
    if length > MAX_SCAN_BODY_BYTES:
        raise BadRequestError(
            "This photo is too large. Please use a photo under 15 MB.",
            error_code="image_too_large",
        )


def _age_from_birth_details(bd: dict[str, Any] | None) -> int | None:
    """Age in whole years from `dob` (YYYY-MM-DD) or day/month/year, else None."""
    from datetime import date

    if not isinstance(bd, dict):
        return None
    try:
        dob = str(bd.get("dob") or "").strip()
        if dob:
            y, m, d = (int(x) for x in dob.split("-")[:3])
        else:
            y, m, d = int(bd["year"]), int(bd["month"]), int(bd["day"])
        born = date(y, m, d)
    except Exception:
        return None
    today = date.today()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return age if 0 < age <= 100 else None


def _moles_for_client(moles: list[dict[str, Any]], gender: str | None) -> list[dict[str, Any]]:
    """Moles as the calling page can show them.

    The current web page sends `gender` and lets the user confirm each mole.
    An older page sends no gender and shows every mole it receives as a
    reading, with a "ruling planet" line; for it, return only the confident,
    readable moles and an empty planet so nothing tentative is presented as
    fact and no "undefined" appears.
    """
    if gender in ("male", "female"):
        return moles
    return [{**m, "planet": "—"} for m in moles if m.get("preselected")]


@router.get(
    "/traits",
    response_model=ApiResponse[dict[str, Any]],
    summary="Questions for what a front photo cannot show",
)
async def trait_questions(user: CurrentUser) -> ApiResponse[dict[str, Any]]:
    """Hair, ears, teeth, tongue, neck and so on, with the choices for each."""
    from app.services.face_cv.face_insights import trait_catalogue

    return ApiResponse(message="Questions fetched.", data=trait_catalogue())


@router.post(
    "/traits/interpret",
    response_model=ApiResponse[list[dict[str, Any]]],
    summary="Read the traits the person chose",
)
async def interpret_chosen_traits(
    payload: TraitInterpretRequest, user: CurrentUser
) -> ApiResponse[list[dict[str, Any]]]:
    """A lookup in the course's tables: no image, no AI, no coins."""
    from app.services.face_cv.face_insights import interpret_traits

    result = interpret_traits(payload.answers, payload.body_moles, payload.gender)
    if payload.reading_id:
        reading = await _own_reading(payload.reading_id, user)
        reading.self_traits = result
        await reading.save()
    return ApiResponse(message="Traits read.", data=result)


async def _own_reading(reading_id: str, user: Any) -> FaceReading:
    """The user's own reading, or 404 (also for a malformed id)."""
    reading = (
        await FaceReading.get(PydanticObjectId(reading_id)) if ObjectId.is_valid(reading_id) else None
    )
    if reading is None or reading.user_id != user.id:
        raise NotFoundError("Reading not found.", error_code="reading_not_found")
    return reading


@router.post(
    "/moles/interpret",
    response_model=ApiResponse[list[dict[str, Any]]],
    summary="Read the moles the user confirmed, added or flipped",
)
async def interpret_moles(
    user: CurrentUser, payload: MoleInterpretRequest
) -> ApiResponse[list[dict[str, Any]]]:
    """Re-reads a mole list for the given gender, undoing a mirrored photo.

    A pure lookup in the client's mole table: no image, no AI, no coins.
    """
    from app.services.face_cv import mole_rules

    out: list[dict[str, Any]] = []
    for m in payload.moles:
        reading = mole_rules.interpret(
            m.zone_id,
            payload.gender,
            colour=m.colour,
            twin=m.twin,
            medical_flag=m.medical_flag,
            mirrored=payload.mirrored,
            chart_point=m.chart_point if m.chart_point is None or m.chart_point in _CHART_POINTS else "",
        )
        if reading is None:
            raise BadRequestError(
                f"Unknown mole location '{m.zone_id}'.", error_code="unknown_mole_zone"
            )
        out.append(reading)
    return ApiResponse(message="Moles read.", data=out)


@router.get(
    "/timeline-age",
    response_model=ApiResponse[dict],
    summary="Get 100-year timeline forecast for a specific age",
)
async def get_timeline_age(
    age: int = Query(..., ge=1, le=100, description="Age in years (1 to 100)"),
    gender: str = Query(
        default="male", pattern="^(male|female)$", description="Kept for older clients; not used"
    ),
    reading_id: str | None = Query(
        default=None, max_length=40, description="Own saved reading whose face should speak"
    ),
    user: OptionalUser = None,
) -> ApiResponse[dict]:
    """The phase of life an age falls in; with `reading_id`, what that face shows for it."""
    if reading_id and user is None:
        raise NotFoundError("Reading not found.", error_code="reading_not_found")
    insights = (await _own_reading(reading_id, user)).face_insights if reading_id else None
    forecast = get_timeline_forecast_for_age(age=age, gender=gender, insights=insights)
    return ApiResponse(message=f"Timeline forecast for age {age} resolved", data=forecast)


@router.post(
    "/couple-match",
    response_model=ApiResponse[CoupleFaceMatchResponse],
    summary="Calculate Samudrika Shastra compatibility between two partner faces",
)
async def couple_match(
    payload: CoupleFaceMatchRequest,
    user: CurrentUser,
) -> ApiResponse[CoupleFaceMatchResponse]:
    """Compares two measured faces: element friendship, dosha balance, feature harmony.

    A partner's measurements from an earlier scan are used as they are; a
    photo is scanned only when no measurements were sent. A photo that fails
    the quality check is refused, never replaced with defaults.
    """
    from app.services.face_cv.couple_matching import has_face_measurements

    async def measure(label: str, given: dict[str, float] | None, image: str | None) -> dict[str, float]:
        if has_face_measurements(given):
            return dict(given or {})
        if not image:
            raise BadRequestError(
                f"Add a clear front-facing photo of {label}.", error_code="partner_missing"
            )
        val = image.split(",", 1)[1] if "," in image else image
        try:
            raw = base64.b64decode(val, validate=False)
        except Exception:
            raise BadRequestError(f"{label}'s photo could not be read.", error_code="invalid_base64")
        from app.services.face_cv import QualityStatus, execute_scan_pipeline

        try:
            res = await asyncio.to_thread(execute_scan_pipeline, raw)
        except ValueError as e:
            raise BadRequestError(f"{label}: {e}", error_code="invalid_image")
        except Exception:
            logger.exception("Couple-match scan failed for {}", label)
            raise ServiceUnavailableError(
                "The photo could not be scanned. Please try again.", error_code="scan_failed"
            )
        if res.status == QualityStatus.REJECTED or not has_face_measurements(res.measurements):
            reason = res.error_message or "the face could not be measured"
            raise BadRequestError(
                f"{label}'s photo cannot be used: {reason}", error_code="partner_photo_rejected"
            )
        return res.measurements

    m_a = await measure(payload.partner_a_name, payload.partner_a_measurements, payload.partner_a_image)
    m_b = await measure(payload.partner_b_name, payload.partner_b_measurements, payload.partner_b_image)

    try:
        result = calculate_couple_face_compatibility(
            partner_a_measurements=m_a,
            partner_b_measurements=m_b,
            partner_a_name=payload.partner_a_name,
            partner_b_name=payload.partner_b_name,
        )
    except ValueError as e:
        raise BadRequestError(str(e), error_code="partner_missing")
    from app.services.face_cv.face_insights import pair_elements

    result["element_pair"] = pair_elements(
        m_a, m_b, payload.partner_a_gender, payload.partner_b_gender
    )
    return ApiResponse(message="Couple face compatibility calculated.", data=CoupleFaceMatchResponse(**result))



@router.get(
    "/mine",
    response_model=ApiResponse[list[FaceReadingOut]],
    summary="My readings",
)
async def mine(
    user: CurrentUser, response: Response, page: PageQuery
) -> ApiResponse[list[FaceReadingOut]]:
    result = await service.for_user(user.id, page)
    result.apply_headers(response)
    # The long form is sent with one reading (`/{reading_id}`), not with a list.
    return ApiResponse(message="Readings fetched.", data=[_out(r, long=False) for r in result.items])


class FacePdfRequest(BaseModel):
    reading_id: str | None = None
    scan_data: dict[str, Any] | None = None
    subject_name: str | None = Field(default=None, max_length=80)
    language: Literal["en", "bn", "hi"] = "en"


def _face_pdf_response(pdf_bytes: bytes, subject_name: str) -> Response:
    safe_name = re.sub(r"[^A-Za-z0-9_-]+", "", subject_name.replace(" ", "_"))[:40] or "Seeker"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="DivinLink_FaceReading_{safe_name}.pdf"',
            "Cache-Control": "private, no-store",
        },
    )


@router.post(
    "/pdf",
    response_class=Response,
    summary="Generate formatted A4 Face Reading PDF dossier from live or saved scan",
)
async def generate_face_pdf_endpoint(
    payload: FacePdfRequest,
    user: CurrentUser,
) -> Response:
    from app.services.report_store.face_pdf import generate_face_reading_pdf

    merged: dict[str, Any] = {}
    if payload.reading_id:
        try:
            oid = PydanticObjectId(payload.reading_id)
            doc = await FaceReading.get(oid)
            if doc is None or doc.user_id != user.id:
                raise NotFoundError("Reading not found.", error_code="reading_not_found")
            merged = _for_pdf(doc)
        except NotFoundError:
            raise
        except Exception:
            pass
    if isinstance(payload.scan_data, dict):
        # Flatten nested `.reading` fields if caller passes full FaceScanResponse
        nested_reading = payload.scan_data.get("reading")
        if isinstance(nested_reading, dict):
            for k, v in nested_reading.items():
                if v is not None and k not in merged:
                    merged[k] = v
        merged.update(
            {
                k: v
                for k, v in payload.scan_data.items()
                if v is not None and k != "reading"
            }
        )
    if not merged:
        raise BadRequestError("No face reading or scan payload provided.", error_code="empty_scan")

    subject = (
        payload.subject_name
        or merged.get("subject_name")
        or getattr(user, "full_name", None)
        or "Seeker"
    )
    subject = str(subject).strip() or "Seeker"
    pdf_bytes = await asyncio.to_thread(
        generate_face_reading_pdf, merged, subject_name=subject, lang=payload.language
    )
    return _face_pdf_response(pdf_bytes, subject)


class CoupleFacePdfRequest(BaseModel):
    match_data: dict[str, Any]
    partner_a_name: str = Field(default="Partner A", max_length=60)
    partner_b_name: str = Field(default="Partner B", max_length=60)
    language: Literal["en", "bn", "hi"] = "en"


@router.post(
    "/couple-match/pdf",
    response_class=Response,
    summary="Generate A4 Couple Mukha Milan Physiognomy Synastry PDF Dossier",
)
async def generate_couple_face_pdf_endpoint(
    payload: CoupleFacePdfRequest,
    user: CurrentUser,
) -> Response:
    from app.services.report_store.face_pdf import generate_couple_face_pdf
    from app.services.report_store.pdf_helpers import pdf_response

    pdf_bytes = await asyncio.to_thread(
        generate_couple_face_pdf,
        payload.match_data,
        partner_a_name=payload.partner_a_name,
        partner_b_name=payload.partner_b_name,
        lang=payload.language,
    )
    return pdf_response(pdf_bytes, "MukhaMilan", f"{payload.partner_a_name}_{payload.partner_b_name}")


@router.get(
    "/{reading_id}/pdf",
    response_class=Response,
    summary="Download formatted A4 Face Reading PDF dossier for a saved reading",
)
async def download_face_pdf_by_id(
    reading_id: PydanticObjectId,
    user: CurrentUser,
    language: Literal["en", "bn", "hi"] = Query(default="en"),
    name: str | None = Query(default=None, max_length=80),
) -> Response:
    from app.services.report_store.face_pdf import generate_face_reading_pdf

    reading = await FaceReading.get(reading_id)
    if reading is None or reading.user_id != user.id:
        raise NotFoundError("Reading not found.", error_code="reading_not_found")
    merged = _for_pdf(reading)
    subject = (
        name
        or merged.get("subject_name")
        or getattr(user, "full_name", None)
        or "Seeker"
    )
    subject = str(subject).strip() or "Seeker"
    pdf_bytes = await asyncio.to_thread(
        generate_face_reading_pdf, merged, subject_name=subject, lang=language
    )
    return _face_pdf_response(pdf_bytes, subject)


@router.get(
    "/{reading_id}",
    response_model=ApiResponse[FaceReadingOut],
    summary="One reading",
)
async def one(reading_id: PydanticObjectId, user: CurrentUser) -> ApiResponse[FaceReadingOut]:
    reading = await FaceReading.get(reading_id)
    if reading is None or reading.user_id != user.id:
        raise NotFoundError("Reading not found.", error_code="reading_not_found")
    return ApiResponse(message="Reading fetched.", data=_out(reading))


# -------------------------------------------------------------------- admin
admin_router = APIRouter(prefix="/admin/face-reading", tags=["admin"])


@admin_router.get(
    "/rules",
    response_model=ApiResponse[list[RuleOut]],
    summary="Every rule, including disabled ones",
)
async def list_rules(
    admin: AdminUser,
    feature: Annotated[str | None, Query()] = None,
) -> ApiResponse[list[RuleOut]]:
    """This is the screen the client's corrections land on.

    Editing a row changes how every future reading is decided — no deploy, no
    code change. That is the point of keeping the rules here.
    """
    query = FaceRule.find(FaceRule.feature == feature) if feature else FaceRule.find_all()
    rules = await query.sort(+FaceRule.feature, -FaceRule.priority).to_list()
    return ApiResponse(
        message="Rules fetched.",
        data=[
            RuleOut(
                id=str(r.id),
                feature=r.feature,
                option=r.option,
                label=r.label,
                conditions=[c.model_dump() for c in r.conditions],
                meaning=r.meaning,
                area=r.area,
                priority=r.priority,
                is_default=r.is_default,
                enabled=r.enabled,
                reviewed=r.reviewed,
            )
            for r in rules
        ],
    )


@admin_router.patch(
    "/rules/{rule_id}",
    response_model=ApiResponse[RuleOut],
    summary="Correct a rule — its wording, its thresholds, or both",
)
async def update_rule(
    rule_id: PydanticObjectId, payload: RuleUpdate, admin: AdminUser
) -> ApiResponse[RuleOut]:
    rule = await FaceRule.get(rule_id)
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
    return ApiResponse(
        message="Rule updated.",
        data=RuleOut(
            id=str(rule.id),
            feature=rule.feature,
            option=rule.option,
            label=rule.label,
            conditions=[c.model_dump() for c in rule.conditions],
            meaning=rule.meaning,
            area=rule.area,
            priority=rule.priority,
            is_default=rule.is_default,
            enabled=rule.enabled,
            reviewed=rule.reviewed,
        ),
    )
