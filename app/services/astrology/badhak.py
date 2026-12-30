"""The Badhak planet (Badhakesh): the lord of the house of obstruction, read from one chart.

Every chart has one, so having it is never a "dosha" by itself. What differs from person to
person, and what is told here, is where it sits, who is with it, who looks at it, how strong
it is, which other houses it rules and whether its dasha is running now. The house of
obstruction is the 11th for a movable Lagna, the 9th for a fixed one and the 7th for a dual
one. The gemstone of the Badhak planet is never advised.

Texts are (en, bn, hi); houses are whole-sign, counted from the Ascendant.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from app.services.astrology.kundli_house_readings import (
    _FULL_LOOKS,
    PLANET_NAMES,
    PLANETS,
    ChartFacts,
    Tri,
    _condition,
    _fmt,
    _join,
    _list,
    _ord,
)

SIGN_LORDS = ("Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter")

SIGN_NAMES: tuple[Tri, ...] = (
    ("Aries", "মেষ", "मेष"),
    ("Taurus", "বৃষ", "वृषभ"),
    ("Gemini", "মিথুন", "मिथुन"),
    ("Cancer", "কর্কট", "कर्क"),
    ("Leo", "সিংহ", "सिंह"),
    ("Virgo", "কন্যা", "कन्या"),
    ("Libra", "তুলা", "तुला"),
    ("Scorpio", "বৃশ্চিক", "वृश्चिक"),
    ("Sagittarius", "ধনু", "धनु"),
    ("Capricorn", "মকর", "मकर"),
    ("Aquarius", "কুম্ভ", "कुंभ"),
    ("Pisces", "মীন", "मीन"),
)

# Movable, fixed, dual: Aries, Taurus, Gemini and so on in turn.
_BADHAK_HOUSE = (11, 9, 7)
_NATURE: tuple[Tri, ...] = (("a movable", "চর", "चर"), ("a fixed", "স্থির", "स्थिर"), ("a dual", "দ্বিস্বভাব", "द्विस्वभाव"))

_OF: dict[str, Tri] = {
    "Sun": ("the Sun's", "সূর্যের", "सूर्य"),
    "Moon": ("the Moon's", "চন্দ্রের", "चन्द्र"),
    "Mars": ("Mars's", "মঙ্গলের", "मंगल"),
    "Mercury": ("Mercury's", "বুধের", "बुध"),
    "Jupiter": ("Jupiter's", "বৃহস্পতির", "गुरु"),
    "Venus": ("Venus's", "শুক্রের", "शुक्र"),
    "Saturn": ("Saturn's", "শনির", "शनि"),
    "Rahu": ("Rahu's", "রাহুর", "राहु"),
    "Ketu": ("Ketu's", "কেতুর", "केतु"),
}

_HELPERS = ("Jupiter", "Venus")
_PRESSURE = ("Saturn", "Mars", "Sun", "Rahu", "Ketu")

# What each house stands for when its lord is tied to the Badhak planet.
_THEME: tuple[Tri, ...] = (
    ("your own decisions and confidence", "নিজের সিদ্ধান্ত ও আত্মবিশ্বাস", "अपने निर्णय और आत्मविश्वास"),
    ("money, family and financial decisions", "টাকাপয়সা, পরিবার ও আর্থিক সিদ্ধান্ত", "धन, परिवार और आर्थिक निर्णय"),
    ("brothers and sisters, courage and effort", "ভাইবোন, সাহস ও চেষ্টা", "भाई-बहन, साहस और प्रयास"),
    ("house, mother and peace at home", "বাড়ি, মা ও ঘরের শান্তি", "मकान, माता और घरेलू शांति"),
    ("children, education and love", "সন্তান, পড়াশোনা ও প্রেম", "संतान, शिक्षा और प्रेम"),
    ("loans, health, rivals and legal matters", "ঋণ, স্বাস্থ্য, প্রতিপক্ষ ও আইনি বিষয়", "ऋण, स्वास्थ्य, विरोधी और कानूनी मामले"),
    ("marriage and business partnership", "বিয়ে ও ব্যবসার অংশীদারি", "विवाह और व्यापारिक साझेदारी"),
    ("sudden change and hidden matters", "হঠাৎ পরিবর্তন ও গোপন বিষয়", "अचानक परिवर्तन और गुप्त मामले"),
    ("luck, father and teachers", "ভাগ্য, বাবা ও গুরুজন", "भाग्य, पिता और गुरु"),
    ("job and business", "চাকরি ও ব্যবসা", "नौकरी और व्यवसाय"),
    ("income, gains and wishes", "আয়, লাভ ও ইচ্ছাপূরণ", "आय, लाभ और इच्छाएँ"),
    ("expenses, foreign matters and living apart", "খরচ, বিদেশ ও দূরে থাকা", "खर्च, विदेश और अलगाव"),
)

# The Badhak planet in each house: what can be slow or unusual, and what to do about it.
_PLACED: tuple[Tri, ...] = (
    (
        "You may struggle with your own decisions and second-guess yourself. Take big decisions slowly and stand by them",
        "নিজের সিদ্ধান্ত নিয়ে টানাপোড়েন হতে পারে, নিজেকেই বারবার সন্দেহ হতে পারে। বড় সিদ্ধান্ত ধীরে নিন, তারপর তাতে স্থির থাকুন",
        "अपने ही निर्णयों को लेकर संघर्ष और दुविधा रह सकती है। बड़े निर्णय धीरे लें और फिर उन पर टिके रहें",
    ),
    (
        "Savings can build slowly and family talks about money need care. Put every loan and promise in writing",
        "সঞ্চয় ধীরে বাড়তে পারে, আর টাকা নিয়ে পরিবারে কথা সাবধানে বলতে হয়। ধার ও কথা দেওয়া লিখে রাখুন",
        "बचत धीरे बन सकती है और पैसों पर परिवार में बात सँभलकर करनी होती है। हर उधार और वादा लिखकर रखें",
    ),
    (
        "Efforts may need a second try, and talks with brothers, sisters or neighbours need patience. Keep trying before you judge the result",
        "চেষ্টা দ্বিতীয়বার করতে হতে পারে, আর ভাইবোন বা প্রতিবেশীর সঙ্গে ধৈর্য চাই। ফল বিচার করার আগে চেষ্টা চালিয়ে যান",
        "प्रयास दोबारा करना पड़ सकता है और भाई-बहन या पड़ोसियों से धैर्य चाहिए। परिणाम आँकने से पहले प्रयास जारी रखें",
    ),
    (
        "A house, land or vehicle can take longer to settle, and peace at home needs your time. Check property papers twice",
        "বাড়ি, জমি বা গাড়ির কাজ মিটতে দেরি হতে পারে, আর ঘরের শান্তির জন্য সময় দিতে হয়। সম্পত্তির কাগজ দুবার দেখে নিন",
        "मकान, ज़मीन या वाहन का काम देर से बन सकता है और घर की शांति को समय देना होता है। संपत्ति के कागज़ दो बार जाँचें",
    ),
    (
        "Studies, love or matters of children can bring challenges and ask for patience. Go step by step and avoid risky bets",
        "পড়াশোনা, প্রেম বা সন্তানের বিষয়ে চ্যালেঞ্জ আসতে পারে, ধৈর্য চাই। ধাপে ধাপে এগোন, ঝুঁকির বাজি এড়ান",
        "शिक्षा, प्रेम या संतान से जुड़े विषयों में चुनौतियाँ आ सकती हैं, धैर्य चाहिए। क़दम-क़दम बढ़ें और जोखिम भरे दाँव से बचें",
    ),
    (
        "Loans, rivals or paperwork can hold you up, though you can also outlast them. Clear debts early and keep regular health habits",
        "ঋণ, প্রতিপক্ষ বা কাগজপত্রে আটকাতে পারেন, তবে টিকে থাকার জোরও আপনার আছে। ঋণ আগে মেটান, স্বাস্থ্যের নিয়ম মেনে চলুন",
        "ऋण, विरोधी या कागज़ी काम रोक सकते हैं, पर आप उनसे आगे भी निकल सकते हैं। ऋण पहले चुकाएँ और सेहत के नियम बनाए रखें",
    ),
    (
        "Marriage or a business partnership can face obstacles or take time to settle. Talk openly and agree on terms first",
        "বিয়ে বা ব্যবসার অংশীদারিতে বাধা বা দেরি হতে পারে। খোলাখুলি কথা বলুন, আগে শর্ত ঠিক করে নিন",
        "विवाह या व्यापारिक साझेदारी में बाधा या देरी हो सकती है। खुलकर बात करें और शर्तें पहले तय करें",
    ),
    (
        "Plans can change suddenly and unexpected blocks can appear. Keep some savings aside and avoid shortcuts",
        "পরিকল্পনা হঠাৎ বদলাতে পারে, অপ্রত্যাশিত বাধা আসতে পারে। কিছু সঞ্চয় আলাদা রাখুন, শর্টকাট এড়ান",
        "योजनाएँ अचानक बदल सकती हैं और अप्रत्याशित रुकावटें आ सकती हैं। कुछ बचत अलग रखें और शॉर्टकट से बचें",
    ),
    (
        "Luck can arrive late, and you may differ with your father or teachers. Keep the goodwill of your elders and do not leave work half done",
        "ভাগ্যের সাহায্য দেরিতে আসতে পারে, বাবা বা গুরুজনের সঙ্গে মতের অমিল হতে পারে। বড়দের সঙ্গে সম্পর্ক ভালো রাখুন, কাজ মাঝপথে ছাড়বেন না",
        "भाग्य का साथ देर से मिल सकता है और पिता या गुरु से मतभेद हो सकता है। बड़ों से संबंध अच्छे रखें और काम बीच में न छोड़ें",
    ),
    (
        "Your career can go up and down before it settles. Do not leave a job before the next one is certain",
        "কর্মজীবনে স্থির হওয়ার আগে ওঠানামা হতে পারে। পরের কাজ পাকা না হলে চাকরি ছাড়বেন না",
        "करियर स्थिर होने से पहले उतार-चढ़ाव आ सकते हैं। अगला काम पक्का हुए बिना नौकरी न छोड़ें",
    ),
    (
        "Payments and gains can come late, and friends may promise more than they do. Plan with the money you already have",
        "পাওনা ও লাভ দেরিতে আসতে পারে, বন্ধুরা যত বলে তত নাও করতে পারে। হাতে যা আছে তা ধরে পরিকল্পনা করুন",
        "भुगतान और लाभ देर से आ सकते हैं और मित्र जितना कहते हैं उतना शायद न करें। जो पैसा हाथ में है उसी से योजना बनाएँ",
    ),
    (
        "Expenses, foreign plans or feeling alone can be a challenge. Set a monthly limit and stay in touch with your own people",
        "খরচ, বিদেশের পরিকল্পনা বা একা লাগা চ্যালেঞ্জ হতে পারে। মাসের খরচ বেঁধে নিন, আপনজনের সঙ্গে যোগাযোগ রাখুন",
        "खर्च, विदेश की योजना या अकेलापन चुनौती बन सकता है। महीने का खर्च तय करें और अपनों से जुड़े रहें",
    ),
)

# What each planet itself stands for in life.
_KARAKA: dict[str, Tri] = {
    "Sun": ("father, position and official work", "বাবা, পদমর্যাদা ও সরকারি কাজ", "पिता, पद और सरकारी काम"),
    "Moon": ("mother, mind and sleep", "মা, মন ও ঘুম", "माता, मन और नींद"),
    "Mars": ("brothers, land and temper", "ভাই, জমি ও রাগ", "भाई, भूमि और क्रोध"),
    "Mercury": ("speech, study, trade and papers", "কথাবার্তা, পড়াশোনা, ব্যবসা ও কাগজপত্র", "वाणी, पढ़ाई, व्यापार और कागज़ात"),
    "Jupiter": ("children, teachers and good advice", "সন্তান, গুরু ও সৎ পরামর্শ", "संतान, गुरु और अच्छी सलाह"),
    "Venus": ("love, marriage and comforts", "প্রেম, দাম্পত্য ও আরাম-আয়েশ", "प्रेम, दांपत्य और सुख-सुविधा"),
    "Saturn": ("steady work, duty and patience", "নিয়মিত কাজ, দায়িত্ব ও ধৈর্য", "नियमित काम, ज़िम्मेदारी और धैर्य"),
    "Rahu": ("sudden wishes and unfamiliar people", "হঠাৎ জাগা ইচ্ছা ও অচেনা মানুষ", "अचानक जागी इच्छाएँ और अनजान लोग"),
    "Ketu": ("detachment and inner search", "উদাসীনতা ও আত্ম-অনুসন্ধান", "विरक्ति और आत्म-खोज"),
}

_LOOK: dict[str, Tri] = {
    "Jupiter": ("Jupiter looks at it, which brings good advice and softens the obstacles", "বৃহস্পতি একে দেখছে, তাই সৎ পরামর্শ মেলে ও বাধা কমে", "गुरु इसे देख रहे हैं, इससे अच्छी सलाह मिलती है और बाधा घटती है"),
    "Venus": ("Venus looks at it, so help comes through kindness and good relations", "শুক্র একে দেখছে, তাই ভালো ব্যবহার ও সুসম্পর্কে সাহায্য আসে", "शुक्र इसे देख रहे हैं, इसलिए अच्छे व्यवहार और संबंधों से मदद मिलती है"),
    "Mercury": ("Mercury looks at it, so talking things through helps", "বুধ একে দেখছে, তাই কথা বলে সমস্যা মেটানো যায়", "बुध इसे देख रहे हैं, इसलिए बातचीत से हल निकलता है"),
    "Moon": ("the Moon looks at it, so your mood affects how big an obstacle feels", "চন্দ্র একে দেখছে, তাই মনের অবস্থায় বাধা বড় বা ছোট লাগে", "चन्द्र इसे देख रहे हैं, इसलिए मन की दशा से बाधा बड़ी या छोटी लगती है"),
    "Saturn": ("Saturn looks at it, which adds delay and duty", "শনি একে দেখছে, তাই দেরি ও দায়িত্ব বাড়ে", "शनि इसे देख रहे हैं, इससे देरी और ज़िम्मेदारी बढ़ती है"),
    "Mars": ("Mars looks at it, which adds haste and argument", "মঙ্গল একে দেখছে, তাই তাড়াহুড়ো ও তর্ক বাড়ে", "मंगल इसे देख रहे हैं, इससे जल्दबाज़ी और बहस बढ़ती है"),
    "Sun": ("the Sun looks at it, which adds ego clashes with seniors", "সূর্য একে দেখছে, তাই বড়দের সঙ্গে মানের লড়াই হতে পারে", "सूर्य इसे देख रहे हैं, इससे वरिष्ठों से अहं का टकराव हो सकता है"),
}

# (mantra, day, gift) for each planet that can be the Badhak planet.
_CARE: dict[str, tuple[Tri, Tri, Tri]] = {
    "Sun": (
        ("Om Hram Hreem Hroum Sah Suryaya Namah", "ওঁ হ্রাং হ্রীং হ্রৌং সঃ সূর্যায় নমঃ", "ॐ ह्रां ह्रीं ह्रौं सः सूर्याय नमः"),
        ("Sunday", "রবিবার", "रविवार"),
        ("wheat or jaggery", "গম বা গুড়", "गेहूँ या गुड़"),
    ),
    "Moon": (
        ("Om Shram Shreem Shroum Sah Chandraya Namah", "ওঁ শ্রাং শ্রীং শ্রৌং সঃ চন্দ্রায় নমঃ", "ॐ श्रां श्रीं श्रौं सः चन्द्राय नमः"),
        ("Monday", "সোমবার", "सोमवार"),
        ("rice or milk", "চাল বা দুধ", "चावल या दूध"),
    ),
    "Mars": (
        ("Om Kram Kreem Kroum Sah Bhaumaya Namah", "ওঁ ক্রাং ক্রীং ক্রৌং সঃ ভৌমায় নমঃ", "ॐ क्रां क्रीं क्रौं सः भौमाय नमः"),
        ("Tuesday", "মঙ্গলবার", "मंगलवार"),
        ("red lentils", "মসুর ডাল", "मसूर दाल"),
    ),
    "Mercury": (
        ("Om Bram Breem Broum Sah Budhaya Namah", "ওঁ ব্রাং ব্রীং ব্রৌং সঃ বুধায় নমঃ", "ॐ ब्रां ब्रीं ब्रौं सः बुधाय नमः"),
        ("Wednesday", "বুধবার", "बुधवार"),
        ("whole green gram", "সবুজ মুগ", "साबुत हरी मूँग"),
    ),
    "Jupiter": (
        ("Om Gram Greem Groum Sah Gurave Namah", "ওঁ গ্রাং গ্রীং গ্রৌং সঃ গুরবে নমঃ", "ॐ ग्रां ग्रीं ग्रौं सः गुरवे नमः"),
        ("Thursday", "বৃহস্পতিবার", "गुरुवार"),
        ("chana dal or yellow fruit", "ছোলার ডাল বা হলুদ ফল", "चने की दाल या पीले फल"),
    ),
    "Venus": (
        ("Om Dram Dreem Droum Sah Shukraya Namah", "ওঁ দ্রাং দ্রীং দ্রৌং সঃ শুক্রায় নমঃ", "ॐ द्रां द्रीं द्रौं सः शुक्राय नमः"),
        ("Friday", "শুক্রবার", "शुक्रवार"),
        ("curd or white sweets", "দই বা সাদা মিষ্টি", "दही या सफेद मिठाई"),
    ),
    "Saturn": (
        ("Om Pram Preem Proum Sah Shanaischaraya Namah", "ওঁ প্রাং প্রীং প্রৌং সঃ শনৈশ্চরায় নমঃ", "ॐ प्रां प्रीं प्रौं सः शनैश्चराय नमः"),
        ("Saturday", "শনিবার", "शनिवार"),
        ("black sesame or mustard oil", "কালো তিল বা সর্ষের তেল", "काले तिल या सरसों का तेल"),
    ),
}

BADHAK_GEMS: dict[str, Tri] = {
    "Sun": ("Ruby", "মাণিক্য (চুনি)", "माणिक्य (रूबी)"),
    "Moon": ("Pearl", "মুক্তা", "मोती"),
    "Mars": ("Red Coral", "রক্ত প্রবাল", "मूंगा"),
    "Mercury": ("Emerald", "পান্না", "पन्ना"),
    "Jupiter": ("Yellow Sapphire", "পোখরাজ", "पुखराज"),
    "Venus": ("Diamond", "হীরা", "हीरा"),
    "Saturn": ("Blue Sapphire", "নীলা", "नीलम"),
}

SEVERITY: dict[str, Tri] = {
    "High": ("High", "উচ্চ", "उच्च"),
    "Moderate": ("Moderate", "মধ্যম", "मध्यम"),
    "Mild": ("Mild", "মৃদু", "हल्का"),
}

_MONTHS: tuple[Tri, ...] = (
    ("Jan", "জানুয়ারি", "जनवरी"),
    ("Feb", "ফেব্রুয়ারি", "फ़रवरी"),
    ("Mar", "মার্চ", "मार्च"),
    ("Apr", "এপ্রিল", "अप्रैल"),
    ("May", "মে", "मई"),
    ("Jun", "জুন", "जून"),
    ("Jul", "জুলাই", "जुलाई"),
    ("Aug", "আগস্ট", "अगस्त"),
    ("Sep", "সেপ্টেম্বর", "सितंबर"),
    ("Oct", "অক্টোবর", "अक्टूबर"),
    ("Nov", "নভেম্বর", "नवंबर"),
    ("Dec", "ডিসেম্বর", "दिसंबर"),
)
_DIGITS_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def badhak_house(asc_sign_idx: int) -> int:
    """The house of obstruction for a Lagna: 11th, 9th or 7th."""
    return _BADHAK_HOUSE[asc_sign_idx % 3]


def badhak_lord(asc_sign_idx: int) -> str:
    """The Badhak planet of a Lagna. It is never the Lagna lord."""
    return SIGN_LORDS[(asc_sign_idx + badhak_house(asc_sign_idx) - 1) % 12]


def never_wear(planet: str) -> Tri:
    """The one rule about its gemstone, for every place that names a stone."""
    mantra, day, gift = _CARE[planet]
    return _fmt(
        (
            "Never wear {g}: {n} is your Badhak planet, and its stone would strengthen the obstacles. Chant its mantra and give {c} on {d} instead.",
            "{g} কখনো পরবেন না: {n} আপনার বাধক গ্রহ, এর রত্নে বাধা বাড়ে। বদলে এর মন্ত্র জপ করুন ও {d} {c} দান করুন।",
            "{g} कभी न पहनें: {n} आपके बाधक ग्रह हैं, इनका रत्न बाधा बढ़ाता है। इसके बदले इनका मंत्र जपें और {d} को {c} दान करें।",
        ),
        g=BADHAK_GEMS[planet], n=PLANET_NAMES[planet], c=gift, d=day,
    )


def names_badhak_stone(asc_sign_idx: int, stone_en: str) -> bool:
    """Whether a suggested stone (its English name) is the one this Lagna must not wear."""
    return BADHAK_GEMS[badhak_lord(asc_sign_idx)][0].lower() in stone_en.lower()


def stone_caution(asc_sign_idx: int, stone_en: str, *, time_known: bool = True) -> dict[str, str] | None:
    """The warning to show beside a stone chosen from the Moon sign or star.

    Such a stone is picked without looking at the Lagna, so it can be the one the
    Badhak planet forbids. Without a birth time there is no Lagna to check.
    """
    if not time_known or not names_badhak_stone(asc_sign_idx, stone_en):
        return None
    return dict(zip(("en", "bn", "hi"), never_wear(badhak_lord(asc_sign_idx)), strict=True))


@dataclass
class DashaNow:
    """The running dasha pair and when the Badhak planet's own periods come."""

    maha: str
    antar: str
    running: str = ""  # "both", "maha", "antar" or "" when the Badhak planet rules neither
    until: date | None = None
    next_start: date | None = None
    next_end: date | None = None


