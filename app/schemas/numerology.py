"""Pydantic schemas for Vedic, Chaldean, Name, and Mobile Numerology."""

from datetime import date, datetime
from typing import Annotated, Any, Literal
from zoneinfo import ZoneInfo

from pydantic import AfterValidator, BaseModel, Field, model_validator


def _real_birth_date(text: str) -> str:
    """YYYY-MM-DD, a day that exists, from 1800 up to today in India."""
    try:
        born = date.fromisoformat(text)
    except ValueError as exc:
        raise ValueError("The date of birth does not exist.") from exc
    if len(text) != 10 or born.year < 1800:
        raise ValueError("Enter the date of birth as YYYY-MM-DD.")
    if born > datetime.now(ZoneInfo("Asia/Kolkata")).date():
        raise ValueError("The date of birth is in the future.")
    return text


BirthDate = Annotated[str, AfterValidator(_real_birth_date)]
#: Tools that also work without a birth date: a blank text means "not given".
OptionalBirthDate = Annotated[
    str | None, AfterValidator(lambda v: _real_birth_date(v.strip()) if v and v.strip() else None)
]


def _root(number: int) -> int:
    return (number - 1) % 9 + 1


class BirthNumbersRequest(BaseModel):
    """A tool that reads something for one person. A birth date, when given, decides both numbers."""

    mulank: int = Field(default=1, ge=1, le=9)
    bhagyank: int = Field(default=1, ge=1, le=9)
    birth_date: OptionalBirthDate = Field(
        default=None, description="Optional DOB YYYY-MM-DD. When given, it decides mulank and bhagyank"
    )

    @model_validator(mode="after")
    def _numbers_of_the_birth_date(self) -> "BirthNumbersRequest":
        if self.birth_date:
            self.mulank = _root(int(self.birth_date[8:]))
            self.bhagyank = _root(sum(int(ch) for ch in self.birth_date if ch.isdigit()))
        return self


# ---------------------------------------------------------------------------
# Core Vedic & Lo Shu Schemas
# ---------------------------------------------------------------------------

class MulankProfile(BaseModel):
    number: int
    planet: str
    planet_hi: str
    deity: str
    metal: str
    colors: list[str]
    unlucky_colors: list[str]
    direction: str
    lucky_numbers: list[int]
    unlucky_numbers: list[int]
    beej_mantra: str
    jap_count: int
    gemstone: str
    lucky_days: list[str]
    lucky_months: list[str]
    grains_daan: str
    health_traits: str
    profession: str
    color_keys: list[str] = Field(default_factory=list, description="English colour names, for drawing swatches")
    unlucky_color_keys: list[str] = Field(default_factory=list)
    lucky_dates: list[int] = Field(default_factory=list, description="Days of the month")
    lucky_years: list[int] = Field(default_factory=list, description="Ages")
    items: str = Field(default="", description="Things linked to the number")
    yantra: list[list[int]] = Field(default_factory=list, description="3x3 magic square of the planet")


class BhagyankProfile(BaseModel):
    number: int
    planet: str
    life_path_summary: str
    strengths: list[str]
    karmic_lessons: str


class LoShuGridCell(BaseModel):
    digit: int
    count: int
    element: str
    direction: str
    meaning: str


class LoShuPlane(BaseModel):
    name: str
    digits: list[int]
    present_digits: list[int]
    status: str  # "Complete" (100%), "Partial" (33%-66%), "Missing" (0%)
    percentage: int
    significance: str


class MissingNumberRemedy(BaseModel):
    digit: int
    element: str
    impact: str
    remedy: str
    rudraksha: str
    crystal: str


class DigitRepetitionItem(BaseModel):
    digit: int
    count: int
    effect: str


class RajYogaItem(BaseModel):
    name: str
    digits: list[int]
    is_active: bool
    description: str


class NumerologyDashaPeriod(BaseModel):
    level: str  # "MD", "AD", "PD", "SD"
    planet: str
    number: int
    start_date: str
    end_date: str
    duration_days: float
    friendship_score: str  # "Favorable", "Neutral", "Unfavorable"
    guidance: str


