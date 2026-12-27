"""Varshphal (annual horoscope) report PDF for one calendar year (en/bn/hi).

A calendar year spans two Tajika years: the one that began on the birthday in
the previous year, and the one that begins on this year's birthday. Both
Varsha Pravesh charts are cast (Tajika Year Lord as used across DivinLink),
Mudda dasha runs through each, and the months are rated from the running
Mudda lord plus the real transits of the month. Saturn, Jupiter and Rahu/Ketu
dates, BNN life-event windows and Lal Kitab remedies come from the existing
engines. No AI is used: the same details always give the same report.
"""

from __future__ import annotations

from calendar import monthrange
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pymupdf

from app.models.report_store import ReportPerson
from app.services.astrology import gochar, tajika
from app.services.astrology.ephemeris import swe
from app.services.astrology.house_utils import sidereal_houses
from app.services.astrology.lal_kitab_data import get_combination
from app.services.astrology.mudda_dasha import lord_at, mudda_dasha
from app.services.astrology.timezone_resolver import offset_for_zone_at
from app.services.report_store.pdf_kit import A4, MARGIN, ReportPdf, bullets, esc, table, today
from app.services.report_store.terms import num, sign, tr

SIGNS_EN = gochar.SIGNS_EN


def _t(lang: str, en: str, bn: str, hi: str) -> str:
    return {"bn": bn, "hi": hi}.get(lang, en)


def _pick(lang: str, triple: tuple[str, str, str]) -> str:
    return _t(lang, *triple)


MONTHS = {
    "en": [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ],
    "bn": [
        "জানুয়ারি",
        "ফেব্রুয়ারি",
        "মার্চ",
        "এপ্রিল",
        "মে",
        "জুন",
        "জুলাই",
        "আগস্ট",
        "সেপ্টেম্বর",
        "অক্টোবর",
        "নভেম্বর",
        "ডিসেম্বর",
    ],
    "hi": [
        "जनवरी",
        "फ़रवरी",
        "मार्च",
        "अप्रैल",
        "मई",
        "जून",
        "जुलाई",
        "अगस्त",
        "सितंबर",
        "अक्टूबर",
        "नवंबर",
        "दिसंबर",
    ],
}

# What a Mudda period of each planet tends to bring (written for this report).
MUDDA_THEME: dict[str, tuple[str, str, str]] = {
    "Sun": (
        "Authority, recognition and dealings with government or seniors; watch ego and health of the eyes and heart.",
        "কর্তৃত্ব, স্বীকৃতি, সরকার বা ঊর্ধ্বতনদের সঙ্গে কাজ; অহংকার এবং চোখ ও হৃদয়ের স্বাস্থ্যে সতর্কতা।",
        "अधिकार, मान-सम्मान, सरकार या वरिष्ठों से काम; अहंकार और आँख व हृदय के स्वास्थ्य पर ध्यान।",
    ),
    "Moon": (
        "Mind, mother, home and public contact; emotions run high, travel and change of place are likely.",
        "মন, মা, ঘর ও জনসংযোগ; আবেগ বাড়ে, ভ্রমণ বা স্থান পরিবর্তনের সম্ভাবনা।",
        "मन, माता, घर और जनसंपर्क; भावनाएँ प्रबल, यात्रा या स्थान परिवर्तन संभव।",
    ),
    "Mars": (
        "Energy, courage, property and siblings; good for bold action, but guard against disputes, cuts and haste.",
        "শক্তি, সাহস, সম্পত্তি ও ভাইবোন; সাহসী পদক্ষেপে ভালো, তবে বিবাদ, আঘাত ও তাড়াহুড়ো এড়ান।",
        "ऊर्जा, साहस, संपत्ति और भाई-बहन; साहसी कदम के लिए अच्छा, पर विवाद, चोट और जल्दबाज़ी से बचें।",
    ),
    "Rahu": (
        "Sudden turns, foreign links, technology and ambition; avoid shortcuts, speculation and unclear deals.",
        "আকস্মিক মোড়, বিদেশ, প্রযুক্তি ও উচ্চাকাঙ্ক্ষা; শর্টকাট, ফাটকা ও অস্পষ্ট লেনদেন এড়ান।",
        "अचानक मोड़, विदेश, तकनीक और महत्वाकांक्षा; शॉर्टकट, सट्टा और अस्पष्ट सौदों से बचें।",
    ),
    "Jupiter": (
        "Growth, wisdom, children, teachers and blessings; a good time for learning, marriage talks and investment.",
        "বৃদ্ধি, জ্ঞান, সন্তান, গুরু ও আশীর্বাদ; শিক্ষা, বিবাহের কথা ও বিনিয়োগে শুভ সময়।",
        "वृद्धि, ज्ञान, संतान, गुरु और आशीर्वाद; शिक्षा, विवाह वार्ता और निवेश के लिए शुभ समय।",
    ),
    "Saturn": (
        "Hard work, discipline and delays; results come slowly but last. Care for joints, elders and workers.",
        "পরিশ্রম, শৃঙ্খলা ও বিলম্ব; ফল ধীরে আসে কিন্তু স্থায়ী। হাড়-জোড়, বয়স্ক ও কর্মীদের যত্ন নিন।",
        "परिश्रम, अनुशासन और विलंब; फल धीरे पर स्थायी। जोड़ों, बुज़ुर्गों और कर्मचारियों का ध्यान रखें।",
    ),
    "Mercury": (
        "Trade, writing, study, friends and quick decisions; good for business, exams and paperwork.",
        "ব্যবসা, লেখা, পড়াশোনা, বন্ধু ও দ্রুত সিদ্ধান্ত; ব্যবসা, পরীক্ষা ও কাগজপত্রে ভালো।",
        "व्यापार, लेखन, अध्ययन, मित्र और त्वरित निर्णय; व्यापार, परीक्षा और कागज़ी काम के लिए अच्छा।",
    ),
    "Ketu": (
        "Detachment, spiritual pull and sudden endings; keep plans simple and look after small health signs.",
        "বৈরাগ্য, আধ্যাত্মিক টান ও আকস্মিক সমাপ্তি; পরিকল্পনা সরল রাখুন, ছোট শারীরিক লক্ষণে নজর দিন।",
        "वैराग्य, आध्यात्मिक झुकाव और अचानक समापन; योजनाएँ सरल रखें, छोटे स्वास्थ्य संकेतों पर ध्यान दें।",
    ),
    "Venus": (
        "Love, comfort, vehicles, art and money; a pleasant phase for relationships and purchases, avoid excess.",
        "প্রেম, আরাম, বাহন, শিল্প ও অর্থ; সম্পর্ক ও কেনাকাটায় সুখকর সময়, অতিরিক্ততা এড়ান।",
        "प्रेम, सुख-सुविधा, वाहन, कला और धन; संबंधों और ख़रीदारी के लिए सुखद समय, अति से बचें।",
    ),
}