@dataclass
class BadhakReading:
    planet: str
    house: int
    placed: int
    severity: str
    is_running: bool
    summary: Tri
    status: Tri
    remedy: Tri
    details: list[tuple[str, Tri, Tri]] = field(default_factory=list)


def _day(text: str) -> date | None:
    try:
        return datetime.strptime(text, "%d-%m-%Y").date()
    except (TypeError, ValueError):
        return None


def _say(day: date) -> Tri:
    month = _MONTHS[day.month - 1]
    plain = f"{day.day} {{m}} {day.year}"
    return plain.format(m=month[0]), plain.format(m=month[1]).translate(_DIGITS_BN), plain.format(m=month[2])


def read_dasha(planet: str, cards: Iterable[Any], current: Any, today: date) -> DashaNow | None:
    """Find the running pair and the next period ruled by the Badhak planet."""
    if current is None:
        return None
    now = DashaNow(maha=current.mahadasha_lord, antar=current.antardasha_lord)
    in_maha, in_antar = now.maha == planet, now.antar == planet
    now.running = "both" if in_maha and in_antar else "maha" if in_maha else "antar" if in_antar else ""
    upcoming: list[tuple[date, date]] = []
    for card in cards:
        start, end = _day(card.start_date), _day(card.end_date)
        if not start or not end:
            continue
        if card.lord == planet:
            if in_maha and start <= today <= end:
                now.until = end
            elif start > today:
                upcoming.append((start, end))
            continue
        for sub in card.antardashas:
            sub_start, sub_end = _day(sub.start_date), _day(sub.end_date)
            if sub.lord == planet and sub_start and sub_end and sub_start > today:
                upcoming.append((sub_start, sub_end))
    if in_antar and not in_maha:
        now.until = _day(current.end_date)
    if upcoming:
        now.next_start, now.next_end = min(upcoming)
    return now


