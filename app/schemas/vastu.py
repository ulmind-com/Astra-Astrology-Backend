"""Pydantic schemas for 16-Zone, 32-Pada Vastu Shastra Analysis."""

from typing import Literal

from pydantic import BaseModel, Field


class PadaInfo(BaseModel):
    pada_id: str  # e.g. "N1", "N5", "E3", "S4", "W3"
    quadrant: str  # "North", "East", "South", "West"
    deity: str  # e.g. "Mukhya", "Bhallat", "Soma", "Jayanta", "Indra"
    start_degree: float
    center_degree: float
    end_degree: float
    is_auspicious: bool
    life_effects: str
    challenge: str
    # The client's entrance-pada books (fdce + a0df): verdict, result, relationship effect,
    # the pada's element kit, and the 120-tips lines that name this entrance.
    entrance_rating: Literal["positive", "neutral", "negative"] | None = None
    entrance_effect: str | None = None
    entrance_relationships: str | None = None
    element: str | None = None
    colour: str | None = None
    metal: str | None = None
    entrance_tips: list[str] = Field(default_factory=list)


class VastuZoneInfo(BaseModel):
    zone_code: str  # "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"
    zone_name: str
    zone_name_bn: str
    center_degree: float
    element: str  # "Water", "Air/Wood", "Fire", "Earth", "Space/Metal"
    element_bn: str
    body_organs: str
    dosha: str
    life_aspect: str
    ideal_placements: list[str]
    prohibited_placements: list[str]
    self_colors: list[str]
    enhancing_colors: list[str]
    destructive_colors: list[str]


class PlacementEvaluationItem(BaseModel):
    category_id: str
    category_name: str
    placed_zone: str
    rating: str  # "Excellent", "Good", "Acceptable", "Fault", "Critical Negative"
    score: int  # 0 to 100
    impact_bn: str
    remedy_bn: str
    metal_strip_blocking: str | None = None
    object_remedy: str | None = None


class VastuRemedyItem(BaseModel):
    remedy_id: int
    category: str  # "Financial Growth", "Health & Vitality", "Brand & Fame", "Family Harmony", "Opportunities"
    title_bn: str
    action_bn: str
    target_zone: str
    item_required: str
    zones: list[str] = Field(default_factory=list)  # 16-zone codes the remedy names
    kind: str = "place"  # "place" (add or use) or "correct" (remove, avoid, shift)
    source: str = (
        "catalog"  # "catalog" or the tip id from the client's 120 Vastu Tips (e.g. "V063")
    )
    group: str = ""  # section of the source document


class PlanScoreItem(BaseModel):
    """One line of the 100-point plan report (Advanced Vastu by Deepak Rajput, pages 13-20)."""

    key: str
    label: str
    placed: str
    points: float
    max_points: float = 10.0
    note: str = ""


class VastuAuditRequest(BaseModel):
    property_type: str = Field(
        default="residential", pattern=r"^(residential|commercial|industrial)$"
    )
    main_entrance_degree: float = Field(
        ..., ge=0.0, lt=360.0, description="Main entrance degree 0-359.99"
    )
    placements: dict[str, str] = Field(
        ...,
        description="Dictionary mapping category_id (e.g. 'kitchen', 'master_bed', 'toilet') to zone_code (e.g. 'SE', 'SW', 'NE')",
    )
    language: Literal["en", "bn", "hi"] = Field(default="bn")
    cuts: list[str] = Field(
        default_factory=list,
        max_length=16,
        description="Zones where the plot or building is cut (missing), e.g. ['NE']",
    )
    extensions: list[str] = Field(
        default_factory=list,
        max_length=16,
        description="Zones where the plot or building is extended, e.g. ['NE', 'SW']",
    )
    focus_goal: str | None = Field(
        default=None,
        description="Optional investigation focus (marriage, career, business, politics, fame, behaviour, health)",
    )
    zone_colors: dict[str, str] = Field(
        default_factory=dict,
        description="Optional map of 16-zone code -> wall/floor colour (e.g. {'SE': 'blue', 'NE': 'red'})",
    )
    plot_shape: str | None = Field(
        default=None,
        description="Plot geometry: square, rectangle, gomukhi, vyaghramukhi, irregular",
    )
    plot_slope: str | None = Field(
        default=None,
        description="Plot declivity/slope direction: ne_low, n_low, e_low, sw_low, s_low, se_low, flat",
    )
    centre_open: bool | None = Field(
        default=None,
        description="Is the Brahmasthan (centre) light, empty and free of weight? None = not checked",
    )