HOUSE_THEME: dict[int, tuple[str, str, str]] = {
    1: ("self and health", "নিজের ও স্বাস্থ্য", "स्वयं और स्वास्थ्य"),
    2: ("money and family", "অর্থ ও পরিবার", "धन और परिवार"),
    3: ("effort, siblings, short trips", "পরিশ্রম, ভাইবোন, ছোট যাত্রা", "प्रयास, भाई-बहन, छोटी यात्राएँ"),
    4: ("home, mother, property", "ঘর, মা, সম্পত্তি", "घर, माता, संपत्ति"),
    5: ("children, study, romance", "সন্তান, বিদ্যা, প্রেম", "संतान, शिक्षा, प्रेम"),
    6: ("debts, illness, rivals", "ঋণ, রোগ, প্রতিদ্বন্দ্বী", "ऋण, रोग, प्रतिद्वंद्वी"),
    7: ("spouse and partnerships", "দাম্পত্য ও অংশীদারি", "जीवनसाथी और साझेदारी"),
    8: ("sudden events and hidden matters", "আকস্মিক ঘটনা ও গোপন বিষয়", "अचानक घटनाएँ और गुप्त विषय"),
    9: ("luck, father, faith", "ভাগ্য, পিতা, ধর্ম", "भाग्य, पिता, धर्म"),
    10: ("career and status", "কর্ম ও পদমর্যাদা", "कर्म और प्रतिष्ठा"),
    11: ("gains and friends", "লাভ ও বন্ধু", "लाभ और मित्र"),
    12: ("expenses, travel abroad, rest", "ব্যয়, বিদেশযাত্রা, বিশ্রাম", "व्यय, विदेश यात्रा, विश्राम"),
}

ROLE = {
    "Janma Lagna lord": ("Birth Lagna lord", "জন্ম লগ্নপতি", "जन्म लग्नेश"),
    "Varsha Lagna lord": ("Year Lagna lord", "বর্ষ লগ্নপতি", "वर्ष लग्नेश"),
    "Muntha lord": ("Muntha lord", "মুন্থা পতি", "मुंथा स्वामी"),
    "Tri-rashi pati": ("Tri-rashi pati", "ত্রিরাশি পতি", "त्रिराशि पति"),
    "Dina-ratri pati": ("Day/night lord", "দিন-রাত্রি পতি", "दिन-रात्रि पति"),
}

SAHAM_AREAS: list[tuple[str, tuple[str, str, str]]] = [
    ("punya", ("Fortune (Punya)", "ভাগ্য (পুণ্য)", "भाग्य (पुण्य)")),
    ("rajya", ("Career and status (Rajya)", "কর্ম ও পদ (রাজ্য)", "कर्म और पद (राज्य)")),
    ("artha", ("Money (Artha)", "অর্থ (অর্থ)", "धन (अर्थ)")),
    ("labha", ("Gains (Labha)", "লাভ (লাভ)", "लाभ (लाभ)")),
    ("vivaha", ("Marriage (Vivaha)", "বিবাহ (বিবাহ)", "विवाह (विवाह)")),
    ("putra", ("Children (Putra)", "সন্তান (পুত্র)", "संतान (पुत्र)")),
    ("vidya", ("Education (Vidya)", "বিদ্যা (বিদ্যা)", "शिक्षा (विद्या)")),
    ("roga", ("Health risk (Roga)", "রোগ (রোগ)", "रोग (रोग)")),
    ("karya_siddhi", ("Success of efforts (Karya Siddhi)", "কার্যসিদ্ধি", "कार्य सिद्धि")),
    ("paradesha", ("Travel abroad (Paradesha)", "বিদেশ (পরদেশ)", "विदेश (परदेश)")),
]
# Sahams whose activation is a warning rather than a promise.
_MALEFIC_SAHAMS = {"roga"}

WEEKDAY = {
    "Sun": ("Sunday", "রবিবার", "रविवार"),
    "Moon": ("Monday", "সোমবার", "सोमवार"),
    "Mars": ("Tuesday", "মঙ্গলবার", "मंगलवार"),
    "Mercury": ("Wednesday", "বুধবার", "बुधवार"),
    "Jupiter": ("Thursday", "বৃহস্পতিবার", "गुरुवार"),
    "Venus": ("Friday", "শুক্রবার", "शुक्रवार"),
    "Saturn": ("Saturday", "শনিবার", "शनिवार"),
    "Rahu": ("Saturday", "শনিবার", "शनिवार"),
    "Ketu": ("Tuesday", "মঙ্গলবার", "मंगलवार"),
}
COLOUR = {
    "Sun": ("Red, saffron", "লাল, গেরুয়া", "लाल, केसरिया"),
    "Moon": ("White, silver", "সাদা, রুপালি", "सफ़ेद, चाँदी जैसा"),
    "Mars": ("Coral red", "প্রবাল লাল", "मूँगा लाल"),
    "Mercury": ("Green", "সবুজ", "हरा"),
    "Jupiter": ("Yellow", "হলুদ", "पीला"),
    "Venus": ("White, light pink", "সাদা, হালকা গোলাপি", "सफ़ेद, हल्का गुलाबी"),
    "Saturn": ("Dark blue, black", "গাঢ় নীল, কালো", "गहरा नीला, काला"),
    "Rahu": ("Smoky grey", "ধূসর", "धूसर"),
    "Ketu": ("Grey, mixed shades", "ধূসর, মিশ্র রং", "धूसर, मिश्रित रंग"),
}
PLANET_NUMBER = {
    "Sun": 1,
    "Moon": 2,
    "Jupiter": 3,
    "Rahu": 4,
    "Mercury": 5,
    "Venus": 6,
    "Ketu": 7,
    "Saturn": 8,
    "Mars": 9,
}

_GOOD_HOUSES = {1, 2, 4, 5, 7, 9, 10, 11}
_BAD_HOUSES = {6, 8, 12}
_TRANSIT_WEIGHT = {
    "Jupiter": 3,
    "Saturn": 3,
    "Rahu": 2,
    "Ketu": 1,
    "Mars": 1,
    "Sun": 1,
    "Venus": 1,
    "Mercury": 1,
}
_BAND = {
    "good": ("Favourable", "অনুকূল", "अनुकूल"),
    "mixed": ("Mixed", "মিশ্র", "मिश्रित"),
    "hard": ("Needs care", "সতর্কতা প্রয়োজন", "सावधानी आवश्यक"),
}
_BAND_CLASS = {"good": "good", "mixed": "mid", "hard": "bad"}


# --------------------------------------------------------------------------- data


def _zone(person: ReportPerson) -> ZoneInfo:
    try:
        return ZoneInfo(person.timezone_name or "Asia/Kolkata")
    except Exception:
        return ZoneInfo("Asia/Kolkata")