# ---------------------------------------------------------------------------
# Name Numerology Schemas
# ---------------------------------------------------------------------------

class AuspiciousSoundItem(BaseModel):
    cluster: str
    category: str
    meaning: str
    power_rating: str = "High"


class InauspiciousSoundItem(BaseModel):
    cluster: str
    category: str
    hazard: str
    remedy: str


class ActiveMasterSutra(BaseModel):
    sutra_id: int
    title: str
    title_bn: str
    rule_category: str
    hindi_sutra: str
    english_sutra: str
    bengali_sutra: str
    manifestation_severity: str  # "high_blessing" | "high_caution" | "moderate_advisory"
    actionable_guidance: str


class LetterSoundProfile(BaseModel):
    letter: str
    value: int
    ruling_graha: str = "Sun"
    sound_element: str
    archetype_title: str = ""
    personality_vibration: str
    vastu_bedroom_rule: str = ""
    seating_posture_rule: str = ""
    health_tendency: str
    progeny_family_rule: str = ""
    behavioral_quirks: str = ""
    correction_warning: str = ""
    direction_affinity: str


class NameAnalysisResponse(BaseModel):
    full_name: str
    chaldean_total: int
    single_number: int
    compound_number: int
    compound_name: str
    compound_description: str
    is_favorable_compound: bool
    letters: list[LetterSoundProfile]
    negative_syllables_found: list[str] = Field(default_factory=list)
    # Sound Vibrations Engine
    auspicious_sounds: list[AuspiciousSoundItem] = Field(default_factory=list)
    inauspicious_sounds: list[InauspiciousSoundItem] = Field(default_factory=list)
    sound_vibration_score: int = 75
    # First letter profile & vibration
    first_letter_profile: LetterSoundProfile | None = None
    first_letter_vibration: str
    # 14 Master Cross-System Synthesis Sutras
    active_sutras: list[ActiveMasterSutra] = Field(default_factory=list)
    # Calling names / nicknames advisory
    calling_names_warning: str | None = None
    component_breakdown: list[dict[str, Any]] = Field(default_factory=list)
    calling_names_analyses: list[dict[str, Any]] = Field(default_factory=list)
    name_number_eligibility: str | None = None
    # Harmony & Verdict
    harmony_with_mulank: str
    harmony_with_bhagyank: str
    overall_name_verdict: str
    recommendation: str
    # The same facts as fixed words, so an app never has to read the sentences.
    verdict_key: Literal["keep", "improve", "change"] | None = None
    mulank_relation: Literal["same", "friend", "neutral", "enemy"] | None = None
    bhagyank_relation: Literal["same", "friend", "neutral", "enemy"] | None = None
    reasons: list[str] = Field(default_factory=list)
    suitable_numbers: list[int] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Mobile Numerology Schemas
# ---------------------------------------------------------------------------

class MobileConjunctionPair(BaseModel):
    pair: str
    first_digit: int
    second_digit: int
    dominance_formula: str  # "First digit (60%) / Second digit (40%)"
    category: str  # "Good", "Neutral", "Malefic"
    manifestation: str
    dob_resonance: bool  # True if pair appears in native's DOB


class MobileLShape(BaseModel):
    corner_digit: int
    arm_digits: list[int]
    shape_code: str
    meaning: str