def _looks(planet: str, from_house: int, to_house: int) -> bool:
    return planet not in ("Rahu", "Ketu") and ((to_house - from_house) % 12) + 1 in _FULL_LOOKS.get(planet, (7,))


def _tied(f: ChartFacts, a: str, b: str) -> bool:
    """Together, looking fully at each other, or sitting in each other's sign."""
    ha, hb = f.houses[a], f.houses[b]
    if ha == hb or (_looks(a, ha, hb) and _looks(b, hb, ha)):
        return True
    return f.lord(ha) == b and f.lord(hb) == a


def _owned(f: ChartFacts, planet: str) -> list[int]:
    return [h for h in range(1, 13) if f.lord(h) == planet]


def _houses(numbers: list[int]) -> Tri:
    return _list([_ord(h) for h in numbers])


def _strength(f: ChartFacts, planet: str, placed: int, others: list[str], lookers: list[str], helpful: bool) -> tuple[str, list[Tri], list[Tri]]:
    """How strong the obstruction is in this chart, with what adds to it and what eases it."""
    n = PLANET_NAMES[planet]
    adds: list[Tri] = []
    eases: list[Tri] = []
    score = 2 if placed in (8, 12) else 1 if placed in (1, 5, 7, 10) else 0
    if score:
        adds.append(_fmt(("it sits in the {o} house", "এটি {o} ঘরে আছে", "यह {o} भाव में है"), o=_ord(placed)))
    heavy = [p for p in others if p in _PRESSURE]
    if heavy:
        score += 1
        adds.append(_fmt(("{p} is with it", "সঙ্গে আছে {p}", "साथ में {p} हैं") if len(heavy) == 1 else ("{p} are with it", "সঙ্গে আছে {p}", "साथ में {p} हैं"), p=_list([PLANET_NAMES[p] for p in heavy])))
    harsh = [p for p in lookers if p in _PRESSURE]
    if harsh:
        score += 1
        adds.append(_fmt(("{p} looks at it", "{p} একে দেখছে", "{p} इसे देख रहे हैं") if len(harsh) == 1 else ("{p} look at it", "{p} একে দেখছে", "{p} इसे देख रहे हैं"), p=_list([PLANET_NAMES[p] for p in harsh])))
    if f.is_weak(planet) or f.is_combust(planet):
        score += 1
        adds.append(_fmt(("{n} has little strength here", "{n} এখানে দুর্বল", "{n} यहाँ कमज़ोर हैं"), n=n))
    kind = [p for p in _HELPERS if p != planet and (p in others or p in lookers)]
    if kind:
        score -= 1
        eases.append(_fmt(("{p} supports it", "{p} সাহায্য করছে", "{p} सहारा दे रहे हैं") if len(kind) == 1 else ("{p} support it", "{p} সাহায্য করছে", "{p} सहारा दे रहे हैं"), p=_list([PLANET_NAMES[p] for p in kind])))
    if f.is_strong(planet):
        score -= 1
        eases.append(_fmt(("{n} is strong in its sign", "{n} নিজের রাশিতে বলবান", "{n} अपनी राशि में बलवान हैं") if f.dignity(planet) != "Exalted" else ("{n} is exalted", "{n} উচ্চস্থ", "{n} उच्च के हैं"), n=n))
    elif f.is_rescued(planet):
        eases.append(_fmt(("{n} starts weak but gets support", "{n} শুরুতে দুর্বল হলেও সহায়তা পায়", "{n} शुरू में कमज़ोर हैं पर सहारा पाते हैं"), n=n))
    if helpful:
        score -= 1
        eases.append(_fmt(("{n} is also one of the most helpful planets for your Lagna", "{n} আপনার লগ্নের অন্যতম শুভ গ্রহও বটে", "{n} आपके लग्न के सबसे शुभ ग्रहों में से भी हैं"), n=n))
    return ("High" if score >= 3 else "Moderate" if score == 2 else "Mild"), adds, eases


