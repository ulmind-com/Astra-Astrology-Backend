"""Vedic Festival, Vrat, Ekadashi & Eclipse Calendar Service.

Calculates authentic Drik-Panchang Vedic festivals, all 24 Ekadashis (with
next-day Dwadashi Parana windows), 24 Pradosh Vrats, 12 Sankashti Chaturthis
(with Moonrise), 12 Solar Sankrantis, Purnima/Amavasya, and Solar/Lunar Eclipses
dynamically using the NASA JPL DE440 ephemeris.

Supports custom City / Latitude / Longitude / Timezone, all 6 Sidereal Ayanamsas,
and Amanta vs. Purnimanta lunar-month traditions with full Adhika Masa handling
and Siddh Jyotish Sutra / Lal Kitab remedies.
"""

from __future__ import annotations

import contextlib
import functools
import re
from datetime import UTC, date, datetime, timedelta, timezone, tzinfo
from typing import Any, Literal, NamedTuple
from zoneinfo import ZoneInfo

from app.schemas.astrology import (
    FestivalCalendarResponse,
    FestivalEclipse,
    FestivalItem,
    FestivalTime,
)
from app.services.astrology.calculator import _require_swisseph
from app.services.astrology.eclipses import Eclipse, lunar_eclipse_near, solar_eclipse_near
from app.services.astrology.ephemeris import current_sid_mode, swe

Lang = Literal["en", "bn", "hi"]

DAY_NAMES = [
    {"en": "Monday", "bn": "সোমবার", "hi": "सोमवार"},
    {"en": "Tuesday", "bn": "মঙ্গলবার", "hi": "मंगलवार"},
    {"en": "Wednesday", "bn": "বুধবার", "hi": "बुधवार"},
    {"en": "Thursday", "bn": "বৃহস্পতিবার", "hi": "गुरुवार"},
    {"en": "Friday", "bn": "শুক্রবার", "hi": "शुक्रवार"},
    {"en": "Saturday", "bn": "শনিবার", "hi": "शनिवार"},
    {"en": "Sunday", "bn": "রবিবার", "hi": "रविवार"},
]

MONTH_NAMES_EN = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
BN_MONTHS = [
    "", "জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন",
    "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর",
]
HI_MONTHS = [
    "", "जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून",
    "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर",
]

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
HI_DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")

# Amanta Lunar Month Names (0=Chaitra..11=Phalguna)
HINDU_MONTHS: list[dict[str, str]] = [
    {"en": "Chaitra", "bn": "চৈত্র", "hi": "चैत्र"},
    {"en": "Vaishakha", "bn": "বৈশাখ", "hi": "वैशाख"},
    {"en": "Jyeshtha", "bn": "জ্যৈষ্ঠ", "hi": "ज्येष्ठ"},
    {"en": "Ashadha", "bn": "আষাঢ়", "hi": "आषाढ़"},
    {"en": "Shravana", "bn": "শ্রাবণ", "hi": "श्रावण"},
    {"en": "Bhadrapada", "bn": "ভাদ্র", "hi": "भाद्रपद"},
    {"en": "Ashvina", "bn": "আশ্বিন", "hi": "अश्विन"},
    {"en": "Kartika", "bn": "কার্তিক", "hi": "कार्तिक"},
    {"en": "Margashirsha", "bn": "অগ্রহায়ণ", "hi": "मार्गशीर्ष"},
    {"en": "Pausha", "bn": "পৌষ", "hi": "पौष"},
    {"en": "Magha", "bn": "মাঘ", "hi": "माघ"},
    {"en": "Phalguna", "bn": "ফাল্গুন", "hi": "फाल्गुन"},
]

SANKRANTI_RASHI_INFO: list[tuple[str, str, str, str, str, str]] = [
    ("Mesha Sankranti", "মেষ সংক্রান্তি", "मेष संक्रांति", "Aries (Mesha)", "মেষ রাশি", "मेष राशि"),
    ("Vrishabha Sankranti", "বৃষ সংক্রান্তি", "वृषभ संक्रांति", "Taurus (Vrishabha)", "বৃষ রাশি", "वृषभ राशि"),
    ("Mithuna Sankranti (Raja)", "মিথুন সংক্রান্তি (রজঃ)", "मिथुन संक्रांति", "Gemini (Mithuna)", "মিথুন রাশি", "मिथुन राशि"),
    ("Karka Sankranti (Dakshinayan)", "কর্কট সংক্রান্তি (দক্ষিণায়ন)", "कर्क संक्रांति (दक्षिणायन)", "Cancer (Karka)", "কর্কট রাশি", "कर्क राशि"),
    ("Simha Sankranti", "সিংহ সংক্রান্তি", "सिंह संक्रांति", "Leo (Simha)", "সিংহ রাশি", "सिंह राशि"),
    ("Kanya Sankranti (Vishwakarma)", "কন্যা সংক্রান্তি (বিশ্বকর্মা)", "कन्या संक्रांति (विश्वकर्मा)", "Virgo (Kanya)", "কন্যা রাশি", "कन्या राशि"),
    ("Tula Sankranti", "তুলা সংক্রান্তি", "तुला संक्रांति", "Libra (Tula)", "তুला রাশি", "तुला राशि"),
    ("Vrishchika Sankranti", "বৃশ্চিক সংক্রান্তি", "वृश्चिक संक्रांति", "Scorpio (Vrishchika)", "বৃশ্চিক রাশি", "वृश्चिक राशि"),
    ("Dhanu Sankranti", "ধনু সংক্রান্তি", "धनु संक्रांति", "Sagittarius (Dhanu)", "ধনু রাশি", "धनु राशि"),
    ("Makara Sankranti (Uttarayan)", "মকর সংক্রান্তি (উত্তরায়ণ)", "मकर संक्रांति (उत्तरायण)", "Capricorn (Makara)", "মকর রাশি", "मकर राशि"),
    ("Kumbha Sankranti", "কুম্ভ সংক্রান্তি", "कुंभ संक्रांति", "Aquarius (Kumbha)", "কুম্ভ রাশি", "कुंभ राशि"),
    ("Meena Sankranti", "মীন সংক্রান্তি", "मीन संक्रांति", "Pisces (Meena)", "मीन রাশি", "मीन राशि"),
]

NAKSHATRAS_TRI: list[tuple[str, str, str]] = [
    ("Ashwini", "অশ্বিনী", "अश्विनी"), ("Bharani", "ভরণী", "भरणी"),
    ("Krittika", "কৃত্তিকা", "कृत्तिका"), ("Rohini", "রোহিণী", "रोहिणी"),
    ("Mrigashira", "মৃগশিরা", "मृगशिरा"), ("Ardra", "আর্দ্রা", "आर्द्रा"),
    ("Punarvasu", "পুনর্বসু", "पुनर्वसु"), ("Pushya", "পুষ্যা", "पुष्य"),
    ("Ashlesha", "অশ্লেষা", "आश्लेषा"), ("Magha", "মঘা", "मघा"),
    ("Purva Phalguni", "পূর্বফল্গুনী", "पूर्व फाल्गुनी"), ("Uttara Phalguni", "উত্তরফল্গুনী", "उत्तर फाल्गुनी"),
    ("Hasta", "হস্তা", "हस्त"), ("Chitra", "চিত্রা", "चित्रा"),
    ("Swati", "স্বাতী", "स्वाति"), ("Vishakha", "বিশাখা", "विशाखा"),
    ("Anuradha", "অনুরাধা", "अनुराधा"), ("Jyeshtha", "জ্যেষ্ঠা", "ज्येष्ठा"),
    ("Mula", "মূলা", "मूल"), ("Purva Ashadha", "পূর্বাষাঢ়া", "पूर्वाषाढ़ा"),
    ("Uttara Ashadha", "উত্তরাষাঢ়া", "उत्तराषाढ़ा"), ("Shravana", "শ্রবণা", "श्रवण"),
    ("Dhanishta", "ধনিষ্ঠা", "धनिष्ठा"), ("Shatabhisha", "শতভিষা", "शतभिषा"),
    ("Purva Bhadrapada", "পূর্বভাদ্রপদ", "पूर्वभाद्रपद"), ("Uttara Bhadrapada", "উত্তরভাদ্রপদ", "उत्तरभाद्रपद"),
    ("Revati", "রেবতী", "रेवती"),
]

TITHI_NAMES_15: list[tuple[str, str, str]] = [
    ("Pratipada", "প্রতিপদ", "प्रतिपदा"), ("Dwitiya", "দ্বিতীয়া", "द्वितीया"),
    ("Tritiya", "তৃতীয়া", "तृतीया"), ("Chaturthi", "চতুর্থী", "चतुर्थी"),
    ("Panchami", "পঞ্চমী", "पंचमी"), ("Shashthi", "ষষ্ঠী", "षष्ठी"),
    ("Saptami", "সপ্তমী", "सप्तमी"), ("Ashtami", "অষ্টমী", "अष्टमी"),
    ("Navami", "নবমী", "नवमी"), ("Dashami", "দশমী", "दशमी"),
    ("Ekadashi", "একাদশী", "एकादशी"), ("Dwadashi", "দ্বাদশী", "द्वादशी"),
    ("Trayodashi", "ত্রয়োদশী", "त्रयोदशी"), ("Chaturdashi", "চতুর্দশী", "चतुर्दशी"),
    ("Purnima", "পূর্ণিমা", "पूर्णिमा"),
]

_SIDM_MAP = {
    "lahiri": swe.SIDM_LAHIRI,
    "krishnamurti": swe.SIDM_KRISHNAMURTI,
    "kp": swe.SIDM_KRISHNAMURTI,  # the website sends this name
    "raman": swe.SIDM_RAMAN,
    "bv_raman": swe.SIDM_RAMAN,
    "yukteshwar": getattr(swe, "SIDM_YUKTESHWAR", swe.SIDM_KRISHNAMURTI),
    "suryasiddhanta": getattr(swe, "SIDM_SURYASIDDHANTA", swe.SIDM_KRISHNAMURTI),
    "true_pushya": swe.SIDM_TRUE_PUSHYA,
}


@contextlib.contextmanager
def _ayanamsa_guard(ayanamsa: str = "lahiri"):
    _require_swisseph()
    prev_mode = current_sid_mode()[0]
    mode = _SIDM_MAP.get((ayanamsa or "lahiri").lower(), swe.SIDM_LAHIRI)
    swe.set_sid_mode(mode)
    try:
        yield
    finally:
        with contextlib.suppress(Exception):
            swe.set_sid_mode(prev_mode)


def _to_bn(s: str) -> str:
    return s.translate(BN_DIGITS)


def _to_hi(s: str) -> str:
    return s.translate(HI_DIGITS)


def format_localized_date(d: date) -> dict[str, str]:
    en_str = f"{MONTH_NAMES_EN[d.month]} {d.day}, {d.year}"
    bn_str = f"{_to_bn(str(d.day))} {BN_MONTHS[d.month]}, {_to_bn(str(d.year))}"
    hi_str = f"{_to_hi(str(d.day))} {HI_MONTHS[d.month]} {_to_hi(str(d.year))}"
    return {"en": en_str, "bn": bn_str, "hi": hi_str}


def format_day_of_week(d: date) -> dict[str, str]:
    return DAY_NAMES[d.weekday()]


_FIXED_OFFSET = re.compile(r"UTC([+-])(\d{2}):(\d{2})")


def offset_zone_name(hours: float) -> str:
    """A name `_zone` can read back, for a caller that knows only the hours from UTC."""
    minutes = round(abs(hours) * 60)
    return f"UTC{'-' if hours < 0 else '+'}{minutes // 60:02d}:{minutes % 60:02d}"


def _zone(name: str) -> tuple[tzinfo, str]:
    """The time zone for "Asia/Kolkata" or "UTC+05:30", and its name. India when it is unknown."""
    fixed = _FIXED_OFFSET.fullmatch(name or "")
    if fixed:
        away = timedelta(hours=int(fixed[2]), minutes=int(fixed[3]))
        return timezone(-away if fixed[1] == "-" else away), name
    try:
        return ZoneInfo(name), name
    except Exception:
        return ZoneInfo("Asia/Kolkata"), "Asia/Kolkata"


def _jd_to_local_dt(jd: float, tz: tzinfo) -> datetime:
    y, m, d, h = swe.revjul(jd)
    utc_dt = datetime(y, m, d, tzinfo=UTC) + timedelta(hours=h)
    return utc_dt.astimezone(tz)


def _fmt_clock(jd: float, tz: tzinfo, *, next_day_note: bool = False) -> str:
    dt = _jd_to_local_dt(jd, tz) + timedelta(seconds=30)  # nearest minute, like the Panchang
    s = dt.strftime("%I:%M %p").lstrip("0")
    return f"{s} (+1d)" if next_day_note else s


def _fmt_span(jd_a: float, jd_b: float, tz: tzinfo) -> str:
    near = timedelta(seconds=30)  # nearest minute, like `_fmt_clock`
    da = _jd_to_local_dt(jd_a, tz) + near
    db = _jd_to_local_dt(jd_b, tz) + near
    sa = da.strftime("%I:%M %p").lstrip("0")
    sb = db.strftime("%I:%M %p").lstrip("0")
    if db.date() > da.date():
        return f"{sa} – {sb} (+1d)"
    return f"{sa} – {sb}"


def _iso(jd: float, tz: tzinfo) -> str:
    dt = _jd_to_local_dt(jd, tz) + timedelta(seconds=30)  # nearest minute, like `_fmt_clock`
    return dt.replace(second=0, microsecond=0).isoformat()


def _time(tid: str, tz: tzinfo, start: float, end: float | None = None) -> FestivalTime:
    return FestivalTime(
        id=tid,  # type: ignore[arg-type]
        start=_iso(start, tz),
        end=None if end is None else _iso(end, tz),
    )


def _short_date(d: date) -> dict[str, str]:
    """Day and month only: "8 October", "৮ অক্টোবর", "८ अक्तूबर"."""
    full = format_localized_date(d)
    return {
        "en": f"{d.day} {MONTH_NAMES_EN[d.month]}",
        "bn": full["bn"].split(",")[0],
        "hi": " ".join(full["hi"].split()[:2]),
    }


def _sun_moon_elon(jd: float) -> tuple[float, float, float]:
    s_lon = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360.0
    m_lon = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)[0][0] % 360.0
    return s_lon, m_lon, (m_lon - s_lon) % 360.0


@functools.lru_cache(maxsize=4096)
def _sun_times_local(d: date, lat: float, lon: float, tz: tzinfo) -> dict[str, float]:
    """Local sunrise, sunset, midday, pradosh, nishita and next sunrise Julian Days."""
    local_mid = datetime(d.year, d.month, d.day, 0, 0, 0, tzinfo=tz).astimezone(UTC)
    jd_midnight = swe.julday(
        local_mid.year,
        local_mid.month,
        local_mid.day,
        local_mid.hour + local_mid.minute / 60.0 + local_mid.second / 3600.0,
    )
    sr_jd = jd_midnight + 6.0 / 24.0
    ss_jd = jd_midnight + 18.0 / 24.0
    nsr_jd = jd_midnight + 30.0 / 24.0
    with contextlib.suppress(Exception):
        r1, t1 = swe.rise_trans(jd_midnight, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0))
        if r1 >= 0 and t1 and t1[0]:
            sr_jd = float(t1[0])
    with contextlib.suppress(Exception):
        r2, t2 = swe.rise_trans(sr_jd, swe.SUN, swe.CALC_SET | swe.BIT_DISC_CENTER, (lon, lat, 0.0))
        if r2 >= 0 and t2 and t2[0]:
            ss_jd = float(t2[0])
    with contextlib.suppress(Exception):
        r3, t3 = swe.rise_trans(ss_jd + 0.05, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0))
        if r3 >= 0 and t3 and t3[0]:
            nsr_jd = float(t3[0])

    day_len = max(0.25, ss_jd - sr_jd)
    night_len = max(0.25, nsr_jd - ss_jd)
    madhyahna_start = sr_jd + 0.4 * day_len
    madhyahna_end = sr_jd + 0.6 * day_len
    aparahna_start = sr_jd + 0.6 * day_len
    aparahna_end = sr_jd + 0.8 * day_len
    pradosh_start = ss_jd
    pradosh_end = ss_jd + 2.4 / 24.0
    nishita_mid = ss_jd + 0.5 * night_len
    nishita_start = nishita_mid - 24.0 / 1440.0
    nishita_end = nishita_mid + 24.0 / 1440.0
    return {
        "midnight": jd_midnight,
        "sunrise": sr_jd,
        "sunset": ss_jd,
        "next_sunrise": nsr_jd,
        "madhyahna_start": madhyahna_start,
        "madhyahna_end": madhyahna_end,
        "aparahna_start": aparahna_start,
        "aparahna_end": aparahna_end,
        "pradosh_start": pradosh_start,
        "pradosh_end": pradosh_end,
        "nishita_start": nishita_start,
        "nishita_end": nishita_end,
    }


def _moonrise_jd(d: date, lat: float, lon: float, tz: tzinfo) -> float | None:
    local_mid = datetime(d.year, d.month, d.day, 0, 0, 0, tzinfo=tz).astimezone(UTC)
    jd_midnight = swe.julday(
        local_mid.year,
        local_mid.month,
        local_mid.day,
        local_mid.hour + local_mid.minute / 60.0 + local_mid.second / 3600.0,
    )
    try:
        res, times = swe.rise_trans(
            jd_midnight, swe.MOON, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0)
        )
    except Exception:
        return None
    if res >= 0 and times and times[0] and times[0] < jd_midnight + 1.0:
        return float(times[0])
    return None


def _overlap(a1: float, a2: float, b1: float, b2: float) -> float:
    return max(0.0, min(a2, b2) - max(a1, b1))


def _samvat(d: date, chaitra_start: date, boishakh_start: date) -> tuple[str, dict[str, str]]:
    """Vikram and Shaka years turn at Chaitra Shukla 1, the Bengali year at Pohela Boishakh."""
    vikram = d.year + (57 if d >= chaitra_start else 56)
    shaka = vikram - 135
    bangabda = d.year - (593 if d >= boishakh_start else 594)
    return (
        f"Vikram Samvat {vikram} · Shaka {shaka} · বঙ্গাব্দ {bangabda}",
        {
            "en": f"Vikram Samvat {vikram} · Shaka {shaka} · Bengali year {bangabda}",
            "bn": f"বিক্রম সংবৎ {_to_bn(str(vikram))} · শকাব্দ {_to_bn(str(shaka))} · বঙ্গাব্দ {_to_bn(str(bangabda))}",
            "hi": f"विक्रम संवत {_to_hi(str(vikram))} · शक {_to_hi(str(shaka))} · बंगाब्द {_to_hi(str(bangabda))}",
        },
    )


# ------------------------------------------------------------------ Master Festival Catalog (Major, Vrat, Jayanti)
# Notice: Krishna-paksha festivals explicitly use AMANTA lunar_month (`0..11`),
# e.g., Maha Shivaratri = Amanta Magha (10) Krishna Chaturdashi (Purnimanta Phalguna),
# Krishna Janmashtami = Amanta Shravana (4) Krishna Ashtami (Purnimanta Bhadrapada),
# Diwali / Dhanteras / Mahalaya follow Amanta Ashvina (6) / Bhadrapada (5).