class MobileAnalysisResponse(BaseModel):
    mobile_number: str
    total_sum: int
    single_digit: int
    compound_number: int
    compound_quality: str
    mulank_compatibility: str
    bhagyank_compatibility: str
    is_recommended: bool
    digit_repetitions: list[DigitRepetitionItem]
    conjunction_pairs: list[MobileConjunctionPair]
    sepharial_grid: dict[str, int]
    l_shapes_formed: list[MobileLShape]
    remedial_injections: list[str]
    profession_affinity: list[str]
    warnings_avoid: list[str]
    overall_verdict: str
    fourth_aspects: list[dict[str, Any]] = Field(default_factory=list)
    missing_dob_compensation: dict[str, Any] | None = None
    charging_direction: str | None = None
    lucky_pins: list[dict[str, Any]] = Field(default_factory=list)
    last_six_summary: str | None = None
    last_two_digits_alert: str | None = None
    avoid_pairs_flagged: list[str] = Field(default_factory=list)
    switching_protocol: list[str] = Field(default_factory=list)
    purpose_pins: list[dict[str, Any]] = Field(default_factory=list)
    dob_unknown_note: str | None = None
    verdict_key: Literal["good", "average", "bad"] | None = None
    total_key: Literal["good", "plain", "bad"] | None = None
    mulank_key: Literal["lucky", "neutral", "unlucky"] | None = None
    bhagyank_key: Literal["lucky", "neutral", "unlucky"] | None = None


# ---------------------------------------------------------------------------
# Main Request / Response Payloads
# ---------------------------------------------------------------------------

class NumerologyCalculateRequest(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=100, description="Native's full name")
    birth_date: BirthDate = Field(..., description="Birth date YYYY-MM-DD")
    gender: str = Field(default="male", pattern=r"^(male|female|other)$", description="Native's gender")
    mobile_number: str | None = Field(default=None, description="Optional 10-digit mobile number")
    prediction_year: int | None = Field(default=None, ge=1900, le=2200, description="Optional target year for yearly forecast")
    calling_names_count: int = Field(default=1, ge=1, le=10, description="Number of pet/calling names native is addressed by")
    calling_names: list[str] = Field(default_factory=list, max_length=5, description="Optional list of actual calling names / nicknames")
    language: Literal["en", "bn", "hi"] = Field(default="bn", description="Output language: en, bn, or hi")
    preview_mode: bool = Field(
        default=False,
        description="When true (or for guests), returns free core preview with server-redacted deep modules.",
    )


class VedicGridCell(BaseModel):
    digit: int
    count: int
    repeated: str
    planet_en: str
    planet_bn: str
    planet_hi: str
    direction_en: str
    direction_bn: str
    direction_hi: str
    trait_en: str
    trait_bn: str
    trait_hi: str
    verdict_en: str
    verdict_bn: str
    verdict_hi: str
    work_en: str = ""
    work_bn: str = ""
    work_hi: str = ""
    health_en: str = ""
    health_bn: str = ""
    health_hi: str = ""
    remedy_en: str = ""
    remedy_bn: str = ""
    remedy_hi: str = ""


class VedicYogaItem(BaseModel):
    code: str
    type: str
    digits: list[int]
    is_active: bool
    completion_pct: int
    present_digits: list[int]
    missing_digits: list[int]
    name_en: str
    name_bn: str
    name_hi: str
    desc_en: str
    desc_bn: str
    desc_hi: str
    # What it means when none of the three digits is there (rows only).
    empty_en: str = ""
    empty_bn: str = ""
    empty_hi: str = ""


class VedicMissingRemedy(BaseModel):
    digit: int
    planet_en: str
    planet_bn: str
    planet_hi: str
    direction_en: str
    direction_bn: str = ""
    direction_hi: str = ""
    remedy_en: str
    remedy_bn: str
    remedy_hi: str


class VedicDashaAntardasha(BaseModel):
    number: int
    planet_en: str
    planet_bn: str
    planet_hi: str
    start_date: str
    end_date: str
    is_current: bool
    synergy_en: str
    synergy_bn: str
    synergy_hi: str


class VedicDashaPeriod(BaseModel):
    number: int
    planet_en: str
    planet_bn: str
    planet_hi: str
    duration_years: int
    start_date: str
    end_date: str
    is_current: bool
    antardashas: list[VedicDashaAntardasha]


class VedicNumerologyReport(BaseModel):
    grid_sequence: str
    grid_cells: list[VedicGridCell]
    yogas: list[VedicYogaItem]
    missing_numbers: list[VedicMissingRemedy]
    dasha_cycle: list[VedicDashaPeriod]


