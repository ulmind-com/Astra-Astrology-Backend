"""KP Astrology (Krishnamurti Paddhati) Calculation Engine.

Based on client resource documents in 'Resource Documents/Rashi Rules':
- KP Astrology Basics and Rules.pdf
- KP Astrology- The Hidden Secrets.pdf (by Rahul Kaushik, Ch 1, 7, 8)
- Classical Placidus semi-arc Cuspal Sub-Lord and Ruling Planets theory.
"""

from fractions import Fraction
from datetime import datetime, timedelta, UTC
from typing import Any
from loguru import logger

from app.schemas.astrology import (
    KPAspectItem,
    KPBadhakaMarakaInfo,
    KPCalculateRequest,
    KPCalculateResponse,
    KPCuspDetail,
    KPDashaInsight,
    KPDashaPeriod,
    KPEventAnalysisItem,
    KPHoraryInfo,
    KPHouseSignificator,
    KPPanchang,
    KPPlanetDetail,
    KPPlanetSignificator,
    KPRemedyItem,
    KPRulingPlanets,
    UnifiedEventDashaWindow,
    UnifiedEventTimingItem,
)
from app.services.astrology.house_utils import sidereal_houses
from app.services.astrology.timezone_resolver import resolve as resolve_timezone
from app.services.astrology.rashi_rules import (
    NAKSHATRAS_DATA,
    RASHIS_DATA,
)

# Resilient NASA JPL ephemeris import
try:
    from app.services.astrology.ephemeris import swe

    HAS_SWISSEPH = True
except (ImportError, Exception) as exc:
    swe = None  # type: ignore
    HAS_SWISSEPH = False
    logger.warning(f"NASA JPL ephemeris not available in kp_calculator: {exc}")

TITHIS_LIST = [
    "Shukla Pratipada",
    "Shukla Dwitiya",
    "Shukla Tritiya",
    "Shukla Chaturthi",
    "Shukla Panchami",
    "Shukla Shashthi",
    "Shukla Saptami",
    "Shukla Ashtami",
    "Shukla Navami",
    "Shukla Dashami",
    "Shukla Ekadashi",
    "Shukla Dwadashi",
    "Shukla Trayodashi",
    "Shukla Chaturdashi",
    "Purnima",
    "Krishna Pratipada",
    "Krishna Dwitiya",
    "Krishna Tritiya",
    "Krishna Chaturthi",
    "Krishna Panchami",
    "Krishna Shashthi",
    "Krishna Saptami",
    "Krishna Ashtami",
    "Krishna Navami",
    "Krishna Dashami",
    "Krishna Ekadashi",
    "Krishna Dwadashi",
    "Krishna Trayodashi",
    "Krishna Chaturdashi",
    "Amavasya",
]

YOGAS_LIST = [
    "Vishkambha",
    "Priti",
    "Ayushman",
    "Saubhagya",
    "Shobhana",
    "Atiganda",
    "Sukarma",
    "Dhriti",
    "Shula",
    "Ganda",
    "Vriddhi",
    "Dhruva",
    "Vyaghata",
    "Harshana",
    "Vajra",
    "Siddhi",
    "Vyatipata",
    "Variyan",
    "Parigha",
    "Shiva",
    "Siddha",
    "Sadhya",
    "Shubha",
    "Shukla",
    "Brahma",
    "Indra",
    "Vaidhriti",
]

KARANAS_REPEATING = [
    "Bava",
    "Balava",
    "Kaulava",
    "Taitila",
    "Gara",
    "Vanija",
    "Vishti (Bhadra)",
]

WEEKDAY_LORDS = [
    ("Monday", "Moon (Chandra)"),
    ("Tuesday", "Mars (Mangala)"),
    ("Wednesday", "Mercury (Budha)"),
    ("Thursday", "Jupiter (Guru)"),
    ("Friday", "Venus (Shukra)"),
    ("Saturday", "Saturn (Shani)"),
    ("Sunday", "Sun (Surya)"),
]

DASHA_LORDS_ORDER = ["Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury"]
DASHA_YEARS = {
    "Ketu": 7,
    "Venus": 20,
    "Sun": 6,
    "Moon": 10,
    "Mars": 7,
    "Rahu": 18,
    "Jupiter": 16,
    "Saturn": 19,
    "Mercury": 17,
}
TOTAL_DASHA_YEARS = 120

PLANET_IDS = [
    ("Sun", "☉", "Su", 0),
    ("Moon", "☽", "Mo", 1),
    ("Mars", "♂", "Ma", 4),
    ("Mercury", "☿", "Me", 2),
    ("Jupiter", "♃", "Ju", 5),
    ("Venus", "♀", "Ve", 3),
    ("Saturn", "♄", "Sa", 6),
    ("Rahu", "☊", "Ra", 10),
]

DASHA_INSIGHTS: dict[str, KPDashaInsight] = {
    "Ketu": KPDashaInsight(
        overview="Spiritual awakening, detachment from toxic ties, deep research mindset, intuition, and closing of past karmic chapters.",
        career_and_wealth="Strong progress in technical analysis, coding, data research, astrology, auditing, and autonomous roles. Avoid speculative gambling.",
        favorable_actions=[
            "Cultivate meditation, introspection, and spiritual sadhana",
            "Deep-dive into research, coding, analytics, and problem solving",
            "Streamline life by letting go of toxic habits and redundant associations",
            "Engage in charitable and selfless community activities",
        ],
        cautions_and_pitfalls=[
            "Avoid abrupt career abandonment or emotional resignation without backup",
            "Do not alienate close family members through extreme isolation",
            "Be mindful of spinal, joint, or urinary tract health",
            "Stay clear of hasty legal or unverified business contracts",
        ],
        remedies=[
            "Offer sweet bread or chapatis to stray dogs regularly (as per KP & Lal Kitab)",
            "Chant Ketu Gayatri Mantra daily: 'Om Chitra varnaya vidhmahe, sarparoopaya dhimahi, Tanno Ketu Prachodayat !'",
            "Worship Lord Ganesha with Modaks and Durva grass to dissolve hurdles",
            "Maintain cordial, respectful relations with maternal grandfather",
        ],
        lucky_day="Tuesday",
        lucky_color="Grey / Multi-color / Smoky Brown",
        deity="Lord Ganesha",
        beej_mantra="Om Stram Streem Stroum Sah Ketave Namah",
        gayatri_mantra="Om Chitra varnaya vidhmahe, sarparoopaya dhimahi, Tanno Ketu Prachodayat !",
    ),
    "Venus": KPDashaInsight(
        overview="Period of material abundance, romantic harmony, artistic excellence, vehicle and home comforts, social charm, and elevated luxury.",
        career_and_wealth="Booming financial gains, high success in creative arts, tech, media, luxury goods, design, cosmetics, and diplomatic partnerships.",
        favorable_actions=[
            "Invest in creative, tech, media, branding, and design initiatives",
            "Nurture relationships, marital bliss, and strategic business alliances",
            "Acquire vehicles, interior enhancements, or property investments",
            "Cultivate refined public presentation, diplomacy, and charm",
        ],
        cautions_and_pitfalls=[
            "Avoid reckless expenditures on superficial status symbols",
            "Beware of overindulgence, hormonal imbalances, and blood sugar issues",
            "Do not compromise ethics or transparency in financial dealings",
            "Prevent ego friction in romantic and domestic partnerships",
        ],
        remedies=[
            "Serve green fodder to cows or care for animals on Fridays",
            "Chant Venus Gayatri Mantra: 'Om Rajad abhaaya vidmahe, Brigu suthaya dhimahi, Tanno sukrah prachodayat !'",
            "Offer white sweets or mishri to Goddess Mahalakshmi on Friday evenings",
            "Wear fresh, neat attire and subtle floral fragrances",
        ],
        lucky_day="Friday",
        lucky_color="Pearl White / Cream / Soft Pink",
        deity="Goddess Mahalakshmi",
        beej_mantra="Om Dram Dreem Droum Sah Shukraya Namah",
        gayatri_mantra="Om Rajad abhaaya vidmahe, Brigu suthaya dhimahi, Tanno sukrah prachodayat !",
    ),
    "Sun": KPDashaInsight(
        overview="Dynamic rise in self-confidence, leadership, vital life force, executive status, authority, and recognition from government or corporate superiors.",
        career_and_wealth="Promotions to authoritative ranks, administrative honors, government contracts, brand elevation, and executive authority.",
        favorable_actions=[
            "Step up to command high-impact projects and leadership positions",
            "Strengthen bonds with father, mentors, and senior leaders",
            "Adopt early morning routines, rigorous discipline, and fitness regimes",
            "Pursue competitive examinations, licenses, and public authorizations",
        ],
        cautions_and_pitfalls=[
            "Keep ego, haughtiness, and authoritarian anger strictly in check",
            "Avoid head-on clashes with father, state officials, or superiors",
            "Monitor blood pressure, cardiovascular health, and eye strain",
            "Do not disregard the feedback and contributions of team members",
        ],
        remedies=[
            "Offer pure water (Arghya) in a copper vessel to the rising Sun daily",
            "Chant Sun Gayatri Mantra: 'Om Asva dhvajaya vidmahe, pasha hasteye dhimahi, Tanno Suryah prachodayat !'",
            "Recite Aditya Hridaya Stotra on Sundays for victory in endeavors",
            "Donate jaggery, wheat, or copper vessels to the needy on Sundays",
        ],
        lucky_day="Sunday",
        lucky_color="Ruby Red / Saffron / Golden Amber",
        deity="Lord Surya / Lord Shiva",
        beej_mantra="Om Hram Hreem Hroum Sah Suryaya Namah",
        gayatri_mantra="Om Asva dhvajaya vidmahe, pasha hasteye dhimahi, Tanno Suryah prachodayat !",
    ),
    "Moon": KPDashaInsight(
        overview="Heightened mental sensitivity, creative imagination, popularity among masses, journeys, family warmth, and emotional peace.",
        career_and_wealth="Success in client-facing businesses, marketing, public relations, hospitality, food, liquid commodities, and creative professions.",
        favorable_actions=[
            "Focus on creative writing, public networking, and intuitive decision-making",
            "Build strong emotional bonds with mother and family members",
            "Engage in meditation and mindfulness to maintain emotional serenity",
            "Travel to serene waterfronts or natural retreats to recharge creative energy",
        ],
        cautions_and_pitfalls=[
            "Avoid emotional overthinking, mood swings, and pessimistic worries",
            "Never make major financial commitments during high emotional states",
            "Take care of respiratory health, cough, cold, and hydration balance",
            "Do not allow emotional guilt to compromise your business boundaries",
        ],
        remedies=[
            "Perform Jalabhishek on Shiva Lingam with pure water and milk on Mondays",
            "Keep a vessel of water or milk near headside at night and pour on a plant at dawn",
            "Chant Moon Gayatri Mantra: 'Om Nisa karaaya vidmahe, kalanaathaya dhimahi, Tanno Somah prachodayat !'",
            "Donate white rice, milk, or white clothes to elderly women on Mondays",
        ],
        lucky_day="Monday",
        lucky_color="Silver / Pearl White / Light Blue",
        deity="Lord Shiva / Goddess Parvati",
        beej_mantra="Om Shram Shreem Shroum Sah Chandraya Namah",
        gayatri_mantra="Om Nisa karaaya vidmahe, kalanaathaya dhimahi, Tanno Somah prachodayat !",
    ),
    "Mars": KPDashaInsight(
        overview="High physical vitality, bold determination, overcoming adversaries, acquisition of landed property or vehicles, and decisive breakthroughs.",
        career_and_wealth="Rapid progress in engineering, technical architecture, real estate, software systems, surgery, defense, and venture leadership.",
        favorable_actions=[
            "Channel intense drive into physical fitness, gym, sports, or martial arts",
            "Execute ambitious property acquisitions, renovations, or technical upgrades",
            "Stand firm and courageous in challenging negotiations and project milestones",
            "Inspire and command teams through high-pressure operational cycles",
        ],
        cautions_and_pitfalls=[
            "Rein in rash temper, reckless driving, and combative speech",
            "Exercise extreme caution to prevent sharp cuts, burns, or physical injuries",
            "Avoid bitter disputes over inheritance or property with younger siblings",
            "Refrain from impulsive financial speculation without thorough due diligence",
        ],
        remedies=[
            "Recite the Hanuman Chalisa or Kartikeya Stotra every Tuesday morning",
            "Chant Mars Gayatri Mantra: 'Om Angarkaya vidmahe, bhoomi palaya dhimahi, Tanno Kujah prachodayat !'",
            "Donate red lentils (masoor dal), copper, or jaggery on Tuesdays",
            "Practice deep, calming breathwork (Pranayama) to cool Martian heat",
        ],
        lucky_day="Tuesday",
        lucky_color="Bright Coral / Crimson Red / Scarlet",
        deity="Lord Hanuman / Lord Kartikeya",
        beej_mantra="Om Kram Kreem Kroum Sah Bhaumaya Namah",
        gayatri_mantra="Om Angarkaya vidmahe, bhoomi palaya dhimahi, Tanno Kujah prachodayat !",
    ),
    "Rahu": KPDashaInsight(
        overview="Unconventional era of exponential expansion, global connections, breakthrough technologies, unexpected surprises, and high ambition.",
        career_and_wealth="Phenomenal opportunities in digital technology, AI, foreign trade, media platforms, innovative startups, and unconventional ventures.",
        favorable_actions=[
            "Master advanced cutting-edge technologies and modern business strategies",
            "Explore international collaborations, foreign clients, and digital expansion",
            "Think outside conventional boundaries to disrupt and innovate in your industry",
            "Ensure meticulous compliance and legal review for every business contract",
        ],
        cautions_and_pitfalls=[
            "Beware of glittering illusions, speculative gambles, and get-rich-quick traps",
            "Strictly avoid intoxicants, dubious associations, and unethical shortcuts",
            "Guard against sudden paranoia, insomnia, and erratic lifestyle habits",
            "Verify all facts independently before reacting to unverified rumours",
        ],
        remedies=[
            "Donate radish or throw wooden coal into flowing water (as per KP & Lal Kitab)",
            "Chant Rahu Gayatri Mantra: 'Om Sook dantaya vidmahe, Ugra roopaya dhimahi, Tanno Rahuh Prachodayat !'",
            "Feed birds and fish with grains regularly on Saturday mornings",
            "Worship Goddess Saraswati or Lord Bhairava for intellectual clarity",
        ],
        lucky_day="Saturday",
        lucky_color="Electric Blue / Dark Charcoal / Indigo",
        deity="Goddess Saraswati / Lord Bhairava",
        beej_mantra="Om Bhram Bhreem Bhroum Sah Rahave Namah",
        gayatri_mantra="Om Sook dantaya vidmahe, Ugra roopaya dhimahi, Tanno Rahuh Prachodayat !",
    ),
    "Jupiter": KPDashaInsight(
        overview="Golden era of supreme wisdom, divine protection, ethical achievements, intellectual mastery, financial security, and spiritual blessings.",
        career_and_wealth="Prominent success in advisory, legal counsel, education, enterprise finance, institutional leadership, and publishing.",
        favorable_actions=[
            "Pursue advanced certifications, higher academics, and knowledge mastery",
            "Invest in stable, long-term wealth assets and value-driven enterprises",
            "Provide ethical mentorship and support noble educational charities",
            "Regularly seek the blessings and guidance of gurus, teachers, and elders",
        ],
        cautions_and_pitfalls=[
            "Guard against passive complacency and over-optimistic execution delays",
            "Monitor liver wellness, healthy body weight, and balanced sugar intake",
            "Do not assume verbal promises as guaranteed legal outcomes",
            "Avoid dogmatic or condescending attitudes during professional debates",
        ],
        remedies=[
            "Apply pure saffron (kesar) or sandalwood tilak on forehead and navel daily",
            "Chant Jupiter Gayatri Mantra: 'Om Sura achaarya Vidmahe, Sura shreshtaya dhimahi, tanno guruh prachodayat !'",
            "Donate yellow gram (chana dal), turmeric, or yellow fruits on Thursdays",
            "Read Vishnu Sahasranama or Brihaspati Stotra on Thursday mornings",
        ],
        lucky_day="Thursday",
        lucky_color="Golden Yellow / Saffron / Topaz",
        deity="Lord Vishnu / Lord Brihaspati",
        beej_mantra="Om Gram Greem Groum Sah Gurave Namah",
        gayatri_mantra="Om Sura achaarya Vidmahe, Sura shreshtaya dhimahi, tanno guruh prachodayat !",
    ),
    "Saturn": KPDashaInsight(
        overview="Period of foundational karmic discipline, endurance, organizational mastery, structured perseverance, and permanent long-term stability.",
        career_and_wealth="Enduring triumphs earned through systematic labor in law, heavy engineering, manufacturing, operations, and resilient leadership.",
        favorable_actions=[
            "Establish disciplined work routines, exceptional punctuality, and patience",
            "Build robust enterprise infrastructure, standard operating procedures, and assets",
            "Treat manual laborers, service staff, and subordinates with honor and dignity",
            "Focus on long-term sustainability rather than immediate gratification",
        ],
        cautions_and_pitfalls=[
            "Do not succumb to defeatist thinking, lethargy, or chronic procrastination",
            "Never mistreat or underpay working-class assistants and helpers",
            "Take preventive care of joint flexibility, dental health, and back ergonomics",
            "Do not look for lazy short-cuts—Saturn rewards solely sustained honest dedication",
        ],
        remedies=[
            "Perform Chhaya Daan: look at your shadow in mustard oil in a bowl and donate on Saturdays",
            "Light a sesame (til) oil lamp under a sacred Peepal tree on Saturday evenings",
            "Chant Saturn Gayatri Mantra: 'Om Sanaischaraya vidhamhe, Sooryaputraya dhimahi, Tanno manda prachodayat !'",
            "Donate black sesame, iron utensils, or warm blankets to underprivileged individuals",
        ],
        lucky_day="Saturday",
        lucky_color="Midnight Blue / Black / Slate",
        deity="Lord Shani / Lord Shiva",
        beej_mantra="Om Pram Preem Proum Sah Shanaishcharaya Namah",
        gayatri_mantra="Om Sanaischaraya vidhamhe, Sooryaputraya dhimahi, Tanno manda prachodayat !",
    ),
    "Mercury": KPDashaInsight(
        overview="Period of intellectual agility, commercial diplomacy, sharp analytical skills, persuasive communication, and expansive networking.",
        career_and_wealth="High-volume growth in commerce, software development, data science, financial trading, public relations, and advisory services.",
        favorable_actions=[
            "Launch new entrepreneurial projects, digital trading channels, and communication hubs",
            "Sharpen technical coding, mathematical models, and persuasive writing skills",
            "Broaden high-value professional networks and client negotiations",
            "Maintain organized accounts, systematic contracts, and transparent records",
        ],
        cautions_and_pitfalls=[
            "Avoid cognitive overload, nervous exhaustion, and over-committing deadlines",
            "Guard against deceptive promises, manipulative speech, or biting sarcasm",
            "Protect nervous system balance, skin allergy triggers, and vocal health",
            "Never sign contracts or legal agreements without verifying details thoroughly",
        ],
        remedies=[
            "Feed fresh green fodder or spinach to cows on Wednesday mornings",
            "Throw a round copper coin with a central hole into running water (as per KP & Lal Kitab)",
            "Chant Mercury Gayatri Mantra: 'Om Budha grahaya vidmahe, indu putraya dhimahi, Tanno somya prachodayat !'",
            "Worship Lord Ganesha with fresh Durva grass and green moong dal on Wednesdays",
        ],
        lucky_day="Wednesday",
        lucky_color="Emerald Green / Jade / Mint",
        deity="Lord Ganesha / Lord Vishnu",
        beej_mantra="Om Bram Breem Broum Sah Budhaya Namah",
        gayatri_mantra="Om Budha grahaya vidmahe, indu putraya dhimahi, Tanno somya prachodayat !",
    ),
}