def _dasha_text(f: ChartFacts, planet: str, now: DashaNow) -> Tri:
    n = PLANET_NAMES[planet]
    lines: list[Tri] = []
    pair = {"m": PLANET_NAMES[now.maha], "a": PLANET_NAMES[now.antar]}
    if now.running:
        lines.append(_fmt(
            ("You are in {m} Mahadasha and {a} Antardasha, so the matters of {n} are active now", "এখন আপনার {m} মহাদশা ও {a} অন্তর্দশা চলছে, তাই {n} সংক্রান্ত বিষয় এখন সক্রিয়", "अभी आपकी {m} महादशा और {a} अंतर्दशा चल रही है, इसलिए {n} से जुड़े विषय अभी सक्रिय हैं"),
            n=n, **pair,
        ))
        if now.until:
            lines[-1] = _fmt(("{t} until {d}.", "{t}, {d} পর্যন্ত।", "{t}, {d} तक।"), t=lines[-1], d=_say(now.until))
        else:
            lines[-1] = _fmt(("{t}.", "{t}।", "{t}।"), t=lines[-1])
        # The Mahadasha lord's own place decides how the period goes, so never the Badhak planet alone.
        if now.maha != planet:
            at = f.houses[now.maha]
            lines.append(_fmt(
                ("The main period belongs to {m}, in your {o} house, so pay most attention to {t} in these years.", "মূল সময়টা {g}, যে আছে {o} ঘরে, তাই এই সময়ে {t} সবচেয়ে গুরুত্বপূর্ণ।", "मुख्य समय {m} का है, जो {o} भाव में हैं, इसलिए इस समय {t} सबसे महत्वपूर्ण हैं।"),
                m=PLANET_NAMES[now.maha], g=_OF[now.maha], o=_ord(at), t=_THEME[at - 1],
            ))
        other = now.antar if now.maha == planet else now.maha
        if other != planet:
            lines.append(_relation(f, planet, other))
    else:
        lines.append(_fmt(
            ("{m} Mahadasha and {a} Antardasha are running now, not the period of {n}, so its obstacles stay in the background.", "এখন {m} মহাদশা ও {a} অন্তর্দশা চলছে, {g} সময় নয়, তাই এর বাধা এখন আড়ালে থাকে।", "अभी {m} महादशा और {a} अंतर्दशा चल रही है, {n} का समय नहीं, इसलिए इनकी बाधा अभी पीछे रहती है।"),
            n=n, g=_OF[planet], **pair,
        ))
    if now.next_start and now.next_end:
        lines.append(_fmt(
            ("Its next period runs from {s} to {e}.", "এর পরের সময় {s} থেকে {e} পর্যন্ত।", "इनका अगला समय {s} से {e} तक है।"),
            s=_say(now.next_start), e=_say(now.next_end),
        ))
    return _join(lines)