class VastuAuditResponse(BaseModel):
    overall_score: int  # 0-100
    grade: str  # "A+ (Excellent)", "B (Moderate)", "C (Needs Remedy)"
    summary_bn: str
    main_entrance_pada: PadaInfo
    entrance_verdict: str
    evaluations: list[PlacementEvaluationItem]
    elemental_balance: dict[str, int]  # percentage of balance per element
    key_remedies: list[VastuRemedyItem]
    warnings_critical: list[str]
    property_type: str = "residential"
    property_notes: list[str] = Field(default_factory=list)
    plan_score: int | None = None  # 100-point plan report, scaled to the items that could be scored
    plan_score_grade: str = ""
    plan_score_items: list[PlanScoreItem] = Field(default_factory=list)
    cut_effects: list[str] = Field(default_factory=list)
    extension_effects: list[str] = Field(default_factory=list)
    goal_findings: list[str] = Field(default_factory=list)
    color_warnings: list[str] = Field(default_factory=list)
    plot_verdict: str = ""
    language: str = "bn"


class AyadiCalculationRequest(BaseModel):
    length: float = Field(..., gt=0.0, le=10000.0, description="Length of plot or building")
    width: float = Field(..., gt=0.0, le=10000.0, description="Width of plot or building")
    unit: str = Field(
        default="feet", description="Measurement unit ('feet', 'meter', 'hasta' or 'yard')"
    )
    language: Literal["en", "bn", "hi"] = Field(default="bn")
    owner_nakshatra: int | None = Field(
        default=None,
        ge=1,
        le=27,
        description="Owner's name/birth nakshatra (1 = Ashwini) for the Tara check",
    )


class AyadiVargaCheck(BaseModel):
    key: str  # aaya, dhana, rina, vara, nakshatra, amsa, tithi, yoga, ayu, dikpati
    label: str
    value: str
    status: Literal["good", "bad", "neutral"]


class AyadiDimensionOption(BaseModel):
    length: float
    width: float
    kshetraphala: int
    aaya_number: int
    good_vargas: float  # out of the 6 main vargas
    text: str


class AyadiCalculationResponse(BaseModel):
    length: float
    width: float
    unit: str = "feet"
    area_sqft: float
    area_hasta: float = 0.0
    perimeter_ft: float = 0.0
    perimeter_hasta: float = 0.0
    area_sq_yards: float = 0.0
    kshetraphala: int = 0  # whole square yards; every varga is computed from this

    # 1. Aaya (আয়)
    aaya_number: int  # 1 to 8
    aaya_name: str
    aaya_name_bn: str
    is_auspicious: bool
    aaya_significance_bn: str

    # 2. Dhana & Vyaya / Rina (ধন ও ব্যয়/ঋণ)
    dhana_score: int
    rina_score: int
    vyaya_score: int = 0
    is_dhana_dominant: bool

    # 3. Yoni (যোনি / দিকগত শক্তি)
    yoni_number: int = 1
    yoni_name: str = "Dhwaja"
    yoni_name_bn: str = "ধ্বজ যোনি (পূর্ব)"
    yoni_direction: str = "East"
    yoni_significance_bn: str = ""

    # 4. Varna (বর্ণ)
    varna_name: str = "Brahmin"
    varna_name_bn: str = "ব্রাহ্মণ বর্ণ"
    varna_significance_bn: str = ""

    # 5. Nakshatra / Tara (নক্ষত্র)
    building_nakshatra_number: int
    building_nakshatra_name: str
    building_nakshatra_name_bn: str = ""
    is_nakshatra_auspicious: bool = False
    tara_number: int | None = None

    # 6. Tithi (তিথি)
    tithi_number: int = 1
    tithi_name: str = "Shukla Pratipada"
    tithi_name_bn: str = "শুক্ল প্রতিপদ"

    # 7. Vara (বার)
    vara_number: int = 1
    vara_name: str = "Sunday"
    vara_name_bn: str = "রবিবার (সূর্য)"

    # 8. Paramayu / Longevity (পরমায়ু)
    structure_longevity_years: int
    longevity_verdict_bn: str = ""

    # Amsa, Yoga and Dikpati (Vishwakarma Prakashika / Kalamruta)
    amsa_number: int = 0
    amsa_meaning: str = ""
    is_amsa_auspicious: bool = False
    yoga_number: int = 0
    yoga_name: str = ""
    dikpati_number: int = 0
    dikpati_name: str = ""
    dikpati_meaning: str = ""
    varga_checks: list[AyadiVargaCheck] = Field(default_factory=list)
    shadvarga_good_count: float = 0.0  # out of 6 (Aaya, Dhana, Rina, Vara, Nakshatra, Amsa)
    # Overall summary and guidance
    shadvarga_score: int = 85
    shadvarga_grade: str = "A"
    shadvarga_verdict_bn: str = ""
    best_facing_directions_bn: list[str]
    better_dimensions: list[AyadiDimensionOption] = Field(default_factory=list)
    rectification_suggestions_bn: list[str] = Field(default_factory=list)
    language: str = "bn"


