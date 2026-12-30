"""Schemas for Rashi (Moon Sign), Nakshatra & Astrology calculation."""

import math
from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class RashiCalculateRequest(BaseModel):
    name: str = Field(default="", description="Name of the person")
    gender: Literal["male", "female", "other"] = Field(default="male", description="Gender")
    day: int = Field(ge=1, le=31, description="Day of birth (1-31)")
    month: int = Field(ge=1, le=12, description="Month of birth (1-12)")
    year: int = Field(ge=1800, le=2100, description="Year of birth (e.g. 2004)")
    hour: int | None = Field(
        default=12, ge=0, le=23, description="Hour of birth (0-23 in 24hr or 1-12 with period)"
    )
    minute: int | None = Field(ge=0, le=59, default=0, description="Minute of birth (0-59)")
    second: int | None = Field(ge=0, le=59, default=0, description="Second of birth (0-59)")
    period: Literal["AM", "PM", "24H"] | None = Field(
        default="PM", description="Period if 12-hour clock used"
    )
    place: str = Field(default="", description="Birth place name (e.g. Kolkata, West Bengal)")
    latitude: float | None = Field(
        default=None, ge=-90.0, le=90.0, description="Decimal latitude (-90 to +90)"
    )
    longitude: float | None = Field(
        default=None, ge=-180.0, le=180.0, description="Decimal longitude (-180 to +180)"
    )
    timezone: float = Field(
        default=5.5,
        ge=-12.0,
        le=14.0,
        description="Timezone offset from UTC in hours (e.g. +5.5 for IST)",
    )
    timezone_name: str | None = Field(
        default=None,
        description=(
            "IANA timezone name for the birth place, e.g. 'Asia/Dhaka'. When given, the "
            "exact offset is resolved at the birth instant, so daylight saving and "
            "historical changes are accounted for and the `timezone` field is ignored. "
            "When omitted the zone is derived from latitude/longitude; `timezone` is "
            "used only if neither is available."
        ),
    )
    ayanamsa: Literal[
        "lahiri",
        "bv_raman",
        "krishnamurti",
        "yukteshwar",
        "suryasiddhanta",
        "true_pushya",
        "true_mula",
    ] = Field(default="lahiri", description="Ayanamsa system to use for Sidereal calculation")
    house_system: Literal["placidus", "equal", "whole_sign", "koch"] = Field(
        default="placidus", description="House system for chart division"
    )
    chart_style: Literal["north_indian", "south_indian", "east_indian"] = Field(
        default="north_indian", description="Visual chart display style"
    )
    language: Literal["en", "bn", "hi"] = Field(
        default="en",
        description="Preferred language for output traits, cautions, and remedies (en, bn, hi)",
    )
    unknown_time: bool = Field(
        default=False,
        description="True when no birth time was given and noon was used, so the Lagna is not reliable",
    )


class PlanetPosition(BaseModel):
    name: str
    symbol: str
    sign: str
    sign_index: int
    degree_in_sign: float
    degree_formatted: str
    nakshatra: str
    pada: int
    house: int
    is_retrograde: bool = False


class RashiTraits(BaseModel):
    element: str  # Fiery / Earthy / Airy / Watery
    modality: str  # Movable (Chara) / Fixed (Sthira) / Dual (Dwisvabhava)
    polarity: str  # Masculine (Positive/Day) / Feminine (Negative/Night)
    body_parts: str
    nature: str
    overview: str
    strengths: list[str]
    cautions_and_pitfalls: list[str]  # কি কি থেকে সাবধান থাকতে হবে
    beneficial_actions_and_remedies: list[str]  # কি করলে ভালো হবে
    career_fields: list[str]
    lucky_color: str
    lucky_numbers: list[int]
    lucky_gemstone: str
    lucky_day: str
    ruling_deity: str
    compatible_rashis: list[str]


class ClientRuleEntry(BaseModel):
    """One classification group from the client's resource documents."""

    key: str
    label: str
    value: str
    definition: str
    source: str  # client file and page this group was transcribed from
    application: str | None = None  # the client's own stated predictive use


class GunaReading(BaseModel):
    source: str
    value: str
    note: str


class DisputedGuna(BaseModel):
    """The client's 01.pdf states the Guna classification twice and the two
    statements disagree for six signs. Both readings are returned rather than
    silently picking one."""

    readings: list[GunaReading] = Field(default_factory=list)
    is_disputed: bool = False
    notice: str | None = None


class ClientSignProfile(BaseModel):
    """Everything about a sign that is traceable to a client-supplied document."""

    index: int
    name_en: str
    name_sa: str
    name_bn: str
    name_hi: str
    lord: str
    classifications: list[ClientRuleEntry] = Field(default_factory=list)
    guna: DisputedGuna = Field(default_factory=DisputedGuna)
    body_parts: str = ""
    places: list[str] = Field(default_factory=list)
    trait_keywords: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)


class TimezoneResolution(BaseModel):
    """How the UTC offset used for the calculation was arrived at."""

    offset_hours: float
    offset_label: str  # e.g. "UTC+05:30"
    zone_name: str | None = None  # IANA name, e.g. "Asia/Dhaka"
    abbreviation: str | None = None  # e.g. "IST", "BST"
    source: str  # "iana" | "manual" | "default"
    is_dst: bool = False
    note: str | None = None


class HouseCusp(BaseModel):
    house: int
    longitude: float
    sign: str
    sign_index: int
    degree_in_sign: float
    degree_formatted: str


class CalculationMeta(BaseModel):
    """Audit trail for the chart, so nothing about its accuracy is implicit."""

    engine: str  # "swiss_ephemeris"
    engine_version: str | None = None
    ephemeris: str  # which ephemeris the positions came from
    ayanamsa_key: str
    house_system_key: str
    node_type: str  # "mean" | "true"
    julian_day_ut: float
    warnings: list[str] = Field(default_factory=list)


class AvakahadaChakra(BaseModel):
    gana: str  # Deva (দেব), Manushya (মনুষ্য), Rakshasa (রাক্ষস)
    yoni: str  # e.g. Horse, Elephant, Serpent, Lion, etc.
    yoni_animal: str  # Male / Female animal classification
    nadi: str  # Aadi (আদি), Madhya (মধ্য), Antya (অন্ত্য)
    varna: str  # Brahmin, Kshatriya, Vaishya, Shudra
    vashya: str  # Chatuspada, Dwipada/Nara, Jalachara, Keeta, Vanachara
    tatva: str  # Prithvi, Jala, Agni, Vayu, Akasha
    paya: str  # Gold (স্বর্ণ), Silver (রৌপ্য), Copper (তাম্র), Iron (লৌহ)


class RashiPlanetaryDignity(BaseModel):
    """Planetary exaltation, debilitation, and natural friendship matrix from client's Basics of Kundali Reading Explained."""

    exalted_planets: list[str] = Field(default_factory=list)
    debilitated_planets: list[str] = Field(default_factory=list)
    own_lord: str = ""
    moolatrikona: str = ""
    ruler_friends: list[str] = Field(default_factory=list)
    ruler_enemies: list[str] = Field(default_factory=list)
    ruler_neutrals: list[str] = Field(default_factory=list)


class ChandraBalaInfo(BaseModel):
    """Classical Lunar strength in real-time transit relative to Janma Rashi."""

    current_moon_sign_index: int
    current_moon_sign_name: str
    house_from_natal_moon: int
    is_auspicious: bool
    status_label: str
    description: str


class SadeSatiStatus(BaseModel):
    """Saturn Sade Sati & Dhaiya real-time transit status relative to Janma Rashi."""

    is_active: bool
    phase_code: str  # "rising", "peak", "setting", "kantaka", "ashtama", "none"
    phase_title: str
    saturn_sign_index: int
    saturn_sign_name: str
    saturn_house_from_moon: int
    impact_level: str  # "high", "medium", "favorable"
    description: str
    remedy_summary: str


class RashiCalculateResponse(BaseModel):
    name: str
    gender: str
    birth_date_formatted: str
    birth_time_formatted: str
    birth_place: str
    latitude: float
    longitude: float
    timezone: float
    ayanamsa_name: str
    ayanamsa_degrees: float

    # Moon Sign (Rashi) Details
    rashi_index: int  # 0 to 11
    rashi_name_en: str
    rashi_name_hi: str
    rashi_name_bn: str
    rashi_symbol: str
    rashi_lord: str

    # Exact moon coordinates
    moon_sidereal_longitude: float
    moon_degree_in_sign: float
    moon_degree_formatted: str  # e.g. 17° 55' 58"

    # Nakshatra Details
    nakshatra_index: int  # 0 to 26
    nakshatra_name: str
    nakshatra_pada: int  # 1 to 4
    nakshatra_lord: str  # Star Lord (KP)
    kp_sub_lord: str  # Sub Lord (KP)

    # Ascendant (Lagna)
    ascendant_longitude: float
    ascendant_rashi_index: int
    ascendant_rashi_name_en: str
    ascendant_degree_formatted: str

    # Comprehensive traits & client rules
    traits: RashiTraits
    # Set when the lucky stone belongs to the Badhak planet of this Lagna: {en, bn, hi}
    gemstone_caution: dict[str, str] | None = None

    # Chart planets and house placements
    planets: list[PlanetPosition]
    house_system: str
    chart_style: str
    selected_language: str = "en"
    translations: dict[str, Any] = Field(default_factory=dict)

    is_preview: bool = False
    is_locked: bool = False
    unlock_coins: int = 0
    pdf_coins: int = 0
    locked_sections: list[str] = Field(default_factory=list)
    guest_previews_remaining: int | None = None
    coins_spent: int = 0
    wallet_balance: int | None = None

    # Rules traceable to the client's own resource documents
    client_rules: ClientSignProfile | None = None
    ascendant_client_rules: ClientSignProfile | None = None
    kp_reference: dict[str, Any] = Field(default_factory=dict)

    # Extended Classical Precision Fields (Avakahada, Navamsha, Chandra Lagna, Chandra Bala, Sade Sati)
    avakahada_chakra: AvakahadaChakra | None = None
    namakshar: str = ""
    navamsha_rashi_index: int = 0
    navamsha_rashi_name_en: str = ""
    navamsha_rashi_name_bn: str = ""
    navamsha_rashi_name_hi: str = ""
    is_vargottama: bool = False
    planetary_dignity: RashiPlanetaryDignity | None = None
    chandra_lagna_planets: list[PlanetPosition] = Field(default_factory=list)
    chandra_bala: ChandraBalaInfo | None = None
    sade_sati_status: SadeSatiStatus | None = None

    # Transparency: how the offset was derived, the real cusps, and engine details
    timezone_resolution: TimezoneResolution | None = None
    house_cusps: list[HouseCusp] = Field(default_factory=list)
    calculation: CalculationMeta | None = None


# =============================================================================
# Birth Star & Nakshatra Calculator Schemas
# =============================================================================


class NakshatraCalculateRequest(BaseModel):
    name: str = Field(default="", description="Name of the native")
    gender: Literal["male", "female", "other"] = Field(default="male", description="Gender")
    day: int = Field(ge=1, le=31, description="Day of birth (1-31)")
    month: int = Field(ge=1, le=12, description="Month of birth (1-12)")
    year: int = Field(ge=1800, le=2100, description="Year of birth (e.g. 2004)")
    hour: int | None = Field(
        default=12, ge=0, le=23, description="Hour of birth (0-23 in 24hr or 1-12 with period)"
    )
    minute: int | None = Field(ge=0, le=59, default=0, description="Minute of birth (0-59)")
    second: int | None = Field(ge=0, le=59, default=0, description="Second of birth (0-59)")
    period: Literal["AM", "PM", "24H"] | None = Field(
        default="PM", description="Period if 12-hour clock used"
    )
    place: str = Field(default="", description="Birth place name (e.g. Kolkata, West Bengal)")
    latitude: float | None = Field(
        default=None, ge=-90.0, le=90.0, description="Decimal latitude (-90 to +90)"
    )
    longitude: float | None = Field(
        default=None, ge=-180.0, le=180.0, description="Decimal longitude (-180 to +180)"
    )
    timezone: float = Field(
        default=5.5,
        ge=-12.0,
        le=14.0,
        description="Timezone offset from UTC in hours (e.g. +5.5 for IST)",
    )
    timezone_name: str | None = Field(
        default=None,
        description=(
            "IANA timezone name for the birth place, e.g. 'Asia/Dhaka'. When given, the "
            "exact offset is resolved at the birth instant, so daylight saving and "
            "historical changes are accounted for and the `timezone` field is ignored. "
            "When omitted the zone is derived from latitude/longitude; `timezone` is "
            "used only if neither is available."
        ),
    )
    ayanamsa: Literal[
        "lahiri",
        "bv_raman",
        "krishnamurti",
        "yukteshwar",
        "suryasiddhanta",
        "true_pushya",
        "true_mula",
    ] = Field(default="lahiri", description="Ayanamsa system to use for Sidereal calculation")
    language: Literal["en", "bn", "hi"] = Field(
        default="en",
        description="Preferred language for output traits, cautions, and remedies (en, bn, hi)",
    )
    unknown_time: bool = Field(
        default=False,
        description="True when the native's exact birth time is unknown and noon fallback was used",
    )
    node_type: Literal["mean", "true"] = Field(
        default="mean",
        description="Lunar node convention: 'mean' (traditional) or 'true' (oscillating)",
    )