class NumerologyCalculateResponse(BaseModel):
    name: str
    birth_date: str
    mulank: MulankProfile
    bhagyank: BhagyankProfile
    kua_number: int
    year_prediction_number: int
    year_prediction_summary: str
    lo_shu_grid: list[LoShuGridCell]
    planes: list[LoShuPlane]
    raj_yogas: list[RajYogaItem]
    digit_repetitions: list[DigitRepetitionItem]
    missing_numbers_remedies: list[MissingNumberRemedy]
    dasha_timeline: list[NumerologyDashaPeriod]
    name_analysis: NameAnalysisResponse
    mobile_analysis: MobileAnalysisResponse | None = None
    vedic_numerology: VedicNumerologyReport | None = None
    active_dasha_insight: dict[str, Any] | None = None

    is_preview: bool = False
    is_locked: bool = False
    unlock_coins: int = 0
    pdf_coins: int = 0
    locked_sections: list[str] = Field(default_factory=list)
    guest_previews_remaining: int | None = None
    coins_spent: int = 0
    wallet_balance: int | None = None


# ---------------------------------------------------------------------------
# Name Correction & Spelling Harmonizer Schemas
# ---------------------------------------------------------------------------

class NameCorrectionRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    mulank: int = Field(default=1, ge=1, le=9)
    bhagyank: int = Field(default=1, ge=1, le=9)
    target_compound: int | None = Field(default=None, ge=1, le=108, description="Optional name number to aim for, like 23 or 32")
    language: Literal["en", "bn", "hi"] = Field(default="bn", description="Output language: en, bn, or hi")
    birth_date: date | None = Field(default=None, description="YYYY-MM-DD. When given, it decides mulank and bhagyank and adds the date rules and missing numbers")
    calling_names_count: int = Field(default=1, ge=1, le=20, description="How many different names people call this person by")
    correction_mode: Literal["full_auto", "first_name", "surname", "initial_preserve"] = Field(
        default="full_auto", description="Which part of the name may change"
    )


class NameLetterTile(BaseModel):
    letter: str
    value: int
    planet: str
    element: str
    word: int = Field(default=0, description="Index of the word this letter belongs to")


class NameLetterChange(BaseModel):
    letter: str
    sign: Literal["+", "-"]
    value: int
    planet: str
    element: str


class NameNumberCheck(BaseModel):
    """Whether one name number suits this person, and why."""

    compound: int
    root: int
    title: str
    quality: str
    status: Literal["best", "safe", "caution", "blocked"]
    status_label: str
    reasons: list[str]


class NamePartCheck(BaseModel):
    role_key: Literal["title", "initial", "first", "middle", "surname"]
    role: str
    text: str
    compound: int
    root: int
    planet: str
    relation_mulank: str
    relation_bhagyank: str
    tone: Literal["good", "mid", "bad"]
    weakens: bool = False
    notes: list[str] = Field(default_factory=list)


class NameSoundItem(BaseModel):
    cluster: str
    category: str
    meaning: str
    remedy: str = ""


class NameSutraItem(BaseModel):
    id: int
    title: str
    text: str
    guidance: str
    tone: Literal["good", "caution"]
    about_spelling: bool = False


class NameMissingNumber(BaseModel):
    """A number missing from the birth grid, and whether the present name supplies it."""

    digit: int
    planet: str
    effect: str
    letters: list[str]
    supplied_by: list[str]
    supplied: bool


class NameAudit(BaseModel):
    spelling: str
    letters: list[NameLetterTile]
    compound: int
    root: int
    planet: str
    compound_title: str
    compound_meaning: str
    number_check: NameNumberCheck
    relation_mulank: str
    relation_bhagyank: str
    parts: list[NamePartCheck]
    sound_score: int
    good_sounds: list[NameSoundItem]
    bad_sounds: list[NameSoundItem]
    notes: list[str] = Field(default_factory=list)
    verdict_key: Literal["keep", "improve", "change"]
    verdict: str
    reasons: list[str]


