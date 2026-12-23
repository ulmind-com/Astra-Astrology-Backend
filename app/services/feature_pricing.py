"""One list of the paid astrology and scanning features, and what each costs.

The REST pricing endpoint, the live WebSocket push and the wallet charge all
read from here, so a price the site shows is always the price it charges.

Paid reports (the downloadable Kundli PDF) are never free: a guest cannot
download one, and a price of 0 coins, whether stored by an admin or left
over in an old settings document, falls back to the report's default price.
"""

from typing import Any

from loguru import logger

from app.models.settings import PlatformSettings

# (feature_id, name, description), in the order the site lists them.
FEATURE_CATALOG: tuple[tuple[str, str, str], ...] = (
    ("daily_horoscope", "Daily Horoscope", "Vedic Moon Transit (Gochar) & Daily Panchang"),
    (
        "annual_horoscope",
        "1-Year Annual Horoscope & Lal Kitab Report",
        "1-Year Varshphal & Authentic Lal Kitab Remedies Dossier",
    ),
    (
        "lal_kitab",
        "Lal Kitab Kundli & Varshphal",
        "Lal Kitab Teva, Sleeping Planets, Rin, Takkar & Age-Table Varshphal with Remedies",
    ),
    (
        "lal_kitab_pdf",
        "Lal Kitab PDF Report",
        "Downloadable 1952 Lal Kitab Teva, Rin, Varshphal & Remedies PDF Dossier",
    ),
    ("kundli", "Kundli (Birth Chart)", "Lagna D1, Navamsa D9, Vimshottari Dasha & Yogas"),
    (
        "kundli_pdf",
        "Kundli Full PDF Report (DivinLink Horosoft Edition)",
        "113-Page Horosoft Model 7 Comprehensive Kundli PDF Dossier with Shodashvarga, "
        "Vimshottari/Yogini Dashas, Ashtakavarga, Shadbala, Lal Kitab & KP Analysis",
    ),
    (
        "kundli_topic",
        "Kundli Life Topic Deep Dossier",
        "Melooha-Style Deep Career, Marriage, Wealth, Health, Home & Foreign Life Dossier Unlock",
    ),
    ("kundli_matching", "Kundli Matching", "36 Gunas Ashtakoot Milan & Dosha Check"),
    (
        "kundli_matching_pdf",
        "Kundli Matching PDF Report",
        "Detailed Couple Compatibility, Ashtakoot, Dashakoot, Manglik & Dosha Cancellations PDF",
    ),
    ("kp_calculator", "KP Astrology", "Placidus Cusps, Ruling Planets & Sub-Lords"),
    ("dasha_calculator", "Dasha Calculator", "Complete Vimshottari Mahadasha/Antardasha Tree"),
    ("rashi_calculator", "Rashi Calculator", "Moon Sign, Traits, Remedies & Avakahada"),
    (
        "nakshatra_calculator",
        "Nakshatra Calculator",
        "Janma Nakshatra, Pada, Tarabala & Sacred Mantras",
    ),
    ("palm_reading", "Palm Reading", "AI Computer Vision Palmistry & Crease Analysis"),
    ("face_reading", "Face Reading", "Facial Morphology & Vedic Samudrika Shastra"),
    (
        "numerology",
        "Numerology",
        "Vedic & Chaldean Numerology, Lo Shu Grid, Dasha & Mobile Audit",
    ),
    (
        "numerology_pdf",
        "Numerology PDF Report",
        "Complete Vedic & Chaldean Numerology, Lo Shu Grid, Name/Mobile Correction & Remedies PDF",
    ),
    ("vastu", "Vastu Shastra", "16-Zone & 32-Pada Vastu Compass, Ayadi Shadvarga & Remedies"),
    (
        "vastu_compass",
        "Vastu Compass Zone Analysis",
        "16-zone reading of every room and object on the live compass (unlocked for the day)",
    ),
    (
        "tarot",
        "Tarot Card Reading",
        "78-Card Chrono-Astrological Spreads, Time Events, Court Personas & Vedic Remedies",
    ),
)

# Reports that are always sold: sign-in required and never priced at 0.
PAID_REPORT_FEATURES: frozenset[str] = frozenset({"kundli_pdf"})

# Public teasers that are never charged, whatever price is stored for them.
ALWAYS_FREE_FEATURES: frozenset[str] = frozenset({"daily_horoscope"})


def is_paid_report(feature_id: str) -> bool:
    return feature_id in PAID_REPORT_FEATURES


def default_coins(feature_id: str) -> int:
    """The price a feature ships with, from the settings model."""
    field = PlatformSettings.model_fields.get(f"{feature_id}_coins")
    if field is None or not isinstance(field.default, int):
        return 0
    return field.default


def feature_coins(platform: Any, feature_id: str) -> int:
    """What the feature costs right now, as charged and as shown."""
    if feature_id in ALWAYS_FREE_FEATURES:
        return 0
    raw = getattr(platform, f"{feature_id}_coins", None)
    try:
        cost = int(raw) if raw is not None else default_coins(feature_id)
    except (TypeError, ValueError):
        cost = default_coins(feature_id)
    cost = max(cost, 0)

    if cost == 0 and is_paid_report(feature_id):
        floor = max(default_coins(feature_id), 1)
        logger.warning(
            "{} is a paid report but its stored price is {!r}; charging the default {} coins.",
            feature_id,
            raw,
            floor,
        )
        return floor
    return cost


def feature_enabled(platform: Any, feature_id: str) -> bool:
    return bool(getattr(platform, f"{feature_id}_enabled", True))


def build_pricing(platform: Any) -> dict[str, dict[str, Any]]:
    """JSON-safe price and status of every feature, keyed by feature_id."""
    pricing: dict[str, dict[str, Any]] = {}
    for feature_id, name, description in FEATURE_CATALOG:
        coins = feature_coins(platform, feature_id)
        pricing[feature_id] = {
            "feature_id": feature_id,
            "name": name,
            "coins": coins,
            "is_free": coins == 0,
            "enabled": feature_enabled(platform, feature_id),
            "description": description,
        }
    return pricing
