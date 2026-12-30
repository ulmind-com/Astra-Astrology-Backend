"""Face reading request and response shapes."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SubmitReadingRequest(BaseModel):
    """What the browser sends after measuring a face.

    Measurements only — never an image. Each is a ratio against the subject's
    own face, so nothing here identifies anybody.
    """

    measurements: dict[str, float]
    # How square-on and well-lit the capture was, 0–1, decided on the device.
    quality: float = Field(ge=0, le=1)
    birth_details: dict[str, Any] | None = None


class ReadingSectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    feature: str
    feature_label: str
    option: str
    label: str
    meaning: str
    area: str | None = None
    # Present while the English text is the one we wrote; an admin's own
    # wording has no translation and is shown as written.
    feature_label_bn: str = ""
    feature_label_hi: str = ""
    label_bn: str = ""
    label_hi: str = ""
    meaning_bn: str = ""
    meaning_hi: str = ""
    area_label_en: str = ""
    area_label_bn: str = ""
    area_label_hi: str = ""
    # One practical suggestion for this option.
    tip_en: str = ""
    tip_bn: str = ""
    tip_hi: str = ""


class TriZoneEraDetail(BaseModel):
    model_config = ConfigDict(extra="ignore")
    era_name: str
    era_name_bn: str = ""
    era_name_hi: str = ""
    age_span: str
    age_span_bn: str = ""
    age_span_hi: str = ""
    score_pct: float
    rulers: str
    rulers_bn: str = ""
    rulers_hi: str = ""
    deity: str = ""
    forecast_en: str
    forecast_bn: str = ""
    forecast_hi: str = ""


class TriZoneAnalysisOut(BaseModel):
    model_config = ConfigDict(extra="ignore")
    upper_pct: float = 33.3
    middle_pct: float = 33.3
    lower_pct: float = 33.4
    ratio_str: str = "1.0 : 1.0 : 1.0"
    status: str = "balanced"
    # "hairline" when the hairline was seen in the photo, "estimated" otherwise
    upper_zone_source: str = "estimated"
    title_en: str = ""
    title_bn: str = ""
    title_hi: str = ""
    desc_en: str = ""
    desc_bn: str = ""
    desc_hi: str = ""
    eras: list[TriZoneEraDetail] = Field(default_factory=list)


class PanchaMahabhutaOut(BaseModel):
    model_config = ConfigDict(extra="ignore")
    dominant_element: str
    element_bn: str = ""
    element_hi: str = ""
    mahapurusha: str
    mahapurusha_bn: str = ""
    mahapurusha_hi: str = ""
    traits_en: str
    traits_bn: str = ""
    traits_hi: str = ""
    scores: dict[str, float] = Field(default_factory=dict)


class HouseZoneCorrelation(BaseModel):
    model_config = ConfigDict(extra="ignore")
    house: int
    house_name: str
    house_name_bn: str = ""
    house_name_hi: str = ""
    face_part: str
    face_part_bn: str = ""
    face_part_hi: str = ""
    planets_occupying: str = ""
    planets_occupying_bn: str = ""
    planets_occupying_hi: str = ""
    significance_en: str = ""
    significance_bn: str = ""
    significance_hi: str = ""
    status_note_en: str = ""
    status_note_bn: str = ""
    status_note_hi: str = ""


class KundliFaceSyncOut(BaseModel):
    model_config = ConfigDict(extra="ignore")
    sync_available: bool = False
    message: str | None = None
    ascendant_sign: str = ""
    ascendant_sign_bn: str = ""
    ascendant_sign_hi: str = ""
    ascendant_lord: str = ""
    ascendant_lord_bn: str = ""
    ascendant_lord_hi: str = ""
    physiognomy_traits: dict[str, Any] = Field(default_factory=dict)
    first_house_conjunction: dict[str, Any] | None = None
    house_correlations: list[HouseZoneCorrelation] = Field(default_factory=list)
    kalpurush_highlight: dict[str, Any] | None = None
    til_masaka: list[dict[str, Any]] = Field(default_factory=list)
    remedies: list[dict[str, Any]] = Field(default_factory=list)


class FaceReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="ignore")

    id: str
    sections: list[ReadingSectionOut]
    coins_charged: int
    quality: float
    created_at: datetime
    tri_zone_analysis: TriZoneAnalysisOut | None = None
    pancha_mahabhuta: PanchaMahabhutaOut | None = None
    kundli_sync: KundliFaceSyncOut | None = None
    subject_name: str | None = None
    name_vibration_insight: dict[str, Any] = Field(default_factory=dict)
    # Kept with the reading since 30 Dec 2026; older readings have none.
    face_insights: dict[str, Any] | None = None
    # The long form, worked out on the way out (services/face_cv/face_details.py)
    face_details: dict[str, Any] | None = None
    self_traits: list[dict[str, Any]] = Field(default_factory=list)


class FaceReadingAvailability(BaseModel):
    """What it costs and whether it is on, before anyone starts."""

    enabled: bool
    coins: int
    balance_coins: int
    can_afford: bool
    min_quality: float


class HeadPoseOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    is_frontal: bool = True

    @model_validator(mode="before")
    @classmethod
    def _normalize(cls, data: Any) -> Any:
        if isinstance(data, dict):
            d = dict(data)
            if "yaw" not in d and "yaw_deg" in d:
                d["yaw"] = d["yaw_deg"]
            if "pitch" not in d and "pitch_deg" in d:
                d["pitch"] = d["pitch_deg"]
            if "roll" not in d and "roll_deg" in d:
                d["roll"] = d["roll_deg"]
            return d
        return data


class QualityChecksOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    is_valid: bool = True
    status: str = "ACCEPTED"
    face_count: int = 1
    face_coverage_pct: float = 0.0
    blur_score: float = 0.0
    brightness_mean: float = 0.0
    contrast_std: float = 0.0
    lighting_symmetry_ratio: float = 1.0
    head_pose: HeadPoseOut | None = None
    issues: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _normalize(cls, data: Any) -> Any:
        if isinstance(data, dict):
            d = dict(data)
            if "blur_score" not in d and "sharpness_score" in d:
                d["blur_score"] = d["sharpness_score"]
            if "face_coverage_pct" not in d and "face_coverage_ratio" in d:
                d["face_coverage_pct"] = round(d["face_coverage_ratio"] * 100.0, 2)
            return d
        return data


class MeasurementDetailOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    # Plain words for the person; empty when the measure has no such name.
    name_en: str = ""
    name_bn: str = ""
    name_hi: str = ""
    value: float = 0.0
    description: str = ""
    formula: str = ""
    landmarks_used: list[int] = Field(default_factory=list)
    status: str = "available"


class FaceScanResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    scan_id: str
    status: str
    quality_score: float = 0.0
    quality_checks: QualityChecksOut
    head_pose: HeadPoseOut | None = None
    measurements: dict[str, float] = Field(default_factory=dict)
    measurement_details: dict[str, MeasurementDetailOut] = Field(default_factory=dict)
    measurement_status: str = "valid"
    visualization_image: str | None = None
    reading: FaceReadingOut | None = None
    coins_charged: int = 0
    forehead_lines_count: int = 0
    forehead_lines_data: list[dict[str, Any]] = Field(default_factory=list)
    forehead_lines_shastra: dict[str, str] = Field(default_factory=dict)
    landmark_mapping_version: str = "canonical_478_v1"
    model_version: str = "mediapipe_tasks_vision_1.1.1"
    processing_duration_ms: float = 0.0
    warnings: list[str] = Field(default_factory=list)
    error_message: str | None = None
    tri_zone_analysis: TriZoneAnalysisOut | None = None
    pancha_mahabhuta: PanchaMahabhutaOut | None = None
    kundli_sync: KundliFaceSyncOut | None = None
    detected_moles: list[dict[str, Any]] = Field(default_factory=list)
    # status (ok | low_resolution | no_face | no_skin), face width, rules version
    mole_detection: dict[str, Any] = Field(default_factory=dict)
    # every mole location's position on this photo, for tap-to-add
    mole_anchors: list[dict[str, Any]] = Field(default_factory=list)
    ayurvedic_prakriti: dict[str, Any] | None = None
    timeline_100_summary: dict[str, Any] | None = None
    birth_rectification: dict[str, Any] | None = None
    # What the face-reading course says of this face (services/face_cv/face_insights.py)
    face_insights: dict[str, Any] | None = None
    subject_name: str | None = None
    name_vibration_insight: dict[str, Any] = Field(default_factory=dict)


class MoleInput(BaseModel):
    zone_id: str = Field(max_length=40)
    colour: Literal["black", "brown", "red"] | None = None
    twin: bool = False
    medical_flag: bool = False
    # Number on the mole chart; "" means on none, left out means "usual for the place".
    chart_point: str | None = Field(default=None, max_length=3)


class TraitInterpretRequest(BaseModel):
    """What the person sees in the mirror and the photo cannot show."""

    answers: dict[str, str] = Field(default_factory=dict, max_length=60)
    body_moles: list[str] = Field(default_factory=list, max_length=40)
    gender: Literal["male", "female"] | None = None
    # When given, the answers are kept with that reading and enter its PDF.
    reading_id: str | None = Field(default=None, max_length=40)


class MoleInterpretRequest(BaseModel):
    """Moles the user confirmed or added, read again for their gender and
    with the photo's mirroring undone."""

    moles: list[MoleInput] = Field(default_factory=list, max_length=30)
    gender: Literal["male", "female"]
    mirrored: bool = False