def _format_dms(deg_val: float) -> str:
    d = int(deg_val)
    rem = (deg_val - d) * 60
    m = int(rem)
    s = int((rem - m) * 60)
    return f"{d}° {m:02d}' {s:02d}\""


def _get_star_sub_and_sub_sub_lord(lon_deg: float) -> tuple[str, str, str, str, int, int]:
    """Returns (Nakshatra Name, Star Lord, Sub Lord, Sub-Sub Lord, Nakshatra Index, Pada).
    Micro-precision subdivision: Nakshatra (13°20') -> Sub -> Sub-Sub (1 to 2193 subdivisions).
    """
    nak_span = 360.0 / 27.0  # 13.33333333°
    pada_span = nak_span / 4.0
    nak_idx = int(lon_deg / nak_span) % 27
    offset_in_nak = lon_deg % nak_span
    pada = int(offset_in_nak / pada_span) + 1

    nak_info = NAKSHATRAS_DATA[nak_idx]
    star_lord = nak_info["lord"]

    # Sub Lord calculation
    start_idx = DASHA_LORDS_ORDER.index(star_lord)
    accumulated = 0.0
    sub_lord = star_lord
    sub_span = 0.0
    sub_start = 0.0
    for i in range(9):
        s_lord = DASHA_LORDS_ORDER[(start_idx + i) % 9]
        s_span = (DASHA_YEARS[s_lord] / TOTAL_DASHA_YEARS) * nak_span
        if i == 8:
            cond = accumulated - 1e-9 <= offset_in_nak <= accumulated + s_span + 1e-9
        else:
            cond = accumulated - 1e-9 <= offset_in_nak < accumulated + s_span - 1e-11
        if cond:
            sub_lord = s_lord
            sub_span = s_span
            sub_start = accumulated
            break
        accumulated += s_span

    # Sub-Sub Lord (SSL) calculation within the active Sub
    offset_in_sub = max(0.0, offset_in_nak - sub_start)
    ss_start_idx = DASHA_LORDS_ORDER.index(sub_lord)
    ss_accum = 0.0
    sub_sub_lord = sub_lord
    if sub_span > 0:
        for j in range(9):
            ss_lord = DASHA_LORDS_ORDER[(ss_start_idx + j) % 9]
            ss_span = (DASHA_YEARS[ss_lord] / TOTAL_DASHA_YEARS) * sub_span
            if j == 8:
                ss_cond = ss_accum - 1e-9 <= offset_in_sub <= ss_accum + ss_span + 1e-9
            else:
                ss_cond = ss_accum - 1e-9 <= offset_in_sub < ss_accum + ss_span - 1e-11
            if ss_cond:
                sub_sub_lord = ss_lord
                break
            ss_accum += ss_span

    return nak_info["name"], star_lord, sub_lord, sub_sub_lord, nak_idx, pada


def _get_star_and_sub_lord(lon_deg: float) -> tuple[str, str, str, int, int]:
    name, star_l, sub_l, _, idx, pada = _get_star_sub_and_sub_sub_lord(lon_deg)
    return name, star_l, sub_l, idx, pada


_KP_249_TABLE: list[dict[str, Any]] | None = None