class NakshatraPadaDetail(BaseModel):
    pada: int
    rashi_index: int
    rashi_name_en: str
    rashi_name_bn: str
    rashi_name_hi: str
    navamsha_sign: str
    navamsha_sign_bn: str | None = None
    navamsha_sign_hi: str | None = None
    namakshar: str
    namakshar_en: str
    namakshar_bn: str
    namakshar_hi: str
    is_native_pada: bool = False


class TarabalaItem(BaseModel):
    tara_index: (
        int  # 1 to 9 (Janma, Sampat, Vipat, Kshema, Pratyak, Sadhana, Naidhana, Mitra, Param Mitra)
    )
    tara_name: str
    tara_name_en: str | None = None
    tara_name_bn: str
    tara_name_hi: str
    is_auspicious: bool
    significance: str
    significance_en: str | None = None
    significance_bn: str | None = None
    significance_hi: str | None = None
    nakshatras: list[str]
    nakshatras_en: list[str] = Field(default_factory=list)
    nakshatras_bn: list[str] = Field(default_factory=list)
    nakshatras_hi: list[str] = Field(default_factory=list)


class NakshatraTraits(BaseModel):
    overview: str
    strengths: list[str]
    cautions_and_pitfalls: list[str]  # কি কি থেকে সাবধান থাকতে হবে
    beneficial_actions_and_remedies: list[str]  # কি করলে ভালো হবে
    career_fields: list[str]
    lucky_color: str
    lucky_numbers: list[int]
    lucky_gemstone: str
    ruling_deity: str
    symbol: str
    sacred_tree: str
    beej_mantra: str


class PanchangElement(BaseModel):
    index: int
    name: str
    name_en: str
    percentage_elapsed: float | None = None


class TithiDetail(PanchangElement):
    paksha: str
    paksha_en: str


class BirthPanchang(BaseModel):
    """The panchang elements the client's own reference report lists."""

    tithi: TithiDetail
    yoga: PanchangElement
    karana: PanchangElement
    yunja: PanchangElement
    sunrise: str | None = None
    sunset: str | None = None


class DisputedValue(BaseModel):
    """A value we compute but cannot yet source or verify.

    Used where a rule could not be confirmed against any client document AND our
    computed answer disagrees with the client's own reference output. Showing the
    value with the disagreement attached is more useful than silently showing a
    figure we know is contested.
    """

    value: str
    is_disputed: bool = False
    notice: str | None = None
    evidence: list[str] = Field(default_factory=list)


class NakshatraTechnique(BaseModel):
    """One predictive technique from the client's nakshatra books."""

    technique_no: int
    theme: str
    theme_local: str | None = None
    rule: str
    source: str  # book and technique number
    because: list[str] = Field(default_factory=list)  # why it applies to this chart
    because_local: list[str] = Field(default_factory=list)


class NakshatraBookReference(BaseModel):
    """The chapter-opener block as the client's book prints it."""

    lord: str
    deity: str
    symbol: str
    padas: str
    source: str


class ClientNakshatraRules(BaseModel):
    """Techniques from the client's books, evaluated against this chart."""

    nakshatra_index: int
    nakshatra_name: str
    nakshatra_name_local: str | None = None
    has_client_source: bool
    matched: list[NakshatraTechnique] = Field(default_factory=list)
    not_matched: list[NakshatraTechnique] = Field(default_factory=list)
    total_available: int = 0
    is_afflicted: bool = False
    affliction_reasons: list[str] = Field(default_factory=list)
    affliction_reasons_local: list[str] = Field(default_factory=list)
    book_reference: NakshatraBookReference | None = None
    classical_techniques: list[NakshatraTechnique] = Field(default_factory=list)
    unavailable_note: str | None = None


class GandantaInfo(BaseModel):
    is_gandanta: bool = False
    gandanta_type: str | None = None
    junction_name_en: str | None = None
    junction_name_bn: str | None = None
    junction_name_hi: str | None = None
    severity: str | None = None
    description_en: str | None = None
    description_bn: str | None = None
    description_hi: str | None = None
    remedies_en: list[str] = Field(default_factory=list)
    remedies_bn: list[str] = Field(default_factory=list)
    remedies_hi: list[str] = Field(default_factory=list)


class PushkaraInfo(BaseModel):
    is_pushkara_navamsha: bool = False
    is_pushkara_bhaga: bool = False
    navamsha_sign_en: str = ""
    navamsha_sign_bn: str = ""
    navamsha_sign_hi: str = ""
    pada_number: int = 1
    degree_in_sign: float = 0.0
    degree_in_sign_formatted: str = ""
    significance_en: str = ""
    significance_bn: str = ""
    significance_hi: str = ""


class DashaBalanceAtBirth(BaseModel):
    dasha_lord_en: str = ""
    dasha_lord_bn: str = ""
    dasha_lord_hi: str = ""
    total_cycle_years: int = 0
    balance_years: int = 0
    balance_months: int = 0
    balance_days: int = 0
    balance_formatted_en: str = ""
    balance_formatted_bn: str = ""
    balance_formatted_hi: str = ""
    elapsed_percentage: float = 0.0
    remaining_percentage: float = 0.0


class DailyTaraBalaInfo(BaseModel):
    current_moon_nakshatra_index: int = 0
    current_moon_nakshatra_name_en: str = ""
    current_moon_nakshatra_name_bn: str = ""
    current_moon_nakshatra_name_hi: str = ""
    tara_step: int = 1
    tara_name_en: str = ""
    tara_name_bn: str = ""
    tara_name_hi: str = ""
    is_auspicious: bool = True
    status_label_en: str = ""
    status_label_bn: str = ""
    status_label_hi: str = ""
    guidance_en: str = ""
    guidance_bn: str = ""
    guidance_hi: str = ""
    # The Moon's stay in this star, and the star after it (UTC instants).
    since_utc: str = ""
    until_utc: str = ""
    next_nakshatra_index: int = 0
    next_nakshatra_name_en: str = ""
    next_nakshatra_name_bn: str = ""
    next_nakshatra_name_hi: str = ""
    next_tara_step: int = 1
    next_tara_name_en: str = ""
    next_tara_name_bn: str = ""
    next_tara_name_hi: str = ""
    next_is_auspicious: bool = True


class NakshatraDispositionInfo(BaseModel):
    disposition_en: str = ""
    disposition_bn: str = ""
    disposition_hi: str = ""
    gunas_en: str = ""
    gunas_bn: str = ""
    gunas_hi: str = ""
    caste_varna_en: str = ""
    caste_varna_bn: str = ""
    caste_varna_hi: str = ""
    gender_en: str = ""
    gender_bn: str = ""
    gender_hi: str = ""
    direction_en: str = ""
    direction_bn: str = ""
    direction_hi: str = ""
    sacred_bird_en: str = ""
    sacred_bird_bn: str = ""
    sacred_bird_hi: str = ""
    suitable_activities_en: list[str] = Field(default_factory=list)
    suitable_activities_bn: list[str] = Field(default_factory=list)
    suitable_activities_hi: list[str] = Field(default_factory=list)


class NakshatraCalculateResponse(BaseModel):
    name: str
    gender: str
    birth_date_formatted: str
    birth_time_formatted: str
    birth_place: str
    latitude: float
    longitude: float
    timezone: float
    ayanamsa_name: str
    ayanamsa_degrees: float

    # Nakshatra Core
    nakshatra_index: int  # 0 to 26
    nakshatra_name_en: str
    nakshatra_name_bn: str
    nakshatra_name_hi: str
    pada: int  # 1 to 4
    star_lord: str  # Vimshottari Lord (e.g. Ketu, Venus, etc.)
    kp_sub_lord: str  # KP Sub-Lord

    # Astronomical Coordinates
    moon_sidereal_longitude: float
    moon_degree_in_nakshatra: float
    moon_degree_in_nakshatra_formatted: str
    moon_degree_in_pada: float
    moon_degree_in_pada_formatted: str
    nakshatra_elapsed_percentage: float

    # Moon Rashi
    rashi_index: int
    rashi_name_en: str
    rashi_name_bn: str
    rashi_name_hi: str
    rashi_lord: str

    # Sacred & Classical Classifications
    symbol: str
    deity: str
    sacred_tree: str
    beej_mantra: str
    current_namakshar: str

    # Avakahada Chakra
    avakahada: AvakahadaChakra

    # All 4 Padas of this Nakshatra
    padas: list[NakshatraPadaDetail]

    # Tarabala (9 Taras with 27 stars)
    tarabala: list[TarabalaItem]

    # Traits & Remedies in selected language
    traits: NakshatraTraits
    # Set when the lucky stone belongs to the Badhak planet of this Lagna: {en, bn, hi}
    gemstone_caution: dict[str, str] | None = None

    selected_language: str = "en"
    translations: dict[str, Any] = Field(default_factory=dict)

    is_preview: bool = False
    is_locked: bool = False
    unlock_coins: int = 0
    pdf_coins: int = 0
    locked_sections: list[str] = Field(default_factory=list)
    guest_previews_remaining: int | None = None
    coins_spent: int = 0
    wallet_balance: int | None = None

    # Panchang elements the client's reference report lists
    panchang: BirthPanchang | None = None

    # Paya is computed but disputed - see DisputedValue
    paya: DisputedValue | None = None

    # Techniques from the client's own nakshatra books, applied to this chart
    client_rules: ClientNakshatraRules | None = None

    # Classifications for the Moon's rashi, from the client's 01.pdf
    rashi_client_rules: ClientSignProfile | None = None

    # Classical Advancements: Gandanta, Pushkara, Dasha Balance, Daily Live Tara Bala, Disposition
    gandanta: GandantaInfo = Field(default_factory=GandantaInfo)
    pushkara: PushkaraInfo = Field(default_factory=PushkaraInfo)
    dasha_balance: DashaBalanceAtBirth = Field(default_factory=DashaBalanceAtBirth)
    daily_tara_bala: DailyTaraBalaInfo = Field(default_factory=DailyTaraBalaInfo)
    disposition: NakshatraDispositionInfo = Field(default_factory=NakshatraDispositionInfo)

    # Transparency: how the offset was derived and what engine produced the chart
    timezone_resolution: TimezoneResolution | None = None
    calculation: CalculationMeta | None = None

    # The chart the techniques were evaluated against
    planets: list[PlanetPosition] = Field(default_factory=list)
    ascendant_longitude: float | None = None
    ascendant_rashi_index: int | None = None
    ascendant_rashi_name_en: str | None = None
    ascendant_rashi_name_bn: str | None = None
    ascendant_rashi_name_hi: str | None = None
    ascendant_nakshatra_index: int | None = None
    ascendant_nakshatra_name: str | None = None
    ascendant_nakshatra_name_bn: str | None = None
    ascendant_nakshatra_name_hi: str | None = None
    ascendant_pada: int | None = None
    is_birth_time_estimated: bool = False

    # Advanced Client Resource & Classical Engines
    kalapurusha_body_part: dict[str, Any] | None = None
    medical_astro_profile: dict[str, Any] | None = None
    panchak_status: dict[str, Any] | None = None
    abhijit_status: dict[str, Any] | None = None
    partner_compatibility: list[dict[str, Any]] = Field(default_factory=list)
    thirty_day_tara_calendar: list[dict[str, Any]] = Field(default_factory=list)
    other_planet_nakshatra_insights: list[dict[str, Any]] = Field(default_factory=list)
    namakshar_sound_profile: dict[str, Any] | None = None
    kp_nakshatra_profile: dict[str, Any] | None = None


# =============================================================================
# KP Astrology (Krishnamurti Paddhati) Schemas
# =============================================================================


class KPCalculateRequest(BaseModel):
    name: str = Field(default="", description="Name of the native")
    gender: Literal["male", "female", "other"] = Field(default="male", description="Gender")
    day: int = Field(ge=1, le=31, description="Day of birth (1-31)")
    month: int = Field(ge=1, le=12, description="Month of birth (1-12)")
    year: int = Field(ge=1800, le=2100, description="Year of birth (e.g. 2004)")
    hour: int | None = Field(
        default=12, ge=0, le=23, description="Hour of birth (0-23 in 24hr or 1-12 with period)"
    )
    minute: int | None = Field(ge=0, le=59, default=0, description="Minute of birth (0-59)")
    second: int | None = Field(ge=0, le=59, default=0, description="Second of birth (0-59)")
    period: Literal["AM", "PM", "24H"] | None = Field(
        default="PM", description="Period if 12-hour clock used"
    )
    place: str = Field(default="", description="Birth place name (e.g. Kolkata, West Bengal)")
    latitude: float | None = Field(
        default=None, ge=-90.0, le=90.0, description="Decimal latitude (-90 to +90)"
    )
    longitude: float | None = Field(
        default=None, ge=-180.0, le=180.0, description="Decimal longitude (-180 to +180)"
    )
    timezone: float = Field(
        default=5.5,
        ge=-12.0,
        le=14.0,
        description="Timezone offset from UTC in hours",
    )
    timezone_name: str | None = Field(
        default=None,
        description=(
            "IANA timezone name for the birth place, e.g. 'Asia/Dhaka'. When given, the "
            "exact offset is resolved at the birth instant, so daylight saving and "
            "historical changes are accounted for and the `timezone` field is ignored. "
            "When omitted the zone is derived from latitude/longitude; `timezone` is "
            "used only if neither is available."
        ),
    )
    ayanamsa: Literal[
        "krishnamurti",
        "kp_new",
        "lahiri",
        "bv_raman",
        "yukteshwar",
        "suryasiddhanta",
        "true_pushya",
    ] = Field(default="krishnamurti", description="Ayanamsa system (KP Krishnamurti by default)")
    house_system: Literal["placidus", "equal", "whole_sign", "koch"] = Field(
        default="placidus", description="House system (Placidus for KP)"
    )
    language: Literal["en", "bn", "hi"] = Field(
        default="en", description="Output language (en, bn, hi)"
    )
    horary_number: int | None = Field(
        default=None, ge=1, le=249, description="Optional KP Horary Seed Number between 1 and 249"
    )
    query_timezone: float | None = Field(
        default=None,
        ge=-12.0,
        le=14.0,
        description="Optional Casting Time observer timezone offset in hours for Horary / Ruling Planets",
    )
    target_date: str | None = Field(
        default=None,
        description="Optional YYYY-MM-DD target date to evaluate running Dasha & transits at any past or future date",
    )


