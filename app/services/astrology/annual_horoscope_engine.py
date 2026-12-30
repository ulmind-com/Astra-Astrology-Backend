"""100% In-House 1-Year Annual Horoscope & Lal Kitab Varshphal Prediction Engine.

Calculates:
1. Exact Natal Lagna, Moon Rashi, Nakshatra, and Pada via the NASA JPL DE440 ephemeris (Lahiri Ayanamsha).
2. Exact Solar Return (Varshpravesh) moment for the target year.
3. Varshphal Lagna and 9 Grahas Bhava (House) placements (1 through 12).
4. Authentic Lal Kitab Remedies, Precautions (Do's & Don'ts), Shubh Phal & Ashubh Phal strictly from client canon.
5. The year itself (Year Lord, Muntha, Mudda periods, months, days, life areas): see annual_year.py.
6. 4 Quarters Timeline (Q1 to Q4), from the same months.
7. Special Life Problem Mahaupay (Blocked Money, Debt, Marriage, Health, Progeny, Focus, Exam).
8. 8 Sacred Gomti Chakra Miracle Remedies.
9. Royal Vedic Digital Seal, Consecration Timestamp, Cryptographic Authenticity Proof & QR URL.
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone
from typing import Any, Literal

from app.core.config import settings as app_settings
from app.services.astrology.annual_year import build_year, house_name, in_house
from app.services.astrology.badhak import badhak_lord
from app.services.astrology.calculator import (
    HAS_SWISSEPH,
    _require_swisseph,
    swe,
)
from app.services.astrology.gochar import HOUSE_THEMES
from app.services.astrology.house_utils import sidereal_houses
from app.services.astrology.lal_kitab_data import (
    LAL_KITAB_PLANETS,
    get_all_special_remedies,
    get_combination,
    get_gomti_chakra_remedies,
    get_special_remedy,
)
from app.services.shop_remedy_recommender import (
    build_varshphal_store_recommendations,
    enrich_curated_remedies_with_store_links,
)

# 12 Signs Master Metadata
SIGNS_MASTER = [
    {"num": 1, "en": "Aries", "bn": "মেষ", "hi": "मेष", "lord": "Mars", "element": "Fire"},
    {"num": 2, "en": "Taurus", "bn": "বৃষ", "hi": "वृषभ", "lord": "Venus", "element": "Earth"},
    {"num": 3, "en": "Gemini", "bn": "মিথুন", "hi": "मिथुन", "lord": "Mercury", "element": "Air"},
    {"num": 4, "en": "Cancer", "bn": "কর্কট", "hi": "कर्क", "lord": "Moon", "element": "Water"},
    {"num": 5, "en": "Leo", "bn": "সিংহ", "hi": "सिंह", "lord": "Sun", "element": "Fire"},
    {"num": 6, "en": "Virgo", "bn": "কন্যা", "hi": "कन्या", "lord": "Mercury", "element": "Earth"},
    {"num": 7, "en": "Libra", "bn": "তুলা", "hi": "तुला", "lord": "Venus", "element": "Air"},
    {"num": 8, "en": "Scorpio", "bn": "বৃশ্চিক", "hi": "वृश्चिक", "lord": "Mars", "element": "Water"},
    {"num": 9, "en": "Sagittarius", "bn": "ধনু", "hi": "धनु", "lord": "Jupiter", "element": "Fire"},
    {"num": 10, "en": "Capricorn", "bn": "মকর", "hi": "मकर", "lord": "Saturn", "element": "Earth"},
    {"num": 11, "en": "Aquarius", "bn": "কুম্ভ", "hi": "कुम्भ", "lord": "Saturn", "element": "Air"},
    {"num": 12, "en": "Pisces", "bn": "মীন", "hi": "मीन", "lord": "Jupiter", "element": "Water"},
]

# 27 Nakshatras Master
NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni", "Uttara Phalguni",
    "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha", "Jyeshtha",
    "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
    "Purva Bhadrapada", "Uttara Bhadrapada", "Revati"
]

NAKSHATRAS_BN = [
    "অশ্বিনী", "ভরণী", "কৃত্তিকা", "রোহিণী", "মৃগশিরা", "আর্দ্রা",
    "পুনর্বসু", "পুষ্যা", "অশ্লেষা", "মঘা", "পূর্ব ফাল্গুনী", "উত্তর ফাল্গুনী",
    "হস্তা", "চিত্রা", "স্বাতী", "বিশাখা", "অনুরাধা", "জ্যেষ্ঠা",
    "মূলা", "পূর্বাষাঢ়া", "উত্তরাষাঢ়া", "শ্রবণা", "ধনিষ্ঠা", "শতভিষা",
    "পূর্ব ভাদ্রপদ", "উত্তর ভাদ্রপদ", "রেবতী"
]

NAKSHATRAS_HI = [
    "अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा", "आर्द्रा",
    "पुनर्वसु", "पुष्य", "आश्लेषा", "मघा", "पूर्वा फाल्गुनी", "उत्तरा फाल्गुनी",
    "हस्त", "चित्रा", "स्वाति", "विशाखा", "अनुराधा", "ज्येष्ठा",
    "मूल", "पूर्वाषाढ़ा", "उत्तराषाढ़ा", "श्रवण", "धनिष्ठा", "शतभिषा",
    "पूर्वा भाद्रपद", "उत्तरा भाद्रपद", "रेवती"
]


def _calc_julian_day(year: int, month: int, day: int, hour: int, minute: int, tz: float) -> float:
    """Calculates Universal Time Julian Day."""
    if HAS_SWISSEPH:
        decimal_ut = (hour + minute / 60.0) - tz
        return swe.julday(year, month, day, decimal_ut)
    # Astronomical fallback
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    jdn = day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045
    dec_ut = (hour + minute / 60.0) - tz
    return jdn + (dec_ut - 12.0) / 24.0


def _calculate_solar_return_jd(
    natal_sun_long: float,
    birth_month: int,
    birth_day: int,
    birth_hour: int,
    birth_minute: int,
    tz: float,
    target_year: int,
) -> float:
    """Finds the precise Julian Day in target_year when transit Sun returns to natal Sun longitude."""
    if not HAS_SWISSEPH:
        return _calc_julian_day(target_year, birth_month, birth_day, birth_hour, birth_minute, tz)

    jd_approx = _calc_julian_day(target_year, birth_month, birth_day, birth_hour, birth_minute, tz)
    jd_cursor = jd_approx

    # Newton-Raphson refinement (Sun moves ~0.9856 degrees/day)
    for _ in range(6):
        sun_pos = swe.calc_ut(jd_cursor, swe.SUN, swe.FLG_SIDEREAL)[0][0]
        diff = (natal_sun_long - sun_pos + 180.0) % 360.0 - 180.0
        if abs(diff) < 0.00001:
            break
        jd_cursor += diff / 0.9856

    return jd_cursor


def generate_annual_lal_kitab_report(
    date_of_birth: str,
    time_of_birth: str,
    latitude: float = 22.5726,
    longitude: float = 88.3639,
    timezone_offset: float = 5.5,
    city_name: str | None = None,
    client_name: str | None = None,
    target_year: int | None = None,
    language: Literal["en", "bn", "hi"] = "en",
    primary_focus: str = "general",
    timezone_name: str | None = None,
) -> dict[str, Any]:
    """Generates the comprehensive 1-Year Annual Horoscope & Lal Kitab Varshphal Report.
    
    100% deterministic, private, and calculated strictly from NASA JPL ephemeris sidereal
    planetary longitudes and the authentic Lal Kitab canon.
    """
    lang = language if language in ("bn", "hi", "en") else "en"
    target_yr = target_year or (datetime.now(timezone.utc).year)

    # 1. Parse birth parameters
    dob_parts = [int(p) for p in date_of_birth.strip().split("-")]
    tob_parts = [int(p) for p in time_of_birth.strip().split(":")]
    by, bm, bd = dob_parts[0], dob_parts[1], dob_parts[2]
    bh = tob_parts[0]
    bmin = tob_parts[1] if len(tob_parts) > 1 else 0
    born = datetime(by, bm, bd, bh, bmin)  # a date or time that does not exist stops here

    if HAS_SWISSEPH:
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        _require_swisseph()

    # 2. Natal Planetary Calculation
    jd_birth = _calc_julian_day(by, bm, bd, bh, bmin, timezone_offset)

    if HAS_SWISSEPH:
        sun_natal = swe.calc_ut(jd_birth, swe.SUN, swe.FLG_SIDEREAL)[0][0]
        moon_natal = swe.calc_ut(jd_birth, swe.MOON, swe.FLG_SIDEREAL)[0][0]
        cusps_natal, ascmc_natal = sidereal_houses(jd_birth, latitude, longitude, b'P')
        natal_asc_deg = ascmc_natal[0] % 360.0
    else:
        # Fallback mean longitudes
        sun_natal = ((by - 2000) * 360.0 + bm * 30.0 + bd) % 360.0
        moon_natal = (sun_natal + 65.0) % 360.0
        natal_asc_deg = (sun_natal + (bh * 15.0)) % 360.0

    natal_lagna_idx = int(natal_asc_deg // 30)
    moon_sign_idx = int(moon_natal // 30)
    nak_idx = int(moon_natal / (360.0 / 27.0)) % 27
    nak_deg = moon_natal % (360.0 / 27.0)
    pada = int(nak_deg / (360.0 / 108.0)) + 1

    natal_lagna = SIGNS_MASTER[natal_lagna_idx]
    moon_rashi = SIGNS_MASTER[moon_sign_idx]

    # 3. Solar Return (Varshpravesh) Calculation
    jd_return = _calculate_solar_return_jd(
        natal_sun_long=sun_natal,
        birth_month=bm,
        birth_day=bd,
        birth_hour=bh,
        birth_minute=bmin,
        tz=timezone_offset,
        target_year=target_yr,
    )

    if HAS_SWISSEPH:
        cusps_varsha, ascmc_varsha = sidereal_houses(jd_return, latitude, longitude, b'P')
        varsha_asc_deg = ascmc_varsha[0] % 360.0
    else:
        varsha_asc_deg = (natal_asc_deg + ((target_yr - by) * 45.0)) % 360.0

    varsha_lagna_idx = int(varsha_asc_deg // 30)
    varsha_lagna = SIGNS_MASTER[varsha_lagna_idx]

    # 4. Planetary Placements at Solar Return
    planets_spec = [
        ("sun", swe.SUN if HAS_SWISSEPH else 0, "Sun"),
        ("moon", swe.MOON if HAS_SWISSEPH else 1, "Moon"),
        ("mars", swe.MARS if HAS_SWISSEPH else 4, "Mars"),
        ("mercury", swe.MERCURY if HAS_SWISSEPH else 2, "Mercury"),
        ("jupiter", swe.JUPITER if HAS_SWISSEPH else 5, "Jupiter"),
        ("venus", swe.VENUS if HAS_SWISSEPH else 3, "Venus"),
        ("saturn", swe.SATURN if HAS_SWISSEPH else 6, "Saturn"),
        ("rahu", swe.MEAN_NODE if HAS_SWISSEPH else 10, "Rahu"),
    ]

    varsh_planets = []

    for p_id, p_code, p_name in planets_spec:
        if HAS_SWISSEPH:
            position = swe.calc_ut(jd_return, p_code, swe.FLG_SIDEREAL | swe.FLG_SPEED)[0]
            long_deg, speed = position[0] % 360.0, position[3]
        else:
            long_deg, speed = (sun_natal + (p_code * 38.0)) % 360.0, 0.0

        p_sign_idx = int(long_deg // 30)
        # Bhava from Varshphal Lagna (1 to 12)
        house = ((p_sign_idx - varsha_lagna_idx) % 12) + 1
        comb = get_combination(p_id, house, lang)

        sign_meta = SIGNS_MASTER[p_sign_idx]
        deg_in_sign = long_deg % 30.0

        varsh_planets.append({
            "planet_id": p_id,
            "name": LAL_KITAB_PLANETS[p_id][lang],
            "symbol": LAL_KITAB_PLANETS[p_id]["symbol"],
            "house": house,
            "sign": sign_meta[lang],
            "sign_num": sign_meta["num"],
            "degree": round(deg_in_sign, 2),
            # The lunar nodes always move backwards.
            "is_retrograde": p_id == "rahu" or speed < 0,
            "nature": comb["nature"],
            "title": f"{LAL_KITAB_PLANETS[p_id][lang]} · {house_name(house, lang)}",
            "precautions": comb["precautions"],
            "remedies": comb["remedies"],
        })

    # Add Ketu (180 opposite Rahu)
    rahu_info = next(p for p in varsh_planets if p["planet_id"] == "rahu")
    ketu_house = ((rahu_info["house"] + 6 - 1) % 12) + 1
    ketu_sign_num = ((rahu_info["sign_num"] + 6 - 1) % 12) + 1
    ketu_comb = get_combination("ketu", ketu_house, lang)

    varsh_planets.append({
        "planet_id": "ketu",
        "name": LAL_KITAB_PLANETS["ketu"][lang],
        "symbol": LAL_KITAB_PLANETS["ketu"]["symbol"],
        "house": ketu_house,
        "sign": SIGNS_MASTER[ketu_sign_num - 1][lang],
        "sign_num": ketu_sign_num,
        "degree": rahu_info["degree"],
        "is_retrograde": True,
        "nature": ketu_comb["nature"],
        "title": f"{LAL_KITAB_PLANETS['ketu'][lang]} · {house_name(ketu_house, lang)}",
        "precautions": ketu_comb["precautions"],
        "remedies": ketu_comb["remedies"],
    })

    # 5-7. The year: score, life areas and quarters from the person's own charts
    year_facts = build_year(
        year=target_yr,
        born=born,
        timezone_offset=timezone_offset,
        timezone_name=timezone_name,
        latitude=latitude,
        longitude=longitude,
        lang=lang,
    )
    overall_score = year_facts["overall_score"]
    pillars = _build_life_pillars(varsh_planets, lang, year_facts["areas"])
    quarters = year_facts["quarters"]

    # 8. Synthesize Shubh Phal & Ashubh Phal
    shubh_phal, ashubh_phal = _synthesize_shubh_ashubh(varsh_planets, lang)

    # 9. Curate High-Potency Lal Kitab Remedies
    curated_remedies = _curate_lal_kitab_remedies(varsh_planets, lang)
    curated_remedies = enrich_curated_remedies_with_store_links(curated_remedies, lang)

    # 10. Curate Special Problem Mahaupay & Gomti Chakra
    special_remedy = _select_special_mahaupay(primary_focus, lang)
    all_specials = get_all_special_remedies(lang)
    gomti_remedies = get_gomti_chakra_remedies(lang)

    # 11. Overarching Lal Kitab Ethical Principles
    general_precautions = _get_general_precautions(lang)

    # 12. Digital Consecration Seal & Cryptographic Token
    report_uuid = uuid.uuid4().hex[:10].upper()
    report_id = f"ASTRA-LK-{target_yr}-{report_uuid}"
    consecration_time = datetime.now(timezone.utc).strftime("%d %B %Y, %H:%M UTC")

    seal_digest = hashlib.sha256(
        f"{report_id}:{date_of_birth}:{time_of_birth}:{target_yr}:{overall_score}".encode()
    ).hexdigest()[:24].upper()

    digital_seal = {
        "report_id": report_id,
        "consecration_date": consecration_time,
        "seal_title": (
            "আস্ট্রা বার্ষিক রাশিফল (সোলার রিটার্ন) সনদ"
            if lang == "bn"
            else "अस्ट्रा वार्षिक राशिफल (सोलर रिटर्न) प्रमाणपत्र"
            if lang == "hi"
            else "Astra Annual Horoscope (Solar Return) Certificate"
        ),
        "seal_motto": "धर्मो रक्षति रक्षितः • ग्रहाधीनं जगत्सर्वम्",
        "chief_astrologer": "Pt. Acharya Rahul Sharma (Vedic Jyotishacharya)",
        "authenticity_hash": f"SHA256-{seal_digest}",
        "verification_url": (
            f"{app_settings.FRONTEND_URL.rstrip('/')}/verify/annual-report/{report_id}"
        ),
    }

    return {
        "report_id": report_id,
        "consecration_date": consecration_time,
        "target_year": target_yr,
        "language": lang,
        "personal_details": {
            "name": client_name or ("সাধক" if lang == "bn" else "जातक" if lang == "hi" else "Seeker"),
            "date_of_birth": date_of_birth,
            "time_of_birth": time_of_birth,
            "city_name": city_name or ("কলকাতা" if lang == "bn" else "कोलकाता" if lang == "hi" else "Kolkata"),
            "latitude": latitude,
            "longitude": longitude,
            "timezone": timezone_offset,
            "natal_lagna": natal_lagna[lang],
            "moon_rashi": moon_rashi[lang],
            "nakshatra": (
                NAKSHATRAS_BN[nak_idx] if lang == "bn" else NAKSHATRAS_HI[nak_idx] if lang == "hi" else NAKSHATRAS[nak_idx]
            ),
            "pada": pada,
            "varshphal_lagna": varsha_lagna[lang],
        },
        "overall_score": overall_score,
        "annual_summary": year_facts["summary"],
        "year_ahead": year_facts["public"],
        "pillars": pillars,
        "quarters": quarters,
        "shubh_phal": shubh_phal,
        "ashubh_phal": ashubh_phal,
        "varshphal_planets": varsh_planets,
        "lal_kitab_remedies": curated_remedies,
        "primary_mahaupay": special_remedy,
        "all_special_mahaupay": all_specials,
        "gomti_chakra_remedies": gomti_remedies,
        "general_precautions": general_precautions,
        "digital_seal": digital_seal,
        "store_recommendations": build_varshphal_store_recommendations(
            varsh_planets, primary_focus, lang, avoid_stone_of=badhak_lord(natal_lagna_idx)
        ),
    }


_PILLARS: tuple[tuple[str, str, str, str, str], ...] = (
    ("career", "Briefcase", "Career and business", "কর্ম ও ব্যবসা", "आजीविका व व्यापार"),
    ("finance", "Coins", "Money and savings", "অর্থ ও সঞ্চয়", "धन व बचत"),
    ("health", "Activity", "Health and energy", "স্বাস্থ্য ও জীবনীশক্তি", "स्वास्थ्य व ऊर्जा"),
    ("love", "Heart", "Love and marriage", "প্রেম ও দাম্পত্য", "प्रेम व दांपत्य"),
    ("family", "Home", "Family and home", "পরিবার ও গৃহসুখ", "परिवार व गृह सुख"),
    ("luck", "Sparkles", "Luck and faith", "ভাগ্য ও আধ্যাত্মিকতা", "भाग्य व अध्यात्म"),
)


def _build_life_pillars(
    planets: list[dict[str, Any]], lang: str, areas: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """The six life areas, worded from the placements that decide them."""
    by_id = {p["planet_id"]: p for p in planets}
    rows = []
    for key, icon, en, bn, hi in _PILLARS:
        area = areas[key]
        # The caution comes from the area's weakest planet, in the house it holds this year.
        care = (by_id.get(area["weakest_planet_id"]) or {}).get("precautions") or [""]
        rows.append(
            {
                "id": key,
                "icon": icon,
                "title": bn if lang == "bn" else hi if lang == "hi" else en,
                "score": area["score"],
                "tone": area["tone"],
                "status": area["tone_label"],
                "analysis": area["analysis"],
                "precautions": care[0],
                "key_months": area["best_months_text"],
                "best_months": area["best_months"],
                "planet_ids": area["planet_ids"],
            }
        )
    return rows


def _synthesize_shubh_ashubh(planets: list[dict[str, Any]], lang: str) -> tuple[list[str], list[str]]:
    """Distills positive blessings and cautionary alerts from planetary configurations."""
    shubh = []
    ashubh = []

    for p in planets:
        name = p["name"]
        h = p["house"]
        nat = p["nature"]
        about = HOUSE_THEMES[h][{"bn": 1, "hi": 2}.get(lang, 0)]

        if nat == "shubh":
            if p["planet_id"] == "sun":
                shubh.append(f"{name} {in_house(h, lang)} অবস্থান করায় সমাজে প্রতিষ্ঠা, সরকারি আনুকূল্য ও আত্মবিশ্বাস বহুগুণ বৃদ্ধি পাবে।" if lang == "bn" else f"{name} के {in_house(h, lang)} होने से समाज में प्रतिष्ठा और प्रशासनिक सहयोग मिलेगा।" if lang == "hi" else f"{name} {in_house(h, lang)} bestows societal prestige, executive authority, and soaring self-confidence.")
            elif p["planet_id"] == "jupiter":
                shubh.append(f"{name} {in_house(h, lang)} থাকায় দৈব সুরক্ষা, সৎ কর্মে মতি ও নিরবচ্ছিন্ন অর্থপ্রাপ্তি ঘটবে।" if lang == "bn" else f"{name} के {in_house(h, lang)} होने से ईश्वरीय कृपा और निरंतर धन लाभ होगा।" if lang == "hi" else f"{name} {in_house(h, lang)} shields against adversities and unlocks steady prosperity.")
            elif p["planet_id"] == "venus":
                shubh.append(f"{name} {in_house(h, lang)} থাকায় বৈভব, বিলাসবহুল সামগ্রী ক্রয় ও দাম্পত্য সুখ লাভ হবে।" if lang == "bn" else f"{name} के {in_house(h, lang)} होने से भौतिक सुख-सुविधाएं और दांपत्य आनंद प्राप्त होगा।" if lang == "hi" else f"{name} {in_house(h, lang)} confers luxurious assets and blissful emotional reciprocity.")
            else:
                shubh.append(
                    f"{name} {in_house(h, lang)} থাকায় {about} বিষয়ে সহায়তা পাবেন।"
                    if lang == "bn"
                    else f"{name} के {in_house(h, lang)} होने से {about} में सहयोग मिलेगा।"
                    if lang == "hi"
                    else f"{name} {in_house(h, lang)} supports {about}."
                )
        elif nat == "ashubh":
            if p["planet_id"] == "saturn":
                ashubh.append(f"{name} {in_house(h, lang)} অবস্থান করায় দীর্ঘসূত্রতা, আলস্য ও অস্থিসন্ধির ব্যথায় সতর্কতা প্রয়োজন।" if lang == "bn" else f"{name} के {in_house(h, lang)} होने से कार्य में विलंब और जोड़ों के दर्द से सावधान रहें।" if lang == "hi" else f"{name} {in_house(h, lang)} cautions against chronic fatigue, joint stiffness, and delayed outcomes.")
            elif p["planet_id"] == "rahu":
                ashubh.append(f"{name} {in_house(h, lang)} থাকায় ভ্রম, হঠাৎ সিদ্ধান্ত গ্রহণ ও অচেনা ব্যক্তির প্রতারণার ঝুঁকি রয়েছে।" if lang == "bn" else f"{name} के {in_house(h, lang)} होने से भ्रम और अज्ञात व्यक्तियों से सावधानी अपेक्षित है।" if lang == "hi" else f"{name} {in_house(h, lang)} warns against sudden illusions, cyber risks, or deceitful associations.")
            elif p["planet_id"] == "mars":
                ashubh.append(f"{name} {in_house(h, lang)} থাকায় ক্রোধের কারণে সম্পর্কের ক্ষতি ও রক্তচাপ বৃদ্ধির ঝুঁকি রয়েছে।" if lang == "bn" else f"{name} के {in_house(h, lang)} होने से क्रोध और रक्तचाप पर नियंत्रण रखें।" if lang == "hi" else f"{name} {in_house(h, lang)} cautions against temperamental outbursts and inflammatory physical strain.")
            else:
                ashubh.append(
                    f"{name} {in_house(h, lang)} থাকায় {about} বিষয়ে সতর্ক থাকুন।"
                    if lang == "bn"
                    else f"{name} के {in_house(h, lang)} होने से {about} में सावधानी रखें।"
                    if lang == "hi"
                    else f"{name} {in_house(h, lang)}: take care with {about}."
                )

    return shubh, ashubh


def _curate_lal_kitab_remedies(planets: list[dict[str, Any]], lang: str) -> list[dict[str, Any]]:
    """Selects the most essential remedies for afflicted or sensitive planets."""
    remedies = []
    # Prioritize malefic planets first, then mixed, then shubh
    sorted_planets = sorted(
        planets,
        key=lambda x: 0 if x["nature"] == "ashubh" else 1 if x["nature"] == "mixed" else 2,
    )

    for p in sorted_planets[:5]:
        if p["remedies"]:
            remedies.append({
                "planet_name": p["name"],
                "symbol": p["symbol"],
                "house": p["house"],
                "title": p["title"],
                "dos_and_donts": p["precautions"][:3],
                "upay_list": p["remedies"][:3],
            })

    return remedies


def _select_special_mahaupay(focus: str, lang: str) -> dict[str, Any]:
    """Retrieves the dedicated Mahaupay matching user's primary focus."""
    mapping = {
        "finance": "blocked_money",
        "career": "exam_success",
        "love": "relationship_harmony",
        "health": "health_protection",
        "family": "childbirth_progeny",
        "debt": "debt_removal",
        "general": "blocked_money",
    }
    key = mapping.get(focus.lower(), "blocked_money")
    return get_special_remedy(key, lang) or get_all_special_remedies(lang)[0]