def _natal(person: ReportPerson) -> dict[str, Any]:
    local = datetime(person.year, person.month, person.day, person.hour, person.minute)
    utc = (local - timedelta(hours=float(person.timezone))).replace(tzinfo=UTC)
    positions = gochar.positions_at(utc)  # sets Lahiri
    _, ascmc = sidereal_houses(gochar._jd(utc), person.latitude, person.longitude, b"P")
    asc_lon = float(ascmc[0]) % 360.0
    asc_sign = int(asc_lon // 30) + 1
    return {
        "utc": utc,
        "positions": positions,
        "asc_lon": asc_lon,
        "asc_sign": asc_sign,
        "sun_lon": float(positions["Sun"]["longitude"]),
        "moon_lon": float(positions["Moon"]["longitude"]),
        "moon_sign": int(positions["Moon"]["sign_num"]),
        "houses": {p: gochar._house(asc_sign, int(v["sign_num"])) for p, v in positions.items()},
    }


def _pravesh_utc(natal: dict[str, Any], person: ReportPerson, year: int) -> datetime:
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    jd = tajika.solar_return_jd(natal["sun_lon"], year, person.month, person.day)
    y, m, d, hours = swe.revjul(jd, swe.GREG_CAL)
    return datetime(y, m, d, tzinfo=UTC) + timedelta(hours=hours)


def _varsha(natal: dict[str, Any], person: ReportPerson, start_year: int) -> dict[str, Any] | None:
    """The Tajika year that begins on the birthday in `start_year`."""
    if start_year < person.year:
        return None
    start = _pravesh_utc(natal, person, start_year)
    end = _pravesh_utc(natal, person, start_year + 1)
    local = start.astimezone(_zone(person))
    tz_offset = offset_for_zone_at(
        person.timezone_name or "Asia/Kolkata",
        local.year,
        local.month,
        local.day,
        local.hour,
        local.minute,
    ).offset_hours
    chart = tajika.calculate_varshaphala(
        natal_sun=natal["sun_lon"],
        natal_asc_sign=natal["asc_sign"],
        birth_year=person.year,
        birth_month=person.month,
        birth_day=person.day,
        target_year=start_year,
        latitude=person.latitude,
        longitude=person.longitude,
        tz_offset=tz_offset,
        ayanamsa="lahiri",
    )
    if not chart:
        return None
    age = start_year - person.year
    periods = mudda_dasha(natal["moon_lon"], age, start, end)
    houses = {p["planet"]: int(p["house"]) for p in chart["planets"]}
    bala = {row["planet"]: float(row["bala"]) for row in chart["panchavargiya_table"]}
    return {
        "start": start,
        "end": end,
        "age": age,
        "chart": chart,
        "periods": periods,
        "houses": houses,
        "bala": bala,
    }


def _lord_score(varsha: dict[str, Any], lord: str) -> int:
    house = varsha["houses"].get(lord, 0)
    score = 2 if house in _GOOD_HOUSES else (-2 if house in _BAD_HOUSES else 0)
    bala = varsha["bala"].get(lord)  # Rahu/Ketu have no Pancha Vargiya bala
    if bala is not None:
        score += 1 if bala >= 10 else (-1 if bala < 5 else 0)
    return score


def _transit_score(natal: dict[str, Any], when: datetime) -> float:
    pos = gochar.positions_at(when)
    total = got = 0.0
    for planet, weight in _TRANSIT_WEIGHT.items():
        house = gochar._house(natal["moon_sign"], int(pos[planet]["sign_num"]))
        total += weight
        got += weight if house in gochar.VEDHA[planet] else -weight
    return got / total if total else 0.0


def _band(score: float) -> str:
    return "good" if score >= 0.25 else ("hard" if score <= -0.25 else "mixed")


def _varsha_for(varshas: list[dict[str, Any]], when: datetime) -> dict[str, Any] | None:
    for v in varshas:
        if v["start"] <= when < v["end"]:
            return v
    return None


def _personal_year(person: ReportPerson, year: int) -> int:
    from app.services.astrology.numerology_engine import personal_year_number

    return personal_year_number(person.month, person.day, year)


def _date(dt: datetime, person: ReportPerson, lang: str, with_time: bool = False) -> str:
    local = dt.astimezone(_zone(person))
    text = local.strftime("%d/%m/%Y %H:%M" if with_time else "%d/%m/%Y")
    return num(text, lang)


def _ymd(day: str, lang: str) -> str:
    """'2027-06-03' as 03/06/2027 (digits localised)."""
    if len(day) >= 10 and day[4] == "-" and day[7] == "-":
        return num(f"{day[8:10]}/{day[5:7]}/{day[0:4]}", lang)
    return num(day, lang)


def _iso_date(iso: str, person: ReportPerson, lang: str) -> str:
    return _date(datetime.fromisoformat(iso), person, lang)


# --------------------------------------------------------------------------- pages


def _cover(
    pdf: ReportPdf,
    person: ReportPerson,
    year: int,
    current: dict[str, Any] | None,
    months: list[dict[str, Any]],
) -> None:
    lang = pdf.lang
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK",
        _t(lang, f"Varshphal {year}", f"বর্ষফল {num(year, lang)}", f"वर्षफल {year}"),
        _t(
            lang,
            "Your year month by month: Tajika year chart, Mudda dasha, transits and remedies",
            "মাস ধরে আপনার বছর: তাজিক বর্ষকুণ্ডলী, মুদ্দা দশা, গোচর ও প্রতিকার",
            "महीने दर महीने आपका वर्ष: ताजिक वर्ष कुंडली, मुद्दा दशा, गोचर और उपाय",
        ),
    )
    birth = num(f"{person.day:02d}/{person.month:02d}/{person.year}", lang)
    time_txt = (
        num(f"{person.hour:02d}:{person.minute:02d}", lang)
        if person.time_known
        else _t(lang, "time not known", "সময় অজানা", "समय अज्ञात")
    )
    lines = [
        f"<div style='font-size:15pt;font-weight:700;color:#6E1515;'>{esc(person.name)}</div>",
        f"<p>{esc(birth)}, {esc(time_txt)}, {esc(person.place)}</p>",
    ]
    if current:
        ch = current["chart"]
        lines.append(
            "<p>"
            + esc(_t(lang, "New Tajika year begins", "নতুন তাজিক বর্ষ শুরু", "नया ताजिक वर्ष आरंभ"))
            + f": <b>{esc(_date(current['start'], person, lang, True))}</b><br/>"
            + esc(_t(lang, "Year Lord", "বর্ষেশ", "वर्षेश"))
            + f": <b>{esc(tr(ch['year_lord'], lang))}</b> &nbsp;|&nbsp; "
            + esc(_t(lang, "Muntha", "মুন্থা", "मुंथा"))
            + f": <b>{esc(tr(ch['muntha_sign'], lang))}</b> ({esc(_t(lang, 'house', 'ভাব', 'भाव'))} {esc(num(ch['muntha_house'], lang))})</p>"
        )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 120),
        "<div class='box'>" + "".join(lines) + "</div>",
    )
    y += 135
    counts = {k: sum(1 for m in months if m["band"] == k) for k in ("good", "mixed", "hard")}
    cells = "".join(
        f"<td style='text-align:center;width:33%;'><div class='{_BAND_CLASS[k]}' style='font-size:18pt;'>{esc(num(counts[k], lang))}</div>"
        f"<div class='small'>{esc(_pick(lang, _BAND[k]))}</div></td>"
        for k in ("good", "mixed", "hard")
    )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 90),
        f"<p><b>{esc(_t(lang, 'Your 12 months at a glance', 'এক নজরে ১২ মাস', 'एक नज़र में 12 महीने'))}</b></p><table><tr>{cells}</tr></table>",
    )
    y += 100
    strip = "".join(
        f"<td style='text-align:center;padding:3pt 1pt;'><div class='small'>{esc(MONTHS[lang][m['month'] - 1][:3] if lang == 'en' else MONTHS[lang][m['month'] - 1])}</div>"
        f"<div class='{_BAND_CLASS[m['band']]}'>{'+' if m['band'] == 'good' else ('!' if m['band'] == 'hard' else '~')}</div></td>"
        for m in months
    )
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 60),
        f"<table><tr>{strip}</tr></table>",
    )
    y += 75
    pdf.html_box(
        batch,
        pymupdf.Rect(MARGIN, y, A4.width - MARGIN, y + 110),
        "<p class='small'>"
        + esc(
            _t(
                lang,
                "Prepared by the DivinLink Vedic engine from your birth details: Lahiri ayanamsa, NASA JPL ephemeris, the Tajika "
                "(Varshaphala) method for the year chart and Mudda dasha, and real planetary transits for every month. "
                "The same details always give the same report. Astrology is guidance, not a guarantee.",
                "আপনার জন্মতথ্য থেকে DivinLink-এর বৈদিক ইঞ্জিন এই রিপোর্ট তৈরি করেছে: লাহিড়ী অয়নাংশ, নাসা জেপিএল এফিমেরিস, বর্ষকুণ্ডলী ও মুদ্দা দশার জন্য "
                "তাজিক (বর্ষফল) পদ্ধতি এবং প্রতি মাসের প্রকৃত গ্রহগোচর। একই তথ্য দিলে সবসময় একই রিপোর্ট আসবে। জ্যোতিষ পথনির্দেশ, নিশ্চয়তা নয়।",
                "यह रिपोर्ट आपके जन्म विवरण से DivinLink के वैदिक इंजन ने बनाई है: लाहिड़ी अयनांश, नासा जेपीएल एफ़ेमेरिस, वर्ष कुंडली और मुद्दा दशा के लिए "
                "ताजिक (वर्षफल) पद्धति, और हर महीने का वास्तविक ग्रह गोचर। एक ही विवरण पर हमेशा एक ही रिपोर्ट बनेगी। ज्योतिष मार्गदर्शन है, गारंटी नहीं।",
            )
        )
        + f"<br/>{esc(_t(lang, 'Report date', 'রিপোর্টের তারিখ', 'रिपोर्ट तिथि'))}: {esc(today(lang))}</p>",
    )
    batch.flush()