FESTIVAL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "id": "makar-sankranti",
        "name": {"en": "Makar Sankranti (Pongal)", "bn": "মকর সংক্রান্তি (পৌষ পার্বণ)", "hi": "मकर संक्रांति"},
        "category": "major",
        "calc_type": "solar_ingress",
        "solar_target": 270.0,
        "window_month": 1,
        "tithi_desc": {"en": "Solar Ingress into Capricorn (Uttarayan)", "bn": "সূর্যের মকর রাশিতে উত্তরায়ণ প্রবেশ", "hi": "सूर्य का मकर राशि में उत्तरायण प्रवेश"},
        "badge": {"en": "Harvest & Solar", "bn": "সূর্য সংক্রান্তি", "hi": "सौर पर्व"},
        "accent_color": "#F59E0B",
        "shloka": "॥ ॐ सूर्याय नमः आदित्याय विद्महे प्रभाकराय धीमहि ॥",
        "desc": {
            "en": "Sacred solar ingress into Makara (Capricorn) marking Uttarayan, the auspicious northern journey of the Sun. Celebrated with holy river dips, charity of sesame (til) & jaggery, and harvest feasts.",
            "bn": "সূর্যদেবের মকর রাশিতে উত্তরায়ণ গমন। পুণ্যস্নান, তিল-গুড় দান, পৌষ পার্বণের নতুন ধানের পিঠেপুলি উৎসব এবং শুভ সূচনা।",
            "hi": "सूर्यदेव का मकर राशि में प्रवेश और उत्तरायण का शुभारंभ। गंगा स्नान, तिल-गुड़ दान और नव अन्न का पावन उत्सव।",
        },
        "remedy": {
            "en": "Lal Kitab & Sutra Remedy: Offer copper-vessel Surya Arghya with red sandalwood and donate black sesame + jaggery to elders.",
            "bn": "সিদ্ধ সূত্র ও লাল কিতাব উপায়: তামার পাত্রে সূর্যার্ঘ্য ও কালো তিল-গুড় দান সূর্য ও শনি দোষ প্রশমন করে।",
            "hi": "सिद्ध सूत्र व लाल किताब उपाय: तांबे के लोटे से सूर्य अर्घ्य व काले तिल-गुड़ का दान सूर्य-शनि दोष शांत करता है।",
        },
        "rituals": {
            "en": ["Holy bath at dawn with sesame seeds in water", "Surya Arghya in a copper Kalash facing East", "Donate Til, jaggery, khichdi, and warm clothes", "Share sesame-jaggery sweets for goodwill"],
            "bn": ["প্রাতঃকালে স্নানের জলে কালো তিল মিশিয়ে পুণ্যস্নান", "তামার পাত্রে রক্তচন্দন ও লাল ফুল দিয়ে সূর্যার্ঘ্য", "তিল, গুড়, খিচুড়ি ও শীতবস্ত্র দান", "পৌষ পার্বণের পিঠেপুলি ও তিলকুট ভক্ষণ"],
            "hi": ["प्रातः जल में तिल डालकर पवित्र स्नान", "तांबे के पात्र में रोली व लाल पुष्प डालकर सूर्य को अर्घ्य", "तिल, गुड़, खिचड़ी व ऊनी वस्त्रों का दान", "तिल-गुड़ प्रसाद का वितरण"],
        },
    },
    {
        "id": "vasant-panchami",
        "name": {"en": "Saraswati Puja (Vasant Panchami)", "bn": "সরস্বতী পূজা (বসন্ত পঞ্চমী)", "hi": "सरस्वती पूजा (बसंत पंचमी)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 10,
        "tithi_idx": 4,
        "vyapti": "madhyahna",
        "tithi_desc": {"en": "Magha Shukla Panchami", "bn": "মাঘ শুক্ল পঞ্চমী", "hi": "माघ शुक्ल पंचमी"},
        "badge": {"en": "Wisdom & Arts", "bn": "বিদ্যা ও কলা", "hi": "विद्या व ज्ञान"},
        "accent_color": "#EAB308",
        "shloka": "॥ ॐ ऐं सरस्वत्यै नमः । या कुन्देन्दुतुषारहारधवला या शुभ्रवस्त्रावृता ॥",
        "desc": {
            "en": "Adoration of Goddess Saraswati, divine embodiment of wisdom, music, arts, and speech. Marks the arrival of Spring and Vidyarambha (Haathe-khori) for young learners.",
            "bn": "জ্ঞান, বিদ্যা, সুর ও শিল্পের দেবী মা সরস্বতীর মহতী আরাধনা। বসন্ত ঋতুর আবাহন ও শিশুদের বিদ্যারম্ভ বা হাতেখড়ির পুণ্য তিথি।",
            "hi": "विद्या, बुद्धि, वाणी और संगीत की अधिष्ठात्री मां सरस्वती का पावन आविर्भाव दिवस। विद्यारंभ संस्कार और पीले वस्त्र धारण का विधान।",
        },
        "remedy": {
            "en": "Budha & Guru Strength (Sutra): Keep North-East study desk bright & clean; offer yellow flowers for focus and speech clarity.",
            "bn": "বুধ ও বৃহস্পতি বলবর্ধক উপায়: ঈশান কোণে পড়ার টেবিল পরিষ্কার রেখে মা সরস্বতীকে পলাশ ও হলুদ ফুল নিবেদন করুন।",
            "hi": "बुध व गुरु बल उपाय: ईशान कोण में अध्ययन कक्ष स्वच्छ रखकर मां सरस्वती को पीले पुष्प अर्पित करें।",
        },
        "rituals": {
            "en": ["Wear yellow or white sattvic garments", "Offer marigold, Palash blooms, and Ber fruit", "Bless books, pens, and musical instruments at the altar", "Initiate Haathe-khori for young children"],
            "bn": ["হলুদ বা শ্বেত বসন পরিধান করে মাতৃবন্দনা", "পলাশ ফুল, গাঁদা ও কুল ফল নিবেদন করে পুষ্পাঞ্জলি", "বই, খাতা, কলম ও বাদ্যযন্ত্র দেবীর চরণে স্থাপন", "শিশুদের শুভ হাতেখড়ি অনুষ্ঠান"],
            "hi": ["पीले या श्वेत वस्त्र पहनकर देवी सरस्वती का पूजन", "पीले गेंदे के पुष्प, पलाश व बेर अर्पित करें", "पुस्तकें, कलम व वाद्य यंत्रों का पूजन", "बच्चों का विद्यारंभ संस्कार करें"],
        },
    },
    {
        "id": "maha-shivaratri",
        "name": {"en": "Maha Shivaratri", "bn": "মহা শিবরাত্রি", "hi": "महाशिवरात्रि"},
        "category": "vrat",
        "calc_type": "lunar_tithi",
        "lunar_month": 10,  # Amanta Magha = Purnimanta Phalguna Krishna Chaturdashi
        "purnimanta_month": 11,
        "tithi_idx": 28,
        "vyapti": "nishita",
        "tithi_desc": {"en": "Krishna Chaturdashi (Nishita Kaal)", "bn": "কৃষ্ণ চতুর্দশী (নিশীথ কাল)", "hi": "कृष्ण चतुर्दशी (निशीथ काल)"},
        "badge": {"en": "Supreme Vrat", "bn": "মহাব্রত", "hi": "महाव्रत"},
        "accent_color": "#6366F1",
        "shloka": "॥ ॐ त्र्यम्बकं यजामहे सुगन्धिं पुष्टिवर्धनम् । उर्वारुकमिव बन्धनान्मृत्योर्मुक्षीय मामृतात् ॥",
        "desc": {
            "en": "Cosmic night of Lord Shiva and Mata Parvati's sacred union. Observed with fasting, four-prahara Rudrabhishek, and Maha Mrityunjaya chanting during Nishita Kaal.",
            "bn": "দেবাদিদেব মহাদেব ও মা পার্বতীর দিব্য মিলন রাত্রি। অহোরাত্র উপবাস, চার প্রহরে শিবলিঙ্গে পঞ্চামৃত অভিষেক ও মহামৃত্যুঞ্জয় জপ।",
            "hi": "देवाधिदेव महादेव और माता पार्वती के दिव्य विवाह की परम पावन महारात्रि। निर्जला व्रत, चारों प्रहर रुद्राभिषेक एवं महामृत्युंजय मंत्र जप।",
        },
        "remedy": {
            "en": "Moon, Rahu & Saturn Shield (Sutra #441): Offer raw milk + water on Shivling with 3-leaf Belpatra and chant Om Namah Shivaya 108x.",
            "bn": "চন্দ্র, রাহু ও শনি শান্তি (সূত্র #৪৪১): শিবলিঙ্গে কাঁচা দুধ-জল ও অখণ্ড বেলপাতা অর্পণ করে ১০৮ বার 'ওঁ নমঃ শিবায়' জপ করুন।",
            "hi": "चंद्र, राहु व शनि शांति (सूत्र #441): शिवलिंग पर कच्चा दूध-जल व अखंड बेलपत्र चढ़ाकर 'ॐ नमः शिवाय' की 1 माला जपें।",
        },
        "rituals": {
            "en": ["Observe Nirjala or Phalahar fast across day and night", "Perform 4-Prahara Shivling Abhishek (Milk, Curd, Ghee, Honey, Ganga jal)", "Offer unbroken 3-leaf Belpatra and white sandalwood", "Chant Maha Mrityunjaya Mantra in Nishita Kaal"],
            "bn": ["দিন-রাত্রি নির্জলা বা ফলাহার ব্রত পালন", "চার প্রহরে দুধ, দধি, ঘৃত, মধু ও গঙ্গাজলে অভিষেক", "অখণ্ড ত্রিপত্র বেলপাতা, ধুতরো ও শ্বেতচন্দন অর্পণ", "নিশীথ কালে রুদ্রাভিষেক ও মহামৃত্যুঞ্জয় জপ"],
            "hi": ["अहोरात्र निर्जला अथवा फलाहार व्रत का संकल्प", "चारों प्रहर शिवलिंग का पंचामृत से अभिषेक", "अखंड बिल्वपत्र, भस्म व श्वेत चंदन अर्पण", "निशीथ काल में महामृत्युंजय जप व आरती"],
        },
    },
    {
        "id": "holi",
        "name": {"en": "Holi & Dol Yatra", "bn": "দোলযাত্রা ও হোলি (রঙোৎসব)", "hi": "होली एवं धुलेंडी"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 11,
        "tithi_idx": 14,
        "vyapti": "sunrise",
        "check_bhadra": True,
        "tithi_desc": {"en": "Phalguna Purnima", "bn": "ফাল্গুনী পূর্ণিমা", "hi": "फाल्गुन पूर्णिमा"},
        "badge": {"en": "Festival of Colors", "bn": "রঙের মহোৎসব", "hi": "रंगोत्सव"},
        "accent_color": "#EC4899",
        "shloka": "॥ राधे राधे गोविन्द गोविन्द राधे । वन्दे वृन्दावनचरं वन्दे गोपीमनोहरम् ॥",
        "desc": {
            "en": "Celebration of divine love of Sri Radha-Krishna (Dolotsav), Holika Dahan on the previous evening avoiding Bhadra, and joyous spring colors.",
            "bn": "শ্রীশ্রী রাধাকৃষ্ণের দোলপূর্ণিমা মহোৎসব। অশুভ শক্তির বিনাশে আগের সন্ধ্যায় ভদ্রামুক্ত কালে চাঁচর/হোলিকা দহন ও পরদিন আবির উৎসব।",
            "hi": "भक्त प्रह्लाद की भक्ति की विजय, भद्रा-रहित प्रदोष में होलिका दहन और अगले दिन राधा-कृष्ण का पावन रंगोत्सव।",
        },
        "remedy": {
            "en": "Chandra & Mangal Harmony (Siddh Sutra): Light camphor & offer coconut in Holika fire for mental clarity and obstacle removal.",
            "bn": "সিদ্ধ সূত্র উপায়: হোলিকা অগ্নিতে কর্পূর ও নারকেল আহুতি দিয়ে পূর্ণিমার চন্দ্রকে পায়েস অর্পণ করলে মানসিক অস্থিরতা দূর হয়।",
            "hi": "सिद्ध सूत्र उपाय: होलिका अग्नि में कपूर व नारियल अर्पित कर पूर्णिमा की चंद्र-कृपा से मानसिक शांति प्राप्त होती है।",
        },
        "rituals": {
            "en": ["Perform Holika Dahan on the preceding evening outside Bhadra Kaal", "Offer first organic Abir at the feet of Sri Radha-Krishna", "Play respectfully with herbal colors and flower petals", "Share sweets and seek blessings of elders"],
            "bn": ["পূর্ব সন্ধ্যায় ভদ্রা কাল এড়িয়ে হোলিকা দহন বা চাঁচর", "রাধাকৃষ্ণের চরণে পবিত্র আবির ও দোল নিবেদন", "ভেষজ আবির ও ফুলে প্রীতি বিনিময়", "মালপোয়া ও মিষ্টি বিতরণ করে গুরুজনদের প্রণাম"],
            "hi": ["पूर्व संध्या में भद्रा त्यागकर होलिका दहन पूजन", "राधा-कृष्ण को प्रथम अबीर-गुलाल अर्पित करें", "हर्बल गुलाल से सौहार्दपूर्ण होली खेलें", "गुझिया व ठंडाई का पारंपरिक प्रसाद बांटें"],
        },
    },
    {
        "id": "chaitra-navratri",
        "name": {"en": "Chaitra Navratri, Ugadi & Gudi Padwa", "bn": "বাসন্তী নবরাত্রি ও হিন্দু নবসংবৎসর", "hi": "चैत्र नवरात्रि, गुड़ी पड़वा एवं नवसंवत्सर"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 0,
        "tithi_idx": 0,
        "vyapti": "sunrise",
        "tithi_desc": {"en": "Chaitra Shukla Pratipada", "bn": "চৈত্র শুক্লা প্রতিপদ", "hi": "चैत्र शुक्ल प्रतिपदा"},
        "badge": {"en": "Vedic New Year", "bn": "নব সংবৎসর", "hi": "नव संवत्सर"},
        "accent_color": "#F97316",
        "shloka": "॥ प्रथमं शैलपुत्री च द्वितीयं ब्रह्मचारिणी । तृतीयं चन्द्रघण्टेति कूष्माण्डेति चतुर्थकम् ॥",
        "desc": {
            "en": "Dawn of the Hindu Lunisolar New Year (Vikram Samvat & Shaka Samvat) and first day of 9-night Navadurga worship with Kalash Ghatasthapana.",
            "bn": "হিন্দু নব-সংবৎসরের শুভ সূচনা এবং মা দুর্গার নয় রূপের বাসন্তী নবরাত্রি আরাধনা। ঘটস্থাপন ও চণ্ডীপাঠের নয় পবিত্র দিন।",
            "hi": "हिंदू नव संवत्सर (विक्रम संवत) का शुभारंभ एवं शक्ति स्वरूपा मां दुर्गा की घटस्थापना सहित नौ दिवसीय उपासना।",
        },
        "remedy": {
            "en": "Lagna & New Year Sankalp: Consume neem leaves + mishri at dawn (Ugadi/Gudi Padwa) and keep North-East sacred corner lit.",
            "bn": "নববর্ষ উপায়: প্রাতঃকালে নিমপাতা-মিশ্রি গ্রহণ ও ঈশান কোণে ঘটস্থাপন বছরভর আরোগ্য ও সুরক্ষা দেয়।",
            "hi": "नववर्ष उपाय: प्रातः नीम की कोंपलें व मिश्री ग्रहण कर ईशान कोण में घटस्थापना करने से वर्षभर आरोग्य रहता है।",
        },
        "rituals": {
            "en": ["Establish Kalash (Ghatasthapana) after morning bath", "Light unbroken Akhand Jyoti for 9 nights", "Recite Durga Saptashati / Chandi Path daily", "Maintain sattvic fasting diet"],
            "bn": ["প্রাতঃস্নানের পর ঘটস্থাপন ও নবপত্রিকা পূজা", "নয় দিন অখণ্ড প্রদীপ প্রজ্জ্বলন", "দৈনিক শ্রীশ্রী চণ্ডীপাঠ ও নবদুর্গা বন্দনা", "সাত্ত্বিক নিরামিষ ব্রত পালন"],
            "hi": ["शुभ मुहूर्त में जौ बोकर घटस्थापना करें", "नौ दिनों तक अखंड ज्योति प्रज्वलित रखें", "प्रतिदिन दुर्गा सप्तशती का पाठ करें", "सात्विक फलाहार व्रत रखें"],
        },
    },
    {
        "id": "ram-navami",
        "name": {"en": "Sri Ram Navami", "bn": "শ্রীরাম নবমী", "hi": "श्री राम नवमी"},
        "category": "jayanti",
        "calc_type": "lunar_tithi",
        "lunar_month": 0,
        "tithi_idx": 8,
        "vyapti": "madhyahna",
        "tithi_desc": {"en": "Chaitra Shukla Navami (Madhyahna)", "bn": "চৈত্র শুক্লা নবমী (মধ্যাহ্ন)", "hi": "चैत्र शुक्ल नवमी (मध्याह्न)"},
        "badge": {"en": "Divine Avatar", "bn": "অবতার জয়ন্তী", "hi": "अवतार जयंती"},
        "accent_color": "#D97706",
        "shloka": "॥ श्री रामचन्द्र कृपालु भजु मन हरण भवभय दारुणम् । नवकञ्ज लोचन कञ्ज मुख करकञ्ज पद कञ्जारुणम् ॥",
        "desc": {
            "en": "Noon birth anniversary of Maryada Purushottam Lord Sri Rama, seventh avatar of Vishnu, marking the auspicious culmination of Chaitra Navratri.",
            "bn": "মর্যাদা পুরুষোত্তম ভগবান শ্রীরামচন্দ্রের অযোধ্যায় মধ্যাহ্নকালে শুভ আবির্ভাব তিথি ও বাসন্তী নবরাত্রির মহাপূর্ণাহুতি।",
            "hi": "मर्यादा पुरुषोत्तम भगवान श्री राम का मध्याह्न काल में प्राकट्य दिवस और चैत्र नवरात्रि हवन-कन्या पूजन।",
        },
        "remedy": {
            "en": "Surya & Dharma Alignment (Sutra): Recite Sri Rama Raksha Stotra or Sundarkand at noon to stabilize leadership and family peace.",
            "bn": "ধর্ম ও সূর্য বল বৃদ্ধি: মধ্যাহ্নে শ্রীরাম রক্ষা স্তোত্র বা সুন্দরকাণ্ড পাঠ কর্মক্ষেত্রে মর্যাদা ও গৃহে শান্তি আনে।",
            "hi": "सूर्य व धर्म बल उपाय: मध्याह्न में राम रक्षा स्तोत्र या सुंदरकांड पाठ नेतृत्व व पारिवारिक सुख बढ़ाता है।",
        },
        "rituals": {
            "en": ["Perform Panchamrit Abhishek of Sri Rama at midday", "Recite Rama Raksha Stotra or Sundarkand", "Honor 9 young girls in Kanya Pujan", "Share Panakam & prasad with devotees"],
            "bn": ["মধ্যাহ্নে পঞ্চামৃত ও তুলসীজলে রামলালার অভিষেক", "শ্রীরাম রক্ষা স্তোত্র ও সুন্দরকাণ্ড পাঠ", "কুমারী পূজা ও অন্নদান", "পায়েস ও পঞ্চামৃত প্রসাদ বিতরণ"],
            "hi": ["दोपहर 12 बजे पंचामृत अभिषेक व श्रृंगार", "राम रक्षा स्तोत्र या सुंदरकांड का पाठ", "नौ कन्याओं का पूजन एवं भोजन", "पंजीरी व पंचामृत प्रसाद वितरण"],
        },
    },
    {
        "id": "hanuman-jayanti",
        "name": {"en": "Hanuman Jayanti", "bn": "হনুমান জয়ন্তী", "hi": "हनुमान जयंती"},
        "category": "jayanti",
        "calc_type": "lunar_tithi",
        "lunar_month": 0,
        "tithi_idx": 14,
        "vyapti": "sunrise",
        "tithi_desc": {"en": "Chaitra Shukla Purnima", "bn": "চৈত্র শুক্লা পূর্ণিমা", "hi": "चैत्र शुक्ल पूर्णिमा"},
        "badge": {"en": "Strength & Devotion", "bn": "বজরংবলী", "hi": "संकटमोचन"},
        "accent_color": "#DC2626",
        "shloka": "॥ अतुलितबलधामं हेमशैलाभदेहं दनुजवनकृशानुं ज्ञानिनामग्रगण्यम् ॥",
        "desc": {
            "en": "Birth celebration of Lord Hanuman (Sankatmochan), the invincible symbol of courage, selfless service, and protection against Saturn/Mars afflictions.",
            "bn": "সঙ্কটমোচন শ্রীহনুমানের পুণ্য আবির্ভাব তিথি — শনি-মঙ্গল পীড়া নিবারণ এবং অসীম সাহস ও ভক্তির উৎস।",
            "hi": "संकटमोचन श्री हनुमान जी का प्राकट्य उत्सव — शनि व मंगल दोष निवारण तथा अपार बल, बुद्धि व भक्ति का पावन दिवस।",
        },
        "remedy": {
            "en": "Shani & Manglik Relief (Lal Kitab): Offer jasmine oil + sindoor Chola to Hanumanji and distribute sweet boondi.",
            "bn": "শনি ও মাঙ্গলিক দোষ শান্তি: চামেলি তেল-সিঁদুর অর্পণ করে সুন্দরকাণ্ড বা হনুমান চালিশা পাঠ করুন।",
            "hi": "शनि व मंगल दोष शांति: चमेली तेल व सिंदूर का चोला अर्पित कर सुंदरकांड या हनुमान चालीसा पाठ करें।",
        },
        "rituals": {
            "en": ["Chant Hanuman Chalisa & Bajrang Baan at dawn", "Offer saffron sindoor, jasmine oil & sweet boondi", "Recite Sundarkand chapter of Ramcharitmanas", "Distribute prasad and help elders"],
            "bn": ["প্রভাতে হনুমান চালিশা ও সুন্দরকাণ্ড পাঠ", "সিঁদুর-তেল ও লাড্ডু ভোগ নিবেদন", "রামনাম সংকীর্তন", "দুঃস্থদের মিষ্টি ও অন্ন দান"],
            "hi": ["प्रातः हनुमान चालीसा व सुंदरकांड पाठ", "चमेली तेल, सिंदूर व बूंदी के लड्डू का भोग", "श्री राम नाम कीर्तन", "जरूरतमंदों को प्रसाद वितरण"],
        },
    },
    {
        "id": "pohela-boishakh",
        "name": {"en": "Pohela Boishakh & Baisakhi (Mesha Sankranti)", "bn": "পয়লা বৈশাখ (শুভ নববর্ষ)", "hi": "बैसाखी एवं पोहेला बैसाख (मेष संक्रांति)"},
        "category": "major",
        "calc_type": "solar_ingress",
        "solar_target": 0.0,
        "window_month": 4,
        "tithi_desc": {"en": "Mesha Sankranti / 1st Boishakh", "bn": "মেষ সংক্রান্তি / ১লা বৈশাখ", "hi": "मेष संक्रांति / वैसाख प्रारंभ"},
        "badge": {"en": "Cultural New Year", "bn": "শুভ নববর্ষ", "hi": "नववर्ष"},
        "accent_color": "#DC2626",
        "shloka": "॥ ॐ गं गणपतये नमः । ॐ श्रीं महालक्ष्म्यै नमः ॥",
        "desc": {
            "en": "Bengali New Year (Noboborsho) and Baisakhi following Mesha Sankranti. Traders inaugurate Haalkhata account books with Lakshmi-Ganesh Puja.",
            "bn": "বাঙালির প্রাণের মহোৎসব শুভ নববর্ষ। নতুন লাল খেরোর খাতা বা হালখাতা উন্মোচন, সিদ্ধিদাতা গণেশ ও মা লক্ষ্মীর আরাধনা।",
            "hi": "सौर नववर्ष व वैसाखी पर्व। व्यापारी प्रतिष्ठानों में नवीन बहीखाता पूजन, गणेश-लक्ष्मी अर्चना और सुख-समृद्धि की कामना।",
        },
        "remedy": {
            "en": "Vyapar & Budha-Shukra Boost: Draw Swastika with vermilion on fresh ledger/notebook and feed green fodder or sweets.",
            "bn": "ব্যবসা উন্নতি উপায়: নতুন খাতায় সিঁদুর দিয়ে স্বস্তিক এঁকে গণেশ-লক্ষ্মী বন্দনা অর্থনৈতিক সমৃদ্ধি আনে।",
            "hi": "व्यापार वृद्धि उपाय: नए बहीखाते पर रोली से स्वास्तिक बनाकर गणेश-लक्ष्मी पूजन से स्थिर समृद्धि मिलती है।",
        },
        "rituals": {
            "en": ["Morning elders' blessings and temple darshan", "Haalkhata ledger consecration with Swastika", "Wear fresh traditional clothes", "Exchange festive sweets & greetings"],
            "bn": ["প্রভাতে গুরুজনদের প্রণাম ও মন্দির দর্শন", "লাল খেরোর খাতায় স্বস্তিক এঁকে হালখাতা পূজা", "নতুন বস্ত্র পরিধান", "মিষ্টিমুখ ও 'শুভ নববর্ষ' বিনিময়"],
            "hi": ["प्रातः बड़ों का आशीर्वाद व मंदिर दर्शन", "नवीन बहीखाते पर स्वास्तिक बनाकर पूजन", "नए पारंपरिक वस्त्र धारण", "मिष्ठान्न वितरण व शुभकामनाएं"],
        },
    },
    {
        "id": "akshaya-tritiya",
        "name": {"en": "Akshaya Tritiya", "bn": "অক্ষয় তৃতীয়া", "hi": "अक्षय तृतीया (आखा तीज)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 1,
        "tithi_idx": 2,
        "vyapti": "sunrise",
        "tithi_desc": {"en": "Vaishakha Shukla Tritiya", "bn": "বৈশাখ শুক্লা তৃতীয়া", "hi": "वैशाख शुक्ल तृतीया"},
        "badge": {"en": "Eternal Prosperity", "bn": "অক্ষয় সমৃদ্ধি", "hi": "अबूझ मुहूर्त"},
        "accent_color": "#CA8A04",
        "shloka": "॥ ॐ नमो भगवते वासुदेवाय । ॐ श्रीं महालक्ष्म्यै नमः ॥",
        "desc": {
            "en": "Unfailing Abujh Muhurat consecrated by Lord Vishnu & Goddess Lakshmi. Charity, new business launches, property purchases, and gold multiply eternally.",
            "bn": "অক্ষয় পুণ্য ও সমৃদ্ধির সর্বশ্রেষ্ঠ তিথি। এই দিনে দান, স্বর্ণ ক্রয় ও নতুন শুভ সূচনা চিরস্থায়ী ফল প্রদান করে।",
            "hi": "अक्षय पुण्य और धन-समृद्धि का सर्वसिद्ध अबूझ मुहूर्त। स्वर्ण खरीद, नवीन व्यापार, दान एवं परशुराम जयंती का पावन दिवस।",
        },
        "remedy": {
            "en": "Shukra & Guru Abundance (Lal Kitab): Donate cool drinking water pot (Ghada), rice, and barley; keep silver coin cleanly in North vault.",
            "bn": "লক্ষ্মী ও বৃহস্পতি কৃপা: জলভরা মাটির কলসি, চাল ও যব দান এবং উত্তর দিকের আলমারিতে রূপোর কয়েন স্থাপন করুন।",
            "hi": "लक्ष्मी व गुरु कृपा: जल से भरा मिट्टी का घड़ा, चावल व जौ दान करें तथा उत्तर दिशा की तिजोरी में चांदी का सिक्का रखें।",
        },
        "rituals": {
            "en": ["Worship Lord Vishnu & Mahalakshmi at dawn", "Buy gold, silver, or sacred utensils", "Donate water pots, fans, and food to travelers", "Launch auspicious contracts or investments"],
            "bn": ["শ্রীবিষ্ণু ও মা লক্ষ্মীর চরণে পদ্ম ও তুলসী অর্পণ", "স্বর্ণ বা রৌপ্য অলঙ্কার ক্রয়", "জলভরা কলসি, ছাতা ও খাদ্য দান", "নতুন ব্যবসা বা গৃহ-সঙ্কল্প শুরু"],
            "hi": ["श्री विष्णु-लक्ष्मी पूजन व कनकधारा स्तोत्र पाठ", "सोने-चांदी या नए पात्रों का क्रय", "जल का घड़ा, पंखा, छाता व अन्न दान", "नए कार्य व निवेश का अबूझ मुहूर्त"],
        },
    },
    {
        "id": "vat-savitri",
        "name": {"en": "Vat Savitri Vrat & Savitri Amavasya", "bn": "সাবিত্রী ব্রত ও বট সাবিত্রী অমাবস্যা", "hi": "वट सावित्री व्रत (ज्येष्ठ अमावस्या)"},
        "category": "vrat",
        "calc_type": "lunar_tithi",
        "lunar_month": 1,  # Amanta Vaishakha Amavasya = Purnimanta Jyeshtha Amavasya
        "tithi_idx": 29,
        "vyapti": "aparahna",
        "tithi_desc": {"en": "Jyeshtha Amavasya (Savitri Vrat)", "bn": "জ্যৈষ্ঠ কৃষ্ণা চতুর্দশী-অমাবস্যা (সাবিত্রী ব্রত)", "hi": "ज्येष्ठ कृष्ण अमावस्या (वट सावित्री)"},
        "badge": {"en": "Marital Longevity", "bn": "সাবিত্রী ব্রত", "hi": "वट सावित्री"},
        "accent_color": "#059669",
        "shloka": "॥ वट वृक्ष महाभाग महापाप विनाशन । सावित्री सहितं देवं ब्रह्म-विष्णु-शिवं भजे ॥",
        "desc": {
            "en": "Sacred observance honoring Sati Savitri's devotion that restored Satyavan's life from Yama. Married women worship the Banyan tree (Vat Vriksha) for marital longevity and Shani-Pitru peace.",
            "bn": "সতী সাবিত্রীর অটল ব্রতের পুণ্য তিথি। বটবৃক্ষ মূলে পূজা ও হলুদ-সাদা সুতো পরিক্রমার মাধ্যমে স্বামীর দীর্ঘায়ু ও পারিবারিক কল্যাণ কামনা করা হয়।",
            "hi": "सती सावित्री की अखंड पतिव्रता भक्ति का पावन पर्व। वट (बरगद) वृक्ष की पूजा व सात परिक्रमा कर सौभाग्य व दीर्घायु की कामना की जाती है।",
        },
        "remedy": {
            "en": "Shani, Pitru & Marital Harmony: Wrap raw cotton thread 7 times around a Banyan (Vat) tree, offer Pitru Tarpan, and light a mustard-oil diya in the evening.",
            "bn": "শনি-পিতৃ ও দাম্পত্য সুরক্ষা: বটগাছের তলায় কাঁচা সুতো বেঁধে জল অর্পণ ও সন্ধ্যায় অশ্বত্থ বা বটমূলে প্রদীপ জ্বালান।",
            "hi": "शनि व अखंड सौभाग्य उपाय: बरगद वृक्ष पर कच्चा सूत 7 बार लपेटकर जल अर्पित करें व सायंकाल दीपक जलाएं।",
        },
        "rituals": {
            "en": ["Bathe cleanly & wear traditional red/yellow attire", "Worship Banyan tree with sandalwood, vermilion, seasonal mangoes & soaked gram", "Tie raw cotton thread around trunk 7 times", "Recite Savitri-Satyavan Katha and donate summer fruits/fan"],
            "bn": ["স্নান সেরে বটবৃক্ষ বা সাবিত্রী ঘট স্থাপন", "আম-জাম-কাঁঠাল, ভেজানো ছোলা ও সিঁদুর নিবেদন", "বটগাছে কাঁচা সুতো জড়িয়ে সাতবার পরিক্রমা", "সাবিত্রী-সত্যবান ব্রতকথা শ্রবণ ও ফল দান"],
            "hi": ["स्नान के बाद लाल या पीले वस्त्र धारण करें", "वट वृक्ष को जल, चंदन, भीगा चना व आम अर्पित करें", "कच्चा सूत लपेटकर 7 परिक्रमा करें", "वट सावित्री कथा सुनें व पंखा-फल दान करें"],
        },
    },
    {
        "id": "jamai-shashthi",
        "name": {"en": "Jamai Shashthi & Aranya Shashthi", "bn": "জামাই ষষ্ঠী (অরণ্য ষষ্ঠী)", "hi": "अरण्य षष्ठी (जमाई षष्ठी)"},
        "category": "vrat",
        "calc_type": "lunar_tithi",
        "lunar_month": 2,
        "tithi_idx": 5,
        "vyapti": "sunrise",
        "tithi_desc": {"en": "Jyeshtha Shukla Shashthi", "bn": "জ্যৈষ্ঠ শুক্লা ষষ্ঠী", "hi": "ज्येष्ठ शुक्ल षष्ठी"},
        "badge": {"en": "Family & Progeny", "bn": "পারিবারিক বন্ধন", "hi": "पारिवारिक पर्व"},
        "accent_color": "#059669",
        "shloka": "॥ षष्ठी देव्यै नमस्तस्यै वरेण्यै वरदायै च ॥",
        "desc": {
            "en": "Revered Bengali family observance honoring Devi Shashthi (guardian of children and progeny) alongside warm family feasts welcoming daughters and sons-in-law.",
            "bn": "সন্তান ও পরিবারের মঙ্গল কামনায় মা ষষ্ঠীর পবিত্র ব্রত এবং কন্যা-জামাতার দীর্ঘায়ু ও সৌভাগ্য কামনায় হলুদ সুতো (ষাট বাঁধা) ও উৎসবের ভোজ।",
            "hi": "संतान व परिवार के कल्याण की अधिष्ठात्री माता षष्ठी की आराधना और परिवार मिलन का पावन लोकपर्व।",
        },
        "remedy": {
            "en": "Jupiter & Putrakaraka Blessing: Tie turmeric-dyed sacred thread (Shaat) and offer seasonal mango/jackfruit to elders.",
            "bn": "সন্তান ও দাম্পত্য মঙ্গল: মা ষষ্ঠীর হলুদ সুতো ধারণ করে আম-জাম-কাঁঠাল ও তালের পাখা দিয়ে আশীর্বাদ গ্রহণ করুন।",
            "hi": "संतान व सुख उपाय: माता षष्ठी को मौसमी फल अर्पित कर बड़ों से रक्षासूत्र धारण करें।",
        },
        "rituals": {
            "en": ["Perform Aranya Shashthi Puja under banyan/sacred altar", "Tie turmeric-dipped cotton thread blessing children & son-in-law", "Cool with hand-held palm fan chanting 'Shaat'", "Share traditional seasonal mango & sweets feast"],
            "bn": ["বটতলা বা গৃহমন্দিরে মা ষষ্ঠীর অরণ্যষষ্ঠী পূজা", "হলুদ সুতো (ষাট) বেঁধে দূর্বা-ধান দিয়ে আশীর্বাদ", "তালপাতার পাখার হাওয়া ও ফোঁটা প্রদান", "আম-জাম-লিচু-কাঁঠাল ও প্রীতিভোজ"],
            "hi": ["माता षष्ठी का पूजन कर परिवार कल्याण की प्रार्थना", "हल्दी रंगे रक्षासूत्र बांधना", "बड़ों से आशीर्वाद ग्रहण", "मौसमी फल व पारंपरिक भोजन"],
        },
    },
    {
        "id": "jagannath-rath-yatra",
        "name": {"en": "Jagannath Rath Yatra", "bn": "শ্রীজগন্নাথ রথযাত্রা", "hi": "जगन्नाथ रथयात्रा"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 3,
        "tithi_idx": 1,
        "vyapti": "sunrise",
        "tithi_desc": {"en": "Ashadha Shukla Dwitiya", "bn": "আষাঢ় শুক্লা দ্বিতীয়া", "hi": "आषाढ़ शुक्ल द्वितीया"},
        "badge": {"en": "Sacred Chariot", "bn": "মহাপ্রভুর রথ", "hi": "रथोत्सव"},
        "accent_color": "#EA580C",
        "shloka": "॥ रथे तु वामनं दृष्ट्वा पुनर्जन्म न विद्यते । ॐ जगन्नाथाय नमः ॥",
        "desc": {
            "en": "Lord Jagannath, Balabhadra, and Devi Subhadra ride grand wooden chariots to Gundicha Temple. Beholding the Lord on His chariot grants spiritual liberation.",
            "bn": "শ্রীক্ষেত্র পুরী ও সর্বত্র মহাপ্রভু জগন্নাথ, বলভদ্র ও মা সুভদ্রার রাজকীয় রথযাত্রা। রথের রশি স্পর্শ করা পরম সৌভাগ্যের প্রতীক।",
            "hi": "पुरी सहित सर्वत्र महाप्रभु जगन्नाथ, बलभद्र व देवी सुभद्रा की भव्य रथयात्रा। रथ के दर्शन और रस्सी खींचने से मोक्ष प्राप्ति।",
        },
        "remedy": {
            "en": "Pitra & Moksha Grace: Chant 'Jai Jagannath' offering Tulsi-malpua prasad and feeding pilgrims.",
            "bn": "গুরু কৃপা ও পাপক্ষয়: তুলসীপত্রসহ মালপোয়া/গজা নিবেদন ও 'জয় জগন্নাথ' কীর্তনে গৃহের অশান্তি দূর হয়।",
            "hi": "गुरु व भक्ति कृपा: तुलसी दल सहित मालपुआ/खाजा का भोग लगाकर महाप्रसाद बांटें।",
        },
        "rituals": {
            "en": ["Pull the chariot ropes chanting 'Jai Jagannath'", "Offer Chhappan Bhog, Malpua & Khaja", "Sing Harinam Sankirtan with Mridanga", "Receive & distribute Mahaprasad"],
            "bn": ["ভক্তিভরে রথের পবিত্র রশি টানা", "৫৬ ভোগ, মালপোয়া ও খাজা-গজা নিবেদন", "মৃদঙ্গ-করতাল সহ হরিনাম সংকীর্তন", "ভক্তদের মধ্যে মহাপ্রসাদ বিতরণ"],
            "hi": ["भक्तिपूर्वक रथ की रस्सी खींचना", "छप्पन भोग, मालपुआ व खाजा अर्पण", "भजन-संकीर्तन में सहभागिता", "महाप्रसाद ग्रहण व वितरण"],
        },
    },
    {
        "id": "guru-purnima",
        "name": {"en": "Guru Purnima (Vyasa Puja)", "bn": "গুরু পূর্ণিমা (ব্যাস পূজা)", "hi": "गुरु पूर्णिमा (व्यास पूजा)"},
        "category": "vrat",
        "calc_type": "lunar_tithi",
        "lunar_month": 3,
        "tithi_idx": 14,
        "vyapti": "sunrise",
        "tithi_desc": {"en": "Ashadha Shukla Purnima", "bn": "আষাঢ়ী পূর্ণিমা", "hi": "आषाढ़ पूर्णिमा"},
        "badge": {"en": "Spiritual Grace", "bn": "গুরু কৃপা", "hi": "गुरु कृपा"},
        "accent_color": "#8B5CF6",
        "shloka": "॥ गुरुर्ब्रह्मा गुरुर्विष्णुः गुरुर्देवो महेश्वरः । गुरुः साक्षात् परं ब्रह्म तस्मै श्रीगुरवे नमः ॥",
        "desc": {
            "en": "Reverent gratitude to spiritual teachers and Maharishi Veda Vyasa, compiler of the four Vedas, Brahma Sutras, and Mahabharata.",
            "bn": "অজ্ঞানতার অন্ধকার দূরকারী সদগুরুর শ্রীচরণে প্রণতি এবং মহর্ষি বেদব্যাসের পুণ্য জন্মজয়ন্তী উৎসব।",
            "hi": "सद्गुरु के प्रति कृतज्ञता व समर्पण का महापर्व तथा महामुनि महर्षि वेदव्यास जी का पावन प्राकट्य दिवस।",
        },
        "remedy": {
            "en": "Jupiter & Moon Balance (Siddh Sutra #56): Apply saffron/turmeric tilak, offer yellow sweets/kheer to Guru/elders.",
            "bn": "বৃহস্পতি ও চন্দ্র শান্তি (সূত্র #৫৬): কপালে কেশর-হলুদের তিলক পরুন এবং গুরু বা গুরুজনকে হলুদ মিষ্টি ও পায়েস অর্পণ করুন।",
            "hi": "गुरु व चंद्र बल (सूत्र #56): माथे पर हल्दी-केसर का तिलक लगाएं व गुरुजनों को पीली मिठाई व खीर भेंट करें।",
        },
        "rituals": {
            "en": ["Perform Guru Paduka Puja with sandalwood", "Offer yellow cloth, fruits & Dakshina", "Chant Guru Gita & meditate in silence", "Seek Guru's blessings for righteous conduct"],
            "bn": ["শ্রীগুরু পাদুকায় চন্দন ও পুষ্পাঞ্জলি", "বস্ত্র, ফলমূল ও গুরুদক্ষিণা অর্পণ", "গুরুগীতা পাঠ ও জপ-ধ্যান", "সদগুরু ও পিতামাতার চরণস্পর্শ"],
            "hi": ["गुरु पादुका पूजन कर चरणामृत लें", "पीले वस्त्र, फल व गुरु दक्षिणा भेंट करें", "गुरु गीता व गुरु मंत्र का जप", "बड़ों व शिक्षकों का सम्मान करें"],
        },
    },
    {
        "id": "raksha-bandhan",
        "name": {"en": "Raksha Bandhan (Jhulan Purnima)", "bn": "রাখীবন্ধন ও ঝুলন পূর্ণিমা", "hi": "रक्षाबंधन (श्रावणी पूर्णिमा)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 4,
        "tithi_idx": 14,
        "vyapti": "aparahna",
        "check_bhadra": True,
        "tithi_desc": {"en": "Shravana Shukla Purnima", "bn": "শ্রাবণী পূর্ণিমা", "hi": "श्रावण पूर्णिमा"},
        "badge": {"en": "Sacred Bond", "bn": "স্নেহের বন্ধন", "hi": "रक्षा सूत्र"},
        "accent_color": "#0284C7",
        "shloka": "॥ येन बद्धो बली राजा दानवेन्द्रो महाबलः । तेन त्वामनुबध्नामि रक्षे मा चल मा चल ॥",
        "desc": {
            "en": "Celebration of sacred love and lifelong protection between brothers and sisters, strictly performed after Bhadra Kaal ends, alongside Shravani Upakarma.",
            "bn": "ভাই-বোনের স্নেহ ও সুরক্ষার পবিত্র বন্ধন এবং শ্রীরাধাকৃষ্ণের ঝুলন যাত্রার পূর্ণিমা। ভদ্রা কাল বর্জন করে রাখীবন্ধন শাস্ত্রসম্মত।",
            "hi": "भाई-बहन के असीम स्नेह, विश्वास और रक्षासूत्र का पावन पर्व — भद्रा काल का त्याग कर शुभ अपराह्न/प्रदोष में राखी बांधी जाती है।",
        },
        "remedy": {
            "en": "Moon & Mars Shield (Siddh Sutra): Tie sacred silk/cotton Rakhi avoiding Bhadra Kaal; offer kheer to Moon in evening.",
            "bn": "চন্দ্র-মঙ্গল সমন্বয়: ভদ্রা বর্জন করে রাখী বাঁধুন ও সন্ধ্যায় চন্দ্রকে পায়েস ভোগ দিয়ে পরিবারের শান্তি কামনা করুন।",
            "hi": "चंद्र-मंगल संतुलन: भद्रा त्यागकर रक्षासूत्र बांधें व संध्या में चंद्रमा को खीर अर्पित करें।",
        },
        "rituals": {
            "en": ["Verify Bhadra Kaal has ended before tying Rakhi", "Prepare Aarti thali with Roli, Akshat, Diya & Sweets", "Apply Tilak, tie Rakhi on right wrist & perform Aarti", "Exchange blessings and protective gifts"],
            "bn": ["ভদ্রা কাল শেষ হওয়ার পর রাখী বাঁধার প্রস্তুতি", "থালিতে চন্দন, ধান-দূর্বা, প্রদীপ ও মিষ্টি সাজান", "ভাইয়ের কপালে তিলক পরিয়ে ডান হাতে রাখী বাঁধুন", "মিষ্টিমুখ ও আশীর্বাদ বিনিময়"],
            "hi": ["भद्रा काल समाप्ति की पुष्टि के बाद ही राखी बांधें", "रोली, अक्षत, दीपक व मिष्ठान्न से आरती थाल सजाएं", "भाई को तिलक कर दाहिने हाथ में राखी बांधें", "मिष्ठान्न व रक्षा का संकल्प साझा करें"],
        },
    },
    {
        "id": "krishna-janmashtami",
        "name": {"en": "Sri Krishna Janmashtami", "bn": "শ্রীকৃষ্ণ জন্মাষ্টমী", "hi": "श्री कृष्ण जन्माष्टमी"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 4,  # Amanta Shravana Krishna Ashtami = Purnimanta Bhadrapada Krishna Ashtami
        "purnimanta_month": 5,
        "tithi_idx": 22,
        "vyapti": "nishita",
        "tithi_desc": {"en": "Krishna Ashtami (Nishita Kaal)", "bn": "কৃষ্ণাষ্টমী (নিশীথ কাল)", "hi": "कृष्ण अष्टमी (निशीथ काल)"},
        "badge": {"en": "Lord of Gita", "bn": "ভগবান শ্রীকৃষ্ণ", "hi": "नंदलाल"},
        "accent_color": "#06B6D4",
        "shloka": "॥ वसुदेवसुतं देवं कंसचाणूरमर्दनम् । देवकीपरमानन्दं कृष्णं वन्दे जगद्गुरुम् ॥",
        "desc": {
            "en": "Midnight incarnation of Lord Sri Krishna (8th avatar of Vishnu and speaker of the Bhagavad Gita). Celebrated with fasting till Nishita Kaal, Jhula, and Panchamrit Abhishek.",
            "bn": "ভগবান শ্রীকৃষ্ণের মথুরায় গভীর নিশীথে পুণ্য আবির্ভাব তিথি। সারাদিন উপবাস, মধ্যরাত্রিতে গোপাল অভিষেক, ঝুলন ও মাখন-মিশ্রি ভোগ।",
            "hi": "रोहिणी संयोग और निशीथ काल में भगवान श्री कृष्ण का पावन प्राकट्य। दिनभर व्रत, मध्यरात्रि पंचामृत अभिषेक और माखन-मिश्री भोग।",
        },
        "remedy": {
            "en": "Moon & Progeny Blessing (Sutra): Offer Tulsi leaf with Makhan-Mishri & silver flute to Bal Gopal for children's wellbeing.",
            "bn": "সন্তান ও চন্দ্র কৃপা: নাড়ুগোপালকে তুলসীপত্রসহ মাখন-মিশ্রি নিবেদন করলে গৃহে সুখ ও সন্তানের উন্নতি হয়।",
            "hi": "संतान व चंद्र बल: बाल गोपाल को तुलसी दल सहित माखन-मिश्री अर्पित करने से संतान व पारिवारिक सुख बढ़ता है।",
        },
        "rituals": {
            "en": ["Fast calmly through daytime till midnight Janmotsav", "Abhishek of Bal Gopal with Panchamrit using conch shell", "Offer Makhan, Mishri, Dhaniya Panjiri & Tulsi", "Chant Hare Krishna Mahamantra & Gita Chapter 4"],
            "bn": ["মধ্যরাত্রি পর্যন্ত উপবাস ও হরিনাম সংকীর্তন", "শঙ্খ দিয়ে গোপালের পঞ্চামৃত অভিষেক", "তুলসীসহ মাখন-মিশ্রি ও তালক্ষীর ভোগ", "হরে কৃষ্ণ মহামন্ত্র ও গীতা চতুর্থ অধ্যায় পাঠ"],
            "hi": ["मध्यरात्रि तक व्रत व कृष्ण भजन कीर्तन", "शंख द्वारा पंचामृत व गंगाजल अभिषेक", "तुलसी दल सहित माखन-मिश्री व धनिए की पंजीरी भोग", "हरे कृष्ण महामंत्र जप व आरती"],
        },
    },
    {
        "id": "ganesh-chaturthi",
        "name": {"en": "Ganesh Chaturthi (Vinayaka Chavithi)", "bn": "শ্রীগণেশ চতুর্থী", "hi": "गणेश चतुर्थी (विनायक चतुर्थी)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 5,
        "tithi_idx": 3,
        "vyapti": "madhyahna",
        "tithi_desc": {"en": "Bhadrapada Shukla Chaturthi (Madhyahna)", "bn": "ভাদ্র শুক্লা চতুর্থী (মধ্যাহ্ন)", "hi": "भाद्रपद शुक्ल चतुर्थी (मध्याह्न)"},
        "badge": {"en": "Vighnaharta", "bn": "বিঘ্নহর্তা গণেশ", "hi": "विघ्नहर्ता"},
        "accent_color": "#EF4444",
        "shloka": "॥ वक्रतुण्ड महाकाय सूर्यकोटि समप्रभ । निर्विघ्नं कुरु मे देव सर्वकार्येषु सर्वदा ॥",
        "desc": {
            "en": "Midday advent of Lord Ganesha, remover of all obstacles and lord of wisdom. Devotees perform Pranapratistha of eco-friendly clay idols with 21 Durva grass blades & Modak.",
            "bn": "সিদ্ধিদাতা ও বিঘ্নহর্তা শ্রীগণেশের মধ্যাহ্ন আবির্ভাব। মৃন্ময় মূর্তি প্রতিষ্ঠা, ২১টি দূর্বা, রক্তজবা ও মোদক নিবেদনের মহোৎসব।",
            "hi": "बुद्धि व रिद्धि-सिद्धि के दाता भगवान श्री गणेश का प्राकट्य दिवस। मिट्टी की प्रतिमा की प्राण-प्रतिष्ठा, 21 दूर्वा व मोदक अर्पण।",
        },
        "remedy": {
            "en": "Ketu & Obstacle Removal (Lal Kitab + Sutra): Recite Ganapati Atharvashirsha and avoid moon-sighting at night on Shukla Chaturthi.",
            "bn": "কেতু ও বাধা-নাশ উপায়: ২১টি দূর্বা নিবেদন করে গণপতি অথর্বশীর্ষ পাঠ এবং আজ রাতে চন্দ্রদর্শন বর্জন শাস্ত্রসম্মত।",
            "hi": "केतु व विघ्न निवारण: 21 दूर्वा अर्पित कर गणपति अथर्वशीर्ष पाठ करें और भाद्रपद शुक्ल चतुर्थी को चंद्र दर्शन से बचें।",
        },
        "rituals": {
            "en": ["Install clay Ganesha idol facing East in Madhyahna", "Offer 21 fresh Durva grass blades & red hibiscus", "Present steamed Modakas & Laddoos", "Recite Ganapati Atharvashirsha Upanishad"],
            "bn": ["মধ্যাহ্নে পূর্বমুখী মাটির গণেশ মূর্তি স্থাপন", "২১টি দূর্বাঘাস ও লাল জবাফুল সমর্পণ", "মোদক, লাড্ডু ও পঞ্চামৃত ভোগ", "গণপতি অথর্বশীর্ষ ও সঙ্কটনাশন স্তোত্র পাঠ"],
            "hi": ["मध्याह्न काल में मिट्टी के गणेश की स्थापना", "21 दूर्वा दल व लाल गुड़हल अर्पित करें", "मोदक व लड्डू का भोग लगाएं", "गणपति अथर्वशीर्ष का पाठ करें"],
        },
    },
    {
        "id": "mahalaya",
        "name": {"en": "Mahalaya (Sarvapitri Amavasya)", "bn": "মহালয়া (সর্বপিতৃ অমাবস্যা)", "hi": "महालय (सर्वपितृ अमावस्या)"},
        "category": "vrat",
        "calc_type": "lunar_tithi",
        "lunar_month": 5,  # Amanta Bhadrapada Amavasya = Purnimanta Ashvina Amavasya (Pitru Paksha end)
        "purnimanta_month": 6,
        "tithi_idx": 29,
        "vyapti": "aparahna",
        "tithi_desc": {"en": "Pitru Paksha Amavasya (Debipaksha Eve)", "bn": "মহালয়া অমাবস্যা (দেবীপক্ষের সূচনা)", "hi": "सर्वपितृ अमावस्या (पितृ विसर्जन)"},
        "badge": {"en": "Pitru Tarpan & Devi", "bn": "পিতৃতর্পণ ও দেবীপক্ষ", "hi": "पितृपक्ष समापन"},
        "accent_color": "#475569",
        "shloka": "॥ या देवी सर्वभूतेषु मातृरूपेण संस्थिता । नमस्तस्यै नमस्तस्यै नमस्तस्यै नमो नमः ॥",
        "desc": {
            "en": "Culmination of 16-day Pitru Paksha with sacred ancestor Tarpan and Chandi Path heralding Devi Paksha & Durga Puja across Bengal and India.",
            "bn": "পিতৃপক্ষের সমাপ্তি ও দেবীপক্ষের শুভ সূচনা। ভোরবেলা পবিত্র নদীতে তর্পণ, চণ্ডীপাঠ এবং মা দুর্গার আগমনী আবাহন।",
            "hi": "सोलह दिवसीय पितृपक्ष का समापन, समस्त पूर्वजों का तर्पण-श्राद्ध और शक्ति आराधना के नवरात्र पर्व का पावन प्रवेश द्वार।",
        },
        "remedy": {
            "en": "Pitru Dosha & Surya-Rahu Pacification: Offer black sesame + Kusha water facing South in Aparahna and feed crows/cows.",
            "bn": "পিতৃদোষ ও রাহু-সূর্য শান্তি: অপরাহ্নে দক্ষিণমুখী হয়ে কুশ-তিল-জল তর্পণ ও কাক/গরুকে অন্নদান পিতৃআশীর্বাদ এনে দেয়।",
            "hi": "पितृदोष व राहु शांति: दक्षिणमुखी होकर तिल-कुश जल से तर्पण करें व कौवे-गाय को ग्रास दें।",
        },
        "rituals": {
            "en": ["Offer Pitru Tarpan with water & black sesame facing South", "Listen to or recite Mahishasura Mardini / Chandi Path at dawn", "Donate food, cloth & ghee to needy in ancestors' honor", "Light evening earthen lamp outdoors guiding ancestors"],
            "bn": ["প্রভাতে নদী বা জলাশয়ে পিতৃপুরুষদের উদ্দেশ্যে তিল-জল তর্পণ", "ভোরবেলা শ্রীশ্রী চণ্ডীপাঠ ও মহিষাসুরমর্দিনী শ্রবণ", "পিতৃপুরুষের নামে অন্ন-বস্ত্র দান", "সন্ধ্যায় গৃহপ্রাঙ্গণে প্রদীপ প্রজ্জ্বলন"],
            "hi": ["दक्षिण दिशा की ओर मुख कर पितरों को तिल-जल तर्पण", "ब्राह्मण व जरूरतमंदों को सात्विक भोजन व दान", "गाय, कुत्ते व कौवे को पंचबलि ग्रास दें", "सायंकाल मुख्य द्वार पर पितृ-दीप जलाएं"],
        },
    },
    {
        "id": "sharad-navratri",
        "name": {"en": "Sharad Navratri (Ghatasthapana)", "bn": "শারদীয়া নবরাত্রি ও কল্পারম্ভ", "hi": "शारदीय नवरात्रि (घटस्थापना)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,
        "tithi_idx": 0,
        "vyapti": "sunrise",
        "tithi_desc": {"en": "Ashvina Shukla Pratipada", "bn": "আশ্বিন শুক্লা প্রতিপদ", "hi": "अश्विन शुक्ल प्रतिपदा"},
        "badge": {"en": "Nine Nights of Shakti", "bn": "নবরাত্রি সূচনা", "hi": "नवरात्रि आरंभ"},
        "accent_color": "#E11D48",
        "shloka": "॥ या देवी सर्वभूतेषु शक्तिरूपेण संस्थिता । नमस्तस्यै नमस्तस्यै नमस्तस्यै नमो नमः ॥",
        "desc": {
            "en": "Beginning of nine auspicious nights honoring the Navadurga forms of Adi Shakti with Kalash Ghatasthapana, fasting, and Devi Mahatmyam.",
            "bn": "আদি শক্তি মা দুর্গার শারদীয়া নবরাত্রি ও প্রতিপদ কল্পারম্ভ। কলস স্থাপন, নয় দিনের শুদ্ধ সাধনা ও চণ্ডীপাঠের সূচনা।",
            "hi": "आदिशक्ति मां दुर्गा के नौ स्वरूपों की महा-आराधना का शुभारंभ। शुभ मुहूर्त में कलश स्थापना, जौ बोना व नौ दिवसीय व्रत।",
        },
        "remedy": {
            "en": "Navagraha & Shukra Strength: Light pure ghee lamp daily and recite Argala Stotram / Siddha Kunjika Stotra.",
            "bn": "নবগ্রহ ও শুক্র সুরক্ষা: প্রতিদিন সন্ধ্যায় ঘিয়ের প্রদীপ জ্বালিয়ে অর্গলা স্তোত্র ও দেবী কবচ পাঠ করুন।",
            "hi": "नवग्रह व शक्ति रक्षा: प्रतिदिन शुद्ध घी की अखंड ज्योत व अर्गला/कुंजिका स्तोत्र का पाठ करें।",
        },
        "rituals": {
            "en": ["Perform Ghatasthapana with barley seeds & holy water", "Light Akhand Jyoti in South-East or altar center", "Worship Shailputri Maa on Day 1", "Observe sattvic diet avoiding tamasic foods"],
            "bn": ["শুদ্ধ ঘটে গঙ্গাজল ও পঞ্চপল্লব সহ ঘটস্থাপন", "প্রদীপ প্রজ্জ্বলন ও চণ্ডীপাঠ সূচনা", "প্রথমা তিথিতে শৈলপুত্রী দেবীর পূজা", "সাত্ত্বিক ও সংযমী আহার"],
            "hi": ["शुभ मुहूर्त में जौ बोकर घटस्थापना करें", "अखंड ज्योत प्रज्वलित कर शैलपुत्री पूजन करें", "दुर्गा सप्तशती पाठ आरंभ करें", "सात्विक फलाहार व्रत का संकल्प लें"],
        },
    },
    {
        "id": "maha-sashthi",
        "name": {"en": "Durga Puja Maha Sashthi (Bodhon)", "bn": "শারদীয়া মহাষষ্ঠী ও দেবী বোধন", "hi": "दुर्गा पूजा महाषष्ठी व बिल्व निमंत्रण"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,
        "tithi_idx": 5,
        "vyapti": "last_sunrise",
        "tithi_desc": {"en": "Ashvina Shukla Sashthi", "bn": "আশ্বিন শুক্লা মহাষষ্ঠী", "hi": "अश्विन शुक्ल षष्ठी"},
        "badge": {"en": "Devi Bodhon", "bn": "মহাষষ্ঠী বোধন", "hi": "महाषष्ठी"},
        "accent_color": "#E11D48",
        "shloka": "॥ बेलवृक्ष समाश्रित्य स्थिता त्वं परमेश्वरि । देवि श्रीदुर्गे महामाये गृहाणार्घ्यं नमोऽस्तु ते ॥",
        "desc": {
            "en": "Welcoming Maa Durga to Earth with Kalparambha, Bilva Nimantran (invoking Devi under the Bilva tree), and sacred evening Bodhon & Amantran.",
            "bn": "বিল্ববৃক্ষ তলে দেবীর বোধন, অধিবাস ও আমন্ত্রণের মাধ্যমে শারদীয়া দুর্গোৎসবের পুণ্য সূচনা — ঢাকের বাদ্য ও শঙ্খধ্বনিতে মহামায়ার আবাহন।",
            "hi": "बिल्व वृक्ष के नीचे देवी बोधन, कल्पारंभ और आमंत्रण के साथ दुर्गा पूजा महापर्व का भव्य शुभारंभ।",
        },
        "remedy": {
            "en": "Devi Grace & Family Harmony: Offer Bilva leaves, red sandalwood, and yellow/red sacred thread at evening Bodhon.",
            "bn": "মা দুর্গার বোধন আশীর্বাদ: সন্ধ্যায় বিল্ববৃক্ষ বা প্রতিমার সম্মুখে প্রদীপ, লাল সুতো ও চন্দন অর্পণ করে পারিবারিক শান্তি প্রার্থনা করুন।",
            "hi": "माता कृपा उपाय: सायंकाल बेल वृक्ष व देवी के समक्ष घी का दीपक, रोली व चंदन अर्पित करें।",
        },
        "rituals": {
            "en": ["Perform Kalparambha & Devi Bodhon in evening", "Invite Maa Durga at Bilva tree (Amantran & Adhivas)", "Tie yellow Shashthi Devi thread around children's wrist"],
            "bn": ["সকালে কল্পারম্ভ ও সন্ধ্যায় বেলতলায় দেবী বোধন", "আমন্ত্রণ ও অধিবাস পূজা", "সন্তানদের মঙ্গলে ষষ্ঠী সূত্র ধারণ ও চণ্ডীপাঠ"],
            "hi": ["कल्पारंभ व संध्या बिल्व निमंत्रण", "देवी बोधन व अधिवास पूजन", "बच्चों व परिवार के कल्याण की प्रार्थना"],
        },
    },
    {
        "id": "maha-saptami",
        "name": {"en": "Durga Puja Maha Saptami (Navapatrika)", "bn": "শারদীয়া মহাসপ্তমী ও নবপত্রিকা প্রবেশ", "hi": "दुर्गा पूजा महासप्तमी व नवपत्रिका"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,
        "tithi_idx": 6,
        "vyapti": "sunrise",
        "tithi_desc": {"en": "Ashvina Shukla Saptami", "bn": "আশ্বিন শুক্লা মহাসপ্তমী", "hi": "अश्विन शुक्ल सप्तमी"},
        "badge": {"en": "Pran Pratishtha", "bn": "নবপত্রিকা স্নান", "hi": "महासप्तमी"},
        "accent_color": "#DC2626",
        "shloka": "॥ नवपत्रिका वासिन्यै श्रीदुर्गायै नमो नमः ॥",
        "desc": {
            "en": "Morning river bath of Navapatrika (nine sacred plants symbolizing nine forms of Durga — 'Kolabou'), followed by Chakshu Daan and Pran Pratishtha.",
            "bn": "প্রভাতে গঙ্গাতীরে কলাবউ বা নবপত্রিকা স্নান, চক্ষুদান ও প্রাণপ্রতিষ্ঠার মধ্য দিয়ে মৃন্ময়ী প্রতিমায় চিন্ময়ী মায়ের আবির্ভাব ও অঞ্জলি।",
            "hi": "प्रातः नवपत्रिका (नौ दिव्य वनस्पतियों) के महास्नान व प्राण-प्रतिष्ठा द्वारा मां दुर्गा के विग्रह में चैतन्य आवहन।",
        },
        "remedy": {
            "en": "Planetary Balance via 9 Plants: Offer 9 seasonal fruits/flowers at Saptami morning Anjali to harmonize all 9 Navagrahas.",
            "bn": "নবগ্রহ শান্তি (নবপত্রিকা দর্শন): মহাসপ্তমীর সকালে নবপত্রিকা দর্শন ও অঞ্জলি নবগ্রহের অশুভ প্রভাব দূর করে।",
            "hi": "नवग्रह संतुलन: महासप्तमी प्रातः नवपत्रिका दर्शन व 9 प्रकार के फल-पुष्प अर्पण से नवग्रह शांत होते हैं।",
        },
        "rituals": {
            "en": ["Perform sacred river/pond bath of Navapatrika at dawn", "Complete Chakshu Daan & Pran Pratishtha of Maa Durga", "Offer Maha Saptami Pushpanjali"],
            "bn": ["প্রভাতে নবপত্রিকা (কলাবউ) স্নান ও স্থাপন", "চক্ষুদান, প্রাণপ্রতিষ্ঠা ও সপ্তমী বিহিত পূজা", "প্রভাতে পুষ্পাঞ্জলি ও ভোগ নিবেদন"],
            "hi": ["प्रातः नवपत्रिका महास्नान व स्थापना", "देवी नेत्रदान एवं प्राण-प्रतिष्ठा", "सप्तमी पुष्पांजलि व भोग अर्पण"],
        },
    },
    {
        "id": "durga-puja",
        "name": {"en": "Durga Puja Maha Ashtami & Sandhi Puja", "bn": "মহাষ্টমী ও সন্ধিপূজা (৪৮ মিনিট সন্ধিক্ষণ)", "hi": "दुर्गा महाष्टमी एवं संधि पूजा"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,
        "tithi_idx": 7,  # Shukla Ashtami (plus exact Sandhi Puja window between Ashtami & Navami)
        "vyapti": "sandhi_ashtami",
        "tithi_desc": {"en": "Ashvina Shukla Ashtami & Sandhi Kaal", "bn": "আশ্বিন শুক্লা মহাষ্টমী ও সন্ধিক্ষণ", "hi": "अश्विन शुक्ल महाष्टमी एवं संधि काल"},
        "badge": {"en": "Mahishasura Mardini", "bn": "মহাষ্টমী ও সন্ধিপূজা", "hi": "महाष्टमी पर्व"},
        "accent_color": "#BE123C",
        "shloka": "॥ सर्वमङ्गलमाङ्गल्ये शिवे सर्वार्थसाधिके । शरण्ये त्र्यम्बके गौरि नारायणि नमोऽस्तु ते ॥",
        "desc": {
            "en": "Pinnacle of Durga Puja featuring Maha Ashtami Pushpanjali, Kumari Puja, and the sacred 48-minute Sandhi Puja at the exact astronomical Ashtami–Navami junction.",
            "bn": "শারদীয়া দুর্গোৎসবের সর্বশ্রেষ্ঠ ক্ষণ মহাষ্টমী। প্রভাতে অঞ্জলি, কুমারী পূজা এবং অষ্টমী-নবমীর নিখুঁত ৪৮ মিনিটের সন্ধিক্ষণে ১০৮ পদ্মে সন্ধিপূজা।",
            "hi": "शारदीय दुर्गा पूजा का चरम पर्व महाष्टमी व कन्या पूजन। अष्टमी-नवमी के सटीक 48 मिनट के संधिकाल में 108 कमल व दीपों से संधि पूजा।",
        },
        "remedy": {
            "en": "Rahu, Ketu & Fear Removal (Sutra): Light lotus/108 lamps during exact Sandhi Kaal and offer red hibiscus to Devi.",
            "bn": "রাহু-কেতু ও বাধা ধ্বংস: সন্ধিপূজার ৪৮ মিনিটের সন্ধিক্ষণে প্রদীপ প্রজ্জ্বলন ও রক্তজবা পুষ্পাঞ্জলি অসীম সুরক্ষা দেয়।",
            "hi": "राहु-केतु व संकट निवारण: संधि काल के 48 मिनट में दीप जलाकर देवी को लाल गुड़हल अर्पित करने से अभय प्राप्त होता है।",
        },
        "rituals": {
            "en": ["Morning fast & Maha Ashtami Pushpanjali with Bilva leaves", "Perform Kumari Puja honoring young girls", "Light 108 earthen lamps & offer 108 lotuses at exact Sandhi Puja window", "Perform Dhunuchi Arati in evening"],
            "bn": ["মহাষ্টমীর সকালে উপবাস থেকে বেলপাতা-ফুলে পুষ্পাঞ্জলি", "কুমারী পূজা ও মাতৃবন্দনা", "ঠিক সন্ধিক্ষণের ৪৮ মিনিটে ১০৮ প্রদীপ ও ১০৮ পদ্মে চামুণ্ডা পূজা", "সন্ধ্যায় ধুনুচি আরতি"],
            "hi": ["महाष्टमी व्रत एवं बेलपत्र से पुष्पांजलि", "कन्या पूजन व भोजन अर्पण", "सटीक संधि पूजा समय में 108 दीप व कमल अर्पण", "मां दुर्गा की भव्य संध्या आरती"],
        },
    },
    {
        "id": "maha-navami",
        "name": {"en": "Durga Puja Maha Navami (Homa & Yajna)", "bn": "শারদীয়া মহানবমী ও মহাযজ্ঞ", "hi": "दुर्गा महानवमी व हवन"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,
        "tithi_idx": 8,
        "vyapti": "sunrise",
        "tithi_desc": {"en": "Ashvina Shukla Navami", "bn": "আশ্বিন শুক্লা মহানবমী", "hi": "अश्विन शुक्ल नवमी"},
        "badge": {"en": "Maha Homa & Yajna", "bn": "মহানবমী যজ্ঞ", "hi": "महानवमी"},
        "accent_color": "#EA580C",
        "shloka": "॥ नमस्ते शरण्ये शिवे सानुकम्पे नमस्ते जगद्व्यापिके विश्वरूपे ॥",
        "desc": {
            "en": "Ninth day of Shakti worship featuring Maha Navami Pushpanjali, Kanya Pujan (for Siddhidatri Maa), and the grand sacred Homa (fire sacrifice).",
            "bn": "শারদীয়া দুর্গোৎসবের নবমী তিথি — প্রভাতে মহানবমী পূজা, কুমারী/কন্যা পূজন, ১০৮ বলিদান-হোমযজ্ঞ ও সন্ধ্যায় আরতি।",
            "hi": "मां सिद्धिदात्री की आराधना का पावन महानवमी पर्व। प्रातः कन्या पूजन, चंडी हवन (महायज्ञ) एवं भव्य आरती।",
        },
        "remedy": {
            "en": "Mars & Ketu Fire Purification: Perform or attend Navami Homa with pure cow ghee, sesame & Bilva wood; honor young girls with sweets.",
            "bn": "মঙ্গল ও কেতু শুদ্ধি: মহানবমীর হোমযজ্ঞে বেলকাঠ-ঘি-তিল আহুতি এবং কুমারী কন্যাদের মিষ্টি ও বস্ত্র দান কর্মবাধা কাটায়।",
            "hi": "मंगल व केतु शुद्धि: महानवमी हवन में गाय का घी, तिल व बेल समिधा अर्पित कर कन्या पूजन करें।",
        },
        "rituals": {
            "en": ["Perform Maha Navami Pushpanjali & Devi Stuti", "Conduct Kanya Pujan (honoring nine girls)", "Offer Purnahuti in sacred Maha Navami Homa"],
            "bn": ["প্রভাতে মহানবমীর বিহিত পূজা ও পুষ্পাঞ্জলি", "বেলকাঠ ও শুদ্ধ ঘিতে হোম-যজ্ঞ ও পূর্ণাহুতি", "নবমীর মহাভোগ ও সন্ধ্যায় আরতি"],
            "hi": ["महानवमी विशेष पूजन व पुष्पांजलि", "नौ कन्याओं का पूजन व भोज", "हवन में पूर्णाहुति व महाआरती"],
        },
    },
    {
        "id": "dussehra-vijayadashami",
        "name": {"en": "Bijoya Dashami & Dussehra", "bn": "বিজয়া দশমী ও দশেরা", "hi": "विजयादशमी एवं दशहरा"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,
        "tithi_idx": 9,
        "vyapti": "aparahna",
        "tithi_desc": {"en": "Ashvina Shukla Dashami (Aparahna)", "bn": "আশ্বিন শুক্লা দশমী", "hi": "अश्विन शुक्ल दशमी"},
        "badge": {"en": "Triumph of Dharma", "bn": "শুভ বিজয়া", "hi": "विजय पर्व"},
        "accent_color": "#B91C1C",
        "shloka": "॥ रामो राजमणिः सदा विजयते रामं रमेशं भजे ॥",
        "desc": {
            "en": "Culmination of Durga Puja and Navratri celebrating Goddess Durga's victory over Mahishasura and Lord Rama's triumph over Ravana. Observed with Sindoor Khela, Shastra Puja & Bijoya greetings.",
            "bn": "মা দুর্গার দেবীবরণ, সিঁদুর খেলা, বিসর্জন এবং বিজয়া দশমীর প্রীতি কোলাকুলি ও গুরুজন প্রণামের মহোৎসব।",
            "hi": "भगवान श्री राम की रावण पर विजय, अपराजिता व शस्त्र पूजन, सिंदूर खेला और बड़ों से विजया का आशीर्वाद लेने का महापर्व।",
        },
        "remedy": {
            "en": "Shani & Victory Yoga (Aparahna): Worship Shami tree leaves and perform Aparajita Devi prayer in Aparahna.",
            "bn": "শনি ও কর্ম-বিজয় উপায়: অপরাহ্নে অপরাজিতা পূজা ও শমীপত্র অর্পণ নতুন কর্মে সাফল্য এনে দেয়।",
            "hi": "शनि व विजय योग: अपराह्न में शमी वृक्ष और अपराजिता देवी की पूजा करियर व कार्यों में विजय दिलाती है।",
        },
        "rituals": {
            "en": ["Perform Aparajita Puja & Shami tree worship in Aparahna", "Married women perform Sindoor Khela before Visarjan", "Seek elders' blessings (Pronam) & exchange sweets", "Burn symbolic effigies of ego (Ravana Dahan)"],
            "bn": ["অপরাহ্নে অপরাজিতা দেবী পূজা ও দর্পণ বিসর্জন", "দেবীবরণ ও সিঁদুর খেলা", "গুরুজনদের প্রণাম ও ছোটদের স্নেহাশীষ", "বিজয়ার কোলাকুলি ও মিষ্টি বিতরণ"],
            "hi": ["अपराह्न में शस्त्र व अपराजिता देवी पूजन", "सिंदूर खेला व मां की विदाई", "शमी पत्र धारण व बड़ों का चरण स्पर्श", "रावण दहन कर असत्य पर सत्य की विजय स्मरण"],
        },
    },
    {
        "id": "kojagari-lakshmi-puja",
        "name": {"en": "Kojagari Lakshmi Puja & Sharad Purnima", "bn": "কোজাগরী লক্ষ্মীপূজা (শারদ পূর্ণিমা)", "hi": "शरद पूर्णिमा (कोजागरी लक्ष्मी पूजा)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,
        "tithi_idx": 14,
        "vyapti": "nishita",
        "tithi_desc": {"en": "Ashvina Purnima (Midnight Vigil)", "bn": "আশ্বিন কোজাগরী পূর্ণিমা", "hi": "अश्विन शरद पूर्णिमा"},
        "badge": {"en": "Wealth & Moon Nectar", "bn": "ধনলক্ষ্মী পূজা", "hi": "अमृत वर्षा"},
        "accent_color": "#D97706",
        "shloka": "॥ ॐ श्रीं ह्रीं श्रीं कमले कमलालये प्रसीद प्रसीद ॐ महालक्ष्म्यै नमः ॥",
        "desc": {
            "en": "Sacred full moon night of Goddess Mahalakshmi ('Ko Jagarti? — Who stays awake?'). Moon showers 16 kalas of healing nectar onto kheer placed beneath open moonlight.",
            "bn": "বাঙালির ঘরে ঘরে কোজাগরী মা লক্ষ্মীর আরাধনা ও আলপনা। শাস্ত্রমতে আজ ১৬ কলায় পূর্ণ চন্দ্রের অমৃতকণা বর্ষিত হয়।",
            "hi": "मां महालक्ष्मी के रात्रि जागरण की कोजागरी पूर्णिमा। सोलह कलाओं से युक्त चंद्रमा की चांदनी में खीर रखने से आरोग्य व अमृत कृपा मिलती है।",
        },
        "remedy": {
            "en": "Moon & Lakshmi Siddhi (Sutra #56): Place cow-milk Kheer under moonlight in a silver/clean vessel and eat next morning for vitality.",
            "bn": "চন্দ্র-লক্ষ্মী যোগ (সূত্র #৫৬): খোলা আকাশের নিচে চন্দ্রালোকে পায়েস রেখে পরদিন গ্রহণ করলে চন্দ্রদোষ নাশ ও স্বাস্থ্য-ধন বৃদ্ধি হয়।",
            "hi": "चंद्र-लक्ष्मी उपाय (सूत्र #56): चांदनी रात में खुले आकाश के नीचे खीर रखकर प्रातः प्रसाद ग्रहण करने से आरोग्य व धन बढ़ता है।",
        },
        "rituals": {
            "en": ["Draw rice-flour Alpona & Lakshmi footprints at doorway", "Worship Goddess Lakshmi at Nishita / evening with Kauri & owl emblem", "Offer coconut laddoo (Narkel Naru), paddy stalks & Kheer", "Leave Kheer under open moonlight"],
            "bn": ["দরজায় চালের গুঁড়োর আলপনা ও লক্ষ্মীর পদচিহ্ন অঙ্কন", "প্রদোষ ও নিশীথে লক্ষ্মী পাঁচালী পাঠ ও পূজা", "নারকেল নাড়ু, খই, মুড়কি ও পায়েস ভোগ", "চন্দ্রালোকে পায়েস স্থাপন"],
            "hi": ["प्रवेश द्वार पर स्वास्तिक व मां लक्ष्मी के पदचिह्न बनाएं", "रात्रि में महालक्ष्मी स्तोत्र व कनकधारा पाठ", "चांदनी में गाय के दूध की खीर रखें", "रात्रि जागरण कर दीप दान करें"],
        },
    },
    {
        "id": "karwa-chauth",
        "name": {"en": "Karwa Chauth", "bn": "করবা চৌথ ব্রত", "hi": "करवा चौथ व्रत"},
        "category": "vrat",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,  # Amanta Ashvina Krishna Chaturthi = Purnimanta Kartika Krishna Chaturthi
        "purnimanta_month": 7,
        "tithi_idx": 18,
        "vyapti": "chandrodaya",
        "tithi_desc": {"en": "Krishna Chaturthi (Chandrodaya)", "bn": "কৃষ্ণা চতুর্থী (চন্দ্রোদয়)", "hi": "कार्तिक कृष्ण चतुर्थी (चंद्रोदय)"},
        "badge": {"en": "Marital Harmony", "bn": "দাম্পত্য ব্রত", "hi": "अखंड सौभाग्य"},
        "accent_color": "#E11D48",
        "shloka": "॥ नमः शिवायै शर्वाण्यै सौभाग्यं सन्ततिं शुभाम् । प्रयच्छ भक्तियुक्तानां नारीणां हरवल्लभे ॥",
        "desc": {
            "en": "Sacred Nirjala fast observed by married women from sunrise until Moonrise for spouse's longevity, marital bliss, and Goddess Chauth Mata / Shiva-Parvati blessings.",
            "bn": "দাম্পত্য কল্যাণ ও স্বামীর দীর্ঘায়ু কামনায় চন্দ্রোদয় পর্যন্ত নির্জলা উপবাস ও সন্ধ্যায় চন্দ্রকে অর্ঘ্য দানের পবিত্র ব্রত।",
            "hi": "पति की दीर्घायु और अखंड सौभाग्य के लिए सूर्योदय से चंद्रोदय तक निर्जला व्रत एवं चंद्रमा को अर्घ्य देने का पावन पर्व।",
        },
        "remedy": {
            "en": "Venus & Moon Harmony: Offer Arghya to rising Moon through sieve with raw milk & white flowers for relationship harmony.",
            "bn": "শুক্র ও চন্দ্র মঙ্গল: চন্দ্রোদয়ের পর চালুনি ও কাঁচা দুধের অর্ঘ্যে দাম্পত্য সম্পর্ক মধুর ও স্থায়ী হয়।",
            "hi": "शुक्र व चंद्र बल: चंद्रोदय पर चलनी से चंद्र दर्शन कर कच्चे दूध से अर्घ्य देने से दांपत्य प्रेम प्रगाढ़ होता है।",
        },
        "rituals": {
            "en": ["Take dawn Sargi meal before sunrise", "Listen to Karwa Chauth Vrat Katha in afternoon", "Break fast only after local Moonrise sight & Arghya", "Seek spouse & elders' blessings"],
            "bn": ["সূর্যোদয়ের পূর্বে সরগী গ্রহণ করে নির্জলা সংকল্প", "বিকেলে করবা চৌথ ব্রতকথা শ্রবণ", "স্থানীয় চন্দ্রোদয়ের পর চন্দ্রার্ঘ্য দিয়ে উপবাস ভঙ্গ", "গুরুজনদের প্রণাম"],
            "hi": ["सूर्योदय पूर्व सरगी ग्रहण कर व्रत संकल्प", "सायंकाल करवा चौथ व्रत कथा का श्रवण", "स्थानीय चंद्रोदय उपरांत अर्घ्य देकर व्रत खोलें", "बड़ों के चरण स्पर्श कर आशीर्वाद लें"],
        },
    },
    {
        "id": "dhanteras",
        "name": {"en": "Dhanteras (Dhanvantari Trayodashi)", "bn": "ধনতেরাস (ধন্বন্তরি ত্রয়োদশী)", "hi": "धनतेरस (धन्वंतरि जयंती)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,  # Amanta Ashvina Krishna Trayodashi = Purnimanta Kartika Krishna Trayodashi
        "purnimanta_month": 7,
        "tithi_idx": 27,
        "vyapti": "pradosh",
        "tithi_desc": {"en": "Krishna Trayodashi (Pradosh)", "bn": "কৃষ্ণা ত্রয়োদশী (প্রদোষ কাল)", "hi": "कार्तिक कृष्ण त्रयोदशी (प्रदोष)"},
        "badge": {"en": "Health & Wealth", "bn": "ধন ও আরোগ্য", "hi": "धन एवं आरोग्य"},
        "accent_color": "#D97706",
        "shloka": "॥ ॐ नमो भगवते महासुदर्शनाय वासुदेवाय धन्वन्तरये ॥",
        "desc": {
            "en": "Commencement of the 5-day Deepavali festival honoring Lord Dhanvantari (God of Ayurveda), Kubera, and Yama Deepam for health and prosperity.",
            "bn": "দীপাবলি পঞ্চোৎসবের প্রথম দিন — আয়ুর্বেদের জনক ভগবান ধন্বন্তরি ও কুবেরের পূজা, স্বর্ণ-রৌপ্য-পাত্র ক্রয় এবং দক্ষিণমুখী যমদীপ দান।",
            "hi": "पंचदिवसीय दीपोत्सव का प्रथम दिन — आरोग्य देवता भगवान धन्वंतरि व कुबेर जी का पूजन, शुभ धातु क्रय व यम दीपदान।",
        },
        "remedy": {
            "en": "Health & Wealth Protection (Lal Kitab): Light 4-wick mustard-oil Yama Deepam outside doorway facing South in Pradosh Kaal.",
            "bn": "আরোগ্য ও অর্থ রক্ষা: প্রদোষ কালে ঘরের বাইরে দক্ষিণমুখী চৌমুখী প্রদীপ (যমদীপ) জ্বালিয়ে ধনে বীজ ও ধাতু ক্রয় করুন।",
            "hi": "आरोग्य व धन रक्षा: प्रदोष काल में मुख्य द्वार के बाहर दक्षिणमुखी चौमुखी यम दीपक प्रज्वलित करें व साबुत धनिया खरीदें।",
        },
        "rituals": {
            "en": ["Perform Dhanvantari & Kubera Puja during Pradosh Kaal", "Purchase brass/silver utensil, gold, or coriander seeds", "Light South-facing 4-wick Yama Deepam outdoors", "Prepare clean home entrance for Diwali"],
            "bn": ["প্রদোষ কালে ধন্বন্তরি, লক্ষ্মী ও কুবেরের পূজা", "পিতল/রুপোর পাত্র, স্বর্ণ বা গোটা ধনে ক্রয়", "সন্ধ্যায় বাইরে দক্ষিণমুখী যমপ্রদীপ প্রজ্জ্বলন", "ঘর আলোকসজ্জার প্রস্তুতি"],
            "hi": ["प्रदोष काल में धन्वंतरि व कुबेर पूजन", "सोना-चांदी, पीतल के बर्तन या धनिया क्रय करें", "दक्षिण दिशा की ओर यम दीपदान करें", "दीपोत्सव की स्वच्छता व सजावट"],
        },
    },
    {
        "id": "diwali",
        "name": {"en": "Diwali (Lakshmi-Ganesha Puja)", "bn": "দীপাবলি ও মহালক্ষ্মী পূজা", "hi": "दीपावली (महालक्ष्मी पूजन)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,  # Amanta Ashvina Amavasya = Purnimanta Kartika Amavasya
        "tithi_idx": 29,
        "vyapti": "pradosh",
        "tithi_desc": {"en": "Kartika Amavasya (Pradosh Kaal)", "bn": "কার্তিক অমাবস্যা (প্রদোষ কাল)", "hi": "कार्तिक अमावस्या (प्रदोष काल)"},
        "badge": {"en": "Festival of Lights", "bn": "আলোর মহোৎসব", "hi": "दीपोत्सव"},
        "accent_color": "#D97706",
        "shloka": "॥ तमसो मा ज्योतिर्गमय । ॐ श्रीं ह्रीं श्रीं कमले कमलालये प्रसीद प्रसीद ॥",
        "desc": {
            "en": "Grand Festival of Lights celebrating Lord Rama's return to Ayodhya and Pradosh Kaal Lakshmi-Ganesha-Kuber Puja for auspicious wealth and wisdom.",
            "bn": "তমসো মা জ্যোতির্গময় — প্রদোষ কালে মা মহালক্ষ্মী, গণেশ ও কুবের পূজা এবং গৃহ জুড়ে সারিবদ্ধ দীপাবলির প্রদীপ প্রজ্বলন।",
            "hi": "श्री राम के अयोध्या आगमन का महापर्व। प्रदोष व स्थिर लग्न में महालक्ष्मी, गणेश व कुबेर पूजन तथा संपूर्ण घर का दीप-अलंकृतीकरण।",
        },
        "remedy": {
            "en": "Sarva-Graha Illumination (Siddh Sutra): Light earthen ghee/mustard diyas in every corner and keep a clay piggy bank in the West direction.",
            "bn": "সর্বগ্রহ ও লক্ষ্মী কৃপা: প্রতিটি ঘরে ঘিয়ের প্রদীপ ও পশ্চিম কোণে মাটির ভাঁড়ে সঞ্চয় স্থাপন করলে অর্থ-স্থায়িত্ব বাড়ে।",
            "hi": "लक्ष्मी-गणेश सिद्धि: घर के हर कोने में घी/तिल के दीपक जलाएं तथा पश्चिम दिशा में मिट्टी की गुल्लक में धन संचय प्रारंभ करें।",
        },
        "rituals": {
            "en": ["Illuminate residence with rows of earthen oil/ghee Diyas", "Perform Lakshmi-Ganesha-Kuber Puja in Pradosh Kaal", "Recite Shri Suktam & Kanakadhara Stotram", "Draw door rangoli/Alpona & share sweets"],
            "bn": ["ঘরের সর্বত্র সারি সারি মাটির প্রদীপ প্রজ্বলন", "প্রদোষে অলক্ষ্মী বিদায় ও লক্ষ্মী-গণেশ পূজা", "শ্রীসূক্ত ও লক্ষ্মী পাঁচালি পাঠ", "দরজায় আলপনা ও মিষ্টি বিতরণ"],
            "hi": ["प्रदोष व स्थिर लग्न में लक्ष्मी-गणेश-कुबेर पूजन", "घर के प्रत्येक कोने में मिट्टी के दीपक प्रज्वलित करें", "द्वार पर शुभ लाभ, स्वास्तिक व रंगोली सजाएं", "श्री सूक्त व आरती उपरांत प्रसाद वितरण"],
        },
    },
    {
        "id": "kali-puja",
        "name": {"en": "Shyama Kali Puja (Nishita Kaal)", "bn": "শ্রীশ্রী শ্যামা কালীপূজা (নিশীথ কাল)", "hi": "श्यामा काली पूजा (निशीथ काल)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 6,
        "tithi_idx": 29,
        "vyapti": "nishita",
        "tithi_desc": {"en": "Amavasya Nishita Kaal (Shyama Puja)", "bn": "অমাবস্যা নিশীথ কাল (শ্যামা পূজা)", "hi": "अमावस्या निशीथ काल (काली पूजा)"},
        "badge": {"en": "Shyama Puja", "bn": "শ্যামা কালীপূজা", "hi": "निशीथ काली"},
        "accent_color": "#7C3AED",
        "shloka": "॥ क्रीं कालिकायै नमः । जयन्ती मङ्गला काली भद्रकाली कपालिनी ॥",
        "desc": {
            "en": "Revered Bengali & Tantrik worship of Dakshina Kali performed strictly in midnight Nishita Kaal when Amavasya prevails at midnight, destroying fear, Rahu-Shani affliction, and darkness.",
            "bn": "বাঙালির অন্যতম শ্রেষ্ঠ মহোৎসব — অমাবস্যার নিশীথ কালে মা শ্যামা কালীর মহাপূজা, ১০৮ প্রদীপ ও রক্তজবা অর্পণ, চণ্ডীপাঠ ও অঞ্জলি।",
            "hi": "बंगाल व तंत्र परंपरा की पावन निशीथ काली पूजा। अमावस्या की अर्धरात्रि में मां दक्षिणा काली की अर्चना राहु-शनि व सर्वबाधा का नाश करती है।",
        },
        "remedy": {
            "en": "Rahu, Shani & Fear Removal (Lal Kitab): Offer 108 red hibiscus garland & mustard-oil lamp in Nishita Kaal; recite Kali Kavach.",
            "bn": "রাহু-শনি ও অশুভ নাশ: নিশীথ কালে ১০৮ রক্তজবার মালা ও সর্ষের তেলের প্রদীপ নিবেদন করে কালী কবচ পাঠ করুন।",
            "hi": "राहु-शनि व भय मुक्ति: निशीथ काल में मां काली को लाल गुड़हल की माला व सरसों के तेल का दीप अर्पित करें।",
        },
        "rituals": {
            "en": ["Fast during daytime & purify puja altar", "Worship Dakshina Kali strictly in midnight Nishita Kaal", "Offer red hibiscus flowers, sweets & lotus", "Chant Kali Sahasranama or Adya Stotram"],
            "bn": ["দিনের বেলা উপবাস ও নিশীথে মহাপূজার সংকল্প", "রক্তজবা মালা, বেলপাতা ও কারণ/পঞ্চমকার ভোগ অর্পণ", "চৌদ্দ শাক ও চৌদ্দ প্রদীপ (ভূত চতুর্দশী পূর্বদিন) পালন", "নিশীথে পুষ্পাঞ্জলি ও আরতি"],
            "hi": ["दिन में उपवास व रात्रि निशीथ काल में महापूजा", "लाल गुड़हल की माला व नैवेद्य अर्पण", "काली सहस्रनाम व स्तोत्र पाठ", "अर्धरात्रि आरती व प्रसाद वितरण"],
        },
    },
    {
        "id": "bhai-dooj",
        "name": {"en": "Bhai Dooj (Bhai Phonta / Yama Dwitiya)", "bn": "ভাইফোঁটা (ভ্রাতৃদ্বিতীয়া)", "hi": "भाई दूज (यम द्वितीया)"},
        "category": "major",
        "calc_type": "lunar_tithi",
        "lunar_month": 7,
        "tithi_idx": 1,
        "vyapti": "aparahna",
        "tithi_desc": {"en": "Kartika Shukla Dwitiya", "bn": "কার্তিক শুক্লা ভ্রাতৃদ্বিতীয়া", "hi": "कार्तिक शुक्ल द्वितीया"},
        "badge": {"en": "Sibling Grace", "bn": "ভ্রাতৃদ্বিতীয়া", "hi": "भ्रातृ स्नेह"},
        "accent_color": "#0EA5E9",
        "shloka": "॥ ভাইয়ের কপালে দিলাম ফোঁটা, যমের দুয়ারে পড়ল কাঁটা ॥",
        "desc": {
            "en": "Sacred day honoring brother-sister love and Yama-Yamuna's blessing. Sisters apply sandalwood/kajal/yogurt tilak (Phonta) praying for their brothers' immortality.",
            "bn": "ভাইয়ের দীর্ঘায়ু কামনায় বোনদের চন্দন-দই-কাজলের ফোঁটা দান ('ভাইয়ের কপালে দিলাম ফোঁটা, যমের দুয়ারে পড়ল কাঁটা') ও আনন্দভোজ।",
            "hi": "यम और यमुना के स्नेह से जुड़ा पावन भ्रातृद्वितीया पर्व। बहनें भाई के मस्तक पर रोली-अक्षत का तिलक कर दीर्घायु की प्रार्थना करती हैं।",
        },
        "remedy": {
            "en": "Yama & Mars Shield: Apply white sandalwood + kajal/curd Phonta in Aparahna and exchange gifts harmoniously.",
            "bn": "দীর্ঘায়ু ও ভ্রাতৃ-মঙ্গল: অপরাহ্নে শ্বেতচন্দন, দই ও কাজলের ফোঁটা দিয়ে প্রীতি-উপহার বিনিময় করুন।",
            "hi": "यम-यमुना कृपा: अपराह्न मुहूर्त में चंदन-रोली तिलक कर मिष्ठान्न व उपहार आदान-प्रदान करें।",
        },
        "rituals": {
            "en": ["Perform Bhai Phonta / Tikka ritual during Aparahna", "Place paddy, Durva & diya around brother's seat", "Apply sandalwood, yogurt & kajal tilak", "Serve festive lunch & exchange heartfelt gifts"],
            "bn": ["অপরাহ্নে আসনে ধান-দূর্বা, শঙ্খ ও প্রদীপ স্থাপন", "চন্দন, দই ও কাজল দিয়ে ভাইয়ের কপালে ফোঁটা", "ভাই ও বোনদের প্রীতি-উপহার বিনিময়", "মধ্যাহ্নভোজ ও মিষ্টিমুখ"],
            "hi": ["अपराह्न में भाई को आसन पर बैठाकर आरती व तिलक करें", "रोली, अक्षत व गोला भेंट करें", "मिष्ठान्न खिलाकर दीर्घायु की कामना करें", "स्नेहपूर्ण उपहार दें"],
        },
    },
    {
        "id": "chhath-puja",
        "name": {"en": "Chhath Puja (Surya Shashthi)", "bn": "ছট পূজা (সূর্য ষষ্ঠী)", "hi": "छठ पूजा (सूर्य षष्ठी)"},
        "category": "vrat",
        "calc_type": "lunar_tithi",
        "lunar_month": 7,
        "tithi_idx": 5,
        "vyapti": "arghya",
        "tithi_desc": {"en": "Kartika Shukla Shashthi", "bn": "কার্তিক শুক্লা ষষ্ঠী", "hi": "कार्तिक शुक्ल षष्ठी"},
        "badge": {"en": "Sun God Worship", "bn": "সূর্যদেব ও ছটী মাইয়া", "hi": "महापर्व छठ"},
        "accent_color": "#EA580C",
        "shloka": "॥ ॐ एहि सूर्य सहस्त्रांशो तेजोराशे जगत्पते । अनुकम्पय मां भक्त्या गृहाणार्घ्यं दिवाकर ॥",
        "desc": {
            "en": "Four-day Vedic mahaparva dedicated to Surya Bhagavan and Chhathi Maiya featuring 36-hour Nirjala fast and Arghya to both setting and next morning's rising Sun.",
            "bn": "প্রত্যক্ষ দেবতা সূর্য ও ছটী মাইয়ার চার দিনের মহাব্রত — নহায়-খায়, খরনা, অস্তগামী সূর্যকে সন্ধ্যা অর্ঘ্য ও পরদিন প্রভাতে উদীয়মান সূর্যকে ঊষা অর্ঘ্য।",
            "hi": "प्रत्यक्ष देव भगवान सूर्य व छठी मइया की उपासना का चार दिवसीय महापर्व — नहाय-खाय, खरना, सायंकालीन अर्घ्य एवं उषा अर्घ्य।",
        },
        "remedy": {
            "en": "Surya, Health & Progeny Blessing (Sutra): Offer raw cow milk + water Arghya standing in river/pond facing Sun cleanly.",
            "bn": "সূর্য, স্বাস্থ্য ও সন্তান মঙ্গল: সূর্যকে কাঁচা দুধ ও জলের অর্ঘ্য নিবেদন করলে নেত্র, অস্থি ও সন্তান-ভাগ্য সুদৃঢ় হয়।",
            "hi": "सूर्य, स्वास्थ्य व संतान कृपा: जल में खड़े होकर सूर्य को कच्चे दूध व जल का अर्घ्य देने से आरोग्य व संतान सुख बढ़ता है।",
        },
        "rituals": {
            "en": ["Four-day austerity: Nahay-Khay, Kharna, Sandhya & Usha Arghya", "Prepare pure Thekua in ghee & jaggery on clean stove", "Arrange seasonal fruits & sugarcane in bamboo Soop", "Offer Arghya to setting & next morning's rising Sun"],
            "bn": ["চার দিনের সংযম: নহায়-খায়, খরনা, সন্ধ্যা অর্ঘ্য ও ঊষা অর্ঘ্য", "শুদ্ধ ঘি ও গুড়ে পবিত্র ঠেকুয়া প্রসাদ", "বাঁশের ডালা ও কুলোয় ফল, আখ ও প্রদীপ সাজানো", "জলে দাঁড়িয়ে অস্ত ও উদয়কালীন সূর্যার্ঘ্য"],
            "hi": ["चार दिवसीय व्रत: नहाय-खाय, खरना, संध्या व उषा अर्घ्य", "शुद्ध घी व गुड़ से पवित्र ठेकुआ प्रसाद निर्माण", "बांस के सूप व दउरा में फल व गन्ना सजाएं", "अस्ताचल व उदीयमान सूर्य को अर्घ्य"],
        },
    },
    {
        "id": "devutthana-ekadashi",
        "name": {"en": "Devutthana (Prabodhini) Ekadashi & Tulsi Vivah", "bn": "দেবউত্থান একাদশী ও তুলসী বিবাহ", "hi": "देवउठनी एकादशी एवं तुलसी विवाह"},
        "category": "ekadashi",
        "calc_type": "lunar_tithi",
        "lunar_month": 7,
        "tithi_idx": 10,
        "vyapti": "ekadashi",
        "tithi_desc": {"en": "Kartika Shukla Ekadashi", "bn": "কার্তিক শুক্লা একাদশী", "hi": "कार्तिक शुक्ल एकादशी"},
        "badge": {"en": "Auspicious Awakened", "bn": "মহা একাদশী", "hi": "तुलसी विवाह"},
        "accent_color": "#10B981",
        "shloka": "॥ उत्तिष्ठोत्तिष्ठ गोविन्द त्यज निद्रां जगत्पते । त्वयि सुप्ते जगत्सुप्तमुत्थिते चोत्थितं जगत् ॥",
        "desc": {
            "en": "Lord Vishnu awakens from Chaturmas cosmic slumber. Devotees perform Tulsi Vivah with Lord Shaligram, unlocking auspicious marriage & Griha Pravesh muhurats.",
            "bn": "চাতুর্মাস্যের পর শ্রীশ্রী হরির যোগনিদ্রা ভঙ্গ। তুলসী মঞ্চে শালগ্রাম শিলার সাথে তুলসী দেবীর বিবাহ ও শুভ মাঙ্গলিক কাজের সূচনা।",
            "hi": "चार माह के चातुर्मास पश्चात भगवान विष्णु का जागरण। तुलसी-शालिग्राम विवाह तथा सभी मांगलिक विवाह मुहूर्तों का पुनरारंभ।",
        },
        "remedy": {
            "en": "Vishnu & Marital Harmony: Light ghee lamp beneath Tulsi plant in evening and break fast in next morning's Parana window.",
            "bn": "বিষ্ণু ও দাম্পত্য মঙ্গল: সন্ধ্যায় তুলসী তলায় ঘিয়ের প্রদীপ জ্বালিয়ে পরদিন নির্দিষ্ট দ্বাদশী পারণ সময়ে ব্রত ভঙ্গ করুন।",
            "hi": "विष्णु व दांपत्य कृपा: संध्या में तुलसी जी के समक्ष घी का दीपक जलाकर अगले दिन शुभ पारण काल में व्रत खोलें।",
        },
        "rituals": {
            "en": ["Wake Lord Vishnu chanting awakening shlokas & blowing conch", "Solemnize Tulsi–Shaligram wedding", "Offer sugarcane, Ber & seasonal produce", "Observe grain-free fast & break at Parana time"],
            "bn": ["শঙ্খ ও ঘণ্টা বাজিয়ে নারায়ণের জাগরণ বন্দনা", "তুলসী মঞ্চ সাজিয়ে শালগ্রাম-তুলসী বিবাহ", "আখ, পানিফল ও ফলমূল নিবেদন", "অন্ন-বর্জিত উপবাস ও পরদিন পারণ"],
            "hi": ["शंख-घंटा ध्वनि से श्रीहरि का जागरण", "तुलसी-शालिग्राम मंगल विवाह", "गन्ना, सिंघाड़ा व आंवला अर्पण", "अन्न त्याग व्रत व पारण समय में फलाहार समाप्त"],
        },
    },
    {
        "id": "gita-jayanti",
        "name": {"en": "Gita Jayanti (Mokshada Ekadashi)", "bn": "গীতা জয়ন্তী (মোক্ষদা একাদশী)", "hi": "गीता जयंती (मोक्षदा एकादशी)"},
        "category": "jayanti",
        "calc_type": "lunar_tithi",
        "lunar_month": 8,
        "tithi_idx": 10,
        "vyapti": "ekadashi",
        "tithi_desc": {"en": "Margashirsha Shukla Ekadashi", "bn": "অগ্রহায়ণ (মার্গশীর্ষ) শুক্লা একাদশী", "hi": "मार्गशीर्ष शुक्ल एकादशी"},
        "badge": {"en": "Eternal Wisdom", "bn": "গীতা জয়ন্তী", "hi": "गीता ज्ञान"},
        "accent_color": "#8B5CF6",
        "shloka": "॥ यदा यदा हि धर्मस्य ग्लानिर्भवति भारत । अभ्युत्थानमधर्मस्य तदात्मानं सृजाम्यहम् ॥",
        "desc": {
            "en": "Sacred anniversary of the Bhagavad Gita revealed by Lord Krishna to Arjuna at Kurukshetra, coinciding with Mokshada Ekadashi.",
            "bn": "কুরুক্ষেত্র রণাঙ্গনে ভগবান শ্রীকৃষ্ণের মুখনিঃসৃত অমর শ্রীমদ্ভগবদ্গীতা উপদেশের শুভ আবির্ভাব তিথি ও মোক্ষদা একাদশী।",
            "hi": "कुरुक्षेत्र में भगवान श्री कृष्ण द्वारा अर्जुन को दिए गए श्रीमद्भगवद्गीता उपदेश का पावन प्राकट्य दिवस एवं मोक्षदा एकादशी व्रत।",
        },
        "remedy": {
            "en": "Jupiter & Dharma Clarity: Recite Bhagavad Gita Chapter 12/15 and gift a Gita book to a sincere student.",
            "bn": "ধর্ম ও গুরু-কৃপা: শ্রীমদ্ভগবদ্গীতার দ্বাদশ বা পঞ্চদশ অধ্যায় পাঠ এবং গীতা গ্রন্থ দান মানসিক দ্বন্দ্ব ও পিতৃ-বাধা দূর করে।",
            "hi": "धर्म व ज्ञान बल: श्रीमद्भगवद्गीता के 12वें या 15वें अध्याय का पाठ व पुस्तक भेंट करने से पितृ व निर्णय बाधा दूर होती है।",
        },
        "rituals": {
            "en": ["Worship the sacred Bhagavad Gita with flowers & lamp", "Recite all 18 chapters or selected Gita verses", "Observe Ekadashi fast for ancestors' liberation", "Share copies of the Gita with students"],
            "bn": ["পুষ্প-চন্দনে শ্রীমদ্ভগবদ্গীতা গ্রন্থ পূজা", "গীতা অধ্যায় পাঠ ও শ্রবণ", "একাদশীর অন্নহীন ব্রত পালন ও পরদিন পারণ", "ভক্ত ও শিক্ষার্থীদের গীতা উপহার দান"],
            "hi": ["गीता ग्रंथ का रोली-चंदन से पूजन", "श्रीमद्भगवद्गीता के अध्यायों का सस्वर पाठ", "पितरों की शांति हेतु एकादशी उपवास व पारण", "विद्यार्थियों को गीता भेंट करें"],
        },
    },
]


# ------------------------------------------------------------------ Ephemeris Finding Primitives
def _all_new_moons(year: int) -> list[float]:
    """Finds exact New Moon (Amavasya) JDs spanning late year-1 through early year+1."""
    jd = swe.julday(year - 1, 10, 15, 0.0)
    jd_end = swe.julday(year + 1, 3, 15, 0.0)
    prev = _sun_moon_elon(jd)[2]
    out: list[float] = []
    while jd < jd_end:
        nxt = jd + 1.0
        cur = _sun_moon_elon(nxt)[2]
        if prev > 300.0 and cur < 60.0:
            a, b = jd, nxt
            for _ in range(25):
                mid = (a + b) / 2.0
                if _sun_moon_elon(mid)[2] > 180.0:
                    a = mid
                else:
                    b = mid
            out.append(b)
        prev = cur
        jd = nxt
    return out


def _compute_lunations(year: int) -> list[dict[str, Any]]:
    """Builds exact Amanta lunations with Adhika Masa detection."""
    nms = _all_new_moons(year)
    lunations: list[dict[str, Any]] = []
    for i in range(len(nms) - 1):
        a, b = nms[i], nms[i + 1]
        sa = int((swe.calc_ut(a, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360.0) // 30.0) % 12
        sb = int((swe.calc_ut(b, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360.0) // 30.0) % 12
        is_adhika = sa == sb
        # Normal Amanta month is named after the Sankranti that completes in it (sb % 12).
        # If no Sankranti falls inside [a, b], it is Adhika Masa preceding month (sa + 1) % 12.
        amanta_idx = (sa + 1) % 12 if is_adhika else sb
        lunations.append({
            "jd_start": a,
            "jd_end": b,
            "amanta_idx": amanta_idx,
            "is_adhika": is_adhika,
        })
    return lunations


def _find_tithi_interval(jd_start: float, jd_end: float, tithi_idx: int) -> tuple[float, float] | None:
    """Exact [start_jd, end_jd] where Moon-Sun elongation lies in [t*12, (t+1)*12]."""
    if tithi_idx == 29:
        target_start = 348.0
        jd = jd_end - 2.5
        t_s = jd_end - 1.0
        prev = _sun_moon_elon(jd)[2]
        while jd < jd_end:
            nxt = min(jd + 0.25, jd_end)
            cur = _sun_moon_elon(nxt)[2]
            if prev < target_start <= cur or (prev < target_start and cur < 60.0):
                a, b = jd, nxt
                for _ in range(20):
                    mid = (a + b) / 2.0
                    el = _sun_moon_elon(mid)[2]
                    if el < target_start and el > 60.0:
                        a = mid
                    else:
                        b = mid
                t_s = b
                break
            prev = cur
            jd = nxt
        return (t_s, jd_end)

    if tithi_idx == 0:
        t_s = jd_start
        target_end = 12.0
        jd = jd_start
        limit = min(jd_end, jd_start + 2.5)
        while jd < limit:
            nxt = min(jd + 0.25, limit)
            cur = _sun_moon_elon(nxt)[2]
            if cur >= target_end:
                a, b = jd, nxt
                for _ in range(20):
                    mid = (a + b) / 2.0
                    if _sun_moon_elon(mid)[2] < target_end:
                        a = mid
                    else:
                        b = mid
                return (t_s, b)
            jd = nxt
        return (t_s, jd_start + 1.0)

    low = float(tithi_idx * 12)
    high = float((tithi_idx + 1) * 12)
    t_s: float | None = None
    t_e: float | None = None
    # A tithi never comes more than a day and a half earlier than the average month has it.
    jd = max(jd_start, jd_start + tithi_idx * (jd_end - jd_start) / 30.0 - 1.5)
    prev = _sun_moon_elon(jd)[2]
    while jd < jd_end:
        nxt = min(jd + 0.25, jd_end)
        cur = _sun_moon_elon(nxt)[2]
        if t_s is None and prev < low <= cur:
            a, b = jd, nxt
            for _ in range(20):
                mid = (a + b) / 2.0
                if _sun_moon_elon(mid)[2] < low:
                    a = mid
                else:
                    b = mid
            t_s = b
        if t_e is None and prev < high <= cur:
            a, b = jd, nxt
            for _ in range(20):
                mid = (a + b) / 2.0
                if _sun_moon_elon(mid)[2] < high:
                    a = mid
                else:
                    b = mid
            t_e = b
            break
        prev = cur
        jd = nxt
    if t_s is None or t_e is None:
        return None
    return (t_s, t_e)


def _find_bhadra_on_purnima(t_s: float, t_e: float) -> tuple[float, float]:
    """Finds Bhadra (Vishti Karana) on Shukla Purnima, which covers first half 168..174 deg."""
    target = 174.0
    a, b = t_s, t_e
    for _ in range(20):
        mid = (a + b) / 2.0
        if _sun_moon_elon(mid)[2] < target:
            a = mid
        else:
            b = mid
    return (t_s, b)


def _find_solar_ingress_jd(target_deg: float, year: int, window_month: int) -> float:
    """Exact JD to the minute when sidereal Sun crosses target_deg."""
    start_d = date(year, window_month, 10)
    end_d = date(year, window_month, 21)
    jd = swe.julday(start_d.year, start_d.month, start_d.day, 0.0)
    jd_end = swe.julday(end_d.year, end_d.month, end_d.day, 23.0)
    prev = swe.calc_ut(jd, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360.0
    while jd < jd_end:
        nxt = jd + 0.5
        cur = swe.calc_ut(nxt, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360.0
        crossed = (prev > 350.0 and cur < 15.0) if target_deg == 0.0 else (prev < target_deg <= cur)
        if crossed:
            a, b = jd, nxt
            for _ in range(22):
                mid = (a + b) / 2.0
                m_lon = swe.calc_ut(mid, swe.SUN, swe.FLG_SIDEREAL)[0][0] % 360.0
                before = (m_lon > 350.0) if target_deg == 0.0 else (m_lon < target_deg)
                if before:
                    a = mid
                else:
                    b = mid
            return b
        prev = cur
        jd = nxt
    return swe.julday(year, window_month, 14, 6.0)


def _nakshatra_at_jd(jd: float) -> dict[str, str]:
    m_lon = swe.calc_ut(jd, swe.MOON, swe.FLG_SIDEREAL)[0][0] % 360.0
    idx = int(m_lon // (360.0 / 27.0)) % 27
    en, bn, hi = NAKSHATRAS_TRI[idx]
    return {"en": en, "bn": bn, "hi": hi}


def _tithi_end(after: float, target: float) -> float:
    """When the Moon next stands `target` degrees ahead of the Sun, within two days."""
    a, b = after, after + 2.0  # new to full Moon takes 13.9 to 15.6 days
    for _ in range(27):
        mid = (a + b) / 2.0
        if (_sun_moon_elon(mid)[2] - target) % 360.0 > 180.0:
            a = mid
        else:
            b = mid
    return b


def _ekadashi_parana(
    fast_day: date, ekadashi_end: float, lat: float, lon: float, tz: tzinfo
) -> tuple[float, float]:
    """When to break an Ekadashi fast.

    On the next day, after sunrise and inside Dwadashi, but never in Hari Vasara
    (the first quarter of Dwadashi). Morning is best, midday is avoided, so a
    late Hari Vasara moves it to the afternoon.
    """
    dwadashi_end = _tithi_end(ekadashi_end, (_sun_moon_elon(ekadashi_end)[2] + 12.0) % 360.0)
    hari_end = ekadashi_end + (dwadashi_end - ekadashi_end) / 4.0
    day = fast_day + timedelta(days=1)
    st = _sun_times_local(day, lat, lon, tz)
    if hari_end >= st["sunset"]:
        day += timedelta(days=1)
        st = _sun_times_local(day, lat, lon, tz)
    rise = st["sunrise"]
    morning_end = rise + (st["sunset"] - rise) / 5.0
    if dwadashi_end <= rise + 10.0 / 1440.0:  # Dwadashi is over: eat right after sunrise
        return rise, morning_end
    if hari_end <= morning_end - 10.0 / 1440.0:
        return max(rise, hari_end), min(morning_end, dwadashi_end)
    start = max(st["aparahna_start"], hari_end)
    end = st["aparahna_end"] if start < st["aparahna_end"] - 10.0 / 1440.0 else st["sunset"]
    return start, max(start, min(end, dwadashi_end))


class _Chosen(NamedTuple):
    day: date
    muhurat: dict[str, str]
    parana: dict[str, str]
    caution: dict[str, str]
    ref_jd: float
    times: list[FestivalTime]
    note: dict[str, str]


def _said(en: str, bn: str, hi: str, value: str) -> dict[str, str]:
    return {"en": f"{en}: {value}", "bn": f"{bn}: {value}", "hi": f"{hi}: {value}"}


def _select_day_and_muhurat(
    t_s: float,
    t_e: float,
    *,
    vyapti: str,
    lat: float,
    lon: float,
    tz: tzinfo,
    check_bhadra: bool = False,
    rohini: bool = False,
    min_udaya_min: float = 0.0,
) -> _Chosen:
    """Picks the local day a tithi is kept on, with its puja, fast-breaking and Bhadra times.

    `rohini` is Krishna Janmashtami's rule and `min_udaya_min` is how many minutes
    after sunrise a tithi must last for that day to count.
    """
    d_a = _jd_to_local_dt(t_s, tz).date()
    d_b = _jd_to_local_dt(t_e, tz).date()
    candidates = [d_a + timedelta(days=k) for k in range((d_b - d_a).days + 1)] or [d_a]

    chosen_d = candidates[0]
    chosen_st = _sun_times_local(chosen_d, lat, lon, tz)
    best_score = -1.0

    b_s, b_e = (0.0, 0.0)
    if check_bhadra:
        b_s, b_e = _find_bhadra_on_purnima(t_s, t_e)

    for cd in candidates:
        st = _sun_times_local(cd, lat, lon, tz)
        if vyapti in ("sunrise", "last_sunrise", "ekadashi"):
            if vyapti == "last_sunrise" and t_e >= st["next_sunrise"]:
                continue  # it reaches the next sunrise as well, and that later day is kept
            if t_s <= st["sunrise"] <= t_e - min_udaya_min / 1440.0:
                chosen_d, chosen_st, best_score = cd, st, 2.0
                break
            sc = _overlap(t_s, t_e, st["sunrise"], st["sunset"])
        elif vyapti == "madhyahna":
            sc = _overlap(t_s, t_e, st["madhyahna_start"], st["madhyahna_end"])
        elif vyapti == "aparahna":
            if check_bhadra and b_e > b_s:
                eff_s = b_e
                ap_ov = _overlap(eff_s, t_e, st["aparahna_start"], st["aparahna_end"])
                day_ov = _overlap(eff_s, t_e, st["sunrise"], st["sunset"])
                # Dharmasindhu: Bhadra-free Aparahna wins; if Bhadra spans whole Aparahna on day 1,
                # Bhadra-free Udaya Purnima (>= 2h daytime) on day 2 is prescribed.
                sc = ap_ov * 3.0 + (day_ov if day_ov >= 1.5 / 24.0 else day_ov * 0.25)
            else:
                sc = _overlap(t_s, t_e, st["aparahna_start"], st["aparahna_end"])
        elif vyapti == "pradosh":
            sc = _overlap(t_s, t_e, st["pradosh_start"], st["pradosh_end"])
        elif vyapti == "nishita":
            sc = _overlap(t_s, t_e, st["nishita_start"], st["nishita_end"])
        elif vyapti == "sandhi_ashtami":
            sc = _overlap(t_s, t_e, st["sunrise"], st["sunset"])
            if t_s <= t_e <= st["next_sunrise"] and t_e > st["sunrise"]:
                sc += 1.0
        elif vyapti == "chandrodaya":
            sc = _overlap(t_s, t_e, st["sunset"], st["sunset"] + 4.0 / 24.0)
        elif vyapti == "arghya":
            sc = _overlap(t_s, t_e, st["sunset"] - 1.0 / 24.0, st["sunset"] + 0.5 / 24.0)
        else:
            sc = 1.0 if (t_s <= st["sunrise"] <= t_e) else _overlap(t_s, t_e, st["sunrise"], st["sunset"])
        if sc > best_score:
            best_score, chosen_d, chosen_st = sc, cd, st

    note: dict[str, str] = {}
    if vyapti == "ekadashi":
        # Vaishnavas want Ekadashi already running 96 minutes before sunrise, and take
        # the later day when it spans two sunrises.
        vaishnava = chosen_d
        if t_s > chosen_st["sunrise"] - 96.0 / 1440.0 or t_e >= chosen_st["next_sunrise"]:
            vaishnava += timedelta(days=1)
        if t_s <= chosen_st["sunrise"] <= t_e < chosen_st["next_sunrise"]:
            dwadashi_end = _tithi_end(t_e, (_sun_moon_elon(t_e)[2] + 12.0) % 360.0)
            if dwadashi_end < chosen_st["next_sunrise"] and _jd_to_local_dt(t_s, tz).date() < chosen_d:
                # Dwadashi would be gone by the next sunrise, leaving no time to break the
                # fast, so householders fast a day early.
                vaishnava = max(vaishnava, chosen_d)
                chosen_d -= timedelta(days=1)
                chosen_st = _sun_times_local(chosen_d, lat, lon, tz)
        if vaishnava != chosen_d:
            other = _short_date(vaishnava)
            note = {
                "en": f"Many Vaishnavas keep this fast on {other['en']}.",
                "bn": f"অনেক বৈষ্ণব এই উপবাস রাখেন {other['bn']}।",
                "hi": f"कई वैष्णव यह व्रत {other['hi']} को रखते हैं।",
            }
    if rohini:

        def midnight(st: dict[str, float]) -> float:
            return (st["nishita_start"] + st["nishita_end"]) / 2.0

        # When Ashtami holds the first midnight and Rohini only the second, the day
        # with both Ashtami at sunrise and Rohini at midnight is kept.
        nxt = _sun_times_local(chosen_d + timedelta(days=1), lat, lon, tz)
        if (
            _nakshatra_at_jd(midnight(chosen_st))["en"] != "Rohini"
            and _nakshatra_at_jd(midnight(nxt))["en"] == "Rohini"
            and t_s <= nxt["sunrise"] <= t_e
        ):
            chosen_d, chosen_st = chosen_d + timedelta(days=1), nxt
        if _nakshatra_at_jd(midnight(chosen_st))["en"] == "Rohini":
            note = {
                "en": "The Moon is in Rohini, Krishna's birth star, at midnight.",
                "bn": "মধ্যরাতে চাঁদ থাকে রোহিণী নক্ষত্রে, যা শ্রীকৃষ্ণের জন্মনক্ষত্র।",
                "hi": "मध्यरात्रि में चंद्रमा रोहिणी नक्षत्र में है, जो श्रीकृष्ण का जन्म नक्षत्र है।",
            }

    parana: dict[str, str] = {}
    caution: dict[str, str] = {}
    times = [_time("tithi", tz, t_s, t_e)]
    rise, sunset = chosen_st["sunrise"], chosen_st["sunset"]

    def clipped(name: str) -> tuple[float, float]:
        """The named part of the day while the tithi lasts, or all of it if they miss."""
        a, b = chosen_st[f"{name}_start"], chosen_st[f"{name}_end"]
        lo, hi = max(a, t_s), min(b, t_e)
        return (lo, hi) if hi > lo else (a, b)

    if vyapti == "ekadashi":
        a1, a2 = rise, rise + 2.0 / 24.0
        muhurat = _said("Puja Window", "প্রাতঃ পূজা মুহূর্ত", "प्रातः पूजा मुहूर्त", _fmt_span(a1, a2, tz))
        p1, p2 = _ekadashi_parana(chosen_d, t_e, lat, lon, tz)
        parana = _said(
            "Dwadashi Parana (Next Day)",
            "দ্বাদশী পারণ (পরদিন)",
            "द्वादशी पारण (अगले दिन)",
            _fmt_span(p1, p2, tz),
        )
        times += [_time("puja", tz, a1, a2), _time("parana", tz, p1, p2)]
        ref_jd = rise
    elif vyapti == "madhyahna":
        a1, a2 = clipped("madhyahna")
        muhurat = _said("Madhyahna Puja", "মধ্যাহ্ন পূজা মুহূর্ত", "मध्याह्न पूजा मुहूर्त", _fmt_span(a1, a2, tz))
        times.append(_time("puja", tz, a1, a2))
        ref_jd = (a1 + a2) / 2.0
    elif vyapti == "pradosh":
        a1, a2 = clipped("pradosh")
        muhurat = _said("Pradosh Kaal Puja", "প্রদোষ কাল পূজা", "प्रदोष काल पूजा", _fmt_span(a1, a2, tz))
        times.append(_time("puja", tz, a1, a2))
        ref_jd = (a1 + a2) / 2.0
    elif vyapti == "nishita":
        a1, a2 = chosen_st["nishita_start"], chosen_st["nishita_end"]
        muhurat = _said("Nishita Kaal", "নিশীথ কাল পূজা", "निशीथ काल पूजा", _fmt_span(a1, a2, tz))
        times.append(_time("puja", tz, a1, a2))
        ref_jd = (a1 + a2) / 2.0
    elif vyapti == "sandhi_ashtami":
        a1, a2 = t_e - 24.0 / 1440.0, t_e + 24.0 / 1440.0
        muhurat = _said(
            "Sandhi Puja (48m)", "সন্ধিপূজা ক্ষণ (৪৮ মি.)", "संधि पूजा (48 मिनट)", _fmt_span(a1, a2, tz)
        )
        times.append(_time("sandhi", tz, a1, a2))
        ref_jd = t_e
    elif vyapti == "chandrodaya":
        a1, a2 = chosen_st["pradosh_start"], chosen_st["pradosh_start"] + 1.5 / 24.0
        muhurat = _said("Puja", "সন্ধ্যা পূজা", "पूजा", _fmt_span(a1, a2, tz))
        times.append(_time("puja", tz, a1, a2))
        mr = _moonrise_jd(chosen_d, lat, lon, tz)
        if mr is not None:
            clk = _fmt_clock(mr, tz)
            rises = _said("Moonrise", "চন্দ্রোদয়", "चंद्रोदय", clk)
            muhurat = {k: f"{v} · {rises[k]}" for k, v in muhurat.items()}
            parana = _said("Moonrise (Arghya)", "চন্দ্রোদয় ও অর্ঘ্য", "चंद्रोदय व अर्घ्य", clk)
            times.append(_time("moonrise", tz, mr))
        ref_jd = sunset
    elif vyapti == "arghya":
        next_rise = chosen_st["next_sunrise"]
        sa, ua = _fmt_clock(sunset, tz), _fmt_clock(next_rise, tz)
        muhurat = {
            "en": f"Sandhya Arghya: {sa} | Usha Arghya (Next Day): {ua}",
            "bn": f"সন্ধ্যা অর্ঘ্য: {sa} | ঊষা অর্ঘ্য (পরদিন): {ua}",
            "hi": f"संध्या अर्घ्य: {sa} | उषा अर्घ्य (अगले दिन): {ua}",
        }
        times += [_time("evening_arghya", tz, sunset), _time("morning_arghya", tz, next_rise)]
        ref_jd = sunset
    elif vyapti == "aparahna" and check_bhadra:
        # Rakhi can be tied from sunrise, or the end of Bhadra, until the full moon ends.
        a1 = max(rise, b_e)
        a2 = min(chosen_st["pradosh_end"], t_e)
        if a2 <= a1:
            a1, a2 = chosen_st["aparahna_start"], chosen_st["aparahna_end"]
        muhurat = _said(
            "Bhadra-Free Rakhi Window",
            "ভদ্রা-মুক্ত রাখীবন্ধন মুহূর্ত",
            "भद्रा-मुक्त राखी मुहूर्त",
            _fmt_span(a1, a2, tz),
        )
        times.append(_time("puja", tz, a1, a2))
        ref_jd = (a1 + a2) / 2.0
    elif vyapti == "aparahna":
        a1 = max(chosen_st["aparahna_start"], t_s)
        a2 = min(chosen_st["aparahna_end"], t_e)
        words = ("Aparahna Muhurat", "অপরাহ্ন শুভ মুহূর্ত", "अपराह्न शुभ मुहूर्त")
        if a2 - a1 < 20.0 / 1440.0:
            # The tithi barely touches the afternoon: use the daylight it does cover.
            lo, hi = max(rise, t_s), min(sunset, t_e)
            if hi - lo > a2 - a1:
                a1, a2 = lo, hi
                words = ("Puja Time", "পূজার সময়", "पूजा का समय")
        if a2 <= a1:
            a1, a2 = chosen_st["aparahna_start"], chosen_st["aparahna_end"]
        muhurat = _said(*words, _fmt_span(a1, a2, tz))
        times.append(_time("puja", tz, a1, a2))
        ref_jd = (a1 + a2) / 2.0
    else:
        # The first third of the daylight, once the tithi has begun.
        a1, a2 = max(rise, t_s), min(rise + (sunset - rise) / 3.0, t_e)
        if a2 - a1 < 30.0 / 1440.0:
            a1, a2 = rise, rise + 2.0 / 24.0  # the sunrise tithi rules the whole day
        muhurat = _said("Auspicious Morning", "শুভ প্রাতঃ মুহূর্ত", "शुभ प्रातः मुहूर्त", _fmt_span(a1, a2, tz))
        times.append(_time("puja", tz, a1, a2))
        ref_jd = max(rise, t_s)

    if (
        check_bhadra
        and b_e > b_s
        and _overlap(b_s, b_e, rise - 0.5, chosen_st["next_sunrise"]) > 0.01
    ):
        b_span = _fmt_span(b_s, b_e, tz)
        b_day = _jd_to_local_dt(b_s, tz).date()
        when = {k: "" if b_day == chosen_d else f"{v}, " for k, v in _short_date(b_day).items()}
        bhadra = {
            "en": f"Bhadra (Vishti Karana): {when['en']}{b_span}.",
            "bn": f"ভদ্রা কাল (বিষ্টি করণ): {when['bn']}{b_span}।",
            "hi": f"भद्रा काल (विष्टि करण): {when['hi']}{b_span}।",
        }
        if vyapti == "aparahna" and b_e <= rise:
            note = {
                "en": f"{bhadra['en']} It is over before sunrise, so the whole window is free of it.",
                "bn": f"{bhadra['bn']} সূর্যোদয়ের আগেই তা শেষ, তাই পুরো সময়টাই ভদ্রা-মুক্ত।",
                "hi": f"{bhadra['hi']} वह सूर्योदय से पहले समाप्त है, इसलिए पूरा समय भद्रा-मुक्त है।",
            }
        elif vyapti == "aparahna":
            caution = {
                "en": f"{bhadra['en']} Tie the Rakhi only after Bhadra ends.",
                "bn": f"{bhadra['bn']} ভদ্রা শেষ হওয়ার পরেই রাখী বাঁধুন।",
                "hi": f"{bhadra['hi']} भद्रा समाप्त होने के बाद ही राखी बांधें।",
            }
        else:
            caution = {
                "en": f"{bhadra['en']} Light the Holika fire the evening before, outside Bhadra.",
                "bn": f"{bhadra['bn']} আগের সন্ধ্যায় ভদ্রা এড়িয়ে হোলিকা দহন করুন।",
                "hi": f"{bhadra['hi']} पिछली शाम भद्रा से बचकर होलिका दहन करें।",
            }
        times.append(_time("bhadra", tz, b_s, b_e))

    return _Chosen(chosen_d, muhurat, parana, caution, ref_jd, times, note)


def _punya_kaal(
    sign: int, ingress: float, lat: float, lon: float, tz: tzinfo
) -> tuple[date, float, float]:
    """The day and hours for bathing and giving when the Sun enters a sign.

    The four fixed signs count the hours before the entry, the four dual signs the
    hours after, Aries and Libra both. Cancer counts before and Capricorn after.
    A night entry moves to the nearer half of a day.
    """
    d = _jd_to_local_dt(ingress, tz).date()
    st = _sun_times_local(d, lat, lon, tz)
    rise, sunset = st["sunrise"], st["sunset"]
    noon = (rise + sunset) / 2.0
    if rise <= ingress <= sunset:
        ghati = (sunset - rise) / 30.0
        before = {3: 30, 9: 0, 0: 10, 6: 10}.get(sign, 16 if sign % 3 == 1 else 0)
        after = {3: 0, 9: 40, 0: 10, 6: 10}.get(sign, 16 if sign % 3 == 2 else 0)
        a, b = max(rise, ingress - before * ghati), min(sunset, ingress + after * ghati)
        if b - a >= 5.0 / 1440.0:
            return d, a, b
        # An entry at the very edge of the day leaves nothing: use the half day it touches.
        return (d, rise, noon) if ingress < noon else (d, noon, sunset)
    if sign == 9:
        if ingress > sunset:
            d += timedelta(days=1)
            st = _sun_times_local(d, lat, lon, tz)
        return d, st["sunrise"], st["sunset"]
    if ingress > sunset:
        return d, noon, sunset
    if sign == 3:
        d -= timedelta(days=1)
        st = _sun_times_local(d, lat, lon, tz)
        return d, (st["sunrise"] + st["sunset"]) / 2.0, st["sunset"]
    return d, rise, noon


def _lunar_month_names(amanta_idx: int, tithi_idx: int, tradition: str, is_adhika: bool) -> dict[str, str]:
    # The extra month keeps its name in both halves; only a normal dark half moves on.
    shift = tradition == "purnimanta" and tithi_idx >= 15 and not is_adhika
    base = HINDU_MONTHS[(amanta_idx + (1 if shift else 0)) % 12]
    if not is_adhika:
        return dict(base)
    return {
        "en": f"Adhika {base['en']}",
        "bn": f"অধিক {base['bn']}",
        "hi": f"अधिक {base['hi']}",
    }


_ECLIPSE_TYPE = {
    "total": ("Total", "পূর্ণগ্রাস", "पूर्ण"),
    "annular": ("Annular", "বলয়গ্রাস", "वलयाकार"),
    "hybrid": ("Hybrid", "মিশ্র", "मिश्रित"),
    "partial": ("Partial", "খণ্ডগ্রাস", "आंशिक"),
}

_ECLIPSE_TEXT: dict[str, dict[str, Any]] = {
    "solar": {
        "id": "surya-grahan",
        "name": ("Surya Grahan ({} Solar Eclipse)", "সূর্যগ্রহণ ({})", "सूर्य ग्रहण ({})"),
        "badge": {"en": "Solar Eclipse", "bn": "সূর্যগ্রহণ", "hi": "सूर्य ग्रहण"},
        "tithi": ("Amavasya", "অমাবস্যা", "अमावस्या"),
        "accent_color": "#64748B",
        "sutak_hours": 12,
        "remedy": {
            "en": "Surya-Rahu Shield (Lal Kitab): Chant Gayatri Mantra during eclipse and donate wheat, copper or jaggery afterward.",
            "bn": "সূর্য-রাহু শান্তি উপায়: গ্রহণের সময় গায়ত্রী/মহামৃত্যুঞ্জয় জপ ও গ্রহণ শেষে গম, গুড় বা তাম্র দান করুন।",
            "hi": "सूर्य-राहु शांति उपाय: ग्रहण काल में गायत्री मंत्र जप व पश्चात गेहूं, गुड़ व तांबा दान करें।",
        },
        "shloka": "॥ ॐ भूर्भुवः स्वः तत्सवितुर्वरेण्यं भर्गो देवस्य धीमहि धियो यो नः प्रचोदयात् ॥",
        "desc": (
            "The Moon passes in front of the Sun near the Rahu–Ketu axis, in {} Nakshatra. A time for mantra, quiet reflection and giving afterwards.",
            "রাহু-কেতু অক্ষের কাছে {} নক্ষত্রে চাঁদ সূর্যকে আড়াল করে। এই সময় জপ, ধ্যান আর গ্রহণ শেষে দান করা হয়।",
            "राहु-केतु अक्ष के पास {} नक्षत्र में चंद्रमा सूर्य को ढकता है। यह समय जप, ध्यान और ग्रहण के बाद दान का है।",
        ),
        "rituals": {
            "en": ["Put Tulsi leaves in drinking water/cooked items before Sutak", "Meditate & chant mantra calmly during eclipse", "Take bath & sprinkle Ganga jal afterward", "Donate grains or til to the needy"],
            "bn": ["সূতকের পূর্বে জল ও খাদ্যে তুলসীপাতা রাখুন", "গ্রহণকালে ইষ্টমন্ত্র বা গায়ত্রী জপ", "গ্রহণ সমাপ্তির পর পবিত্র স্নান ও গঙ্গাজল ছিটানো", "গম, তিল ও অন্ন দান"],
            "hi": ["सूतक पूर्व जल व भोजन में तुलसी दल डालें", "ग्रहण अवधि में गायत्री/इष्ट मंत्र जप", "ग्रहण समाप्त होने पर स्नान व शुद्धिकरण", "अनाज, तिल व गुड़ का दान"],
        },
        "tithi_idx": 29,
    },
    "lunar": {
        "id": "chandra-grahan",
        "name": ("Chandra Grahan ({} Lunar Eclipse)", "চন্দ্রগ্রহণ ({})", "चंद्र ग्रहण ({})"),
        "badge": {"en": "Lunar Eclipse", "bn": "চন্দ্রগ্রহণ", "hi": "चंद्र ग्रहण"},
        "tithi": ("Purnima", "পূর্ণিমা", "पूर्णिमा"),
        "accent_color": "#475569",
        "sutak_hours": 9,
        "remedy": {
            "en": "Chandra-Rahu Shield (Sutra #56): Chant 'Om Namah Shivaya' during eclipse and donate white rice, milk or silver afterward.",
            "bn": "চন্দ্র-রাহু শান্তি (সূত্র #৫৬): গ্রহণকালে 'ওঁ নমঃ শিবায়' জপ ও শেষে চাল, দুধ বা রৌপ্য দান করুন।",
            "hi": "चंद्र-राहु शांति (सूत्र #56): ग्रहण काल में 'ॐ नमः शिवाय' जप व पश्चात चावल, दूध या चांदी दान करें।",
        },
        "shloka": "॥ ॐ नमः शिवाय । दधिशङ्खतुषाराभं क्षीरोदार्णवसम्भवम् नमामि शशिनं सोमम् ॥",
        "desc": (
            "The full Moon passes through the Earth's shadow in {} Nakshatra. A time for mantra, a calm mind and giving afterwards.",
            "{} নক্ষত্রে পূর্ণিমার চাঁদ পৃথিবীর ছায়ায় ঢোকে। এই সময় জপ, মনের শান্তি আর গ্রহণ শেষে দান করা হয়।",
            "{} नक्षत्र में पूर्णिमा का चंद्रमा पृथ्वी की छाया से गुजरता है। यह समय जप, मन की शांति और ग्रहण के बाद दान का है।",
        ),
        "rituals": {
            "en": ["Place Tulsi in stored water & dairy before Sutak", "Chant Shiva / Moon mantra quietly during eclipse", "Bathe & clean altar after eclipse concludes", "Donate rice, sugar or white clothes"],
            "bn": ["সূতকের আগে পানীয় জল ও দুধে তুলসীপাতা রাখুন", "গ্রহণকালে শিব ও চন্দ্রমন্ত্র জপ", "গ্রহণান্তে স্নান ও পূজাস্থান পরিচ্ছন্নতা", "সাদা চাল, চিনি বা দুধ দান"],
            "hi": ["सूतक पूर्व जल व दूध में तुलसी दल रखें", "ग्रहण काल में शिव व चंद्र मंत्र जप", "ग्रहण समाप्ति पर स्नान व शुद्धि", "चावल, चीनी व श्वेत वस्त्र दान"],
        },
        "tithi_idx": 14,
    },
}


def _eclipse_fields(ecl: Eclipse, tz: tzinfo) -> dict[str, Any]:
    """An eclipse as one festival entry: what this place sees, and Sutak only if it sees it."""
    text = _ECLIPSE_TEXT[ecl.kind]
    here = ecl.visible
    start = ecl.local_start if ecl.local_start is not None else ecl.start
    end = ecl.local_end if ecl.local_end is not None else ecl.end
    top = ecl.local_maximum if ecl.local_maximum is not None else ecl.maximum
    day = _jd_to_local_dt(start if here else ecl.maximum, tz).date()
    nak = _nakshatra_at_jd(ecl.maximum)
    kind = _ECLIPSE_TYPE[ecl.type]
    span = _fmt_span(start, end, tz)
    times = [_time("eclipse", tz, start, end), _time("maximum", tz, top)]
    langs = ("en", "bn", "hi")

    if here:
        assert ecl.local_type is not None
        seen = _ECLIPSE_TYPE[ecl.local_type]
        clk = _fmt_clock(top, tz)
        percent = min(100, round(ecl.magnitude * 100))
        cover = str(percent), _to_bn(str(percent)), _to_hi(str(percent))
        muhurat = {
            "en": f"Seen here: {span} · deepest at {clk}",
            "bn": f"এখান থেকে দেখা যাবে: {span} · সবচেয়ে গভীর {clk}",
            "hi": f"यहां दिखेगा: {span} · सबसे गहरा {clk}",
        }
        sutak = start - text["sutak_hours"] / 24.0
        s_clk = _fmt_clock(sutak, tz)
        if _jd_to_local_dt(sutak, tz).date() != day:
            before = ("the day before", "আগের দিন", "पिछले दिन")
        else:
            before = ("the same day", "সেই দিনই", "उसी दिन")
        caution = {
            "en": f"Sutak begins at {s_clk} ({before[0]}) and lasts until the eclipse ends. Avoid new beginnings, cooking and temple worship until then.",
            "bn": f"সূতক শুরু {s_clk} ({before[1]}), চলবে গ্রহণ শেষ হওয়া পর্যন্ত। ততক্ষণ শুভ কাজ, রান্না ও মন্দিরে পূজা এড়িয়ে চলুন।",
            "hi": f"सूतक {s_clk} ({before[2]}) से शुरू होकर ग्रहण समाप्त होने तक रहेगा। तब तक शुभ कार्य, भोजन पकाना और मंदिर पूजा टालें।",
        }
        times.append(_time("sutak", tz, sutak, end))
        if ecl.local_type == "partial":
            note = {
                "en": f"From here about {cover[0]}% of the {'Sun' if ecl.kind == 'solar' else 'Moon'}'s width is covered at the deepest moment.",
                "bn": f"সবচেয়ে গভীর মুহূর্তে এখান থেকে {'সূর্যের' if ecl.kind == 'solar' else 'চাঁদের'} ব্যাসের প্রায় {cover[1]}% ঢাকা পড়বে।",
                "hi": f"सबसे गहरे क्षण में यहां से {'सूर्य' if ecl.kind == 'solar' else 'चंद्रमा'} के व्यास का लगभग {cover[2]}% ढका रहेगा।",
            }
        else:
            note = {
                "en": f"It is seen as {seen[0].lower()} from here.",
                "bn": f"এখান থেকে এটি {seen[1]} গ্রহণ হিসেবে দেখা যাবে।",
                "hi": f"यहां से यह {seen[2]} ग्रहण के रूप में दिखेगा।",
            }
    else:
        muhurat = {
            "en": f"Elsewhere on Earth: {span} (your local time)",
            "bn": f"পৃথিবীর অন্য জায়গায়: {span} (আপনার স্থানীয় সময়)",
            "hi": f"पृथ्वी पर अन्यत्र: {span} (आपका स्थानीय समय)",
        }
        caution = {
            "en": "This eclipse cannot be seen from here, so no Sutak is kept.",
            "bn": "এই গ্রহণ এখান থেকে দেখা যাবে না, তাই সূতক মানতে হয় না।",
            "hi": "यह ग्रहण यहां से दिखाई नहीं देगा, इसलिए सूतक मान्य नहीं है।",
        }
        note = {}

    return {
        "fid": f"{text['id']}-{day.isoformat()}",
        "name": {k: text["name"][i].format(kind[i]) for i, k in enumerate(langs)},
        "d": day,
        "category": "eclipse",
        "tithi": {
            "en": f"{text['tithi'][0]} · {nak['en']} Nakshatra",
            "bn": f"{text['tithi'][1]} · {nak['bn']} নক্ষত্র",
            "hi": f"{text['tithi'][2]} · {nak['hi']} नक्षत्र",
        },
        "tithi_window": span,
        "badge": text["badge"],
        "accent_color": text["accent_color"],
        "muhurat": muhurat,
        "parana": {},
        "tithi_idx": text["tithi_idx"],
        "nakshatra": nak,
        "remedy": text["remedy"],
        "caution": caution,
        "shloka": text["shloka"],
        "desc": {k: text["desc"][i].format(nak[k]) for i, k in enumerate(langs)},
        "rituals": text["rituals"],
        "ref_jd": ecl.maximum,
        "times": times,
        "note": note,
        "eclipse": FestivalEclipse(
            kind=ecl.kind,
            type=ecl.type,
            visible=here,
            local_type=ecl.local_type,  # type: ignore[arg-type]
            magnitude=round(ecl.magnitude, 3),
            world_start=_iso(ecl.start, tz),
            world_maximum=_iso(ecl.maximum, tz),
            world_end=_iso(ecl.end, tz),
        ),
    }


# ------------------------------------------------------------------ Comprehensive Builder
@functools.lru_cache(maxsize=12)
def _festivals_of_year(
    year: int,
    latitude: float,
    longitude: float,
    timezone_name: str,
    ayanamsa: str,
    tradition: str,
    include_minor: bool,
) -> tuple[FestivalItem, ...]:
    """Every holy day of a year for one place. The days-left fields are filled in by the caller."""
    from app.services.astrology.daily_horoscope import _EKADASHI_NAMES

    _require_swisseph()
    tz, timezone_name = _zone(timezone_name)

    trad = tradition if tradition in ("amanta", "purnimanta") else "amanta"
    items: list[FestivalItem] = []
    seen_ids: set[str] = set()
    covered_ekadashi_keys: set[tuple[int, bool]] = set()
    covered_sankranti_signs: set[int] = set()
    covered_purnima_keys: set[tuple[int, bool]] = set()
    covered_amavasya_keys: set[tuple[int, bool]] = set()
    rath_yatra_date: date | None = None
    ulta_rath_date: date | None = None

    with _ayanamsa_guard(ayanamsa):
        lunations = _compute_lunations(year)
        aries_jd = _find_solar_ingress_jd(0.0, year, 4)
        pohela_boishakh_date = _jd_to_local_dt(aries_jd, tz).date()
        if aries_jd > _sun_times_local(pohela_boishakh_date, latitude, longitude, tz)["sunrise"]:
            pohela_boishakh_date += timedelta(days=1)
        # The first bright day of Chaitra, on which the Vikram and Shaka years change.
        chaitra_start = pohela_boishakh_date
        for lun in lunations:
            if lun["amanta_idx"] == 0 and not lun["is_adhika"]:
                span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], 0)
                if span and _jd_to_local_dt(span[0], tz).year == year:
                    chaitra_start = _select_day_and_muhurat(
                        *span,
                        vyapti="sunrise",
                        lat=latitude,
                        lon=longitude,
                        tz=tz,
                        min_udaya_min=48.0,
                    ).day
                    break

        def _udaya_day(t_s: float, t_e: float, last: bool = False) -> date:
            vyapti = "last_sunrise" if last else "sunrise"
            return _select_day_and_muhurat(
                t_s, t_e, vyapti=vyapti, lat=latitude, lon=longitude, tz=tz
            ).day

        def _lunar_at(jd: float) -> dict[str, Any]:
            """The lunar month and tithi running at a moment, for days set by the Sun."""
            for lun in lunations:
                if lun["jd_start"] <= jd < lun["jd_end"]:
                    return {
                        "amanta_idx": int(lun["amanta_idx"]),
                        "tithi_idx": int(_sun_moon_elon(jd)[2] // 12.0) % 30,
                        "is_adhika": bool(lun["is_adhika"]),
                    }
            raise ValueError(f"No lunar month found for {jd}")

        def _make_item(
            *,
            fid: str,
            name: dict[str, str],
            d: date,
            category: str,
            tithi: dict[str, str],
            tithi_window: str,
            badge: dict[str, str],
            accent_color: str,
            muhurat: dict[str, str],
            parana: dict[str, str],
            amanta_idx: int,
            tithi_idx: int,
            is_adhika: bool,
            nakshatra: dict[str, str],
            remedy: dict[str, str],
            caution: dict[str, str],
            shloka: str,
            desc: dict[str, str],
            rituals: dict[str, list[str]],
            ref_jd: float | None = None,
            calculation_basis: str | None = None,
            times: list[FestivalTime] | None = None,
            note: dict[str, str] | None = None,
            eclipse: FestivalEclipse | None = None,
        ) -> FestivalItem:
            hm = _lunar_month_names(amanta_idx, tithi_idx, trad, is_adhika)
            samvat_str, samvat = _samvat(d, chaitra_start, pohela_boishakh_date)
            sun = _sun_times_local(d, latitude, longitude, tz)
            jd_m = ref_jd if ref_jd is not None else float(swe.julday(d.year, d.month, d.day, 6.0))
            m_lon = swe.calc_ut(jd_m, swe.MOON, swe.FLG_SIDEREAL)[0][0] % 360.0
            rashi_idx = int(m_lon // 30.0) % 12
            nak_idx = next(
                (i for i, row in enumerate(NAKSHATRAS_TRI) if row[0] == nakshatra.get("en")),
                int(m_lon // (360.0 / 27.0)) % 27,
            )
            basis = calculation_basis or ("purnimanta" if trad == "purnimanta" else "amanta")
            return FestivalItem(
                id=fid,
                name=name,
                date=d.isoformat(),
                date_formatted=format_localized_date(d),
                day_of_week=format_day_of_week(d),
                tithi=tithi,
                tithi_window=tithi_window,
                category=category,  # type: ignore[arg-type]
                badge=badge,
                accent_color=accent_color,
                muhurat=muhurat,
                parana=parana,
                hindu_month=hm,
                samvat_info=samvat_str,
                nakshatra=nakshatra,
                nakshatra_index=nak_idx,
                moon_rashi_index=rashi_idx,
                calculation_basis=basis,
                remedy=remedy,
                caution=caution,
                is_adhika=is_adhika,
                shloka=shloka,
                desc=desc,
                rituals=rituals,
                times=times or [],
                note=note or {},
                samvat=samvat,
                tithi_index=tithi_idx,
                sunrise=_iso(sun["sunrise"], tz),
                sunset=_iso(sun["sunset"], tz),
                eclipse=eclipse,
                days_remaining=0,
                is_today=False,
                is_upcoming=False,
                is_past=False,
            )

        # 1. Major, Vrat & Jayanti Master Definitions
        for defn in FESTIVAL_DEFINITIONS:
            if defn["calc_type"] == "solar_ingress":
                target_deg = float(defn["solar_target"])
                s_idx = int(target_deg // 30.0) % 12
                covered_sankranti_signs.add(s_idx)
                ing_jd = _find_solar_ingress_jd(target_deg, year, int(defn["window_month"]))
                ing_clk = _fmt_clock(ing_jd, tz)
                ing_day = _short_date(_jd_to_local_dt(ing_jd, tz).date())
                if defn["id"] == "pohela-boishakh":
                    # The new year opens the morning after the Sun enters Aries.
                    f_date = pohela_boishakh_date
                    st = _sun_times_local(f_date, latitude, longitude, tz)
                    p_start, p_end = st["sunrise"], st["sunrise"] + (st["sunset"] - st["sunrise"]) / 3.0
                    sp = _fmt_span(p_start, p_end, tz)
                    s_muh = _said("New Year Morning Puja", "নববর্ষের প্রাতঃ পূজা", "नववर्ष प्रातः पूजा", sp)
                    s_times = [_time("puja", tz, p_start, p_end)]
                else:
                    f_date, p_start, p_end = _punya_kaal(s_idx, ing_jd, latitude, longitude, tz)
                    sp = _fmt_span(p_start, p_end, tz)
                    s_muh = _said("Punya Kaal", "পুণ্যকাল", "पुण्य काल", sp)
                    s_times = [_time("punya", tz, p_start, p_end)]
                s_times.append(_time("ingress", tz, ing_jd))
                s_note = {
                    "en": f"The Sun changes sign on {ing_day['en']} at {ing_clk}.",
                    "bn": f"সূর্য রাশি বদলায় {ing_day['bn']}, {ing_clk}-এ।",
                    "hi": f"सूर्य {ing_day['hi']} को {ing_clk} पर राशि बदलता है।",
                }
                t_win = ing_clk
                nak = _nakshatra_at_jd(ing_jd)
                if f_date.year != year:
                    continue
                seen_ids.add(defn["id"])
                items.append(
                    _make_item(
                        fid=defn["id"],
                        name=defn["name"],
                        d=f_date,
                        category=defn["category"],
                        tithi=defn["tithi_desc"],
                        tithi_window=t_win,
                        badge=defn["badge"],
                        accent_color=defn["accent_color"],
                        muhurat=s_muh,
                        parana={},
                        **_lunar_at(_sun_times_local(f_date, latitude, longitude, tz)["sunrise"]),
                        nakshatra=nak,
                        times=s_times,
                        note=s_note,
                        remedy=defn.get("remedy", {}),
                        caution={},
                        shloka=defn["shloka"],
                        desc=defn["desc"],
                        rituals=defn["rituals"],
                        ref_jd=ing_jd,
                        calculation_basis="solar_ingress",
                    )
                )
                continue

            # Lunar tithi festival (match strictly non-Adhika lunation)
            t_idx = int(defn["tithi_idx"])
            l_month = int(defn["lunar_month"])
            chosen_candidate: tuple[_Chosen, str, dict[str, str], dict[str, Any]] | None = None
            for lun in lunations:
                if lun["is_adhika"] or lun["amanta_idx"] != l_month:
                    continue
                span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], t_idx)
                if not span:
                    continue
                t_s, t_e = span
                picked = _select_day_and_muhurat(
                    t_s,
                    t_e,
                    vyapti=str(defn.get("vyapti", "sunrise")),
                    lat=latitude,
                    lon=longitude,
                    tz=tz,
                    check_bhadra=bool(defn.get("check_bhadra", False)),
                    rohini=defn["id"] == "krishna-janmashtami",
                    # The Ghata is set only if Pratipada lasts one muhurta after sunrise.
                    min_udaya_min=48.0 if t_idx == 0 else 0.0,
                )
                if picked.day.year == year:
                    nak = _nakshatra_at_jd(picked.ref_jd)
                    t_win = _fmt_span(t_s, t_e, tz)
                    chosen_candidate = (picked, t_win, nak, lun)
                    break

            if not chosen_candidate:
                continue
            (d, muh, par, caut, ref_jd, times, note), t_win, nak, lun = chosen_candidate
            if t_idx in (10, 25):
                covered_ekadashi_keys.add((l_month, t_idx == 10))
            if defn["id"] == "durga-puja":
                puja_days = []
                for label, pt_idx in (
                    (("Sashthi", "মহাষষ্ঠী", "महाषष्ठी"), 5),
                    (("Saptami", "মহাসপ্তমী", "महासप्तमी"), 6),
                    (("Ashtami", "মহাষ্টমী", "महाष्टमी"), 7),
                    (("Navami", "মহানবমী", "महानवमी"), 8),
                    (("Dashami", "বিজয়া", "विजयादशमी"), 9),
                ):
                    pspan = _find_tithi_interval(lun["jd_start"], lun["jd_end"], pt_idx)
                    if pspan:
                        pd = d if pt_idx == 7 else _udaya_day(*pspan, last=pt_idx == 5)
                        puja_days.append((label, _short_date(pd)))
                par = {
                    k: " · ".join(f"{label[i]}: {when[k]}" for label, when in puja_days)
                    for i, k in enumerate(("en", "bn", "hi"))
                }
            if defn["id"] == "dussehra-vijayadashami":
                immersion = _udaya_day(t_s, t_e)
                if immersion != d:
                    when = _short_date(immersion)
                    note = {
                        "en": f"In Bengal, Bijoya Dashami and Durga's immersion are on {when['en']}.",
                        "bn": f"বাংলায় বিজয়া দশমী ও প্রতিমা বিসর্জন {when['bn']}।",
                        "hi": f"बंगाल में विजया दशमी और प्रतिमा विसर्जन {when['hi']} को है।",
                    }
            if defn["id"] == "jagannath-rath-yatra":
                rath_yatra_date = d
                ulta_span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], 9)
                if ulta_span:
                    ulta_rath_date = _udaya_day(*ulta_span)
            if t_idx == 14:
                covered_purnima_keys.add((l_month, False))
            if t_idx == 29:
                covered_amavasya_keys.add((l_month, False))
            seen_ids.add(defn["id"])
            items.append(
                _make_item(
                    fid=defn["id"],
                    name=defn["name"],
                    d=d,
                    category=defn["category"],
                    tithi=defn["tithi_desc"],
                    tithi_window=t_win,
                    badge=defn["badge"],
                    accent_color=defn["accent_color"],
                    muhurat=muh,
                    parana=par,
                    amanta_idx=l_month,
                    tithi_idx=t_idx,
                    is_adhika=False,
                    nakshatra=nak,
                    remedy=defn.get("remedy", {}),
                    caution=caut,
                    shloka=defn["shloka"],
                    desc=defn["desc"],
                    rituals=defn["rituals"],
                    ref_jd=ref_jd,
                    times=times,
                    note=note,
                )
            )

        # 1b. Bengali Chaitra Samapti (Nil Shashthi & Charak Puja) & Ashadha Vipattarini Vrat
        nil_date = pohela_boishakh_date - timedelta(days=2)
        charak_date = pohela_boishakh_date - timedelta(days=1)
        if nil_date.year == year and "nil-shashthi" not in seen_ids:
            st_n = _sun_times_local(nil_date, latitude, longitude, tz)
            n_sp = _fmt_span(st_n["pradosh_start"], st_n["pradosh_end"], tz)
            seen_ids.add("nil-shashthi")
            items.append(
                _make_item(
                    fid="nil-shashthi",
                    name={"en": "Nil Shashthi (Nil Puja)", "bn": "নীলষষ্ঠী ও নীলপূজা", "hi": "नील षष्ठी (बंगाल लोकपर्व)"},
                    d=nil_date,
                    category="vrat",
                    tithi={"en": "Chaitra Sankranti Purva Dina", "bn": "চৈত্র সংক্রান্তির পূর্বদিন (শিব-নীলাবতী ব্রত)", "hi": "चैत्र संक्रांति पूर्व दिवस"},
                    tithi_window=n_sp,
                    badge={"en": "Children & Shiva Vrat", "bn": "সন্তান মঙ্গল ব্রত", "hi": "संतान कल्याण व्रत"},
                    accent_color="#0284C7",
                    muhurat={"en": f"Evening Pradosh Puja: {n_sp}", "bn": f"সন্ধ্যা প্রদোষ নীলপূজা: {n_sp}", "hi": f"प्रदोष शिव पूजा: {n_sp}"},
                    parana={},
                    **_lunar_at(st_n["pradosh_start"]),
                    nakshatra=_nakshatra_at_jd(st_n["pradosh_start"]),
                    ref_jd=st_n["pradosh_start"],
                    times=[_time("puja", tz, st_n["pradosh_start"], st_n["pradosh_end"])],
                    remedy={
                        "en": "Shiva & Progeny Shield: Mothers observe fast, light ghee diya on Shivling in evening, and offer Bilva leaves & Sabudana/fruits.",
                        "bn": "সন্তান রক্ষা ও চন্দ্র-শনি শান্তি: সন্ধ্যায় শিবলিঙ্গে নীলকণ্ঠ/আকন্দ ফুল, বেলপাতা ও ঘিয়ের প্রদীপ দিয়ে মায়েরা সন্তানের মঙ্গলকামনা করেন।",
                        "hi": "संतान रक्षा उपाय: प्रदोष काल में शिवलिंग पर बेलपत्र, आक पुष्प व घी का दीपक अर्पित करें।",
                    },
                    caution={},
                    shloka="॥ नीलकण्ठाय शर्वाय विरुपाक्षाय ते नमः ॥",
                    desc={
                        "en": "Beloved Bengali maternal fast observed one day before Chaitra Sankranti/Charak, worshipping Lord Shiva and Nilavati for the health and longevity of children.",
                        "bn": "সন্তানের দীর্ঘায়ু ও মঙ্গল কামনায় বাংলার ঘরে ঘরে পালিত মায়েদের পবিত্র নীলষষ্ঠী ব্রত; সারা দিন উপবাস রেখে সন্ধ্যায় শিব-মাথায় জল ঢেলে প্রদীপ জ্বালানো হয়।",
                        "hi": "संतान की दीर्घायु व आरोग्य के लिए चैत्र माह के अंत में भगवान शिव व नीलवती की विशेष आराधना।",
                    },
                    rituals={
                        "en": ["Observe daytime fast for children's wellbeing", "Pour Ganges water & milk on Shivling in Pradosh Kaal", "Light earthen diya beside Shiva & break fast with non-grain fruit meal"],
                        "bn": ["সন্তানের মঙ্গলকামনায় নির্জলা বা ফলাহার উপবাস", "সন্ধ্যায় শিবলিঙ্গে জল-দুধ ও বেলপাতা অর্পণ করে প্রদীপ জ্বালানো", "সাবু, ফল ও মিষ্টান্ন দিয়ে ব্রত ভঙ্গ"],
                        "hi": ["संतान कल्याण हेतु दिन भर व्रत", "प्रदोष काल में शिवलिंग अभिषेक व दीप प्रज्वलन", "सात्विक फलाहार से पारण"],
                    },
                )
            )
        if charak_date.year == year and "charak-puja" not in seen_ids:
            st_c = _sun_times_local(charak_date, latitude, longitude, tz)
            c_sp = _fmt_span(st_c["sunrise"], st_c["sunset"], tz)
            seen_ids.add("charak-puja")
            items.append(
                _make_item(
                    fid="charak-puja",
                    name={"en": "Charak Puja & Chaitra Sankranti (Gajan)", "bn": "চড়ক পূজা ও চৈত্র সংক্রান্তি (গাজন)", "hi": "चड़क पूजा व चैत्र संक्रांति"},
                    d=charak_date,
                    category="major",
                    tithi={"en": "Last Day of Chaitra (Sankranti)", "bn": "চৈত্র সংক্রান্তি ও গাজন সমাপ্তি", "hi": "चैत्र माह का अंतिम दिन (संक्रांति)"},
                    tithi_window=c_sp,
                    badge={"en": "Shiva Gajan", "bn": "চৈত্র সংক্রান্তি", "hi": "चैत्र संक्रांति"},
                    accent_color="#EA580C",
                    muhurat={"en": f"Sankranti & Puja Kaal: {c_sp}", "bn": f"সংক্রান্তি ও চড়ক পূজা: {c_sp}", "hi": f"पुण्य व गजन काल: {c_sp}"},
                    parana={},
                    **_lunar_at(st_c["sunrise"]),
                    nakshatra=_nakshatra_at_jd(st_c["sunrise"]),
                    ref_jd=st_c["sunrise"],
                    times=[_time("puja", tz, st_c["sunrise"], st_c["sunset"])],
                    remedy={
                        "en": "Year-End Karmic Cleansing & Shani Relief: Take Chhatu/Neem-bitter herbs cleanly, donate earthen water pots, and chant Om Namah Shivaya.",
                        "bn": "বর্ষশেষের শুদ্ধি ও শনি শান্তি: ছাতু-গুড়, নিম ও তিক্ত শাক সেবন এবং গাজন সন্ন্যাসীদের জল-দান পুরোনো বছর-দোষ কাটায়।",
                        "hi": "वर्षांत शुद्धि व शनि शांति: सत्तू-गुड़ व नीम सेवन तथा शिव पूजन से पुरानी नकारात्मकता समाप्त होती है।",
                    },
                    caution={},
                    shloka="॥ ॐ त्र्यम्बकं यजामहे सुगन्धिं पुष्टिवर्धनम् । ॐ नमः शिवाय ॥",
                    desc={
                        "en": "Closing day of the Bengali solar year (Chaitra Sankranti) and culmination of Shiva Gajan rituals welcoming the New Year with purification and austerity.",
                        "bn": "বাংলা সনের শেষ দিন চৈত্র সংক্রান্তি ও শিবের গাজন-চড়ক উৎসব। পুরাতন বছরের সব গ্লানি দূর করে নববর্ষ বরণের পবিত্র প্রস্তুতি।",
                        "hi": "सौर वर्ष का अंतिम दिन व भगवान शिव के गजन-चड़क अनुष्ठान का समापन पर्व।",
                    },
                    rituals={
                        "en": ["Purify home & sprinkle holy water before New Year", "Participate in Shiva Gajan & temple arati", "Eat traditional bitter/herbal meal (Panta/Chhatu) & donate water pots"],
                        "bn": ["ঘরদোর ধুয়ে-মুছে নতুন বছরের জন্য শুদ্ধিকরণ", "শিব-মন্দিরে গাজন ও চড়ক পূজা দর্শন", "তিক্ত ব্যঞ্জন, ছাতু-গুড় গ্রহণ ও জলদান"],
                        "hi": ["गृह शुद्धि व नवीन वर्ष का स्वागत", "शिव मंदिर में गजन-आरती व दर्शन", "पारंपरिक आहार व जल पात्र दान"],
                    },
                    calculation_basis="solar_ingress",
                )
            )

        if rath_yatra_date is not None:
            end_vip = ulta_rath_date if (ulta_rath_date and ulta_rath_date > rath_yatra_date) else (rath_yatra_date + timedelta(days=8))
            vip_dates: list[date] = []
            cur_v = rath_yatra_date + timedelta(days=1)
            while cur_v <= end_vip:
                if cur_v.weekday() in (1, 5) and cur_v.year == year:
                    vip_dates.append(cur_v)
                cur_v += timedelta(days=1)
            for v_idx, vd in enumerate(vip_dates):
                vid = "vipattarini-vrat" if v_idx == 0 else f"vipattarini-vrat-{v_idx + 1}"
                if vid in seen_ids:
                    continue
                seen_ids.add(vid)
                st_v = _sun_times_local(vd, latitude, longitude, tz)
                v_sp = _fmt_span(st_v["sunrise"], st_v["sunrise"] + 3.5 / 24.0, tz)
                wk_lbl = ("Saturday" if vd.weekday() == 5 else "Tuesday", "শনিবার" if vd.weekday() == 5 else "মঙ্গলবার", "शनिवार" if vd.weekday() == 5 else "मंगलवार")
                items.append(
                    _make_item(
                        fid=vid,
                        name={"en": f"Bipattarini Devi Vrat ({wk_lbl[0]})", "bn": f"মা বিপত্তারিণী পূজা ও ব্রত ({wk_lbl[1]})", "hi": f"मां विपत्तारिणी व्रत ({wk_lbl[2]})"},
                        d=vd,
                        category="vrat",
                        tithi={"en": "Ashadha Shukla Paksha (Rath–Ulta Rath)", "bn": "আষাঢ় শুক্ল পক্ষ (রথ ও উল্টোরথের মধ্যবর্তী)", "hi": "आषाढ़ शुक्ल पक्ष (रथयात्रा मध्य)"},
                        tithi_window=v_sp,
                        badge={"en": "Crisis Protection", "bn": "বিপত্তারিণী ব্রত", "hi": "संकट निवारण"},
                        accent_color="#DC2626",
                        muhurat={"en": f"Morning Brata Puja: {v_sp}", "bn": f"প্রাতঃ বিপত্তারিণী পূজা: {v_sp}", "hi": f"प्रातः देवी पूजन: {v_sp}"},
                        parana={},
                        **_lunar_at(st_v["sunrise"]),
                        nakshatra=_nakshatra_at_jd(st_v["sunrise"]),
                        ref_jd=st_v["sunrise"],
                        times=[_time("puja", tz, st_v["sunrise"], st_v["sunrise"] + 3.5 / 24.0)],
                        remedy={
                            "en": "Mangal/Shani Crisis Shield: Offer 13 fruits, 13 hibiscus/flowers, and tie the 13-knotted red Bipattarini Dora thread.",
                            "bn": "সর্ববিপদ নাশ ও মঙ্গল-শনি রক্ষা: ১৩ প্রকার ফল, ১৩ ফুল, ১৩ পান ও লাল তেরো-গিঁট তাগা (ডোরা) ধারণ করুন।",
                            "hi": "संकट रक्षा उपाय: 13 प्रकार के फल, 13 पान-फूल अर्पित कर 13 गांठ वाला लाल रक्षासूत्र धारण करें।",
                        },
                        caution={},
                        shloka="॥ विपत्तारिणी देव्यै नमः । रक्ष रक्ष जगन्माते विपद्भ्यो नः सदा शिवे ॥",
                        desc={
                            "en": "Sacred Bengali Devi Vrat observed strictly on the Tuesday and Saturday falling between Rath Yatra and Ulta Rath, invoking Goddess Bipattarini to remove acute crises and obstacles.",
                            "bn": "রথযাত্রা ও উল্টোরথের মধ্যবর্তী শুক্লপক্ষের শনি ও মঙ্গলবারে পালিত বাংলার অন্যতম শ্রেষ্ঠ ব্রত — ১৩ ফলের নৈবেদ্য ও ১৩ গিঁটের লাল তাগা ধারণে সর্ববিপদ দূর হয়।",
                            "hi": "रथयात्रा व उल्टा रथ के मध्य आने वाले मंगल व शनिवार को संकटों से रक्षा हेतु मां विपत्तारिणी की विशेष पूजा व 13 फलों का अर्पण।",
                        },
                        rituals={
                            "en": ["Offer 13 seasonal fruits, 13 betel leaves & 13 flowers", "Tie 13-knotted red sacred thread (Dora) consecrated by priest", "Observe fruit/luchi sattvic meal avoiding rice/meat", "Recite Bipattarini Brata Katha"],
                            "bn": ["১৩ রকম ফল, ১৩ পান-সুপারি ও ১৩ জবাফুল অর্পণ", "১৩ গিঁটের পবিত্র লাল ডোরা (তাগা) বাহুতে ধারণ", "অন্ন বর্জন করে লুচি ও ফল-নৈবেদ্য গ্রহণ", "মা বিপত্তারিণীর ব্রতকথা পাঠ ও অঞ্জলি"],
                            "hi": ["13 प्रकार के फल, पान व लाल फूल अर्पित करें", "13 गांठ वाला लाल रक्षा धागा धारण करें", "अन्न त्यागकर सात्विक फलहार लें", "विपत्तारिणी व्रत कथा का श्रवण करें"],
                        },
                    )
                )

        if include_minor:
            # 2. All Remaining Ekadashis (24 sacred Ekadashis + Adhika Ekadashis with dynamic Parana!)
            for lun in lunations:
                am_idx = int(lun["amanta_idx"])
                is_adh = bool(lun["is_adhika"])
                for t_idx, is_shukla in ((10, True), (25, False)):
                    if not is_adh and (am_idx, is_shukla) in covered_ekadashi_keys:
                        continue
                    span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], t_idx)
                    if not span:
                        continue
                    t_s, t_e = span
                    d, muh, par, caut, ref_jd, times, note = _select_day_and_muhurat(
                        t_s, t_e, vyapti="ekadashi", lat=latitude, lon=longitude, tz=tz
                    )
                    if d.year != year:
                        continue
                    if is_adh:
                        ek_en = "Padmini Ekadashi" if is_shukla else "Parama Ekadashi"
                        ek_bn = "পদ্মিনী (অধিক) একাদশী" if is_shukla else "পরমা (অধিক) একাদশী"
                        ek_hi = "पद्मिनी (अधिक) एकादशी" if is_shukla else "परमा (अधिक) एकादशी"
                    else:
                        ek_en, ek_bn, ek_hi = _EKADASHI_NAMES.get(
                            (am_idx, is_shukla),
                            ("Ekadashi Vrat", "একাদশী ব্রত", "एकादशी व्रत"),
                        )
                    fid = f"ekadashi-{d.isoformat()}"
                    if fid in seen_ids:
                        continue
                    seen_ids.add(fid)
                    hm_lbl = _lunar_month_names(am_idx, t_idx, trad, is_adh)
                    pak_en = "Shukla Ekadashi" if is_shukla else "Krishna Ekadashi"
                    pak_bn = "শুক্লা একাদশী" if is_shukla else "কৃষ্ণা একাদশী"
                    pak_hi = "शुक्ल एकादशी" if is_shukla else "कृष्ण एकादशी"
                    items.append(
                        _make_item(
                            fid=fid,
                            name={"en": ek_en, "bn": ek_bn, "hi": ek_hi},
                            d=d,
                            category="ekadashi",
                            tithi={
                                "en": f"{hm_lbl['en']} {pak_en}",
                                "bn": f"{hm_lbl['bn']} {pak_bn}",
                                "hi": f"{hm_lbl['hi']} {pak_hi}",
                            },
                            tithi_window=_fmt_span(t_s, t_e, tz),
                            badge={"en": "Ekadashi Vrat", "bn": "একাদশী ব্রত", "hi": "एकादशी व्रत"},
                            accent_color="#10B981",
                            muhurat=muh,
                            parana=par,
                            amanta_idx=am_idx,
                            tithi_idx=t_idx,
                            is_adhika=is_adh,
                            nakshatra=_nakshatra_at_jd(ref_jd),
                            ref_jd=ref_jd,
                            times=times,
                            note=note,
                            remedy={
                                "en": "Vishnu & Chandra Purity (Sutra): Abstain from grains/rice, offer Tulsi & break fast strictly in Parana window.",
                                "bn": "বিষ্ণু ও চন্দ্র শুদ্ধি: চাল-অন্ন বর্জন করে তুলসী ও হরিনাম জপ এবং পরদিন পারণ সময়ে ব্রত ভঙ্গ করুন।",
                                "hi": "विष्णु व चंद्र शुद्धि: चावल-अन्न त्यागकर तुलसी अर्पण व अगले दिन पारण समय में ही व्रत खोलें।",
                            },
                            caution=caut,
                            shloka="॥ ॐ नमो भगवते वासुदेवाय ॥",
                            desc={
                                "en": f"{ek_en} is dedicated to Lord Vishnu for spiritual clarity, karmic purification, and mental balance.",
                                "bn": f"{ek_bn} ভগবান শ্রীহরির পরম প্রিয় উপবাস তিথি; অন্ন বর্জন ও তুলসী সেবায় সর্বদোষ ক্ষয় হয়।",
                                "hi": f"{ek_hi} भगवान विष्णु को समर्पित पावन व्रत; अन्न त्याग एवं तुलसी पूजन से पुण्य फल प्राप्त होता है।",
                            },
                            rituals={
                                "en": ["Take morning Sankalpa & offer Tulsi leaves to Vishnu", "Abstain from grains, rice & tamasic food", "Chant Vishnu Sahasranama or Gita", f"Break fast during {par.get('en', 'next sunrise Dwadashi')}"],
                                "bn": ["প্রাতঃস্নানে সংকল্প ও নারায়ণকে তুলসী নিবেদন", "চাল-অন্ন ও তামসিক খাদ্য বর্জন", "বিষ্ণু সহস্রনাম বা গীতাপাঠ", f"পরদিন {par.get('bn', 'দ্বাদশী পারণে')} ব্রত ভঙ্গ"],
                                "hi": ["प्रातः संकल्प लेकर विष्णु जी को तुलसी दल चढ़ाएं", "चावल व अन्न का पूर्ण त्याग करें", "विष्णु सहस्रनाम या गीता पाठ करें", f"अगले दिन {par.get('hi', 'द्वादशी पारण में')} व्रत खोलें"],
                            },
                        )
                    )

            # 3. 24 Pradosh Vrats (Shukla & Krishna Trayodashi in Pradosh Kaal)
            pradosh_weekday_tag = {
                0: ("Soma Pradosh", "সোম প্রদোষ ব্রত", "सोम प्रदोष व्रत"),
                1: ("Bhauma Pradosh", "ভৌম প্রদোষ ব্রত", "भौम प्रदोष व्रत"),
                5: ("Shani Pradosh", "শনি প্রদোষ ব্রত", "शनि प्रदोष व्रत"),
            }
            for lun in lunations:
                am_idx = int(lun["amanta_idx"])
                is_adh = bool(lun["is_adhika"])
                for t_idx in (12, 27):
                    span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], t_idx)
                    if not span:
                        continue
                    t_s, t_e = span
                    d, muh, par, caut, ref_jd, times, note = _select_day_and_muhurat(
                        t_s, t_e, vyapti="pradosh", lat=latitude, lon=longitude, tz=tz
                    )
                    if d.year != year or (am_idx == 6 and t_idx == 27 and not is_adh):
                        continue
                    fid = f"pradosh-{d.isoformat()}"
                    if fid in seen_ids:
                        continue
                    seen_ids.add(fid)
                    wk = d.weekday()
                    p_name = pradosh_weekday_tag.get(wk, ("Pradosh Vrat", "প্রদোষ ব্রত", "प्रदोष व्रत"))
                    hm_lbl = _lunar_month_names(am_idx, t_idx, trad, is_adh)
                    pak_s = ("Shukla Trayodashi", "শুক্লা ত্রয়োদশী", "शुक्ल त्रयोदशी") if t_idx == 12 else ("Krishna Trayodashi", "কৃষ্ণা ত্রয়োদশী", "कृष्ण त्रयोदशी")
                    items.append(
                        _make_item(
                            fid=fid,
                            name={"en": p_name[0], "bn": p_name[1], "hi": p_name[2]},
                            d=d,
                            category="pradosh",
                            tithi={"en": f"{hm_lbl['en']} {pak_s[0]}", "bn": f"{hm_lbl['bn']} {pak_s[1]}", "hi": f"{hm_lbl['hi']} {pak_s[2]}"},
                            tithi_window=_fmt_span(t_s, t_e, tz),
                            badge={"en": "Shiva Twilight", "bn": "প্রদোষ ব্রত", "hi": "प्रदोष व्रत"},
                            accent_color="#7C3AED",
                            muhurat=muh,
                            parana={},
                            amanta_idx=am_idx,
                            tithi_idx=t_idx,
                            is_adhika=is_adh,
                            nakshatra=_nakshatra_at_jd(ref_jd),
                            ref_jd=ref_jd,
                            times=times,
                            note=note,
                            remedy={
                                "en": "Shiva & Graha Shanti: Abhishek Shivling with Belpatra & raw milk during evening Pradosh Kaal; Shani Pradosh strengthens Sade Sati relief.",
                                "bn": "শিব ও গ্রহশান্তি: সন্ধ্যা প্রদোষ কালে শিবলিঙ্গে বেলপাতা ও কাঁচা দুধ অর্পণ করুন (শনি/ভৌম প্রদোষ ঋণ ও শনিদোষ নাশ করে)।",
                                "hi": "शिव व ग्रह शांति: प्रदोष काल में शिवलिंग पर बेलपत्र व कच्चा दूध अर्पित करें (शनि/भौम प्रदोष ऋण व शनि दोष हरता है)।",
                            },
                            caution={},
                            shloka="॥ ॐ नमः शिवाय । कर्पूरगौरं करुणावतारं संसारसारं भुजगेन्द्रहारम् ॥",
                            desc={
                                "en": "Sacred twilight worship of Lord Shiva & Mata Parvati on Trayodashi during Pradosh Kaal.",
                                "bn": "ত্রয়োদশী প্রদোষ কালে দেবাদিদেব শিব ও মা পার্বতীর আরাধনায় দীর্ঘদিনের বাধা, ঋণ ও মানসিক অশান্তি দূর হয়।",
                                "hi": "त्रयोदशी प्रदोष काल में भगवान शिव व माता पार्वती के पूजन से संकट, ऋण व ग्रह दोष दूर होते हैं।",
                            },
                            rituals={
                                "en": ["Maintain sattvic fruit fast during daytime", "Perform Shivling Abhishekam in Pradosh Kaal", "Offer Bilva leaves & light ghee lamp"],
                                "bn": ["দিনে সাত্ত্বিক ফলাহার ও সংযম", "সন্ধ্যা প্রদোষ কালে শিবলিঙ্গে জলাভিষেক ও বেলপাতা", "ঘিয়ের প্রদীপ জ্বালিয়ে 'ওঁ নমঃ শিবায়' জপ"],
                                "hi": ["दिन में सात्विक फलाहार व्रत", "प्रदोष काल में शिवलिंग अभिषेक व बेलपत्र अर्पण", "शुद्ध घी का दीपक जलाकर शिव स्तुति करें"],
                            },
                        )
                    )

            # 4. Monthly Sankashti Chaturthi (Krishna Chaturthi with local Moonrise!)
            for lun in lunations:
                am_idx = int(lun["amanta_idx"])
                is_adh = bool(lun["is_adhika"])
                if not is_adh and am_idx == 6:
                    # Skip Karwa Chauth duplicate (already Major)
                    continue
                span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], 18)
                if not span:
                    continue
                t_s, t_e = span
                d, muh, par, caut, ref_jd, times, note = _select_day_and_muhurat(
                    t_s, t_e, vyapti="chandrodaya", lat=latitude, lon=longitude, tz=tz
                )
                if d.year != year:
                    continue
                fid = f"sankashti-{d.isoformat()}"
                if fid in seen_ids:
                    continue
                seen_ids.add(fid)
                hm_lbl = _lunar_month_names(am_idx, 18, trad, is_adh)
                is_tue = d.weekday() == 1
                sc_name = (
                    {"en": "Angarki Sankashti Chaturthi", "bn": "অঙ্গারকী সংকষ্টী চতুর্থী", "hi": "अंगारकी संकष्टी चतुर्थी"}
                    if is_tue
                    else {"en": "Sankashti Chaturthi Vrat", "bn": "সংকষ্টী চতুর্থী ব্রত", "hi": "संकष्टी चतुर्थी व्रत"}
                )
                items.append(
                    _make_item(
                        fid=fid,
                        name=sc_name,
                        d=d,
                        category="vrat",
                        tithi={"en": f"{hm_lbl['en']} Krishna Chaturthi", "bn": f"{hm_lbl['bn']} কৃষ্ণা চতুর্থী", "hi": f"{hm_lbl['hi']} कृष्ण चतुर्थी"},
                        tithi_window=_fmt_span(t_s, t_e, tz),
                        badge={"en": "Ganesha Vrat", "bn": "গণেশ চতুর্থী", "hi": "संकष्टी व्रत"},
                        accent_color="#DC2626",
                        muhurat=muh,
                        parana=par,
                        amanta_idx=am_idx,
                        tithi_idx=18,
                        is_adhika=is_adh,
                        nakshatra=_nakshatra_at_jd(ref_jd),
                        ref_jd=ref_jd,
                        times=times,
                        note=note,
                        remedy={
                            "en": "Ketu & Obstacle Relief: Offer 21 Durva grass & perform Chandra Arghya at Moonrise for debt/career hurdles.",
                            "bn": "কেতু ও কর্মবাধা মুক্তি: ২১টি দূর্বা অর্পণ এবং চন্দ্রোদয়ের পর চন্দ্রার্ঘ্য কর্মক্ষেত্রে অচলাবস্থা দূর করে।",
                            "hi": "केतु व संकट निवारण: 21 दूर्वा अर्पित कर चंद्रोदय पर चंद्र को अर्घ्य देने से कार्य व ऋण बाधा दूर होती है।",
                        },
                        caution={},
                        shloka="॥ वक्रतुण्ड महाकाय सूर्यकोटि समप्रभ । निर्विघ्नं कुरु मे देव सर्वकार्येषु सर्वदा ॥",
                        desc={
                            "en": "Monthly Ganesha fast broken only after evening Moonrise darshan and Chandra Arghya.",
                            "bn": "বিঘ্নহর্তা শ্রীগণেশের মাসিক ব্রত; সন্ধ্যায় চন্দ্রোদয় দর্শন ও অর্ঘ্য দানের পর উপবাস ভঙ্গ করা হয়।",
                            "hi": "विघ्नहर्ता श्री गणेश का मासिक व्रत; संध्या चंद्रोदय दर्शन व अर्घ्य उपरांत पारण किया जाता है।",
                        },
                        rituals={
                            "en": ["Offer 21 Durva blades & hibiscus to Ganesha", "Recite Sankatanashan Ganesha Stotram", "Offer Moon Arghya at Moonrise before evening meal"],
                            "bn": ["২১টি দূর্বা ও লাল ফুল শ্রীগণেশকে অর্পণ", "সংকটনাশন গণেশ স্তোত্র পাঠ", "চন্দ্রোদয়ের পর অর্ঘ্য দিয়ে প্রসাদ গ্রহণ"],
                            "hi": ["गणेश जी को 21 दूर्वा व लाल पुष्प अर्पित करें", "संकटनाशन गणेश स्तोत्र का पाठ", "चंद्रोदय के बाद चंद्र अर्घ्य देकर व्रत खोलें"],
                        },
                    )
                )

            # 5. Remaining Monthly Solar Sankrantis (excluding Makar & Mesha already Major)
            for s_idx in range(12):
                if s_idx in covered_sankranti_signs:
                    continue
                target_deg = float(s_idx * 30)
                est_month = ((s_idx - 9) % 12) + 1
                ing_jd = _find_solar_ingress_jd(target_deg, year, est_month)
                f_date, p_s, p_e = _punya_kaal(s_idx, ing_jd, latitude, longitude, tz)
                if f_date.year != year:
                    continue
                sp = _fmt_span(p_s, p_e, tz)
                ing_clk = _fmt_clock(ing_jd, tz)
                ing_day = _short_date(_jd_to_local_dt(ing_jd, tz).date())
                sn_en, sn_bn, sn_hi, r_en, r_bn, r_hi = SANKRANTI_RASHI_INFO[s_idx]
                fid = f"sankranti-{s_idx}-{f_date.isoformat()}"
                if fid in seen_ids:
                    continue
                seen_ids.add(fid)
                items.append(
                    _make_item(
                        fid=fid,
                        name={"en": sn_en, "bn": sn_bn, "hi": sn_hi},
                        d=f_date,
                        category="sankranti",
                        tithi={"en": f"Sun enters {r_en}", "bn": f"সূর্যের {r_bn}-তে প্রবেশ", "hi": f"सूर्य का {r_hi} में प्रवेश"},
                        tithi_window=f"{ing_clk}",
                        badge={"en": "Solar Sankranti", "bn": "সৌর সংক্রান্তি", "hi": "सौर संक्रांति"},
                        accent_color="#EA580C",
                        muhurat={"en": f"Punya Kaal: {sp}", "bn": f"পুণ্যকাল: {sp}", "hi": f"पुण्य काल: {sp}"},
                        parana={},
                        **_lunar_at(_sun_times_local(f_date, latitude, longitude, tz)["sunrise"]),
                        nakshatra=_nakshatra_at_jd(ing_jd),
                        times=[_time("punya", tz, p_s, p_e), _time("ingress", tz, ing_jd)],
                        note={
                            "en": f"The Sun enters {r_en} on {ing_day['en']} at {ing_clk}.",
                            "bn": f"সূর্য {r_bn} রাশিতে ঢোকে {ing_day['bn']}, {ing_clk}-এ।",
                            "hi": f"सूर्य {ing_day['hi']} को {ing_clk} पर {r_hi} राशि में प्रवेश करता है।",
                        },
                        remedy={
                            "en": "Surya Punya Daan: Offer morning water to the Sun in a copper Kalash and donate grains/sesame.",
                            "bn": "সংক্রান্তি পুণ্যদান: তামার পাত্রে সূর্যার্ঘ্য ও তিল-অন্ন দান পাপক্ষয় ও স্বাস্থ্যোন্নতি আনে।",
                            "hi": "संक्रांति पुण्य दान: तांबे के लोटे से सूर्य को अर्घ्य दें तथा अन्न-तिल का दान करें।",
                        },
                        caution={},
                        shloka="॥ ॐ घृणि सूर्याय नमः आदित्याय विद्महे ॥",
                        desc={
                            "en": f"{sn_en} marks Surya Bhagavan's transition into {r_en}, ideal for charity, river bath, and Surya Arghya.",
                            "bn": f"{sn_bn}-তে সূর্যদেব {r_bn}-তে প্রবেশ করেন। এই তিথিতে স্নান, দান ও সূর্যোপাসনা বহুগুণ ফল দেয়।",
                            "hi": f"{sn_hi} सूर्यदेव के {r_hi} प्रवेश का पावन दिवस है, जो स्नान व दान के लिए अत्यंत पुण्यदायी है।",
                        },
                        rituals={
                            "en": ["Offer Surya Arghya at sunrise", "Chant Aditya Hridaya Stotra", "Donate grains or seasonal food"],
                            "bn": ["প্রভাতে সূর্যার্ঘ্য নিবেদন", "আদিত্য হৃদয় স্তোত্র পাঠ", "শস্য বা সাত্ত্বিক খাদ্য দান"],
                            "hi": ["सूर्योदय पर सूर्य को अर्घ्य अर्पित करें", "आदित्य हृदय स्तोत्र का पाठ करें", "यथाशक्ति अन्न-वस्त्र दान करें"],
                        },
                        ref_jd=ing_jd,
                        calculation_basis="solar_ingress",
                    )
                )

            # 6. Remaining Monthly Vinayaka Chaturthi (Shukla Chaturthi)
            for lun in lunations:
                am_idx = int(lun["amanta_idx"])
                is_adh = bool(lun["is_adhika"])
                if not is_adh and am_idx == 5:
                    # Skip Ganesh Chaturthi duplicate (already Major)
                    continue
                span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], 3)
                if not span:
                    continue
                t_s, t_e = span
                d, muh, par, caut, ref_jd, times, note = _select_day_and_muhurat(
                    t_s, t_e, vyapti="madhyahna", lat=latitude, lon=longitude, tz=tz
                )
                if d.year != year:
                    continue
                fid = f"vinayaka-{d.isoformat()}"
                if fid in seen_ids:
                    continue
                seen_ids.add(fid)
                hm_lbl = _lunar_month_names(am_idx, 3, trad, is_adh)
                items.append(
                    _make_item(
                        fid=fid,
                        name={"en": "Vinayaka Chaturthi Vrat", "bn": "বিনায়ক চতুর্থী ব্রত", "hi": "विनायक चतुर्थी व्रत"},
                        d=d,
                        category="vrat",
                        tithi={"en": f"{hm_lbl['en']} Shukla Chaturthi", "bn": f"{hm_lbl['bn']} শুক্লা চতুর্থী", "hi": f"{hm_lbl['hi']} शुक्ल चतुर्थी"},
                        tithi_window=_fmt_span(t_s, t_e, tz),
                        badge={"en": "Vinayaka Vrat", "bn": "বিনায়ক চতুর্থী", "hi": "विनायक व्रत"},
                        accent_color="#F97316",
                        muhurat=muh,
                        parana={},
                        amanta_idx=am_idx,
                        tithi_idx=3,
                        is_adhika=is_adh,
                        nakshatra=_nakshatra_at_jd(ref_jd),
                        ref_jd=ref_jd,
                        times=times,
                        note=note,
                        remedy={
                            "en": "Budha & Ketu Harmony: Worship Ganesha during Madhyahna with 21 Durva & red sandalwood for wisdom and obstacle-free decisions.",
                            "bn": "বুধ ও কেতু মঙ্গল: মধ্যাহ্নে ২১টি দূর্বা ও রক্তচন্দনে গণেশ পূজা বুদ্ধি-বাধা ও কাজের জটিলতা দূর করে।",
                            "hi": "बुध व केतु शुद्धि: मध्याह्न में गणेश जी को 21 दूर्वा व लाल चंदन अर्पित करने से निर्णय व कार्य सिद्धि होती है।",
                        },
                        caution={
                            "en": "Classical Caution: Avoid direct evening Moon sighting on Shukla Chaturthi.",
                            "bn": "শাস্ত্রীয় নিয়ম: শুক্লা চতুর্থীর সন্ধ্যায় সরাসরি চন্দ্রদর্শন এড়িয়ে চলুন।",
                            "hi": "शास्त्रीय नियम: शुक्ल चतुर्थी की रात्रि में चंद्र दर्शन वर्जित माना जाता है।",
                        },
                        shloka="॥ ॐ गं गणपतये नमः । विघ्ननाशाय धीमहि ॥",
                        desc={
                            "en": "Monthly Shukla Chaturthi Ganesha worship performed during afternoon Madhyahna Muhurat for new beginnings and clarity.",
                            "bn": "শুক্লপক্ষের চতুর্থীতে মধ্যাহ্ন কালে সিদ্ধিদাতা শ্রীগণেশের মাসিক পূজা ও উপবাস; কর্মোন্নতি ও শুভ সূচনার জন্য প্রশস্ত।",
                            "hi": "प्रत्येक मास की शुक्ल चतुर्थी को मध्याह्न काल में भगवान गणेश की विशेष पूजा एवं व्रत।",
                        },
                        rituals={
                            "en": ["Perform Madhyahna Ganesha Puja with 21 Durva blades", "Offer Modak/Ladoo & red hibiscus", "Recite Ganesha Atharvashirsha"],
                            "bn": ["মধ্যাহ্নে ২১টি দূর্বা ও জবাফুলে গণেশ পূজা", "মোদক বা লাড্ডু ভোগ নিবেদন", "গণেশ অথর্বশীর্ষ বা সংকটনাশন স্তোত্র পাঠ"],
                            "hi": ["मध्याह्न में 21 दूर्वा व पुष्प से गणेश पूजन", "मोदक या लड्डू का भोग लगाएं", "गणेश अथर्वशीर्ष का पाठ करें"],
                        },
                    )
                )

            # 7. Remaining Monthly Masik Shivaratri (Krishna Chaturdashi)
            for lun in lunations:
                am_idx = int(lun["amanta_idx"])
                is_adh = bool(lun["is_adhika"])
                if not is_adh and am_idx == 10:
                    # Skip Maha Shivaratri duplicate (already Major)
                    continue
                span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], 28)
                if not span:
                    continue
                t_s, t_e = span
                d, muh, par, caut, ref_jd, times, note = _select_day_and_muhurat(
                    t_s, t_e, vyapti="nishita", lat=latitude, lon=longitude, tz=tz
                )
                if d.year != year:
                    continue
                fid = f"shivaratri-{d.isoformat()}"
                if fid in seen_ids:
                    continue
                seen_ids.add(fid)
                hm_lbl = _lunar_month_names(am_idx, 28, trad, is_adh)
                items.append(
                    _make_item(
                        fid=fid,
                        name={"en": "Masik Shivaratri", "bn": "মাসিক শিবরাত্রি ব্রত", "hi": "मासिक शिवरात्रि व्रत"},
                        d=d,
                        category="vrat",
                        tithi={"en": f"{hm_lbl['en']} Krishna Chaturdashi", "bn": f"{hm_lbl['bn']} কৃষ্ণা চতুর্দশী", "hi": f"{hm_lbl['hi']} कृष्ण चतुर्दशी"},
                        tithi_window=_fmt_span(t_s, t_e, tz),
                        badge={"en": "Monthly Shiva Night", "bn": "মাসিক শিবরাত্রি", "hi": "मासिक शिवरात्रि"},
                        accent_color="#4F46E5",
                        muhurat=muh,
                        parana={},
                        amanta_idx=am_idx,
                        tithi_idx=28,
                        is_adhika=is_adh,
                        nakshatra=_nakshatra_at_jd(ref_jd),
                        ref_jd=ref_jd,
                        times=times,
                        note=note,
                        remedy={
                            "en": "Chandra, Shani & Rahu Shanti (Siddh Sutra): Offer raw milk + Ganges water + Bilva leaves on Shivling in Nishita Kaal chanting Om Namah Shivaya.",
                            "bn": "চন্দ্র-শনি-রাহু শান্তি: নিশীথ কালে শিবলিঙ্গে কাঁচা দুধ, গঙ্গাজল ও বেলপাতা অর্পণ করে মহামৃত্যুঞ্জয় জপ করুন।",
                            "hi": "चंद्र-शनि शांति (सिद्ध सूत्र): निशीथ काल में शिवलिंग पर कच्चा दूध, गंगाजल व बेलपत्र अर्पित कर 'ॐ नमः शिवाय' जपें।",
                        },
                        caution={},
                        shloka="॥ ॐ नमः शिवाय । शम्भो शङ्कर करुणाकर नमामि ते ॥",
                        desc={
                            "en": "Sacred monthly Krishna Chaturdashi night dedicated to Lord Shiva & Mata Parvati, deeply effective during Nishita Kaal meditation.",
                            "bn": "প্রতি মাসের কৃষ্ণা চতুর্দশীতে নিশীথ কালে দেবাদিদেব মহাদেবের পবিত্র মাসিক শিবরাত্রি উপবাস ও রুদ্রাভিষেক।",
                            "hi": "प्रत्येक मास की कृष्ण चतुर्दशी को निशीथ काल में भगवान शिव व मां पार्वती की पावन मासिक शिवरात्रि पूजा।",
                        },
                        rituals={
                            "en": ["Perform Rudrabhishek with milk, honey & water in Nishita Kaal", "Offer Bilva leaves & Dhatura flowers", "Meditate chanting Panchakshari or Mahamrityunjaya Mantra"],
                            "bn": ["নিশীথ কালে দুধ, মধু ও জলে রুদ্রাভিষেক", "বেলপাতা ও আকন্দ-ধুতরা ফুল নিবেদন", "পঞ্চাক্ষরী বা মহামৃত্যুঞ্জয় মন্ত্র জপ"],
                            "hi": ["निशीथ काल में दूध, शहद व जल से रुद्राभिषेक", "बेलपत्र व भस्म अर्पण", "पंचाक्षरी या महामृत्युंजय मंत्र जाप"],
                        },
                    )
                )

            # 8. Remaining Monthly Purnimas (with Siddh Jyotish Sutra Chandra Peace Upay)
            for lun in lunations:
                am_idx = int(lun["amanta_idx"])
                is_adh = bool(lun["is_adhika"])
                if not is_adh and (am_idx, False) in covered_purnima_keys:
                    continue
                span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], 14)
                if not span:
                    continue
                t_s, t_e = span
                d, muh, par, caut, ref_jd, times, note = _select_day_and_muhurat(
                    t_s, t_e, vyapti="chandrodaya", lat=latitude, lon=longitude, tz=tz
                )
                if d.year != year:
                    continue
                fid = f"purnima-{d.isoformat()}"
                if fid in seen_ids:
                    continue
                seen_ids.add(fid)
                hm_lbl = _lunar_month_names(am_idx, 14, trad, is_adh)
                items.append(
                    _make_item(
                        fid=fid,
                        name={"en": f"{hm_lbl['en']} Purnima (Satyanarayana Vrat)", "bn": f"{hm_lbl['bn']} পূর্ণিমা ও সত্যনারায়ণ পূজা", "hi": f"{hm_lbl['hi']} पूर्णिमा (सत्यनारायण व्रत)"},
                        d=d,
                        category="purnima",
                        tithi={"en": f"{hm_lbl['en']} Shukla Purnima", "bn": f"{hm_lbl['bn']} শুক্লা পূর্ণিমা", "hi": f"{hm_lbl['hi']} शुक्ल पूर्णिमा"},
                        tithi_window=_fmt_span(t_s, t_e, tz),
                        badge={"en": "Full Moon Vrat", "bn": "পূর্ণিমা ব্রত", "hi": "पूर्णिमा व्रत"},
                        accent_color="#F59E0B",
                        muhurat=muh,
                        parana=par,
                        amanta_idx=am_idx,
                        tithi_idx=14,
                        is_adhika=is_adh,
                        nakshatra=_nakshatra_at_jd(ref_jd),
                        ref_jd=ref_jd,
                        times=times,
                        note=note,
                        remedy={
                            "en": "Siddh Sutra (Afflicted Moon): Place a halved lemon or sweet rice kheer overnight under full moonlight and consume at sunrise; offer Chandra Arghya & white sweets/milk charity.",
                            "bn": "সিদ্ধ সূত্র (দুর্বল চন্দ্র শান্তি): পূর্ণিমার চাঁদের আলোয় সারা রাত পায়েস বা অর্ধ-কাটা পাতিলেবু রেখে সকালে গ্রহণ, চন্দ্রার্ঘ্য ও সাদা দুধ-চাল দান মানসিক শান্তি আনে।",
                            "hi": "सिद्ध ज्योतिष सूत्र (अशुभ चंद्र शांति): पूर्णिमा की चांदनी में रात भर कटा नींबू या खीर रखकर सूर्योदय पर ग्रहण करें तथा चंद्रार्घ्य व सफेद वस्तु दान करें।",
                        },
                        caution=caut,
                        shloka="॥ ॐ सोमाय नमः । दधिशंखतुषाराभं क्षीरोदार्णवसंभवम् ॥",
                        desc={
                            "en": "Auspicious Full Moon observance honoring Lord Satyanarayana & Chandra Dev. Ideal for Chandra-dosha pacification, kheer offering, and charity.",
                            "bn": "পবিত্র পূর্ণিমা তিথি — শ্রীসত্যনারায়ণের পূজা ও সিন্নি, চন্দ্রার্ঘ্য এবং চন্দ্রদোষ শান্তির সর্বোত্তম দিন।",
                            "hi": "पावन पूर्णिमा व्रत — श्री सत्यनारायण कथा, चंद्रार्घ्य, खीर प्रसाद और चंद्र दोष निवारण का श्रेष्ठ दिवस।",
                        },
                        rituals={
                            "en": ["Perform Satyanarayana Katha & offer sweet kheer/sinni", "Offer Chandra Arghya at Moonrise", "Apply Siddh Sutra moonlight remedy & donate white grains/milk"],
                            "bn": ["সন্ধ্যায় শ্রীসত্যনারায়ণের পূজা ও পাঁচালি পাঠ", "চন্দ্রোদয়ের পর অর্ঘ্য ও পায়েস নিবেদন", "দুধ, চাল বা মিষ্টি দান ও গুরুজন-মাতার আশীর্বাদ গ্রহণ"],
                            "hi": ["संध्या में श्री सत्यनारायण कथा व खीर भोग", "चंद्रोदय पर चंद्र देव को अर्घ्य", "सफेद अन्न, दूध व चांदी/चीनी का दान करें"],
                        },
                    )
                )

            # 9. Remaining Monthly Amavasyas (with Somvati/Shani detection & Pitru/Ashwattha Upay)
            for lun in lunations:
                am_idx = int(lun["amanta_idx"])
                is_adh = bool(lun["is_adhika"])
                if not is_adh and (am_idx, False) in covered_amavasya_keys:
                    continue
                span = _find_tithi_interval(lun["jd_start"], lun["jd_end"], 29)
                if not span:
                    continue
                t_s, t_e = span
                d, muh, par, caut, ref_jd, times, note = _select_day_and_muhurat(
                    t_s, t_e, vyapti="aparahna", lat=latitude, lon=longitude, tz=tz
                )
                if d.year != year:
                    continue
                fid = f"amavasya-{d.isoformat()}"
                if fid in seen_ids:
                    continue
                seen_ids.add(fid)
                hm_lbl = _lunar_month_names(am_idx, 29, trad, is_adh)
                wk = d.weekday()
                if wk == 0:
                    am_name = {"en": f"Somvati Amavasya ({hm_lbl['en']})", "bn": f"সোমবতী অমাবস্যা ({hm_lbl['bn']})", "hi": f"सोमवती अमावस्या ({hm_lbl['hi']})"}
                    am_badge = {"en": "Somvati Yoga", "bn": "সোমবতী অমাবস্যা", "hi": "सोमवती योग"}
                elif wk == 5:
                    am_name = {"en": f"Shani Amavasya ({hm_lbl['en']})", "bn": f"শনিশ্চরী অমাবস্যা ({hm_lbl['bn']})", "hi": f"शनि अमावस्या ({hm_lbl['hi']})"}
                    am_badge = {"en": "Shani Shanti", "bn": "শনি অমাবস্যা", "hi": "शनि अमावस्या"}
                else:
                    am_name = {"en": f"{hm_lbl['en']} Amavasya (Darsha)", "bn": f"{hm_lbl['bn']} অমাবস্যা (দর্শ ও পিতৃতর্পণ)", "hi": f"{hm_lbl['hi']} अमावस्या (पितृ पर्व)"}
                    am_badge = {"en": "Pitru Amavasya", "bn": "অমাবস্যা তিথি", "hi": "अमावस्या"}
                items.append(
                    _make_item(
                        fid=fid,
                        name=am_name,
                        d=d,
                        category="amavasya",
                        tithi={"en": f"{hm_lbl['en']} Amavasya", "bn": f"{hm_lbl['bn']} কৃষ্ণা অমাবস্যা", "hi": f"{hm_lbl['hi']} कृष्ण अमावस्या"},
                        tithi_window=_fmt_span(t_s, t_e, tz),
                        badge=am_badge,
                        accent_color="#475569",
                        muhurat=muh,
                        parana={},
                        amanta_idx=am_idx,
                        tithi_idx=29,
                        is_adhika=is_adh,
                        nakshatra=_nakshatra_at_jd(ref_jd),
                        ref_jd=ref_jd,
                        times=times,
                        note=note,
                        remedy={
                            "en": "Pitru Dosha & Shani Upay (Siddh Sutra / Lal Kitab): Perform South-facing black sesame + water Pitru Tarpan before noon and light a mustard-oil diya beneath an Ashwattha (Peepal) tree after sunset.",
                            "bn": "পিতৃদোষ ও শনি শান্তি (সিদ্ধ উপায়): মধ্যাহ্নের আগে দক্ষিণমুখী হয়ে তিল-জলে পিতৃতর্পণ এবং সন্ধ্যায় অশ্বত্থ গাছের তলায় সর্ষের তেলের প্রদীপ জ্বালান।",
                            "hi": "पितृ व शनि शांति (लाल किताब): मध्याह्न पूर्व दक्षिणमुखी होकर तिल-जल से पितृ तर्पण करें तथा सायंकाल पीपल (अश्वत्थ) के नीचे सरसों के तेल का दीपक जलाएं।",
                        },
                        caution=caut,
                        shloka="॥ ॐ पितृगणाय विद्महे जगतधारिणे धीमहि तन्नो पित्रो प्रचोदयात् ॥",
                        desc={
                            "en": "Sacred New Moon dedicated to ancestral Tarpan (Pitru Shraddha), river bathing, and Ashwattha (Peepal) tree charity to pacify Pitru Dosha and Saturn.",
                            "bn": "পিতৃপুরুষের তর্পণ, গঙ্গাস্নান, অন্নদান ও শনি-রাহু শান্তির পরম তিথি — বিশেষত সোমবতী বা শনি অমাবস্যায় অশ্বত্থ বৃক্ষ পূজা বহুগুণ ফল দেয়।",
                            "hi": "पितृ तर्पण, पवित्र स्नान, दान और पीपल वृक्ष पूजा द्वारा पितृ व शनि दोष शांति का पावन अमावस्या पर्व।",
                        },
                        rituals={
                            "en": ["Offer South-facing water + black sesame Pitru Tarpan", "Water an Ashwattha (Peepal) tree & light evening mustard-oil diya", "Donate food, black sesame, or grains humbly"],
                            "bn": ["দক্ষিণমুখী হয়ে কালো তিল ও জলে পিতৃতর্পণ", "সকালে অশ্বত্থ মূলে জল ও সন্ধ্যায় সর্ষের তেলের প্রদীপ", "কাক ও গরুকে অন্নদান এবং অভাবীকে দান"],
                            "hi": ["दक्षिण दिशा की ओर काले तिल व जल से पितृ तर्पण", "पीपल वृक्ष पर जल अर्पण व सायंकाल सरसों के तेल का दीपक", "अन्न, वस्त्र या काले तिल का दान करें"],
                        },
                    )
                )

            # 10. Solar & Lunar Eclipses in target year
            for lun in lunations:
                new_moon = lun["jd_start"]
                full_moon = _tithi_end(new_moon + 13.8, 180.0)
                for ecl in (
                    solar_eclipse_near(new_moon, latitude, longitude),
                    lunar_eclipse_near(full_moon, latitude, longitude),
                ):
                    if ecl is None:
                        continue
                    fields = _eclipse_fields(ecl, tz)
                    if fields["d"].year != year or fields["fid"] in seen_ids:
                        continue
                    seen_ids.add(fields["fid"])
                    month = _lunar_at(ecl.maximum)
                    items.append(
                        _make_item(
                            **fields,
                            amanta_idx=month["amanta_idx"],
                            is_adhika=month["is_adhika"],
                        )
                    )

    items.sort(key=lambda x: (x.date, 0 if x.category in ("major", "jayanti") else 1, x.id))
    return tuple(items)


def calculate_festivals_for_year(
    year: int,
    ref_date: date | None = None,
    *,
    latitude: float = 22.5726,
    longitude: float = 88.3639,
    timezone_name: str = "Asia/Kolkata",
    ayanamsa: str = "lahiri",
    tradition: str = "amanta",
    include_minor: bool = True,
) -> list[FestivalItem]:
    """All festivals, vrats, Sankrantis and eclipses of a year, counted from `ref_date`."""
    if ref_date is None:
        ref_date = datetime.now(_zone(timezone_name)[0]).date()
    out: list[FestivalItem] = []
    for item in _festivals_of_year(
        year, latitude, longitude, timezone_name, ayanamsa, tradition, include_minor
    ):
        days = (date.fromisoformat(item.date) - ref_date).days
        out.append(
            item.model_copy(
                update={
                    "days_remaining": days,
                    "is_today": days == 0,
                    "is_upcoming": days >= 0,
                    "is_past": days < 0,
                }
            )
        )
    return out


# Named festivals that also belong to a group they are not filed under.
_GROUP_EXTRAS: dict[str, frozenset[str]] = {
    "ekadashi": frozenset({"gita-jayanti", "devutthana-ekadashi"}),
    "sankranti": frozenset({"makar-sankranti", "pohela-boishakh", "charak-puja"}),
    "purnima": frozenset(
        {"hanuman-jayanti", "holi", "guru-purnima", "raksha-bandhan", "kojagari-lakshmi-puja"}
    ),
    "amavasya": frozenset({"mahalaya", "diwali", "kali-puja", "vat-savitri"}),
    "bengali": frozenset(
        {
            "pohela-boishakh",
            "nil-shashthi",
            "charak-puja",
            "jamai-shashthi",
            "jagannath-rath-yatra",
            "vipattarini-vrat",
            "vipattarini-vrat-2",
            "vipattarini-vrat-3",
            "mahalaya",
            "maha-sashthi",
            "maha-saptami",
            "durga-puja",
            "maha-navami",
            "dussehra-vijayadashami",
            "kojagari-lakshmi-puja",
            "kali-puja",
            "bhai-dooj",
        }
    ),
}


def in_festival_group(festival_id: str, category: str, group: str) -> bool:
    """Whether a holy day shows under a filter such as "purnima" or "bengali"."""
    return category == group or festival_id in _GROUP_EXTRAS.get(group, ())


def get_upcoming_festivals(
    ref_date: date | None = None,
    limit: int = 15,
    *,
    latitude: float = 22.5726,
    longitude: float = 88.3639,
    timezone_name: str = "Asia/Kolkata",
    ayanamsa: str = "lahiri",
    tradition: str = "amanta",
    include_minor: bool = False,
) -> list[FestivalItem]:
    """Returns dynamic upcoming festivals strictly starting from `ref_date` onwards."""
    tz, timezone_name = _zone(timezone_name)

    if ref_date is None:
        ref_date = datetime.now(tz).date()

    current_year = ref_date.year
    f_this = calculate_festivals_for_year(
        current_year,
        ref_date,
        latitude=latitude,
        longitude=longitude,
        timezone_name=timezone_name,
        ayanamsa=ayanamsa,
        tradition=tradition,
        include_minor=include_minor,
    )
    f_next = calculate_festivals_for_year(
        current_year + 1,
        ref_date,
        latitude=latitude,
        longitude=longitude,
        timezone_name=timezone_name,
        ayanamsa=ayanamsa,
        tradition=tradition,
        include_minor=include_minor,
    )

    upcoming = [f for f in (f_this + f_next) if f.days_remaining >= 0]
    upcoming.sort(key=lambda x: (x.date, 0 if x.category in ("major", "jayanti") else 1))

    seen: set[str] = set()
    result: list[FestivalItem] = []
    for item in upcoming:
        if item.id not in seen:
            seen.add(item.id)
            result.append(item)
            if len(result) >= limit:
                break
    return result


def get_festival_calendar(
    year: int | None = None,
    ref_date: date | None = None,
    *,
    city: str = "Kolkata, India",
    latitude: float = 22.5726,
    longitude: float = 88.3639,
    timezone_name: str = "Asia/Kolkata",
    ayanamsa: str = "lahiri",
    tradition: str = "amanta",
    include_minor: bool = True,
) -> FestivalCalendarResponse:
    """Builds complete Festival Calendar response with dynamic next upcoming spotlight."""
    tz, timezone_name = _zone(timezone_name)

    if ref_date is None:
        ref_date = datetime.now(tz).date()

    target_year = year if year is not None else ref_date.year
    festivals = calculate_festivals_for_year(
        target_year,
        ref_date,
        latitude=latitude,
        longitude=longitude,
        timezone_name=timezone_name,
        ayanamsa=ayanamsa,
        tradition=tradition,
        include_minor=include_minor,
    )

    # Spotlight prioritizes upcoming prominent festivals/ekadashi/vrat highlights
    upcoming_prominent = get_upcoming_festivals(
        ref_date,
        limit=1,
        latitude=latitude,
        longitude=longitude,
        timezone_name=timezone_name,
        ayanamsa=ayanamsa,
        tradition=tradition,
        include_minor=False,
    )
    next_upcoming = upcoming_prominent[0] if upcoming_prominent else None

    cat_counts: dict[str, int] = {}
    for f in festivals:
        cat_counts[f.category] = cat_counts.get(f.category, 0) + 1

    return FestivalCalendarResponse(
        year=target_year,
        total_count=len(festivals),
        city=city,
        timezone_name=timezone_name,
        ayanamsa=ayanamsa,
        tradition=tradition,
        categories_count=cat_counts,
        next_upcoming=next_upcoming,
        festivals=festivals,
        engine="NASA JPL DE440",
        calculated_at=datetime.now(UTC).isoformat(),
    )