# a 15 MB photo is about 20 M characters of base64
MAX_IMAGE_B64_CHARS = 21_000_000


class CoupleFaceMatchRequest(BaseModel):
    partner_a_image: str | None = Field(default=None, max_length=MAX_IMAGE_B64_CHARS)
    partner_b_image: str | None = Field(default=None, max_length=MAX_IMAGE_B64_CHARS)
    partner_a_measurements: dict[str, float] | None = Field(default=None, max_length=80)
    partner_b_measurements: dict[str, float] | None = Field(default=None, max_length=80)
    partner_a_name: str = Field(default="Partner 1", max_length=60)
    partner_b_name: str = Field(default="Partner 2", max_length=60)
    partner_a_gender: Literal["male", "female"] | None = None
    partner_b_gender: Literal["male", "female"] | None = None


class CoupleFaceMatchResponse(BaseModel):
    overall_compatibility_score: float
    is_harmonious: bool
    communication_harmony_score: float
    destiny_alignment_score: float
    partner_a_element: str = ""
    partner_a_element_bn: str = ""
    partner_a_element_hi: str = ""
    partner_b_element_bn: str = ""
    partner_b_element_hi: str = ""
    partner_b_element: str = ""
    strengths_en: list[str] = Field(default_factory=list)
    strengths_bn: list[str] = Field(default_factory=list)
    strengths_hi: list[str] = Field(default_factory=list)
    challenges_en: list[str] = Field(default_factory=list)
    challenges_bn: list[str] = Field(default_factory=list)
    challenges_hi: list[str] = Field(default_factory=list)
    harmonizing_advice_en: str = ""
    harmonizing_advice_bn: str = ""
    harmonizing_advice_hi: str = ""
    # The course's own pairing of face elements; not part of any score above.
    element_pair: dict[str, Any] | None = None


class FaceScanBase64Request(BaseModel):
    image: str = Field(description="Base64 encoded image string (data URL or raw base64)")
    name: str | None = None
    language: str | None = None
    birth_details: dict[str, Any] | None = None


class RuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    feature: str
    option: str
    label: str
    conditions: list[dict]
    meaning: str
    area: str | None = None
    priority: int
    is_default: bool
    enabled: bool
    reviewed: bool


class RuleUpdate(BaseModel):
    """An admin correcting a rule. Any field may be sent on its own."""

    label: str | None = Field(default=None, max_length=120)
    meaning: str | None = Field(default=None, max_length=4000)
    area: str | None = Field(default=None, max_length=40)
    conditions: list[dict] | None = None
    priority: int | None = None
    enabled: bool | None = None
    reviewed: bool | None = None