class NameCorrectionSuggestion(BaseModel):
    suggested_spelling: str
    added_letters: list[str]
    new_compound: int
    new_single_digit: int
    compound_title: str
    compound_quality: str
    sound_harmony: str
    why_auspicious: str
    is_current: bool = False
    removed_letters: list[str] = Field(default_factory=list)
    changes: list[NameLetterChange] = Field(default_factory=list)
    letters: list[NameLetterTile] = Field(default_factory=list)
    parts: list[NamePartCheck] = Field(default_factory=list)
    number_check: NameNumberCheck | None = None
    compound_meaning: str = ""
    sound_score: int = 0
    good_sounds: list[str] = Field(default_factory=list)
    broken_syllables: list[str] = Field(default_factory=list)
    remaining_syllables: list[str] = Field(default_factory=list)
    fills_missing: list[int] = Field(default_factory=list)
    same_pronunciation: bool = True
    pronunciation_label: str = ""
    warnings: list[str] = Field(default_factory=list)


class NameCorrectionResponse(BaseModel):
    original_name: str
    original_compound: int
    original_quality: str
    negative_syllables: list[str]
    suggestions: list[NameCorrectionSuggestion]
    general_guidance: str
    mulank: int = 0
    bhagyank: int = 0
    birth_date: str | None = None
    correction_mode: str = "full_auto"
    audit: NameAudit | None = None
    sutras: list[NameSutraItem] = Field(default_factory=list)
    missing_numbers: list[NameMissingNumber] = Field(default_factory=list)
    number_guide: list[NameNumberCheck] = Field(default_factory=list)
    target_notice: str | None = None
    notice: str | None = None
    activation_steps: list[str] = Field(default_factory=list)
    first_letter: LetterSoundProfile | None = None


# ---------------------------------------------------------------------------
# Mobile Sim Comparison Suite Schemas
# ---------------------------------------------------------------------------

class MobileCompareRequest(BirthNumbersRequest):
    numbers: list[str] = Field(..., min_length=1, max_length=6, description="List of mobile numbers to compare")
    profession: str | None = Field(default=None, description="Native's profession e.g. 'it', 'business', 'medicine'")
    language: Literal["en", "bn", "hi"] = Field(default="bn", description="Output language: en, bn, or hi")


class MobileComparisonItem(BaseModel):
    mobile_number: str
    single_digit: int
    compound_number: int
    compound_quality: str
    compatibility_score: int
    grade: str
    positive_pairs: list[str]
    negative_pairs: list[str]
    profession_match: bool
    verdict_bn: str
    grade_key: str = ""
    total_key: Literal["good", "plain", "bad"] | None = None


class MobileCompareResponse(BaseModel):
    best_number: str
    items: list[MobileComparisonItem]
    recommendations_bn: list[str]


# ---------------------------------------------------------------------------
# Business, Brand & Company Name Evaluator Schemas
# ---------------------------------------------------------------------------

class BusinessNumerologyRequest(BaseModel):
    brand_name: str = Field(..., min_length=1, max_length=100)
    industry: str = Field(..., description="e.g. 'technology', 'real_estate', 'finance', 'luxury_fashion', 'health', 'food'")
    owner_mulank: int | None = Field(default=None, ge=1, le=9)
    owner_bhagyank: int | None = Field(default=None, ge=1, le=9)
    language: Literal["en", "bn", "hi"] = Field(default="bn", description="Output language: en, bn, or hi")


class BusinessNumerologyResponse(BaseModel):
    brand_name: str
    industry: str
    chaldean_compound: int
    single_digit: int
    compound_meaning: str
    industry_suitability: str
    industry_fit_score: int
    owner_harmony_score: int
    favorable_business_numbers: list[int]
    actionable_recommendations: list[str]
    industry_label: str = ""
    compound_name: str = ""