def get_kp_249_table() -> list[dict[str, Any]]:
    """Generates and caches the authentic 249 KP Horary Numbers Table.
    243 nakshatra-sub boundaries + 6 sign-crossing split boundaries = exactly 249 numbers.
    """
    global _KP_249_TABLE
    if _KP_249_TABLE is not None:
        return _KP_249_TABLE

    table: list[dict[str, Any]] = []
    nak_span = Fraction(360, 27)  # 40/3 degrees
    accum = Fraction(0)

    for nak_idx in range(27):
        nak_info = NAKSHATRAS_DATA[nak_idx]
        star_lord = nak_info["lord"]
        start_sub_idx = DASHA_LORDS_ORDER.index(star_lord)

        for sub_step in range(9):
            sub_lord = DASHA_LORDS_ORDER[(start_sub_idx + sub_step) % 9]
            sub_span = Fraction(DASHA_YEARS[sub_lord], TOTAL_DASHA_YEARS) * nak_span
            sub_start = accum
            sub_end = accum + sub_span

            start_sign_idx = int(sub_start // 30)
            end_sign_idx = int(sub_end // 30)
            if sub_end % 30 == 0:
                end_sign_idx = start_sign_idx

            if start_sign_idx != end_sign_idx:
                boundary = Fraction((start_sign_idx + 1) * 30)
                sign_info_1 = RASHIS_DATA[start_sign_idx]
                mid_1 = float((sub_start + boundary) / 2)
                _, _, _, ssl_1, _, _ = _get_star_sub_and_sub_sub_lord(mid_1)
                table.append(
                    {
                        "horary_number": len(table) + 1,
                        "sub_start_deg": round(float(sub_start), 4),
                        "sub_end_deg": round(float(boundary), 4),
                        "sign": sign_info_1["name_en"],
                        "sign_lord": sign_info_1["lord"],
                        "star_lord": star_lord,
                        "sub_lord": sub_lord,
                        "sub_sub_lord": ssl_1,
                        "nakshatra": nak_info["name"],
                    }
                )

                sign_info_2 = RASHIS_DATA[end_sign_idx]
                mid_2 = float((boundary + sub_end) / 2)
                _, _, _, ssl_2, _, _ = _get_star_sub_and_sub_sub_lord(mid_2)
                table.append(
                    {
                        "horary_number": len(table) + 1,
                        "sub_start_deg": round(float(boundary), 4),
                        "sub_end_deg": round(float(sub_end), 4),
                        "sign": sign_info_2["name_en"],
                        "sign_lord": sign_info_2["lord"],
                        "star_lord": star_lord,
                        "sub_lord": sub_lord,
                        "sub_sub_lord": ssl_2,
                        "nakshatra": nak_info["name"],
                    }
                )
            else:
                sign_info = RASHIS_DATA[start_sign_idx]
                mid = float((sub_start + sub_end) / 2)
                _, _, _, ssl, _, _ = _get_star_sub_and_sub_sub_lord(mid)
                table.append(
                    {
                        "horary_number": len(table) + 1,
                        "sub_start_deg": round(float(sub_start), 4),
                        "sub_end_deg": round(float(sub_end), 4),
                        "sign": sign_info["name_en"],
                        "sign_lord": sign_info["lord"],
                        "star_lord": star_lord,
                        "sub_lord": sub_lord,
                        "sub_sub_lord": ssl,
                        "nakshatra": nak_info["name"],
                    }
                )

            accum = sub_end

    _KP_249_TABLE = table
    return _KP_249_TABLE


def _armc_houses_safe(armc: float, lat: float, eps: float) -> tuple[Any, Any]:
    """Computes Placidus cusps from ARMC, falling back to Equal houses inside polar circles."""
    try:
        return swe.houses_armc(armc % 360.0, lat, eps, b"P")
    except Exception:
        return swe.houses_armc(armc % 360.0, lat, eps, b"E")


def _calculate_horary_cusps(
    horary_number: int,
    lat: float,
    jd_dob: float,
    ayanamsa_deg: float,
) -> tuple[float, list[float], KPHoraryInfo]:
    """Calculates Placidus cusps for KP Horary Prashna Number (1 to 249).
    The sub-arc start is fixed as the Ascendant (Cusp 1), and remaining cusps are
    calculated via Placidus semi-arc formulas at the query geographic latitude.
    """
    table = get_kp_249_table()
    idx = max(0, min(248, horary_number - 1))
    h_item = table[idx]
    target_asc_sid = h_item["sub_start_deg"]
    target_asc_trop = (target_asc_sid + ayanamsa_deg) % 360.0

    if HAS_SWISSEPH and swe is not None:
        try:
            eps_res = swe.calc_ut(jd_dob, swe.ECL_NUT)
            eps = (
                eps_res[0][0]
                if eps_res and isinstance(eps_res[0], (tuple, list))
                else (eps_res[0] if eps_res else 23.44)
            )
        except Exception:
            eps = 23.44

        best_armc = 0.0
        min_diff = 999.0
        for deg in range(360):
            _, ascmc = _armc_houses_safe(float(deg), lat, eps)
            asc = ascmc[0] % 360.0
            diff = abs((asc - target_asc_trop + 180.0) % 360.0 - 180.0)
            if diff < min_diff:
                min_diff = diff
                best_armc = float(deg)

        low = best_armc - 1.0
        high = best_armc + 1.0
        mid = best_armc
        for _ in range(30):
            mid = (low + high) / 2.0
            _, ascmc = _armc_houses_safe(mid % 360.0, lat, eps)
            asc = ascmc[0] % 360.0
            diff = (asc - target_asc_trop + 180.0) % 360.0 - 180.0
            if diff > 0:
                high = mid
            else:
                low = mid
        raw_cusps, _ = _armc_houses_safe(mid % 360.0, lat, eps)
        cusps_list = [((c - ayanamsa_deg) % 360.0) for c in raw_cusps]
        cusps_list[0] = target_asc_sid
    else:
        cusps_list = [(target_asc_sid + i * 30.0) % 360.0 for i in range(12)]

    h_info = KPHoraryInfo(
        horary_number=horary_number,
        sub_start_degree=round(h_item["sub_start_deg"], 4),
        sub_end_degree=round(h_item["sub_end_deg"], 4),
        sub_span_formatted=f"{_format_dms(h_item['sub_start_deg'] % 30.0)} to {_format_dms(h_item['sub_end_deg'] % 30.0)}",
        sign=h_item["sign"],
        sign_lord=h_item["sign_lord"],
        star_lord=h_item["star_lord"],
        sub_lord=h_item["sub_lord"],
        sub_sub_lord=h_item["sub_sub_lord"],
    )
    return target_asc_sid, cusps_list, h_info


def _calculate_bhav_house(planet_lon: float, cusps: list[float]) -> int:
    """Finds which Placidus Bhava (1 to 12) the planet falls into."""
    for i in range(12):
        c_start = cusps[i]
        c_end = cusps[(i + 1) % 12]

        if c_start < c_end:
            if c_start <= planet_lon < c_end:
                return i + 1
        else:
            # Crosses 360° / 0° boundary
            if planet_lon >= c_start or planet_lon < c_end:
                return i + 1
    return 1


def _calculate_untenanted_planets(planets: list[KPPlanetDetail]) -> list[str]:
    """A planet is Untenanted if no planet in the chart has it as its Star Lord.
    Per Rahul Kaushik (Ch 1, Page 11), Untenanted planets are supreme fruitful significators.
    """
    star_lords_used = {p.star_lord for p in planets}
    untenanted: list[str] = []
    for p in planets:
        if p.name not in star_lords_used:
            p.is_untenanted = True
            untenanted.append(p.name)
    return untenanted


_SPECIAL_VEDIC_ASPECTS: dict[str, tuple[int, ...]] = {
    "Mars": (4, 7, 8),
    "Jupiter": (5, 7, 9),
    "Saturn": (3, 7, 10),
}


def _node_represented_planets(
    node: KPPlanetDetail,
    planets: list[KPPlanetDetail],
) -> list[str]:
    """Returns planets that Rahu/Ketu act as agents for under KP rules:
    1) Planets conjoined in the same Rashi or within 8° orb
    2) Planets casting a Parashari aspect onto the Node's house
    3) Sign Lord (depositor) of the Node.
    """
    agents: list[str] = []

    def _add(pname: str) -> None:
        if pname and pname not in ("Rahu", "Ketu") and pname not in agents:
            agents.append(pname)

    for other in planets:
        if other.name in ("Rahu", "Ketu"):
            continue
        ang_diff = abs(other.longitude - node.longitude) % 360.0
        if ang_diff > 180.0:
            ang_diff = 360.0 - ang_diff
        if other.sign_index == node.sign_index or ang_diff <= 8.0:
            _add(other.name)

    for other in planets:
        if other.name in ("Rahu", "Ketu"):
            continue
        house_dist = ((node.bhav_house - other.bhav_house) % 12) + 1
        allowed_aspects = _SPECIAL_VEDIC_ASPECTS.get(other.name, (7,))
        if house_dist in allowed_aspects:
            _add(other.name)

    _add(node.sign_lord)
    return agents


def _calculate_significators(
    planets: list[KPPlanetDetail],
    cusps: list[KPCuspDetail],
) -> tuple[list[KPPlanetSignificator], list[KPHouseSignificator]]:
    """Calculates Prof. K.S. Krishnamurti's 4-Fold Significators (Grades A, B, C, D),
    including Rahu/Ketu nodal agent representation (Conjunction, Aspect, Sign Lord).
    For Planets:
      Level A: House(s) occupied by Star Lord (Strongest)
      Level B: House occupied by planet itself (+ Node agent occupied houses)
      Level C: House(s) owned by Star Lord
      Level D: House(s) owned by planet itself (+ Node agent owned houses)
    For Houses (1 to 12):
      Level A: Planets in star of planets occupying house
      Level B: Planets occupying house
      Level C: Planets in star of lord of house
      Level D: Lord of house itself (+ Nodes representing the house lord)
    """
    # 1. Map planet ownership: which cusps does a planet own?
    planet_owns_houses: dict[str, list[int]] = {p.name: [] for p in planets}
    house_lords: dict[int, str] = {}
    for c in cusps:
        house_lords[c.cusp] = c.sign_lord
        if c.sign_lord in planet_owns_houses:
            planet_owns_houses[c.sign_lord].append(c.cusp)

    # 2. Map planet occupancy: which house does a planet occupy?
    house_occupants: dict[int, list[str]] = {i: [] for i in range(1, 13)}
    for p in planets:
        house_occupants[p.bhav_house].append(p.name)

    planets_by_name = {p.name: p for p in planets}
    node_agents: dict[str, list[str]] = {
        p.name: _node_represented_planets(p, planets) for p in planets if p.name in ("Rahu", "Ketu")
    }

    # 3. Compute for each planet
    planet_sig_list: list[KPPlanetSignificator] = []
    for p in planets:
        star_l_name = p.star_lord
        star_l_obj = planets_by_name.get(star_l_name)

        level_a = [star_l_obj.bhav_house] if star_l_obj else []
        level_b = [p.bhav_house]
        level_c = list(planet_owns_houses.get(star_l_name, []))
        level_d = list(planet_owns_houses.get(p.name, []))

        # Rahu / Ketu also deliver results for their represented agents (Conjoined, Aspecting, Sign Lord)
        if p.name in node_agents:
            for agent_name in node_agents[p.name]:
                ag_obj = planets_by_name.get(agent_name)
                if ag_obj and ag_obj.bhav_house not in level_b:
                    level_b.append(ag_obj.bhav_house)
                for h_num in planet_owns_houses.get(agent_name, []):
                    if h_num not in level_d:
                        level_d.append(h_num)

        all_h = sorted(list(set(level_a + level_b + level_c + level_d)))
        planet_sig_list.append(
            KPPlanetSignificator(
                planet=p.name,
                level_a=level_a,
                level_b=level_b,
                level_c=level_c,
                level_d=level_d,
                all_signified_houses=all_h,
            )
        )

    # 4. Compute for each house (1 to 12)
    house_sig_list: list[KPHouseSignificator] = []
    for h in range(1, 13):
        occupants = house_occupants[h]
        h_lord = house_lords.get(h, "")

        lvl_a_planets = [p.name for p in planets if p.star_lord in occupants]
        lvl_b_planets = list(occupants)
        lvl_c_planets = [p.name for p in planets if p.star_lord == h_lord]
        lvl_d_planets = [h_lord] if h_lord else []

        # Include Nodes acting as agents for occupants (in Level B/D) or house lord (in Level D)
        for node_name, agents in node_agents.items():
            if any(occ in agents for occ in occupants) and node_name not in lvl_b_planets:
                lvl_d_planets.append(node_name)
            elif h_lord and h_lord in agents and node_name not in lvl_d_planets:
                lvl_d_planets.append(node_name)

        house_sig_list.append(
            KPHouseSignificator(
                house=h,
                level_a=sorted(list(set(lvl_a_planets))),
                level_b=sorted(list(set(lvl_b_planets))),
                level_c=sorted(list(set(lvl_c_planets))),
                level_d=sorted(list(set(lvl_d_planets))),
            )
        )

    return planet_sig_list, house_sig_list


def _calculate_badhaka_maraka(
    asc_sign_idx: int,
    cusps: list[KPCuspDetail],
    planets: list[KPPlanetDetail],
    language: str = "en",
) -> KPBadhakaMarakaInfo:
    """Calculates Badhaka and Maraka Sthanas per classical KP rules:
    - Movable Ascendant (Aries, Cancer, Libra, Capricorn) -> 11th House is Badhaka
    - Fixed Ascendant (Taurus, Leo, Scorpio, Aquarius) -> 9th House is Badhaka
    - Dual Ascendant (Gemini, Virgo, Sagittarius, Pisces) -> 7th House is Badhaka
    - 2nd and 7th Houses are Maraka Sthanas.
    """
    if asc_sign_idx in (0, 3, 6, 9):
        asc_type = (
            "চর (Movable)"
            if language == "bn"
            else "चर (Movable)"
            if language == "hi"
            else "Movable (Chara)"
        )
        badhaka_house = 11
        note = (
            "চর লগ্নের ক্ষেত্রে একাদশ (১১শ) ভাব হলো বাধক স্থান। ১১শ ভাবে গ্রহের সক্রিয়তা আকস্মিক বাধা বা বিলম্ব আনতে পারে।"
            if language == "bn"
            else "चर लग्न के लिए एकादश (११वां) भाव बाधक स्थान होता है। ११वें भाव की सक्रियता से कार्यों में अचानक बाधा आ सकती है।"
            if language == "hi"
            else "For Movable Ascendant, 11th House is Badhaka Sthana. Planetary activations to 11th may bring sudden obstacles."
        )
    elif asc_sign_idx in (1, 4, 7, 10):
        asc_type = (
            "স্থির (Fixed)"
            if language == "bn"
            else "स्थिर (Fixed)"
            if language == "hi"
            else "Fixed (Sthira)"
        )
        badhaka_house = 9
        note = (
            "স্থির লগ্নের ক্ষেত্রে নবম (৯ম) ভাব হলো বাধক স্থান। পিতৃপক্ষ বা উচ্চশিক্ষা/দূরযাত্রায় অপ্রত্যাশিত বাধা সৃষ্টি হতে পারে।"
            if language == "bn"
            else "स्थिर लग्न के लिए नवम (९वां) भाव बाधक स्थान होता है। उच्च यात्राओं या पैतृक मामलों में बाधाएं आ सकती हैं।"
            if language == "hi"
            else "For Fixed Ascendant, 9th House is Badhaka Sthana. Higher journeys or paternal matters may encounter friction."
        )
    else:
        asc_type = (
            "দ্বি-স্বভাব (Dual)"
            if language == "bn"
            else "द्विस्वभाव (Dual)"
            if language == "hi"
            else "Dual (Dwiswabhava)"
        )
        badhaka_house = 7
        note = (
            "দ্বি-স্বভাব লগ্নের ক্ষেত্রে সপ্তম (৭ম) ভাব হলো বাধক স্থান। অংশীদারিত্ব বা জনসংযোগের ক্ষেত্রে সতর্ক বিচার প্রয়োজন।"
            if language == "bn"
            else "द्विस्वभाव लग्न के लिए सप्तम (७वां) भाव बाधक स्थान होता है। साझेदारी एवं वैवाहिक मामलों में विशेष सावधानी आवश्यक है।"
            if language == "hi"
            else "For Dual Ascendant, 7th House is Badhaka Sthana. Partnerships and public dealings require extra discernment."
        )

    badhaka_c = cusps[badhaka_house - 1]
    badhaka_sign = badhaka_c.sign
    badhaka_lord = badhaka_c.sign_lord

    maraka_houses = [2, 7]
    maraka_lords = [cusps[1].sign_lord, cusps[6].sign_lord]

    badhaka_planets = [
        p.name for p in planets if p.bhav_house == badhaka_house or p.star_lord == badhaka_lord
    ]
    maraka_planets = [
        p.name for p in planets if p.bhav_house in maraka_houses or p.star_lord in maraka_lords
    ]

    return KPBadhakaMarakaInfo(
        ascendant_type=asc_type,
        badhaka_house=badhaka_house,
        badhaka_sign=badhaka_sign,
        badhaka_lord=badhaka_lord,
        maraka_houses=maraka_houses,
        maraka_lords=sorted(list(set(maraka_lords))),
        badhaka_planets=sorted(list(set(badhaka_planets))),
        maraka_planets=sorted(list(set(maraka_planets))),
        notes=note,
    )


def _calculate_kp_life_events(
    cusps: list[KPCuspDetail],
    planet_sigs: list[KPPlanetSignificator],
    planets: list[KPPlanetDetail],
    badhaka_house: int,
    language: str = "en",
    is_horary: bool = False,
) -> list[KPEventAnalysisItem]:
    """Analyzes 8 primary life domains based on Cuspal Sub Lord (CSL) house groups
    and classical principles from Rahul Kaushik's client book (Ch 2, 3, 4, 5, 6).
    """
    sig_map = {ps.planet: ps for ps in planet_sigs}
    planet_map = {p.name: p for p in planets}

    def get_signified(planet_name: str) -> list[int]:
        ps = sig_map.get(planet_name)
        return ps.all_signified_houses if ps else []

    events_def = [
        {
            "category": "career",
            "title_en": "Career & Employment (Job)",
            "title_bn": "চাকরি ও কর্মজীবন",
            "title_hi": "नौकरी एवं आजीविका",
            "primary_cusp": 10,
            "favorable": [2, 6, 10, 11],
            "unfavorable": [5, 8, 12],
            "rule_en": "10th Cuspal Sub Lord signifying 2, 6, 10, 11 grants steady employment and promotion (KP Rule Ch. 3). Houses 5, 8, 12 indicate resignation or job change.",
            "rule_bn": "১০ম কুসপ্যাল সাব লর্ড ২, ৬, ১০, ১১ নির্দেশ করলে সম্মানজনক চাকরি ও পদোন্নতি নিশ্চিত। ৫, ৮, ১২ চাকরি পরিবর্তন বা সাময়িক বিরতি নির্দেশ করে।",
            "rule_hi": "१०वां भाव उपस्वामी (CSL) २, ६, १०, ११ दर्शाए तो स्थायी सेवा व पदोन्नति का योग। ५, ८, १२ स्थान परिवर्तन दर्शाता है।",
        },
        {
            "category": "business",
            "title_en": "Business & Commercial Venture",
            "title_bn": "ব্যবসা ও স্বাধীন বাণিজ্য",
            "title_hi": "व्यापार एवं व्यवसाय",
            "primary_cusp": 7,
            "favorable": [2, 7, 10, 11],
            "unfavorable": [5, 8, 12],
            "rule_en": "7th and 10th CSL connecting to 2, 7, 10, 11 promises fruitful enterprise and client inflow. Dual signs support profitable partnerships.",
            "rule_bn": "৭ম ও ১০ম কুসপ্যাল সাব লর্ড ২, ৭, ১০, ১১ নির্দেশ করলে লাভজনক ব্যবসা ও গ্রাহক বৃদ্ধি ঘটে। দ্বি-স্বভাব রাশি অংশীদারিত্বের জন্য শুভ।",
            "rule_hi": "७वां एवं १०वां CSL २, ७, १०, ११ से जुड़े तो व्यापार में भारी मुनाफा व ग्राहक वृद्धि होती है।",
        },
        {
            "category": "marriage",
            "title_en": "Marriage & Partnership Union",
            "title_bn": "বিবাহ ও দাম্পত্য জীবন",
            "title_hi": "विवाह एवं वैवाहिक जीवन",
            "primary_cusp": 7,
            "favorable": [2, 7, 11],
            "unfavorable": [6, 10, 12],
            "rule_en": "7th Cuspal Sub Lord signifying 2, 7, 11 confirms marriage fructification. 6, 10, 12 indicates separation or delayed matrimony (KP Rule Ch. 5).",
            "rule_bn": "৭ম কুসপ্যাল সাব লর্ড ২, ৭, ১১ নির্দেশ করলে বিবাহযোগ নিশ্চিত ও দাম্পত্য শুভ। ৬, ১০, ১২ দূরত্ব বা বিলম্বের ইঙ্গিত দেয়।",
            "rule_hi": "७वां CSL २, ७, ११ दर्शाए तो विवाह निश्चित। ६, १०, १२ विलंब या वैवाहिक मतभेद दर्शाता है।",
        },
        {
            "category": "love_marriage",
            "title_en": "Love Affairs & Romance",
            "title_bn": "প্রেম ও প্রণয় পরিণয়",
            "title_hi": "प्रेम संबंध एवं विवाह",
            "primary_cusp": 5,
            "favorable": [5, 7, 11],
            "unfavorable": [4, 6, 12],
            "rule_en": "5th CSL connected to 7th or 11th shows romantic culmination in marriage. 4th or 6th brings pre-marital misunderstandings.",
            "rule_bn": "৫ম কুসপ্যাল সাব লর্ড ৭ম বা ১১শ ভাবের সাথে যুক্ত হলে প্রেমের সম্পর্ক শুভ পরিণয়ে রূপ নেয়। ৪র্থ বা ৬ষ্ঠ ভুল বোঝাবুঝি নির্দেশ করে।",
            "rule_hi": "५वां CSL ७वें या ११वें से जुड़े तो प्रेम विवाह का योग बनता है। ४ या ६ विघ्न दर्शाता है।",
        },
        {
            "category": "wealth",
            "title_en": "Wealth & Liquid Accumulation",
            "title_bn": "অর্থভাগ্য ও ধন সঞ্চয়",
            "title_hi": "धन एवं आर्थिक संचय",
            "primary_cusp": 2,
            "favorable": [2, 6, 11],
            "unfavorable": [5, 8, 12],
            "rule_en": "2nd CSL signifying 2, 6, 11 ensures substantial bank balance and multiple revenue streams. 5, 8, 12 indicates sudden expenditures.",
            "rule_bn": "২য় কুসপ্যাল সাব লর্ড ২, ৬, ১১ নির্দেশ করলে নিয়মিত ধনবৃদ্ধি ও সঞ্চয় অটুট থাকে। ৫, ৮, ১২ ব্যয়াধিক্যের ইঙ্গিত দেয়।",
            "rule_hi": "२रा CSL २, ६, ११ दर्शाए तो प्रचुर धन लाभ व बैंक बैलेंस का योग। ५, ८, १२ आकस्मिक व्यय दर्शाता है।",
        },
        {
            "category": "property",
            "title_en": "Real Estate & Vehicle Acquisition",
            "title_bn": "বাড়ি, জমি ও যানবাহন লাভ",
            "title_hi": "भूमि, भवन एवं वाहन",
            "primary_cusp": 4,
            "favorable": [4, 11, 12],
            "unfavorable": [3, 5, 8],
            "rule_en": "4th CSL signifying 4, 11, 12 with Mars or Saturn influence brings property acquisition. 3, 5, 8 indicates selling or rented tenure.",
            "rule_bn": "৪র্থ কুসপ্যাল সাব লর্ড ৪, ১১, ১২ নির্দেশ করলে নিজস্ব বাড়ি বা যানবাহন ক্রয় নিশ্চিত। ৩, ৫, ৮ বিক্রয় বা স্থান পরিবর্তন নির্দেশ করে।",
            "rule_hi": "४था CSL ४, ११, १२ दर्शाए तथा मंगल/शनि का प्रभाव हो तो मकान व वाहन प्राप्ति निश्चित होती है।",
        },
        {
            "category": "health",
            "title_en": "Health, Immunity & Longevity",
            "title_bn": "স্বাস্থ্য, আরোগ্য ও দীর্ঘায়ু",
            "title_hi": "स्वास्थ्य एवं दीर्घायु",
            "primary_cusp": 1,
            "favorable": [1, 5, 9, 11],
            "unfavorable": [6, 8, 12, badhaka_house],
            "rule_en": "1st CSL signifying 1, 5, 9, 11 bestows strong vitality and quick recovery. 6, 8, 12 plus Badhaka warrants medical care.",
            "rule_bn": "১ম কুসপ্যাল সাব লর্ড ১, ৫, ৯, ১১ নির্দেশ করলে নীরোগ দেহ ও দ্রুত রোগমুক্তি ঘটে। ৬, ৮, ১২ ও বাধক স্থান সতর্কতা নির্দেশ করে।",
            "rule_hi": "१ला CSL १, ५, ९, ११ दर्शाए तो उत्तम स्वास्थ्य व दीर्घायु। ६, ८, १२ रोग एवं अस्पताल का संकेत देते हैं।",
        },
        {
            "category": "foreign",
            "title_en": "Foreign Travel & Relocation",
            "title_bn": "বিদেশ যাত্রা ও দূর ভ্রমণ",
            "title_hi": "विदेश यात्रा एवं निवास",
            "primary_cusp": 12,
            "favorable": [3, 9, 12],
            "unfavorable": [4, 11],
            "rule_en": "12th CSL signifying 3, 9, 12 indicates international travel and overseas opportunities. 4th house keeps one rooted domestically.",
            "rule_bn": "১২শ কুসপ্যাল সাব লর্ড ৩, ৯, ১২ নির্দেশ করলে দূরপাল্লার বিদেশ ভ্রমণ ও আন্তর্জাতিক কর্মসুযোগ ঘটে। ৪র্থ ভাব স্বদেশে থাকার ইঙ্গিত দেয়।",
            "rule_hi": "१२वां CSL ३, ९, १२ दर्शाए तो विदेश यात्रा एवं परदेस में सफलता का योग बनता है।",
        },
    ]

    results = []
    for ev in events_def:
        c_idx = ev["primary_cusp"] - 1
        cusp_obj = cusps[c_idx]
        csl_name = cusp_obj.sub_lord
        csl_p = planet_map.get(csl_name)
        csl_star = csl_p.star_lord if csl_p else ""
        csl_sub = csl_p.sub_lord if csl_p else ""

        signified = get_signified(csl_name)
        star_signified = get_signified(csl_star) if csl_star else []
        sub_signified = get_signified(csl_sub) if csl_sub else []
        all_combined = sorted(list(set(signified + star_signified)))

        fav_matches = [h for h in ev["favorable"] if h in all_combined]
        unfav_matches = [h for h in ev["unfavorable"] if h in all_combined]
        sub_fav = [h for h in ev["favorable"] if h in sub_signified]
        sub_unfav = [h for h in ev["unfavorable"] if h in sub_signified]

        csl_retro = bool(getattr(csl_p, "is_retrograde", False)) and csl_name not in ("Rahu", "Ketu")
        star_p = planet_map.get(csl_star) if csl_star else None
        star_retro = bool(getattr(star_p, "is_retrograde", False)) and csl_star not in ("Rahu", "Ketu")
        untenanted_csl = bool(getattr(csl_p, "is_untenanted", False))

        # KP Rules 2, 4, 5 & Hidden Secrets P54-55:
        # - Horary: CSL in star of retrograde planet -> Strict Denial; CSL retrograde -> On hold until direct.
        # - Untenanted CSL of primary cusp acts as a Fruitful Significator even with lean houses.
        if is_horary and star_retro:
            promise_score = 15
            v_en = "Strict Denial (Horary CSL Star Retrograde)"
            v_bn = "হোরারি অস্বীকার — মূল CSL-এর নক্ষত্র-লর্ড বক্রী"
            v_hi = "होरारी अस्वीकृति — CSL का नक्षत्र स्वामी वक्री"
        elif is_horary and csl_retro:
            promise_score = 38
            v_en = "On Hold Until CSL Turns Direct (Horary)"
            v_bn = "হোরারি স্থগিত — CSL মার্গী না হওয়া পর্যন্ত অপেক্ষা"
            v_hi = "होरारी प्रतीक्षा — CSL मार्गी होने तक विलंब"
        else:
            is_hard_denied = (len(fav_matches) == 0 and len(unfav_matches) > 0) or (
                len(sub_fav) == 0 and len(sub_unfav) > 0 and len(fav_matches) <= len(unfav_matches) and not untenanted_csl
            )

            if is_hard_denied:
                promise_score = max(15, 35 - len(unfav_matches) * 5)
                v_en = "Denied / Negated by Cuspal Sub-Lord"
                v_bn = "কুসপ্যাল সাব-লর্ড দ্বারা ফল অস্বীকৃত বা বাধাগ্রস্ত"
                v_hi = "कस्पल उपस्वामी द्वारा अस्वीकृत / बाधित"
            else:
                raw_score = (
                    50
                    + (len(fav_matches) * 14)
                    + (len(sub_fav) * 6)
                    + (8 if untenanted_csl else 0)
                    - (len(unfav_matches) * 10)
                    - (len(sub_unfav) * 4)
                )
                promise_score = max(15, min(95, raw_score))
                if promise_score >= 70:
                    v_en = "Promised & Highly Favorable" + (" (Untenanted CSL)" if untenanted_csl else "")
                    v_bn = "শাস্ত্রসম্মত প্রতিশ্রুত ও অত্যন্ত শুভ" + (" (Untenanted CSL)" if untenanted_csl else "")
                    v_hi = "कस्पल उपस्वामी द्वारा पूर्ण व शुभ फलदायी" + (" (Untenanted CSL)" if untenanted_csl else "")
                elif promise_score >= 45:
                    v_en = "Promised with Delay / Mixed"
                    v_bn = "মিশ্র ফলপ্রসূ / বিলম্বে প্রাপ্তি"
                    v_hi = "मिश्रित फल / विलंब से सिद्धि"
                else:
                    v_en = "Weak / Challenging Promise"
                    v_bn = "দুর্বল যোগ / সতর্কতা প্রয়োজন"
                    v_hi = "दुर्बल योग / सावधानी अपेक्षित"

        title = ev.get(f"title_{language}", ev["title_en"])
        verdict = v_bn if language == "bn" else v_hi if language == "hi" else v_en
        desc = ev.get(f"rule_{language}", ev["rule_en"])
        if language == "bn":
            desc += f" (CSL {csl_name} → নক্ষত্র {csl_star or '—'} → সাব {csl_sub or '—'}: অনুকূল {fav_matches}, প্রতিবন্ধক {unfav_matches})।"
        elif language == "hi":
            desc += f" (CSL {csl_name} → नक्षत्र {csl_star or '—'} → उप {csl_sub or '—'}: अनुकूल {fav_matches}, बाधक {unfav_matches})।"
        else:
            desc += f" (CSL {csl_name} -> Star {csl_star or '-'} -> Sub {csl_sub or '-'}: supporting {fav_matches}, negating {unfav_matches})."

        if language == "bn":
            timing_hint = (
                f"{csl_name} বা {csl_star}-এর দশা/অন্তর্দশায় {fav_matches} ভাব সক্রিয় হলে ফল পাওয়া যাবে।"
            )
        elif language == "hi":
            timing_hint = f"{csl_name} या {csl_star} की दशा/अंतर्दशा में भाव {fav_matches} के सक्रिय होने पर फल मिलेगा।"
        else:
            timing_hint = f"Active during Dasha/Antardasha of {csl_name} or {csl_star} signifying houses {fav_matches}."

        results.append(
            KPEventAnalysisItem(
                category=ev["category"],
                title=title,
                primary_cusp=ev["primary_cusp"],
                cuspal_sub_lord=csl_name,
                csl_star_lord=csl_star,
                csl_sub_lord=csl_sub,
                favorable_houses=ev["favorable"],
                unfavorable_houses=ev["unfavorable"],
                signified_houses=all_combined,
                promise_score=promise_score,
                verdict=verdict,
                description=desc,
                timing_hint=timing_hint,
            )
        )

    return results


_KP_PLANET_TRI: dict[str, tuple[str, str, str]] = {
    "Sun": ("Sun", "সূর্য", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चंद्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "बृहस्पति"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
    "Rahu": ("Rahu", "রাহু", "राहु"),
    "Ketu": ("Ketu", "কেতু", "केतु"),
}

_GOLDEN_RULE_DOMAIN: dict[int, tuple[str, str, str]] = {
    1: ("self-brand, independent consulting & personal leadership", "স্বাধীন ব্র্যান্ড, পরামর্শদাতা ও নিজস্ব নেতৃত্ব", "स्वतंत्र पहचान, परामर्श व आत्म-नेतृत्व"),
    2: ("finance, banking, family business, speech & jewelry", "অর্থ, ব্যাংকিং, পারিবারিক ব্যবসা ও বাণী-ক্ষেত্রে", "वित्त, बैंकिंग, पारिवारिक व्यापार व वाणी"),
    3: ("media, IT/comms, marketing, agency & travel deals", "মিডিয়া, যোগাযোগ, মার্কেটিং ও ভ্রমণ-বাণিজ্য", "मीडिया, संचार, मार्केटिंग व सेल्स"),
    4: ("real estate, automobiles, infrastructure & academics", "ভূমি, গৃহনির্মাণ, বাহন ও শিক্ষাক্ষেত্র", "रियल एस्टेट, वाहन, निर्माण व शिक्षा"),
    5: ("advisory, analytics, product design, teaching & creative arts", "উপদেষ্টা, প্রোডাক্ট ডিজাইন, শিক্ষা ও সৃজনশীলতা", "सलाहकार, प्रोडक्ट डिजाइन, शिक्षण व कला"),
    6: ("salaried service, healthcare, law, compliance & client operations", "চাকরি/সেবা, চিকিৎসা, আইন ও দৈনন্দিন পরিচালনা", "नौकरी, चिकित्सा, कानून व सेवा क्षेत्र"),
    7: ("partnerships, retail trade, brokerage & international clients", "অংশীদারিত্ব, ব্যবসা, ক্লায়েন্ট ডিল ও বাণিজ্য", "साझेदारी, व्यापार, ग्राहक डील व वाणिज्य"),
    8: ("research, insurance, audit, data science & deep investigation", "গবেষণা, বিমা, অডিট ও গভীর বিশ্লেষণ", "अनुसंधान, बीमा, ऑडिट व गहन विश्लेषण"),
    9: ("government administration, judiciary, higher learning & overseas commerce", "সরকারি প্রশাসন, উচ্চশিক্ষা ও বৈদেশিক বাণিজ্য", "सरकारी प्रशासन, उच्च शिक्षा व विदेश व्यापार"),
    10: ("executive authority, government posts, management & corporate rise", "উচ্চ প্রশাসনিক পদ, সরকারি/কর্পোরেট নেতৃত্ব", "उच्च प्रशासनिक पद, सरकारी कार्य व नेतृत्व"),
    11: ("large enterprise networks, tech platforms & high-gain syndicates", "বৃহৎ নেটওয়ার্ক, টেক প্ল্যাটফর্ম ও আয়ের উৎস", "बड़े नेटवर्क, टेक प्लेटफॉर्म व लाभकारी उद्यम"),
    12: ("MNCs, hospitals, foreign collaborations & back-end global systems", "বহুজাতিক সংস্থা, হাসপাতাল ও বিদেশ-সংযোগ", "बहुराष्ट्रीय कंपनी, अस्पताल व विदेश कार्य"),
}


def _kp_pl(name: str, lang: str) -> str:
    li = 1 if lang == "bn" else 2 if lang == "hi" else 0
    return _KP_PLANET_TRI.get(name, (name, name, name))[li]


def _kp_pick(lang: str, en: str, bn: str, hi: str) -> str:
    return bn if lang == "bn" else hi if lang == "hi" else en


def _parse_kp_dmy(s: str) -> datetime | None:
    try:
        return datetime.strptime(s.strip(), "%d-%m-%Y")
    except Exception:
        return None


def _parse_iso_dt(s: str) -> datetime | None:
    try:
        return datetime.strptime(s.strip()[:10], "%Y-%m-%d")
    except Exception:
        return None


def evaluate_unified_event_timing(
    *,
    cusps: list[KPCuspDetail],
    planet_sigs: list[KPPlanetSignificator],
    planets: list[KPPlanetDetail],
    dashas_list: list[KPDashaPeriod],
    sav_houses: list[int] | None = None,
    bnn_windows: list[dict[str, Any]] | None = None,
    reference_dt: datetime | None = None,
    language: str = "en",
    is_horary: bool = False,
) -> list[UnifiedEventTimingItem]:
    """Unified KP CSL Promise + Ashtakavarga SAV + Vimshottari Dasha + BNN Double-Transit calculator.

    Answers the 4 core native questions cleanly with Yes/No + dated windows:
    1. marriage ("When will I marry?")
    2. career_vs_business ("Govt Job / Service vs Business?")
    3. foreign ("Will I travel or settle abroad?")
    4. property_wealth ("Real estate, vehicle & wealth timing?")
    """
    lang = language if language in ("en", "bn", "hi") else "en"
    sig_map = {ps.planet: list(ps.all_signified_houses) for ps in planet_sigs}
    planet_map = {p.name: p for p in planets}
    sav = list(sav_houses) if sav_houses and len(sav_houses) == 12 else [28] * 12
    now_dt = (reference_dt or datetime.now(UTC).replace(tzinfo=None)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    horizon_end = now_dt + timedelta(days=365 * 8)

    def _sigs_with_star(pl_name: str) -> list[int]:
        own = sig_map.get(pl_name, [])
        pl = planet_map.get(pl_name)
        st = sig_map.get(pl.star_lord, []) if pl and pl.star_lord else []
        return sorted(set(own + st))

    def _sub_sigs(pl_name: str) -> list[int]:
        pl = planet_map.get(pl_name)
        return sig_map.get(pl.sub_lord, []) if pl and pl.sub_lord else []

    def _dt_intervals(categories: tuple[str, ...]) -> list[tuple[datetime, datetime, bool]]:
        out: list[tuple[datetime, datetime, bool]] = []
        for w in bnn_windows or []:
            if not isinstance(w, dict) or w.get("category") not in categories:
                continue
            sd = _parse_iso_dt(str(w.get("start_date", "")))
            ed = _parse_iso_dt(str(w.get("end_date", "")))
            if sd and ed and ed >= sd:
                out.append((sd, ed, bool(w.get("double_transit", False))))
        return out

    def _sav_grade(pts: int) -> str:
        if pts >= 30:
            return _kp_pick(lang, f"Very Strong ({pts} bindus)", f"অত্যন্ত বলবান ({pts} বিন্দু)", f"अत्यंत प्रबल ({pts} बिंदु)")
        if pts >= 25:
            return _kp_pick(lang, f"Balanced ({pts} bindus)", f"সুষম ({pts} বিন্দু)", f"संतुलित ({pts} बिंदु)")
        return _kp_pick(lang, f"Moderate / Effort ({pts} bindus)", f"পরিমিত ({pts} বিন্দু)", f"मध्यम ({pts} बिंदु)")

    def _scan_dasha_windows(
        fav: list[int],
        neg: list[int],
        bnn_cats: tuple[str, ...],
        limit: int = 3,
    ) -> tuple[list[UnifiedEventDashaWindow], bool]:
        dt_spans = _dt_intervals(bnn_cats)
        scored: list[tuple[int, datetime, UnifiedEventDashaWindow]] = []
        fav_set = set(fav)
        neg_set = set(neg)

        for md in dashas_list:
            md_end = _parse_kp_dmy(md.end_date)
            md_start = _parse_kp_dmy(md.start_date)
            if not md_end or not md_start or md_end < now_dt or md_start > horizon_end:
                continue
            md_s = set(_sigs_with_star(md.lord))
            md_fav = sorted(fav_set & md_s)
            if not md_fav:
                continue
            md_only_neg = len(md_fav) == 1 and len(neg_set & md_s) >= 2

            for ad in md.sub_periods:
                ad_end = _parse_kp_dmy(ad.end_date)
                ad_start = _parse_kp_dmy(ad.start_date)
                if not ad_end or not ad_start or ad_end < now_dt or ad_start > horizon_end:
                    continue
                ad_s = set(_sigs_with_star(ad.lord))
                ad_fav = sorted(fav_set & ad_s)
                if not ad_fav:
                    continue
                combined_fav = sorted(set(md_fav) | set(ad_fav))
                if len(combined_fav) < 2 and md_only_neg:
                    continue

                # Find sharpest Pratyantardasha inside this AD overlapping [now_dt .. horizon_end]
                best_pd = ""
                best_pd_start = ad_start
                best_pd_end = ad_end
                best_pd_hits = -1
                for pd in ad.sub_periods:
                    pd_end = _parse_kp_dmy(pd.end_date)
                    pd_start = _parse_kp_dmy(pd.start_date)
                    if not pd_end or not pd_start or pd_end < now_dt or pd_start > horizon_end:
                        continue
                    pd_hits = len(fav_set & set(_sigs_with_star(pd.lord)))
                    if pd_hits > best_pd_hits:
                        best_pd_hits = pd_hits
                        best_pd = pd.lord
                        best_pd_start = pd_start
                        best_pd_end = pd_end

                win_start = best_pd_start if best_pd_hits > 0 else ad_start
                win_end = best_pd_end if best_pd_hits > 0 else ad_end

                # Check Double-Transit / BNN overlap across the AD window
                dt_overlap = False
                for b_sd, b_ed, is_dt in dt_spans:
                    if b_ed >= win_start and b_sd <= win_end and is_dt:
                        dt_overlap = True
                        break

                is_cur = ad_start <= now_dt <= ad_end
                rank_pts = (
                    (3 if dt_overlap else 0)
                    + len(combined_fav) * 2
                    + (1 if is_cur else 0)
                    - len(neg_set & ad_s)
                )
                scored.append((
                    -rank_pts,
                    win_start,
                    UnifiedEventDashaWindow(
                        md_lord=md.lord,
                        ad_lord=ad.lord,
                        pd_lord=best_pd,
                        md_lord_local=_kp_pl(md.lord, lang),
                        ad_lord_local=_kp_pl(ad.lord, lang),
                        pd_lord_local=_kp_pl(best_pd, lang) if best_pd else "",
                        start_date=max(win_start, now_dt).strftime("%d-%m-%Y"),
                        end_date=win_end.strftime("%d-%m-%Y"),
                        matched_houses=combined_fav,
                        double_transit_overlap=dt_overlap,
                        is_current=is_cur,
                    ),
                ))

        # Keep chronological/priority balance: pick highest rank windows then sort ascending by date
        scored.sort(key=lambda x: (x[0], x[1]))
        top_items = [x[2] for x in scored[:limit]]
        top_items.sort(key=lambda w: _parse_kp_dmy(w.start_date) or now_dt)
        any_dt = any(w.double_transit_overlap for w in top_items)
        return top_items, any_dt

    items: list[UnifiedEventTimingItem] = []

    # ------------------------------------------------------------------ 1. MARRIAGE
    c7 = cusps[6]
    c5 = cusps[4]
    csl7 = c7.sub_lord
    csl7_pl = planet_map.get(csl7)
    csl7_star = csl7_pl.star_lord if csl7_pl else ""
    all7 = _sigs_with_star(csl7)
    sub7 = _sub_sigs(csl7)
    m_fav = [h for h in (2, 7, 11) if h in all7]
    m_neg = [h for h in (6, 10, 12) if h in all7]
    m_delay = [h for h in (4, 6, 10) if h in all7]
    sav7 = sav[6]
    c5_all = _sigs_with_star(c5.sub_lord)
    is_love_link = (5 in all7) or (7 in c5_all and 11 in c5_all)

    m_denied = (len(m_fav) == 0 and len(m_neg) > 0) or (
        len(set(sub7) & {2, 7, 11}) == 0 and len(set(sub7) & {6, 10, 12}) > 0 and len(m_fav) <= len(m_neg)
    )
    if m_denied:
        m_status = "no"
        m_score = max(20, 38 - len(m_neg) * 5)
        m_badge = _kp_pick(lang, "CHALLENGING · Negated", "প্রতিবন্ধক যোগ (প্রতিকারযোগ্য)", "बाधित योग (उपाय आवश्यक)")
    elif m_delay and len(m_fav) <= 2:
        m_status = "conditional"
        m_score = min(74, 48 + len(m_fav) * 10 - len(m_neg) * 4 + (4 if sav7 >= 28 else 0))
        m_badge = _kp_pick(lang, "YES (Delayed / Effort)", "হ্যাঁ (বিলম্বে / প্রচেষ্টায়)", "हाँ (विलंब / प्रयास से)")
    else:
        m_status = "yes"
        m_score = max(60, min(96, 56 + len(m_fav) * 12 - len(m_neg) * 5 + (5 if sav7 >= 28 else 0)))
        m_badge = _kp_pick(lang, "YES · Marriage Promised", "হ্যাঁ · বিবাহ নিশ্চিত", "हाँ · विवाह प्रबल योग")

    m_tag = (
        _kp_pick(lang, "Love / Choice Marriage Affinity (5+7+11)", "প্রেম বা পছন্দের বিবাহ যোগ (৫+৭+১১)", "प्रेम विवाह का प्रबल संकेत (5+7+11)")
        if is_love_link and m_status != "no"
        else _kp_pick(lang, "Classical / Family Alliance (2+7+11)", "পারিবারিক ও সুশৃঙ্খল বিবাহ যোগ", "पारिवारिक एवं पारंपरिक विवाह योग")
    )
    m_wins, m_dt = _scan_dasha_windows([2, 7, 11], [6, 10, 12], ("marriage",))
    m_rng = f"{m_wins[0].start_date} → {m_wins[0].end_date}" if m_wins else _kp_pick(lang, "Await next 2/7/11 Dasha cycle", "পরবর্তী ২/৭/১১ দশা চক্রে", "आगामी 2/7/11 दशा चक्र में")
    items.append(UnifiedEventTimingItem(
        question_key="marriage",
        question_title=_kp_pick(lang, "When Will I Marry? (Promise & Timing)", "আমার বিয়ে কবে হবে? (সময়সীমা ও যোগ)", "मेरा विवाह कब होगा? (योग व समय)"),
        promise_status=m_status,  # type: ignore[arg-type]
        answer_badge=m_badge,
        recommendation_tag=m_tag,
        primary_cusp=7,
        cuspal_sub_lord=csl7,
        cuspal_sub_lord_local=_kp_pl(csl7, lang),
        csl_star_lord=csl7_star,
        csl_star_lord_local=_kp_pl(csl7_star, lang) if csl7_star else "",
        favorable_houses=[2, 7, 11],
        negating_houses=[6, 10, 12],
        signified_houses=all7,
        promise_score=m_score,
        sav_bindus=sav7,
        sav_strength=_sav_grade(sav7),
        primary_date_range=m_rng,
        timing_windows=m_wins,
        double_transit_active=m_dt,
        summary=_kp_pick(
            lang,
            f"7th CSL {_kp_pl(csl7, lang)} signifies {m_fav or all7}; 7th house Ashtakavarga holds {sav7} bindus. {m_tag}.",
            f"৭ম কাস্পাল সাব-লর্ড {_kp_pl(csl7, lang)} {m_fav or all7} ভাব নির্দেশ করছে ও ৭ম ভাবে অষ্টকবর্গ শক্তি {sav7} বিন্দু। {m_tag}।",
            f"7वें भाव के CSL {_kp_pl(csl7, lang)} भाव {m_fav or all7} को दर्शा रहे हैं व अष्टकवर्ग बल {sav7} बिंदु है। {m_tag}।",
        ),
        timing_verdict=_kp_pick(
            lang,
            f"Peak window: {m_rng}." + (" Double-Transit on 7th house confirms this span." if m_dt else ""),
            f"সম্ভাব্য শুভ সময়: {m_rng}।" + (" গুরু-শনির ডাবল-ট্রানজিট এই সময়কে নিশ্চিত করছে।" if m_dt else ""),
            f"संभावित शुभ अवधि: {m_rng}।" + (" गुरु-शनि डबल-ट्रांजिट इस समय की पुष्टि करता है।" if m_dt else ""),
        ),
    ))

    # ------------------------------------------------------------------ 2. GOVT JOB / SERVICE VS BUSINESS
    c10 = cusps[9]
    c6 = cusps[5]
    csl10 = c10.sub_lord
    csl10_pl = planet_map.get(csl10)
    csl10_star = csl10_pl.star_lord if csl10_pl else ""
    golden_h = planet_map[csl10_star].bhav_house if csl10_star in planet_map else None
    all10 = _sigs_with_star(csl10)
    all6 = _sigs_with_star(c6.sub_lord)
    sav10 = sav[9]
    sun_all = _sigs_with_star("Sun")

    # Client Book P.25-27 scoring: 6th by 10th CSL = Job; 7th by 10th CSL & 10th by 7th CSL = Business; Sun authority = Govt/Admin
    job_pts = (22 if 6 in all10 else 0) + len(set(all10) & {2, 6, 10, 11}) * 12 + len(set(all6) & {2, 6, 10, 11}) * 6
    biz_pts = (22 if 7 in all10 else 0) + (14 if 10 in all7 else 0) + len(set(all10) & {2, 7, 10, 11}) * 12
    govt_bonus = (18 if (csl10 == "Sun" or csl10_star == "Sun" or "Sun" in {c10.sign_lord, c10.star_lord}) else 0) + (
        12 if len(set(sun_all) & {6, 10, 11}) >= 2 else 0
    )

    is_biz = biz_pts >= job_pts + 8
    is_govt = (not is_biz) and (job_pts >= biz_pts or govt_bonus >= 18) and (govt_bonus >= 12 or sav10 >= 28)
    if is_govt:
        c_tag = _kp_pick(lang, "Government / Authority Service (2+6+10+11 + Sun)", "সরকারি / উচ্চ প্রশাসনিক চাকরি যোগ", "सरकारी नौकरी / उच्च प्रशासनिक सेवा")
        c_fav = [2, 6, 10, 11]
    elif not is_biz and job_pts >= biz_pts + 6:
        c_tag = _kp_pick(lang, "Salaried Job / Corporate Career (2+6+10+11)", "স্থায়ী চাকরি ও পদোন্নতি (২+৬+১০+১১)", "स्थायी नौकरी एवं पदोन्नति (2+6+10+11)")
        c_fav = [2, 6, 10, 11]
    elif is_biz:
        c_tag = _kp_pick(lang, "Independent Business & Enterprise (2+7+10+11)", "স্বাধীন ব্যবসা ও বাণিজ্য (২+৭+১০+১১)", "स्वतंत्र व्यापार एवं व्यवसाय (2+7+10+11)")
        c_fav = [2, 7, 10, 11]
    else:
        c_tag = _kp_pick(lang, "Balanced Dual Path (Service + Side Venture)", "চাকরি ও ব্যবসা উভয়ের সমন্বিত যোগ", "नौकरी व व्यापार दोनों का संतुलित योग")
        c_fav = [2, 6, 10, 11]

    c_fav_hits = [h for h in c_fav if h in all10]
    c_neg_hits = [h for h in (5, 8, 12) if h in all10]
    c_status = "no" if (len(c_fav_hits) == 0 and len(c_neg_hits) > 0) else ("conditional" if 8 in c_neg_hits else "yes")
    c_score = max(25, min(96, 52 + len(c_fav_hits) * 10 + (6 if sav10 >= 28 else 0) - len(c_neg_hits) * 6))
    c_badge = (
        _kp_pick(lang, "YES · Strong Rise", "হ্যাঁ · শক্তিশালী কর্মযোগ", "हाँ · प्रबल कार्ययोग")
        if c_status == "yes"
        else _kp_pick(lang, "STEADY · Guard 8th Risk", "মধ্যম · পরিবর্তনে সতর্কতা", "मध्यम · सतर्कता आवश्यक")
    )
    gr_txt = _kp_pick(lang, *_GOLDEN_RULE_DOMAIN[golden_h]) if golden_h in _GOLDEN_RULE_DOMAIN else ""
    c_wins, c_dt = _scan_dasha_windows(c_fav, [5, 8, 12], ("career", "property"))
    c_rng = f"{c_wins[0].start_date} → {c_wins[0].end_date}" if c_wins else _kp_pick(lang, "Next 10th-signifying Dasha", "পরবর্তী ১০ম-কারক দশা", "आगामी 10वें भाव की दशा")
    items.append(UnifiedEventTimingItem(
        question_key="career_vs_business",
        question_title=_kp_pick(lang, "Govt Job / Service vs Business?", "সরকারি চাকরি নাকি ব্যবসা?", "सरकारी नौकरी या व्यापार?"),
        promise_status=c_status,  # type: ignore[arg-type]
        answer_badge=c_badge,
        recommendation_tag=c_tag,
        primary_cusp=10,
        cuspal_sub_lord=csl10,
        cuspal_sub_lord_local=_kp_pl(csl10, lang),
        csl_star_lord=csl10_star,
        csl_star_lord_local=_kp_pl(csl10_star, lang) if csl10_star else "",
        golden_rule_house=golden_h,
        favorable_houses=c_fav,
        negating_houses=[5, 8, 12],
        signified_houses=all10,
        promise_score=c_score,
        sav_bindus=sav10,
        sav_strength=_sav_grade(sav10),
        primary_date_range=c_rng,
        timing_windows=c_wins,
        double_transit_active=c_dt,
        summary=_kp_pick(
            lang,
            f"Verdict: {c_tag}. 10th CSL {_kp_pl(csl10, lang)} signifies {all10} (10th SAV: {sav10} bindus)." + (f" Golden Rule (Star Lord in H{golden_h}): excel in {gr_txt}." if golden_h and gr_txt else ""),
            f"সিদ্ধান্ত: {c_tag}। ১০ম CSL {_kp_pl(csl10, lang)} {all10} নির্দেশ করছে (১০ম অষ্টকবর্গ: {sav10} বিন্দু)।" + (f" গোল্ডেন রুল (নক্ষত্র স্বামী H{golden_h}): {gr_txt} ক্ষেত্রে সাফল্য।" if golden_h and gr_txt else ""),
            f"निर्णय: {c_tag}। 10वें CSL {_kp_pl(csl10, lang)} भाव {all10} दर्शाते हैं (अष्टकवर्ग: {sav10} बिंदु)।" + (f" स्वर्णिम नियम (नक्षत्र स्वामी H{golden_h}): {gr_txt} में सफलता।" if golden_h and gr_txt else ""),
        ),
        timing_verdict=_kp_pick(
            lang,
            f"Breakthrough / promotion window: {c_rng}.",
            f"পদোন্নতি বা নতুন শুরু: {c_rng}।",
            f"पदोन्नति या नई शुरुआत: {c_rng}।",
        ),
    ))

    # ------------------------------------------------------------------ 3. FOREIGN TRAVEL & SETTLEMENT
    c12 = cusps[11]
    c9 = cusps[8]
    csl12 = c12.sub_lord
    csl12_pl = planet_map.get(csl12)
    csl12_star = csl12_pl.star_lord if csl12_pl else ""
    all12 = _sigs_with_star(csl12)
    sub12 = _sub_sigs(csl12)
    f_fav = [h for h in (3, 9, 12) if h in all12]
    f_neg = [h for h in (4, 11) if h in all12]
    sav12 = sav[11]
    f_denied = len(f_fav) == 0 and len(f_neg) > 0
    if f_denied:
        f_status = "no"
        f_score = max(20, 40 - len(f_neg) * 6)
        f_badge = _kp_pick(lang, "DOMESTIC · Stay Rooted", "স্বদেশেই স্থিতি প্রবল", "स्वदेश में ही स्थिरता")
    elif f_neg and len(f_fav) <= 2:
        f_status = "conditional"
        f_score = min(75, 50 + len(f_fav) * 10 - len(f_neg) * 3)
        f_badge = _kp_pick(lang, "CONDITIONAL · Work/Study Trips", "শর্তসাপেক্ষ বিদেশ ভ্রমণ", "अल्पकालिक विदेश यात्रा संभव")
    else:
        f_status = "yes"
        f_score = max(62, min(95, 55 + len(f_fav) * 12 + (5 if 9 in _sigs_with_star(c9.sub_lord) else 0)))
        f_badge = _kp_pick(lang, "YES · Foreign Yoga Active", "হ্যাঁ · বিদেশ যাত্রা/নিবাস যোগ", "हाँ · प्रबल विदेश योग")
    f_wins, f_dt = _scan_dasha_windows([3, 9, 12], [4], ("wealth", "career"))
    f_rng = f"{f_wins[0].start_date} → {f_wins[0].end_date}" if f_wins else _kp_pick(lang, "During 3/9/12 Dasha sub-period", "৩/৯/১২ দশা অন্তর্দশায়", "3/9/12 भाव की दशा में")
    items.append(UnifiedEventTimingItem(
        question_key="foreign",
        question_title=_kp_pick(lang, "Will I Travel or Settle Abroad?", "বিদেশ যাত্রা ও প্রবাস হবে কি?", "क्या विदेश यात्रा या निवास होगा?"),
        promise_status=f_status,  # type: ignore[arg-type]
        answer_badge=f_badge,
        recommendation_tag=_kp_pick(
            lang,
            "Long-Term Overseas / MNC Link" if f_status == "yes" else ("Short International Travel" if f_status == "conditional" else "Homeland Prosperity"),
            "দীর্ঘমেয়াদি প্রবাস / বিদেশ যোগ" if f_status == "yes" else ("সংক্ষিপ্ত বিদেশ ভ্রমণ" if f_status == "conditional" else "স্বদেশে উন্নতি"),
            "दीर्घकालिक विदेश निवास" if f_status == "yes" else ("अल्पकालिक विदेश भ्रमण" if f_status == "conditional" else "स्वदेश में उन्नति"),
        ),
        primary_cusp=12,
        cuspal_sub_lord=csl12,
        cuspal_sub_lord_local=_kp_pl(csl12, lang),
        csl_star_lord=csl12_star,
        csl_star_lord_local=_kp_pl(csl12_star, lang) if csl12_star else "",
        favorable_houses=[3, 9, 12],
        negating_houses=[4, 11],
        signified_houses=all12,
        promise_score=f_score,
        sav_bindus=sav12,
        sav_strength=_sav_grade(sav12),
        primary_date_range=f_rng,
        timing_windows=f_wins,
        double_transit_active=f_dt,
        summary=_kp_pick(
            lang,
            f"12th CSL {_kp_pl(csl12, lang)} signifies {all12} (Sub-Lord: {sub12}; 12th SAV: {sav12}).",
            f"১২শ CSL {_kp_pl(csl12, lang)} {all12} নির্দেশ করছে (সাব: {sub12}, ১২শ অষ্টকবর্গ: {sav12})।",
            f"12वें CSL {_kp_pl(csl12, lang)} भाव {all12} दर्शा रहे हैं (उपस्वामी: {sub12}, अष्टकवर्ग: {sav12})।",
        ),
        timing_verdict=_kp_pick(
            lang,
            f"Visa / overseas travel timing: {f_rng}.",
            f"ভিসা ও বিদেশ যাত্রার সময়: {f_rng}।",
            f"वीजा एवं विदेश यात्रा समय: {f_rng}।",
        ),
    ))

    # ------------------------------------------------------------------ 4. PROPERTY, VEHICLE & WEALTH
    c4 = cusps[3]
    csl4 = c4.sub_lord
    csl4_pl = planet_map.get(csl4)
    csl4_star = csl4_pl.star_lord if csl4_pl else ""
    all4 = _sigs_with_star(csl4)
    p_fav = [h for h in (4, 11, 12) if h in all4]
    p_neg = [h for h in (3, 5, 8) if h in all4]
    sav4 = sav[3]
    p_status = "no" if (len(p_fav) == 0 and len(p_neg) > 0) else ("conditional" if len(p_neg) > len(p_fav) else "yes")
    p_score = max(25, min(95, 52 + len(p_fav) * 12 + (5 if sav4 >= 28 else 0) - len(p_neg) * 5))
    p_badge = (
        _kp_pick(lang, "YES · Asset Acquisition", "হ্যাঁ · গৃহ ও বাহন যোগ", "हाँ · भवन एवं वाहन योग")
        if p_status == "yes"
        else _kp_pick(lang, "CONDITIONAL · Caution Deeds", "দলিল যাচাই করে ক্রয়", "दस्तावेज़ जाँचकर निर्णय लें")
    )
    p_wins, p_dt = _scan_dasha_windows([4, 11, 12, 2], [3, 5, 8], ("property", "wealth"))
    p_rng = f"{p_wins[0].start_date} → {p_wins[0].end_date}" if p_wins else _kp_pick(lang, "Next 4/11 Dasha cycle", "পরবর্তী ৪/১১ দশা চক্রে", "आगामी 4/11 दशा चक्र में")
    items.append(UnifiedEventTimingItem(
        question_key="property_wealth",
        question_title=_kp_pick(lang, "Own House, Land & Vehicle?", "বাড়ি, জমি ও বাহন সুখ?", "मकान, भूमि व वाहन सुख?"),
        promise_status=p_status,  # type: ignore[arg-type]
        answer_badge=p_badge,
        recommendation_tag=_kp_pick(lang, "4th CSL (4+11+12) + SAV Check", "৪র্থ CSL ও অষ্টকবর্গ সমন্বয়", "4था CSL एवं अष्टकवर्ग संयोग"),
        primary_cusp=4,
        cuspal_sub_lord=csl4,
        cuspal_sub_lord_local=_kp_pl(csl4, lang),
        csl_star_lord=csl4_star,
        csl_star_lord_local=_kp_pl(csl4_star, lang) if csl4_star else "",
        favorable_houses=[4, 11, 12],
        negating_houses=[3, 5, 8],
        signified_houses=all4,
        promise_score=p_score,
        sav_bindus=sav4,
        sav_strength=_sav_grade(sav4),
        primary_date_range=p_rng,
        timing_windows=p_wins,
        double_transit_active=p_dt,
        summary=_kp_pick(
            lang,
            f"4th CSL {_kp_pl(csl4, lang)} signifies {all4} (4th SAV: {sav4} bindus; H11 gains SAV: {sav[10]}).",
            f"৪র্থ CSL {_kp_pl(csl4, lang)} {all4} নির্দেশ করছে (৪র্থ অষ্টকবর্গ: {sav4}, ১১শ লাভ: {sav[10]} বিন্দু)।",
            f"4थे CSL {_kp_pl(csl4, lang)} भाव {all4} दर्शाते हैं (4था अष्टकवर्ग: {sav4}, 11वाँ लाभ: {sav[10]} बिंदु)।",
        ),
        timing_verdict=_kp_pick(
            lang,
            f"Registry / purchase window: {p_rng}." + (" Double-Transit on 4th/11th strengthens it." if p_dt else ""),
            f"ক্রয় ও রেজিস্ট্রির শুভ সময়: {p_rng}।" + (" ৪র্থ/১১শ ভাবে ডাবল-ট্রানজিট সহায়ক।" if p_dt else ""),
            f"खरीद व रजिस्ट्री की अवधि: {p_rng}।" + (" 4थे/11वें पर डबल-ट्रांजिट सहायक है।" if p_dt else ""),
        ),
    ))

    # Apply Book P54-55 Untenanted CSL Boost & Horary Retrograde Rejection Guards consistently
    for item in items:
        csl_pl = planet_map.get(item.cuspal_sub_lord)
        star_pl = planet_map.get(item.csl_star_lord) if item.csl_star_lord else None
        is_csl_retro = bool(getattr(csl_pl, "is_retrograde", False)) and item.cuspal_sub_lord not in ("Rahu", "Ketu")
        is_star_retro = bool(getattr(star_pl, "is_retrograde", False)) and item.csl_star_lord not in ("Rahu", "Ketu")
        is_untenanted = bool(getattr(csl_pl, "is_untenanted", False))

        if is_untenanted and item.promise_status != "no":
            item.promise_score = min(98, item.promise_score + 6)
            item.recommendation_tag += _kp_pick(lang, " · Untenanted CSL Boost", " · Untenanted CSL বল", " · Untenanted CSL बल")

        if is_horary and is_star_retro:
            item.promise_status = "no"
            item.promise_score = 15
            item.answer_badge = _kp_pick(lang, "DENIED · CSL Star Retrograde", "অস্বীকৃত · CSL নক্ষত্র বক্রী", "अस्वीकृत · CSL नक्षत्र वक्री")
            item.summary += _kp_pick(
                lang,
                f" Horary Rule (P54): {item.cuspal_sub_lord}'s Star Lord ({item.csl_star_lord}) is retrograde — matter will not fructify.",
                f" হোরারি বিধি (পৃষ্ঠা ৫৪): {item.cuspal_sub_lord_local}-এর নক্ষত্র পতি ({item.csl_star_lord_local}) বক্রী হওয়ায় হোরারিতে কাজটি হবে না।",
                f" होरारी नियम (पृष्ठ 54): {item.cuspal_sub_lord_local} का नक्षत्र स्वामी ({item.csl_star_lord_local}) वक्री होने से कार्य सिद्ध नहीं होगा।",
            )
        elif is_horary and is_csl_retro:
            if item.promise_status == "yes":
                item.promise_status = "conditional"
            item.promise_score = min(item.promise_score, 52)
            item.answer_badge = _kp_pick(lang, "HOLD · Until CSL Direct", "স্থগিত · CSL মার্গী হওয়া পর্যন্ত", "प्रतीक्षा · CSL मार्गी होने तक")
            item.summary += _kp_pick(
                lang,
                f" Horary Rule (P54): Cuspal Sub Lord {item.cuspal_sub_lord} is retrograde — progress resumes once it turns direct.",
                f" হোরারি বিধি (পৃষ্ঠা ৫৪): মূল CSL {item.cuspal_sub_lord_local} বক্রী থাকায় মার্গী না হওয়া পর্যন্ত কাজটি আটকে থাকবে।",
                f" होरारी नियम (पृष्ठ 54): मुख्य CSL {item.cuspal_sub_lord_local} वक्री है — मार्गी होने के बाद ही कार्य बनेगा।",
            )

    return items


def _calculate_kp_aspects(
    planets: list[KPPlanetDetail], language: str = "en"
) -> list[KPAspectItem]:
    """Calculates Western & KP Angular Aspects with precise orbs:
    Conjunction (0° ±8°), Sextile (60° ±6°), Square (90° ±6°), Trine (120° ±8°), Opposition (180° ±8°).
    """
    aspects = []
    aspect_defs = [
        (
            "Conjunction",
            "☌",
            0.0,
            8.0,
            "Harmonious",
            "Intense merger and blending of planetary forces.",
            "গ্রহদ্বয়ের শক্তির নিবিড় মিলন ও সমন্বয়।",
            "ग्रह शक्तियों का गहन मिलन एवं समन्वय।",
        ),
        (
            "Sextile",
            "⚹",
            60.0,
            6.0,
            "Harmonious",
            "Favorable cooperative flow and friendly opportunities.",
            "পারস্পরিক সহায়তা ও শুভ সুযোগের সৃষ্টি।",
            "सकारात्मक सहयोग एवं अनुकूल अवसरों की प्राप्ति।",
        ),
        (
            "Square",
            "□",
            90.0,
            6.0,
            "Challenging",
            "Dynamic tension, testing hurdles, and growth through effort.",
            "কর্মপ্রচেষ্টার মাধ্যমে বাধা অতিক্রম ও মানসিক সংঘাত।",
            "कठिन प्रयास व संघर्ष के उपरांत सफलता।",
        ),
        (
            "Trine",
            "△",
            120.0,
            8.0,
            "Harmonious",
            "Effortless luck, fortune, and highest harmonious synergy.",
            "অক্লান্ত সৌভাগ্য, সর্বোচ্চ সম্প্রীতি ও দৈব অনুগ্রহ।",
            "सहज सौभाग्य, उच्च सामंजस्य व दैवीय कृपा।",
        ),
        (
            "Opposition",
            "☍",
            180.0,
            8.0,
            "Challenging",
            "Polarity, direct confrontation, or need for balance.",
            "সরাসরি সংঘাত ও ভারসাম্য রক্ষার প্রয়োজনীয়তা।",
            "प्रत्यक्ष टकराव एवं संतुलन बनाए रखने की आवश्यकता।",
        ),
    ]

    n = len(planets)
    for i in range(n):
        for j in range(i + 1, n):
            p1 = planets[i]
            p2 = planets[j]
            diff = abs(p1.longitude - p2.longitude) % 360.0
            if diff > 180.0:
                diff = 360.0 - diff

            for item in aspect_defs:
                asp_name, asp_sym, target_angle, orb, nature, sig_en, sig_bn, sig_hi = item
                actual_orb = abs(diff - target_angle)
                if actual_orb <= orb:
                    aspect_loc_map = {
                        "Conjunction": ("Conjunction", "যুতি", "युति"),
                        "Sextile": ("Sextile", "সেক্সটাইল (লাভ দৃষ্টি)", "षष्ठक (लाभ दृष्टि)"),
                        "Square": ("Square", "কেন্দ্র দৃষ্টি", "केंद्र दृष्टि"),
                        "Trine": ("Trine", "ত্রিকোণ দৃষ্টি", "त्रिकोण दृष्टि"),
                        "Opposition": ("Opposition", "সমসপ্তক দৃষ্টি", "प्रतियुति"),
                    }
                    p1_loc = _kp_pl(p1.name, language)
                    p2_loc = _kp_pl(p2.name, language)
                    a_pair = aspect_loc_map.get(asp_name, (asp_name, asp_name, asp_name))
                    if language == "bn":
                        sig = f"{p1_loc} ও {p2_loc} {a_pair[1]} ({asp_sym}) দৃষ্টিতে আবদ্ধ। {sig_bn}"
                    elif language == "hi":
                        sig = f"{p1_loc} और {p2_loc} {a_pair[2]} ({asp_sym}) दृष्टि में स्थित हैं। {sig_hi}"
                    else:
                        sig = f"{p1.name} and {p2.name} in {asp_name} ({asp_sym}). {sig_en}"

                    aspects.append(
                        KPAspectItem(
                            planet_1=p1.name,
                            planet_2=p2.name,
                            aspect_name=asp_name,
                            aspect_symbol=asp_sym,
                            angle_degrees=round(diff, 2),
                            orb_degrees=round(actual_orb, 2),
                            nature=nature,
                            significance=sig,
                        )
                    )
                    break
    return aspects


def _calculate_kp_remedies(
    planets: list[KPPlanetDetail],
    cusps: list[KPCuspDetail],
    language: str = "en",
    running_md: str = "",
    running_ad: str = "",
) -> list[KPRemedyItem]:
    """Provides 43-day Lal Kitab and classical Vedic remedies prioritizing running MD/AD
    plus afflicted planets occupying 6th, 8th, or 12th houses (per Rahul Kaushik Ch. 9).
    """
    from app.services.astrology.dasha_extensions import PLANET_REMEDY_DATA

    remedies_db = {
        "Saturn": {
            "problem_en": "Obstacles, chronic delays, bone/joint stiffness, or career stagnation",
            "problem_bn": "কাজে বিলম্ব, বাতের সমস্যা, হাড়ের কষ্ট বা পেশাগত বাধা",
            "problem_hi": "कार्यों में विलंब, जोड़ो का दर्द अथवा आजीविका में बाधा",
            "upaya_en": "Chhaya Daan: Look at your reflection in mustard oil in a steel bowl and donate on Saturdays for 43 days (Rahul Kaushik Ch. 9).",
            "upaya_bn": "ছায়াদান: শনিবার স্টিলের বাটিতে সর্ষের তেলে নিজের মুখ দেখে তা দান করুন (টানা ৪৩ দিন)।",
            "upaya_hi": "छाया दान: शनिवार को कटोरी में सरसों के तेल में अपना चेहरा देखकर दान करें।",
            "mantra": "Om Pram Preem Proum Sah Shanaishcharaya Namah (108 times)",
            "charity_en": "Donate black sesame seeds, iron vessels, or footwear to needy laborers.",
            "charity_bn": "কালো তিল, লোহার পাত্র বা শ্রমজীবী মানুষদের জুতো দান করুন।",
            "charity_hi": "काले तिल, लोहे के बर्तन या जूते-चप्पल जरूरतमंदों को दान करें।",
        },
        "Mars": {
            "problem_en": "Impatience, anger, sudden injury, blood pressure, or property disputes",
            "problem_bn": "অতিরিক্ত রাগ, রক্তচাপ, আঘাতের আশঙ্কা বা জমি সংক্রান্ত বিরোধ",
            "problem_hi": "क्रोध, रक्तचाप, चोट-चपेट अथवा भूमि विवाद",
            "upaya_en": "Throw sweet revadiyan or patisha in flowing water on Tuesdays (Rahul Kaushik Ch. 9).",
            "upaya_bn": "মঙ্গলবার মিষ্টি রেউড়ি বা বাতাসা প্রবাহিত জলে বিসর্জন দিন।",
            "upaya_hi": "मंगलवार को बहते पानी में रेवड़ियां या बताशे प्रवाहित करें।",
            "mantra": "Om Kram Kreem Kroum Sah Bhaumaya Namah (108 times)",
            "charity_en": "Donate red lentils (masoor dal) or jaggery on Tuesdays.",
            "charity_bn": "মঙ্গলবার লাল মসুর ডাল বা গুড় দান করুন।",
            "charity_hi": "मंगलवार को लाल मसूर की दाल अथवा गुड़ दान करें।",
        },
        "Rahu": {
            "problem_en": "Mental confusion, insomnia, illusions, erratic ups and downs",
            "problem_bn": "মানসিক দ্বিধা, অনিদ্রা, অমূলক ভয় ও আকস্মিক উত্থান-পতন",
            "problem_hi": "मानसिक भ्रम, अनिद्रा, भय एवं अचानक उतार-चढ़ाव",
            "upaya_en": "Throw wooden coal or donate radish in flowing water on Wednesdays/Saturdays.",
            "upaya_bn": "প্রবাহিত জলে কাঁচা কাঠকয়লা বা মুলো বিসর্জন দিন।",
            "upaya_hi": "बहते पानी में कच्चा कोयला या मूली प्रवाहित करें।",
            "mantra": "Om Bhram Bhreem Bhroum Sah Rahave Namah",
            "charity_en": "Feed stray birds and fish regularly on Saturday mornings.",
            "charity_bn": "শনিবার সকালে পাখি ও মাছকে দানা খাওয়ান।",
            "charity_hi": "शनिवार सुबह पक्षियों और मछलियों को दाना खिलाएं।",
        },
        "Ketu": {
            "problem_en": "Spine/joint pain, detachment, urinary ailments, or mysterious obstacles",
            "problem_bn": "মেরুদণ্ড বা গাঁটের ব্যথা, প্রস্রাবের সমস্যা ও গোপন বাধা",
            "problem_hi": "रीढ़ या जोड़ों का दर्द, मूत्र विकार एवं अज्ञात बाधाएं",
            "upaya_en": "Feed sweet roti (sweet bread) to stray black dogs regularly.",
            "upaya_bn": "পথের কুকুরদের নিয়মিত মিষ্টি রুটি খাওয়ান।",
            "upaya_hi": "सड़क के कुत्तों को मीठी रोटी खिलाएं।",
            "mantra": "Om Stram Streem Stroum Sah Ketave Namah",
            "charity_en": "Donate multi-colored blankets to elderly hermits or monks.",
            "charity_bn": "প্রবীণ সাধু বা অসহায় ব্যক্তিদের কম্বল দান করুন।",
            "charity_hi": "जरूरतमंदों को दोरंगा कंबल दान करें।",
        },
        "Sun": {
            "problem_en": "Lack of recognition, eye strain, cardiac fatigue, or paternal friction",
            "problem_bn": "কাজের সঠিক স্বীকৃতি না পাওয়া, চোখের সমস্যা বা পিতৃ বিরোধ",
            "problem_hi": "यश की कमी, नेत्र विकार अथवा पिता से मतभेद",
            "upaya_en": "Throw jaggery (gur) in flowing water and offer copper Arghya at sunrise.",
            "upaya_bn": "সূর্যোদয়ে তামার পাত্রে জল অর্পণ করুন ও প্রবাহিত জলে গুড় অর্পণ করুন।",
            "upaya_hi": "सूर्य को तांबे के लोटे से अर्घ्य दें और बहते पानी में गुड़ बहाएं।",
            "mantra": "Om Hram Hreem Hroum Sah Suryaya Namah",
            "charity_en": "Donate wheat or copper vessels on Sundays.",
            "charity_bn": "রবিবার গম বা তামার পাত্র দান করুন।",
            "charity_hi": "रविवार को गेहूं अथवा तांबे के बर्तन दान करें।",
        },
        "Mercury": {
            "problem_en": "Nervous exhaustion, speech stammer, skin allergy, or contract delays",
            "problem_bn": "স্নায়বিক দুর্বলতা, ত্বকের সমস্যা বা ব্যবসায়িক চুক্তিতে জটিলতা",
            "problem_hi": "स्नायु दुर्बलता, त्वचा विकार अथवा अनुबंध में अड़चन",
            "upaya_en": "Throw a round copper coin with a central hole into running water on Wednesdays.",
            "upaya_bn": "বুধবার ছিদ্রযুক্ত তামার মুদ্রা প্রবাহিত জলে বিসর্জন দিন।",
            "upaya_hi": "बुधवार को छेद वाला तांबे का सिक्का बहते पानी में प्रवाहित करें।",
            "mantra": "Om Bram Breem Broum Sah Budhaya Namah",
            "charity_en": "Feed green spinach or moong dal to cows on Wednesdays.",
            "charity_bn": "বুধবার গরুকে সবুজ ঘাস বা পালং শাক খাওয়ান।",
            "charity_hi": "बुधवार को गाय को हरा चारा या पालक खिलाएं।",
        },
        "Jupiter": {
            "problem_en": "Liver sluggishness, weight gain, educational delays, or advisor friction",
            "problem_bn": "লিভারের সমস্যা, স্থূলতা, উচ্চশিক্ষায় বাধা বা আর্থিক অনিশ্চয়তা",
            "problem_hi": "लिवर विकार, उच्च शिक्षा में बाधा अथवा आर्थिक अस्थिरता",
            "upaya_en": "Apply pure saffron (kesar) or yellow sandalwood tilak on forehead and navel.",
            "upaya_bn": "প্রতিদিন কপালে ও নাভিতে খাঁটি কেশর বা চন্দনের তিলক লাগান।",
            "upaya_hi": "प्रतिदिन माथे व नाभि पर शुद्ध केसर या चंदन का तिलक लगाएं।",
            "mantra": "Om Gram Greem Groum Sah Gurave Namah",
            "charity_en": "Donate yellow chana dal, turmeric, or yellow sweets on Thursdays.",
            "charity_bn": "বৃহস্পতিবার ছোলার ডাল, হলুদ বা হলুদ ফল দান করুন।",
            "charity_hi": "गुरुवार को चना दाल, हल्दी अथवा पीले फल दान करें।",
        },
        "Venus": {
            "problem_en": "Hormonal imbalance, relationship friction, or luxury expenses",
            "problem_bn": "দাম্পত্যে ভুল বোঝাবুঝি, ত্বক বা হরমোনের সমস্যা ও অর্থ অপচয়",
            "problem_hi": "वैवाहिक संबंधों में खिंचाव, त्वचा समस्या अथवा फिजूलखर्ची",
            "upaya_en": "Serve green fodder to a black cow or donate white sweets to young girls on Fridays.",
            "upaya_bn": "শুক্রবার সাদা মিষ্টি বা ক্ষীর দান করুন এবং গরুর সেবা করুন।",
            "upaya_hi": "शुक्रवार को कन्याओं को सफेद मिठाई खिलाएं और गौ सेवा करें।",
            "mantra": "Om Dram Dreem Droum Sah Shukraya Namah",
            "charity_en": "Donate curd, mishri, or white silk on Fridays.",
            "charity_bn": "শুক্রবার দই, মিছরি বা সাদা বস্ত্র দান করুন।",
            "charity_hi": "शुक्रवार को दही, मिश्री या श्वेत वस्त्र दान करें।",
        },
        "Moon": {
            "problem_en": "Anxiety, restless sleep, overthinking, or fluid imbalances",
            "problem_bn": "অতিরিক্ত মানসিক উদ্বেগ, অনিদ্রা ও মনের অস্থিরতা",
            "problem_hi": "मानसिक अशांति, अत्यधिक चिंता एवं अनिद्रा",
            "upaya_en": "Keep water or milk near bedside at night and pour at the roots of a plant at sunrise.",
            "upaya_bn": "রাতে মাথার কাছে এক পাত্র জল রেখে ভোরে গাছের গোড়ায় ঢালুন।",
            "upaya_hi": "रात को सिरहाने जल रखें और प्रातः पौधे की जड़ में अर्पित करें।",
            "mantra": "Om Shram Shreem Shroum Sah Chandraya Namah",
            "charity_en": "Donate white rice, milk, or silver coins on Mondays.",
            "charity_bn": "সোমবার সাদা চাল, দুধ বা রূপো দান করুন।",
            "charity_hi": "सोमवार को चावल, दूध अथवा चांदी का दान करें।",
        },
    }

    remedy_items = []
    mantra_script_key = "mantra_bn" if language == "bn" else ("mantra_dev" if language == "hi" else "mantra_en")

    def _priority_key(p: KPPlanetDetail) -> tuple[int, int]:
        if p.name == running_md:
            return (0, p.bhav_house)
        if p.name == running_ad:
            return (1, p.bhav_house)
        if p.bhav_house in (6, 8, 12):
            return (2, p.bhav_house)
        return (3, p.bhav_house)

    afflicted_planets = sorted(
        [
            p
            for p in planets
            if p.name in (running_md, running_ad)
            or p.bhav_house in (6, 8, 12)
            or p.name in ("Saturn", "Rahu", "Ketu", "Mars")
        ],
        key=_priority_key,
    )

    for p in afflicted_planets:
        info = remedies_db.get(p.name)
        if info:
            prob = info.get(f"problem_{language}", info["problem_en"])
            upaya = info.get(f"upaya_{language}", info["upaya_en"])
            charity = info.get(f"charity_{language}", info["charity_en"])
            mantra_meta = PLANET_REMEDY_DATA.get(p.name)
            mantra_val = mantra_meta[mantra_script_key] if mantra_meta else info["mantra"]
            remedy_items.append(
                KPRemedyItem(
                    planet=p.name,
                    house_involved=p.bhav_house,
                    problem=prob,
                    lal_kitab_upaya=upaya,
                    vedic_mantra=mantra_val,
                    charity_recommendation=charity,
                )
            )

    return remedy_items


def _sunrise_weekday_index(jd_ut: float, lat: float, lon: float, tz_offset: float) -> int:
    """Returns Vedic day weekday index matching WEEKDAY_LORDS (0=Monday .. 6=Sunday),
    accounting for the Sunrise-to-Sunrise rule in the chart's local timezone.
    """
    local_jd = jd_ut + tz_offset / 24.0
    z = int(local_jd + 0.5)
    a = (
        z
        if z < 2299161
        else z + 1 + int((z - 1867216.25) / 36524.25) - int(int((z - 1867216.25) / 36524.25) / 4)
    )
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day_val = b - d - int(30.6001 * e)
    month_val = e - 1 if e < 14 else e - 13
    year_val = c - 4716 if month_val > 2 else c - 4715
    weekday_idx = datetime(year_val, month_val, day_val).weekday()  # 0=Mon .. 6=Sun
    local_hour = ((local_jd + 0.5) % 1.0) * 24.0

    used_sunrise = False
    if HAS_SWISSEPH and swe is not None:
        try:
            jd_local_midnight = swe.julday(year_val, month_val, day_val, 0.0) - tz_offset / 24.0
            res_flag, rise_tret = swe.rise_trans(
                jd_local_midnight, swe.SUN, swe.CALC_RISE, (lon, lat, 0.0)
            )
            if res_flag == 0 and rise_tret:
                used_sunrise = True
                if jd_ut < rise_tret[0]:
                    weekday_idx = (weekday_idx - 1) % 7
        except Exception:
            pass
    if not used_sunrise and local_hour < 6.0:
        weekday_idx = (weekday_idx - 1) % 7
    return weekday_idx


def _transit_retrograde_info(jd: float) -> tuple[set[str], dict[str, str]]:
    """Computes retrograde planets (excluding Nodes per KP P56) and each planet's Star Lord."""
    retro_set: set[str] = set()
    star_map: dict[str, str] = {}
    if not (HAS_SWISSEPH and swe is not None):
        return retro_set, star_map

    calc_flags = swe.FLG_SIDEREAL | swe.FLG_SPEED
    rahu_lon: float | None = None
    for pname, _, _, pid in PLANET_IDS:
        pres, _ = swe.calc_ut(jd, pid, calc_flags)
        plon = pres[0] % 360.0
        _, pstar_l, _, _, _, _ = _get_star_sub_and_sub_sub_lord(plon)
        star_map[pname] = pstar_l
        if pname == "Rahu":
            rahu_lon = plon
        elif len(pres) > 3 and pres[3] < 0:
            retro_set.add(pname)
    if rahu_lon is not None:
        klon = (rahu_lon + 180.0) % 360.0
        _, kstar_l, _, _, _, _ = _get_star_sub_and_sub_sub_lord(klon)
        star_map["Ketu"] = kstar_l
    return retro_set, star_map


def _apply_kp_sidereal_mode(ayanamsa_code: str) -> str:
    """Apply requested ayanamsa mode cleanly and return its display name."""
    ay_str = str(ayanamsa_code or "krishnamurti").lower()
    if ay_str in ("lahiri",):
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        return "Lahiri (Chitra Paksha)"
    if ay_str in ("bv_raman", "raman"):
        swe.set_sid_mode(swe.SIDM_RAMAN)
        return "B.V. Raman"
    if ay_str in ("kp_new", "kp_vp291"):
        swe.set_sid_mode(getattr(swe, "SIDM_KRISHNAMURTI_VP291", swe.SIDM_KRISHNAMURTI))
        return "KP New Ayanamsa (VP291)"
    if ay_str in ("yukteshwar",):
        swe.set_sid_mode(getattr(swe, "SIDM_YUKTESHWAR", swe.SIDM_KRISHNAMURTI))
        return "Sri Yukteshwar"
    if ay_str in ("suryasiddhanta",):
        swe.set_sid_mode(getattr(swe, "SIDM_SURYASIDDHANTA", swe.SIDM_KRISHNAMURTI))
        return "Surya Siddhanta"
    if ay_str in ("true_pushya",):
        swe.set_sid_mode(getattr(swe, "SIDM_TRUE_PUSHYA", swe.SIDM_KRISHNAMURTI))
        return "True Pushya"
    swe.set_sid_mode(swe.SIDM_KRISHNAMURTI)
    return "Krishnamurti (KP Original)"


def _calculate_ruling_planets_at_jd(
    jd: float,
    lat: float,
    lon: float,
    tz_offset: float = 5.5,
    is_dob: bool = True,
    planets_table: list[KPPlanetDetail] | None = None,
    vedic_weekday_idx: int | None = None,
    ayanamsa_code: str = "krishnamurti",
) -> KPRulingPlanets:
    """Calculates KP Ruling Planets (Lagna Star/Sign/Sub + Moon Star/Sign/Sub + Day Lord).
    Applies KP Book Page 56 Rules: honors selected ayanamsa, follows 5-tier RP hierarchy,
    includes Day Lord, and never treats Rahu/Ketu themselves as retrograde discards.
    """
    if HAS_SWISSEPH and swe is not None:
        _apply_kp_sidereal_mode(ayanamsa_code)
        cusps, ascmc = sidereal_houses(jd, lat, lon, b"P")
        asc_lon = ascmc[0] % 360.0

        m_res, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL | swe.FLG_SPEED)
        moon_lon = m_res[0] % 360.0
    else:
        # Fallback pure-python coordinates
        T = (jd - 2451545.0) / 36525.0
        ayan = 23.82 + 1.397 * T
        moon_lon = ((218.316 + 481267.88 * T) - ayan) % 360.0
        gmst = (280.46 + 360.9856 * (jd - 2451545.0)) % 360.0
        asc_lon = ((gmst + lon) - ayan) % 360.0

    # Lagna
    asc_sign_idx = int(asc_lon / 30.0) % 12
    asc_rashi_lord = RASHIS_DATA[asc_sign_idx]["lord"]
    _, asc_star_lord, asc_sub_lord, _, _, _ = _get_star_sub_and_sub_sub_lord(asc_lon)

    # Moon
    moon_sign_idx = int(moon_lon / 30.0) % 12
    moon_rashi_lord = RASHIS_DATA[moon_sign_idx]["lord"]
    _, moon_star_lord, moon_sub_lord, _, _, _ = _get_star_sub_and_sub_sub_lord(moon_lon)

    # Vedic Day Lord (Sunrise-to-Sunrise in the local timezone)
    weekday_idx = (
        vedic_weekday_idx
        if vedic_weekday_idx is not None
        else _sunrise_weekday_index(jd, lat, lon, tz_offset)
    )
    day_lord_str = WEEKDAY_LORDS[weekday_idx][1]

    # Convert JD to local date/time string using chart's actual timezone offset
    local_jd = jd + tz_offset / 24.0
    z = int(local_jd + 0.5)
    sec_total = int(round(((local_jd + 0.5) - z) * 86400))
    if sec_total >= 86400:
        sec_total -= 86400
        z += 1
    if z < 2299161:
        a = z
    else:
        alpha = int((z - 1867216.25) / 36524.25)
        a = z + 1 + alpha - int(alpha / 4)
    b = a + 1524
    c = int((b - 122.1) / 365.25)
    d = int(365.25 * c)
    e = int((b - d) / 30.6001)
    day_val = b - d - int(30.6001 * e)
    month_val = e - 1 if e < 14 else e - 13
    year_val = c - 4716 if month_val > 2 else c - 4715

    hour_val = sec_total // 3600
    min_val = (sec_total % 3600) // 60
    sec_val = sec_total % 60

    date_str = f"{day_val:02d}/{month_val:02d}/{year_val}"
    time_str = f"{hour_val:02d}h:{min_val:02d}m:{sec_val:02d}s"

    # Retrograde star filtering against the moment's own planetary state
    is_lagna_star_retro = False
    is_moon_star_retro = False
    discarded: list[str] = []
    fruitful: list[str] = []

    if is_dob and planets_table:
        retro_planets = {p.name for p in planets_table if p.is_retrograde and p.name not in ("Rahu", "Ketu")}
        planet_star_map = {p.name: p.star_lord for p in planets_table}
    else:
        retro_planets, planet_star_map = _transit_retrograde_info(jd)

    if planet_star_map:
        is_lagna_star_retro = asc_star_lord in retro_planets
        is_moon_star_retro = moon_star_lord in retro_planets

        day_lord_base = day_lord_str.split(" ")[0]
        # Page 56 RP Hierarchy: Lagna Star > Lagna Lord > Moon Star > Moon Rashi > Sub Lords > Day Lord
        rp_candidates = [
            asc_star_lord,
            asc_rashi_lord,
            moon_star_lord,
            moon_rashi_lord,
            asc_sub_lord,
            moon_sub_lord,
            day_lord_base,
        ]
        for rp in rp_candidates:
            star_of_rp = planet_star_map.get(rp, "")
            if star_of_rp in retro_planets:
                if rp not in discarded:
                    discarded.append(rp)
            else:
                if rp not in fruitful:
                    fruitful.append(rp)

    return KPRulingPlanets(
        lagna_rashi_lord=f"{asc_rashi_lord} ({asc_rashi_lord[:2]})",
        lagna_nakshatra_lord=f"{asc_star_lord} ({asc_star_lord[:2]})",
        lagna_sub_lord=asc_sub_lord,
        moon_rashi_lord=f"{moon_rashi_lord} ({moon_rashi_lord[:2]})",
        moon_nakshatra_lord=f"{moon_star_lord} ({moon_star_lord[:2]})",
        moon_sub_lord=moon_sub_lord,
        day_lord=day_lord_str,
        date_formatted=date_str,
        time_formatted=time_str,
        is_lagna_star_retrograde=is_lagna_star_retro,
        is_moon_star_retrograde=is_moon_star_retro,
        discarded_planets=discarded,
        fruitful_planets=fruitful,
    )


def _add_calendar_years(dt: datetime, years: int) -> datetime:
    try:
        return dt.replace(year=dt.year + years)
    except ValueError:
        return dt.replace(year=dt.year + years, day=28)


def _generate_vimshottari_hierarchy(
    birth_dt: datetime,
    moon_lon: float,
    current_dt: datetime,
) -> tuple[str, list[KPDashaPeriod]]:
    """Generates authentic 3-tier Vimshottari Dasha periods (Mahadasha, Antardasha, Pratyantardasha)
    using pre-natal inception so the balance Mahadasha starts mid-period at the true running
    Antardasha and Pratyantardasha without proportional compression.
    """
    nak_span = 360.0 / 27.0
    nak_idx = int(moon_lon / nak_span) % 27
    offset_in_nak = moon_lon % nak_span

    nak_lord = NAKSHATRAS_DATA[nak_idx]["lord"]
    elapsed_fraction = offset_in_nak / nak_span
    rem_fraction = 1.0 - elapsed_fraction
    nak_lord_total_years = DASHA_YEARS[nak_lord]

    # Exact normalized balance string at birth (carry 30 D -> +1 M, 12 M -> +1 Y)
    rem_years = rem_fraction * nak_lord_total_years
    b_y = int(rem_years)
    rem_m_float = (rem_years - b_y) * 12.0
    b_m = int(rem_m_float)
    b_d = int(round((rem_m_float - b_m) * 30.0))
    if b_d >= 30:
        b_d -= 30
        b_m += 1
    if b_m >= 12:
        b_m -= 12
        b_y += 1
    balance_str = f"{b_y} Y {b_m} M {b_d} D"

    elapsed_days = (elapsed_fraction * nak_lord_total_years) * 365.25
    md_start = birth_dt - timedelta(days=elapsed_days)

    start_idx = DASHA_LORDS_ORDER.index(nak_lord)
    dashas_result: list[KPDashaPeriod] = []

    for i in range(9):
        current_md_lord = DASHA_LORDS_ORDER[(start_idx + i) % 9]
        md_years = DASHA_YEARS[current_md_lord]
        md_end = md_start + timedelta(days=md_years * 365.25)

        is_first_md = i == 0
        display_md_start = birth_dt if is_first_md else md_start
        is_md_current = display_md_start <= current_dt <= md_end
        md_duration_str = balance_str if is_first_md else f"{md_years} Years"

        # Generate 9 Antardashas with full uncompressed classical spans
        antardashas: list[KPDashaPeriod] = []
        ad_start_idx = DASHA_LORDS_ORDER.index(current_md_lord)
        ad_start = md_start

        for j in range(9):
            ad_lord = DASHA_LORDS_ORDER[(ad_start_idx + j) % 9]
            ad_years = DASHA_YEARS[ad_lord]
            ad_days = (md_years * ad_years * 365.25) / TOTAL_DASHA_YEARS
            ad_end = ad_start + timedelta(days=ad_days)

            if is_first_md and ad_end <= birth_dt:
                ad_start = ad_end
                continue

            display_ad_start = birth_dt if (is_first_md and ad_start < birth_dt) else ad_start
            is_ad_current = display_ad_start <= current_dt <= ad_end

            ad_tot_months = (md_years * ad_years * 12.0) / TOTAL_DASHA_YEARS
            ad_dur_y = int(ad_tot_months // 12)
            ad_dur_m = int(ad_tot_months % 12)
            ad_dur_d = int(round((ad_tot_months - int(ad_tot_months)) * 30.0))
            if ad_dur_y > 0:
                ad_duration_str = f"{ad_dur_y} Y {ad_dur_m} M {ad_dur_d} D"
            else:
                ad_duration_str = f"{ad_dur_m} M {ad_dur_d} D"

            # Generate 9 Pratyantardashas with full uncompressed spans
            pratyantardashas: list[KPDashaPeriod] = []
            pad_start_idx = DASHA_LORDS_ORDER.index(ad_lord)
            pad_start = ad_start

            for k in range(9):
                pad_lord = DASHA_LORDS_ORDER[(pad_start_idx + k) % 9]
                pad_years = DASHA_YEARS[pad_lord]
                pad_days = (ad_days * pad_years) / TOTAL_DASHA_YEARS
                pad_end = pad_start + timedelta(days=pad_days)

                if is_first_md and pad_end <= birth_dt:
                    pad_start = pad_end
                    continue

                display_pad_start = (
                    birth_dt if (is_first_md and pad_start < birth_dt) else pad_start
                )
                is_pad_current = display_pad_start <= current_dt <= pad_end

                pad_m = int(pad_days // 30.4375)
                pad_d = int(round(pad_days % 30.4375))
                if pad_m > 0:
                    pad_duration_str = f"{pad_m} M {pad_d} D"
                else:
                    pad_duration_str = f"{int(pad_days)} D"

                pratyantardashas.append(
                    KPDashaPeriod(
                        lord=pad_lord,
                        level=3,
                        start_date=display_pad_start.strftime("%d-%m-%Y"),
                        end_date=pad_end.strftime("%d-%m-%Y"),
                        duration=pad_duration_str,
                        is_current=is_pad_current,
                        sub_periods=[],
                    )
                )
                pad_start = pad_end

            antardashas.append(
                KPDashaPeriod(
                    lord=ad_lord,
                    level=2,
                    start_date=display_ad_start.strftime("%d-%m-%Y"),
                    end_date=ad_end.strftime("%d-%m-%Y"),
                    duration=ad_duration_str,
                    is_current=is_ad_current,
                    insight=DASHA_INSIGHTS.get(ad_lord),
                    sub_periods=pratyantardashas,
                )
            )
            ad_start = ad_end

        dashas_result.append(
            KPDashaPeriod(
                lord=current_md_lord,
                level=1,
                start_date=display_md_start.strftime("%d-%m-%Y"),
                end_date=md_end.strftime("%d-%m-%Y"),
                duration=md_duration_str,
                is_current=is_md_current,
                insight=DASHA_INSIGHTS.get(current_md_lord),
                sub_periods=antardashas,
            )
        )
        md_start = md_end

    return balance_str, dashas_result


def calculate_kp(
    payload: KPCalculateRequest,
    *,
    include_kp_extensions: bool = True,
) -> KPCalculateResponse:
    """Calculates 100% accurate KP Astrology parameters, Placidus Cusps,
    Ruling Planets for DOB and Casting Time, Panchang, and Vimshottari Dasha.
    """
    # 1. Parse DOB & Local Time
    raw_hour = getattr(payload, "hour", None)
    hour = raw_hour if raw_hour is not None else 12
    minute = getattr(payload, "minute", None) or 0
    second = getattr(payload, "second", None) or 0
    period = getattr(payload, "period", "PM") or "PM"

    hour_24 = hour
    if period == "PM" and hour_24 < 12:
        hour_24 += 12
    elif period == "AM" and hour_24 == 12:
        hour_24 = 0

    local_decimal_hour = hour_24 + minute / 60.0 + second / 3600.0

    # The offset comes from the IANA zone for the birth place, resolved at the birth
    # instant, so daylight saving and historical changes are handled. A caller that
    # supplies only a bare offset still works, but gets neither.
    resolved_tz = resolve_timezone(
        year=payload.year,
        month=payload.month,
        day=payload.day,
        hour=hour_24,
        minute=minute,
        second=second,
        latitude=payload.latitude,
        longitude=payload.longitude,
        zone_name=getattr(payload, "timezone_name", None),
        fallback_offset_hours=payload.timezone,
    )
    tz_offset = resolved_tz.offset_hours
    utc_decimal_hour = local_decimal_hour - tz_offset

    day = payload.day
    month = payload.month
    year = payload.year

    base_dt = datetime(year, month, day, 0, 0, 0, tzinfo=UTC)
    moment = base_dt + timedelta(hours=utc_decimal_hour)
    birth_dt = datetime(year, month, day, hour_24, minute, second)
    utc_hours = (
        moment.hour
        + moment.minute / 60.0
        + moment.second / 3600.0
        + moment.microsecond / 3_600_000_000.0
    )

    lat = payload.latitude if payload.latitude is not None else 22.5726
    lon = payload.longitude if payload.longitude is not None else 88.3639

    # 2. Ephemeris & Julian Day (always restore Lahiri on exit so caller thread stays clean)
    try:
        return _calculate_kp_inner(
            payload=payload,
            hour=hour,
            hour_24=hour_24,
            minute=minute,
            second=second,
            tz_offset=tz_offset,
            day=day,
            month=month,
            year=year,
            moment=moment,
            birth_dt=birth_dt,
            utc_hours=utc_hours,
            lat=lat,
            lon=lon,
            include_kp_extensions=include_kp_extensions,
        )
    finally:
        if HAS_SWISSEPH and swe is not None:
            swe.set_sid_mode(swe.SIDM_LAHIRI)


def _calculate_kp_inner(
    *,
    payload: KPCalculateRequest,
    hour: int,
    hour_24: int,
    minute: int,
    second: int,
    tz_offset: float,
    day: int,
    month: int,
    year: int,
    moment: datetime,
    birth_dt: datetime,
    utc_hours: float,
    lat: float,
    lon: float,
    include_kp_extensions: bool = True,
) -> KPCalculateResponse:
    ayanamsa_code = getattr(payload, "ayanamsa", "krishnamurti") or "krishnamurti"
    if HAS_SWISSEPH and swe is not None:
        jd_dob = swe.julday(moment.year, moment.month, moment.day, utc_hours)
        ayanamsa_name = _apply_kp_sidereal_mode(ayanamsa_code)
        ayanamsa_deg = swe.get_ayanamsa_ut(jd_dob)

        # 12 Placidus Cusps (Standard or Horary 1 to 249)
        horary_details = None
        if payload.horary_number and 1 <= payload.horary_number <= 249:
            asc_lon, cusps_list, horary_details = _calculate_horary_cusps(
                payload.horary_number, lat, jd_dob, ayanamsa_deg
            )
        else:
            raw_cusps, ascmc = sidereal_houses(jd_dob, lat, lon, b"P")
            asc_lon = ascmc[0] % 360.0
            cusps_list = [c % 360.0 for c in raw_cusps]

        # Moon & Sun Coordinates
        calc_flags = swe.FLG_SIDEREAL | swe.FLG_SPEED
        moon_res, _ = swe.calc_ut(jd_dob, swe.MOON, calc_flags)
        moon_lon = moon_res[0] % 360.0

        sun_res, _ = swe.calc_ut(jd_dob, swe.SUN, calc_flags)
        sun_lon = sun_res[0] % 360.0

        # Sunrise & Sunset
        jd_start = swe.julday(year, month, day, 0.0 - tz_offset)
        try:
            _, rise_tret = swe.rise_trans(jd_start, swe.SUN, swe.CALC_RISE, (lon, lat, 0.0))
            _, set_tret = swe.rise_trans(jd_start, swe.SUN, swe.CALC_SET, (lon, lat, 0.0))

            def jd_to_hms(jd_val: float) -> str:
                local_jd = jd_val + tz_offset / 24.0
                day_frac = (local_jd + 0.5) % 1.0
                sec = int(day_frac * 86400)
                return f"{sec // 3600:02d}:{(sec % 3600) // 60:02d}:{sec % 60:02d}"

            sunrise_str = jd_to_hms(rise_tret[0])
            sunset_str = jd_to_hms(set_tret[0])
        except Exception:
            sunrise_str = "05:30:00"
            sunset_str = "18:15:00"

        # Casting Time JD (Current Time)
        now_utc = datetime.now(UTC)
        jd_casting = swe.julday(
            now_utc.year,
            now_utc.month,
            now_utc.day,
            now_utc.hour + now_utc.minute / 60.0 + now_utc.second / 3600.0,
        )
    else:
        # Fallback pure-python calculations
        A = int(moment.year / 100)
        B = 2 - A + int(A / 4)
        jd_dob = (
            int(365.25 * (moment.year + 4716))
            + int(30.6001 * (moment.month + 1))
            + moment.day
            + B
            - 1524.5
            + utc_hours / 24.0
        )
        T = (jd_dob - 2451545.0) / 36525.0
        ayanamsa_deg = 23.823 + 1.397 * T

        moon_lon = ((218.316 + 481267.88 * T) - ayanamsa_deg) % 360.0
        sun_lon = ((280.466 + 36000.77 * T) - ayanamsa_deg) % 360.0

        gmst = (280.4606 + 360.9856 * (jd_dob - 2451545.0)) % 360.0
        asc_lon = ((gmst + lon) - ayanamsa_deg) % 360.0

        horary_details = None
        if payload.horary_number and 1 <= payload.horary_number <= 249:
            asc_lon, cusps_list, horary_details = _calculate_horary_cusps(
                payload.horary_number, lat, jd_dob, ayanamsa_deg
            )
        else:
            cusps_list = [(asc_lon + i * 30.0) % 360.0 for i in range(12)]

        sunrise_str = "05:30:00"
        sunset_str = "18:15:00"

        now_utc = datetime.now(UTC)
        jd_casting = jd_dob + 0.5

    # 3. Panchang (Tithi, Yoga, Karana, Vedic Day)
    diff_tithi = (moon_lon - sun_lon) % 360.0
    tithi_name = TITHIS_LIST[int(diff_tithi / 12.0) % 30]

    yoga_diff = (moon_lon + sun_lon) % 360.0
    yoga_name = YOGAS_LIST[int(yoga_diff / (360.0 / 27.0)) % 27]

    k_idx = int(diff_tithi / 6.0)
    if k_idx == 0:
        karana_name = "Kintughna"
    elif k_idx >= 57:
        fixed_k = ["Shakuni", "Chatushpada", "Naga"]
        karana_name = fixed_k[min(k_idx - 57, 2)]
    else:
        karana_name = KARANAS_REPEATING[(k_idx - 1) % 7]

    # Vedic Sunrise-to-Sunrise weekday calculation
    day_idx = birth_dt.weekday()  # 0 is Monday .. 6 is Sunday
    day_name = WEEKDAY_LORDS[day_idx][0]
    vedic_day_idx = _sunrise_weekday_index(jd_dob, lat, lon, tz_offset)
    vedic_day_name = WEEKDAY_LORDS[vedic_day_idx][0]

    # Ascendant Details
    asc_sign_idx = int(asc_lon / 30.0) % 12
    asc_sign_info = RASHIS_DATA[asc_sign_idx]
    asc_deg_in_sign = asc_lon % 30.0

    # Moon Details
    moon_sign_idx = int(moon_lon / 30.0) % 12
    moon_sign_info = RASHIS_DATA[moon_sign_idx]
    moon_deg_in_sign = moon_lon % 30.0
    moon_nak_name, moon_star_lord, _, _, _, _ = _get_star_sub_and_sub_sub_lord(moon_lon)

    # 4. 12 Cusps Table
    cusps_table: list[KPCuspDetail] = []
    for idx, c_deg in enumerate(cusps_list):
        c_num = idx + 1
        s_idx = int(c_deg / 30.0) % 12
        s_info = RASHIS_DATA[s_idx]
        deg_in_s = c_deg % 30.0
        _, star_l, sub_l, sub_sub_l, _, _ = _get_star_sub_and_sub_sub_lord(c_deg)

        if idx == 0 and horary_details is not None:
            sign_name = horary_details.sign
            sign_lord = horary_details.sign_lord
            star_l = horary_details.star_lord
            sub_l = horary_details.sub_lord
            sub_sub_l = horary_details.sub_sub_lord
            s_idx = next((i for i, r in enumerate(RASHIS_DATA) if r["name_en"] == sign_name), s_idx)
        else:
            sign_name = s_info["name_en"]
            sign_lord = s_info["lord"]

        cusps_table.append(
            KPCuspDetail(
                cusp=c_num,
                longitude=round(c_deg, 4),
                degree_formatted=_format_dms(deg_in_s),
                sign=sign_name,
                sign_index=s_idx,
                sign_lord=sign_lord,
                star_lord=star_l,
                sub_lord=sub_l,
                sub_sub_lord=sub_sub_l,
            )
        )

    # 5. Planetary Positions & Nirayana Bhava Chalit House Placement
    planets_table: list[KPPlanetDetail] = []

    if HAS_SWISSEPH and swe is not None:
        calc_flags = swe.FLG_SIDEREAL | swe.FLG_SPEED
        for pname, psym, pcode, pid in PLANET_IDS:
            pres, _ = swe.calc_ut(jd_dob, pid, calc_flags)
            plon = pres[0] % 360.0
            psign_idx = int(plon / 30.0) % 12
            pdeg_in_s = plon % 30.0
            pnak_name, pstar_l, psub_l, psub_sub_l, _, ppada = _get_star_sub_and_sub_sub_lord(plon)
            is_retro = pres[3] < 0 if len(pres) > 3 else False

            rashi_house_num = ((psign_idx - asc_sign_idx) % 12) + 1
            bhav_house_num = _calculate_bhav_house(plon, cusps_list)

            planets_table.append(
                KPPlanetDetail(
                    name=pname,
                    symbol=psym,
                    code=pcode,
                    longitude=round(plon, 4),
                    degree_in_sign=round(pdeg_in_s, 4),
                    degree_formatted=_format_dms(pdeg_in_s),
                    sign=RASHIS_DATA[psign_idx]["name_en"],
                    sign_index=psign_idx,
                    nakshatra=pnak_name,
                    pada=ppada,
                    sign_lord=RASHIS_DATA[psign_idx]["lord"],
                    star_lord=pstar_l,
                    sub_lord=psub_l,
                    sub_sub_lord=psub_sub_l,
                    rashi_house=rashi_house_num,
                    bhav_house=bhav_house_num,
                    is_retrograde=is_retro,
                    is_untenanted=False,
                )
            )

        # Ketu is opposite to Rahu
        rahu_obj = next((p for p in planets_table if p.name == "Rahu"), None)
        if rahu_obj:
            klon = (rahu_obj.longitude + 180.0) % 360.0
            ksign_idx = int(klon / 30.0) % 12
            kdeg_in_s = klon % 30.0
            knak_name, kstar_l, ksub_l, ksub_sub_l, _, kpada = _get_star_sub_and_sub_sub_lord(klon)
            krashi_house = ((ksign_idx - asc_sign_idx) % 12) + 1
            kbhav_house = _calculate_bhav_house(klon, cusps_list)

            planets_table.append(
                KPPlanetDetail(
                    name="Ketu",
                    symbol="☋",
                    code="Ke",
                    longitude=round(klon, 4),
                    degree_in_sign=round(kdeg_in_s, 4),
                    degree_formatted=_format_dms(kdeg_in_s),
                    sign=RASHIS_DATA[ksign_idx]["name_en"],
                    sign_index=ksign_idx,
                    nakshatra=knak_name,
                    pada=kpada,
                    sign_lord=RASHIS_DATA[ksign_idx]["lord"],
                    star_lord=kstar_l,
                    sub_lord=ksub_l,
                    sub_sub_lord=ksub_sub_l,
                    rashi_house=krashi_house,
                    bhav_house=kbhav_house,
                    is_retrograde=True,
                    is_untenanted=False,
                )
            )
    else:
        # Fallback planets (Sun & Moon)
        planets_table = [
            KPPlanetDetail(
                name="Sun",
                symbol="☉",
                code="Su",
                longitude=round(sun_lon, 4),
                degree_in_sign=round(sun_lon % 30.0, 4),
                degree_formatted=_format_dms(sun_lon % 30.0),
                sign=RASHIS_DATA[int(sun_lon / 30.0) % 12]["name_en"],
                sign_index=int(sun_lon / 30.0) % 12,
                nakshatra="Mrigashira",
                pada=1,
                sign_lord="Mercury",
                star_lord="Mars",
                sub_lord="Saturn",
                sub_sub_lord="Venus",
                rashi_house=6,
                bhav_house=6,
                is_retrograde=False,
                is_untenanted=False,
            ),
            KPPlanetDetail(
                name="Moon",
                symbol="☽",
                code="Mo",
                longitude=round(moon_lon, 4),
                degree_in_sign=round(moon_lon % 30.0, 4),
                degree_formatted=_format_dms(moon_lon % 30.0),
                sign=RASHIS_DATA[int(moon_lon / 30.0) % 12]["name_en"],
                sign_index=int(moon_lon / 30.0) % 12,
                nakshatra=moon_nak_name,
                pada=1,
                sign_lord="Mars",
                star_lord=moon_star_lord,
                sub_lord="Ketu",
                sub_sub_lord="Jupiter",
                rashi_house=11,
                bhav_house=11,
                is_retrograde=False,
                is_untenanted=False,
            ),
        ]

    # 5b. Untenanted Planets Calculation (Rahul Kaushik Ch. 1, Page 11)
    untenanted_planets = _calculate_untenanted_planets(planets_table)

    # 6. Ruling Planets (DOB and Casting Time) honoring selected ayanamsa, local/query TZ & KP Nodes rule
    query_tz = getattr(payload, "query_timezone", None)
    cast_tz = float(query_tz) if query_tz is not None else tz_offset
    rp_dob = _calculate_ruling_planets_at_jd(
        jd_dob,
        lat,
        lon,
        tz_offset=tz_offset,
        is_dob=True,
        planets_table=planets_table,
        vedic_weekday_idx=vedic_day_idx,
        ayanamsa_code=ayanamsa_code,
    )
    rp_casting = _calculate_ruling_planets_at_jd(
        jd_casting,
        lat,
        lon,
        tz_offset=cast_tz,
        is_dob=False,
        planets_table=None,
        ayanamsa_code=ayanamsa_code,
    )

    # 7. Vimshottari Dasha Hierarchy (local chart time compared with current local chart time)
    now_local_dt = (datetime.now(UTC) + timedelta(hours=tz_offset)).replace(tzinfo=None)
    balance_dasha_str, dashas_list = _generate_vimshottari_hierarchy(
        birth_dt=birth_dt,
        moon_lon=moon_lon,
        current_dt=now_local_dt,
    )

    # 8. Advanced KP Modules (Significators, Life Events, Aspects, Badhaka/Maraka, Remedies)
    planet_sigs, house_sigs = _calculate_significators(planets_table, cusps_table)
    badhaka_maraka = _calculate_badhaka_maraka(
        asc_sign_idx, cusps_table, planets_table, language=payload.language
    )
    life_events = _calculate_kp_life_events(
        cusps=cusps_table,
        planet_sigs=planet_sigs,
        planets=planets_table,
        badhaka_house=badhaka_maraka.badhaka_house,
        language=payload.language,
        is_horary=horary_details is not None,
    )
    sav_houses_kp: list[int] | None = None
    bnn_wins_kp: list[dict[str, Any]] | None = None
    try:
        from types import SimpleNamespace as _KPNS
        from app.services.astrology.gochar import ashtakavarga as _calc_av, bnn_5year_event_timeline as _calc_bnn_5y

        natal_signs_kp = {"Asc": asc_sign_idx + 1}
        for pl in planets_table:
            if pl.name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
                natal_signs_kp[pl.name] = pl.sign_index + 1
        if len(natal_signs_kp) >= 8:
            sav_houses_kp = _calc_av(natal_signs_kp).get("sarvashtakavarga")
        if horary_details is None and HAS_SWISSEPH and swe is not None:
            d1_ns = [_KPNS(name="Asc", sign_num=asc_sign_idx + 1)] + [
                _KPNS(name=pl.name, sign_num=pl.sign_index + 1) for pl in planets_table
            ]
            # Convert KPDashaPeriod sub-periods into gochar.dasha_at shape
            dasha_dicts = [
                {
                    "lord": md.lord,
                    "antardashas": [{"lord": ad.lord, "end_date": ad.end_date} for ad in md.sub_periods],
                }
                for md in dashas_list
            ]
            bnn_res = _calc_bnn_5y(
                datetime.now(UTC),
                natal_asc_sign=asc_sign_idx + 1,
                d1_planets=d1_ns,
                dashas_grid=dasha_dicts,
                gender=payload.gender,
                language=payload.language,
                years=5,
                ayanamsa=getattr(payload, "ayanamsa", "lahiri") or "lahiri",
            )
            bnn_wins_kp = bnn_res.get("event_windows")
    except Exception:
        pass

    unified_event_timing = evaluate_unified_event_timing(
        cusps=cusps_table,
        planet_sigs=planet_sigs,
        planets=planets_table,
        dashas_list=dashas_list,
        sav_houses=sav_houses_kp,
        bnn_windows=bnn_wins_kp,
        reference_dt=now_local_dt,
        language=payload.language,
        is_horary=horary_details is not None,
    )
    aspects = _calculate_kp_aspects(planets_table, language=payload.language)
    cur_md_item = next((m for m in dashas_list if m.is_current), dashas_list[0] if dashas_list else None)
    cur_ad_item = (
        next((a for a in cur_md_item.sub_periods if a.is_current), cur_md_item.sub_periods[0])
        if cur_md_item and cur_md_item.sub_periods
        else None
    )
    remedies = _calculate_kp_remedies(
        planets=planets_table,
        cusps=cusps_table,
        language=payload.language,
        running_md=cur_md_item.lord if cur_md_item else "",
        running_ad=cur_ad_item.lord if cur_ad_item else "",
    )
    kp_ext: dict[str, Any] = {}
    if include_kp_extensions:
        from app.services.astrology.kp_extensions import build_kp_canon_bundle

        kp_ext = build_kp_canon_bundle(
            cusps=cusps_table,
            planets=planets_table,
            planet_sigs=planet_sigs,
            rp_casting=rp_casting,
            dashas_list=dashas_list,
            badhaka_house=badhaka_maraka.badhaka_house,
            node_agents_fn=_node_represented_planets,
            ayanamsa_code=ayanamsa_code,
            is_horary=horary_details is not None,
            lang=payload.language,
            lat=lat,
            lon=lon,
            tz_offset=cast_tz,
        )

    # Panchang Object
    panchang = KPPanchang(
        julian_day=int(jd_dob),
        ayanamsa_name=ayanamsa_name,
        ayanamsa_degrees=round(ayanamsa_deg, 4),
        house_system="Placidus (Semi-arc)",
        sunrise=sunrise_str,
        sunset=sunset_str,
        tithi=tithi_name,
        yoga=yoga_name,
        karana=karana_name,
        day_name=day_name,
        vedic_day_name=vedic_day_name,
        balance_dasha=balance_dasha_str,
        ascendant_sign=asc_sign_info["name_en"],
        ascendant_lord=asc_sign_info["lord"],
        ascendant_degree=round(asc_deg_in_sign, 4),
        ascendant_degree_formatted=_format_dms(asc_deg_in_sign),
        moon_rashi=moon_sign_info["name_en"],
        moon_rashi_lord=moon_sign_info["lord"],
        moon_nakshatra=moon_nak_name,
        moon_nakshatra_lord=moon_star_lord,
        moon_degree_formatted=_format_dms(moon_deg_in_sign),
    )

    # Multilingual translation bundles
    translations_bundle = {
        "en": {
            "asc_sign": asc_sign_info["name_en"],
            "moon_rashi": moon_sign_info["name_en"],
            "nakshatra": moon_nak_name,
        },
        "bn": {
            "asc_sign": asc_sign_info["name_bn"],
            "moon_rashi": moon_sign_info["name_bn"],
            "nakshatra": NAKSHATRAS_DATA[int(moon_lon / (360.0 / 27.0)) % 27].get(
                "name_bn", moon_nak_name
            ),
        },
        "hi": {
            "asc_sign": asc_sign_info["name_hi"],
            "moon_rashi": moon_sign_info["name_hi"],
            "nakshatra": moon_nak_name,
        },
    }

    b_date_str = f"{day:02d}/{month:02d}/{year}"
    b_time_str = f"{hour:02d} h:{minute:02d}m:{second:02d}s"

    return KPCalculateResponse(
        name=payload.name.strip() or "Seeker",
        gender=payload.gender.capitalize(),
        birth_date_formatted=b_date_str,
        birth_time_formatted=b_time_str,
        birth_place=payload.place.strip() or "Custom Coordinates",
        latitude=round(lat, 4),
        longitude=round(lon, 4),
        timezone=round(tz_offset, 6),
        panchang=panchang,
        ruling_planets_dob=rp_dob,
        ruling_planets_casting=rp_casting,
        cusps=cusps_table,
        planets=planets_table,
        dashas=dashas_list,
        untenanted_planets=untenanted_planets,
        planet_significators=planet_sigs,
        house_significators=house_sigs,
        life_events=life_events,
        unified_event_timing=unified_event_timing,
        aspects=aspects,
        badhaka_maraka=badhaka_maraka,
        horary_details=horary_details,
        remedies=remedies,
        kp_extensions=kp_ext,
        selected_language=payload.language,
        translations=translations_bundle,
    )