def _charts_page(
    pdf: ReportPdf, natal: dict[str, Any], varshas: list[dict[str, Any]], person: ReportPerson
) -> None:
    lang = pdf.lang
    page, batch = pdf.new_page()
    y = pdf.banner(
        page,
        batch,
        "DIVINLINK",
        _t(lang, "Birth chart and year charts", "জন্মকুণ্ডলী ও বর্ষকুণ্ডলী", "जन्म कुंडली और वर्ष कुंडली"),
        person.name,
    )
    w = (A4.width - 2 * MARGIN - 20) / 2
    natal_planets = [
        (p, natal["houses"][p], bool(v["is_retrograde"])) for p, v in natal["positions"].items()
    ]
    pdf.vedic_chart(
        page,
        batch,
        pymupdf.Rect(MARGIN, y, MARGIN + w, y + w + 18),
        asc_sign=natal["asc_sign"],
        planets=natal_planets,
        title=_t(lang, "Birth chart (Lagna)", "জন্মকুণ্ডলী (লগ্ন)", "जन्म कुंडली (लग्न)"),
    )
    slots = [(MARGIN + w + 20, y)]
    if len(varshas) > 1:
        slots.append((MARGIN + (A4.width - 2 * MARGIN - w) / 2, y + w + 40))
    for (x, top), v in zip(slots, reversed(varshas), strict=False):
        ch = v["chart"]
        v_sign = SIGNS_EN.index(ch["varsha_lagna_sign"]) + 1
        planets = [(p["planet"], int(p["house"]), False) for p in ch["planets"]]
        title = (
            _t(lang, "Year chart from", "বর্ষকুণ্ডলী, শুরু", "वर्ष कुंडली, आरंभ")
            + " "
            + _date(v["start"], person, lang)
        )
        pdf.vedic_chart(
            page,
            batch,
            pymupdf.Rect(x, top, x + w, top + w + 18),
            asc_sign=v_sign,
            planets=planets,
            title=title,
        )
    batch.flush()