def _relation(f: ChartFacts, planet: str, other: str) -> Tri:
    parts = {"n": PLANET_NAMES[planet], "x": PLANET_NAMES[other]}
    gap = ((f.houses[other] - f.houses[planet]) % 12) + 1
    if _tied(f, planet, other):
        return _fmt(("{n} and {x} are closely linked in your chart, so results come strongly.", "আপনার ছকে {n} ও {x} ঘনিষ্ঠভাবে যুক্ত, তাই ফল জোরালো হয়।", "आपकी कुंडली में {n} और {x} गहराई से जुड़े हैं, इसलिए फल तीव्र होता है।"), **parts)
    if gap in (6, 8):
        return _fmt(("{n} and {x} sit in an uneasy distance from each other, so take new steps slowly.", "{n} ও {x} একে অন্যের থেকে অসুবিধাজনক দূরত্বে আছে, তাই নতুন পদক্ষেপ ধীরে নিন।", "{n} और {x} एक-दूसरे से असहज दूरी पर हैं, इसलिए नए क़दम धीरे उठाएँ।"), **parts)
    if gap in (2, 12):
        return _fmt(("{n} and {x} are side by side, so watch your spending in this period.", "{n} ও {x} পাশাপাশি ঘরে আছে, তাই এই সময়ে খরচের দিকে নজর রাখুন।", "{n} और {x} पास-पास के भावों में हैं, इसलिए इस समय खर्च पर नज़र रखें।"), **parts)
    return _fmt(("{n} and {x} are well placed towards each other, so problems can be settled.", "{n} ও {x} একে অন্যের থেকে ভালো দূরত্বে আছে, তাই সমস্যা মেটানো সহজ হয়।", "{n} और {x} एक-दूसरे से अच्छी दूरी पर हैं, इसलिए समस्याएँ सुलझ सकती हैं।"), **parts)