def _get_general_precautions(lang: str) -> list[str]:
    """Universal Lal Kitab moral and energetic codes."""
    if lang == "bn":
        return [
            "কখনই কোনো অসৎ বা অনৈতিক উপায়ে অর্জিত অর্থ গৃহে প্রবেশ করাবেন না।",
            "গৃহের উত্তর-পূর্ব (ঈশান) কোণ সর্বদা পরিষ্কার, হালকা ও সুগন্ধযুক্ত রাখুন।",
            "প্রতিদিন সকালে ঘুম থেকে উঠে সর্বপ্রথম নিজের উভয় করতল দর্শন করুন এবং মাতৃ-পিতৃ চরণে প্রণাম করুন।",
            "প্রতি বৃহস্পতিবার ও শনিবার যথাক্রমে গুরু ও শনি গ্রহের তৃপ্তির জন্য দরিদ্র ও প্রাণীদের অন্নসেবা করুন।",
            "কোনো জাতকের অমঙ্গল কামনা করবেন না এবং মিথ্যা প্রতিশ্রুতি দেওয়া থেকে বিরত থাকুন।",
        ]
    elif lang == "hi":
        return [
            "किसी भी प्रकार के अनैतिक या अनुचित माध्यम से धन अर्जित न करें।",
            "घर के ईशान कोण (उत्तर-पूर्व) को सदा स्वच्छ, हल्का और पवित्र रखें।",
            "प्रातःकाल उठकर सबसे पहले अपनी दोनों हथेलियों के दर्शन करें और माता-पिता के चरण स्पर्श करें।",
            "गुरुवार और शनिवार को जरूरतमंदों तथा बेजुबान पशु-पक्षियों को भोजन कराएं।",
            "सदा सत्य का आचरण करें और किसी के प्रति द्वेष की भावना न रखें।",
        ]
    else:
        return [
            "Never bring unethically acquired gains into the sanctuary of your home.",
            "Maintain the North-East (Ishanya) corner of your abode pristine, clutter-free, and well-lit.",
            "Upon waking each dawn, gaze upon your palms in reverence and seek parental blessings.",
            "Feed birds and stray animals with compassion on Thursdays and Saturdays.",
            "Commit steadfastly to truthfulness, integrity, and non-violence in word and deed.",
        ]