def _story_html(
    person: ReportPerson,
    year: int,
    natal: dict[str, Any],
    varshas: list[dict[str, Any]],
    months: list[dict[str, Any]],
    lang: str,
    *,
    sat_data: dict[str, Any] | None = None,
    slow_data: list[dict[str, Any]] | None = None,
    start_pos_data: dict[str, Any] | None = None,
    windows_data: list[dict[str, Any]] | None = None,
) -> str:
    T = lambda en, bn, hi: _t(lang, en, bn, hi)  # noqa: E731
    parts: list[str] = []
    current = varshas[-1]
    year_start = datetime(year, 1, 1, tzinfo=_zone(person))
    year_end = datetime(year + 1, 1, 1, tzinfo=_zone(person))

    # 1. Year at a glance
    parts.append(
        f"<h2>{esc(T('1. Your year at a glance', '১. এক নজরে আপনার বছর', '1. एक नज़र में आपका वर्ष'))}</h2>"
    )
    parts.append(
        "<p>"
        + esc(
            T(
                f"In the Tajika system a year runs from one birthday to the next, starting at the exact moment the Sun returns "
                f"to its birth position (Varsha Pravesh). The calendar year {year} therefore spans two such years.",
                f"তাজিক পদ্ধতিতে বছর এক জন্মদিন থেকে পরের জন্মদিন পর্যন্ত চলে, সূর্য জন্মকালীন অবস্থানে ফেরার মুহূর্ত (বর্ষপ্রবেশ) থেকে। "
                f"তাই {num(year, 'bn')} সালের ক্যালেন্ডার বছরে দুটি তাজিক বর্ষ পড়ে।",
                f"ताजिक पद्धति में वर्ष एक जन्मदिन से अगले जन्मदिन तक चलता है, सूर्य के जन्मकालीन स्थान पर लौटने के क्षण (वर्ष प्रवेश) से। "
                f"इसलिए {year} के कैलेंडर वर्ष में दो ताजिक वर्ष आते हैं।",
            )
        )
        + "</p>"
    )
    head = [T("Detail", "বিষয়", "विवरण")]
    cols: list[list[str]] = []
    for v in varshas:
        head.append(T("Year from ", "বর্ষ শুরু ", "वर्ष आरंभ ") + _date(v["start"], person, lang))
        ch = v["chart"]
        fav = ch["muntha_favourable"]
        cols.append(
            [
                esc(_date(v["start"], person, lang, True)),
                esc(num(v["age"], lang)),
                esc(tr(ch["varsha_lagna_sign"], lang)),
                f"<b>{esc(tr(ch['year_lord'], lang))}</b>",
                f"{esc(tr(ch['muntha_sign'], lang))}, {esc(T('house', 'ভাব', 'भाव'))} {esc(num(ch['muntha_house'], lang))} "
                f"<span class='{'good' if fav else 'bad'}'>({esc(T('favourable', 'শুভ', 'शुभ') if fav else T('unfavourable', 'অশুভ', 'अशुभ'))})</span>",
                esc(tr(ch["muntha_lord"], lang)),
                esc(T("Day", "দিন", "दिन") if ch["is_day"] else T("Night", "রাত্রি", "रात्रि")),
            ]
        )
    labels = [
        T("Varsha Pravesh", "বর্ষপ্রবেশ", "वर्ष प्रवेश"),
        T("Completed years", "পূর্ণ বয়স", "पूर्ण आयु"),
        T("Year Lagna", "বর্ষ লগ্ন", "वर्ष लग्न"),
        T("Year Lord", "বর্ষেশ", "वर्षेश"),
        T("Muntha", "মুন্থা", "मुंथा"),
        T("Muntha lord", "মুন্থাপতি", "मुंथा स्वामी"),
        T("Day or night chart", "দিবা/রাত্রি কুণ্ডলী", "दिवा/रात्रि कुंडली"),
    ]
    rows = [[esc(label)] + [c[i] for c in cols] for i, label in enumerate(labels)]
    parts.append(table(head, rows))
    ch = current["chart"]
    parts.append(
        f"<div class='box'><b>{esc(T('How the Year Lord was chosen', 'বর্ষেশ কীভাবে নির্ণয় হলো', 'वर्षेश कैसे चुना गया'))}</b>"
        + table(
            [
                T("Office", "পদ", "पद"),
                T("Planet", "গ্রহ", "ग्रह"),
                T("House", "ভাব", "भाव"),
                T("Aspects Year Lagna", "বর্ষলগ্নে দৃষ্টি", "वर्ष लग्न पर दृष्टि"),
                T("Strength", "বল", "बल"),
            ],
            [
                [
                    esc(_pick(lang, ROLE.get(b["role"], (b["role"],) * 3))),
                    esc(tr(b["planet"], lang)),
                    esc(num(b["house"], lang)),
                    esc(T("Yes", "হ্যাঁ", "हाँ") if b["aspect"] else T("No", "না", "नहीं")),
                    esc(num(f"{float(b['bala']):.2f}", lang)),
                ]
                for b in ch["office_bearers"]
            ],
            num_cols=(2, 4),
        )
        + "<p class='small'>"
        + esc(
            T(
                "The Year Lord is the strongest (Pancha Vargiya bala, out of 20) of the five office-bearers that aspects the year's Lagna.",
                "পাঁচ পদাধিকারী গ্রহের মধ্যে যে বর্ষলগ্নে দৃষ্টি দেয় এবং পঞ্চবর্গীয় বলে (২০-এর মধ্যে) সবচেয়ে শক্তিশালী, সে-ই বর্ষেশ।",
                "पाँच पदाधिकारी ग्रहों में जो वर्ष लग्न पर दृष्टि डालता है और पंचवर्गीय बल (20 में से) में सबसे बली है, वही वर्षेश है।",
            )
        )
        + "</p></div>"
    )

    # 2. Mudda dasha
    parts.append(
        f"<h2>{esc(T('2. Mudda dasha: the periods of your year', '২. মুদ্দা দশা: বছরের দশাকাল', '2. मुद्दा दशा: वर्ष की दशाएँ'))}</h2>"
    )
    parts.append(
        "<p>"
        + esc(
            T(
                "Mudda dasha compresses the 120-year Vimshottari cycle into one Tajika year. Each planet rules a few weeks; "
                "how well it is placed in the year chart sets the tone of those weeks.",
                "মুদ্দা দশা ১২০ বছরের বিংশোত্তরী চক্রকে এক তাজিক বর্ষে সংক্ষিপ্ত করে। প্রতিটি গ্রহ কয়েক সপ্তাহ শাসন করে; "
                "বর্ষকুণ্ডলীতে সে কতটা শুভ স্থানে আছে তা সেই সপ্তাহগুলির সুর ঠিক করে।",
                "मुद्दा दशा 120 वर्ष के विंशोत्तरी चक्र को एक ताजिक वर्ष में संक्षिप्त करती है। हर ग्रह कुछ सप्ताह शासन करता है; "
                "वर्ष कुंडली में उसकी स्थिति उन सप्ताहों का स्वर तय करती है।",
            )
        )
        + "</p>"
    )
    mrows = []
    for v in varshas:
        for p in v["periods"]:
            if p["end"] <= year_start or p["start"] >= year_end:
                continue
            score = _lord_score(v, p["lord"])
            band = "good" if score >= 2 else ("hard" if score <= -2 else "mixed")
            house = v["houses"].get(p["lord"], 0)
            mrows.append(
                [
                    f"<b>{esc(tr(p['lord'], lang))}</b>",
                    esc(_date(max(p["start"], year_start), person, lang)),
                    esc(_date(min(p["end"], year_end) - timedelta(seconds=1), person, lang)),
                    f"{esc(num(house, lang))}<br/><span class='small'>{esc(_pick(lang, HOUSE_THEME[house]) if house else '')}</span>",
                    f"<span class='{_BAND_CLASS[band]}'>{esc(_pick(lang, _BAND[band]))}</span>",
                    f"<span class='small'>{esc(_pick(lang, MUDDA_THEME[p['lord']]))}</span>",
                ]
            )
    parts.append(
        table(
            [
                T("Lord", "দশাপতি", "दशा स्वामी"),
                T("From", "থেকে", "से"),
                T("To", "পর্যন্ত", "तक"),
                T("House in year chart", "বর্ষকুণ্ডলীতে ভাব", "वर्ष कुंडली में भाव"),
                T("Tone", "ফল", "फल"),
                T("What it brings", "কী আনে", "क्या लाता है"),
            ],
            mrows,
        )
    )

    # 3. Month by month
    parts.append(f"<h2>{esc(T('3. Month by month', '৩. মাস অনুযায়ী', '3. महीने दर महीने'))}</h2>")
    for m in months:
        month_name = MONTHS[lang][m["month"] - 1]
        band = m["band"]
        lords = ", ".join(tr(lord, lang) for lord in m["lords"])
        parts.append(
            f"<h3>{esc(month_name)} {esc(num(year, lang))} &nbsp;<span class='{_BAND_CLASS[band]}'>{esc(_pick(lang, _BAND[band]))}</span></h3>"
        )
        text = []
        if m["lords"]:
            main = m["lords"][0]
            house = m["house"]
            text.append(
                T(
                    f"Mudda period of {lords}. {tr(main, 'en')} sits in house {house} of the year chart ({HOUSE_THEME[house][0]}), so these matters come forward."
                    if house
                    else f"Mudda period of {lords}.",
                    f"{lords}-এর মুদ্দা দশা। বর্ষকুণ্ডলীতে {tr(main, 'bn')} {num(house, 'bn')} ভাবে ({HOUSE_THEME[house][1]}), তাই এই বিষয়গুলি সামনে আসবে।"
                    if house
                    else f"{lords}-এর মুদ্দা দশা।",
                    f"{lords} की मुद्दा दशा। वर्ष कुंडली में {tr(main, 'hi')} {house}वें भाव ({HOUSE_THEME[house][2]}) में है, इसलिए ये विषय आगे आएँगे।"
                    if house
                    else f"{lords} की मुद्दा दशा।",
                )
            )
            text.append(_pick(lang, MUDDA_THEME[main]))
        parts.append(f"<p>{esc(' '.join(text))}</p>")
        if m["ingresses"]:
            items = []
            for ing in m["ingresses"]:
                good = ing["favourable"]
                items.append(
                    f"{_date(datetime.fromisoformat(ing['at']), person, lang)}: {tr(ing['planet'], lang)} → {sign(ing['to_sign'] - 1, lang)}"
                    + (f" ({T('retrograde', 'বক্রী', 'वक्री')})" if ing.get("is_retrograde") else "")
                    + f", {T('house from Moon', 'চন্দ্র থেকে ভাব', 'चंद्र से भाव')} {num(ing['house_from_moon'], lang)}"
                    + f" ({T('good', 'শুভ', 'शुभ') if good else T('testing', 'কঠিন', 'कठिन')})"
                )
            parts.append(bullets(items))

    # 4. Life areas through Sahams
    parts.append(
        f"<h2>{esc(T('4. Life areas this year (Sahams)', '৪. এ বছরের জীবনক্ষেত্র (সহম)', '4. इस वर्ष के जीवन क्षेत्र (सहम)'))}</h2>"
    )
    parts.append(
        "<p>"
        + esc(
            T(
                "A Saham is a sensitive point of the year chart for one matter. It gives results when it and its lord fall in good houses of the year chart.",
                "সহম হলো বর্ষকুণ্ডলীতে কোনো একটি বিষয়ের সংবেদনশীল বিন্দু। সহম ও তার অধিপতি শুভ ভাবে থাকলে সেই বিষয়ে ফল মেলে।",
                "सहम वर्ष कुंडली में किसी एक विषय का संवेदनशील बिंदु है। सहम और उसका स्वामी शुभ भावों में हों तो उस विषय में फल मिलता है।",
            )
        )
        + "</p>"
    )
    by_key = {s["key"]: s for s in ch["sahams"]}
    v_sign = SIGNS_EN.index(ch["varsha_lagna_sign"]) + 1
    srows = []
    for key, label in SAHAM_AREAS:
        s = by_key.get(key)
        if not s:
            continue
        house = gochar._house(v_sign, int(s["sign_num"]))
        lord_house = current["houses"].get(s["lord"], 0)
        good = house in _GOOD_HOUSES and lord_house not in _BAD_HOUSES
        weak = house in _BAD_HOUSES or lord_house in _BAD_HOUSES
        if key in _MALEFIC_SAHAMS:
            verdict = (
                ("bad", T("Active: take care", "সক্রিয়: সাবধান", "सक्रिय: सावधानी"))
                if good
                else ("good", T("Quiet", "শান্ত", "शांत"))
            )
        elif good:
            verdict = ("good", T("Supported", "সহায়ক", "सहायक"))
        elif weak:
            verdict = ("bad", T("Needs effort", "পরিশ্রম প্রয়োজন", "प्रयास आवश्यक"))
        else:
            verdict = ("mid", T("Average", "মাঝারি", "मध्यम"))
        srows.append(
            [
                f"<b>{esc(_pick(lang, label))}</b>",
                f"{esc(tr(s['sign'], lang))} ({esc(num(house, lang))})",
                f"{esc(tr(s['lord'], lang))} ({esc(num(lord_house, lang) if lord_house else '-')})",
                f"<span class='{verdict[0]}'>{esc(verdict[1])}</span>",
            ]
        )
    parts.append(
        table(
            [
                T("Area", "বিষয়", "क्षेत्र"),
                T("Saham in (house)", "সহম (ভাব)", "सहम (भाव)"),
                T("Lord in (house)", "অধিপতি (ভাব)", "स्वामी (भाव)"),
                T("This year", "এ বছর", "इस वर्ष"),
            ],
            srows,
        )
    )

    # 5. Big transits
    parts.append(
        f"<h2>{esc(T('5. Saturn, Jupiter, Rahu and Ketu this year', '৫. এ বছরে শনি, বৃহস্পতি, রাহু ও কেতু', '5. इस वर्ष शनि, गुरु, राहु और केतु'))}</h2>"
    )
    tz_name = person.timezone_name or "Asia/Kolkata"
    sat = (
        sat_data
        if sat_data is not None
        else gochar.saturn_periods(
            natal["moon_sign"],
            datetime(year - 8, 1, 1, tzinfo=UTC),
            datetime(year + 9, 1, 1, tzinfo=UTC),
        )
    )
    sat_lines = []
    labels = {
        "sade_sati": T("Sade Sati", "সাড়েসাতি", "साढ़ेसाती"),
        "kantaka_dhaiya": T(
            "Kantaka Dhaiya (4th from Moon)", "কণ্টক আড়াইয়া (চন্দ্র থেকে ৪র্থ)", "कंटक ढैय्या (चंद्र से चौथा)"
        ),
        "ashtama_dhaiya": T(
            "Ashtama Dhaiya (8th from Moon)", "অষ্টম আড়াইয়া (চন্দ্র থেকে ৮ম)", "अष्टम ढैय्या (चंद्र से आठवाँ)"
        ),
    }
    active_saturn = False
    for key, label in labels.items():
        for span in sat.get(key) or []:
            a, b = datetime.fromisoformat(span["start"]), datetime.fromisoformat(span["end"])
            if b <= year_start or a >= year_end:
                continue
            active_saturn = True
            phases, s_day, e_day = gochar.describe_saturn_span(span, lang, tz_name)
            sat_lines.append(
                f"<b>{esc(label)}</b>: {esc(_ymd(s_day, lang))} → {esc(_ymd(e_day, lang))}<br/><span class='small'>{esc(phases)}</span>"
            )
    if sat_lines:
        parts.append("<div class='warn'>" + "<br/>".join(sat_lines) + "</div>")
    else:
        parts.append(
            "<div class='ok'>"
            + esc(
                T(
                    "No Sade Sati or Dhaiya touches this year.",
                    "এ বছরে সাড়েসাতি বা আড়াইয়া নেই।",
                    "इस वर्ष साढ़ेसाती या ढैय्या नहीं है।",
                )
            )
            + "</div>"
        )
    slow = (
        slow_data
        if slow_data is not None
        else gochar.ingresses(
            year_start.astimezone(UTC),
            year_end.astimezone(UTC),
            natal_asc_sign=natal["asc_sign"],
            natal_moon_sign=natal["moon_sign"],
            planets=["Jupiter", "Saturn", "Rahu", "Ketu"],
        )
    )
    start_pos = (
        start_pos_data
        if start_pos_data is not None
        else gochar.positions_at(year_start.astimezone(UTC))
    )
    trows = []
    for planet in ("Jupiter", "Saturn", "Rahu", "Ketu"):
        s0 = int(start_pos[planet]["sign_num"])
        hm = gochar._house(natal["moon_sign"], s0)
        trows.append(
            [
                f"<b>{esc(tr(planet, lang))}</b>",
                esc(_date(year_start, person, lang)),
                f"{esc(sign(s0 - 1, lang))} ({esc(num(hm, lang))})",
                f"<span class='{'good' if hm in gochar.VEDHA[planet] else 'bad'}'>{esc(T('good', 'শুভ', 'शुभ') if hm in gochar.VEDHA[planet] else T('testing', 'কঠিন', 'कठिन'))}</span>",
            ]
        )
    for ing in slow:
        trows.append(
            [
                f"<b>{esc(tr(ing['planet'], lang))}</b>"
                + (
                    f" <span class='small'>({esc(T('retrograde', 'বক্রী', 'वक्री'))})</span>"
                    if ing.get("is_retrograde")
                    else ""
                ),
                esc(_iso_date(ing["at"], person, lang)),
                f"{esc(sign(ing['to_sign'] - 1, lang))} ({esc(num(ing['house_from_moon'], lang))})",
                f"<span class='{'good' if ing['favourable'] else 'bad'}'>{esc(T('good', 'শুভ', 'शुभ') if ing['favourable'] else T('testing', 'কঠিন', 'कठिन'))}</span>",
            ]
        )
    parts.append(
        table(
            [
                T("Planet", "গ্রহ", "ग्रह"),
                T("Date", "তারিখ", "तिथि"),
                T("Sign (house from Moon)", "রাশি (চন্দ্র থেকে ভাব)", "राशि (चंद्र से भाव)"),
                T("Effect", "ফল", "फल"),
            ],
            trows,
        )
    )

    # 6. Life-event windows (BNN + double transit)
    if windows_data is not None:
        windows = windows_data
    else:
        try:
            d1 = [_NatalPlanet("Asc", natal["asc_sign"])] + [
                _NatalPlanet(p, int(v["sign_num"])) for p, v in natal["positions"].items()
            ]
            timeline = gochar.bnn_5year_event_timeline(
                year_start.astimezone(UTC),
                natal_asc_sign=natal["asc_sign"],
                d1_planets=d1,
                gender=person.gender or "male",
                language=lang,
                years=1,
                display_tz=tz_name,
            )
            windows = [
                w
                for w in timeline.get("event_windows") or []
                if str(w.get("start_date", "")) < f"{year + 1}-01-01"
                and str(w.get("end_date", "")) >= f"{year}-01-01"
            ]
        except Exception:  # an extra chapter; the report stands without it
            windows = []
    if windows:
        parts.append(
            f"<h2>{esc(T('6. Important windows of the year', '৬. বছরের গুরুত্বপূর্ণ সময়', '6. वर्ष के महत्वपूर्ण समय'))}</h2>"
        )
        parts.append(
            "<p>"
            + esc(
                T(
                    "From the Bhrigu Nandi Nadi transit rules and the Jupiter-Saturn double transit over your birth chart.",
                    "ভৃগু নন্দী নাড়ী গোচর নিয়ম এবং জন্মকুণ্ডলীর ওপর বৃহস্পতি-শনির দ্বৈত গোচর থেকে।",
                    "भृगु नंदी नाड़ी गोचर नियमों और जन्म कुंडली पर गुरु-शनि के दोहरे गोचर से।",
                )
            )
            + "</p>"
        )
        wrows = []
        for w in windows[:14]:
            s_day = max(str(w["start_date"]), f"{year}-01-01")
            e_day = min(str(w["end_date"]), f"{year}-12-31")
            wrows.append(
                [
                    f"<b>{esc(w.get('category_label', ''))}</b>",
                    esc(num(f"{s_day[8:10]}/{s_day[5:7]} → {e_day[8:10]}/{e_day[5:7]}", lang)),
                    esc(w.get("description", "")),
                ]
            )
        parts.append(
            table(
                [
                    T("Area", "বিষয়", "क्षेत्र"),
                    T("When", "কখন", "कब"),
                    T("What to expect", "কী আশা করবেন", "क्या अपेक्षित"),
                ],
                wrows,
            )
        )

    # 7. Remedies and lucky factors
    n = 7 if windows else 6
    parts.append(
        f"<h2>{esc(T(f'{n}. Remedies and lucky factors', f'{num(n, lang)}. প্রতিকার ও শুভ উপাদান', f'{n}. उपाय और शुभ तत्व'))}</h2>"
    )
    lord = ch["year_lord"]
    py = _personal_year(person, year)
    parts.append(
        table(
            [
                T("Lucky factor", "শুভ উপাদান", "शुभ तत्व"),
                T("For you this year", "এ বছর আপনার জন্য", "इस वर्ष आपके लिए"),
            ],
            [
                [esc(T("Day", "বার", "वार")), esc(_pick(lang, WEEKDAY[lord]))],
                [esc(T("Colour", "রং", "रंग")), esc(_pick(lang, COLOUR[lord]))],
                [esc(T("Number", "সংখ্যা", "अंक")), esc(num(f"{PLANET_NUMBER[lord]}, {py}", lang))],
            ],
        )
    )
    parts.append(
        "<p class='small'>"
        + esc(
            T(
                f"Day and colour follow your Year Lord ({tr(lord, 'en')}). The numbers are the Year Lord's number and your numerology personal year ({py}).",
                f"বার ও রং আপনার বর্ষেশ ({tr(lord, 'bn')}) অনুযায়ী। সংখ্যা দুটি বর্ষেশের সংখ্যা ও আপনার সংখ্যাতত্ত্বের ব্যক্তিগত বর্ষ ({num(py, 'bn')})।",
                f"वार और रंग आपके वर्षेश ({tr(lord, 'hi')}) के अनुसार हैं। अंक वर्षेश का अंक और आपका अंकशास्त्रीय व्यक्तिगत वर्ष ({py}) हैं।",
            )
        )
        + "</p>"
    )
    remedy_planets = [lord]
    if active_saturn and "Saturn" not in remedy_planets:
        remedy_planets.append("Saturn")
    weakest = min(
        (p for p in tajika.SEVEN if p in current["bala"]),
        key=lambda p: current["bala"][p],
        default=None,
    )
    if weakest and weakest not in remedy_planets:
        remedy_planets.append(weakest)
    for planet in remedy_planets:
        house = natal["houses"].get(planet)
        if not house:
            continue
        combo = get_combination(planet, int(house), lang) or {}
        items = list(combo.get("remedies") or [])[:4]
        if not items:
            continue
        why = (
            T("your Year Lord", "আপনার বর্ষেশ", "आपका वर्षेश")
            if planet == lord
            else (
                T("Saturn period running", "শনির প্রভাব চলছে", "शनि का प्रभाव चल रहा है")
                if planet == "Saturn" and active_saturn
                else T(
                    "weakest in the year chart", "বর্ষকুণ্ডলীতে সবচেয়ে দুর্বল", "वर्ष कुंडली में सबसे कमज़ोर"
                )
            )
        )
        parts.append(
            f"<h3>{esc(combo.get('title') or tr(planet, lang))} <span class='small'>({esc(why)})</span></h3>"
            + bullets(items)
        )
    parts.append(
        f"<p class='small'>{esc(T('Remedies from the Lal Kitab collection, chosen for the planet and its house in your birth chart.', 'প্রতিকার লাল কিতাব সংগ্রহ থেকে, জন্মকুণ্ডলীতে গ্রহ ও তার ভাব অনুযায়ী বাছাই করা।', 'उपाय लाल किताब संग्रह से, जन्म कुंडली में ग्रह और उसके भाव के अनुसार चुने गए।'))}</p>"
    )

    # Method
    parts.append(
        f"<h2>{esc(T('How this report was made', 'এই রিপোর্ট কীভাবে তৈরি', 'यह रिपोर्ट कैसे बनी'))}</h2>"
    )
    parts.append(
        "<p class='small'>"
        + esc(
            T(
                "Year charts: the exact sidereal solar return (Lahiri), Placidus Lagna, Year Lord from the five Tajika office-bearers "
                "by Pancha Vargiya bala and aspect to the year Lagna, Muntha advancing one sign a year from the birth Lagna. "
                "Mudda dasha: first lord from the birth nakshatra plus completed years, the first period cut to the natal balance, "
                "the 360 units spread over the real solar year. A month is rated from its Mudda lord's house and strength in the year "
                "chart and from the transits of all nine planets from your Moon sign at mid-month (Phaladeepika gochara). "
                "Sahams by Tajika Neelakanthi. Birth time accuracy matters: the Lagna, Muntha and Sahams depend on it.",
                "বর্ষকুণ্ডলী: সঠিক নিরয়ন সূর্য-প্রত্যাবর্তন (লাহিড়ী), প্লাসিডাস লগ্ন; পাঁচ তাজিক পদাধিকারীর পঞ্চবর্গীয় বল ও বর্ষলগ্নে দৃষ্টি দেখে বর্ষেশ; "
                "মুন্থা জন্মলগ্ন থেকে প্রতি বছর এক রাশি এগোয়। মুদ্দা দশা: জন্মনক্ষত্র ও পূর্ণ বয়স থেকে প্রথম দশাপতি, প্রথম দশা জন্মকালীন ভোগ্য অংশে কাটা, "
                "৩৬০ অংশ প্রকৃত সৌরবর্ষে ভাগ করা। প্রতিটি মাসের ফল মুদ্দাপতির বর্ষকুণ্ডলীর ভাব ও বল এবং মাঝ-মাসে নয় গ্রহের চন্দ্ররাশি থেকে গোচর "
                "(ফলদীপিকা) মিলিয়ে। সহম তাজিক নীলকণ্ঠী অনুযায়ী। জন্মসময় সঠিক হওয়া জরুরি: লগ্ন, মুন্থা ও সহম এর ওপর নির্ভর করে।",
                "वर्ष कुंडली: सटीक निरयन सूर्य वापसी (लाहिड़ी), प्लासिडस लग्न; पाँच ताजिक पदाधिकारियों के पंचवर्गीय बल और वर्ष लग्न पर दृष्टि से वर्षेश; "
                "मुंथा जन्म लग्न से हर वर्ष एक राशि आगे। मुद्दा दशा: जन्म नक्षत्र और पूर्ण आयु से पहला दशा स्वामी, पहली दशा जन्मकालीन भोग्य अंश तक, "
                "360 अंश वास्तविक सौर वर्ष में बाँटे गए। हर महीने का फल मुद्दा स्वामी के वर्ष कुंडली के भाव व बल और मध्य-माह में नौ ग्रहों के चंद्र राशि से गोचर "
                "(फलदीपिका) से। सहम ताजिक नीलकंठी के अनुसार। जन्म समय की शुद्धता ज़रूरी है: लग्न, मुंथा और सहम इसी पर निर्भर हैं।",
            )
        )
        + "</p>"
    )
    return "".join(parts)