def _transit_text(f: ChartFacts, planet: str, house: int, transits: dict[str, int]) -> Tri:
    """Saturn and Jupiter today, and whether they touch the Badhak planet or its house."""
    lines: list[Tri] = []
    natal = f.houses[planet]
    for mover in ("Saturn", "Jupiter"):
        if mover not in transits:
            continue
        at = ((transits[mover] - f.asc) % 12) + 1
        on_planet = at == natal or _looks(mover, at, natal)
        on_house = at == house or _looks(mover, at, house)
        heavy = mover == "Saturn"
        if on_planet and on_house:
            touch: Tri = ("touches both your {n} and the {b} house", "আপনার জন্মকালীন {n} ও {b} ঘর, দুটোকেই ছুঁয়েছে", "आपके जन्म के {n} और {b} भाव, दोनों को छू रहे हैं")
        elif on_planet:
            touch = ("touches your birth {n}", "আপনার জন্মকালীন {n}কে ছুঁয়েছে", "आपके जन्म के {n} को छू रहे हैं")
        elif on_house:
            touch = ("touches the {b} house", "{b} ঘর ছুঁয়েছে", "{b} भाव को छू रहे हैं")
        else:
            lines.append(_fmt(
                ("Today {m} is in your {o} house and does not touch it.", "আজ {m} আছে আপনার {o} ঘরে, একে ছুঁচ্ছে না।", "आज {m} आपके {o} भाव में हैं और इसे नहीं छू रहे।"),
                m=PLANET_NAMES[mover], o=_ord(at),
            ))
            continue
        result: Tri = (
            ("so expect delay and check papers", "তাই দেরি ধরে রাখুন ও কাগজপত্র দেখে নিন", "इसलिए देरी मानकर चलें और कागज़ात जाँचें") if heavy
            else ("so help and good advice are available", "তাই সাহায্য ও সৎ পরামর্শ পাওয়া যায়", "इसलिए मदद और अच्छी सलाह मिल सकती है")
        )
        lines.append(_fmt(
            ("Today {m} is in your {o} house and {t}, {r}.", "আজ {m} আছে আপনার {o} ঘরে এবং {t}, {r}।", "आज {m} आपके {o} भाव में हैं और {t}, {r}।"),
            m=PLANET_NAMES[mover], o=_ord(at), t=_fmt(touch, n=PLANET_NAMES[planet], b=_ord(house)), r=result,
        ))
    return _join(lines)


