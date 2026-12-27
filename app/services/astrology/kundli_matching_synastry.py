"""Multi-system couple synastry extensions for Kundli Matching & Milan PDF.

Unifies all client-supplied astrological canons for a couple on top of core
Ashtakoot/Dashakoot/Manglik/Papasamya:
1. BNN Couple Cross-Chart Synastry, Progeny & Joint Timing (BNN Rules/)
2. KP 7th Cuspal Sub-Lord Marriage & Love Promise (KP Astrology rules)
3. Navamsa (D9) + Jaimini Darakaraka (DK) & Upapada Lagna (UL) + D1 Lagna Synastry
4. Siddh Jyotish Sutra (#1-#704) Spouse, Family & In-Law Rules
5. 1952 Lal Kitab Couple Karma (Rin) & Upay
6. Vedic & Chaldean Numerology Couple Harmony
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

try:
    from app.services.astrology.ephemeris import swe as _ephem_swe
except ImportError:
    _ephem_swe = None

SIGN_EN = (
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
)
SIGN_BN = (
    "মেষ",
    "বৃষ",
    "মিথুন",
    "কর্কট",
    "সিংহ",
    "কন্যা",
    "তুলা",
    "বৃশ্চিক",
    "ধনু",
    "মকর",
    "কুম্ভ",
    "মীন",
)
SIGN_HI = (
    "मेष",
    "वृषभ",
    "मिथुन",
    "कर्क",
    "सिंह",
    "कन्या",
    "तुला",
    "वृश्चिक",
    "धनु",
    "मकर",
    "कुंभ",
    "मीन",
)

PLANET_LOC = {
    "Sun": ("Sun", "সূর্য", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चंद्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "गुरु"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
    "Rahu": ("Rahu", "রাহু", "राहु"),
    "Ketu": ("Ketu", "কেতু", "केतु"),
}

SIGN_LORDS = (
    "Mars",
    "Venus",
    "Mercury",
    "Moon",
    "Sun",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Saturn",
    "Jupiter",
)

LORD_OWNED_SIGNS: dict[str, tuple[int, ...]] = {
    "Sun": (5,),
    "Moon": (4,),
    "Mars": (1, 8),
    "Mercury": (3, 6),
    "Jupiter": (9, 12),
    "Venus": (2, 7),
    "Saturn": (10, 11),
}


def _pick(lang: str, en: str, bn: str, hi: str) -> str:
    return {"bn": bn, "hi": hi}.get(lang, en)


def _sign_name(sign_num: int, lang: str) -> str:
    idx = (sign_num - 1) % 12
    return {"bn": SIGN_BN[idx], "hi": SIGN_HI[idx]}.get(lang, SIGN_EN[idx])


def _pl(name: str, lang: str) -> str:
    t = PLANET_LOC.get(name)
    return _pick(lang, *t) if t else name


_ORD_EN = {1: "1st", 2: "2nd", 3: "3rd"}
_ORD_BN = ("১ম", "২য়", "৩য়", "৪র্থ", "৫ম", "৬ষ্ঠ", "৭ম", "৮ম", "৯ম", "১০ম", "১১শ", "১২শ")
_ORD_HI = ("पहले", "दूसरे", "तीसरे", "चौथे", "पांचवें", "छठे", "सातवें", "आठवें", "नौवें", "दसवें", "ग्यारहवें", "बारहवें")
_ORD_HI_M = ("पहला", "दूसरा", "तीसरा", "चौथा", "पांचवां", "छठा", "सातवां", "आठवां", "नौवां", "दसवां", "ग्यारहवां", "बारहवां")
_MONTHS = {
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "bn": ("জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"),
    "hi": ("जनवरी", "फरवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"),
}


def _ord(n: int, lang: str) -> str:
    """Ordinal for a house or distance 1..12."""
    table = {"bn": _ORD_BN, "hi": _ORD_HI, "hi_m": _ORD_HI_M}.get(lang)
    return table[(n - 1) % 12] if table else _ORD_EN.get(n, f"{n}th")


def _month_range(start: datetime, end: datetime, lang: str) -> str:
    names = _MONTHS.get(lang, _MONTHS["en"])
    first = f"{names[start.month - 1]} {start.year}"
    last = f"{names[end.month - 1]} {end.year}"
    return first if first == last else f"{first} – {last}"


def _dist(from_sign: int, to_sign: int) -> int:
    return ((to_sign - from_sign) % 12) + 1


def _age_from_moment(birth_year: int, birth_month: int, birth_day: int) -> int:
    now = datetime.now(UTC)
    return max(
        18,
        now.year - birth_year - ((now.month, now.day) < (birth_month, birth_day)),
    )


def _bnn_couple_synastry(
    boy_data: dict[str, Any],
    girl_data: dict[str, Any],
    groom_input: Any,
    bride_input: Any,
    lang: str,
) -> dict[str, Any]:
    from app.services.astrology import bnn_natal_engine

    b_charts = boy_data["quad_charts"]
    g_charts = girl_data["quad_charts"]
    b_raw = boy_data["raw_planets"]
    g_raw = girl_data["raw_planets"]

    g_age = _age_from_moment(groom_input.year, groom_input.month, groom_input.day)
    b_age = _age_from_moment(bride_input.year, bride_input.month, bride_input.day)

    b_bnn = bnn_natal_engine.evaluate_bnn_natal_analysis(
        d1_planets=b_charts.d1_planets,
        d1_asc_sign=b_charts.d1_asc_sign,
        raw_planets=b_raw,
        gender="male",
        language=lang,
        age_years=g_age,
    )
    g_bnn = bnn_natal_engine.evaluate_bnn_natal_analysis(
        d1_planets=g_charts.d1_planets,
        d1_asc_sign=g_charts.d1_asc_sign,
        raw_planets=g_raw,
        gender="female",
        language=lang,
        age_years=b_age,
    )

    def _dom_insights(res: dict[str, Any], key: str) -> list[dict[str, Any]]:
        for dom in res.get("domains") or []:
            if dom.get("key") == key:
                return list(dom.get("insights") or [])
        return []

    b_mar_insights = _dom_insights(b_bnn, "marriage_relationship")
    g_mar_insights = _dom_insights(g_bnn, "marriage_relationship")
    b_love_insights = _dom_insights(b_bnn, "love_loyalty")
    g_love_insights = _dom_insights(g_bnn, "love_loyalty")
    b_legal_insights = _dom_insights(b_bnn, "disputes_legal")
    g_legal_insights = _dom_insights(g_bnn, "disputes_legal")
    g_progeny_insights = _dom_insights(g_bnn, "childbirth_progeny")
    b_progeny_insights = _dom_insights(b_bnn, "childbirth_progeny")

    # Cross-chart BNN Karaka synastry (BNN_Complete_Marriage_FAQ_Guide.pdf Q27)
    b_ven = int(b_raw["Venus"]["lon"] / 30.0) % 12 + 1
    b_jup = int(b_raw["Jupiter"]["lon"] / 30.0) % 12 + 1
    b_moo = int(b_raw["Moon"]["lon"] / 30.0) % 12 + 1
    b_mer = int(b_raw["Mercury"]["lon"] / 30.0) % 12 + 1

    g_mar = int(g_raw["Mars"]["lon"] / 30.0) % 12 + 1
    g_jup = int(g_raw["Jupiter"]["lon"] / 30.0) % 12 + 1
    g_moo = int(g_raw["Moon"]["lon"] / 30.0) % 12 + 1
    g_mer = int(g_raw["Mercury"]["lon"] / 30.0) % 12 + 1

    ven_mar_dist = _dist(b_ven, g_mar)
    b_jup_g_mar = _dist(b_jup, g_mar)
    g_jup_b_ven = _dist(g_jup, b_ven)
    moo_dist = _dist(b_moo, g_moo)
    mer_dist = _dist(b_mer, g_mer)

    cross_score = 55
    links: list[dict[str, str]] = []

    if ven_mar_dist in (1, 5, 9, 7):
        cross_score += 20
        links.append(
            {
                "label": _pick(lang, "Venus ↔ Mars Karaka Link", "শুক্র ↔ মঙ্গল কারক সংযোগ", "शुक्र ↔ मंगल कारक संबंध"),
                "tone": "positive",
                "detail": _pick(
                    lang,
                    f"Groom's Venus ({_sign_name(b_ven, 'en')}) and Bride's Mars ({_sign_name(g_mar, 'en')}) fall in a 1-5-9/7 axis (distance {ven_mar_dist}), giving natural romantic & karmic magnetism.",
                    f"বরের শুক্র ({_sign_name(b_ven, 'bn')}) ও কনের মঙ্গল ({_sign_name(g_mar, 'bn')}) পরস্পর {_ord(ven_mar_dist, 'bn')} স্থানে (ত্রিকোণ/১-৭ অক্ষ) থাকায় স্বাভাবিক দাম্পত্য আকর্ষণ ও মধুর বন্ধন নির্দেশ করে।",
                    f"वर का शुक्र ({_sign_name(b_ven, 'hi')}) और वधू का मंगल ({_sign_name(g_mar, 'hi')}) {_ord(ven_mar_dist, 'hi')} (त्रिकोण/1-7 अक्ष) संबंध में हैं, जो प्रबल दांपत्य आकर्षण देता है।",
                ),
            }
        )
    elif ven_mar_dist in (2, 12, 3, 11):
        cross_score += 10
        links.append(
            {
                "label": _pick(lang, "Venus ↔ Mars Karaka Link", "শুক্র ↔ মঙ্গল কারক সংযোগ", "शुक्र ↔ मंगल कारक संबंध"),
                "tone": "neutral",
                "detail": _pick(
                    lang,
                    f"Groom's Venus and Bride's Mars stand at {_ord(ven_mar_dist, 'en')} distance, showing supportive growth through shared household effort.",
                    f"বরের শুক্র ও কনের মঙ্গল {_ord(ven_mar_dist, 'bn')} স্থানে থাকায় যৌথ প্রচেষ্টায় সংসার-সমৃদ্ধির যোগ রয়েছে।",
                    f"वर का शुक्र व वधू का मंगल {_ord(ven_mar_dist, 'hi')} भाव में होने से साझा प्रयासों से उन्नति होती है।",
                ),
            }
        )
    else:
        cross_score -= 8
        links.append(
            {
                "label": _pick(lang, "Venus ↔ Mars Karaka Link", "শুক্র ↔ মঙ্গল কারক সংযোগ", "शुक्र ↔ मंगल कारक संबंध"),
                "tone": "caution",
                "detail": _pick(
                    lang,
                    f"Groom's Venus ({_sign_name(b_ven, 'en')}) and Bride's Mars ({_sign_name(g_mar, 'en')}) are in {_ord(ven_mar_dist, 'en')} axis (6/8/4/10); mutual patience & Jupiter blessings keep harmony intact.",
                    f"বরের শুক্র ({_sign_name(b_ven, 'bn')}) ও কনের মঙ্গল ({_sign_name(g_mar, 'bn')}) {_ord(ven_mar_dist, 'bn')} অক্ষে থাকায় প্রত্যাশা সামলাতে ধৈর্য প্রয়োজন।",
                    f"वर का शुक्र ({_sign_name(b_ven, 'hi')}) और वधू का मंगल ({_sign_name(g_mar, 'hi')}) {_ord(ven_mar_dist, 'hi')} अक्ष में हैं; संयम व संवाद बनाए रखें।",
                ),
            }
        )

    guru_shields = 0
    if b_jup_g_mar in (1, 5, 7, 9):
        guru_shields += 1
        cross_score += 10
    if g_jup_b_ven in (1, 5, 7, 9):
        guru_shields += 1
        cross_score += 10

    links.append(
        {
            "label": _pick(lang, "Dual Jupiter Protection (Jiva)", "দ্বৈত বৃহস্পতি সুরক্ষা (জীব যোগ)", "द्वैत बृहस्पति सुरक्षा (जीव योग)"),
            "tone": "positive" if guru_shields >= 1 else "neutral",
            "detail": _pick(
                lang,
                f"Active mutual Guru shields: {guru_shields}/2 (Groom Jupiter→Bride Mars dist {b_jup_g_mar}; Bride Jupiter→Groom Venus dist {g_jup_b_ven}).",
                f"উভয়ের বৃহস্পতি সুরক্ষা: {guru_shields}/২টি (বরের বৃহস্পতি→কনের মঙ্গল {_ord(b_jup_g_mar, 'bn')}, কনের বৃহস্পতি→বরের শুক্র {_ord(g_jup_b_ven, 'bn')}) — সঙ্কটে সম্পর্ক রক্ষাকারী বল।",
                f"दोनों के बृहस्पति की रक्षा स्थिति: {guru_shields}/2 (वर गुरु→वधू मंगल {_ord(b_jup_g_mar, 'hi_m')}, वधू गुरु→वर शुक्र {_ord(g_jup_b_ven, 'hi_m')})।",
            ),
        }
    )

    if moo_dist in (1, 5, 7, 9, 3, 11) and mer_dist in (1, 5, 7, 9, 3, 11):
        cross_score += 10
        links.append(
            {
                "label": _pick(lang, "Mind & Communication (Moon/Mercury)", "মন ও সংলাপ (চন্দ্র ও বুধ)", "मन व संवाद (चंद्र व बुध)"),
                "tone": "positive",
                "detail": _pick(
                    lang,
                    "Both Moon and Mercury sit in supportive Nadi directions (1/5/9/7/3/11), encouraging easy emotional dialogue.",
                    "উভয়ের চন্দ্র ও বুধ নাড়ী দিকনির্দেশে শুভ অবস্থানে (১/৫/৯/৭/৩/১১) থাকায় পারস্পরিক বোঝাপড়া ও কথা বলা সহজ হয়।",
                    "दोनों के चंद्रमा और बुध शुभ नाड़ी दिशा (1/5/9/7/3/11) में हैं, जिससे संवाद मधुर रहता है।",
                ),
            }
        )

    # In-Laws & Papa-Kartari cross check (Sun/Moon + Rahu/Ketu & malefics flanking Venus/Mars)
    b_sun_s = int(b_raw["Sun"]["lon"] / 30.0) % 12 + 1
    b_rah_s = int(b_raw["Rahu"]["lon"] / 30.0) % 12 + 1
    b_ket_s = int(b_raw["Ketu"]["lon"] / 30.0) % 12 + 1
    g_sun_s = int(g_raw["Sun"]["lon"] / 30.0) % 12 + 1
    g_rah_s = int(g_raw["Rahu"]["lon"] / 30.0) % 12 + 1
    g_ket_s = int(g_raw["Ketu"]["lon"] / 30.0) % 12 + 1

    inlaw_caution = (
        b_moo in (b_rah_s, b_ket_s)
        or b_sun_s in (b_rah_s, b_ket_s)
        or g_moo in (g_rah_s, g_ket_s)
        or g_sun_s in (g_rah_s, g_ket_s)
    )
    links.append(
        {
            "label": _pick(lang, "In-Laws & Boundaries (Sun/Moon-Rahu)", "শ্বশুরবাড়ি ও পারিবারিক সীমানা", "ससुराल व पारिवारिक सीमाएँ"),
            "tone": "caution" if inlaw_caution else "positive",
            "detail": _pick(
                lang,
                (
                    "Sun or Moon connects with the Rahu-Ketu axis; healthy mutual boundaries with extended/in-law families prevent outside interference."
                    if inlaw_caution
                    else "Sun and Moon are free from Rahu-Ketu eclipse tension, favoring supportive extended families and smooth household boundaries."
                ),
                (
                    "সূর্য বা চন্দ্র রাহু-কেতু অক্ষে থাকায় উভয় পরিবারের (শ্বশুরবাড়ি) হস্তক্ষেপ এড়িয়ে স্বামী-স্ত্রীর পারস্পরিক স্বচ্ছতা বজায় রাখা শুভ।"
                    if inlaw_caution
                    else "সূর্য ও চন্দ্র রাহু-কেতুর পীড়ন থেকে মুক্ত থাকায় উভয় পরিবারের আন্তরিক সহযোগিতা ও শান্তি বজায় থাকবে।"
                ),
                (
                    "सूर्य या चंद्रमा राहु-केतु अक्ष से जुड़े हैं; बाहरी/ससुराल पक्ष के हस्तक्षेप से बचने हेतु आपसी संवाद व सीमाएँ स्पष्ट रखें।"
                    if inlaw_caution
                    else "सूर्य व चंद्रमा राहु-केतु के ग्रहण प्रभाव से मुक्त हैं, जिससे परिवार व ससुराल पक्ष से अच्छा सहयोग मिलेगा।"
                ),
            ),
        }
    )

    cross_score = max(25, min(98, cross_score))

    # Love vs Arrange / Inter-Caste / Foreign NRI & Delay/Stability structured tags (BNN Marriage FAQ Q1-Q29)
    b_mar_k = b_ven
    g_mar_k = g_mar
    b_sat_s = int(b_raw["Saturn"]["lon"] / 30.0) % 12 + 1
    g_sat_s = int(g_raw["Saturn"]["lon"] / 30.0) % 12 + 1
    nature_tags: list[str] = []
    if any(_dist(k, r) in (1, 5, 7, 9) for k, r in ((b_mar_k, b_rah_s), (g_mar_k, g_rah_s))):
        nature_tags.append(
            _pick(
                lang,
                "Unconventional / Inter-Caste or Foreign Affinity (Rahu linked to Venus/Mars)",
                "অপ্রথাগত / ভিন্ন সংস্কৃতি বা বিদেশি সঙ্গী যোগ (শুক্র/মঙ্গলের সাথে রাহু)",
                "अपरंपरागत / अंतर-सांस्कृतिक या विदेशी जीवनसाथी योग (राहु संयोग)",
            )
        )
    if _dist(b_mar_k, b_moo) in (1, 5, 7, 9) or _dist(g_mar_k, g_moo) in (1, 5, 7, 9):
        nature_tags.append(
            _pick(
                lang,
                "Romantic / Self-Choice Chemistry (Moon-Karaka link)",
                "রোমান্টিক / নিজের পছন্দের আকর্ষণ (চন্দ্র-বিবাহকারক যোগ)",
                "रोमांटिक / स्वयं-चयन आकर्षण (चंद्र-विवाह कारक योग)",
            )
        )
    if _dist(b_mar_k, b_sat_s) in (1, 5, 7, 9) or _dist(g_mar_k, g_sat_s) in (1, 5, 7, 9):
        nature_tags.append(
            _pick(
                lang,
                "Karmic Patience & Enduring Bond (Saturn blessing Karaka)",
                "ধৈর্য ও দীর্ঘস্থায়ী কর্মিক বন্ধন (শনির দৃঢ়তা ও স্থায়িত্ব)",
                "धैर्य एवं दीर्घकालिक कर्मिक बंधन (शनि स्थायित्व योग)",
            )
        )
    if not nature_tags:
        nature_tags.append(
            _pick(
                lang,
                "Balanced Family & Dharmic Alliance",
                "পারিবারিক ও শাস্ত্রসম্মত সুষম বিবাহ যোগ",
                "पारिवारिक व धर्मसम्मत संतुलित विवाह योग",
            )
        )

    # Joint Marriage Timing Windows: Double-Transit (Jupiter + Saturn) + BNN Jupiter Rounds
    g_round_idx = max(1, (g_age // 12) + 1)
    b_round_idx = max(1, (b_age // 12) + 1)
    bnn_jupiter_rounds = {
        "groom_round": _pick(
            lang,
            f"Round #{g_round_idx} (Age {g_age} yrs; peak ages {(g_round_idx - 1) * 12}–{g_round_idx * 12})",
            f"বৃহস্পতি চক্র #{g_round_idx} (বয়স {g_age} বছর; বর্তমান চক্র {(g_round_idx - 1) * 12}–{g_round_idx * 12})",
            f"गुरु चक्र #{g_round_idx} (आयु {g_age} वर्ष; वर्तमान चक्र {(g_round_idx - 1) * 12}–{g_round_idx * 12})",
        ),
        "bride_round": _pick(
            lang,
            f"Round #{b_round_idx} (Age {b_age} yrs; peak ages {(b_round_idx - 1) * 12}–{b_round_idx * 12})",
            f"বৃহস্পতি চক্র #{b_round_idx} (বয়স {b_age} বছর; বর্তমান চক্র {(b_round_idx - 1) * 12}–{b_round_idx * 12})",
            f"गुरु चक्र #{b_round_idx} (आयु {b_age} वर्ष; वर्तमान चक्र {(b_round_idx - 1) * 12}–{b_round_idx * 12})",
        ),
    }

    now_dt = datetime.now(UTC)
    jup_hits = {1, 5, 7, 9}
    sat_hits = {1, 3, 7, 10}
    sample_dates: list[tuple[datetime, str, int, int]] = []
    for step in range(44):  # ~5.5 years every 45 days
        dt = now_dt + timedelta(days=step * 45)
        if _ephem_swe is not None:
            try:
                _ephem_swe.set_sid_mode(_ephem_swe.SIDM_LAHIRI)
                jd = _ephem_swe.julday(dt.year, dt.month, dt.day, 12.0)
                jup_pos, _ = _ephem_swe.calc_ut(jd, _ephem_swe.JUPITER, _ephem_swe.FLG_SIDEREAL)
                sat_pos, _ = _ephem_swe.calc_ut(jd, _ephem_swe.SATURN, _ephem_swe.FLG_SIDEREAL)
                j_sign = int((jup_pos[0] % 360.0) / 30.0) % 12 + 1
                s_sign = int((sat_pos[0] % 360.0) / 30.0) % 12 + 1
            except Exception:
                d_j2k = (dt - datetime(2000, 1, 1, 12, 0, tzinfo=UTC)).total_seconds() / 86400.0
                j_sign = int(((34.351 + 0.0830853 * d_j2k) % 360.0) / 30.0) % 12 + 1
                s_sign = int(((50.077 + 0.0334442 * d_j2k) % 360.0) / 30.0) % 12 + 1
            finally:
                _ephem_swe.set_sid_mode(_ephem_swe.SIDM_LAHIRI)
        else:
            d_j2k = (dt - datetime(2000, 1, 1, 12, 0, tzinfo=UTC)).total_seconds() / 86400.0
            j_sign = int(((34.351 + 0.0830853 * d_j2k) % 360.0) / 30.0) % 12 + 1
            s_sign = int(((50.077 + 0.0334442 * d_j2k) % 360.0) / 30.0) % 12 + 1

        b_jup_hit = _dist(b_ven, j_sign) in jup_hits or _dist(b_moo, j_sign) in jup_hits
        g_jup_hit = _dist(g_mar, j_sign) in jup_hits or _dist(g_moo, j_sign) in jup_hits
        b_sat_hit = _dist(b_ven, s_sign) in sat_hits or _dist(boy_data["asc_sign_idx"] + 1, s_sign) in sat_hits
        g_sat_hit = _dist(g_mar, s_sign) in sat_hits or _dist(girl_data["asc_sign_idx"] + 1, s_sign) in sat_hits

        if b_jup_hit and g_jup_hit and (b_sat_hit or g_sat_hit):
            sample_dates.append((dt, "Double-Transit Peak", j_sign, s_sign))
        elif b_jup_hit and g_jup_hit:
            sample_dates.append((dt, "Joint Guru Bala", j_sign, s_sign))

    joint_timing_windows: list[dict[str, str]] = []
    if sample_dates:
        grp_start, grp_end, grp_kind, grp_j, grp_s = sample_dates[0][0], sample_dates[0][0], sample_dates[0][1], sample_dates[0][2], sample_dates[0][3]
        for dt, kind, js, ss in sample_dates[1:]:
            if (dt - grp_end).days <= 90 and kind == grp_kind:
                grp_end = dt
            else:
                joint_timing_windows.append(
                    {
                        "date_range": _month_range(grp_start, grp_end, lang),
                        "strength": _pick(lang, grp_kind, "ডাবল-ট্রানজিট শীর্ষ যোগ" if "Double" in grp_kind else "যৌথ গুরু বল উইন্ডো", "डबल-ट्रांजिट शिखर योग" if "Double" in grp_kind else "संयुक्त गुरु बल अवधि"),
                        "detail": _pick(
                            lang,
                            f"Transit Jupiter ({_sign_name(grp_j, 'en')}) & Saturn ({_sign_name(grp_s, 'en')}) activate Venus/Mars & Rashi axes across both charts.",
                            f"গোচর বৃহস্পতি ({_sign_name(grp_j, 'bn')}) ও শনি ({_sign_name(grp_s, 'bn')}) উভয়ের শুক্র/মঙ্গল ও রাশি অক্ষকে সক্রিয় করছে।",
                            f"गोचर गुरु ({_sign_name(grp_j, 'hi')}) व शनि ({_sign_name(grp_s, 'hi')}) दोनों कुंडलियों में शुक्र/मंगल व राशि अक्ष को सक्रिय कर रहे हैं।",
                        ),
                    }
                )
                grp_start, grp_end, grp_kind, grp_j, grp_s = dt, dt, kind, js, ss
        joint_timing_windows.append(
            {
                "date_range": _month_range(grp_start, grp_end, lang),
                "strength": _pick(lang, grp_kind, "ডাবল-ট্রানজিট শীর্ষ যোগ" if "Double" in grp_kind else "যৌথ গুরু বল উইন্ডো", "डबल-ट्रांजिट शिखर योग" if "Double" in grp_kind else "संयुक्त गुरु बल अवधि"),
                "detail": _pick(
                    lang,
                    f"Transit Jupiter ({_sign_name(grp_j, 'en')}) & Saturn ({_sign_name(grp_s, 'en')}) activate Venus/Mars & Rashi axes across both charts.",
                    f"গোচর বৃহস্পতি ({_sign_name(grp_j, 'bn')}) ও শনি ({_sign_name(grp_s, 'bn')}) উভয়ের শুক্র/মঙ্গল ও রাশি অক্ষকে সক্রিয় করছে।",
                    f"गोचर गुरु ({_sign_name(grp_j, 'hi')}) व शनि ({_sign_name(grp_s, 'hi')}) दोनों कुंडलियों में शुक्र/मंगल व राशि अक्ष को सक्रिय कर रहे हैं।",
                ),
            }
        )
        joint_timing_windows = joint_timing_windows[:5]

    # Joint Progeny Check (bnn_childbirth_notes.pdf: Sun/Venus from Jupiter in 1,2,3,5,7,9,11)
    g_sun = int(g_raw["Sun"]["lon"] / 30.0) % 12 + 1
    g_ven = int(g_raw["Venus"]["lon"] / 30.0) % 12 + 1
    b_sun = int(b_raw["Sun"]["lon"] / 30.0) % 12 + 1
    progeny_houses = {1, 2, 3, 5, 7, 9, 11}
    g_sun_rel = _dist(g_jup, g_sun)
    g_ven_rel = _dist(g_jup, g_ven)
    b_sun_rel = _dist(b_jup, b_sun)
    b_ven_rel = _dist(b_jup, b_ven)
    progeny_ok = (g_sun_rel in progeny_houses or g_ven_rel in progeny_houses) and (
        b_sun_rel in progeny_houses or b_ven_rel in progeny_houses
    )
    progeny_summary = _pick(
        lang,
        (
            f"Strong BNN progeny promise verified across both charts (Bride: Sun at {_ord(g_sun_rel, 'en')} & Venus at {_ord(g_ven_rel, 'en')} from Jupiter; Groom: Sun at {_ord(b_sun_rel, 'en')} & Venus at {_ord(b_ven_rel, 'en')})."
            if progeny_ok
            else f"Progeny requires Jupiter transit blessing or timing patience (Bride Sun/Venus at {g_sun_rel}/{g_ven_rel} from Jupiter; Groom at {b_sun_rel}/{b_ven_rel})."
        ),
        (
            f"দুজনের কুণ্ডলীতেই BNN সন্তান প্রমিস শুভ (কনে: বৃহস্পতি থেকে সূর্য {_ord(g_sun_rel, 'bn')} ও শুক্র {_ord(g_ven_rel, 'bn')}; বর: সূর্য {_ord(b_sun_rel, 'bn')} ও শুক্র {_ord(b_ven_rel, 'bn')})।"
            if progeny_ok
            else f"সন্তান যোগ সক্রিয় হতে বৃহস্পতির গোচর বল ও অনুকূল সময়ের অপেক্ষা প্রয়োজন (কনের সূর্য/শুক্র বৃহস্পতি থেকে {_ord(g_sun_rel, 'bn')}/{_ord(g_ven_rel, 'bn')})।"
        ),
        (
            f"दोनों कुंडलियों में BNN संतान योग शुभ है (वधू: गुरु से सूर्य {_ord(g_sun_rel, 'hi')} व शुक्र {_ord(g_ven_rel, 'hi')}; वर: सूर्य {_ord(b_sun_rel, 'hi')} व शुक्र {_ord(b_ven_rel, 'hi')})।"
            if progeny_ok
            else f"संतान योग के लिए गुरु गोचर का बल और धैर्य अपेक्षित है (वधू सूर्य/शुक्र गुरु से {_ord(g_sun_rel, 'hi')}/{_ord(g_ven_rel, 'hi')})।"
        ),
    )

    return {
        "synastry_score": cross_score,
        "links": links,
        "relationship_nature_tags": nature_tags,
        "bnn_jupiter_rounds": bnn_jupiter_rounds,
        "joint_timing_windows": joint_timing_windows,
        "groom_marriage_insights": b_mar_insights,
        "bride_marriage_insights": g_mar_insights,
        "groom_love_insights": b_love_insights,
        "bride_love_insights": g_love_insights,
        "groom_disputes_insights": b_legal_insights,
        "bride_disputes_insights": g_legal_insights,
        "progeny_verified": progeny_ok,
        "progeny_summary": progeny_summary,
        "bride_progeny_insights": g_progeny_insights,
        "groom_progeny_insights": b_progeny_insights,
    }


def _kp_person_marriage(data: dict[str, Any], placidus_cusps: list[float], lang: str) -> dict[str, Any]:
    from app.services.astrology.kp_calculator import _get_star_and_sub_lord

    raw = data["raw_planets"]
    cusp7_lon = placidus_cusps[6] % 360.0
    _, c7_star, c7_sub, _, _ = _get_star_and_sub_lord(cusp7_lon)

    # Lightweight Placidus house occupancy + sign ownership significators for marriage houses
    def _placidus_house(plon: float) -> int:
        deg = plon % 360.0
        for i in range(12):
            a = placidus_cusps[i] % 360.0
            b = placidus_cusps[(i + 1) % 12] % 360.0
            if a <= b:
                if a <= deg < b:
                    return i + 1
            else:
                if deg >= a or deg < b:
                    return i + 1
        return 1

    cusp4_lon = placidus_cusps[3] % 360.0
    cusp5_lon = placidus_cusps[4] % 360.0
    _, c4_star, c4_sub, _, _ = _get_star_and_sub_lord(cusp4_lon)
    _, c5_star, c5_sub, _, _ = _get_star_and_sub_lord(cusp5_lon)

    cusp_signs = [int((c % 360.0) / 30.0) % 12 + 1 for c in placidus_cusps]
    planet_sigs: dict[str, set[int]] = {}
    planet_star: dict[str, str] = {}
    planet_sign: dict[str, int] = {}
    for pname in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        lon = raw[pname]["lon"]
        occ_h = _placidus_house(lon)
        s_num = int(lon / 30.0) % 12 + 1
        planet_sign[pname] = s_num
        _, star_l, _, _, _ = _get_star_and_sub_lord(lon)
        planet_star[pname] = star_l
        owned = {
            h + 1
            for h in range(12)
            if SIGN_LORDS[(cusp_signs[h] - 1) % 12] == pname
        }
        if pname in ("Rahu", "Ketu"):
            sl = SIGN_LORDS[(s_num - 1) % 12]
            owned.update(
                h + 1
                for h in range(12)
                if SIGN_LORDS[(cusp_signs[h] - 1) % 12] == sl
            )
        planet_sigs[pname] = {occ_h} | owned

    def _csl_chain(sub_l: str, star_l: str) -> set[int]:
        sigs = set(planet_sigs.get(sub_l, set()))
        s_of_sub = planet_star.get(sub_l)
        if s_of_sub:
            sigs |= planet_sigs.get(s_of_sub, set())
        if star_l:
            sigs |= planet_sigs.get(star_l, set())
        return sigs

    csl_sigs = set(planet_sigs.get(c7_sub, set()))
    star_of_csl = planet_star.get(c7_sub)
    if star_of_csl:
        csl_sigs |= planet_sigs.get(star_of_csl, set())
    all_sigs = sorted(csl_sigs)
    c4_sigs = _csl_chain(c4_sub, c4_star)
    c5_sigs = _csl_chain(c5_sub, c5_star)

    fav_hits = sorted(h for h in (2, 7, 11) if h in csl_sigs)
    love_hits = sorted(h for h in (5, 7, 11) if h in csl_sigs)
    neg_hits = sorted(h for h in (1, 6, 10, 12) if h in csl_sigs)

    if 7 in csl_sigs or (2 in csl_sigs and 11 in csl_sigs):
        band = "mixed" if (len(neg_hits) >= 3 and 7 not in csl_sigs) else "promised"
    elif fav_hits:
        band = "mixed"
    elif neg_hits:
        band = "delayed"
    else:
        band = "mixed"

    if c7_sub == "Venus" or (5 in csl_sigs and (7 in csl_sigs or 11 in csl_sigs)):
        style = _pick(lang, "Love / Self-Choice Affinity (5-7-11)", "প্রেম / নিজের পছন্দে বিবাহ যোগ (৫-৭-১১)", "प्रेम / स्वयं-चयन विवाह योग (5-7-11)")
    else:
        style = _pick(lang, "Traditional / Family-Supported Alliance", "পারিবারিক সম্মতিতে শুভ বিবাহ যোগ", "पारिवारिक सहमति से शुभ विवाह")

    # KP Age Gap rule (KP Hidden Secrets p.49)
    if c7_sub == "Saturn":
        age_gap = _pick(lang, "Larger age difference (7th CSL Saturn)", "বয়সের বড় ব্যবধানের যোগ (৭ম সাব-লর্ড শনি)", "बड़ा आयु अंतर संभावित (7वां उपस्वामी शनि)")
    elif c7_sub in ("Rahu", "Ketu"):
        age_gap = _pick(lang, "Unconventional / inter-background match (7th CSL Rahu/Ketu)", "ভিন্ন সংস্কৃতি/পরিবেশ থেকে সঙ্গী (৭ম সাব-লর্ড রাহু/কেতু)", "अपरंपरागत / भिन्न पृष्ठभूमि योग (7वां उपस्वामी राहु/केतु)")
    else:
        age_gap = _pick(lang, "Normal age difference ~3–4 years", "স্বাভাবিক বয়সের ব্যবধান (~৩–৪ বছর)", "सामान्य आयु अंतर (~3–4 वर्ष)")

    # KP Where / How Partner Meets (p.48)
    meet_parts: list[str] = []
    if 4 in csl_sigs:
        meet_parts.append(_pick(lang, "Same locality/hometown (4th)", "একই শহর বা পরিচিত এলাকা (৪র্থ)", "समान क्षेत्र/निवास से (चौथा भाव)"))
    if 3 in csl_sigs and (c7_sub == "Mercury" or star_of_csl == "Mercury"):
        meet_parts.append(_pick(lang, "Online/matrimonial/media (3rd+Mercury)", "অনলাইন/ম্যাট্রিমনিয়াল/মিডিয়া (৩য়+বুধ)", "ऑनलाइन/मैट्रिमोनियल/मीडिया (तीसरा+बुध)"))
    if 3 in csl_sigs and (c7_sub == "Venus" or star_of_csl == "Venus"):
        meet_parts.append(_pick(lang, "Social circle / marriage event (3rd+Venus)", "সামাজিক বা বিবাহ অনুষ্ঠান (৩য়+শুক্র)", "सामाजिक समारोह / विवाह मंडल (तीसरा+शुक्र)"))
    if 9 in csl_sigs or 12 in csl_sigs:
        meet_parts.append(_pick(lang, "Long-distance / foreign connection (9th/12th)", "দূরবর্তী বা প্রবাসী সংযোগ (৯ম/১২শ)", "दूरस्थ या विदेशी संपर्क (9वां/12वां)"))
    meeting_note = "; ".join(meet_parts) if meet_parts else _pick(lang, "Family / mutual acquaintance network", "পরিবার বা পরিচিতজনদের মাধ্যমে", "परिवार या परिचितों के माध्यम से")

    # KP Working Partner & Profession (4th CSL -> 4, 8, 12) (p.48)
    working_partner = all(h in c4_sigs for h in (4, 8, 12)) or (10 in c4_sigs and 6 in c4_sigs)
    prof_note = _pick(
        lang,
        f"4th CSL {_pl(c4_sub, 'en')} links houses {', '.join(str(x) for x in sorted(c4_sigs))}" + (" — indicates an earning/working spouse." if working_partner else " — domestic & career balance supported."),
        f"৪র্থ সাব-লর্ড {_pl(c4_sub, 'bn')} ({', '.join(str(x) for x in sorted(c4_sigs))} ভাব)" + (" — কর্মজীবী বা উপার্জনশীল জীবনসঙ্গীর যোগ।" if working_partner else " — গৃহ ও কর্মজীবনের সুন্দর ভারসাম্য।"),
        f"चौथा उपस्वामी {_pl(c4_sub, 'hi')} ({', '.join(str(x) for x in sorted(c4_sigs))} भाव)" + (" — कार्यरत/कमाने वाले जीवनसाथी का योग।" if working_partner else " — घर व करियर में संतुलन।"),
    )

    # KP Dual-Sign Second Marriage / Delay / Breakup Guard (p.46-48)
    dual_signs = {3, 6, 9, 12}
    dual_c7 = (planet_sign.get(c7_sub, 1) in dual_signs) or c7_sub == "Mercury" or star_of_csl == "Mercury"
    risk_flags: list[str] = []
    if all(h in csl_sigs for h in (4, 6, 10)):
        risk_flags.append(_pick(lang, "Delay factor (4-6-10)", "বিবাহে বিলম্ব যোগ (৪-৬-১০)", "विलंब कारक (4-6-10)"))
    if 4 in planet_sigs.get(star_of_csl or "", set()):
        risk_flags.append(_pick(lang, "Pre-marriage proposal hesitation (4th in star)", "বিয়ের আগে প্রস্তাব বা সম্পর্কে দ্বিধা (নক্ষত্রে ৪র্থ)", "विवाह पूर्व अड़चन सतर्कता (नक्षत्र में चौथा)"))
    if all(h in c5_sigs for h in (6, 12)):
        risk_flags.append(_pick(lang, "5th CSL 6-12 romance test", "প্রেম সম্পর্কে ধৈর্যের পরীক্ষা (৫ম সাব-লর্ড ৬-১২)", "प्रेम संबंध परीक्षा (पांचवाँ उपस्वामी 6-12)"))
    if dual_c7 and all(h in csl_sigs for h in (6, 10, 12)):
        risk_flags.append(_pick(lang, "Dual-sign/Mercury + 6-10-12: careful counseling", "দ্বৈত/বুধ + ৬-১০-১২: পারস্পরিক বোঝাপড়া জরুরি", "द्विस्वभाव/बुध + 6-10-12: परामर्श आवश्यक"))

    verdict = {
        "promised": _pick(
            lang,
            f"7th Sub-Lord {_pl(c7_sub, 'en')} strongly promises marriage via houses {', '.join(str(x) for x in all_sigs)}.",
            f"৭ম কাস্পাল সাব-লর্ড {_pl(c7_sub, 'bn')} ({', '.join(str(x) for x in all_sigs)} ভাব সক্রিয়) — দৃঢ় বিবাহ প্রমিস নির্দেশ করে।",
            f"7वां कस्पल सब-लॉर्ड {_pl(c7_sub, 'hi')} ({', '.join(str(x) for x in all_sigs)} भाव सक्रिय) — प्रबल विवाह प्रॉमिस दर्शाता है।",
        ),
        "mixed": _pick(
            lang,
            f"7th Sub-Lord {_pl(c7_sub, 'en')} links houses {', '.join(str(x) for x in all_sigs)}; marriage occurs with conscious timing and adjustment.",
            f"৭ম সাব-লর্ড {_pl(c7_sub, 'bn')} ({', '.join(str(x) for x in all_sigs)} ভাব) — মিশ্র যোগ, সঠিক দশা ও সমঝোতায় শুভ ফল দেয়।",
            f"7वां सब-लॉर्ड {_pl(c7_sub, 'hi')} ({', '.join(str(x) for x in all_sigs)} भाव) — मिश्रित संकेत, सही दशा में शुभ फल देता है।",
        ),
        "delayed": _pick(
            lang,
            f"7th Sub-Lord {_pl(c7_sub, 'en')} leans toward houses {', '.join(str(x) for x in neg_hits)}; delay or clear expectation alignment advised.",
            f"৭ম সাব-লর্ড {_pl(c7_sub, 'bn')} ({', '.join(str(x) for x in neg_hits)} ভাব প্রাধান্য) — বিবাহে বিলম্ব বা স্বচ্ছ বোঝাপড়া প্রয়োজন।",
            f"7वां सब-लॉर्ड {_pl(c7_sub, 'hi')} ({', '.join(str(x) for x in neg_hits)} भाव प्रमुख) — विलंब व स्पष्ट संवाद आवश्यक।",
        ),
    }[band]

    star_is_retro = bool(raw.get(star_of_csl or "", {}).get("is_retro"))
    if 2 in csl_sigs and 11 in csl_sigs and not star_is_retro:
        reunion_note = _pick(
            lang,
            "Strong stability & patch-up potential (7th CSL activates 2 & 11; star lord direct).",
            "দাম্পত্য স্থায়িত্ব ও পুনর্মিলন শক্তি প্রবল (৭ম সাব-লর্ড ২ ও ১১ ভাব সক্রিয়, নক্ষত্রপতি মার্গী)।",
            "दांपत्य स्थायित्व व सुलह योग प्रबल (7वां उपस्वामी 2 व 11 भाव सक्रिय, नक्षत्र स्वामी मार्गी)।",
        )
    elif star_is_retro and (6 in csl_sigs or 12 in csl_sigs):
        reunion_note = _pick(
            lang,
            "7th CSL is in star of a retrograde planet — conscious patience prevents unresolved separation triggers.",
            "৭ম সাব-লর্ড বক্রী গ্রহের নক্ষত্রে — ভুল বোঝাবুঝি দ্রুত মিটিয়ে নেওয়াই স্থায়িত্বের চাবিকাঠি।",
            "7वां उपस्वामी वक्री ग्रह के नक्षत्र में है — संवाद व धैर्य से अलगाव टालें।",
        )
    else:
        reunion_note = _pick(
            lang,
            "Steady marital continuity supported through 2-7-11 dasha periods.",
            "২-৭-১১ দশা সময়ে সম্পর্ক স্থায়ী ও মজবুত থাকে।",
            "2-7-11 दशा अवधियों में वैवाहिक निरंतरता बनी रहती है।",
        )

    return {
        "cusp7_sign": _sign_name(cusp_signs[6], lang),
        "cusp7_star_lord": _pl(c7_star, lang),
        "cusp7_sub_lord": _pl(c7_sub, lang),
        "signified_houses": all_sigs,
        "favorable_houses": fav_hits,
        "love_houses": love_hits,
        "caution_houses": neg_hits,
        "promise_band": band,
        "marriage_style": style,
        "age_difference_note": age_gap,
        "meeting_channel_note": meeting_note,
        "partner_profession_note": prof_note,
        "risk_flags": risk_flags,
        "reunion_stability_note": reunion_note,
        "verdict": verdict,
    }


def _d9_jaimini_synastry(boy_data: dict[str, Any], girl_data: dict[str, Any], lang: str) -> dict[str, Any]:
    b_raw = boy_data["raw_planets"]
    g_raw = girl_data["raw_planets"]

    # D1 Lagna-to-Lagna relationship
    b_asc = boy_data["asc_sign_idx"] + 1
    g_asc = girl_data["asc_sign_idx"] + 1
    lagna_dist = _dist(b_asc, g_asc)
    lagna_good = lagna_dist in (1, 3, 5, 7, 9, 11)

    # Jaimini Darakaraka (lowest degree within sign among 7 planets Sun..Saturn)
    def _darakaraka(raw: dict[str, dict[str, Any]]) -> tuple[str, int, float]:
        best_p, best_deg, best_sign = "Venus", 99.0, 1
        for pname in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"):
            lon = raw[pname]["lon"]
            deg = lon % 30.0
            if deg < best_deg:
                best_deg = deg
                best_p = pname
                best_sign = int(lon / 30.0) % 12 + 1
        return best_p, best_sign, round(best_deg, 2)

    # Jaimini Upapada Lagna (UL): 12th sign, its lord's placement -> count same steps forward
    def _upapada_sign(raw: dict[str, dict[str, Any]], asc_sign: int) -> int:
        s12 = ((asc_sign - 1 + 11) % 12) + 1
        lord12 = SIGN_LORDS[(s12 - 1) % 12]
        lord12_sign = int(raw[lord12]["lon"] / 30.0) % 12 + 1
        steps = (lord12_sign - s12) % 12
        if steps in (0, 6):
            # Standard Jaimini exception when 12th lord is in 1st/7th from 12th
            return ((lord12_sign - 1 + 9) % 12) + 1
        return ((lord12_sign - 1 + steps) % 12) + 1

    b_dk, b_dk_sign, b_dk_deg = _darakaraka(b_raw)
    g_dk, g_dk_sign, g_dk_deg = _darakaraka(g_raw)
    b_ul = _upapada_sign(b_raw, b_asc)
    g_ul = _upapada_sign(g_raw, g_asc)

    # Navamsa (D9) Venus & Mars cross-chart aspect + D9 7th Lord strength
    b_d9_asc = int(b_raw["Asc"]["lon"] / (360.0 / 108.0)) % 12 + 1
    g_d9_asc = int(g_raw["Asc"]["lon"] / (360.0 / 108.0)) % 12 + 1
    b_d9_7_sign = ((b_d9_asc - 1 + 6) % 12) + 1
    g_d9_7_sign = ((g_d9_asc - 1 + 6) % 12) + 1
    b_d9_7_lord = SIGN_LORDS[(b_d9_7_sign - 1) % 12]
    g_d9_7_lord = SIGN_LORDS[(g_d9_7_sign - 1) % 12]
    b_d9_7_lord_sign = int(b_raw[b_d9_7_lord]["lon"] / (360.0 / 108.0)) % 12 + 1
    g_d9_7_lord_sign = int(g_raw[g_d9_7_lord]["lon"] / (360.0 / 108.0)) % 12 + 1
    b_d9_7_lord_h = _dist(b_d9_asc, b_d9_7_lord_sign)
    g_d9_7_lord_h = _dist(g_d9_asc, g_d9_7_lord_sign)
    d9_7_lord_good = b_d9_7_lord_h not in (6, 8, 12) and g_d9_7_lord_h not in (6, 8, 12)

    b_d9_ven = int(b_raw["Venus"]["lon"] / (360.0 / 108.0)) % 12 + 1
    g_d9_mar = int(g_raw["Mars"]["lon"] / (360.0 / 108.0)) % 12 + 1
    d9_dist = _dist(b_d9_ven, g_d9_mar)
    d9_good = d9_dist in (1, 5, 7, 9, 3, 11)

    ul_cross_good = _dist(b_ul, g_asc) in (1, 5, 7, 9) or _dist(g_ul, b_asc) in (1, 5, 7, 9) or _dist(b_ul, g_ul) in (1, 5, 7, 9)
    dk_cross_good = _dist(b_dk_sign, g_dk_sign) in (1, 5, 7, 9, 3, 11)
    g_moo_s = boy_data["rashi_idx"] + 1
    b_moo_s = girl_data["rashi_idx"] + 1
    groom_dk_bride_link = _dist(b_dk_sign, g_asc) in (1, 5, 7, 9) or _dist(b_dk_sign, b_moo_s) in (1, 5, 7, 9)
    bride_dk_groom_link = _dist(g_dk_sign, b_asc) in (1, 5, 7, 9) or _dist(g_dk_sign, g_moo_s) in (1, 5, 7, 9)

    score = (
        40
        + (16 if lagna_good else 0)
        + (14 if d9_good else 4)
        + (10 if d9_7_lord_good else 0)
        + (8 if ul_cross_good else 0)
        + (6 if dk_cross_good else 0)
        + (6 if (groom_dk_bride_link or bride_dk_groom_link) else 0)
    )

    return {
        "score": min(98, score),
        "d1_lagna_distance": lagna_dist,
        "lagna_synastry_note": _pick(
            lang,
            f"Groom Lagna {_sign_name(b_asc, 'en')} & Bride Lagna {_sign_name(g_asc, 'en')} sit at {_ord(lagna_dist, 'en')} axis ({'Harmonious' if lagna_good else 'Effort-based'} lifestyle alignment).",
            f"বরের লগ্ন ({_sign_name(b_asc, 'bn')}) ও কনের লগ্ন ({_sign_name(g_asc, 'bn')}) পরস্পর {_ord(lagna_dist, 'bn')} স্থানে — {'জীবনধারায় চমৎকার ছন্দ' if lagna_good else 'দৈনন্দিন অভ্যাস মানিয়ে নিতে হবে'}।",
            f"वर लग्न ({_sign_name(b_asc, 'hi')}) व वधू लग्न ({_sign_name(g_asc, 'hi')}) {_ord(lagna_dist, 'hi')} अक्ष में हैं — {'जीवनशैली में उत्तम तालमेल' if lagna_good else 'दिनचर्या में सामंजस्य रखें'}।",
        ),
        "groom_darakaraka": f"{_pl(b_dk, lang)} ({_sign_name(b_dk_sign, lang)}, {b_dk_deg}°)",
        "bride_darakaraka": f"{_pl(g_dk, lang)} ({_sign_name(g_dk_sign, lang)}, {g_dk_deg}°)",
        "groom_upapada": _sign_name(b_ul, lang),
        "bride_upapada": _sign_name(g_ul, lang),
        "groom_d9_7th_lord": f"{_pl(b_d9_7_lord, lang)} ({_ord(b_d9_7_lord_h, lang)} {_pick(lang, 'house', 'ভাব', 'भाव')}, {_sign_name(b_d9_7_lord_sign, lang)})",
        "bride_d9_7th_lord": f"{_pl(g_d9_7_lord, lang)} ({_ord(g_d9_7_lord_h, lang)} {_pick(lang, 'house', 'ভাব', 'भाव')}, {_sign_name(g_d9_7_lord_sign, lang)})",
        "dk_partner_sync": _pick(
            lang,
            f"Darakaraka ↔ Partner Lagna/Moon sync: {'Active Karmic Trine/1-7' if (groom_dk_bride_link and bride_dk_groom_link) else ('Partial Bond' if (groom_dk_bride_link or bride_dk_groom_link) else 'Independent Paths')}.",
            f"দারকারক ↔ জীবনসঙ্গীর লগ্ন/চন্দ্র: {'দৃঢ় কর্মিক ১-৫-৯/৭ সংযোগ' if (groom_dk_bride_link and bride_dk_groom_link) else ('আংশিক অনুকূল সংযোগ' if (groom_dk_bride_link or bride_dk_groom_link) else 'স্বতন্ত্র জীবনধারা')}।",
            f"दारकारक ↔ साथी लग्न/चंद्र: {'प्रबल कर्मिक 1-5-9/7 योग' if (groom_dk_bride_link and bride_dk_groom_link) else ('आंशिक अनुकूल योग' if (groom_dk_bride_link or bride_dk_groom_link) else 'स्वतंत्र पथ')}।",
        ),
        "ul_cross_good": ul_cross_good,
        "d9_venus_mars_distance": d9_dist,
        "d9_note": _pick(
            lang,
            f"Navamsa (D9) 7th lords in the {_ord(b_d9_7_lord_h, 'en')} (groom) and {_ord(g_d9_7_lord_h, 'en')} (bride) house; Groom Venus ({_sign_name(b_d9_ven, 'en')}) & Bride Mars ({_sign_name(g_d9_mar, 'en')}) at {_ord(d9_dist, 'en')} axis ({'supportive' if d9_good else 'needs warmth'}).",
            f"নবাংশ (D9) ৭ম পতি {_ord(b_d9_7_lord_h, 'bn')} (বর) ও {_ord(g_d9_7_lord_h, 'bn')} (কনে) ভাবে; বরের শুক্র ({_sign_name(b_d9_ven, 'bn')}) ও কনের মঙ্গল ({_sign_name(g_d9_mar, 'bn')}) {_ord(d9_dist, 'bn')} স্থানে ({'আত্মিক সামঞ্জস্য শুভ' if d9_good else 'আন্তরিকতা জরুরি'})।",
            f"नवांश (D9) 7वें स्वामी {_ord(b_d9_7_lord_h, 'hi')} (वर) व {_ord(g_d9_7_lord_h, 'hi')} (वधू) भाव में; वर शुक्र ({_sign_name(b_d9_ven, 'hi')}) व वधू मंगल ({_sign_name(g_d9_mar, 'hi')}) {_ord(d9_dist, 'hi')} अक्ष में ({'आंतरिक सामंजस्य शुभ' if d9_good else 'संवाद बनाए रखें'})।",
        ),
    }


def _siddh_marriage_sutras(
    boy_data: dict[str, Any],
    girl_data: dict[str, Any],
    groom_input: Any,
    bride_input: Any,
    lang: str,
) -> dict[str, Any]:
    from app.services.astrology.siddh_sutras import evaluate_kundli_siddh_sutras

    rel_keywords = (
        "spouse",
        "marriage",
        "partner",
        "mother_love",
        "7th",
        "ketu",
        "wife",
        "husband",
        "in-law",
        "family",
    )

    def _filter(data: dict[str, Any], p_in: Any, gender: str) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
        res = evaluate_kundli_siddh_sutras(
            d1_asc_sign=data["quad_charts"].d1_asc_sign,
            d1_planets=data["quad_charts"].d1_planets,
            gender=gender,
            language=lang,
            birth_hour=getattr(p_in, "hour", None),
            native_name=p_in.name,
        )
        matched: list[dict[str, str]] = []
        for s in res.get("sutras") or []:
            sid = str(s.get("id") or "").lower()
            if any(k in sid for k in rel_keywords) or sid.startswith("lagna_"):
                matched.append(
                    {
                        "title": str(s.get("title") or ""),
                        "description": str(s.get("description") or ""),
                        "rule_ref": str(s.get("rule_ref") or ""),
                    }
                )
        vastu_items: list[dict[str, str]] = []
        for v in (res.get("astro_vastu") or []) + (res.get("remedies") or []):
            vastu_items.append(
                {
                    "title": str(v.get("title") or ""),
                    "description": str(v.get("description") or ""),
                    "rule_ref": str(v.get("rule_ref") or ""),
                }
            )
        return matched, vastu_items

    g_s, g_v = _filter(boy_data, groom_input, "male")
    b_s, b_v = _filter(girl_data, bride_input, "female")
    seen_v: set[str] = set()
    joint_vastu: list[dict[str, str]] = []
    for it in g_v + b_v:
        t = it["title"]
        if t and t not in seen_v:
            seen_v.add(t)
            joint_vastu.append(it)

    return {
        "groom_sutras": g_s,
        "bride_sutras": b_s,
        "astro_vastu_remedies": joint_vastu,
    }


def _lal_kitab_couple(boy_data: dict[str, Any], girl_data: dict[str, Any], lang: str) -> dict[str, Any]:
    from app.services.astrology.lal_kitab_engine import chart_kinds, debts, dormancy

    def _houses_map(data: dict[str, Any]) -> dict[str, int]:
        out: dict[str, int] = {}
        for cp in data["quad_charts"].d1_planets:
            if cp.name != "Asc":
                out[cp.name.lower()] = int(cp.house_num)
        return out

    b_h = _houses_map(boy_data)
    g_h = _houses_map(girl_data)
    b_debts = debts(b_h, lang)
    g_debts = debts(g_h, lang)
    b_kinds = chart_kinds(b_h, lang)
    g_kinds = chart_kinds(g_h, lang)
    b_ven_sleep = dormancy("venus", b_h).get("status") == "sleeping"
    g_ven_sleep = dormancy("venus", g_h).get("status") == "sleeping"

    key_remedies: list[str] = []
    for d in b_debts + g_debts:
        rem = str(d.get("remedy") or "").strip()
        if rem and rem not in key_remedies:
            key_remedies.append(rem)

    stri_putra_flags: list[str] = []
    for role_lbl, d_list in ((_pick(lang, "Groom", "বর", "वर"), b_debts), (_pick(lang, "Bride", "কনে", "वधू"), g_debts)):
        for d in d_list:
            did = str(d.get("id") or "").lower()
            if did in ("stri", "putra", "matri", "pitri"):
                stri_putra_flags.append(f"{role_lbl}: {d['name']}")

    # 7th house state
    b_7 = [k.title() for k, v in b_h.items() if v == 7]
    g_7 = [k.title() for k, v in g_h.items() if v == 7]
    sleep_flag = (
        _pick(lang, "Venus awakened by spouse link or house-7 care advised.", "শুক্র/৭ম ভাব জাগ্রত রাখতে উপায় শুভ।", "शुक्र/सप्तम भाव जागरण उपाय लाभकारी।")
        if (b_ven_sleep or g_ven_sleep)
        else _pick(lang, "Venus & 7th house remain actively supported.", "উভয়ের শুক্র ও ৭ম ভাব সক্রিয়।", "दोनों के शुक्र व सप्तम भाव सक्रिय हैं।")
    )
    sleeping_7th_note = _pick(
        lang,
        f"7th house — Groom: {', '.join(_pl(x, 'en') for x in b_7) or 'empty (asleep)'}; Bride: {', '.join(_pl(x, 'en') for x in g_7) or 'empty (asleep)'}. {sleep_flag}",
        f"৭ম ভাব — বর: {', '.join(_pl(x, 'bn') for x in b_7) or 'খালি (সুপ্ত ৭ম ভাব)'}; কনে: {', '.join(_pl(x, 'bn') for x in g_7) or 'খালি (সুপ্ত ৭ম ভাব)'}। {sleep_flag}",
        f"7वाँ भाव — वर: {', '.join(_pl(x, 'hi') for x in b_7) or 'रिक्त (सुप्त सप्तम)'}; वधू: {', '.join(_pl(x, 'hi') for x in g_7) or 'रिक्त (सुप्त सप्तम)'}। {sleep_flag}",
    )

    return {
        "groom_debts": [{"name": d["name"], "remedy": d["remedy"], "source": d["source"]} for d in b_debts],
        "bride_debts": [{"name": d["name"], "remedy": d["remedy"], "source": d["source"]} for d in g_debts],
        "groom_chart_kinds": [str(k.get("name") or "") for k in b_kinds],
        "bride_chart_kinds": [str(k.get("name") or "") for k in g_kinds],
        "stri_or_putra_rin": stri_putra_flags,
        "seventh_house_note": sleeping_7th_note,
        "couple_remedies": key_remedies,
    }


def _numerology_synastry(groom_input: Any, bride_input: Any, lang: str) -> dict[str, Any]:
    from app.services.astrology.numerology_engine import (
        FRIENDSHIP_TABLE,
        calculate_bhagyank,
        calculate_mulank,
        calculate_name_numerology,
    )

    g_dob = f"{groom_input.year:04d}-{groom_input.month:02d}-{groom_input.day:02d}"
    b_dob = f"{bride_input.year:04d}-{bride_input.month:02d}-{bride_input.day:02d}"

    gm = calculate_mulank(groom_input.day)
    gb = calculate_bhagyank(g_dob)
    bm = calculate_mulank(bride_input.day)
    bb = calculate_bhagyank(b_dob)

    def _name_number(name: str | None, fallback: str, m: int, b: int) -> int:
        try:
            return calculate_name_numerology(name or fallback, m, b, language=lang).single_number
        except ValueError:  # a name with no letter we can read
            return calculate_name_numerology(fallback, m, b, language=lang).single_number

    gn = _name_number(groom_input.name, "Groom", gm, gb)
    bn = _name_number(bride_input.name, "Bride", bm, bb)

    def _pair_score(a: int, b: int) -> tuple[int, str]:
        if a == b:
            return 90, _pick(lang, "Same Root (Strong Resonance)", "সমান সংখ্যা (সহজ মেলবন্ধন)", "समान अंक (प्रबल तालमेल)")
        tbl = FRIENDSHIP_TABLE.get(a, {})
        if b in tbl.get("friends", []):
            return 88, _pick(lang, "Friendly (Supportive)", "মিত্র (সহায়ক)", "मित्र (सहायक)")
        if b in tbl.get("enemies", []):
            return 45, _pick(lang, "Challenging (Conscious Patience)", "শত্রু (ধৈর্য প্রয়োজন)", "शत्रु (धैर्य अपेक्षित)")
        return 70, _pick(lang, "Neutral (Balanced)", "সম (ভারসাম্যপূর্ণ)", "सम (संतुलित)")

    m_sc, m_lbl = _pair_score(gm, bm)
    b_sc, b_lbl = _pair_score(gb, bb)
    n_sc, n_lbl = _pair_score(gn, bn)
    overall = int(round(m_sc * 0.45 + b_sc * 0.35 + n_sc * 0.20))

    return {
        "groom_mulank": gm,
        "groom_bhagyank": gb,
        "groom_name_number": gn,
        "bride_mulank": bm,
        "bride_bhagyank": bb,
        "bride_name_number": bn,
        "mulank_relation": m_lbl,
        "bhagyank_relation": b_lbl,
        "name_relation": n_lbl,
        "compatibility_score": overall,
    }


def build_couple_advanced_synastry(
    *,
    boy_data: dict[str, Any],
    girl_data: dict[str, Any],
    groom_input: Any,
    bride_input: Any,
    boy_placidus_cusps: list[float],
    girl_placidus_cusps: list[float],
    lang: str = "en",
) -> dict[str, Any]:
    """Assemble full multi-canon synastry bundle safely."""
    out: dict[str, Any] = {}
    try:
        out["bnn"] = _bnn_couple_synastry(boy_data, girl_data, groom_input, bride_input, lang)
    except Exception:
        out["bnn"] = None

    try:
        out["kp"] = {
            "groom": _kp_person_marriage(boy_data, boy_placidus_cusps, lang),
            "bride": _kp_person_marriage(girl_data, girl_placidus_cusps, lang),
        }
    except Exception:
        out["kp"] = None

    try:
        out["d9_jaimini"] = _d9_jaimini_synastry(boy_data, girl_data, lang)
    except Exception:
        out["d9_jaimini"] = None

    try:
        out["siddh_sutras"] = _siddh_marriage_sutras(boy_data, girl_data, groom_input, bride_input, lang)
    except Exception:
        out["siddh_sutras"] = None

    try:
        out["lal_kitab"] = _lal_kitab_couple(boy_data, girl_data, lang)
    except Exception:
        out["lal_kitab"] = None

    try:
        out["numerology"] = _numerology_synastry(groom_input, bride_input, lang)
    except Exception:
        out["numerology"] = None

    return out