class _NatalPlanet:
    """The attribute shape the BNN timeline reads (name, sign_num)."""

    def __init__(self, name: str, sign_num: int) -> None:
        self.name = name
        self.sign_num = sign_num


def _months(
    person: ReportPerson, year: int, natal: dict[str, Any], varshas: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    zone = _zone(person)
    ingresses = gochar.ingresses(
        datetime(year, 1, 1, tzinfo=zone).astimezone(UTC),
        datetime(year + 1, 1, 1, tzinfo=zone).astimezone(UTC),
        natal_asc_sign=natal["asc_sign"],
        natal_moon_sign=natal["moon_sign"],
        planets=["Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"],
    )
    out = []
    for month in range(1, 13):
        first = datetime(year, month, 1, tzinfo=zone)
        last_day = monthrange(year, month)[1]
        nxt = first + timedelta(days=last_day)
        mid = datetime(year, month, 15, 12, tzinfo=zone).astimezone(UTC)
        v = _varsha_for(varshas, mid)
        lords: list[str] = []
        house = 0
        lord_part = 0.0
        if v is not None:
            main = lord_at(v["periods"], mid)
            if main:
                lords.append(main)
                house = v["houses"].get(main, 0)
                lord_part = _lord_score(v, main) / 3.0
        for vv in varshas:
            for p in vv["periods"]:
                if (
                    p["start"] < nxt.astimezone(UTC)
                    and p["end"] > first.astimezone(UTC)
                    and p["lord"] not in lords
                ):
                    lords.append(p["lord"])
        score = 0.5 * max(-1.0, min(1.0, lord_part)) + 0.5 * _transit_score(natal, mid)
        month_ing = [
            i
            for i in ingresses
            if first.astimezone(UTC) <= datetime.fromisoformat(i["at"]) < nxt.astimezone(UTC)
        ]
        out.append(
            {
                "month": month,
                "band": _band(score),
                "score": round(score, 4),
                "lords": lords,
                "house": house,
                "ingresses": month_ing,
            }
        )
    return out


def _serialize_varsha(v: dict[str, Any]) -> dict[str, Any]:
    return {
        **v,
        "start": v["start"].isoformat(),
        "end": v["end"].isoformat() if hasattr(v.get("end"), "isoformat") else v.get("end"),
        "periods": [
            {**p, "start": p["start"].isoformat(), "end": p["end"].isoformat()}
            for p in v["periods"]
        ],
    }


def _deserialize_varsha(v: dict[str, Any]) -> dict[str, Any]:
    return {
        **v,
        "start": datetime.fromisoformat(v["start"]),
        "end": datetime.fromisoformat(v["end"]) if isinstance(v.get("end"), str) else v.get("end"),
        "periods": [
            {
                **p,
                "start": datetime.fromisoformat(p["start"]),
                "end": datetime.fromisoformat(p["end"]),
            }
            for p in v["periods"]
        ],
    }


def build_varshphal_data(person: ReportPerson, year: int, lang: str) -> dict[str, Any]:
    """Compute pure JSON Varshphal report snapshot for MongoDB storage."""
    natal = _natal(person)
    varshas = [v for v in (_varsha(natal, person, year - 1), _varsha(natal, person, year)) if v]
    if not varshas:
        raise ValueError("no Tajika year falls in the requested calendar year")
    months = _months(person, year, natal, varshas)
    zone = _zone(person)
    year_start = datetime(year, 1, 1, tzinfo=zone)
    year_end = datetime(year + 1, 1, 1, tzinfo=zone)
    tz_name = person.timezone_name or "Asia/Kolkata"
    sat = gochar.saturn_periods(
        natal["moon_sign"],
        datetime(year - 8, 1, 1, tzinfo=UTC),
        datetime(year + 9, 1, 1, tzinfo=UTC),
    )
    slow = gochar.ingresses(
        year_start.astimezone(UTC),
        year_end.astimezone(UTC),
        natal_asc_sign=natal["asc_sign"],
        natal_moon_sign=natal["moon_sign"],
        planets=["Jupiter", "Saturn", "Rahu", "Ketu"],
    )
    start_pos = gochar.positions_at(year_start.astimezone(UTC))
    try:
        d1 = [_NatalPlanet("Asc", natal["asc_sign"])] + [
            _NatalPlanet(p, int(v["sign_num"])) for p, v in natal["positions"].items()
        ]
        timeline = gochar.bnn_5year_event_timeline(
            year_start.astimezone(UTC),
            natal_asc_sign=natal["asc_sign"],
            d1_planets=d1,
            gender=person.gender or "male",
            language=lang,
            years=1,
            display_tz=tz_name,
        )
        windows = [
            w
            for w in timeline.get("event_windows") or []
            if str(w.get("start_date", "")) < f"{year + 1}-01-01"
            and str(w.get("end_date", "")) >= f"{year}-01-01"
        ]
    except Exception:
        windows = []

    natal_json = {
        **natal,
        "utc": natal["utc"].isoformat() if hasattr(natal.get("utc"), "isoformat") else natal.get("utc"),
    }

    return {
        "schema_version": 1,
        "template": "varshphal",
        "year": year,
        "language": lang,
        "natal": natal_json,
        "varshas": [_serialize_varsha(v) for v in varshas],
        "months": months,
        "saturn_periods": sat,
        "slow_ingresses": slow,
        "start_positions": start_pos,
        "bnn_windows": windows,
    }


def render_varshphal_pdf_from_data(
    person: ReportPerson, year: int, lang: str, data: dict[str, Any]
) -> bytes:
    """Render Varshphal PDF on-demand from saved JSON snapshot."""
    natal_raw = data["natal"]
    natal = {
        **natal_raw,
        "utc": (
            datetime.fromisoformat(natal_raw["utc"])
            if isinstance(natal_raw.get("utc"), str)
            else natal_raw.get("utc")
        ),
    }
    varshas = [_deserialize_varsha(v) for v in data["varshas"]]
    months = data["months"]
    pdf = ReportPdf(lang)
    current = varshas[-1]
    _cover(pdf, person, year, current, months)
    _charts_page(pdf, natal, varshas, person)
    pdf.story(
        _story_html(
            person,
            year,
            natal,
            varshas,
            months,
            pdf.lang,
            sat_data=data.get("saturn_periods"),
            slow_data=data.get("slow_ingresses"),
            start_pos_data=data.get("start_positions"),
            windows_data=data.get("bnn_windows"),
        )
    )
    footer = _t(
        lang,
        f"DivinLink Varshphal {year} | {person.name} | made by the DivinLink Vedic engine",
        f"DivinLink বর্ষফল {num(year, 'bn')} | {person.name} | DivinLink বৈদিক ইঞ্জিনে তৈরি",
        f"DivinLink वर्षफल {year} | {person.name} | DivinLink वैदिक इंजन द्वारा निर्मित",
    )
    return pdf.finish(footer)


def generate_varshphal_pdf(person: ReportPerson, year: int, lang: str) -> bytes:
    """The Varshphal report for calendar `year`, as PDF bytes."""
    data = build_varshphal_data(person, year, lang)
    return render_varshphal_pdf_from_data(person, year, lang, data)