# ---------------------------------------------------------------------------
# Vehicle Plate & Bank Account Numerology Audit Schemas
# ---------------------------------------------------------------------------

class VehicleBankAuditRequest(BaseModel):
    audit_type: str = Field(default="vehicle", pattern=r"^(vehicle|bank)$")
    input_string: str = Field(..., min_length=3, max_length=50)
    mulank: int | None = Field(default=None, ge=1, le=9)
    bhagyank: int | None = Field(default=None, ge=1, le=9)
    language: Literal["en", "bn", "hi"] = Field(default="bn", description="Output language: en, bn, or hi")


class VehicleBankAuditResponse(BaseModel):
    input_string: str
    audit_type: str
    extracted_digits: str
    total_sum: int
    single_digit: int
    compound_number: int
    compound_quality: str
    safety_rating: str
    risk_alert: str | None = None
    remedy_bn: str
    safety_key: str = ""
    owner_key: Literal["lucky", "neutral", "unlucky"] | None = None
    owner_harmony: str | None = None


class CoupleNumerologyRequest(BaseModel):
    partner_a_name: str = Field(..., min_length=1, max_length=100)
    partner_a_dob: BirthDate
    partner_b_name: str = Field(..., min_length=1, max_length=100)
    partner_b_dob: BirthDate
    profession: str | None = Field(default=None, description="Optional joint profession for the couple")
    language: Literal["en", "bn", "hi"] = Field(default="bn")


class CoupleNumerologyResponse(BaseModel):
    partner_a: dict[str, Any]
    partner_b: dict[str, Any]
    compatibility_score: int
    verdict: str
    mulank_relation: str
    bhagyank_relation: str
    name_relation: str
    partner_b_fills_a_missing: list[int]
    partner_a_fills_b_missing: list[int]
    profession_note: str | None = None
    summary: str


class MobilePinAuditRequest(BirthNumbersRequest):
    pin: str = Field(..., min_length=4, max_length=8)
    language: Literal["en", "bn", "hi"] = Field(default="bn")


class MobilePinAuditResponse(BaseModel):
    pin: str
    total_sum: int
    root_total: int
    is_auspicious: bool
    status: str
    missing_dob_activated: list[int] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Mobile Number Correction & Lucky Number Selection Schemas
# ---------------------------------------------------------------------------


class MobileCorrectionRequest(BirthNumbersRequest):
    mobile_number: str = Field(..., min_length=10, max_length=20)
    profession: str | None = Field(
        default=None,
        description="Optional profession e.g. 'it', 'business'",
    )
    target_goal: str | None = Field(
        default=None,
        description="Optional goal: general|wealth|career|marriage|foreign|education|health",
    )
    language: Literal["en", "bn", "hi"] = Field(default="bn")


class MobileCorrectionSuggestion(BaseModel):
    suggested_number: str
    prefix_kept: str
    new_suffix: str
    change_scope: Literal["last_4", "last_6"]
    new_total_sum: int
    new_single_digit: int
    compound_quality: str
    compatibility_score: int
    grade: str
    positive_pairs_added: list[str] = Field(default_factory=list)
    missing_dob_filled: list[int] = Field(default_factory=list)
    why_lucky: str


class MobileCorrectionResponse(BaseModel):
    original_number: str
    original_total_sum: int
    original_single_digit: int
    original_score: int
    needs_correction: bool
    issues_found: list[str] = Field(default_factory=list)
    recommended_roots: list[int] = Field(default_factory=list)
    recommended_compounds: list[int] = Field(default_factory=list)
    digits_to_prioritize: list[int] = Field(default_factory=list)
    digits_to_avoid: list[int] = Field(default_factory=list)
    suggestions: list[MobileCorrectionSuggestion] = Field(default_factory=list)
    non_change_remedies: list[str] = Field(default_factory=list)
    switching_protocol: list[str] = Field(default_factory=list)
    charging_direction: str = ""
    lucky_pins: list[dict[str, Any]] = Field(default_factory=list)