class KPPanchang(BaseModel):
    julian_day: int
    ayanamsa_name: str
    ayanamsa_degrees: float
    house_system: str
    sunrise: str
    sunset: str
    tithi: str
    yoga: str
    karana: str
    day_name: str
    vedic_day_name: str
    balance_dasha: str
    ascendant_sign: str
    ascendant_lord: str
    ascendant_degree: float
    ascendant_degree_formatted: str
    moon_rashi: str
    moon_rashi_lord: str
    moon_nakshatra: str
    moon_nakshatra_lord: str
    moon_degree_formatted: str


class KPRulingPlanets(BaseModel):
    lagna_rashi_lord: str
    lagna_nakshatra_lord: str
    lagna_sub_lord: str
    moon_rashi_lord: str
    moon_nakshatra_lord: str
    moon_sub_lord: str
    day_lord: str
    date_formatted: str
    time_formatted: str
    is_lagna_star_retrograde: bool = False
    is_moon_star_retrograde: bool = False
    discarded_planets: list[str] = Field(default_factory=list)
    fruitful_planets: list[str] = Field(default_factory=list)


class KPCuspDetail(BaseModel):
    cusp: int  # 1 to 12
    longitude: float
    degree_formatted: str
    sign: str
    sign_index: int
    sign_lord: str
    star_lord: str
    sub_lord: str
    sub_sub_lord: str = ""


class KPPlanetDetail(BaseModel):
    name: str
    symbol: str
    code: str
    longitude: float
    degree_in_sign: float
    degree_formatted: str
    sign: str
    sign_index: int
    nakshatra: str
    pada: int
    sign_lord: str
    star_lord: str
    sub_lord: str
    sub_sub_lord: str = ""
    rashi_house: int  # 1 to 12 in Rashi chart
    bhav_house: int  # 1 to 12 in Nirayana Bhava Chalit chart
    is_retrograde: bool = False
    is_untenanted: bool = False


class KPDashaInsight(BaseModel):
    overview: str
    career_and_wealth: str
    favorable_actions: list[str]
    cautions_and_pitfalls: list[str]
    remedies: list[str]
    lucky_day: str
    lucky_color: str
    deity: str
    beej_mantra: str
    gayatri_mantra: str


class KPDashaPeriod(BaseModel):
    lord: str
    level: int  # 1: Mahadasha, 2: Antardasha, 3: Pratyantardasha, 4: Sookshma, 5: Pran
    start_date: str
    end_date: str
    duration: str
    is_current: bool = False
    start_time: str = ""
    end_time: str = ""
    insight: KPDashaInsight | None = None
    sub_periods: list["KPDashaPeriod"] = Field(default_factory=list)


# -----------------------------------------------------------------------------
# Advanced KP Models (Significators, CSL Life Events, Horary, Aspects, Badhaka)
# -----------------------------------------------------------------------------


class KPPlanetSignificator(BaseModel):
    planet: str
    level_a: list[int] = Field(default_factory=list)  # Houses occupied by star lord (strongest)
    level_b: list[int] = Field(default_factory=list)  # House occupied by the planet
    level_c: list[int] = Field(default_factory=list)  # Houses owned by star lord
    level_d: list[int] = Field(default_factory=list)  # Houses owned by the planet
    all_signified_houses: list[int] = Field(default_factory=list)


class KPHouseSignificator(BaseModel):
    house: int
    level_a: list[str] = Field(default_factory=list)  # Planets in star of planets in this house
    level_b: list[str] = Field(default_factory=list)  # Planets occupying this house
    level_c: list[str] = Field(default_factory=list)  # Planets in star of house lord
    level_d: list[str] = Field(default_factory=list)  # House lord itself


class KPEventAnalysisItem(BaseModel):
    category: str  # "career", "marriage", "wealth", "property", "health", "foreign"
    title: str
    primary_cusp: int
    cuspal_sub_lord: str
    csl_star_lord: str
    csl_sub_lord: str
    favorable_houses: list[int] = Field(default_factory=list)
    unfavorable_houses: list[int] = Field(default_factory=list)
    signified_houses: list[int] = Field(default_factory=list)
    promise_score: int = 50  # 0 to 100
    verdict: str = ""
    description: str = ""
    timing_hint: str = ""


class KPAspectItem(BaseModel):
    planet_1: str
    planet_2: str
    aspect_name: str  # Conjunction, Sextile, Square, Trine, Opposition
    aspect_symbol: str
    angle_degrees: float
    orb_degrees: float
    nature: str  # Harmonious, Challenging, Neutral
    significance: str


class KPBadhakaMarakaInfo(BaseModel):
    ascendant_type: str  # Movable, Fixed, Dual
    badhaka_house: int  # 11 for Movable, 9 for Fixed, 7 for Dual
    badhaka_sign: str
    badhaka_lord: str
    maraka_houses: list[int] = Field(default_factory=lambda: [2, 7])
    maraka_lords: list[str] = Field(default_factory=list)
    badhaka_planets: list[str] = Field(default_factory=list)
    maraka_planets: list[str] = Field(default_factory=list)
    notes: str = ""


class KPHoraryInfo(BaseModel):
    horary_number: int  # 1 to 249
    sub_start_degree: float
    sub_end_degree: float
    sub_span_formatted: str
    sign: str
    sign_lord: str
    star_lord: str
    sub_lord: str
    sub_sub_lord: str


class KPRemedyItem(BaseModel):
    planet: str
    house_involved: int
    problem: str
    lal_kitab_upaya: str
    vedic_mantra: str
    charity_recommendation: str


class CurrentRunningDashaInfo(BaseModel):
    mahadasha: str
    antardasha: str
    pratyantardasha: str
    sookshma_dasha: str = ""
    pran_dasha: str = ""
    active_path: str = ""
    md_start: str = ""
    md_end: str = ""
    ad_start: str = ""
    ad_end: str = ""
    pd_start: str = ""
    pd_end: str = ""
    sd_start: str = ""
    sd_end: str = ""
    pran_start: str = ""
    pran_end: str = ""
    remaining_days_ad: int = 0
    remaining_days_md: int = 0
    percentage_completed_ad: float = 0.0
    percentage_completed_md: float = 0.0
    # The same edges as exact UTC instants (ISO 8601), for a countdown.
    md_start_at: str = ""
    md_end_at: str = ""
    ad_start_at: str = ""
    ad_end_at: str = ""
    pd_start_at: str = ""
    pd_end_at: str = ""
    sd_start_at: str = ""
    sd_end_at: str = ""
    pran_start_at: str = ""
    pran_end_at: str = ""
    sookshma_periods: list[KPDashaPeriod] = Field(default_factory=list)
    pran_periods: list[KPDashaPeriod] = Field(default_factory=list)


class DashaSandhiChidraInfo(BaseModel):
    is_in_chidra_dasha: bool = False
    is_in_dasha_sandhi: bool = False
    sandhi_phase: str = ""  # "approaching", "fresh" or "" when in no sandhi
    chidra_message: str = ""
    sandhi_message: str = ""
    current_md_lord: str = ""
    next_md_lord: str = ""
    transition_date: str = ""
    days_to_transition: int = 0
    days_since_transition: int | None = None  # None for the Mahadasha running at birth
    alert_severity: str = "none"  # "none", "warning", "critical"
    precautions: list[str] = Field(default_factory=list)
    remedial_measures: list[str] = Field(default_factory=list)


class PersonalizedDashaPhalaItem(BaseModel):
    planet: str
    lagna: str
    functional_nature: (
        str  # "Yogakaraka", "Functional Benefic", "Functional Malefic", "Maraka", "Neutral"
    )
    houses_owned: list[int] = Field(default_factory=list)
    house_placed: int = 1
    sign_placed: str = ""
    dignity: str = (
        ""  # "Exalted", "Moolatrikona", "Own Sign", "Friendly", "Neutral", "Enemy", "Debilitated"
    )
    is_retrograde: bool = False
    favorability_score: int = 50  # 0 to 100
    overall_impact: str = ""
    career_impact: str = ""
    wealth_impact: str = ""
    relationship_impact: str = ""
    health_impact: str = ""
    gemstone_warning: str = ""
    recommended_remedy: str = ""


class YoginiPeriodItem(BaseModel):
    name: str
    ruler_planet: str
    duration_years: int
    start_date: str
    end_date: str
    is_current: bool = False
    nature: str = ""  # "Benefic", "Malefic", "Neutral"
    significance: str = ""
    sub_periods: list["YoginiPeriodItem"] = Field(default_factory=list)


class YoginiDashaSystem(BaseModel):
    birth_nakshatra: str = ""
    starting_yogini: str = ""
    balance_str: str = ""
    current_yogini: str = ""
    current_sub_yogini: str = ""
    current_cycle_number: int = 1
    periods: list[YoginiPeriodItem] = Field(default_factory=list)
    verdict: str = ""


class DashaTransitSynergy(BaseModel):
    md_lord: str = ""
    md_transit_sign: str = ""
    md_transit_house_from_moon: int = 1
    md_transit_nature: str = ""
    ad_lord: str = ""
    ad_transit_sign: str = ""
    ad_transit_house_from_moon: int = 1
    ad_transit_nature: str = ""
    sade_sati_active: bool = False
    sade_sati_phase: str = "None"
    sade_sati_description: str = ""
    synergy_verdict: str = ""
    synergy_score: int = 50


class DashaTimelineSegment(BaseModel):
    lord: str
    start_date: str
    end_date: str
    age_start: int
    age_end: int
    duration_years: float
    nature: str = "neutral"  # "favorable", "neutral", "challenging"
    favorability_score: int = 50
    theme: str = ""
    is_current: bool = False


class UnifiedEventDashaWindow(BaseModel):
    md_lord: str
    ad_lord: str
    pd_lord: str = ""
    md_lord_local: str = ""
    ad_lord_local: str = ""
    pd_lord_local: str = ""
    start_date: str
    end_date: str
    matched_houses: list[int] = Field(default_factory=list)
    double_transit_overlap: bool = False
    is_current: bool = False


class UnifiedEventTimingItem(BaseModel):
    question_key: str  # "marriage" | "career_vs_business" | "foreign" | "property_wealth"
    question_title: str
    promise_status: Literal["yes", "conditional", "no"]
    answer_badge: str
    recommendation_tag: str = ""
    primary_cusp: int
    cuspal_sub_lord: str
    cuspal_sub_lord_local: str = ""
    csl_star_lord: str = ""
    csl_star_lord_local: str = ""
    golden_rule_house: int | None = None
    favorable_houses: list[int] = Field(default_factory=list)
    negating_houses: list[int] = Field(default_factory=list)
    signified_houses: list[int] = Field(default_factory=list)
    promise_score: int
    sav_bindus: int = 28
    sav_strength: str = ""
    primary_date_range: str = ""
    timing_windows: list[UnifiedEventDashaWindow] = Field(default_factory=list)
    double_transit_active: bool = False
    summary: str
    timing_verdict: str


class KPCalculateResponse(BaseModel):
    name: str
    gender: str
    birth_date_formatted: str
    birth_time_formatted: str
    birth_place: str
    latitude: float
    longitude: float
    timezone: float

    # Core KP Sections
    panchang: KPPanchang
    ruling_planets_dob: KPRulingPlanets
    ruling_planets_casting: KPRulingPlanets
    cusps: list[KPCuspDetail]
    planets: list[KPPlanetDetail]
    dashas: list[KPDashaPeriod]

    # Advanced KP Capabilities
    untenanted_planets: list[str] = Field(default_factory=list)
    planet_significators: list[KPPlanetSignificator] = Field(default_factory=list)
    house_significators: list[KPHouseSignificator] = Field(default_factory=list)
    life_events: list[KPEventAnalysisItem] = Field(default_factory=list)
    unified_event_timing: list[UnifiedEventTimingItem] = Field(default_factory=list)
    aspects: list[KPAspectItem] = Field(default_factory=list)
    badhaka_maraka: KPBadhakaMarakaInfo | None = None
    horary_details: KPHoraryInfo | None = None
    remedies: list[KPRemedyItem] = Field(default_factory=list)
    kp_extensions: dict[str, Any] = Field(default_factory=dict)

    # Advanced Dasha Capabilities
    evaluated_at: str | None = None  # the moment the running periods are read at, UTC
    timezone_name: str | None = None  # the clock the dasha dates and times are written on
    current_running_dasha: CurrentRunningDashaInfo | None = None
    dasha_sandhi_chidra: DashaSandhiChidraInfo | None = None
    personalized_dasha_phala: list[PersonalizedDashaPhalaItem] = Field(default_factory=list)
    yogini_dasha: YoginiDashaSystem | None = None
    dasha_transit_synergy: DashaTransitSynergy | None = None
    dasha_life_timeline: list[DashaTimelineSegment] = Field(default_factory=list)
    dasha_extensions: dict[str, Any] = Field(default_factory=dict)

    selected_language: str = "en"
    translations: dict[str, Any] = Field(default_factory=dict)

    is_preview: bool = False
    is_locked: bool = False
    unlock_coins: int = 0
    pdf_coins: int = 0
    locked_sections: list[str] = Field(default_factory=list)
    guest_previews_remaining: int | None = None
    coins_spent: int = 0
    wallet_balance: int | None = None