class MedicalVastuItem(BaseModel):
    ailment_id: str
    name_bn: str
    name_en: str
    affected_zone: str
    affected_element: str
    body_organ_bn: str
    dosha: str
    root_cause_bn: str
    remedy_bn: str


class AstroVastuRule(BaseModel):
    planet_id: str
    planet_name_bn: str
    governing_direction: str
    element: str
    importance_during_dasha_bn: str
    critical_dos_bn: list[str]
    critical_donts_bn: list[str]
    talismanic_remedy_bn: str


class AstroVastuSign(BaseModel):
    sign_num: int  # 1 = Aries
    sign: str
    planets: list[str] = Field(default_factory=list)
    percent: float  # 33.33 when occupied, else 0


class AstroVastuElement(BaseModel):
    element: str  # fire, earth, air, water
    label: str
    signs: list[AstroVastuSign]
    percent: float
    status: Literal["strong", "weak"]
    zones: list[str]
    remedies: list[str] = Field(default_factory=list)


class AstroVastuChartResponse(BaseModel):
    """Element balance of the owner's birth chart and the house zones to boost
    (Advanced Vastu by Deepak Rajput, pages 20-25)."""

    elements: list[AstroVastuElement]
    weak_elements: list[str]
    summary: str
    mahadasha_lord: str = ""
    antardasha_lord: str = ""
    lagna_lord: str = ""
    bhagya_lord: str = ""
    dasha_rules: list[AstroVastuRule] = Field(default_factory=list)
    method_note: str = ""
    language: str = "bn"


class DevtaInfo(BaseModel):
    devta_id: str
    layer: Literal["center", "inner", "intermediate", "outer"]
    zone: str
    pada_code: str
    name: str
    role: str
    effect: str


class GramarambhaRequest(BaseModel):
    person_name: str = Field(..., min_length=1, max_length=100)
    city_name: str = Field(..., min_length=1, max_length=100)
    language: Literal["en", "bn", "hi"] = Field(default="bn")


class GramarambhaMethodResult(BaseModel):
    method_name: str
    dhana: int
    rina: int
    result: Literal["favorable", "neutral", "unfavorable"]
    note: str


class GramarambhaResponse(BaseModel):
    person_name: str
    city_name: str
    person_varga: str
    person_lord: str
    city_varga: str
    city_lord: str
    overall_result: Literal["favorable", "neutral", "unfavorable"]
    overall_verdict: str
    methods: list[GramarambhaMethodResult]
    language: str = "bn"


class VastuTherapyItem(BaseModel):
    therapy_id: str
    number: int
    name: str
    sanskrit_term: str
    focus: str
    application: str
    caution: str


class VastuGoalChecklist(BaseModel):
    goal_id: str
    title: str
    key_zones: list[str]
    checkpoints: list[str]


class VastuPlotGuideItem(BaseModel):
    guide_id: str
    category: Literal[
        "slope_auspicious", "slope_inauspicious", "veedhi_shoola", "nadi_energy", "vedha"
    ]
    name: str
    status: Literal["auspicious", "inauspicious", "remedy"]
    description: str


# ---------------------------------------------------------------------- live compass categories


class CompassZoneReading(BaseModel):
    zone: str
    zone_name: str
    verdict: Literal["best", "good", "neutral", "avoid"]
    text: str


class CompassCategory(BaseModel):
    slug: str
    name: str
    name_en: str
    name_bn: str
    name_hi: str
    category_group: Literal["architecture", "objects"]
    icon: str
    source: Literal["zone_table", "room_rule", "entrance_padas", "zone_meaning"]
    best_directions: list[str]
    good_directions: list[str]
    avoid_directions: list[str]
    benefit: str
    remedy: str


class CompassCategoryAnalysis(CompassCategory):
    zones: list[CompassZoneReading]
    unlock_coins: int = 0
    coins_charged: int = 0