def read_badhak(
    f: ChartFacts,
    *,
    dasha: DashaNow | None = None,
    transit_signs: dict[str, int] | None = None,
) -> BadhakReading:
    """The whole Badhak reading for one chart."""
    house = badhak_house(f.asc)
    planet = f.lord(house)
    placed = f.houses[planet]
    n = PLANET_NAMES[planet]
    owned = _owned(f, planet)
    also = [h for h in owned if h != house]
    # Lord of a kendra and a trikona together: the best planet a Lagna can have.
    helpful = any(h in (4, 7, 10) for h in owned) and any(h in (5, 9) for h in owned)
    others = [p for p in f.occupants(placed) if p != planet]
    lookers = [p for p in f.looking_at(placed) if p != planet and p not in others]
    severity, adds, eases = _strength(f, planet, placed, others, lookers, helpful)
    details: list[tuple[str, Tri, Tri]] = []

    # 1. Which planet, and why this one.
    lines = [_fmt(
        (
            "Your {s} Lagna is {k} sign, so the {o} house is your house of obstacles. Its ruler, {n}, is your Badhak planet.",
            "আপনার {s} লগ্ন {k} রাশি, তাই {o} ঘর হলো বাধার ঘর। তার অধিপতি {n} আপনার বাধক গ্রহ।",
            "आपका {s} लग्न {k} राशि है, इसलिए बाधा आपके {o} भाव से देखी जाती है। उसके स्वामी {n} आपके बाधक ग्रह हैं।",
        ),
        s=SIGN_NAMES[f.asc], k=_NATURE[f.asc % 3], o=_ord(house), n=n,
    )]
    if also:
        lines.append(_fmt(
            ("It also rules the {o} house, so {t} are linked with it.", "এটি {o} ঘরেরও অধিপতি, তাই {t} এর সঙ্গে জড়িত।", "ये {o} भाव के भी स्वामी हैं, इसलिए {t} इनसे जुड़े हैं।"),
            o=_houses(also), t=_THEME[also[0] - 1],
        ))
    if helpful:
        lines.append(_fmt(
            ("{n} is also a very helpful planet for your Lagna, so it can give progress after the obstacle passes.", "আবার {n} আপনার লগ্নের খুব শুভ গ্রহও, তাই বাধা কাটলে উন্নতিও দেয়।", "साथ ही {n} आपके लग्न के बहुत शुभ ग्रह भी हैं, इसलिए बाधा हटने पर उन्नति भी देते हैं।"),
            n=n,
        ))
    details.append(("planet", ("Your Badhak planet", "আপনার বাধক গ্রহ", "आपका बाधक ग्रह"), _join(lines)))

    # 2. Where it sits.
    sign = SIGN_NAMES[(f.asc + placed - 1) % 12]
    lines = [_fmt(
        ("{n} is in your {o} house, in {s}. {p}.", "{n} আছে আপনার {o} ঘরে, {s} রাশিতে। {p}।", "{n} आपके {o} भाव में, {s} राशि में हैं। {p}।"),
        n=n, o=_ord(placed), s=sign, p=_effect(placed),
    )]
    state = _condition(f, planet)
    if state:
        lines.append(state)
    details.append(("place", ("Where it sits", "কোথায় আছে", "कहाँ बैठा है"), _join(lines)))

    # 3. Planets with it, and the house lords tied to it.
    tied = [p for p in PLANETS[:7] if p != planet and _tied(f, planet, p)]
    lines = []
    if others:
        lines.append(_fmt(
            ("{p} sits with it, so these can also feel the pressure: {k}." if len(others) == 1 else "{p} sit with it, so these can also feel the pressure: {k}.", "এর সঙ্গে আছে {p}, তাই এসব বিষয়েও চাপ পড়তে পারে: {k}।", "इनके साथ {p} हैं, इसलिए इन विषयों पर भी दबाव पड़ सकता है: {k}।"),
            p=_list([PLANET_NAMES[p] for p in others]), k=_semi([_KARAKA[p] for p in others]),
        ))
    elif tied:
        lines.append(("No other planet sits with it.", "এর সঙ্গে একই ঘরে আর কোনো গ্রহ নেই।", "इनके साथ इसी भाव में कोई और ग्रह नहीं है।"))
    else:
        lines.append(_fmt(
            ("No other planet sits with it, so its effect stays mostly with your {o} house.", "এর সঙ্গে আর কোনো গ্রহ নেই, তাই প্রভাব মূলত আপনার {o} ঘরেই থাকে।", "इनके साथ कोई और ग्रह नहीं, इसलिए असर मुख्यतः आपके {o} भाव तक रहता है।"),
            o=_ord(placed),
        ))
    for p in tied:
        rules = _owned(f, p)
        lines.append(_fmt(
            ("It is linked with {p}, ruler of your {o} house, so take extra care with: {t}." if len(rules) == 1 else "It is linked with {p}, ruler of your {o} houses, so take extra care with: {t}.", "এটি {o} ঘরের অধিপতি {g} সঙ্গে যুক্ত, তাই এসব বিষয়ে বাড়তি যত্ন নিন: {t}।", "ये {o} भाव के स्वामी {p} से जुड़े हैं, इसलिए इन विषयों में अधिक सावधानी रखें: {t}।"),
            p=PLANET_NAMES[p], g=_OF[p], o=_houses(rules), t=_semi([_THEME[h - 1] for h in rules]),
        ))
    details.append(("with", ("Planets linked with it", "এর সঙ্গে যুক্ত গ্রহ", "इससे जुड़े ग्रह"), _join(lines)))

    # 4. Who looks at it.
    if lookers:
        text = _join([_fmt(("{t}.", "{t}।", "{t}।"), t=(_LOOK[p][0][0].upper() + _LOOK[p][0][1:], *_LOOK[p][1:])) for p in lookers])
    else:
        text = ("No planet looks at it directly, so nothing adds to or lessens its effect from outside.", "কোনো গ্রহের সরাসরি দৃষ্টি এর ওপর নেই, তাই বাইরে থেকে এর প্রভাব বাড়ছে বা কমছে না।", "किसी ग्रह की सीधी दृष्टि इस पर नहीं है, इसलिए बाहर से असर न बढ़ता है न घटता है।")
    details.append(("looks", ("Who looks at it", "কার দৃষ্টি আছে", "किसकी दृष्टि है"), text))

    # 5. How strong it is, with the reasons.
    lines = []
    if adds:
        lines.append(_fmt(("It weighs more because {r}.", "চাপ বাড়ে, কারণ {r}।", "दबाव बढ़ता है, क्योंकि {r}।"), r=_list(adds)))
    if eases:
        lines.append(_fmt(("It weighs less because {r}.", "চাপ কমে, কারণ {r}।", "दबाव घटता है, क्योंकि {r}।"), r=_list(eases)))
    if not lines:
        lines.append(("Nothing in your chart makes it heavy.", "আপনার ছকে এর চাপ বাড়ানোর মতো কিছু নেই।", "आपकी कुंडली में इसका दबाव बढ़ाने वाली कोई बात नहीं है।"))
    details.append(("strength", ("How strong the obstacle is", "বাধা কতটা জোরালো", "बाधा कितनी प्रबल है"), _join(lines)))

    # 6. Timing: its own dasha, never judged by the Mahadasha alone, and today's sky.
    running = bool(dasha and dasha.running)
    lines = [_dasha_text(f, planet, dasha)] if dasha else []
    if transit_signs:
        lines.append(_transit_text(f, planet, house, transit_signs))
    if running:
        lines.append(_fmt(
            ("In this period also take care with: {k}.", "এই সময়ে এসব বিষয়েও যত্ন নিন: {k}।", "इस समय इन विषयों का भी ध्यान रखें: {k}।"), k=_KARAKA[planet],
        ))
    if lines:
        details.append(("time", ("Its time in your life", "কখন এর সময়", "इसका समय कब है"), _join(lines)))

    # 7. The gemstone rule.
    details.append(("gem", ("Gemstone warning", "রত্ন নিয়ে সতর্কতা", "रत्न संबंधी चेतावनी"), never_wear(planet)))

    mantra, day, gift = _CARE[planet]
    remedy = _fmt(
        (
            "On {d}, chant \"{m}\" 108 times and give {c} to someone in need. For your {o} house: {p}.",
            "{d} \"{m}\" ১০৮ বার জপ করুন এবং অভাবী কাউকে {c} দান করুন। আপনার {o} ঘরের জন্য: {p}।",
            "{d} को \"{m}\" 108 बार जपें और किसी ज़रूरतमंद को {c} दान करें। आपके {o} भाव के लिए: {p}।",
        ),
        d=day, m=mantra, c=gift, o=_ord(placed), p=_advice(placed),
    )
    summary = _fmt(
        ("{n}, ruler of the {b} house, sits in your {o} house", "{b} ঘরের অধিপতি {n} আছে আপনার {o} ঘরে", "{b} भाव के स्वामी {n} आपके {o} भाव में हैं"),
        n=n, b=_ord(house), o=_ord(placed),
    )
    if running and dasha and dasha.until:
        status = _fmt(("Active until {d}", "{d} পর্যন্ত সক্রিয়", "{d} तक सक्रिय"), d=_say(dasha.until))
    elif running:
        status = ("Active now", "এখন সক্রিয়", "अभी सक्रिय")
    else:
        status = ("Not active now", "এখন সক্রিয় নয়", "अभी सक्रिय नहीं")
    return BadhakReading(
        planet=planet, house=house, placed=placed, severity=severity, is_running=running,
        summary=summary, status=status, remedy=remedy, details=details,
    )


def _semi(items: list[Tri]) -> Tri:
    """Items that already hold commas, so they are kept apart by semicolons."""
    return tuple("; ".join(t[i] for t in items) for i in range(3))  # type: ignore[return-value]


def _effect(house: int) -> Tri:
    """The first sentence of the house text: what can happen."""
    en, bn, hi = _PLACED[house - 1]
    return en.split(". ", 1)[0], bn.split("। ", 1)[0], hi.split("। ", 1)[0]


def _advice(house: int) -> Tri:
    """The second sentence of the house text: what to do."""
    en, bn, hi = _PLACED[house - 1]
    en, bn, hi = en.split(". ", 1)[1], bn.split("। ", 1)[1], hi.split("। ", 1)[1]
    return en[0].lower() + en[1:], bn, hi