# =============================================================================
# Kundli & Planetary Position Schemas
# =============================================================================


class KundliCalculateRequest(BaseModel):
    name: str = Field(default="Native", description="Name of native")
    gender: Literal["male", "female", "other"] = Field(default="male")
    day: int = Field(ge=1, le=31)
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=1800, le=2100)
    hour: int | None = Field(default=12, ge=0, le=23)
    minute: int | None = Field(default=0, ge=0, le=59)
    second: int | None = Field(default=0, ge=0, le=59)
    period: Literal["AM", "PM", "24H"] | None = Field(default="PM")
    place: str = Field(default="Kolkata, West Bengal, India")
    latitude: float | None = Field(default=22.5726, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=88.3639, ge=-180.0, le=180.0)
    timezone: float = Field(default=5.5, ge=-12.0, le=14.0)
    timezone_name: str | None = Field(
        default=None,
        description=(
            "IANA timezone name for the birth place. When given, the exact offset is "
            "resolved at the birth instant and `timezone` is ignored."
        ),
    )
    ayanamsa: Literal[
        "lahiri",
        "krishnamurti",
        "bv_raman",
        "yukteshwar",
        "suryasiddhanta",
        "true_pushya",
    ] = Field(default="lahiri")
    house_system: Literal["placidus", "equal", "whole_sign", "koch"] = Field(default="placidus")
    chart_style: Literal["north_indian", "south_indian", "east_indian", "wheel"] = Field(
        default="north_indian"
    )
    language: Literal["en", "bn", "hi"] = Field(default="en")
    preview_mode: bool = Field(
        default=False,
        description="When true (or for guests), returns free preview with server-redacted locked sections instead of charging upfront.",
    )

    @field_validator("timezone", mode="before")
    @classmethod
    def _coerce_timezone(cls, v: Any) -> float:
        if v is None or v == "":
            return 5.5
        try:
            val = float(v)
            if math.isnan(val):
                return 5.5
            return val
        except (ValueError, TypeError):
            return 5.5

    @field_validator("gender", mode="before")
    @classmethod
    def _coerce_gender(cls, v: Any) -> str:
        if isinstance(v, str):
            v_lower = v.strip().lower()
            if v_lower in ("male", "m"):
                return "male"
            if v_lower in ("female", "f"):
                return "female"
            if v_lower in ("other", "o"):
                return "other"
        return "male"

    @field_validator("chart_style", mode="before")
    @classmethod
    def _coerce_chart_style(cls, v: Any) -> str:
        if isinstance(v, str):
            v_lower = v.strip().lower()
            if v_lower in ("north", "north_indian"):
                return "north_indian"
            if v_lower in ("south", "south_indian"):
                return "south_indian"
            if v_lower in ("east", "east_indian"):
                return "east_indian"
            if v_lower == "wheel":
                return "wheel"
        return "north_indian"


class KundliPersonalDetails(BaseModel):
    name: str
    gender: str
    date_of_birth: str
    time_of_birth: str
    day: str
    vedic_day: str


class KundliAstronomicalInfo(BaseModel):
    julian_day: int
    ayan_type: str
    house_system: str
    place: str
    longitude_formatted: str
    latitude_formatted: str


class KundliAstroPositions(BaseModel):
    asc_lord: str
    asc: str
    yoga: str
    tithi: str
    sunset: str
    sunrise: str


class KundliPlanetaryInfo(BaseModel):
    bal_dasa: str
    karan: str
    nakshatra_lord: str
    nakshatra: str
    rasi_lord: str
    rasi: str
    varna: str = ""
    vashya: str = ""
    yoni: str = ""
    gana: str = ""
    nadi: str = ""
    paya: str = ""
    tatwa: str = ""
    name_alphabet: str = ""


class KundliChartPlanet(BaseModel):
    name: str
    symbol: str
    code: str
    degree: int
    sign_num: int  # 1 (Aries) to 12 (Pisces) for D1
    house_num: int  # 1 to 12 in D1 Lagna chart
    d9_sign_num: int  # 1 to 12 in D9 Navamsa chart
    d9_house_num: int  # 1 to 12 relative to D9 Lagna
    is_retrograde: bool = False


class KundliTableRow(BaseModel):
    name: str  # "Lagna", "Sun", "house 1"
    longitude_formatted: str  # "21° Leo 35 ' 55\""
    sign: str
    nakshatra: str
    nakshatra_lord: str
    pada: int
    sub_lord: str
    full_degree_formatted: str  # "141° 35 ' 55\""


class KundliDashaPratyantar(BaseModel):
    lord: str
    lord_bn: str = ""
    start_date: str = ""
    end_date: str = ""
    is_current: bool = False


class KundliDashaAntar(BaseModel):
    lord: str
    duration: str
    end_date: str
    start_date: str = ""
    is_current: bool = False
    pratyantardashas: list[KundliDashaPratyantar] = Field(default_factory=list)


class KundliDashaCard(BaseModel):
    title: str  # "Balance Mahadasha: Saturn 6 Y 0 M 6 D" or "Mahadasha: Mercury - 17 Years"
    lord: str
    years: int
    start_date: str = ""
    end_date: str = ""
    is_current: bool = False
    antardashas: list[KundliDashaAntar] = Field(default_factory=list)


class KundliYogaItem(BaseModel):
    name: (
        str  # "Mangalik", "Kaal Sarp Dosh", "Budhaditya Yoga", "Gaja Kesari Yoga", "Kemadruma Yoga"
    )
    is_present: bool
    description: str
    description_en: str = ""
    description_bn: str = ""
    description_hi: str = ""
    auspicious: bool


class KundliActiveYogaDetail(BaseModel):
    name: str
    name_bn: str = ""
    name_hi: str = ""
    description: str
    description_en: str = ""
    description_bn: str = ""
    description_hi: str = ""
    effects: str
    effects_en: str = ""
    effects_bn: str = ""
    effects_hi: str = ""


class PlanetaryDignityItem(BaseModel):
    planet: str
    planet_bn: str
    planet_hi: str
    sign: str
    sign_bn: str
    sign_hi: str | None = None
    house: int
    degree: float
    degree_formatted: str
    dignity: str  # Exalted, Own, Moolatrikona, Friend, Neutral, Enemy, Debilitated
    dignity_bn: str
    dignity_hi: str
    is_combust: bool = False
    is_retrograde: bool = False
    avastha: str  # Bal, Kumar, Yuva, Vriddha, Mrita
    avastha_bn: str
    avastha_hi: str
    neechabhanga: bool = False
    neechabhanga_reason: str | None = None


class HousePredictionItem(BaseModel):
    house_number: int  # 1 to 12
    house_name: str
    house_name_bn: str
    house_name_hi: str
    sign: str
    sign_bn: str
    sign_hi: str | None = None
    sign_lord: str
    sign_lord_bn: str
    sign_lord_hi: str | None = None
    lord_placement_house: int
    occupants: list[str] = Field(default_factory=list)
    occupants_bn: list[str] = Field(default_factory=list)
    occupants_hi: list[str] = Field(default_factory=list)
    overview: str
    overview_en: str = ""
    overview_bn: str
    overview_hi: str
    career_wealth_effect: str
    career_wealth_effect_en: str = ""
    career_wealth_effect_bn: str
    career_wealth_effect_hi: str
    relationship_family_effect: str
    relationship_family_effect_en: str = ""
    relationship_family_effect_bn: str
    relationship_family_effect_hi: str


class ExtendedYogaItem(BaseModel):
    name: str
    name_bn: str
    name_hi: str
    category: str  # Pancha Mahapurusha, Raj Yoga, Dhana Yoga, Auspicious, Inauspicious
    category_bn: str
    category_hi: str | None = None
    is_present: bool
    description: str
    description_bn: str
    description_hi: str
    effects: str
    effects_bn: str
    effects_hi: str


class DoshaDetail(BaseModel):
    """One titled part of a longer dosha reading."""

    key: str
    title: str
    title_en: str
    title_bn: str
    title_hi: str
    text: str
    text_en: str
    text_bn: str
    text_hi: str


class DoshaAnalysisItem(BaseModel):
    key: str = ""  # "badhak" for the Badhak planet; empty for the others
    dosha_name: str
    dosha_name_bn: str
    dosha_name_hi: str
    is_present: bool
    severity: str  # High, Moderate, Mild, Cancelled, None
    severity_bn: str
    severity_hi: str | None = None
    percentage: int = 0  # 0 to 100%
    specific_type: str | None = None
    specific_type_en: str | None = None
    specific_type_bn: str | None = None
    specific_type_hi: str | None = None
    cancellation_reason: str | None = None
    cancellation_reason_en: str | None = None
    cancellation_reason_bn: str | None = None
    cancellation_reason_hi: str | None = None
    cancellation_rules_applied: list[str] = Field(default_factory=list)
    cancellation_rules_applied_bn: list[str] = Field(default_factory=list)
    cancellation_rules_applied_hi: list[str] = Field(default_factory=list)
    remedy: str
    remedy_en: str = ""
    remedy_bn: str
    remedy_hi: str
    # Only for the Badhak planet, which every chart has: "active" means its dasha is running.
    planet: str = ""
    status_label: str = ""
    status_label_en: str = ""
    status_label_bn: str = ""
    status_label_hi: str = ""
    details: list[DoshaDetail] = Field(default_factory=list)


# =============================================================================
# Ashtakavarga, Kaal Purusha & Nakshatra Deep Predictive Schemas
# =============================================================================


class AshtakavargaPlanetPoints(BaseModel):
    planet: str
    planet_bn: str
    bindus: list[int]  # 12 houses (1 to 12)
    total: int


class AshtakavargaHouseSummary(BaseModel):
    house_num: int
    sign_name: str
    sign_bn: str
    sarvashtakavarga_points: int  # SAV points (average is 28)
    strength: str  # "Very Strong" (>=32), "Strong" (28-31), "Moderate" (25-27), "Weak" (<25)
    strength_bn: str
    interpretation: str
    interpretation_bn: str


class AshtakavargaResult(BaseModel):
    sav: list[int]  # 12 numbers for houses 1 to 12
    total_sav_bindus: int = 337
    bav_by_planet: list[AshtakavargaPlanetPoints] = Field(default_factory=list)
    houses_summary: list[AshtakavargaHouseSummary] = Field(default_factory=list)


class KaalPurushaInsight(BaseModel):
    house_num: int
    rashi_name: str
    rashi_bn: str
    body_part: str
    body_part_bn: str
    karmic_signification: str
    karmic_signification_bn: str
    planetary_influence: str
    planetary_influence_bn: str
    health_guidance: str
    health_guidance_bn: str


class NakshatraPredictiveInsight(BaseModel):
    planet: str
    planet_bn: str
    nakshatra: str
    nakshatra_bn: str
    pada: int
    rule_title: str
    rule_title_bn: str
    prediction: str
    prediction_bn: str
    remedy: str
    remedy_bn: str


class GemstoneItem(BaseModel):
    category: str  # Life Stone (Lagna Lord), Lucky Stone (9th Lord), Career Stone (5th/10th Lord)
    category_en: str = ""
    category_bn: str
    category_hi: str | None = None
    stone_name: str
    stone_name_bn: str
    stone_name_hi: str
    sanskrit_name: str
    ruling_planet: str
    ruling_planet_bn: str
    ruling_planet_hi: str | None = None
    metal: str
    metal_bn: str
    metal_hi: str | None = None
    finger: str
    finger_bn: str
    finger_hi: str | None = None
    wearing_day: str
    wearing_day_bn: str
    wearing_day_hi: str | None = None
    beej_mantra: str
    beej_mantra_en: str = ""
    beej_mantra_bn: str = ""
    beej_mantra_hi: str = ""
    benefit: str
    benefit_bn: str
    benefit_hi: str | None = None
    # True when the stone belongs to the Badhak planet: it must not be worn, and
    # metal, finger, day and benefit then carry the warning instead of advice.
    avoid: bool = False


class PersonalRemedies(BaseModel):
    life_stone: GemstoneItem
    lucky_stone: GemstoneItem
    career_stone: GemstoneItem
    rudraksha_recommendation: str
    rudraksha_recommendation_en: str = ""
    rudraksha_recommendation_bn: str
    rudraksha_recommendation_hi: str
    ishta_devata: str
    ishta_devata_en: str = ""
    ishta_devata_bn: str
    ishta_devata_hi: str
    lucky_colors: list[str]
    lucky_colors_en: list[str] = Field(default_factory=list)
    lucky_colors_bn: list[str]
    lucky_colors_hi: list[str] = Field(default_factory=list)
    lucky_numbers: list[int]
    favorable_direction: str
    favorable_direction_en: str = ""
    favorable_direction_bn: str
    favorable_direction_hi: str = ""


class CurrentDashaInfo(BaseModel):
    mahadasha_lord: str
    mahadasha_lord_bn: str
    mahadasha_lord_hi: str | None = None
    antardasha_lord: str
    antardasha_lord_bn: str
    antardasha_lord_hi: str | None = None
    start_date: str
    end_date: str
    verdict: str
    verdict_en: str = ""
    verdict_bn: str
    verdict_hi: str
    guidance: str
    guidance_en: str = ""
    guidance_bn: str
    guidance_hi: str


class SiddhSutraItem(BaseModel):
    code: str
    title: str
    description: str
    rule_ref: str = ""
    category: str = ""


class SiddhRemedyItem(BaseModel):
    code: str
    planet: str
    title: str
    description: str
    rule_ref: str = ""


class BirthTimeSunCheck(BaseModel):
    time_window: str
    expected_houses: list[int] = Field(default_factory=list)
    actual_sun_house: int = 0
    aligned: bool = True
    note: str = ""
    rule_ref: str = "Siddh Sutra #38"


class SiddhSutrasReport(BaseModel):
    sutras: list[SiddhSutraItem] = Field(default_factory=list)
    medical_yogas: list[SiddhSutraItem] = Field(default_factory=list)
    remedies: list[SiddhRemedyItem] = Field(default_factory=list)
    astro_vastu: list[SiddhSutraItem] = Field(default_factory=list)
    birth_time_sun_check: BirthTimeSunCheck | None = None


class KundliTopicReportItem(BaseModel):
    topic_key: str
    title: str
    subtitle: str = ""
    strength_score: int = 70
    strength_label: str = ""
    summary: str
    highlights: list[str] = Field(default_factory=list)
    watchouts: list[str] = Field(default_factory=list)
    timing_window: str = ""
    remedy_note: str = ""
    sources: list[str] = Field(default_factory=list)
    is_locked: bool = False
    unlock_coins: int = 0


class KundliTopicUnlockRequest(KundliCalculateRequest):
    topic_key: str = Field(min_length=2, max_length=64)


class KundliNumerologySync(BaseModel):
    mulank: int
    mulank_planet: str = ""
    bhagyank: int
    bhagyank_planet: str = ""
    name_single: int | None = None
    compound_number: int | None = None
    compound_name: str = ""
    compound_quality: str = ""
    sound_score: int | None = None
    aligned_planets: list[str] = Field(default_factory=list)
    aligned_gemstones: list[str] = Field(default_factory=list)
    aligned_colors: list[str] = Field(default_factory=list)
    aligned_days: list[str] = Field(default_factory=list)
    favorable_directions: list[str] = Field(default_factory=list)
    calling_name_note: str = ""
    first_letter_note: str = ""
    sync_verdict: str = ""


class GocharLagnaOverlayItem(BaseModel):
    transit_planet: str
    natal_planet: str
    # "conjunction" | "5/9" | "1/7" | "2/12" | "3/11" (Bhrigu Nandi Nadi sign links)
    relation: str
    effect: str
    relation_label: str = ""
    sign_distance: int = 0
    strength: str = ""  # "strong" | "moderate" | "mild"
    strength_label: str = ""
    source: str = ""  # "client_canon" | "bnn"
    degree_orb: float | None = None
    exact_degree: bool = False
    # House of the natal planet in the birth chart; the effect text explains it.
    natal_house: int | None = None


class GocharEventTriggerItem(BaseModel):
    event: str
    trigger: str
    description: str
    category: str = ""
    strength: str = ""  # "strong" | "moderate"


class GocharBnnEventWindow(BaseModel):
    category: str  # marriage | career | property | childbirth | wealth | health
    category_label: str
    title: str
    start_date: str
    end_date: str
    method: str  # bnn_transit | double_transit | double_transit_plus_bnn
    double_transit: bool = False
    strength: str = "strong"  # peak | strong | moderate
    trigger: str
    dasha_context: str = ""
    description: str


class GocharYearlyTimelineHighlight(BaseModel):
    category: str
    category_label: str
    window_dates: str
    trigger: str
    double_transit: bool = False
    strength: str = "strong"
    summary: str


class GocharYearlyTimelineItem(BaseModel):
    year: int
    period_label: str
    jupiter_signs: list[str] = Field(default_factory=list)
    saturn_signs: list[str] = Field(default_factory=list)
    rahu_ketu_axis: str = ""
    double_transit_houses: list[str] = Field(default_factory=list)
    active_categories: list[str] = Field(default_factory=list)
    highlight_events: list[GocharYearlyTimelineHighlight] = Field(default_factory=list)
    dasha_running: str = ""
    year_summary: str = ""


class KundliCalculateResponse(BaseModel):
    personal_details: KundliPersonalDetails
    astronomical_info: KundliAstronomicalInfo
    astro_positions: KundliAstroPositions
    planetary_info: KundliPlanetaryInfo

    d1_planets: list[KundliChartPlanet]
    d9_planets: list[KundliChartPlanet]
    d1_asc_sign: int  # 1-12
    d9_asc_sign: int  # 1-12

    # Advanced Divisional Charts
    d10_planets: list[KundliChartPlanet] = Field(default_factory=list)
    d10_asc_sign: int = 1
    d7_planets: list[KundliChartPlanet] = Field(default_factory=list)
    d7_asc_sign: int = 1

    # Chalit Chart (Bhava Chalit) & Chandra Kundli (Moon Chart)
    chalit_planets: list[KundliChartPlanet] = Field(default_factory=list)
    chalit_asc_sign: int = 1
    moon_chart_planets: list[KundliChartPlanet] = Field(default_factory=list)
    moon_chart_asc_sign: int = 1

    planets_table: list[KundliTableRow]
    houses_table: list[KundliTableRow]
    dashas_grid: list[KundliDashaCard]

    yogas_status: list[KundliYogaItem]
    active_yogas_details: list[KundliActiveYogaDetail]

    # Advanced Classical Vedic Additions
    planetary_dignities: list[PlanetaryDignityItem] = Field(default_factory=list)
    house_predictions: list[HousePredictionItem] = Field(default_factory=list)
    extended_yogas: list[ExtendedYogaItem] = Field(default_factory=list)
    doshas_analysis: list[DoshaAnalysisItem] = Field(default_factory=list)
    remedies: PersonalRemedies | None = None
    current_dasha: CurrentDashaInfo | None = None

    # Ashtakavarga (SAV & BAV)
    ashtakavarga: AshtakavargaResult | None = None

    # Kaal Purusha & Nakshatra Deep Predictive Insights
    kaal_purusha_insights: list[KaalPurushaInsight] = Field(default_factory=list)
    nakshatra_predictive_insights: list[NakshatraPredictiveInsight] = Field(default_factory=list)

    # Siddh Jyotish Sutras, Medical Yogas, Astro-Vastu & Remedies
    siddh_sutras: SiddhSutrasReport | None = None

    # Unified Classical Modules & Melooha-Style Life Synthesis (100% Web <-> PDF Parity)
    avakhada_chakra: dict[str, Any] | None = None
    jaimini_summary: dict[str, Any] | None = None
    graha_drishti: dict[str, Any] | None = None
    rashi_profile_lagna: dict[str, Any] | None = None
    rashi_profile_moon: dict[str, Any] | None = None
    client_nakshatra_techniques: dict[str, Any] | None = None
    topic_reports: list[KundliTopicReportItem] = Field(default_factory=list)
    numerology_name_sync: KundliNumerologySync | None = None
    tajika_annual: dict[str, Any] | None = None
    unified_event_timing: list[UnifiedEventTimingItem] = Field(default_factory=list)
    bnn_natal_analysis: dict[str, Any] | None = None

    # Complete Horosoft / BPHS Vedic Dossier Modules (Web <-> PDF 100% Parity)
    shodashvarga: dict[str, Any] | None = None
    vimsopaka_bala: list[dict[str, Any]] = Field(default_factory=list)
    shadbala: dict[str, Any] | None = None
    panchadha_maitri: dict[str, Any] | None = None
    upagrahas: dict[str, Any] | None = None
    ghat_chakra: dict[str, Any] | None = None
    arudha_charts: dict[str, Any] | None = None
    prastarashtakavarga: dict[str, Any] | None = None
    tarabala_chakra: dict[str, Any] | None = None
    sudarshan_chakra: dict[str, Any] | None = None
    kalachakra_dasha: dict[str, Any] | None = None
    ashtottari_dasha: dict[str, Any] | None = None

    selected_language: str = "en"
    translations: dict[str, Any] = Field(default_factory=dict)

    is_preview: bool = False
    is_locked: bool = False
    unlock_coins: int = 0
    pdf_coins: int = 0
    locked_sections: list[str] = Field(default_factory=list)
    guest_previews_remaining: int | None = None
    coins_spent: int = 0
    wallet_balance: int | None = None


# =============================================================================
# Kundli Matching (Horoscope Compatibility / 36 Gun Milan) Schemas
# =============================================================================


class KundliMatchingPersonInput(BaseModel):
    name: str = Field(default="Native")
    day: int = Field(ge=1, le=31)
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=1800, le=2100)
    hour: int | None = Field(default=12, ge=0, le=23)
    minute: int | None = Field(default=0, ge=0, le=59)
    second: int | None = Field(default=0, ge=0, le=59)
    period: Literal["AM", "PM", "24H"] | None = Field(default="PM")
    place: str = Field(default="Kolkata, West Bengal, India")
    latitude: float | None = Field(default=22.5726, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=88.3639, ge=-180.0, le=180.0)
    timezone: float = Field(default=5.5, ge=-12.0, le=14.0)
    timezone_name: str | None = Field(
        default=None,
        description=(
            "IANA timezone name for the birth place. When given, the exact offset is "
            "resolved at the birth instant and `timezone` is ignored."
        ),
    )
    ayanamsa: Literal["lahiri", "krishnamurti", "bv_raman", "yukteshwar"] = Field(default="lahiri")
    house_system: Literal["placidus", "equal", "whole_sign"] = Field(default="placidus")

    @field_validator("timezone", mode="before")
    @classmethod
    def _coerce_timezone(cls, v: Any) -> float:
        if v is None or v == "":
            return 5.5
        try:
            val = float(v)
            if math.isnan(val):
                return 5.5
            return val
        except (ValueError, TypeError):
            return 5.5


class KundliMatchingRequest(BaseModel):
    groom: KundliMatchingPersonInput
    bride: KundliMatchingPersonInput
    language: Literal["en", "bn", "hi"] = Field(default="en")
    preview_mode: bool = Field(
        default=False,
        description="When true (or for guests), returns free preview with server-redacted locked sections.",
    )


class KundliMatchingPersonProfile(BaseModel):
    name: str
    birth_date_time: str
    birth_place: str
    janam_rasi: str
    rasi_lord: str
    janam_nakshatra: str
    nakshatra_lord: str
    pada: int
    is_manglik: bool
    manglik_status_text: str  # "Not a Manglik" / "Manglik"
    d1_planets: list[KundliChartPlanet]
    d1_asc_sign: int
    planets_table: list[KundliTableRow]


class KundliMatchingKoota(BaseModel):
    attribute: str  # "Varna", "Vashya", "Tara", "Yoni", "Maitri", "Gan", "Bhakut", "Nadi"
    male: str
    female: str
    out_of: float
    received: float
    area_of_life: str
    description: str = ""


class KundliMatchingDoshas(BaseModel):
    ashtakoot_score: float
    ashtakoot_total: float = 36.0
    rajjoo_dosha: bool
    rajjoo_text: str  # "Yes" / "No"
    # The rules cancel the Rajju that is there, so it does not count against the match.
    rajjoo_cancelled: bool = False
    vedha_dosha: bool
    vedha_text: str  # "Yes" / "No"
    manglik_match: bool
    manglik_match_text: str  # "Yes" / "No"
    boy_manglik_text: str  # "Not a Manglik" / "Manglik"
    girl_manglik_text: str  # "Not a Manglik" / "Manglik"
    verdict_summary: str


class MarriageLifeForecast(BaseModel):
    ideal_marriage_age_groom: str
    ideal_marriage_age_bride: str
    auspicious_marriage_years: list[int]
    auspicious_marriage_years_text: str
    marital_harmony_score: int  # 0 to 100
    marital_harmony_verdict: str
    marital_harmony_description: str
    children_progeny_score: int  # 0 to 100
    children_progeny_verdict: str
    children_progeny_description: str
    conflict_friction_score: int  # 0 to 100
    conflict_friction_verdict: str
    conflict_friction_description: str
    financial_prosperity_score: int  # 0 to 100
    financial_prosperity_verdict: str
    financial_prosperity_description: str
    future_longevity_score: int  # 0 to 100
    future_longevity_verdict: str
    future_longevity_description: str
    remedies_guidance: list[str] = Field(default_factory=list)


class AvakahadaAttributeItem(BaseModel):
    attribute: str
    male: str
    female: str
    description: str = ""


class DashakootItem(BaseModel):
    attribute: str
    male: str
    female: str
    out_of: float
    received: float
    description: str = ""
    status: str = "Favorable"


class DashakootResult(BaseModel):
    items: list[DashakootItem] = Field(default_factory=list)
    total_received: float = 0.0
    total_out_of: float = 36.0
    porutham_count: int = 0
    is_favorable: bool = True
    verdict: str = ""


class DoshaCancellationInfo(BaseModel):
    dosha_name: str
    is_present: bool
    is_cancelled: bool
    cancellation_reason: str = ""
    shastra_citation: str = ""
    severity: str = "None"
    remedy: str = ""


class RajjuDoshaDetail(BaseModel):
    is_present: bool
    rajju_type: str = ""  # "Shiro", "Kantha", "Udara", "Kati", "Pada"
    body_part: str = ""
    classical_impact: str = ""
    male_rajju: str = ""
    female_rajju: str = ""
    remedy: str = ""


class PapasamyaPlanetDetail(BaseModel):
    planet: str
    house_from_lagna: int | None = None
    house_from_moon: int | None = None
    house_from_venus: int | None = None
    points: float = 0.0


class PapasamyaPersonScore(BaseModel):
    total_points: float = 0.0
    lagna_points: float = 0.0
    moon_points: float = 0.0
    venus_points: float = 0.0
    details: list[PapasamyaPlanetDetail] = Field(default_factory=list)


class PapasamyaResult(BaseModel):
    groom_score: PapasamyaPersonScore
    bride_score: PapasamyaPersonScore
    difference: float = 0.0
    is_balanced: bool = True
    verdict: str = ""
    description: str = ""


class PersonalityTraitReport(BaseModel):
    groom_positive_traits: list[str] = Field(default_factory=list)
    groom_negative_traits: list[str] = Field(default_factory=list)
    groom_summary: str = ""
    bride_positive_traits: list[str] = Field(default_factory=list)
    bride_negative_traits: list[str] = Field(default_factory=list)
    bride_summary: str = ""
    compatibility_summary: str = ""


class DashaPeriodItem(BaseModel):
    level: str
    planet: str
    start_date: str
    end_date: str


class PersonDashaOverview(BaseModel):
    current_mahadasha: str = ""
    current_antardasha: str = ""
    current_pratyantardasha: str = ""
    dasha_sequence: list[DashaPeriodItem] = Field(default_factory=list)
    current_antardasha_periods: list[DashaPeriodItem] = Field(default_factory=list)
    current_pratyantardasha_periods: list[DashaPeriodItem] = Field(default_factory=list)
    current_sookshma_periods: list[DashaPeriodItem] = Field(default_factory=list)


class DashaComparisonResult(BaseModel):
    groom_dasha: PersonDashaOverview
    bride_dasha: PersonDashaOverview
    dasha_sandhi_present: bool = False
    dasha_sandhi_details: str = ""
    groom_sookshma: str = ""
    bride_sookshma: str = ""
    dasha_compatibility_verdict: str = ""
    dasha_compatibility_description: str = ""


class ChartPlanetSet(BaseModel):
    d1_planets: list[KundliChartPlanet] = Field(default_factory=list)
    d9_planets: list[KundliChartPlanet] = Field(default_factory=list)
    chalit_planets: list[KundliChartPlanet] = Field(default_factory=list)
    moon_chart_planets: list[KundliChartPlanet] = Field(default_factory=list)
    d1_asc_sign: int = 1
    d9_asc_sign: int = 1
    chalit_asc_sign: int = 1
    moon_chart_asc_sign: int = 1


class KundliMatchingResponse(BaseModel):
    groom: KundliMatchingPersonProfile
    bride: KundliMatchingPersonProfile
    doshas: KundliMatchingDoshas
    kootas: list[KundliMatchingKoota]
    total_received: float
    total_out_of: float = 36.0
    is_compatible: bool
    verdict: str
    selected_language: str = "en"
    translations: dict[str, Any] = Field(default_factory=dict)

    is_preview: bool = False
    is_locked: bool = False
    unlock_coins: int = 0
    pdf_coins: int = 0
    locked_sections: list[str] = Field(default_factory=list)
    guest_previews_remaining: int | None = None
    coins_spent: int = 0
    wallet_balance: int | None = None
    forecast: MarriageLifeForecast | None = None
    dashakoot: DashakootResult | None = None
    avakahada_comparison: list[AvakahadaAttributeItem] = Field(default_factory=list)
    cancellations: list[DoshaCancellationInfo] = Field(default_factory=list)
    rajju_detail: RajjuDoshaDetail | None = None
    papasamya: PapasamyaResult | None = None
    personality: PersonalityTraitReport | None = None
    dasha_comparison: DashaComparisonResult | None = None
    groom_charts: ChartPlanetSet | None = None
    bride_charts: ChartPlanetSet | None = None
    manglik_detail: dict[str, Any] = Field(default_factory=dict)
    classical_recommendation: str = ""
    compatibility_grade: str = ""
    advanced_synastry: dict[str, Any] = Field(default_factory=dict)

    is_preview: bool = False
    is_locked: bool = False
    unlock_coins: int = 0
    pdf_coins: int = 0
    locked_sections: list[str] = Field(default_factory=list)
    guest_previews_remaining: int | None = None
    coins_spent: int = 0
    wallet_balance: int | None = None


# -----------------------------------------------------------------------------
# Daily Horoscope (100% In-House NASA JPL ephemeris Moon Transit & Panchang Engine)
# -----------------------------------------------------------------------------
class DailyHoroscopeRequest(BaseModel):
    date: str | None = Field(
        default=None,
        description="Target date in YYYY-MM-DD format (defaults to current date in IST)",
    )
    sign: str | None = Field(
        default=None,
        description="Optional sign filter (e.g. 'aries', 'taurus' or None for all 12 signs)",
    )
    language: Literal["en", "bn", "hi"] = Field(
        default="en", description="Output language (en, bn, hi)"
    )
    latitude: float = Field(
        default=22.5726,
        ge=-90.0,
        le=90.0,
        description="Observer latitude (default: Kolkata, 22.5726)",
    )
    longitude: float = Field(
        default=88.3639,
        ge=-180.0,
        le=180.0,
        description="Observer longitude (default: Kolkata, 88.3639)",
    )
    timezone: float = Field(
        default=5.5,
        ge=-12.0,
        le=14.0,
        description="Timezone offset from UTC (default: +5.5 for IST)",
    )
    # Personalization options
    birth_nakshatra_index: int | None = Field(
        default=None, ge=0, le=26, description="Native's Janma Nakshatra index 0 to 26"
    )
    birth_date: str | None = Field(
        default=None, description="Native birth date YYYY-MM-DD for personalized transit chart"
    )
    birth_time: str | None = Field(default=None, description="Native birth time HH:MM")
    birth_latitude: float | None = Field(
        default=None, ge=-90.0, le=90.0, description="Birth latitude (defaults to observer latitude)"
    )
    birth_longitude: float | None = Field(
        default=None, ge=-180.0, le=180.0, description="Birth longitude (defaults to observer longitude)"
    )
    birth_timezone: float | None = Field(
        default=None, ge=-12.0, le=14.0, description="Birth timezone offset (defaults to observer timezone)"
    )
    birth_rashi_index: int | None = Field(
        default=None, ge=0, le=11, description="Native Janma Rashi index 0 to 11"
    )
    birth_lagna_index: int | None = Field(
        default=None, ge=0, le=11, description="Native Janma Lagna index 0 to 11"
    )
    gender: Literal["male", "female", "other"] = Field(
        default="male", description="Native gender for BNN transit synergetic rules"
    )
    ayanamsa: Literal["lahiri", "krishnamurti", "bv_raman", "yukteshwar", "true_pushya"] = Field(
        default="lahiri", description="Sidereal Ayanamsha system for Panchang & Gochar"
    )


class HoraItem(BaseModel):
    hora_index: int  # 1 to 24
    hora_number: int  # 1 to 12 within Day/Night
    is_day: bool
    start_time: str
    end_time: str
    planet: str
    planet_bn: str
    planet_hi: str
    planet_sa: str
    is_auspicious: bool
    category: str
    category_bn: str
    category_hi: str
    verdict: str
    verdict_bn: str = ""
    verdict_hi: str = ""
    best_activities: str
    best_activities_bn: str
    best_activities_hi: str


class ChoghadiyaItem(BaseModel):
    period_index: int  # 1 to 16
    is_day: bool
    name: str  # Amrit, Shubh, Labh, Char, Rog, Kaal, Udveg
    name_bn: str
    name_hi: str
    ruler_planet: str
    start_time: str
    end_time: str
    status: str  # auspicious, neutral, inauspicious
    guidance: str
    guidance_bn: str
    guidance_hi: str


class PlanetaryDrishtiItem(BaseModel):
    aspecting_planet: str
    aspect_type: str
    yoga_name: str
    yoga_name_bn: str
    yoga_name_hi: str
    is_positive: bool
    impact: str
    impact_bn: str
    impact_hi: str
    classical_remedy: str
    classical_remedy_bn: str
    classical_remedy_hi: str


class PanchakStatus(BaseModel):
    is_panchak: bool = False
    panchak_type: str = "None"
    panchak_type_bn: str = "কোনো পঞ্চক নেই"
    panchak_type_hi: str = "कोई पंचक नहीं"
    severity: str = "auspicious"  # auspicious, mild, caution, severe
    description: str = ""
    description_bn: str = ""
    description_hi: str = ""
    prohibited_activities: list[str] = Field(default_factory=list)


class AshtakavargaTransitPoints(BaseModel):
    sign_index: int
    sarvashtakavarga_points: int = 28
    moon_bhinnashtakavarga_points: int = 4
    strength_grade: str = "Medium (Balanced)"
    strength_grade_bn: str = "মধ্যম (ভারসাম্যপূর্ণ)"
    strength_grade_hi: str = "मध्यम (संतुलित)"
    score_multiplier: float = 1.0
    is_natal_chart_based: bool = False


class NumerologyDailySynergy(BaseModel):
    mulank: int  # 1 to 9
    bhagyank: int  # 1 to 9
    ruling_planet: str
    day_relationship: str  # Friend, Neutral, Enemy
    day_relationship_bn: str
    day_relationship_hi: str
    synergy_score_pct: int
    advice: str
    advice_bn: str
    advice_hi: str


class BiorhythmHour(BaseModel):
    hour: int  # 0 to 23
    time_label: str  # "06:00 - 07:00"
    energy_score: int  # 0 to 100
    dominant_graha: str
    status: str
    status_bn: str
    status_hi: str


class DualTransitInsight(BaseModel):
    moon_transit_house: int
    lagna_transit_house: int
    lagna_sign_name: str
    emotional_outlook: str
    emotional_outlook_bn: str
    emotional_outlook_hi: str
    physical_event_outlook: str
    physical_event_outlook_bn: str
    physical_event_outlook_hi: str
    synthesis_verdict: str
    synthesis_verdict_bn: str
    synthesis_verdict_hi: str
    dual_harmony_score: int


class TaraBalaSummary(BaseModel):
    tara_index: int  # 1 to 9
    tara_name: str
    tara_name_bn: str
    tara_name_hi: str
    is_auspicious: bool
    score_percent: int
    verdict: str
    verdict_bn: str
    verdict_hi: str
    guidance: str
    guidance_bn: str
    guidance_hi: str


class PersonalizedNakshatraProfile(BaseModel):
    birth_nakshatra_index: int
    birth_nakshatra_name: str
    birth_nakshatra_name_bn: str
    birth_nakshatra_name_hi: str
    birth_nakshatra_lord: str
    birth_nakshatra_deity: str
    sacred_tree: str
    beej_mantra: str
    tara_bala: TaraBalaSummary
    birth_nakshatra_pada: int = 1
    running_mahadasha: str = ""
    running_antardasha: str = ""
    running_pratyantardasha: str = ""
    active_dasha_end_date: str = ""
    dasha_gochar_synergy_score: int = 75
    running_dasha_lord_transit: str = ""
    bnn_daily_triggers: list[dict[str, str]] = Field(default_factory=list)
    bnn_age_cycle: dict[str, Any] | None = None


class DailySignHoroscope(BaseModel):
    sign_index: int  # 0 = Aries, 11 = Pisces
    sign_name: str
    sign_name_sanskrit: str
    symbol: str
    transit_house: int  # 1 to 12 (Moon's current transit house from Janma Rashi)
    transit_house_name: str  # e.g. "11th House (Labha Bhava)"
    gochar_verdict: str  # "Highly Auspicious", "Favorable", "Neutral", "Caution Advised"
    overall_score: int  # 0 to 100 percentage score
    career_score: int
    love_score: int
    finance_score: int
    health_score: int
    summary: str
    career_prediction: str
    love_prediction: str
    finance_prediction: str
    health_prediction: str
    lucky_number: int
    lucky_color: str
    lucky_time: str
    remedy: str
    favorable_direction: str
    # Classical Vedic expansions
    is_chandrashtama: bool = False
    chandrashtama_advice: str | None = None
    vedha_active: bool = False
    vedha_planet: str | None = None
    vedha_description: str | None = None
    sade_sati_status: str | None = None
    guru_gochar_verdict: str | None = None
    beej_mantra: str = ""
    charity_dana: str = ""
    tara_bala: TaraBalaSummary | None = None
    # Advanced 100% precision additions
    # Only for the reader's own sign, and only when a birth date is given
    ashtakavarga: AshtakavargaTransitPoints | None = None
    # Each birth star of this sign with its own Tara today
    birth_stars: list[dict[str, Any]] = Field(default_factory=list)
    is_own_sign: bool = False
    client_classifications: dict[str, Any] = Field(default_factory=dict)
    nakshatra_pada_shift: dict[str, Any] = Field(default_factory=dict)
    planetary_drishtis: list[PlanetaryDrishtiItem] = Field(default_factory=list)
    multi_planet_gochar: list[dict[str, Any]] = Field(default_factory=list)
    lal_kitab_daily_upay: str = ""
    siddh_sutra_note: str = ""
    transit_nakshatra_insight: str = ""


class DailyPanchangSummary(BaseModel):
    tithi: str
    paksha: str
    nakshatra: str
    nakshatra_name_en: str = ""
    nakshatra_pada: int
    yoga: str
    karana: str
    vara: str  # Day of week (e.g. Ravivara / Sunday)
    sunrise: str
    sunset: str
    moonrise: str = ""
    moonset: str = ""
    abhijit_muhurat: str
    rahu_kaal: str
    yamaganda: str = ""
    gulika_kaal: str = ""
    brahma_muhurat: str = ""
    vijaya_muhurat: str = ""
    godhuli_muhurat: str = ""
    durmuhurat: str = ""
    amrit_kaal: str = ""
    moon_sign_end_time: str = ""
    nakshatra_end_time: str = ""
    tithi_end_time: str = ""
    yoga_end_time: str = ""
    karana_end_time: str = ""
    # Every tithi, nakshatra, yoga and karana that rules between this sunrise and the next, with
    # start_min and end_min counted from the local midnight of the date
    limb_timeline: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    bhadra_kaal: str = ""
    nakshatra_navamsha: str = ""
    nakshatra_akshara: str = ""
    nakshatra_deity: str = ""
    nakshatra_gana: str = ""
    nakshatra_nadi: str = ""
    tithi_group: str = ""
    chandrashtama_rashi: str = ""
    panchang_karma_verdict: str = ""
    hindu_month_amanta: str = ""
    hindu_month_purnimanta: str = ""
    vikram_samvat: int = 0
    shaka_samvat: int = 0
    bengali_year: int = 0
    kaliyuga_year: int = 0
    bengali_solar_month: str = ""
    ritu: str = ""
    ayana: str = ""
    special_yogas: list[str] = Field(default_factory=list)
    special_yoga_details: list[dict[str, str]] = Field(default_factory=list)
    daily_vrat_festival: str = ""
    daily_vrat_details: dict[str, Any] | None = None
    upcoming_festivals: list[dict[str, str]] = Field(default_factory=list)
    lagna_timings: list[dict[str, Any]] = Field(default_factory=list)
    milestone_muhurats: list[dict[str, Any]] = Field(default_factory=list)
    daily_scriptural_guidance: dict[str, str] = Field(default_factory=dict)
    personalized_panchang: dict[str, Any] | None = None
    is_gandamoola_nakshatra: bool = False
    is_bhadra_karana: bool = False
    disha_shoola: str = ""
    disha_remedy: str = ""
    favorable_chandra_rashis: list[str] = Field(default_factory=list)
    horas: list[HoraItem] = Field(default_factory=list)
    choghadiya: list[ChoghadiyaItem] = Field(default_factory=list)
    panchak: PanchakStatus = Field(default_factory=PanchakStatus)


class DailyHoroscopeResponse(BaseModel):
    date: str
    day_of_week: str
    vara_lord: str
    moon_sign: str
    moon_sign_sanskrit: str
    moon_degree: str
    sun_sign: str
    panchang: DailyPanchangSummary
    signs: list[DailySignHoroscope]
    personalized_profile: PersonalizedNakshatraProfile | None = None
    numerology_synergy: NumerologyDailySynergy | None = None
    biorhythm_timeline: list[BiorhythmHour] = Field(default_factory=list)
    dual_transit: DualTransitInsight | None = None
    calculation_meta: dict[str, Any] = Field(default_factory=dict)


class AnnualHoroscopeRequest(BaseModel):
    date_of_birth: str = Field(..., description="Date of birth in YYYY-MM-DD format")
    time_of_birth: str = Field(..., description="Time of birth in HH:MM format")
    latitude: float = Field(default=22.5726, ge=-90.0, le=90.0)
    longitude: float = Field(default=88.3639, ge=-180.0, le=180.0)
    timezone: float = Field(default=5.5, ge=-12.0, le=14.0)
    timezone_name: str | None = Field(default=None, max_length=64)
    city_name: str | None = None
    client_name: str | None = None
    target_year: int | None = Field(default=None, ge=1900, le=2100)
    language: Literal["en", "bn", "hi"] = "en"
    primary_focus: Literal["general", "career", "finance", "health", "love", "family", "debt"] = (
        "general"
    )


class AnnualHoroscopeResponse(BaseModel):
    report_id: str
    consecration_date: str
    target_year: int
    language: str
    personal_details: dict[str, Any]
    overall_score: int
    annual_summary: str
    # Year Lord, Muntha, periods, months and days worked out for this person
    year_ahead: dict[str, Any] = Field(default_factory=dict)
    pillars: list[dict[str, Any]]
    quarters: list[dict[str, Any]]
    shubh_phal: list[str]
    ashubh_phal: list[str]
    varshphal_planets: list[dict[str, Any]]
    lal_kitab_remedies: list[dict[str, Any]]
    primary_mahaupay: dict[str, Any]
    all_special_mahaupay: list[dict[str, Any]]
    gomti_chakra_remedies: list[dict[str, str]]
    general_precautions: list[str]
    digital_seal: dict[str, Any]
    coins_spent: int = 0
    wallet_balance: int | None = None
    store_recommendations: list[dict[str, Any]] = Field(default_factory=list)


class FestivalTime(BaseModel):
    """One clock time or window of a holy day, as local ISO times with their offset."""

    id: Literal[
        "tithi",
        "puja",
        "parana",
        "moonrise",
        "bhadra",
        "sandhi",
        "evening_arghya",
        "morning_arghya",
        "punya",
        "ingress",
        "eclipse",
        "maximum",
        "sutak",
    ]
    start: str
    end: str | None = None


class FestivalEclipse(BaseModel):
    kind: Literal["solar", "lunar"]
    type: Literal["total", "annular", "hybrid", "partial"]
    visible: bool  # from the chosen place
    local_type: Literal["total", "annular", "partial"] | None = None
    magnitude: float = 0.0  # share of the disc's width covered here at most, 1+ when total
    world_start: str
    world_maximum: str
    world_end: str


class FestivalItem(BaseModel):
    id: str
    name: dict[str, str]
    date: str  # YYYY-MM-DD
    date_formatted: dict[str, str]
    day_of_week: dict[str, str]
    tithi: dict[str, str]
    tithi_window: str = ""
    category: Literal[
        "major",
        "vrat",
        "jayanti",
        "ekadashi",
        "pradosh",
        "sankranti",
        "purnima",
        "amavasya",
        "eclipse",
    ]
    badge: dict[str, str]
    accent_color: str
    muhurat: dict[str, str]
    parana: dict[str, str] = Field(default_factory=dict)
    hindu_month: dict[str, str] = Field(default_factory=dict)
    samvat_info: str = ""
    nakshatra: dict[str, str] = Field(default_factory=dict)
    nakshatra_index: int = 0
    moon_rashi_index: int = 0
    calculation_basis: str = "lunar"
    remedy: dict[str, str] = Field(default_factory=dict)
    caution: dict[str, str] = Field(default_factory=dict)
    is_adhika: bool = False
    shloka: str
    desc: dict[str, str]
    rituals: dict[str, list[str]]
    times: list[FestivalTime] = Field(default_factory=list)
    note: dict[str, str] = Field(default_factory=dict)
    samvat: dict[str, str] = Field(default_factory=dict)
    tithi_index: int | None = None  # 0-29, 14 is the full moon and 29 the new moon
    sunrise: str = ""
    sunset: str = ""
    eclipse: FestivalEclipse | None = None
    days_remaining: int
    is_today: bool = False
    is_upcoming: bool = False
    is_past: bool = False


class FestivalCalendarResponse(BaseModel):
    year: int
    total_count: int
    city: str = "Kolkata, India"
    timezone_name: str = "Asia/Kolkata"
    ayanamsa: str = "lahiri"
    tradition: str = "amanta"
    categories_count: dict[str, int] = Field(default_factory=dict)
    next_upcoming: FestivalItem | None = None
    festivals: list[FestivalItem] = Field(default_factory=list)
    engine: str = "NASA JPL DE440"
    calculated_at: str


class AnnualReportVerificationResponse(BaseModel):
    is_valid: bool
    status: str = "verified"  # "verified" | "invalid"
    report_id: str
    target_year: int
    consecration_date: str | None = None
    client_name: str
    date_of_birth: str | None = None
    time_of_birth: str | None = None
    city_name: str | None = None
    natal_lagna: str | None = None
    moon_rashi: str | None = None
    varshphal_lagna: str | None = None
    overall_score: int
    digital_seal: dict[str, Any] = Field(default_factory=dict)
    summary_text: str | None = None
    curated_remedies_count: int = 0
    verified_at: str
    engine: str = "Astra Cryptographic Verification Network (NASA JPL DE440)"


class MuhuratTimingWindow(BaseModel):
    id: str
    name: dict[str, str]
    start_time: str
    end_time: str
    formatted: str
    quality: Literal["super_auspicious", "auspicious", "neutral", "inauspicious", "remedial"]
    is_active: bool = False
    description: dict[str, str] = Field(default_factory=dict)
    activities_recommended: list[str] = Field(default_factory=list)
    activities_prohibited: list[str] = Field(default_factory=list)


class MuhuratChoghadiyaSlot(BaseModel):
    slot_index: int
    name: str
    name_translations: dict[str, str]
    period_type: Literal["day", "night"]
    start_time: str
    end_time: str
    quality: Literal["super_auspicious", "auspicious", "neutral", "inauspicious"]
    ruling_planet: str
    description: dict[str, str]
    is_active: bool = False


class MuhuratHoraSlot(BaseModel):
    hora_index: int
    start_time: str
    end_time: str
    lord: str
    nature: str
    is_active: bool = False
    activities: str


class MuhuratCheck(BaseModel):
    """One thing a ceremony looks at in the day."""

    id: str
    label: str
    value: str
    state: Literal["good", "plain", "bad"]


class MuhuratBestTime(BaseModel):
    """A stretch of the day fit for a ceremony; minutes count from the local midnight of the date."""

    id: str
    name: str
    start_min: int
    end_min: int
    start_time: str
    end_time: str
    star_fits: bool = False


class MuhuratMilestoneItem(BaseModel):
    id: str
    name: dict[str, str]
    tagline: dict[str, str]
    desc: dict[str, str]
    shloka: str
    shloka_meaning: dict[str, str]
    best_nakshatras: str
    best_tithis: str
    best_vara: str
    best_choghadiya: str
    caution: str
    scripture_ref: str
    today_compatibility: str  # "Favorable", "Moderate", "Avoid"
    today_reason: dict[str, str]
    checks: list[MuhuratCheck] = Field(default_factory=list)
    best_times: list[MuhuratBestTime] = Field(default_factory=list)
    note: str = ""


class MuhuratRequest(BaseModel):
    date: str | None = None  # YYYY-MM-DD
    latitude: float = 22.5726  # Kolkata
    longitude: float = 88.3639
    timezone: float = 5.5
    language: Literal["en", "bn", "hi"] = "en"


class MuhuratResponse(BaseModel):
    date: str
    weekday: dict[str, str]
    sunrise: str
    sunset: str
    solar_noon: str
    next_sunrise: str
    day_duration_hours: float
    night_duration_hours: float
    core_windows: list[MuhuratTimingWindow]
    abhijit: MuhuratTimingWindow
    brahma_muhurat: MuhuratTimingWindow
    rahu_kaal: MuhuratTimingWindow
    yamaganda: MuhuratTimingWindow
    gulika_kaal: MuhuratTimingWindow
    durmuhurat: list[MuhuratTimingWindow]
    amrit_kaal: MuhuratTimingWindow | None = None
    vijaya_muhurat: MuhuratTimingWindow | None = None
    godhuli_muhurat: MuhuratTimingWindow | None = None
    choghadiyas: list[MuhuratChoghadiyaSlot]
    horas: list[MuhuratHoraSlot]
    milestone_muhurats: list[MuhuratMilestoneItem]
    panchang_summary: dict[str, Any]
    disha_shoola: dict[str, str] = Field(default_factory=dict)
    limb_timeline: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    engine: str = "NASA JPL DE440"
    calculated_at: str


# ==============================================================================
# Gochar (Planetary Transit) Schemas — Phaladeepika Vedha + BPHS Ashtakavarga
# ==============================================================================


class GocharCalculateRequest(KundliCalculateRequest):
    transit_date: str | None = Field(
        default=None, description="Optional target transit date YYYY-MM-DD (defaults to today)"
    )
    transit_time: str | None = Field(
        default=None, description="Optional target transit time HH:MM in 24h format"
    )
    transit_timezone_name: str | None = Field(
        default=None, description="Optional IANA timezone for target transit date/time"
    )
    ingress_days: int = Field(default=180, ge=30, le=365)
    kundli_preview: bool = Field(
        default=False,
        description="When true from /kundli preview, redact 5-Year BNN Double-Transit Timeline until unlocked",
    )


class GocharPlanetItem(BaseModel):
    name: str
    name_bn: str
    name_hi: str
    longitude: float
    sign_num: int
    degree_in_sign: float
    dms_in_sign: str = ""
    speed_deg_per_day: float = 0.0
    is_retrograde: bool
    is_combust: bool = False
    sun_distance_deg: float | None = None
    dignity: str = ""
    dignity_bn: str = ""
    dignity_hi: str = ""
    nakshatra: str = ""
    nakshatra_bn: str = ""
    nakshatra_hi: str = ""
    nakshatra_pada: int = 1
    nakshatra_lord: str = ""
    nakshatra_lord_bn: str = ""
    nakshatra_lord_hi: str = ""
    kakshya_lord: str = ""
    kakshya_lord_bn: str = ""
    kakshya_lord_hi: str = ""
    kakshya_has_bindu: bool | None = None
    murti: str = ""
    murti_bn: str = ""
    murti_hi: str = ""
    tara_name: str = ""
    tara_auspicious: bool | None = None
    sign: str
    sign_bn: str
    sign_hi: str
    house_from_lagna: int
    house_from_moon: int
    result: Literal["favourable", "obstructed", "unfavourable"]
    vedha_by: list[str] = Field(default_factory=list)
    vedha_by_local: list[str] = Field(default_factory=list)
    bav_bindus: int | None = None
    strength: Literal["weak", "average", "strong"] | None = None
    effect_en: str
    effect_bn: str
    effect_hi: str


class GocharSaturnStatus(BaseModel):
    code: str
    house_from_moon: int
    label_en: str
    label_bn: str
    label_hi: str
    natal_moon_longitude: float | None = None
    saturn_longitude: float | None = None
    orb_start_deg: float | None = None
    orb_end_deg: float | None = None
    in_45deg_orb: bool | None = None
    saturn_distance_from_moon_deg: float | None = None
    degree_note: str = ""


class GocharSaturnPeriodPhase(BaseModel):
    house_from_moon: int
    sign: str
    sign_local: str = ""
    phase_label: str = ""
    start: str
    end: str
    start_local: str = ""
    end_local: str = ""


class GocharSaturnPeriodSpan(BaseModel):
    start: str
    end: str
    start_local: str
    end_local: str
    starts_before_window: bool
    ends_after_window: bool
    phases: list[GocharSaturnPeriodPhase] = Field(default_factory=list)


class GocharIngressItem(BaseModel):
    planet: str
    planet_bn: str
    planet_hi: str
    at: str
    local_date: str
    from_sign: int
    to_sign: int
    to_sign_name: str
    to_sign_bn: str
    to_sign_hi: str
    is_retrograde: bool
    house_from_lagna: int
    house_from_moon: int
    favourable: bool
    murti: str = ""
    murti_bn: str = ""
    murti_hi: str = ""
    murti_effect: str = ""


class GocharRetrogradeStationItem(BaseModel):
    planet: str
    planet_bn: str
    planet_hi: str
    motion: Literal["retrograde", "direct"]
    motion_label: str
    at: str
    local_date: str
    sign_num: int
    sign_name: str
    sign_bn: str
    sign_hi: str
    degree_in_sign: float
    house_from_lagna: int | None = None
    house_from_moon: int | None = None


class GocharTaraBalaInfo(BaseModel):
    birth_nakshatra_idx: int
    birth_nakshatra_name: str
    current_moon_nakshatra_idx: int
    current_moon_nakshatra_name: str
    tara_step: int
    tara_name: str
    is_auspicious: bool
    status_label: str
    guidance: str
    chandrashtama: bool = False
    chandrashtama_note: str = ""
    next_chandrashtama_start: str = ""
    next_chandrashtama_end: str = ""


class GocharNakshatraIngressItem(BaseModel):
    planet: str
    planet_bn: str
    planet_hi: str
    at: str
    local_date: str
    local_time: str
    sign_num: int
    sign_local: str
    nakshatra_idx: int
    nakshatra: str
    nakshatra_bn: str
    nakshatra_hi: str
    nakshatra_lord_local: str = ""
    pada: int = 1
    tara_name: str = ""
    tara_auspicious: bool | None = None


class GocharKakshyaSlotItem(BaseModel):
    kakshya_idx: int
    lord: str
    lord_local: str
    degree_range: str
    has_bindu: bool | None = None
    is_current: bool = False


class GocharKakshyaScheduleItem(BaseModel):
    planet: str
    planet_local: str
    sign_local: str
    degree_in_sign: float
    current_kakshya_lord: str
    current_has_bindu: bool | None = None
    slots: list[GocharKakshyaSlotItem] = Field(default_factory=list)


class GocharDashaSynergyInfo(BaseModel):
    mahadasha_lord: str
    mahadasha_lord_local: str
    antardasha_lord: str
    antardasha_lord_local: str
    md_gochar_house: int | None = None
    md_gochar_result: str = ""
    md_bav_bindus: int | None = None
    ad_gochar_house: int | None = None
    ad_gochar_result: str = ""
    ad_bav_bindus: int | None = None
    dasha_score: int = 50
    gochar_score: int = 50
    synergy_score: int = 50
    quadrant: Literal[
        "double_yes",
        "good_gochar_testing_dasha",
        "good_dasha_cautious_gochar",
        "patience_and_remedy",
    ] = "good_dasha_cautious_gochar"
    quadrant_label: str = ""
    verdict_summary: str = ""
    md_transit_note: str = ""
    ad_transit_note: str = ""


class GocharBnnInsightItem(BaseModel):
    domain: str
    title: str
    highlight: str
    detail: str


class GocharBavRow(BaseModel):
    planet: str
    planet_local: str
    bindus: list[int] = Field(default_factory=list)
    trikona: list[int] = Field(default_factory=list)
    ekadhipatya: list[int] = Field(default_factory=list)
    total_bindus: int = 0
    shodhya_pinda: int = 0


class GocharRemedyItem(BaseModel):
    title: str
    trigger: str
    remedy: str
    vastu_tip: str = ""
    source: str = ""


class GocharMedicalWatchItem(BaseModel):
    title: str
    trigger: str
    guidance: str


class GocharCalculateResponse(BaseModel):
    at: str
    local_at: str
    timezone_name: str
    ayanamsa: str
    natal_asc_sign: int
    natal_asc_name: str
    natal_asc_name_bn: str
    natal_asc_name_hi: str
    natal_moon_sign: int
    natal_moon_name: str
    natal_moon_name_bn: str
    natal_moon_name_hi: str
    planets: list[GocharPlanetItem]
    gochar_lagna_planets: list[KundliChartPlanet]
    gochar_moon_planets: list[KundliChartPlanet]
    sarvashtakavarga: list[int] = Field(default_factory=list)
    sav_trikona: list[int] = Field(default_factory=list)
    sav_ekadhipatya: list[int] = Field(default_factory=list)
    total_shodhya_pinda: int = 0
    bav_table: list[GocharBavRow] = Field(default_factory=list)
    saturn_status: GocharSaturnStatus
    saturn_periods: dict[str, list[GocharSaturnPeriodSpan]] = Field(default_factory=dict)
    ingresses: list[GocharIngressItem] = Field(default_factory=list)
    nakshatra_ingresses: list[GocharNakshatraIngressItem] = Field(default_factory=list)
    retrograde_stations: list[GocharRetrogradeStationItem] = Field(default_factory=list)
    kakshya_schedule: list[GocharKakshyaScheduleItem] = Field(default_factory=list)
    tara_bala: GocharTaraBalaInfo | None = None
    dasha_gochar_synergy: GocharDashaSynergyInfo | None = None
    bnn_insights: list[GocharBnnInsightItem] = Field(default_factory=list)
    lagna_overlays: list[GocharLagnaOverlayItem] = Field(default_factory=list)
    event_triggers: list[GocharEventTriggerItem] = Field(default_factory=list)
    medical_watches: list[GocharMedicalWatchItem] = Field(default_factory=list)
    remedies: list[GocharRemedyItem] = Field(default_factory=list)
    bnn_event_windows: list[GocharBnnEventWindow] = Field(default_factory=list)
    bnn_yearly_timeline: list[GocharYearlyTimelineItem] = Field(default_factory=list)
    favourable_count: int
    obstructed_count: int
    unfavourable_count: int
    overall_score: int
    summary_en: str
    summary_bn: str
    summary_hi: str
    is_preview: bool = False
    is_locked: bool = False


class LiveGocharPlanetItem(BaseModel):
    name: str
    name_bn: str
    name_hi: str
    longitude: float
    sign_num: int
    degree_in_sign: float
    dms_in_sign: str
    speed_deg_per_day: float
    is_retrograde: bool
    is_combust: bool = False
    sun_distance_deg: float | None = None
    dignity: str = ""
    dignity_bn: str = ""
    dignity_hi: str = ""
    kakshya_lord: str = ""
    kakshya_lord_bn: str = ""
    kakshya_lord_hi: str = ""
    murti: str = ""
    murti_bn: str = ""
    murti_hi: str = ""
    tara_name: str = ""
    tara_auspicious: bool | None = None
    sign: str
    sign_bn: str
    sign_hi: str
    nakshatra: str
    nakshatra_bn: str
    nakshatra_hi: str
    nakshatra_pada: int
    nakshatra_lord: str
    nakshatra_lord_bn: str = ""
    nakshatra_lord_hi: str = ""
    house_from_rashi: int | None = None
    result: Literal["favourable", "obstructed", "unfavourable"] | None = None
    vedha_by: list[str] = Field(default_factory=list)
    vedha_by_local: list[str] = Field(default_factory=list)
    effect_en: str | None = None
    effect_bn: str | None = None
    effect_hi: str | None = None


class LiveGocharIngressItem(BaseModel):
    planet: str
    planet_bn: str
    planet_hi: str
    at: str
    local_date: str
    local_time: str
    from_sign: int
    to_sign: int
    to_sign_name: str
    to_sign_bn: str
    to_sign_hi: str
    is_retrograde: bool
    house_from_rashi: int | None = None
    favourable: bool | None = None
    murti: str = ""
    murti_bn: str = ""
    murti_hi: str = ""


class LiveGocharResponse(BaseModel):
    at: str
    local_at: str
    local_time: str
    timezone_name: str
    ayanamsa: str
    rashi: int | None = None
    rashi_name: str | None = None
    rashi_name_bn: str | None = None
    rashi_name_hi: str | None = None
    planets: list[LiveGocharPlanetItem]
    chart_planets: list[KundliChartPlanet]
    saturn_status: GocharSaturnStatus | None = None
    saturn_periods: dict[str, list[GocharSaturnPeriodSpan]] = Field(default_factory=dict)
    ingresses: list[LiveGocharIngressItem] = Field(default_factory=list)
    nakshatra_ingresses: list[GocharNakshatraIngressItem] = Field(default_factory=list)
    retrograde_stations: list[GocharRetrogradeStationItem] = Field(default_factory=list)
    tara_bala: GocharTaraBalaInfo | None = None
    remedies: list[GocharRemedyItem] = Field(default_factory=list)
    chandrashtama: bool = False
    chandrashtama_note: str = ""
    next_chandrashtama_start: str = ""
    next_chandrashtama_end: str = ""



class KundliPdfJobStatus(BaseModel):
    """Where a background Kundli PDF report stands."""

    job_id: str
    status: Literal["queued", "running", "done", "failed"]
    queue_position: int = 0  # reports ahead of this one; 0 while it is being built
    language: str = "en"
    filename: str
    coins_required: int = 0  # charged only when the report is ready
    coins_charged: int = 0
    balance_after: int | None = None
    error: str | None = None
    error_code: str | None = None
    size_bytes: int = 0
    reused: bool = False  # true when an identical earlier request is being returned
    poll_after_ms: int = 3000
    download_path: str | None = None
    created_at: datetime
    finished_at: datetime | None = None
    expires_at: datetime


class LalKitabRequest(BaseModel):
    """Birth details for the Lal Kitab chart and one annual chart.

    The birth time is required: Lal Kitab houses are counted from the
    Ascendant, which moves a sign about every two hours.
    """

    name: str = Field(default="Native", max_length=120)
    day: int = Field(ge=1, le=31)
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=1800, le=2100)
    hour: int = Field(ge=0, le=23)
    minute: int = Field(default=0, ge=0, le=59)
    second: int = Field(default=0, ge=0, le=59)
    period: Literal["AM", "PM", "24H"] = Field(default="24H")
    place: str = Field(default="", max_length=200)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    timezone: float = Field(default=5.5, ge=-12.0, le=14.0)
    timezone_name: str | None = Field(default=None, max_length=64)
    ayanamsa: Literal[
        "lahiri", "krishnamurti", "bv_raman", "yukteshwar", "suryasiddhanta", "true_pushya"
    ] = Field(default="lahiri")
    language: Literal["en", "bn", "hi"] = Field(default="en")
    varshphal_year: int | None = Field(
        default=None,
        ge=1,
        le=100,
        description="Year of life for the annual chart (1 = birth to first birthday). Defaults to the current one.",
    )
    sections: Literal["full", "varshphal"] = Field(default="full")
    preview_mode: bool = Field(
        default=False,
        description="When true (or for guests), returns free Teva preview with server-redacted remedies/Varshphal.",
    )

    @model_validator(mode="after")
    def _check(self) -> "LalKitabRequest":
        try:
            born = date(self.year, self.month, self.day)
        except ValueError as exc:
            raise ValueError("The date of birth does not exist.") from exc
        if born > datetime.now(UTC).date() + timedelta(days=1):
            raise ValueError("The date of birth is in the future.")
        if self.period in ("AM", "PM") and not 1 <= self.hour <= 12:
            raise ValueError("With AM or PM the hour must be between 1 and 12.")
        return self
