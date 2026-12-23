"""16-Zone, 32-Pada Vastu Shastra Calculation and Audit Engine.

Derived directly from Client's Resource Documents:
- Rahul Pandat PDFs / Vastu Rules / 8d3ab98adef23b71.pdf (Deepak Rajput Advanced Vastu, 55 pp)
- Rahul Pandat PDFs / Vastu Rules / 6ab2d85272f5ea7e.pdf (120 Vastu Tips & Miraculous Remedies)
- Rahul Pandat PDFs / Vastu Rules / 606123a3cc7abcd8.pdf (Essentials of Vastu, 34 pp)
- Rahul Pandat PDFs / Vastu Rules / a0df3a72402320df.pdf (16 Zones, Organs, Pathologies, 115 pp)
- Rahul Pandat PDFs / Vastu Rules / fdceabd8c2a79bfd.pdf (Energy Fields & Grids, 130 pp)
"""

from typing import Any

from app.schemas.vastu import (
    AstroVastuRule,
    AyadiCalculationResponse,
    MedicalVastuItem,
    PadaInfo,
    VastuAuditResponse,
)
from app.services.astrology import vastu_ayadi

# ---------------------------------------------------------------------------
# 32 Padas Definition (11.25° each, N5 centered at 0.0° True North)
# ---------------------------------------------------------------------------
# N5 spans 354.375° to 5.625°
# Quadrant structure: North (N1-N8), East (E1-E8), South (S1-S8), West (W1-W8)

PADA_DEFINITIONS: list[dict[str, Any]] = [
    # North Quadrant (N5 is anchored at 0.0° True North, spanning 354.375° to 5.625°)
    {"pada_id": "N1", "quadrant": "North", "deity": "Roga (রোগ)", "center": 315.0, "auspicious": False, "effects": "দীর্ঘস্থায়ী অসুস্থতা, ঈর্ষা ও শত্রুভীতি বৃদ্ধি পায়।", "challenge": "অসুস্থতা ও দুর্বল জীবনীশক্তি"},
    {"pada_id": "N2", "quadrant": "North", "deity": "Naga (নাগ)", "center": 326.25, "auspicious": False, "effects": "উদ্বেগ, আত্মীয়দের সাথে বৈরিতা ও মানসিক অস্থিরতা।", "challenge": "মানসিক ক্লেশ ও সম্পর্কের টানাপোড়েন"},
    {"pada_id": "N3", "quadrant": "North", "deity": "Mukhya (মুখ্য)", "center": 337.5, "auspicious": True, "effects": "বিশাল ধনলাভ, বাণিজ্যিক সমৃদ্ধি ও নতুন অর্থপ্রবাহের পথ উন্মোচন।", "challenge": "অতি-উচ্চাকাঙ্ক্ষা নিয়ন্ত্রণ"},
    {"pada_id": "N4", "quadrant": "North", "deity": "Bhallat (ভল্লাট)", "center": 348.75, "auspicious": True, "effects": "পূর্বপুরুষের সম্পত্তি লাভ, প্রচুর সঞ্চয় ও অক্ষয় ঐশ্বর্য।", "challenge": "সম্পদের সদ্ব্যবহার"},
    {"pada_id": "N5", "quadrant": "North", "deity": "Soma (সোম / কুবের)", "center": 0.0, "auspicious": False, "effects": "পারিবারিক টানাপোড়েন, সন্তানহীনতার চিন্তা ও আবেগীয় সংকট।", "challenge": "আবেগীয় বিচ্ছিন্নতা"},
    {"pada_id": "N6", "quadrant": "North", "deity": "Bhujanga (ভুজঙ্গ)", "center": 11.25, "auspicious": False, "effects": "পুত্রসন্তানের সাথে মনোমালিন্য, অহংকার ও আত্মঘাতী সিদ্ধান্ত।", "challenge": "পারিবারিক অসহযোগিতা"},
    {"pada_id": "N7", "quadrant": "North", "deity": "Aditi (অদিতি)", "center": 22.5, "auspicious": False, "effects": "গৃহের নারীদের মধ্যে অস্থিরতা ও অতিরিক্ত দুশ্চিন্তা।", "challenge": "নারীদের মানসিক চাপ"},
    {"pada_id": "N8", "quadrant": "North", "deity": "Diti (দিতি)", "center": 33.75, "auspicious": True, "effects": "ব্যবসার জন্য শুভ: কোম্পানি ও প্রতিষ্ঠানের ব্যাংক ব্যালান্স বাড়ে।", "challenge": "সম্পর্ক লালন"},

    # East Quadrant (E5 is anchored at 90.0° Due East)
    {"pada_id": "E1", "quadrant": "East", "deity": "Shikhi (শিখী / অগ্নি)", "center": 45.0, "auspicious": False, "effects": "অগ্নিকাণ্ড বা বৈদ্যুতিক বিপদের ঝুঁকি, আর্থিক ক্ষতি।", "challenge": "আকস্মিক দুর্যোগ"},
    {"pada_id": "E2", "quadrant": "East", "deity": "Parjanya (পর্জন্য)", "center": 56.25, "auspicious": False, "effects": "কন্যা সন্তানের স্বাস্থ্য সমস্যা ও আর্থিক অনটন।", "challenge": "পারিবারিক ব্যয়বৃদ্ধি"},
    {"pada_id": "E3", "quadrant": "East", "deity": "Jayanta (জয়ন্ত)", "center": 67.5, "auspicious": True, "effects": "বিজয়, রাজকীয় সম্মান, সামাজিক গ্রহণযোগ্যতা ও সৌভাগ্য।", "challenge": "সততা বজায় রাখা"},
    {"pada_id": "E4", "quadrant": "East", "deity": "Indra (ইন্দ্র)", "center": 78.75, "auspicious": True, "effects": "সরকারি সহযোগিতা, উচ্চপদস্থ কর্মকর্তাদের কৃপা ও প্রভাবশালী খ্যাতি।", "challenge": "অহংকার পরিহার"},
    {"pada_id": "E5", "quadrant": "East", "deity": "Surya (সূর্য)", "center": 90.0, "auspicious": False, "effects": "অতিরিক্ত আত্মম্ভরিতা, ক্রোধ ও পরিবারের সদস্যদের মধ্যে বিরোধ।", "challenge": "উগ্র মনোভাব"},
    {"pada_id": "E6", "quadrant": "East", "deity": "Satya (সত্য)", "center": 101.25, "auspicious": False, "effects": "বিশ্বাসভঙ্গ, প্রতিশ্রুতি পালনে ব্যর্থতা ও আইনি জটিলতা।", "challenge": "মিথ্যা অপবাদ"},
    {"pada_id": "E7", "quadrant": "East", "deity": "Bhrisha (ভৃশ)", "center": 112.5, "auspicious": False, "effects": "ক্রোধোন্মাদনা, উগ্র আচরণ ও আত্মীয়দের সাথে বিচ্ছেদ।", "challenge": "হঠকারিতা"},
    {"pada_id": "E8", "quadrant": "East", "deity": "Antariksha (অন্তরীক্ষ)", "center": 123.75, "auspicious": False, "effects": "চুরি, প্রতারণা ও আকস্মিক আর্থিক ডাকাতি।", "challenge": "প্রতারণা ঝুঁকি"},

    # South Quadrant (S5 is anchored at 180.0° Due South)
    {"pada_id": "S1", "quadrant": "South", "deity": "Anila (অনিল / বায়ু)", "center": 135.0, "auspicious": False, "effects": "সন্তান প্রসবের জটিলতা, ব্যবসায় মন্দা ও তীব্র হতাশা।", "challenge": "উদ্যমহীনতা"},
    {"pada_id": "S2", "quadrant": "South", "deity": "Pusna (পূষা)", "center": 146.25, "auspicious": True, "effects": "চাকরিজীবীদের, বিশেষত বড় কোম্পানিতে কর্মরতদের জন্য শুভ: উন্নতি, পদোন্নতি ও বেতনবৃদ্ধি।", "challenge": "কর্মীদের যত্ন"},
    {"pada_id": "S3", "quadrant": "South", "deity": "Vitatha (বিতথ)", "center": 157.5, "auspicious": True, "effects": "উদ্যোক্তা হিসেবে বিপুল লাভ, নির্ভীক কর্মশক্তি ও প্রতিপত্তি।", "challenge": "অসাধু পথ পরিহার"},
    {"pada_id": "S4", "quadrant": "South", "deity": "Gruhakshat (গৃহক্ষত)", "center": 168.75, "auspicious": True, "effects": "সন্তানদের সার্বিক সমৃদ্ধি, পারিবারিক আনন্দ ও সামাজিক মর্যাদা।", "challenge": "পারিবারিক দায়িত্ব"},
    {"pada_id": "S5", "quadrant": "South", "deity": "Yama (যম)", "center": 180.0, "auspicious": False, "effects": "চরম সংকট — অকাল মৃত্যুভীতি, দীর্ঘস্থায়ী রোগ ও পুলিশি ঝামেলা।", "challenge": "মরণসম সংকট"},
    {"pada_id": "S6", "quadrant": "South", "deity": "Gandharva (গন্ধর্ব)", "center": 191.25, "auspicious": False, "effects": "অপমান, আর্থিক দেউলিয়াত্ব ও সামাজিক অপযশ।", "challenge": "সম্মানহানি"},
    {"pada_id": "S7", "quadrant": "South", "deity": "Bhrangaraj (ভৃঙ্গরাজ)", "center": 202.5, "auspicious": False, "effects": "কঠোর শ্রমেও চরম ব্যর্থতা, সঞ্চিত অর্থ নাশ।", "challenge": "শ্রমে ব্যর্থতা"},
    {"pada_id": "S8", "quadrant": "South", "deity": "Mriga (মৃগ)", "center": 213.75, "auspicious": False, "effects": "পুত্রসন্তানের রোগ, পরিবারের শক্তির অবক্ষয় ও দুর্বল প্রতিরোধ।", "challenge": "শক্তিহীনতা"},

    # West Quadrant (W5 is anchored at 270.0° Due West)
    {"pada_id": "W1", "quadrant": "West", "deity": "Pitri (পিতৃ / নৈঋত)", "center": 225.0, "auspicious": False, "effects": "পিতৃপুরুষের অসন্তোষ, দারিদ্র্য ও দীর্ঘস্থায়ী পারিবারিক সংকট।", "challenge": "পিতৃ দোষ"},
    {"pada_id": "W2", "quadrant": "West", "deity": "Dauvarika (দৌবারিক)", "center": 236.25, "auspicious": False, "effects": "সম্পর্কের অস্থিতিশীলতা, অতিরিক্ত সন্দেহ ও দাম্পত্য দূরত্ব।", "challenge": "অবিশ্বাস"},
    {"pada_id": "W3", "quadrant": "West", "deity": "Sugriva (সুগ্রীব)", "center": 247.5, "auspicious": True, "effects": "দ্রুত বস্তুগত সমৃদ্ধি, ব্যবসায়িক সম্প্রসারণ ও নির্ভরযোগ্য মিত্রলাভ।", "challenge": "বিনয়ী থাকা"},
    {"pada_id": "W4", "quadrant": "West", "deity": "Pushpadanta (পুষ্পদন্ত)", "center": 258.75, "auspicious": True, "effects": "অটল ধনসম্পদ, সামাজিক প্রতিপত্তি ও কন্যা সন্তানের সৌভাগ্য।", "challenge": "ধনের অহংকার"},
    {"pada_id": "W5", "quadrant": "West", "deity": "Varuna (বরুণ)", "center": 270.0, "auspicious": False, "effects": "অতিরিক্ত প্রত্যাশা, হতাশা ও মাদকাসক্তির ঝুঁকি।", "challenge": "আকাঙ্ক্ষার অপূর্ণতা"},
    {"pada_id": "W6", "quadrant": "West", "deity": "Asura (অসুর)", "center": 281.25, "auspicious": False, "effects": "আইনি নোটিস, ট্যাক্স জটিলতা ও সরকারি দণ্ডাদেশ।", "challenge": "রাজদণ্ড"},
    {"pada_id": "W7", "quadrant": "West", "deity": "Shesha (শোষ)", "center": 292.5, "auspicious": False, "effects": "শারীরিক দুর্বলতা, বিষণ্নতা ও জীবনীশক্তির অবক্ষয়।", "challenge": "হতাশা ও ক্লান্তি"},
    {"pada_id": "W8", "quadrant": "West", "deity": "Papadayakshma (পাপযক্ষ্মা)", "center": 303.75, "auspicious": False, "effects": "অনৈতিক কাজে লিপ্ত হওয়া, গুপ্ত রোগ ও সামাজিক কলঙ্ক।", "challenge": "অসৎ প্রবৃত্তি"},
]


# ---------------------------------------------------------------------------
# 16 Directional Zones Definitions
# ---------------------------------------------------------------------------

ZONE_METADATA: dict[str, dict[str, Any]] = {
    "N": {
        "name": "North (উত্তর)", "name_bn": "উত্তর দিক (কুবের স্থান)", "center": 0.0,
        "element": "Water", "element_bn": "জল তত্ত্ব",
        "organs": "কিডনি, মূত্রাশয় ও কান", "dosha": "Kapha (কফ)",
        "life_aspect": "নতুন সুযোগ, অর্থ উপার্জন ও কর্মসংস্থান",
        "ideal": ["প্রবেশদ্বার (N3, N4)", "আন্ডারগ্রাউন্ড ওয়াটার", "মানিব্যাগ/লকার", "লিভিং রুম"],
        "prohibited": ["রান্নাঘর (অগ্নি)", "টয়লেট", "ওভারহেড ভারী ট্যাঙ্ক", "লাল/গোলাপি রঙ"],
        "self_colors": ["Blue", "Light Blue", "Black"],
        "enhancing": ["White", "Silver", "Grey"],
        "destructive": ["Yellow", "Red", "Orange"],
    },
    "NNE": {
        "name": "North-North-East (উত্তর-উত্তর-পূর্ব)", "name_bn": "স্বাস্থ্য ও আরোগ্য জোন", "center": 22.5,
        "element": "Water", "element_bn": "জল তত্ত্ব",
        "organs": "রোগ প্রতিরোধ ক্ষমতা ও শারীরিক জীবনীশক্তি", "dosha": "Kapha",
        "life_aspect": "সুস্বাস্থ্য, নিরাময় ও প্রতিরোধ ক্ষমতা",
        "ideal": ["ওষুধ সংরক্ষণ", "ধ্যান কক্ষ", "জলপ্রবাহ"],
        "prohibited": ["টয়লেট", "রান্নাঘর", "ভারী আবর্জনা"],
        "self_colors": ["Blue", "Off-White"],
        "enhancing": ["White", "Silver"],
        "destructive": ["Red", "Dark Yellow"],
    },
    "NE": {
        "name": "North-East (উত্তর-পূর্ব / ঈশান)", "name_bn": "ঈশান কোণ (ঈশ্বর স্থান)", "center": 45.0,
        "element": "Water/Ether", "element_bn": "জল ও আকাশ তত্ত্ব",
        "organs": "মস্তিষ্ক, স্নায়ুতন্ত্র ও চক্ষু", "dosha": "Vata-Kapha",
        "life_aspect": "মানসিক স্পষ্টতা, প্রজ্ঞা ও আধ্যাত্মিক সংযোগ",
        "ideal": ["পূজা ঘর / মন্দির", "ধ্যান কেন্দ্র", "খোলা বারান্দা", "টিউবওয়েল"],
        "prohibited": ["টয়লেট (চরম অশুভ)", "রান্নাঘর (চরম অশুভ)", "সিঁড়ি", "মাস্টার বেডরুম"],
        "self_colors": ["White", "Off-White", "Sky Blue"],
        "enhancing": ["Silver", "Light Cream"],
        "destructive": ["Red", "Pink", "Dark Yellow", "Black"],
    },
    "ENE": {
        "name": "East-North-East (পূর্ব-উত্তর-পূর্ব)", "name_bn": "আনন্দ ও বিনোদন জোন", "center": 67.5,
        "element": "Air/Wood", "element_bn": "বায়ু / বৃক্ষ তত্ত্ব",
        "organs": "যকৃৎ (লিভার) ও কাঁধ", "dosha": "Pitta-Vata",
        "life_aspect": "আনন্দ, পারিবারিক বিনোদন ও মানসিক সতেজতা",
        "ideal": ["ড্রয়িং রুম", "টিভি / বিনোদন কেন্দ্র", "বাচ্চাদের খেলাধুলার স্থান"],
        "prohibited": ["টয়লেট", "অতিরিক্ত ভারী স্টোরেজ"],
        "self_colors": ["Green", "Light Green"],
        "enhancing": ["Blue", "Light Blue"],
        "destructive": ["White", "Silver", "Grey"],
    },
    "E": {
        "name": "East (পূর্ব)", "name_bn": "পূর্ব দিক (সূর্য স্থান)", "center": 90.0,
        "element": "Air/Wood", "element_bn": "বায়ু / বৃক্ষ তত্ত্ব",
        "organs": "যকৃৎ, পিত্তথলি ও স্নায়ু", "dosha": "Pitta",
        "life_aspect": "সামাজিক যোগাযোগ, সরকারি পৃষ্ঠপোষকতা ও প্রতিপত্তি",
        "ideal": ["প্রধান ফটক (E3, E4)", "লিভিং রুম", "ব্রাস সূর্য স্থাপন", "খোলা জানালা"],
        "prohibited": ["টয়লেট", "রান্নাঘর", "ভারী বন্ধ দেওয়াল"],
        "self_colors": ["Green", "Brown"],
        "enhancing": ["Blue", "Black"],
        "destructive": ["White", "Silver", "Metallic"],
    },
    "ESE": {
        "name": "East-South-East (পূর্ব-দক্ষিণ-পূর্ব)", "name_bn": "মন্থন ও চিন্তন জোন", "center": 112.5,
        "element": "Air/Wood", "element_bn": "বায়ু / বৃক্ষ তত্ত্ব",
        "organs": "অগ্ন্যাশয় (প্যানক্রিয়াস) ও অন্ত্র", "dosha": "Pitta",
        "life_aspect": "গভীর বিশ্লেষণ, পরিকল্পনা ও মন্থন",
        "ideal": ["টয়লেট (উপযুক্ত)", "কনফারেন্স কক্ষ", "চিন্তাশীল কাজের ডেস্ক"],
        "prohibited": ["মাস্টার বেডরুম (অবিরাম তর্ক)", "পূজা ঘর"],
        "self_colors": ["Light Green", "Cream"],
        "enhancing": ["Light Blue"],
        "destructive": ["Red", "Bright Yellow"],
    },
    "SE": {
        "name": "South-East (দক্ষিণ-পূর্ব / অগ্নি)", "name_bn": "অগ্নি কোণ (ধনাগমন জোন)", "center": 135.0,
        "element": "Fire", "element_bn": "অগ্নি তত্ত্ব",
        "organs": "জরায়ু, রক্তপ্রবাহ ও হজমশক্তি", "dosha": "Pitta",
        "life_aspect": "তরল অর্থপ্রবাহ (Liquid Cash), উদ্দীপনা ও ভোগবিলাস",
        "ideal": ["রান্নাঘর / গ্যাসের চুলা", "বৈদ্যুতিক মিটার", "রেড বাল্ব স্থাপন"],
        "prohibited": ["আন্ডারগ্রাউন্ড ওয়াটার ট্যাঙ্ক", "টয়লেট", "নীল/কালো রঙ"],
        "self_colors": ["Red", "Orange", "Crimson"],
        "enhancing": ["Green", "Light Brown"],
        "destructive": ["Blue", "Black", "Dark Grey"],
    },
    "SSE": {
        "name": "South-South-East (দক্ষিণ-দক্ষিণ-পূর্ব)", "name_bn": "শক্তি ও আত্মবিশ্বাস জোন", "center": 157.5,
        "element": "Fire", "element_bn": "অগ্নি তত্ত্ব",
        "organs": "পেশিশক্তি ও শারীরিক সহনশীলতা", "dosha": "Pitta",
        "life_aspect": "আত্মবিশ্বাস, নির্ভীক মানসিকতা ও শারীরিক পরাক্রম",
        "ideal": ["ব্যায়ামাগার (Gym)", "দ্বিতীয় রান্নাঘর", "নিরাপত্তা কক্ষ"],
        "prohibited": ["টয়লেট", "জলাশয়", "নীল রঙ"],
        "self_colors": ["Red", "Orange"],
        "enhancing": ["Green"],
        "destructive": ["Blue", "Black"],
    },
    "S": {
        "name": "South (দক্ষিণ / যম স্থান)", "name_bn": "খ্যাতি ও বিশ্রাম জোন", "center": 180.0,
        "element": "Fire", "element_bn": "অগ্নি তত্ত্ব",
        "organs": "হৃদপিণ্ড ও রক্ত সঞ্চালন", "dosha": "Pitta",
        "life_aspect": "সামাজিক খ্যাতি, নাম, সুখ্যাতি ও প্রশান্ত ঘুম",
        "ideal": ["শোবার ঘর (দক্ষিণে মাথা)", "১২টি লাল ঘোড়া স্থাপন", "ভারী আসবাব"],
        "prohibited": ["জলধারা", "প্রধান ফটক (অশুভ পদ)", "নীল বা ধূসর রঙ"],
        "self_colors": ["Red", "Maroon"],
        "enhancing": ["Green", "Light Yellow"],
        "destructive": ["Blue", "Water Tones"],
    },
    "SSW": {
        "name": "South-South-West (দক্ষিণ-দক্ষিণ-পশ্চিম)", "name_bn": "বিসর্জন জোন (Disposal Zone)", "center": 202.5,
        "element": "Earth", "element_bn": "পৃথিবী তত্ত্ব",
        "organs": "রেচনতন্ত্র ও বর্জ্য নিষ্কাশন", "dosha": "Vata",
        "life_aspect": "অপ্রয়োজনীয় বর্জ্য, ক্লান্তি ও নেতিবাচকতা বিসর্জন",
        "ideal": ["টয়লেট / কমোড (আদর্শ)", "ডাস্টবিন", "স্যুয়ারেজ ড্রেন"],
        "prohibited": ["শোবার ঘর (প্রাণশক্তি ক্ষয়)", "পূজা ঘর", "স্টাডি রুম"],
        "self_colors": ["Yellow", "Beige", "Earth"],
        "enhancing": ["Red", "Pink"],
        "destructive": ["Green", "Blue"],
    },
    "SW": {
        "name": "South-West (দক্ষিণ-পশ্চিম / নৈঋত)", "name_bn": "নৈঋত কোণ (স্থায়িত্ব ও পিতৃ কৃপা)", "center": 225.0,
        "element": "Earth", "element_bn": "পৃথিবী তত্ত্ব",
        "organs": "প্রজনন অঙ্গ, পা ও অস্থি সন্ধি", "dosha": "Kapha",
        "life_aspect": "দাম্পত্য সম্পর্ক, কর্মদক্ষতা ও পিতৃপুরুষের আশীর্বাদ",
        "ideal": ["প্রধান কর্তা/কর্ত্রীর মাস্টার বেডরুম", "ভারী সিন্দুক", "পারিবারিক ছবি"],
        "prohibited": ["টয়লেট (চরম অশুভ)", "রান্নাঘর (দাম্পত্য নাশ)", "আন্ডারগ্রাউন্ড ট্যাঙ্ক"],
        "self_colors": ["Yellow", "Mustard", "Gold"],
        "enhancing": ["Red", "Pink", "Orange"],
        "destructive": ["Green", "Blue", "Black"],
    },
    "WSW": {
        "name": "West-South-West (পশ্চিম-দক্ষিণ-পশ্চিম)", "name_bn": "বিদ্যা ও সঞ্চয় জোন", "center": 247.5,
        "element": "Space/Metal", "element_bn": "আকাশ / ধাতু তত্ত্ব",
        "organs": "কণ্ঠনালী ও স্বরযন্ত্র", "dosha": "Vata",
        "life_aspect": "লেখাপড়া, জ্ঞান সংরক্ষণ ও টেকসই সঞ্চয়",
        "ideal": ["স্টাডি রুম / পড়ার টেবিল", "বইয়ের আলমারি", "সঞ্চয়পত্র"],
        "prohibited": ["টয়লেট", "রান্নাঘর", "সবুজ গাছপালা"],
        "self_colors": ["White", "Cream", "Silver"],
        "enhancing": ["Yellow", "Earth"],
        "destructive": ["Red", "Green"],
    },
    "W": {
        "name": "West (পশ্চিম / বরুণ স্থান)", "name_bn": "লাভ ও প্রাপ্তি জোন (Gains & Profits)", "center": 270.0,
        "element": "Space/Metal", "element_bn": "আকাশ / ধাতু তত্ত্ব",
        "organs": "ফুসফুস ও শ্বাসযন্ত্র", "dosha": "Vata",
        "life_aspect": "বাণিজ্যিক লাভ, ইচ্ছাপূরণ ও বৈষয়িক প্রাপ্তি",
        "ideal": ["ডাইনিং রুম", "জুয়েলারি বক্স", "ওভারহেড ওয়াটার ট্যাঙ্ক", "সিন্দুক"],
        "prohibited": ["রান্নাঘর", "সবুজ গাছপালা (লাভ ব্যাহত করে)", "লাল রঙ"],
        "self_colors": ["White", "Silver", "Grey"],
        "enhancing": ["Yellow", "Ochre"],
        "destructive": ["Red", "Green"],
    },
    "WNW": {
        "name": "West-North-West (পশ্চিম-উত্তর-পশ্চিম)", "name_bn": "মানসিক বিষাদমুক্তি জোন", "center": 292.5,
        "element": "Space/Metal", "element_bn": "আকাশ / ধাতু তত্ত্ব",
        "organs": "থাইরয়েড ও অনাল গ্রন্থি", "dosha": "Vata",
        "life_aspect": "মানসিক চাপ মুক্তি, বিষাদ দূরীকরণ ও ডিটক্সিফিকেশন",
        "ideal": ["টয়লেট (আদর্শ)", "ওয়াশিং মেশিন", "কাউন্সেলিং রুম"],
        "prohibited": ["পূজা ঘর", "মাস্টার বেডরুম (বিষাদ বৃদ্ধি পায়)"],
        "self_colors": ["White", "Off-White"],
        "enhancing": ["Yellow"],
        "destructive": ["Red", "Green"],
    },
    "NW": {
        "name": "North-West (উত্তর-পশ্চিম / বায়ু)", "name_bn": "বায়ু কোণ (সহায়তা ও ব্যাংকিং)", "center": 315.0,
        "element": "Space/Metal", "element_bn": "আকাশ / ধাতু তত্ত্ব",
        "organs": "হাত ও কাঁধ", "dosha": "Vata",
        "life_aspect": "ব্যাংকিং সুবিধা, সহায়তা দানকারী বন্ধু ও সরকারি সাপোর্ট",
        "ideal": ["অতিথি কক্ষ (Guest Room)", "রেডি পণ্য স্টোরেজ", "সাদা ঘোড়া প্রতিকৃতি"],
        "prohibited": ["রান্নাঘর", "অতিরিক্ত ভারী স্থাবর লকার"],
        "self_colors": ["White", "Metallic", "Cream"],
        "enhancing": ["Yellow", "Earth"],
        "destructive": ["Red", "Fire Tones"],
    },
    "NNW": {
        "name": "North-North-West (উত্তর-উত্তর-পশ্চিম)", "name_bn": "আকর্ষণ ও যৌনসুখ জোন", "center": 337.5,
        "element": "Water", "element_bn": "জল তত্ত্ব",
        "organs": "যৌনাঙ্গ ও হরমোন ব্যালান্স", "dosha": "Kapha",
        "life_aspect": "পারস্পরিক আকর্ষণ, দাম্পত্য রসায়ন ও যৌনসুখ",
        "ideal": ["নবদম্পতির শোবার ঘর", "ড্রেসিং রুম", "সুগন্ধি সামগ্রী"],
        "prohibited": ["টয়লেট", "রান্নাঘর", "অগ্নিযন্ত্র"],
        "self_colors": ["Blue", "White"],
        "enhancing": ["Silver"],
        "destructive": ["Red", "Yellow"],
    },
}


# ---------------------------------------------------------------------------
# 120 Miraculous Remedies Catalog from `6ab2d85272f5ea7e.pdf`
# ---------------------------------------------------------------------------
VASTU_REMEDIES_CATALOG: list[dict[str, Any]] = [
    {
        "id": 1,
        "category": "Financial Growth",
        "title_bn": "আটকে থাকা টাকা উদ্ধার ও ক্যাশ ফ্লো বৃদ্ধি",
        "action_bn": "সাউথ-ইস্ট (SE) অগ্নি জোনে একটি ১৫ ওয়াটের লাল বাল্ব (Red Bulb) ২৪ ঘণ্টা জ্বালিয়ে রাখুন।",
        "target_zone": "SE",
        "item_required": "লাল বৈদ্যুতিক বাল্ব (Red Bulb)",
    },
    {
        "id": 2,
        "category": "Financial Growth",
        "title_bn": "কুবের দেবতার আশীর্বাদে বিপুল ধনলাভ",
        "action_bn": "নর্থ (North) কুবের জোনে একটি পিতলের কুবের মূর্তি (Brass Kuber) উত্তরমুখী করে স্থাপন করুন।",
        "target_zone": "N",
        "item_required": "পিতলের কুবের মূর্তি",
    },
    {
        "id": 3,
        "category": "Brand & Fame",
        "title_bn": "প্রতিষ্ঠানের ব্র্যান্ড ভ্যালু ও সামাজিক খ্যাতি",
        "action_bn": "সাউথ (South) খ্যাতি জোনে উত্তর দিকে ধাবমান ১২টি লাল রঙের ঘোড়ার মূর্তি বা চিত্র স্থাপন করুন।",
        "target_zone": "S",
        "item_required": "১২টি লাল ঘোড়ার চিত্র / ভাস্কর্য",
    },
    {
        "id": 4,
        "category": "Opportunities",
        "title_bn": "নতুন চাকরি ও ব্যবসায়িক সুযোগ আকর্ষণ",
        "action_bn": "উত্তর (North) দেওয়ালে একটি সবুজ পাহাড়ি ল্যান্ডস্কেপ বা মানিপ্ল্যান্ট নীল বোতলে রাখুন।",
        "target_zone": "N",
        "item_required": "নীল কাচের বোতলে মানিপ্ল্যান্ট",
    },
    {
        "id": 5,
        "category": "Social Ties",
        "title_bn": "প্রভাবশালী ব্যক্তিদের সাথে যোগাযোগ ও ভালো ভাড়াটিয়া লাভ",
        "action_bn": "ইস্ট (East) সূর্য জোনে একটি খাঁটি পিতলের সূর্যমণ্ডল (Brass Sun) দেওয়ালে স্থাপন করুন।",
        "target_zone": "E",
        "item_required": "পিতলের সূর্যমণ্ডল (Brass Sun)",
    },
    {
        "id": 6,
        "category": "Financial Growth",
        "title_bn": "মুনাফা বৃদ্ধি ও ব্যবসায়িক সাফল্য",
        "action_bn": "ওয়েস্ট (West) লাভ জোনে মূল্যবান গহনার বাক্স রাখুন এবং সমস্ত সবুজ গাছপালা অবিলম্বে সরিয়ে ফেলুন।",
        "target_zone": "W",
        "item_required": "ধাতব জুয়েলারি বক্স",
    },
    {
        "id": 7,
        "category": "Health & Vitality",
        "title_bn": "মানসিক বিভ্রান্তি দূরীকরণ ও আত্মিক শান্তি",
        "action_bn": "নর্থ-ইস্ট (NE) ঈশান কোণে স্ফটিকের শ্রীযন্ত্র বা খাঁটি রূপার পাত্রে গঙ্গাজল স্থাপন করুন।",
        "target_zone": "NE",
        "item_required": "স্ফটিক শ্রীযন্ত্র / রূপার পাত্র",
    },
    {
        "id": 8,
        "category": "Family Harmony",
        "title_bn": "দাম্পত্য কলহ নিবারণ ও পারিবারিক ঐক্য",
        "action_bn": "সাউথ-ওয়েস্ট (SW) জোনে একটি সোনালী ফ্রেমে বাঁধানো যৌথ পারিবারিক ছবি স্থাপন করুন।",
        "target_zone": "SW",
        "item_required": "সোনালী ফ্রেমে বাঁধানো ছবি",
    },
    {
        "id": 9,
        "category": "Non-Demolition Blocking",
        "title_bn": "টয়লেট দোষ নিবারণে মেটাল স্ট্রিপ থেরাপি",
        "action_bn": "ভুল জোনে অবস্থিত কমোডের চারপাশে মেঝেতে ৩-৪ মিমি চওড়া ধাতব স্ট্রিপ (পিতল/কপার/অ্যালুমিনিয়াম) সিল করে দিন।",
        "target_zone": "SW/SE/NW",
        "item_required": "ধাতব স্ট্রিপ (Brass / Copper / Aluminum Strip)",
    },
    {
        "id": 10,
        "category": "Academic Success",
        "title_bn": "স্মৃতিশক্তি ও পরীক্ষায় একাগ্রতা বৃদ্ধি",
        "action_bn": "ওয়েস্ট-সাউথ-ওয়েস্ট (WSW) জোনে হলুদ রঙের কলমদানি ও সরস্বতী যন্ত্র স্থাপন করুন।",
        "target_zone": "WSW",
        "item_required": "হলুদ কলমদানি ও সরস্বতী যন্ত্র",
    },
]


# ---------------------------------------------------------------------------
# Trigonometric Pada Finder
# ---------------------------------------------------------------------------

def resolve_entrance_pada(degree: float) -> PadaInfo:
    """Finds the exact Pada (1-32) for any angle 0.0 - 359.99° with N5 centered at 0°."""
    # Normalize degree to [0, 360)
    deg = degree % 360.0

    # Each pada is 11.25°.
    # N5 center is 0.0° (or 360.0°). Range: [354.375°, 360.0) U [0.0°, 5.625°)
    for p in PADA_DEFINITIONS:
        c = p["center"]
        start = (c - 5.625) % 360.0
        end = (c + 5.625) % 360.0

        if start > end:  # Spans across 0°
            if deg >= start or deg < end:
                return PadaInfo(
                    pada_id=p["pada_id"],
                    quadrant=p["quadrant"],
                    deity=p["deity"],
                    start_degree=round(start, 2),
                    center_degree=round(c, 2),
                    end_degree=round(end, 2),
                    is_auspicious=p["auspicious"],
                    life_effects=p["effects"],
                    challenge=p["challenge"],
                )
        else:
            if start <= deg < end:
                return PadaInfo(
                    pada_id=p["pada_id"],
                    quadrant=p["quadrant"],
                    deity=p["deity"],
                    start_degree=round(start, 2),
                    center_degree=round(c, 2),
                    end_degree=round(end, 2),
                    is_auspicious=p["auspicious"],
                    life_effects=p["effects"],
                    challenge=p["challenge"],
                )

    # Fallback to N5
    p5 = PADA_DEFINITIONS[4]
    return PadaInfo(
        pada_id=p5["pada_id"],
        quadrant=p5["quadrant"],
        deity=p5["deity"],
        start_degree=354.38,
        center_degree=0.0,
        end_degree=5.62,
        is_auspicious=p5["auspicious"],
        life_effects=p5["effects"],
        challenge=p5["challenge"],
    )


# ---------------------------------------------------------------------------
# Room Placement Evaluation Engine
# ---------------------------------------------------------------------------

ROOM_EVALUATION_RULES: dict[str, dict[str, Any]] = {
    "kitchen": {
        "name": "রান্নাঘর (Kitchen / Fire Element)",
        "scores": {
            "SE": 100, "SSE": 90, "S": 80,
            "E": 70, "W": 55, "NW": 50,
            "SSW": 40, "WSW": 40, "ESE": 35,
            "N": 15, "NNW": 15, "WNW": 20,
            "NE": 0, "NNE": 5, "SW": 0
        },
        "impacts": {
            "SE": "আদর্শ অগ্নিকোণ — তরল অর্থের অবিরাম আগমন, গৃহকর্ত্রীর সুস্বাস্থ্য ও বংশবৃদ্ধি।",
            "SSE": "চমৎকার স্থান — শক্তি ও আত্মবিশ্বাস বজায় থাকে।",
            "NE": "মারাত্মক বাস্তু দোষ — মাথার রোগ, স্নায়বিক ক্ষতি, আকস্মিক দেউলিয়াত্ব ও চরম চিকিৎসা ব্যয়।",
            "SW": "চরম বাস্তু দোষ — দাম্পত্য জীবনে অশান্তি, বিবাহবিচ্ছেদের ঝুঁকি ও পরিবারের সম্পর্কের চরম অবনতি।",
            "N": "জল ও অগ্নির সরাসরি সংঘাত — উপার্জনের পথ বন্ধ হওয়া ও ক্যারিয়ারে তীব্র স্থবিরতা।",
        },
        "remedies": {
            "NE": "কোনো ভাঙচুর ছাড়া সমাধান: গ্যাসের চুলার নিচে একটি সবুজ বরোদা মার্বেল (Green Baroda Marble) স্থাপন করুন।",
            "SW": "চুলার নিচে একটি হলুদ জাইসলমের পাথর (Yellow Jaisalmer Stone) প্রতিস্থাপন করুন।",
            "N": "চুলার নিচে একটি সবুজ পাথর স্থাপন করুন এবং দেওয়ালে একটি ছোট তামার তারের ফ্রেম দিন।",
            "default": "চুলা ও সিঙ্কের মাঝে একটি কাঠের বিভাজন বা সবুজ মার্বেল স্ল্যাব রাখুন।"
        },
        "metal_strip": "কপার স্ট্রিপ (Copper Strip)",
    },
    "master_bed": {
        "name": "মাস্টার বেডরুম (Master Bedroom)",
        "scores": {
            "SW": 100, "S": 90, "SSW": 30,
            "W": 85, "WSW": 75, "NW": 60,
            "SE": 35, "ESE": 25, "N": 50,
            "NE": 15, "NNE": 20, "E": 65
        },
        "impacts": {
            "SW": "আদর্শ নৈঋত কোণ — গৃহকর্তার সম্পূর্ণ কর্তৃত্ব, মানসিক স্থায়িত্ব ও চমৎকার দাম্পত্য বন্ধন।",
            "S": "উচ্চ খ্যাতি, শারীরিক বিশ্রাম ও দীর্ঘায়ু।",
            "NE": "অবিরাম মাথাব্যথা, অনিদ্রা, অতিরিক্ত আধ্যাত্মিক বৈরাগ্য ও সাংসারিক দায়িত্বে অবহেলা।",
            "SSW": "জীবনীশক্তি ক্ষয়, ক্লান্তি ও অলসতা বৃদ্ধি পায়।",
            "ESE": "স্বামী-স্ত্রীর মধ্যে তুচ্ছ বিষয় নিয়ে অন্তহীন বাদানুবাদ ও মন্থন।",
        },
        "remedies": {
            "NE": "খাটের নিচে পিতলের বাটিতে সৈন্ধব লবণ রাখুন এবং উত্তর-পূর্ব কোণে হালকা ওজনের আসবাব ব্যবহার করুন।",
            "ESE": "শোবার ঘরের পর্দা ও চাদরে হালকা পেস্টাল বা ক্রিম রঙ ব্যবহার করুন।",
            "default": "মাথা সর্বদা দক্ষিণ বা পূর্ব দিকে রেখে ঘুমানোর ব্যবস্থা করুন।"
        },
        "metal_strip": "ব্রাস স্ট্রিপ (Brass Strip)",
    },
    "toilet": {
        "name": "টয়লেট / কমোড (Toilet / Commode)",
        "scores": {
            "SSW": 100, "WNW": 95, "ESE": 85,
            "NW": 60, "S": 45, "W": 50,
            "E": 25, "SE": 20, "SW": 0,
            "N": 10, "NNE": 5, "NE": 0
        },
        "impacts": {
            "SSW": "আদর্শ বিসর্জন জোন — ঘরের সমস্ত নেতিবাচক শক্তি ও বিষাদ স্বাভাবিকভাবে নিষ্কাশিত হয়।",
            "WNW": "মানসিক চাপ ও অপ্রয়োজনীয় আবেগীয় বোঝা দূর হয়।",
            "NE": "চরম মারাত্মক দোষ — স্মৃতিভ্রম, পক্ষাঘাত, ক্যানসারের ঝুঁকি ও পরিবারের অগ্রগতি চিরতরে রুদ্ধ।",
            "SW": "সম্পর্কের মৃত্যু — স্বামী-স্ত্রীর সম্পর্ক ছিন্ন হওয়া এবং পিতৃপুরুষের কৃপা বিলুপ্ত হওয়া।",
            "N": "নতুন উপার্জনের সুযোগ নর্দমায় পতিত হওয়া, তীব্র অর্থকষ্ট।",
        },
        "remedies": {
            "NE": "জরুরি প্রতিকার: কমোডের চারপাশের মেঝে কেটে একটি ৩ মিমি অ্যালুমিনিয়াম বা রূপার তারের স্ট্রিপ দিয়ে সম্পূর্ণ ব্লক করুন।",
            "SW": "কমোডের চারপাশে পিতলের স্ট্রিপ (Brass Strip) ফ্লোরিংয়ে স্থাপন করে এনার্জি কাট অফ করুন।",
            "N": "নীল রঙের বা অ্যালুমিনিয়াম স্ট্রিপ দিয়ে কমোডের চারপাশ আবদ্ধ করুন।",
            "default": "টয়লেটের ঢাকনা সর্বদা বন্ধ রাখুন এবং একটি কাচের বাটিতে সামুদ্রিক লবণ রাখুন।"
        },
        "metal_strip": "পিতল বা অ্যালুমিনিয়াম স্ট্রিপ",
    },
    "puja_room": {
        "name": "পূজা ঘর / মন্দির (Puja Room / Mandir)",
        "scores": {
            "NE": 100, "E": 90, "N": 85,
            "ENE": 80, "NNE": 80, "W": 60,
            "NW": 50, "SE": 25, "S": 15,
            "SW": 0, "SSW": 0, "WNW": 10
        },
        "impacts": {
            "NE": "ঈশান কোণ — পরম ঈশ্বরের বাসস্থান। অনন্ত শান্তি, আধ্যাত্মিক শক্তি ও পারিবারিক মঙ্গল।",
            "E": "সূর্যের প্রত্যক্ষ শক্তি — সমাজে সুনাম ও মর্যাদা।",
            "SW": "নৈঋত কোণ — দেবতা ও পিতৃপুরুষের শক্তি সংঘাত, সংসারে বিপর্যয়।",
            "SSW": "প্রার্থনার সুফল বিসর্জনে চলে যায়, কোনো পুণ্য ফলিত হয় না।",
        },
        "remedies": {
            "SW": "মন্দির অবিলম্বে ঈশান বা পূর্ব দিকে স্থানান্তর করুন, অথবা একটি রূপার ওম প্রতীক ঈশানে স্থাপন করুন।",
            "default": "মন্দিরে স্নিগ্ধ আলো রাখুন এবং মৃত পূর্বপুরুষের ছবি ঠাকুর ঘরে রাখবেন না।"
        },
        "metal_strip": None,
    },
    "underground_water": {
        "name": "আন্ডারগ্রাউন্ড ওয়াটার ট্যাঙ্ক / বোরওয়েল",
        "scores": {
            "N": 100, "NE": 95, "NNE": 90,
            "E": 80, "ENE": 75, "NW": 50,
            "W": 30, "SE": 0, "SSE": 0,
            "S": 0, "SW": 0, "SSW": 0
        },
        "impacts": {
            "N": "কুবেরের আশীর্বাদে বিপুল ধনবৃদ্ধি ও অর্থনৈতিক নিরাপত্তা।",
            "NE": "অপরিমেয় সৌভাগ্য ও আধ্যাত্মিক উন্নতি।",
            "SE": "অগ্নি-জলের চরম যুদ্ধ — রক্তপাত, অগ্নিকাণ্ড, অর্থনাশ ও গৃহকর্ত্রীর অকাল পীড়া।",
            "SW": "নৈঋতে গর্ত — গৃহকর্তার মারাত্মক পতন, আকস্মিক বিপর্যয় ও বংশনাশ।",
        },
        "remedies": {
            "SE": "ট্যাঙ্কের চারপাশে তামার পাত বা কপার তারের গ্রিড বসিয়ে এনার্জি নিউট্রালাইজ করুন।",
            "SW": "ট্যাঙ্কের চারপাশে পিতলের পাত স্থাপন করুন এবং ভারী পাথর বসান।",
            "default": "জলাধারের মুখ সর্বদা পরিষ্কার ও ঢাকা রাখুন।"
        },
        "metal_strip": "কপার বা ব্রাস স্ট্রিপ",
    },
    "overhead_tank": {
        "name": "ওভারহেড ওয়াটার ট্যাঙ্ক (Overhead Water Tank)",
        "scores": {
            "W": 100, "SW": 90, "S": 80,
            "NW": 70, "WSW": 75, "SE": 40,
            "N": 15, "NE": 0, "ENE": 20
        },
        "impacts": {
            "W": "পশ্চিম দিকে ভারী জলাধার বরুণের শক্তির স্থায়িত্ব ও স্থায়ী ধন দেয়।",
            "SW": "উচ্চতা ও ওজন স্থিতিশীলতা বৃদ্ধি করে।",
            "NE": "ঈশান কোণে ভারী ওজন স্থাপন মানে ঈশ্বরের মাথায় পাথর চাপা দেওয়া — চরম দুর্ভোগ।",
        },
        "remedies": {
            "NE": "ট্যাঙ্কটি অবিলম্বে সরিয়ে পশ্চিমে নিন, অথবা ট্যাঙ্কের নিচে পিরামিড এনার্জি প্লেট রাখুন।",
            "default": "ট্যাঙ্কের রঙ গাঢ় নীল বা কালো না রেখে সাদা বা হলুদ রাখুন।"
        },
        "metal_strip": None,
    },
    "locker": {
        "name": "টাকার সিন্দুক / ক্যাশ লকার (Cash Locker / Safe)",
        "scores": {
            "N": 100, "W": 90, "SW": 85,
            "E": 70, "NE": 60, "NW": 45,
            "SE": 35, "SSW": 0, "WNW": 10
        },
        "impacts": {
            "N": "উত্তরমুখী হয়ে খোলে — কুবেরের দৃষ্টিতে সর্বদা সম্পদে পরিপূর্ণ থাকে।",
            "W": "স্থায়ী মুনাফা ও সঞ্চয় বৃদ্ধি পায়।",
            "SSW": "টাকা বিসর্জন জোনে — সঞ্চিত অর্থ চিকিৎসা ও অপ্রয়োজনীয় দণ্ডে দ্রুত বিনষ্ট হয়।",
            "SE": "টাকা দ্রুত পুড়ে যায়, খরচের লাগাম থাকে না।",
        },
        "remedies": {
            "SSW": "লকারটি অবিলম্বে উত্তর বা পশ্চিম দেওয়ালে স্থানান্তর করুন।",
            "SE": "লকারের ভেতরে রূপার কয়েন ও একটি লাল কাপড়ে মোড়ানো এলাচ রাখুন।",
            "default": "লকারের দরজা যেন সর্বদা উত্তর বা পূর্ব দিকে খোলে।"
        },
        "metal_strip": "ব্রাস স্ট্রিপ",
    },
    "staircase": {
        "name": "সিঁড়ি (Staircase)",
        "scores": {
            "S": 100, "SW": 95, "W": 90,
            "NW": 70, "SE": 60, "SSW": 80,
            "E": 40, "N": 20, "NE": 0
        },
        "impacts": {
            "S": "দক্ষিণ বা পশ্চিমে ভারী সিঁড়ি বাস্তু শক্তিকে সুদৃঢ় করে।",
            "SW": "দক্ষিণ বা পশ্চিমে ভারী সিঁড়ি বাস্তু শক্তিকে সুদৃঢ় করে।",
            "W": "দক্ষিণ বা পশ্চিমে ভারী সিঁড়ি বাস্তু শক্তিকে সুদৃঢ় করে।",
            "NE": "ঈশানে সিঁড়ি — পারিবারিক অগ্রগতি ও বুদ্ধিবৃত্তিক বিকাশ চিরতরে পিষ্ট হয়ে যায়।",
        },
        "remedies": {
            "NE": "সিঁড়ির প্রথম ধাপে তামার তারের গ্রিড এবং দেয়ালে পঞ্চমুখী হনুমান যন্ত্র স্থাপন করুন।",
            "default": "সিঁড়ি যেন সর্বদা ঘড়ির কাঁটার দিকে (Clockwise) ওপরের দিকে ওঠে।"
        },
        "metal_strip": "কপার স্ট্রিপ",
    },
    # Extended client categories from 115-page a0df3a72402320df.txt
    "dustbin": {
        "name": "ডাস্টবিন (Dustbin)",
        "scores": {"SSW": 100, "WNW": 95, "ESE": 90, "NW": 55, "W": 50, "SE": 20, "N": 10, "NE": 0, "SW": 10, "E": 20, "NNE": 5},
        "impacts": {
            "SSW": "বিসর্জন জোনে ডাস্টবিন — অপ্রয়োজনীয় জঞ্জাল ও নেতিবাচকতা সহজে বেরিয়ে যায়।",
            "WNW": "ডিটক্স জোনে ডাস্টবিন — মানসিক চাপ ও বর্জ্য পরিশোধনে সহায়ক।",
            "ESE": "মন্থন জোনে ডাস্টবিন — অবাঞ্ছিত চিন্তা দূর করে।",
            "NE": "ঈশানে ডাস্টবিন — স্বচ্ছতা, আরোগ্য ও সৌভাগ্য নষ্ট করে।",
            "N": "উত্তরে ডাস্টবিন — অর্থ ও সুযোগের প্রবাহ বন্ধ করে দেয়।",
            "SW": "নৈঋতে ডাস্টবিন — পারিবারিক সম্পর্ক ও দক্ষতায় বিষক্রিয়া আনে।",
        },
        "remedies": {
            "default": "ডাস্টবিনটি SSW, WNW বা ESE জোনে সরিয়ে রাখুন।",
        },
        "metal_strip": None,
    },
    "washing_machine": {
        "name": "ওয়াশিং মেশিন (Washing Machine)",
        "scores": {"ESE": 95, "WNW": 95, "NW": 75, "W": 65, "SE": 35, "NE": 10, "SW": 10, "S": 30},
        "impacts": {
            "ESE": "ESE-তে ওয়াশিং মেশিন — মন্থন ও পরিচ্ছন্নতার আদর্শ জোন।",
            "WNW": "WNW-তে ওয়াশিং মেশিন — কাপড় ও মানসিক ক্লান্তি পরিষ্কার করে।",
            "SW": "নৈঋতে ওয়াশিং মেশিন — সম্পর্কের স্থায়িত্ব ও দাম্পত্য শান্তিতে ভাঙন আনে।",
            "NE": "ঈশানে ওয়াশিং মেশিন — মানসিক অস্থিরতা ও সিদ্ধান্তহীনতা তৈরি করে।",
        },
        "remedies": {
            "default": "ওয়াশিং মেশিন ESE বা WNW জোনে স্থাপন করুন; লাল রঙ এড়িয়ে চলুন।",
        },
        "metal_strip": "ব্রাস স্ট্রিপ",
    },
    "study_room": {
        "name": "পড়ার ঘর / স্টাডি টেবিল (Study Room / Desk)",
        "scores": {"WSW": 100, "NE": 95, "W": 85, "E": 80, "N": 80, "SW": 70, "SSW": 10, "WNW": 25},
        "impacts": {
            "WSW": "বিদ্যা ও সঞ্চয়ের আদর্শ জোন — পড়াশোনায় মনোযোগ ও পরীক্ষায় সাফল্য আসে।",
            "NE": "ঈশান কোণে অধ্যয়ন — গভীর ধীশক্তি ও স্মৃতিশক্তি বাড়ায়।",
            "SSW": "বিসর্জন জোনে পড়ার টেবিল — পরিশ্রম বিফলে যায়, স্মৃতি কমে।",
        },
        "remedies": {
            "default": "পড়ার টেবিল WSW বা NE জোনে উত্তর বা পূর্বমুখী করে বসান এবং টেবিলে পিতলের সরস্বতী রাখুন।",
        },
        "metal_strip": None,
    },
    "septic_tank": {
        "name": "সেপটিক ট্যাংক (Septic Tank)",
        "scores": {"SSW": 100, "NW": 90, "WNW": 85, "NNE": 5, "NE": 0, "SW": 0, "SE": 5, "S": 15, "E": 15},
        "impacts": {
            "SSW": "SSW-তে সেপটিক ট্যাংক — বাস্তুশাস্ত্র অনুযায়ী বর্জ্য নিষ্কাশনের আদর্শ স্থান।",
            "NE": "ঈশানে সেপটিক ট্যাংক — স্নায়বিক রোগ, আর্থিক বিপর্যয় ও সন্তানের ক্ষতি।",
            "SW": "নৈঋতে সেপটিক ট্যাংক — অকাল ব্যয়, হৃদরোগ ও স্থায়িত্ব নাশ।",
        },
        "remedies": {
            "default": "সেপটিক ট্যাংক সরাতে না পারলে মেঝের চারপাশে উপযুক্ত মেটাল স্ট্রিপ (NE=Steel, SW=Lead, SE=Copper) সিল করুন।",
        },
        "metal_strip": "জোন অনুযায়ী স্টেইনলেস স্টিল / কপার / লেড স্ট্রিপ",
    },
    "inverter": {
        "name": "ইনভার্টার / ব্যাটারি (Inverter / UPS)",
        "scores": {"SE": 100, "SSE": 90, "S": 75, "W": 60, "NNE": 0, "NE": 10, "N": 10, "E": 15},
        "impacts": {
            "SE": "অগ্নিকোণে ইনভার্টার — বৈদ্যুতিক শক্তির সাথে সম্পূর্ণ সামঞ্জস্যপূর্ণ।",
            "NNE": "উত্তর-উত্তর-পূর্বে ইনভার্টার — রোগ প্রতিরোধ ক্ষমতা কমে দীর্ঘমেয়াদী অসুখ ডাকে।",
            "NE": "ঈশানে ইনভার্টার — মাথাব্যথা, মাইগ্রেন ও স্নায়বিক চাপ বাড়ায়।",
        },
        "remedies": {
            "default": "ইনভার্টার দক্ষিণ-পূর্ব (SE) জোনে সরিয়ে রাখুন।",
        },
        "metal_strip": "কপার স্ট্রিপ",
    },
    "mirror": {
        "name": "বড় আয়না (Mirror / Dressing Mirror)",
        "scores": {"N": 100, "E": 95, "NE": 95, "NNE": 85, "NW": 70, "SE": 15, "S": 10, "SW": 10, "W": 25},
        "impacts": {
            "N": "উত্তর দেওয়ালে আয়না — জলতত্ত্ব ও অর্থপ্রবাহ দ্বিগুণ করে।",
            "E": "পূর্ব দেওয়ালে আয়না — সামাজিক সংযোগ ও প্রাণশক্তি বাড়ায়।",
            "SW": "নৈঋতে বা দক্ষিণ-পূর্বে আয়না — অগ্নিতত্ত্ব ও সম্পর্কের স্থায়িত্ব নষ্ট করে।",
            "SE": "দক্ষিণ-পূর্বে আয়না — অগ্নি ও জলের সংঘাতে অহেতুক খরচ বাড়ে।",
        },
        "remedies": {
            "default": "আয়না উত্তর বা পূর্ব দেওয়ালে রাখুন; বিছানার প্রতিফলন যেন আয়নায় না পড়ে।",
        },
        "metal_strip": None,
    },
    "medicine_box": {
        "name": "ওষুধের বাক্স (Medicine Box & Medical Reports)",
        "scores": {"NNE": 100, "NW": 90, "N": 70, "NE": 15, "SSW": 10, "SE": 20, "SW": 25},
        "impacts": {
            "NNE": "NNE আরোগ্য জোনে ওষুধ — দ্রুত সুস্থতা ও সঠিক চিকিৎসা মেলে।",
            "NW": "উত্তর-পশ্চিমে ওষুধ — সিদ্ধ সূত্র #৪৪১ অনুযায়ী ঔষধের অপচয় কমায়।",
            "NE": "ঈশানে ওষুধ — চিকিৎসা দীর্ঘায়িত হয় ও ওষুধের ওপর নির্ভরতা বাড়ে।",
        },
        "remedies": {
            "default": "ওষুধের বাক্স ও প্রেসক্রিপশন ঈশান থেকে সরিয়ে NNE বা NW জোনে রাখুন।",
        },
        "metal_strip": None,
    },
    "bar": {
        "name": "বার / পানীয় কর্নার (Home Bar / Beverage Counter)",
        "scores": {"ENE": 95, "WNW": 90, "SE": 75, "W": 65, "NE": 0, "SW": 10, "N": 20},
        "impacts": {
            "ENE": "ENE আনন্দ জোনে বার — সীমিত ও সামাজিক আনন্দ বজায় থাকে।",
            "NE": "ঈশানে পানীয়/বার — আসক্তি ও বুদ্ধিভ্রংশের কারণ হয়।",
            "SW": "নৈঋতে বার — পিতৃদোষ ও পারিবারিক কলহ তৈরি করে।",
        },
        "remedies": {
            "default": "বারটি ENE বা WNW জোনে সীমাবদ্ধ রাখুন; ঈশান ও নৈঋত থেকে অবিলম্বে সরান।",
        },
        "metal_strip": None,
    },
    "aquarium": {
        "name": "অ্যাকোয়ারিয়াম / জলের ফোয়ারা (Aquarium / Water Fountain)",
        "scores": {"N": 100, "NE": 100, "NNE": 95, "ESE": 85, "E": 80, "SE": 5, "S": 10, "SW": 5},
        "impacts": {
            "NE": "ঈশানে অ্যাকোয়ারিয়াম — মানসিক প্রশান্তি ও অর্থপ্রবাহ বাড়ায়।",
            "N": "উত্তরে অ্যাকোয়ারিয়াম — কেরিয়ার ও নতুন ব্যবসার সুযোগ আকর্ষণ করে।",
            "ESE": "ESE-তে অ্যাকোয়ারিয়াম (১২০০ টিপস) — অস্থিরতা প্রশমিত করে।",
            "SE": "অগ্নিকোণে অ্যাকোয়ারিয়াম — জল-অগ্নি সংঘাতে নগদ অর্থহানি ঘটায়।",
        },
        "remedies": {
            "default": "অ্যাকোয়ারিয়াম উত্তর, ঈশান বা ESE জোনে রাখুন; দক্ষিণ ও অগ্নিকোণ বর্জন করুন।",
        },
        "metal_strip": None,
    },
    "shoe_rack": {
        "name": "জুতোর র‍্যাক (Shoe Rack)",
        "scores": {"W": 95, "NW": 90, "SW": 80, "SSW": 75, "NE": 0, "N": 15, "E": 15},
        "impacts": {
            "W": "পশ্চিম বা উত্তর-পশ্চিমে জুতোর র‍্যাক — শনি-সহায়ক ও বাস্তুসম্মত।",
            "NE": "ঈশানে জুতো — মাথাব্যথা, অবসাদ ও সুযোগের পথে বাধা।",
        },
        "remedies": {
            "default": "জুতোর র‍্যাক সর্বদা ঢাকনাযুক্ত রাখুন এবং পশ্চিম বা উত্তর-পশ্চিমে স্থাপন করুন।",
        },
        "metal_strip": None,
    },
    "servant_room": {
        "name": "কর্মচারী / সার্ভেন্ট রুম (Servant / Staff Quarter)",
        "scores": {"NW": 100, "SE": 90, "ESE": 85, "S": 70, "SW": 10, "NE": 15},
        "impacts": {
            "NW": "বায়ুকোণে সার্ভেন্ট রুম — কর্মীরা বিশ্বস্ত ও সহযোগী থাকে।",
            "SW": "নৈঋতে সার্ভেন্ট রুম — কর্মীরা মালিকের ওপর কর্তৃত্ব করতে শুরু করে।",
        },
        "remedies": {
            "default": "সার্ভেন্ট বা স্টাফ কোয়ার্টার উত্তর-পশ্চিম বা দক্ষিণ-পূর্বে রাখুন।",
        },
        "metal_strip": None,
    },
    "store_room": {
        "name": "স্টোর রুম (Heavy Store Room)",
        "scores": {"SW": 100, "S": 95, "W": 90, "NW": 75, "NE": 0, "NNE": 5, "E": 15, "N": 15},
        "impacts": {
            "SW": "নৈঋতে বা দক্ষিণে ভারী স্টোর — পৃথিবীতত্ত্ব সুদৃঢ় ও অর্থ সঞ্চিত হয়।",
            "NE": "ঈশানে স্টোর রুম — মাইগ্রেন, জটিলতা ও সন্তানের উন্নতিতে বাধা।",
        },
        "remedies": {
            "default": "ভারী জিনিসপত্র দক্ষিণ বা দক্ষিণ-পশ্চিমে সরান; ঈশান সম্পূর্ণ হালকা রাখুন।",
        },
        "metal_strip": None,
    },
    "family_photos": {
        "name": "পারিবারিক / পূর্বপুরুষের ছবি (Family & Ancestor Photos)",
        "scores": {"SW": 100, "W": 90, "S": 80, "N": 55, "NE": 20, "NNW": 65},
        "impacts": {
            "SW": "নৈঋতে পরিবারের বা পিতৃপুরুষের ছবি — সম্পর্ক ও পিতৃআশীর্বাদ দৃঢ় হয়।",
            "NE": "ঈশানে পূর্বপুরুষের ছবি — নতুন চিন্তা ও মানসিক স্বচ্ছতা ব্যাহত করে।",
        },
        "remedies": {
            "default": "পরিবার ও পূর্বপুরুষের ছবি দক্ষিণ-পশ্চিম দেওয়ালে রাখুন; ঈশানে কেবল দেবদেবীর ছবি রাখুন।",
        },
        "metal_strip": None,
    },
    "ac_cooler": {
        "name": "এসি / কুলার (Air Conditioner / Cooler)",
        "scores": {"NW": 95, "W": 90, "N": 85, "ENE": 85, "SE": 20, "S": 30},
        "impacts": {
            "NW": "বায়ুকোণে এসি বা কুলার — বায়ুতত্ত্বের সাথে সামঞ্জস্যপূর্ণ।",
            "SE": "অগ্নিকোণে ঠান্ডা এসি — ক্যাশ ফ্লো ও অগ্নিতত্ত্ব শীতল করে দেয়।",
        },
        "remedies": {
            "default": "এসি বা কুলার NW, W বা উত্তরে লাগান; অগ্নিকোণে এসি থাকলে লাল বাল্ব জ্বালান।",
        },
        "metal_strip": None,
    },
    "shaft": {
        "name": "শ্যাফট / ওপেন ডাক্ট (Open Shaft / Duct)",
        "scores": {"NE": 90, "NNE": 85, "E": 85, "N": 85, "ENE": 80, "SW": 5, "S": 10, "SSW": 15},
        "impacts": {
            "NE": "ঈশানে খোলা শ্যাফট — প্রাকৃতিক আলো ও বায়ুপ্রবাহ বাড়ায়।",
            "SW": "নৈঋতে শ্যাফট বা গর্ত — স্থায়িত্ব ও আর্থিক ভিত্তিতে ফাটল আনে।",
        },
        "remedies": {"default": "দক্ষিণ বা SW-তে শ্যাফট থাকলে নীচে ব্রাস/লেড স্ট্রিপ সিল ও আলো রাখুন।"},
        "metal_strip": "ব্রাস স্ট্রিপ",
    },
    "drain_pipes": {
        "name": "ড্রেন পাইপ / নর্দমা (Drain Pipes & Sewer)",
        "scores": {"SSW": 100, "NW": 90, "WNW": 90, "N": 70, "NE": 5, "SW": 5, "SE": 15},
        "impacts": {
            "SSW": "SSW বা NW-তে নর্দমা — বর্জ্য নির্গমনের সঠিক পথ।",
            "NE": "ঈশানে ড্রেন পাইপ — আরোগ্য, বুদ্ধি ও সঞ্চয়ে বাধা আনে।",
        },
        "remedies": {"default": "মেইন গেটের সামনে নর্দমা জমতে দেবেন না (সিদ্ধ সূত্র #৫৩১) এবং পাইপ SSW/NW দিকে নিন।"},
        "metal_strip": None,
    },
    "crockery": {
        "name": "ক্রকারি ও বাসনপত্র (Crockery / Pantry Units)",
        "scores": {"W": 100, "NW": 95, "SE": 85, "S": 80, "E": 65, "SSW": 15, "WNW": 25},
        "impacts": {
            "W": "পশ্চিম বা উত্তর-পশ্চিমে ক্রকারি — অন্নপূর্ণার কৃপা ও লাভ বাড়ায়।",
            "SSW": "SSW-তে বাসন বা খাদ্য — অজীর্ণতা ও অর্থনাশ ঘটাতে পারে।",
        },
        "remedies": {"default": "ক্রকারি ও শুকনো খাদ্য পশ্চিম বা NW-তে সংরক্ষণ করুন।"},
        "metal_strip": None,
    },
    "pet_place": {
        "name": "পোষ্য প্রাণীর স্থান (Pet House / Corner)",
        "scores": {"NW": 100, "W": 85, "N": 75, "E": 75, "NE": 10, "SW": 25, "SE": 25},
        "impacts": {
            "NW": "বায়ুকোণে পোষ্য প্রাণী — কুকুর/বিড়াল ইত্যাদি অনুগত ও সুস্থ থাকে।",
            "NE": "ঈশানে পোষ্য রাখা — পূজার পবিত্রতা ও স্বচ্ছতা বিঘ্নিত হয়।",
        },
        "remedies": {"default": "পোষ্য প্রাণীর ঘর উত্তর-পশ্চিমে বা পশ্চিমে রাখুন; ঈশান ও রান্নাঘর থেকে দূরে রাখুন।"},
        "metal_strip": None,
    },
    "security_room": {
        "name": "নিরাপত্তা কক্ষ / গার্ড (Security Guard Room)",
        "scores": {"NW": 100, "S": 90, "SSE": 90, "SE": 85, "W": 75, "NE": 15, "SW": 20},
        "impacts": {
            "NW": "NW বা SSE-তে গার্ড রুম — সুরক্ষা, সতর্কতা ও শৃঙ্খলা অটুট থাকে।",
            "SW": "SW-তে গার্ড রুম — অধস্তনরা মালিকের চেয়ে বেশি প্রভাবশালী হয়ে ওঠে।",
        },
        "remedies": {"default": "নিরাপত্তা কক্ষ উত্তর-পশ্চিম বা দক্ষিণ-পূর্ব গেটের পাশে রাখুন।"},
        "metal_strip": None,
    },
    "tv_music": {
        "name": "টিভি ও মিউজিক সিস্টেম (TV / Entertainment Lounge)",
        "scores": {"ENE": 100, "N": 85, "NW": 85, "SE": 80, "E": 80, "NE": 15, "SSW": 15},
        "impacts": {
            "ENE": "ENE আনন্দ জোনে টিভি — পরিবারে আনন্দ, বিনোদন ও সতেজতা বাড়ায়।",
            "NE": "ঈশানে উচ্চশব্দের টিভি — ধ্যান ও মানসিক শান্তি বিঘ্নিত করে।",
        },
        "remedies": {"default": "টিভি ও মিউজিক সিস্টেম ENE বা উত্তর-পূর্ব-উত্তর দেওয়ালে রাখুন।"},
        "metal_strip": None,
    },
    "plants": {
        "name": "ইনডোর গাছপালা (Plants & Planters)",
        "scores": {"E": 100, "N": 95, "ENE": 95, "NNE": 90, "SE": 65, "SW": 10, "W": 15, "S": 45},
        "impacts": {
            "E": "পূর্ব ও উত্তরে সবুজ গাছ — প্রাণশক্তি, সুযোগ ও সংযোগ বাড়ায়।",
            "SW": "নৈঋতে (পৃথিবীতত্ত্ব) সবুজ গাছ — চাকরী ও সম্পর্কে অস্থিরতা আনে (পৃষ্ঠা ২৭)।",
        },
        "remedies": {"default": "কাঁটাযুক্ত ক্যাকটাস ও বনসাই সরান; তুলসী/মানিপ্ল্যান্ট উত্তর ও পূর্বে রাখুন।"},
        "metal_strip": None,
    },
    "heater": {
        "name": "গিজার / রুম হিটার (Heater / Geyser)",
        "scores": {"SE": 100, "SSE": 90, "S": 85, "ESE": 80, "NE": 10, "N": 15, "NNE": 10},
        "impacts": {
            "SE": "অগ্নিকোণে হিটার/গিজার — সম্পূর্ণ অগ্নি-সম্মত।",
            "NE": "ঈশানে হিটার — মাথাব্যথা, অহেতুক দুশ্চিন্তা ও জলতত্ত্ব দহন।",
        },
        "remedies": {"default": "গিজার ও রুম হিটার দক্ষিণ-পূর্বে (SE) স্থাপন করুন।"},
        "metal_strip": None,
    },
}


# Office, shop and factory spaces. Scores follow the direction notes in the
# client's *Advanced Vastu* by Deepak Rajput (8d3ab98adef23b71, pages 7-11):
# East = conference room; SE = reception, R&D, factory kitchen, hyperactive
# work (a meeting place in SE brings painful incidents); South = cutting plant,
# store room; SW = heavy articles, tools of the trade, bank lockers; West =
# sales, marketing and distribution; NW = dispatch, display, unsold goods,
# field staff (not lockers); North = accounts, finance, receipts windows;
# no inverters or generators in North, North-East or East.
COMMERCIAL_ROOM_RULES: dict[str, dict[str, Any]] = {
    "owner_cabin": {
        "name": "মালিক / এমডি কেবিন (Owner / MD Cabin)",
        "scores": {
            "SW": 100, "S": 85, "W": 80, "WSW": 75, "SSE": 50, "N": 55, "E": 55, "NW": 45,
            "NNW": 45, "WNW": 50, "ENE": 40, "SE": 30, "ESE": 30, "SSW": 30, "NNE": 30, "NE": 25,
        },
        "impacts": {
            "SW": "নৈঋত কোণ স্থায়িত্ব, কর্তৃত্ব ও আত্মবিশ্বাসের জোন — মালিকের সিদ্ধান্ত দৃঢ় হয় ও প্রতিষ্ঠানের উপর নিয়ন্ত্রণ থাকে।",
            "NE": "ঈশানে মালিকের কেবিন — কর্তৃত্ব দুর্বল হয়, কর্মীদের উপর নিয়ন্ত্রণ কমে যায়।",
            "SE": "অগ্নিকোণে মালিকের কেবিন — অস্থিরতা, তাড়াহুড়ো সিদ্ধান্ত ও অপ্রয়োজনীয় খরচ।",
        },
        "remedies": {
            "default": "মালিকের বসার জায়গা দক্ষিণ-পশ্চিমে সরান; সম্ভব না হলে চেয়ারের পিছনে শক্ত দেওয়াল রাখুন এবং টেবিলে ভারী পিতলের বস্তু রাখুন।",
        },
        "metal_strip": None,
    },
    "accounts_cash": {
        "name": "হিসাব / ক্যাশ কাউন্টার (Accounts / Cash Counter)",
        "scores": {
            "N": 100, "NNE": 75, "NNW": 70, "W": 70, "SW": 70, "E": 60, "NE": 60, "WSW": 60,
            "NW": 45, "S": 40, "SSE": 40, "SE": 35, "ESE": 35, "ENE": 50, "WNW": 30, "SSW": 0,
        },
        "impacts": {
            "N": "উত্তর কুবের জোন — হিসাব, ফিনান্স ও টাকা জমা-তোলার কাউন্টারের আদর্শ স্থান; নতুন অর্থের সুযোগ আসে।",
            "SSW": "বিসর্জন জোনে ক্যাশ — সঞ্চিত অর্থ দ্রুত বেরিয়ে যায়।",
            "SE": "অগ্নিকোণে ক্যাশ — টাকা দ্রুত খরচ হয়ে যায়।",
        },
        "remedies": {
            "default": "ক্যাশ কাউন্টার বা হিসাব বিভাগ উত্তরে সরান এবং ক্যাশিয়ার যেন উত্তরমুখী হয়ে বসেন।",
        },
        "metal_strip": "ব্রাস স্ট্রিপ",
    },
    "conference": {
        "name": "কনফারেন্স / মিটিং রুম (Conference / Meeting Room)",
        "scores": {
            "E": 100, "ESE": 85, "ENE": 85, "N": 75, "W": 75, "NW": 70, "NE": 60, "NNE": 60,
            "NNW": 60, "WNW": 55, "S": 50, "SW": 50, "WSW": 50, "SSE": 35, "SSW": 20, "SE": 15,
        },
        "impacts": {
            "E": "পূর্ব জোন সফল সাক্ষাৎ ও গুরুত্বপূর্ণ মানুষের সাথে যোগাযোগের জোন — অফিসে কনফারেন্স রুমের আদর্শ স্থান।",
            "W": "পশ্চিমে মিটিং রুম — আলোচনা ফলপ্রসূ হয়।",
            "SE": "অগ্নিকোণে মিটিং — বৈঠকে বেদনাদায়ক ঘটনা ঘটে এবং অংশগ্রহণকারীদের মধ্যে স্থায়ী বিরূপতা তৈরি হয়।",
        },
        "remedies": {
            "default": "মিটিং পূর্ব দিকে করুন এবং আলোচনার সময় সবাই যেন পূর্বমুখী হয়ে বসেন।",
        },
        "metal_strip": None,
    },
    "reception": {
        "name": "রিসেপশন (Reception)",
        "scores": {
            "SE": 100, "E": 85, "SSE": 80, "N": 80, "NW": 75, "ESE": 70, "ENE": 70, "NE": 65,
            "NNW": 65, "W": 60, "NNE": 55, "WNW": 55, "S": 50, "WSW": 40, "SW": 30, "SSW": 20,
        },
        "impacts": {
            "SE": "অগ্নিকোণ সক্রিয় শক্তির জোন — রিসেপশন ও সেক্রেটারির জন্য আদর্শ।",
            "SW": "নৈঋতে রিসেপশন — আগত মানুষের সাথে সংযোগ ভারী ও ধীর হয়ে যায়।",
        },
        "remedies": {
            "default": "রিসেপশন দক্ষিণ-পূর্ব বা পূর্বে রাখুন এবং সেখানে উজ্জ্বল আলো রাখুন।",
        },
        "metal_strip": None,
    },
    "sales_marketing": {
        "name": "সেলস, মার্কেটিং ও ডিসপ্যাচ (Sales, Marketing & Dispatch)",
        "scores": {
            "NW": 100, "W": 95, "WNW": 85, "NNW": 75, "N": 70, "E": 60, "WSW": 60, "ENE": 55,
            "SE": 50, "ESE": 50, "S": 45, "SSE": 45, "NE": 40, "NNE": 40, "SW": 35, "SSW": 20,
        },
        "impacts": {
            "NW": "বায়ু কোণ — ডিসপ্যাচ, ডিসপ্লে ও মাঠে ঘোরা মার্কেটিং কর্মীদের আদর্শ জোন; জিনিস দ্রুত বিক্রি হয়।",
            "W": "পশ্চিম লাভের জোন — সেলস, মার্কেটিং ও ডিস্ট্রিবিউশনের জন্য শুভ।",
            "SW": "নৈঋতে সেলস — মাল আটকে থাকে, বিক্রি ধীর হয়।",
        },
        "remedies": {
            "default": "সেলস ও ডিসপ্যাচ বিভাগ উত্তর-পশ্চিম বা পশ্চিমে সরান।",
        },
        "metal_strip": None,
    },
    "machinery": {
        "name": "কারখানার মেশিন / কাটিং প্ল্যান্ট (Factory Machinery)",
        "scores": {
            "S": 100, "SE": 90, "SSE": 85, "SW": 75, "W": 70, "WSW": 65, "ESE": 60, "SSW": 50,
            "E": 45, "NW": 40, "WNW": 40, "NNW": 25, "ENE": 20, "N": 15, "NNE": 10, "NE": 0,
        },
        "impacts": {
            "S": "দক্ষিণে কাটিং প্ল্যান্ট ও ভারী মেশিন — বইয়ে দক্ষিণকেই কারখানার কাটিং প্ল্যান্টের শুভ স্থান বলা হয়েছে।",
            "SE": "অগ্নিকোণ সক্রিয় শক্তির জোন — উচ্চ গতির কাজ ও মেশিনের জন্য উপযুক্ত।",
            "NE": "ঈশানে ভারী মেশিন — উৎপাদন ও কর্মীদের স্বাস্থ্যে গুরুতর বাধা।",
        },
        "remedies": {
            "default": "ভারী মেশিন দক্ষিণ বা দক্ষিণ-পূর্বে সরান; উৎপাদন বাড়াতে দক্ষিণ-পূর্বে একটি লাল বাল্ব জ্বালান।",
        },
        "metal_strip": "কপার স্ট্রিপ",
    },
    "raw_material": {
        "name": "কাঁচামাল / স্টোর রুম (Raw Material / Store Room)",
        "scores": {
            "S": 100, "SW": 90, "W": 80, "WSW": 75, "SSW": 60, "NW": 60, "SSE": 60, "SE": 50,
            "WNW": 50, "NNW": 40, "E": 30, "ESE": 35, "ENE": 20, "N": 20, "NNE": 10, "NE": 0,
        },
        "impacts": {
            "S": "দক্ষিণে স্টোর রুম — বইয়ে দক্ষিণকে স্টোর রুমের শুভ স্থান বলা হয়েছে।",
            "SW": "নৈঋতে ভারী মালপত্র স্থায়িত্ব দেয়।",
            "NE": "ঈশানে ভারী মালপত্র — উন্নতি ও নতুন সুযোগ আটকে যায়।",
        },
        "remedies": {
            "default": "কাঁচামাল ও ভারী স্টক দক্ষিণ বা দক্ষিণ-পশ্চিমে রাখুন; উত্তর-পূর্ব হালকা ও ফাঁকা রাখুন।",
        },
        "metal_strip": None,
    },
    "finished_goods": {
        "name": "তৈরি মাল / অবিক্রীত স্টক (Finished Goods)",
        "scores": {
            "NW": 100, "WNW": 85, "W": 80, "NNW": 70, "N": 55, "S": 50, "SSE": 45, "E": 45,
            "SE": 40, "SW": 40, "WSW": 40, "ESE": 35, "SSW": 30, "ENE": 25, "NNE": 20, "NE": 15,
        },
        "impacts": {
            "NW": "বায়ু কোণে তৈরি মাল — বইয়ে বলা হয়েছে অবিক্রীত জিনিস উত্তর-পশ্চিমে রাখলে দ্রুত বেরিয়ে যায়।",
            "SW": "নৈঋতে তৈরি মাল — জিনিস আটকে থাকে, সহজে বিক্রি হয় না।",
        },
        "remedies": {
            "default": "বিক্রির জন্য তৈরি মাল উত্তর-পশ্চিমে সরান।",
        },
        "metal_strip": None,
    },
    "generator": {
        "name": "জেনারেটর / ইনভার্টার (Generator / Inverter)",
        "scores": {
            "SE": 100, "SSE": 85, "S": 75, "ESE": 70, "W": 50, "NW": 50, "WSW": 45, "WNW": 45,
            "SW": 40, "SSW": 40, "NNW": 30, "E": 15, "ENE": 10, "N": 10, "NNE": 0, "NE": 0,
        },
        "impacts": {
            "SE": "অগ্নিকোণ — বৈদ্যুতিক যন্ত্রের উপযুক্ত স্থান।",
            "NNE": "উত্তর, উত্তর-পূর্ব বা পূর্বে ইনভার্টার/জেনারেটর — বই অনুযায়ী রোগ প্রতিরোধ ক্ষমতা কমে যায় ও দীর্ঘস্থায়ী রোগ হয়।",
            "NE": "উত্তর, উত্তর-পূর্ব বা পূর্বে ইনভার্টার/জেনারেটর — বই অনুযায়ী রোগ প্রতিরোধ ক্ষমতা কমে যায় ও দীর্ঘস্থায়ী রোগ হয়।",
            "N": "উত্তর, উত্তর-পূর্ব বা পূর্বে ইনভার্টার/জেনারেটর — বই অনুযায়ী রোগ প্রতিরোধ ক্ষমতা কমে যায় ও দীর্ঘস্থায়ী রোগ হয়।",
            "E": "উত্তর, উত্তর-পূর্ব বা পূর্বে ইনভার্টার/জেনারেটর — বই অনুযায়ী রোগ প্রতিরোধ ক্ষমতা কমে যায় ও দীর্ঘস্থায়ী রোগ হয়।",
        },
        "remedies": {
            "default": "জেনারেটর বা ইনভার্টার দক্ষিণ-পূর্বে সরান।",
        },
        "metal_strip": "কপার স্ট্রিপ",
    },
    # Extended client categories from 115-page a0df3a72402320df.txt
    "dustbin": {
        "name": "ডাস্টবিন (Dustbin)",
        "scores": {"SSW": 100, "WNW": 95, "ESE": 90, "NW": 55, "W": 50, "SE": 20, "N": 10, "NE": 0, "SW": 10, "E": 20, "NNE": 5},
        "impacts": {
            "SSW": "বিসর্জন জোনে ডাস্টবিন — অপ্রয়োজনীয় জঞ্জাল ও নেতিবাচকতা সহজে বেরিয়ে যায়।",
            "WNW": "ডিটক্স জোনে ডাস্টবিন — মানসিক চাপ ও বর্জ্য পরিশোধনে সহায়ক।",
            "ESE": "মন্থন জোনে ডাস্টবিন — অবাঞ্ছিত চিন্তা দূর করে।",
            "NE": "ঈশানে ডাস্টবিন — স্বচ্ছতা, আরোগ্য ও সৌভাগ্য নষ্ট করে।",
            "N": "উত্তরে ডাস্টবিন — অর্থ ও সুযোগের প্রবাহ বন্ধ করে দেয়।",
            "SW": "নৈঋতে ডাস্টবিন — পারিবারিক সম্পর্ক ও দক্ষতায় বিষক্রিয়া আনে।",
        },
        "remedies": {
            "default": "ডাস্টবিনটি SSW, WNW বা ESE জোনে সরিয়ে রাখুন।",
        },
        "metal_strip": None,
    },
    "washing_machine": {
        "name": "ওয়াশিং মেশিন (Washing Machine)",
        "scores": {"ESE": 95, "WNW": 95, "NW": 75, "W": 65, "SE": 35, "NE": 10, "SW": 10, "S": 30},
        "impacts": {
            "ESE": "ESE-তে ওয়াশিং মেশিন — মন্থন ও পরিচ্ছন্নতার আদর্শ জোন।",
            "WNW": "WNW-তে ওয়াশিং মেশিন — কাপড় ও মানসিক ক্লান্তি পরিষ্কার করে।",
            "SW": "নৈঋতে ওয়াশিং মেশিন — সম্পর্কের স্থায়িত্ব ও দাম্পত্য শান্তিতে ভাঙন আনে।",
            "NE": "ঈশানে ওয়াশিং মেশিন — মানসিক অস্থিরতা ও সিদ্ধান্তহীনতা তৈরি করে।",
        },
        "remedies": {
            "default": "ওয়াশিং মেশিন ESE বা WNW জোনে স্থাপন করুন; লাল রঙ এড়িয়ে চলুন।",
        },
        "metal_strip": "ব্রাস স্ট্রিপ",
    },
    "study_room": {
        "name": "পড়ার ঘর / স্টাডি টেবিল (Study Room / Desk)",
        "scores": {"WSW": 100, "NE": 95, "W": 85, "E": 80, "N": 80, "SW": 70, "SSW": 10, "WNW": 25},
        "impacts": {
            "WSW": "বিদ্যা ও সঞ্চয়ের আদর্শ জোন — পড়াশোনায় মনোযোগ ও পরীক্ষায় সাফল্য আসে।",
            "NE": "ঈশান কোণে অধ্যয়ন — গভীর ধীশক্তি ও স্মৃতিশক্তি বাড়ায়।",
            "SSW": "বিসর্জন জোনে পড়ার টেবিল — পরিশ্রম বিফলে যায়, স্মৃতি কমে।",
        },
        "remedies": {
            "default": "পড়ার টেবিল WSW বা NE জোনে উত্তর বা পূর্বমুখী করে বসান এবং টেবিলে পিতলের সরস্বতী রাখুন।",
        },
        "metal_strip": None,
    },
    "septic_tank": {
        "name": "সেপটিক ট্যাংক (Septic Tank)",
        "scores": {"SSW": 100, "NW": 90, "WNW": 85, "NNE": 5, "NE": 0, "SW": 0, "SE": 5, "S": 15, "E": 15},
        "impacts": {
            "SSW": "SSW-তে সেপটিক ট্যাংক — বাস্তুশাস্ত্র অনুযায়ী বর্জ্য নিষ্কাশনের আদর্শ স্থান।",
            "NE": "ঈশানে সেপটিক ট্যাংক — স্নায়বিক রোগ, আর্থিক বিপর্যয় ও সন্তানের ক্ষতি।",
            "SW": "নৈঋতে সেপটিক ট্যাংক — অকাল ব্যয়, হৃদরোগ ও স্থায়িত্ব নাশ।",
        },
        "remedies": {
            "default": "সেপটিক ট্যাংক সরাতে না পারলে মেঝের চারপাশে উপযুক্ত মেটাল স্ট্রিপ (NE=Steel, SW=Lead, SE=Copper) সিল করুন।",
        },
        "metal_strip": "জোন অনুযায়ী স্টেইনলেস স্টিল / কপার / লেড স্ট্রিপ",
    },
    "inverter": {
        "name": "ইনভার্টার / ব্যাটারি (Inverter / UPS)",
        "scores": {"SE": 100, "SSE": 90, "S": 75, "W": 60, "NNE": 0, "NE": 10, "N": 10, "E": 15},
        "impacts": {
            "SE": "অগ্নিকোণে ইনভার্টার — বৈদ্যুতিক শক্তির সাথে সম্পূর্ণ সামঞ্জস্যপূর্ণ।",
            "NNE": "উত্তর-উত্তর-পূর্বে ইনভার্টার — রোগ প্রতিরোধ ক্ষমতা কমে দীর্ঘমেয়াদী অসুখ ডাকে।",
            "NE": "ঈশানে ইনভার্টার — মাথাব্যথা, মাইগ্রেন ও স্নায়বিক চাপ বাড়ায়।",
        },
        "remedies": {
            "default": "ইনভার্টার দক্ষিণ-পূর্ব (SE) জোনে সরিয়ে রাখুন।",
        },
        "metal_strip": "কপার স্ট্রিপ",
    },
    "mirror": {
        "name": "বড় আয়না (Mirror / Dressing Mirror)",
        "scores": {"N": 100, "E": 95, "NE": 95, "NNE": 85, "NW": 70, "SE": 15, "S": 10, "SW": 10, "W": 25},
        "impacts": {
            "N": "উত্তর দেওয়ালে আয়না — জলতত্ত্ব ও অর্থপ্রবাহ দ্বিগুণ করে।",
            "E": "পূর্ব দেওয়ালে আয়না — সামাজিক সংযোগ ও প্রাণশক্তি বাড়ায়।",
            "SW": "নৈঋতে বা দক্ষিণ-পূর্বে আয়না — অগ্নিতত্ত্ব ও সম্পর্কের স্থায়িত্ব নষ্ট করে।",
            "SE": "দক্ষিণ-পূর্বে আয়না — অগ্নি ও জলের সংঘাতে অহেতুক খরচ বাড়ে।",
        },
        "remedies": {
            "default": "আয়না উত্তর বা পূর্ব দেওয়ালে রাখুন; বিছানার প্রতিফলন যেন আয়নায় না পড়ে।",
        },
        "metal_strip": None,
    },
    "medicine_box": {
        "name": "ওষুধের বাক্স (Medicine Box & Medical Reports)",
        "scores": {"NNE": 100, "NW": 90, "N": 70, "NE": 15, "SSW": 10, "SE": 20, "SW": 25},
        "impacts": {
            "NNE": "NNE আরোগ্য জোনে ওষুধ — দ্রুত সুস্থতা ও সঠিক চিকিৎসা মেলে।",
            "NW": "উত্তর-পশ্চিমে ওষুধ — সিদ্ধ সূত্র #৪৪১ অনুযায়ী ঔষধের অপচয় কমায়।",
            "NE": "ঈশানে ওষুধ — চিকিৎসা দীর্ঘায়িত হয় ও ওষুধের ওপর নির্ভরতা বাড়ে।",
        },
        "remedies": {
            "default": "ওষুধের বাক্স ও প্রেসক্রিপশন ঈশান থেকে সরিয়ে NNE বা NW জোনে রাখুন।",
        },
        "metal_strip": None,
    },
    "bar": {
        "name": "বার / পানীয় কর্নার (Home Bar / Beverage Counter)",
        "scores": {"ENE": 95, "WNW": 90, "SE": 75, "W": 65, "NE": 0, "SW": 10, "N": 20},
        "impacts": {
            "ENE": "ENE আনন্দ জোনে বার — সীমিত ও সামাজিক আনন্দ বজায় থাকে।",
            "NE": "ঈশানে পানীয়/বার — আসক্তি ও বুদ্ধিভ্রংশের কারণ হয়।",
            "SW": "নৈঋতে বার — পিতৃদোষ ও পারিবারিক কলহ তৈরি করে।",
        },
        "remedies": {
            "default": "বারটি ENE বা WNW জোনে সীমাবদ্ধ রাখুন; ঈশান ও নৈঋত থেকে অবিলম্বে সরান।",
        },
        "metal_strip": None,
    },
    "aquarium": {
        "name": "অ্যাকোয়ারিয়াম / জলের ফোয়ারা (Aquarium / Water Fountain)",
        "scores": {"N": 100, "NE": 100, "NNE": 95, "ESE": 85, "E": 80, "SE": 5, "S": 10, "SW": 5},
        "impacts": {
            "NE": "ঈশানে অ্যাকোয়ারিয়াম — মানসিক প্রশান্তি ও অর্থপ্রবাহ বাড়ায়।",
            "N": "উত্তরে অ্যাকোয়ারিয়াম — কেরিয়ার ও নতুন ব্যবসার সুযোগ আকর্ষণ করে।",
            "ESE": "ESE-তে অ্যাকোয়ারিয়াম (১২০০ টিপস) — অস্থিরতা প্রশমিত করে।",
            "SE": "অগ্নিকোণে অ্যাকোয়ারিয়াম — জল-অগ্নি সংঘাতে নগদ অর্থহানি ঘটায়।",
        },
        "remedies": {
            "default": "অ্যাকোয়ারিয়াম উত্তর, ঈশান বা ESE জোনে রাখুন; দক্ষিণ ও অগ্নিকোণ বর্জন করুন।",
        },
        "metal_strip": None,
    },
    "shoe_rack": {
        "name": "জুতোর র‍্যাক (Shoe Rack)",
        "scores": {"W": 95, "NW": 90, "SW": 80, "SSW": 75, "NE": 0, "N": 15, "E": 15},
        "impacts": {
            "W": "পশ্চিম বা উত্তর-পশ্চিমে জুতোর র‍্যাক — শনি-সহায়ক ও বাস্তুসম্মত।",
            "NE": "ঈশানে জুতো — মাথাব্যথা, অবসাদ ও সুযোগের পথে বাধা।",
        },
        "remedies": {
            "default": "জুতোর র‍্যাক সর্বদা ঢাকনাযুক্ত রাখুন এবং পশ্চিম বা উত্তর-পশ্চিমে স্থাপন করুন।",
        },
        "metal_strip": None,
    },
    "servant_room": {
        "name": "কর্মচারী / সার্ভেন্ট রুম (Servant / Staff Quarter)",
        "scores": {"NW": 100, "SE": 90, "ESE": 85, "S": 70, "SW": 10, "NE": 15},
        "impacts": {
            "NW": "বায়ুকোণে সার্ভেন্ট রুম — কর্মীরা বিশ্বস্ত ও সহযোগী থাকে।",
            "SW": "নৈঋতে সার্ভেন্ট রুম — কর্মীরা মালিকের ওপর কর্তৃত্ব করতে শুরু করে।",
        },
        "remedies": {
            "default": "সার্ভেন্ট বা স্টাফ কোয়ার্টার উত্তর-পশ্চিম বা দক্ষিণ-পূর্বে রাখুন।",
        },
        "metal_strip": None,
    },
    "store_room": {
        "name": "স্টোর রুম (Heavy Store Room)",
        "scores": {"SW": 100, "S": 95, "W": 90, "NW": 75, "NE": 0, "NNE": 5, "E": 15, "N": 15},
        "impacts": {
            "SW": "নৈঋতে বা দক্ষিণে ভারী স্টোর — পৃথিবীতত্ত্ব সুদৃঢ় ও অর্থ সঞ্চিত হয়।",
            "NE": "ঈশানে স্টোর রুম — মাইগ্রেন, জটিলতা ও সন্তানের উন্নতিতে বাধা।",
        },
        "remedies": {
            "default": "ভারী জিনিসপত্র দক্ষিণ বা দক্ষিণ-পশ্চিমে সরান; ঈশান সম্পূর্ণ হালকা রাখুন।",
        },
        "metal_strip": None,
    },
    "family_photos": {
        "name": "পারিবারিক / পূর্বপুরুষের ছবি (Family & Ancestor Photos)",
        "scores": {"SW": 100, "W": 90, "S": 80, "N": 55, "NE": 20, "NNW": 65},
        "impacts": {
            "SW": "নৈঋতে পরিবারের বা পিতৃপুরুষের ছবি — সম্পর্ক ও পিতৃআশীর্বাদ দৃঢ় হয়।",
            "NE": "ঈশানে পূর্বপুরুষের ছবি — নতুন চিন্তা ও মানসিক স্বচ্ছতা ব্যাহত করে।",
        },
        "remedies": {
            "default": "পরিবার ও পূর্বপুরুষের ছবি দক্ষিণ-পশ্চিম দেওয়ালে রাখুন; ঈশানে কেবল দেবদেবীর ছবি রাখুন।",
        },
        "metal_strip": None,
    },
    "ac_cooler": {
        "name": "এসি / কুলার (Air Conditioner / Cooler)",
        "scores": {"NW": 95, "W": 90, "N": 85, "ENE": 85, "SE": 20, "S": 30},
        "impacts": {
            "NW": "বায়ুকোণে এসি বা কুলার — বায়ুতত্ত্বের সাথে সামঞ্জস্যপূর্ণ।",
            "SE": "অগ্নিকোণে ঠান্ডা এসি — ক্যাশ ফ্লো ও অগ্নিতত্ত্ব শীতল করে দেয়।",
        },
        "remedies": {
            "default": "এসি বা কুলার NW, W বা উত্তরে লাগান; অগ্নিকোণে এসি থাকলে লাল বাল্ব জ্বালান।",
        },
        "metal_strip": None,
    },
    "shaft": {
        "name": "শ্যাফট / ওপেন ডাক্ট (Open Shaft / Duct)",
        "scores": {"NE": 90, "NNE": 85, "E": 85, "N": 85, "ENE": 80, "SW": 5, "S": 10, "SSW": 15},
        "impacts": {
            "NE": "ঈশানে খোলা শ্যাফট — প্রাকৃতিক আলো ও বায়ুপ্রবাহ বাড়ায়।",
            "SW": "নৈঋতে শ্যাফট বা গর্ত — স্থায়িত্ব ও আর্থিক ভিত্তিতে ফাটল আনে।",
        },
        "remedies": {"default": "দক্ষিণ বা SW-তে শ্যাফট থাকলে নীচে ব্রাস/লেড স্ট্রিপ সিল ও আলো রাখুন।"},
        "metal_strip": "ব্রাস স্ট্রিপ",
    },
    "drain_pipes": {
        "name": "ড্রেন পাইপ / নর্দমা (Drain Pipes & Sewer)",
        "scores": {"SSW": 100, "NW": 90, "WNW": 90, "N": 70, "NE": 5, "SW": 5, "SE": 15},
        "impacts": {
            "SSW": "SSW বা NW-তে নর্দমা — বর্জ্য নির্গমনের সঠিক পথ।",
            "NE": "ঈশানে ড্রেন পাইপ — আরোগ্য, বুদ্ধি ও সঞ্চয়ে বাধা আনে।",
        },
        "remedies": {"default": "মেইন গেটের সামনে নর্দমা জমতে দেবেন না (সিদ্ধ সূত্র #৫৩১) এবং পাইপ SSW/NW দিকে নিন।"},
        "metal_strip": None,
    },
    "crockery": {
        "name": "ক্রকারি ও বাসনপত্র (Crockery / Pantry Units)",
        "scores": {"W": 100, "NW": 95, "SE": 85, "S": 80, "E": 65, "SSW": 15, "WNW": 25},
        "impacts": {
            "W": "পশ্চিম বা উত্তর-পশ্চিমে ক্রকারি — অন্নপূর্ণার কৃপা ও লাভ বাড়ায়।",
            "SSW": "SSW-তে বাসন বা খাদ্য — অজীর্ণতা ও অর্থনাশ ঘটাতে পারে।",
        },
        "remedies": {"default": "ক্রকারি ও শুকনো খাদ্য পশ্চিম বা NW-তে সংরক্ষণ করুন।"},
        "metal_strip": None,
    },
    "pet_place": {
        "name": "পোষ্য প্রাণীর স্থান (Pet House / Corner)",
        "scores": {"NW": 100, "W": 85, "N": 75, "E": 75, "NE": 10, "SW": 25, "SE": 25},
        "impacts": {
            "NW": "বায়ুকোণে পোষ্য প্রাণী — কুকুর/বিড়াল ইত্যাদি অনুগত ও সুস্থ থাকে।",
            "NE": "ঈশানে পোষ্য রাখা — পূজার পবিত্রতা ও স্বচ্ছতা বিঘ্নিত হয়।",
        },
        "remedies": {"default": "পোষ্য প্রাণীর ঘর উত্তর-পশ্চিমে বা পশ্চিমে রাখুন; ঈশান ও রান্নাঘর থেকে দূরে রাখুন।"},
        "metal_strip": None,
    },
    "security_room": {
        "name": "নিরাপত্তা কক্ষ / গার্ড (Security Guard Room)",
        "scores": {"NW": 100, "S": 90, "SSE": 90, "SE": 85, "W": 75, "NE": 15, "SW": 20},
        "impacts": {
            "NW": "NW বা SSE-তে গার্ড রুম — সুরক্ষা, সতর্কতা ও শৃঙ্খলা অটুট থাকে।",
            "SW": "SW-তে গার্ড রুম — অধস্তনরা মালিকের চেয়ে বেশি প্রভাবশালী হয়ে ওঠে।",
        },
        "remedies": {"default": "নিরাপত্তা কক্ষ উত্তর-পশ্চিম বা দক্ষিণ-পূর্ব গেটের পাশে রাখুন।"},
        "metal_strip": None,
    },
    "tv_music": {
        "name": "টিভি ও মিউজিক সিস্টেম (TV / Entertainment Lounge)",
        "scores": {"ENE": 100, "N": 85, "NW": 85, "SE": 80, "E": 80, "NE": 15, "SSW": 15},
        "impacts": {
            "ENE": "ENE আনন্দ জোনে টিভি — পরিবারে আনন্দ, বিনোদন ও সতেজতা বাড়ায়।",
            "NE": "ঈশানে উচ্চশব্দের টিভি — ধ্যান ও মানসিক শান্তি বিঘ্নিত করে।",
        },
        "remedies": {"default": "টিভি ও মিউজিক সিস্টেম ENE বা উত্তর-পূর্ব-উত্তর দেওয়ালে রাখুন।"},
        "metal_strip": None,
    },
    "plants": {
        "name": "ইনডোর গাছপালা (Plants & Planters)",
        "scores": {"E": 100, "N": 95, "ENE": 95, "NNE": 90, "SE": 65, "SW": 10, "W": 15, "S": 45},
        "impacts": {
            "E": "পূর্ব ও উত্তরে সবুজ গাছ — প্রাণশক্তি, সুযোগ ও সংযোগ বাড়ায়।",
            "SW": "নৈঋতে (পৃথিবীতত্ত্ব) সবুজ গাছ — চাকরী ও সম্পর্কে অস্থিরতা আনে (পৃষ্ঠা ২৭)।",
        },
        "remedies": {"default": "কাঁটাযুক্ত ক্যাকটাস ও বনসাই সরান; তুলসী/মানিপ্ল্যান্ট উত্তর ও পূর্বে রাখুন।"},
        "metal_strip": None,
    },
    "heater": {
        "name": "গিজার / রুম হিটার (Heater / Geyser)",
        "scores": {"SE": 100, "SSE": 90, "S": 85, "ESE": 80, "NE": 10, "N": 15, "NNE": 10},
        "impacts": {
            "SE": "অগ্নিকোণে হিটার/গিজার — সম্পূর্ণ অগ্নি-সম্মত।",
            "NE": "ঈশানে হিটার — মাথাব্যথা, অহেতুক দুশ্চিন্তা ও জলতত্ত্ব দহন।",
        },
        "remedies": {"default": "গিজার ও রুম হিটার দক্ষিণ-পূর্বে (SE) স্থাপন করুন।"},
        "metal_strip": None,
    },
}
ROOM_EVALUATION_RULES.update(COMMERCIAL_ROOM_RULES)

# Which spaces carry extra weight for each property type. A space not listed
# still counts, with weight 1.
PROPERTY_WEIGHTS: dict[str, dict[str, float]] = {
    "residential": {"master_bed": 1.5, "kitchen": 1.5, "puja_room": 1.25},
    "commercial": {"owner_cabin": 1.5, "accounts_cash": 1.5, "locker": 1.25, "sales_marketing": 1.25},
    "industrial": {"owner_cabin": 1.5, "machinery": 1.5, "accounts_cash": 1.25, "generator": 1.25, "finished_goods": 1.25},
}
PROPERTY_SPACES: dict[str, list[str]] = {
    "residential": ["kitchen", "master_bed", "toilet", "puja_room", "underground_water", "overhead_tank", "locker", "staircase"],
    "commercial": ["owner_cabin", "accounts_cash", "conference", "reception", "sales_marketing", "locker", "toilet",
                   "puja_room", "kitchen", "underground_water", "overhead_tank", "staircase", "generator"],
    "industrial": ["owner_cabin", "accounts_cash", "machinery", "raw_material", "finished_goods", "generator", "reception",
                   "toilet", "kitchen", "puja_room", "underground_water", "overhead_tank", "staircase", "locker"],
}

# Remedies from the catalog that answer a fault in a given space.
REMEDIES_FOR_SPACE: dict[str, list[int]] = {
    "kitchen": [1], "master_bed": [8], "toilet": [9], "puja_room": [7], "underground_water": [9],
    "overhead_tank": [7], "locker": [2, 6], "staircase": [7], "owner_cabin": [8], "accounts_cash": [2, 1],
    "conference": [5], "reception": [5], "sales_marketing": [6, 4], "machinery": [1], "raw_material": [6],
    "finished_goods": [6, 4], "generator": [1], "living_room": [5, 4], "dining": [5, 2],
    "children_bed": [6, 8], "guest_bed": [8], "bathroom": [9],
    "dustbin": [9], "washing_machine": [9], "study_room": [6], "septic_tank": [9], "inverter": [1],
    "mirror": [4, 2], "medicine_box": [7], "bar": [5], "aquarium": [4, 1], "shoe_rack": [7],
    "servant_room": [8], "store_room": [7], "family_photos": [8], "ac_cooler": [1],
    "shaft": [4], "drain_pipes": [9], "crockery": [6], "pet_place": [8], "security_room": [8],
    "tv_music": [5], "plants": [4, 5], "heater": [1],
}


# ---------------------------------------------------------------------------
# Master Vastu Audit Evaluation Function
# ---------------------------------------------------------------------------

def perform_vastu_audit(
    main_entrance_degree: float,
    placements: dict[str, str],
    property_type: str = "residential",
    language: str = "bn",
    cuts: list[str] | None = None,
    centre_open: bool | None = None,
    extensions: list[str] | None = None,
    focus_goal: str | None = None,
    zone_colors: dict[str, str] | None = None,
    plot_shape: str | None = None,
    plot_slope: str | None = None,
) -> VastuAuditResponse:
    """360° Vastu audit: entrance pada, room placements, 100-point plan report and remedies (see `vastu_audit`)."""
    from app.services.astrology import vastu_audit

    return vastu_audit.perform_audit(
        main_entrance_degree,
        placements,
        property_type,
        language,
        cuts,
        centre_open,
        extensions,
        focus_goal,
        zone_colors,
        plot_shape,
        plot_slope,
    )


# ---------------------------------------------------------------------------
# Classical Ayadi Shadvarga Vedic Engine (Aaya Prakarana)
# ---------------------------------------------------------------------------
def calculate_ayadi_shadvarga(
    length: float,
    width: float,
    unit: str = "feet",
    language: str = "bn",
    owner_nakshatra: int | None = None,
) -> AyadiCalculationResponse:
    """Ayadi Shadvarga / Nava Varga from the client's *Essentials of Vastu* (see `vastu_ayadi`)."""
    return vastu_ayadi.calculate(length, width, unit, language, owner_nakshatra)


# ---------------------------------------------------------------------------
# Medical & Organ Vastu Diagnostics Catalog
# ---------------------------------------------------------------------------
MEDICAL_VASTU_CATALOG: list[MedicalVastuItem] = [
    MedicalVastuItem(
        ailment_id="depression_sorrow",
        name_bn="বিষণ্নতা, মানসিক অবসাদ ও একাকীত্ব",
        name_en="Depression, Anxiety & Emotional Grief",
        affected_zone="WNW",
        affected_element="Space/Metal (আকাশ ও ধাতু)",
        body_organ_bn="থাইরয়েড ও গ্ল্যান্ডুলার নিঃসরণ",
        dosha="Vata (বায়ু)",
        root_cause_bn="WNW (পশ্চিম-উত্তর-পশ্চিম) জোনে টয়লেট, ডাস্টবিন, ভারী জিনিস বা লাল রঙের অ্যান্টি-কালার উপস্থিতি।",
        remedy_bn="WNW কোণে হালকা হলুদ বা অফ-হোয়াইট রঙ ব্যবহার করুন। টয়লেট থাকলে ব্রাস বা অ্যালুমিনিয়াম স্ট্রিপ মেঝের খাঁজে বসিয়ে লক করুন।"
    ),
    MedicalVastuItem(
        ailment_id="insomnia_overthinking",
        name_bn="অনিদ্রা, অতিরিক্ত চিন্তা ও অস্থিরতা",
        name_en="Insomnia, Restlessness & Overthinking",
        affected_zone="NE / ESE",
        affected_element="Water & Air (জল ও বায়ু)",
        body_organ_bn="মস্তিষ্ক, স্নায়ুতন্ত্র ও পিনিয়াল গ্ল্যান্ড",
        dosha="Vata-Kapha",
        root_cause_bn="ঈশান কোণে (NE) রান্নাঘর (অগ্নি), লাল/গোলাপী রঙ অথবা ESE জোনে বেডরুম স্থাপন।",
        remedy_bn="ঈশানে নীল রঙের গ্লাস বা স্ফটিক বল ঝুলিয়ে রাখুন এবং রান্নাঘরের বার্নারের নিচে সবুজ মার্বেল স্ল্যাব স্থাপন করুন।"
    ),
    MedicalVastuItem(
        ailment_id="heart_high_bp",
        name_bn="হৃদরোগ, বুক ধড়ফড় ও উচ্চ রক্তচাপ",
        name_en="Heart Palpitations & High Blood Pressure",
        affected_zone="South / SSW",
        affected_element="Fire & Earth (অগ্নি ও পৃথিবী)",
        body_organ_bn="হৃদযন্ত্র ও রক্ত সংবহনতন্ত্র",
        dosha="Pitta (পিত্ত)",
        root_cause_bn="দক্ষিণ বা দক্ষিণ-দক্ষিণ-পশ্চিমে (SSW) জলের উপস্থিতি, বোরওয়েল, নীল রঙ অথবা কাটা কোণ।",
        remedy_bn="দক্ষিণে লাল/গোলাপী রঙ রাখুন ও ৯টি লাল মোমবাতি বা লাল জিরো বাল্ব ব্যবহার করুন। টয়লেটে কপার স্ট্রিপ ব্যবহার করুন।"
    ),
    MedicalVastuItem(
        ailment_id="liver_jaundice_digestion",
        name_bn="ফ্যাটি লিভার, জন্ডিস ও হজমের সমস্যা",
        name_en="Fatty Liver, Jaundice & Indigestion",
        affected_zone="East / ESE",
        affected_element="Air/Wood (বায়ু ও কাঠ)",
        body_organ_bn="যকৃৎ (Liver) ও পিত্তথলি (Gall Bladder)",
        dosha="Pitta",
        root_cause_bn="পূর্ব দিকে টয়লেট, বাথরুম বা বন্ধ অন্ধকার পরিবেশ যা সূর্যের প্রাণশক্তিকে ব্লক করে।",
        remedy_bn="পূর্বে সবুজ সতেজ গাছপালা রাখুন এবং দেওয়ালের পূর্ব দিকে ১২ ইঞ্চি পিতলের সূর্যমূর্তি স্থাপন করুন।"
    ),
    MedicalVastuItem(
        ailment_id="kidney_urinary",
        name_bn="কিডনির সমস্যা ও মূত্রনালীর ইনফেকশন",
        name_en="Kidney Stones & Urinary Incontinence",
        affected_zone="North / NNW",
        affected_element="Water (জল)",
        body_organ_bn="বৃক্ক (Kidneys) ও মূত্রাশয় (Bladder)",
        dosha="Kapha (কফ)",
        root_cause_bn="উত্তরে আগুনের উপস্থিতি (রান্নাঘর), অতিরিক্ত লাল রঙ অথবা উত্তর দিক ব্লক থাকা।",
        remedy_bn="উত্তর দিকে নীল পাপোশ, মানিপ্ল্যান্ট ও পিতলের কুবের মূর্তি রাখুন। রান্নার ওভেনের নিচে সবুজ স্ল্যাব দিন।"
    ),
    MedicalVastuItem(
        ailment_id="infertility_reproductive",
        name_bn="প্রজনন সমস্যা ও সন্তানধারণে বিলম্ব",
        name_en="Infertility & Reproductive Health",
        affected_zone="SW / SE",
        affected_element="Earth & Fire (পৃথিবী ও অগ্নি)",
        body_organ_bn="জরায়ু ও প্রজননতন্ত্র",
        dosha="Kapha-Pitta",
        root_cause_bn="দক্ষিণ-পশ্চিমে (SW) টয়লেট, আন্ডারগ্রাউন্ড ওয়াটার বা দক্ষিণ-পূর্বে (SE) রান্নাঘরের অনুপস্থিতি।",
        remedy_bn="SW-তে হলুদ পাথর, পিতলের স্বস্তিক ও ৪ মিমি ব্রাস স্ট্রিপ সিল করুন। SE-তে ১৫ ওয়াট লাল বাল্ব জ্বালান।"
    ),
    MedicalVastuItem(
        ailment_id="diabetes_pancreas",
        name_bn="ডায়াবেটিস ও অগ্ন্যাশয়ের সমস্যা",
        name_en="Diabetes & Pancreas Complications",
        affected_zone="ESE",
        affected_element="Air/Wood (বায়ু)",
        body_organ_bn="অগ্ন্যাশয় (Pancreas)",
        dosha="Pitta",
        root_cause_bn="ESE জোনে জলতত্ত্ব বা অতিরিক্ত বিশৃঙ্খলা, যা মানসিক মন্থন ও হরমোন নিঃসরণে বিশৃঙ্খলা আনে।",
        remedy_bn="ESE জোন পরিষ্কার পরিচ্ছন্ন রাখুন এবং স্টেইনলেস স্টিল স্ট্রিপ ও হালকা বাদামী রঙ ব্যবহার করুন।"
    ),
    MedicalVastuItem(
        ailment_id="lungs_asthma",
        name_bn="শ্বাসকষ্ট, হাঁপানি ও ফুসফুসের রোগ",
        name_en="Asthma, Bronchitis & Respiratory Disorders",
        affected_zone="West / WSW",
        affected_element="Space/Metal (আকাশ)",
        body_organ_bn="ফুসফুস (Lungs) ও শ্বাসতন্ত্র",
        dosha="Vata",
        root_cause_bn="পশ্চিম দিকে অতিরিক্ত সবুজ রঙ বা অগ্নির উপস্থিতি, যা মেটাল এলিমেন্টকে দহন করে।",
        remedy_bn="পশ্চিমে সাদা বা রূপালী রঙ করুন এবং গোলাকার সাদা ধাতব ফ্রেমের ছবি ও ধাতব উইন্ডচাইম স্থাপন করুন।"
    ),
    MedicalVastuItem(
        ailment_id="low_immunity_fatigue",
        name_bn="রোগ প্রতিরোধ ক্ষমতা হ্রাস ও দীর্ঘস্থায়ী ক্লান্তি",
        name_en="Low Immunity & Chronic Fatigue",
        affected_zone="NNE",
        affected_element="Water (জল)",
        body_organ_bn="ইমিউন সিস্টেম ও লিম্ফ্যাটিক গ্ল্যান্ডস",
        dosha="Kapha",
        root_cause_bn="NNE (উত্তর-উত্তর-পূর্ব) জোনে টয়লেট, ইনভার্টার, ডাস্টবিন বা অতিরিক্ত আবর্জনা।",
        remedy_bn="NNE জোনে পরিবারের যাবতীয় নিত্যদিনের ওষুধ সংরক্ষণ করুন এবং খাঁটি তুলসী পাতা ও জলের পাত্র রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="financial_drain_debts",
        name_bn="আটকে থাকা টাকা, দেনা ও আকস্মিক আর্থিক ক্ষতি",
        name_en="Severe Cashflow Blockage & Growing Debts",
        affected_zone="SE / SSW",
        affected_element="Fire & Earth (অগ্নি ও অপচয়)",
        body_organ_bn="অর্থের তারল্য ও শক্তি সঞ্চয়",
        dosha="Pitta",
        root_cause_bn="দক্ষিণ-পূর্বে (SE) টয়লেট বা আন্ডারগ্রাউন্ড ওয়াটার থাকা, যা নগদ টাকার প্রবাহ ভস্মীভূত করে।",
        remedy_bn="SE জোনে একটি ১৫ ওয়াটের জিরো লাল বাল্ব ২৪ ঘণ্টা জ্বালিয়ে রাখুন ও তামার স্ট্রিপ দিয়ে কমোড বিচ্ছিন্ন করুন।"
    ),
    MedicalVastuItem(
        ailment_id="marital_conflict",
        name_bn="দাম্পত্য কলহ ও বিবাহ বিচ্ছেদের আশঙ্কা",
        name_en="Marital Conflict & Relational Discord",
        affected_zone="SW / ESE",
        affected_element="Earth & Air (স্থায়িত্ব ও মন্থন)",
        body_organ_bn="পারিবারিক বন্ধন ও আবেগীয় সমতা",
        dosha="Kapha-Pitta",
        root_cause_bn="দক্ষিণ-পশ্চিমে (SW) আয়না, ওয়াশিং মেশিন বা কাটা কোণ থাকা।",
        remedy_bn="SW বেডরুমে হলুদ চাদর ব্যবহার করুন এবং একজোড়া লাভ বার্ডসের মূর্তি বা গোলাপী কোয়ার্টজ ক্রিস্টাল স্থাপন করুন।"
    ),
    # Additional clinical Organ x Zone pathologies from client's 115-page a0df3a72402320df.txt & Medical Manual
    MedicalVastuItem(
        ailment_id="pericardium_emotional_heat",
        name_bn="হৃদয়ের আবরণী (Pericardium), ক্রোধ ও মানসিক অস্থিরতা",
        name_en="Pericardium Swelling, Anger & Lack of Joy",
        affected_zone="NE",
        affected_element="Water (জল ও প্রাণশক্তি)",
        body_organ_bn="হৃদয়ের আবরণী (Pericardium)",
        dosha="Pitta-Vata",
        root_cause_bn="উত্তর-পূর্ব (NE) জোনে জলের স্থবিরতা, অতিরিক্ত সবুজ রঙ বা টয়লেট/সেপটিক ট্যাংক।",
        remedy_bn="ঈশান কোণ হালকা ও পবিত্র রাখুন, সবুজ ভারী বস্তু সরিয়ে অফ-হোয়াইট ও হালকা নীল রঙ ব্যবহার করুন।"
    ),
    MedicalVastuItem(
        ailment_id="circulation_vayu_imbalance",
        name_bn="রক্ত সঞ্চালন দুর্বলতা ও হাত-পা ঘামা/ঠান্ডা হওয়া",
        name_en="Poor Blood Circulation & Vayu Imbalance",
        affected_zone="ENE / East",
        affected_element="Air/Wood (বায়ু)",
        body_organ_bn="রক্ত সঞ্চালন ও প্রাণ-উদান-সমান বায়ু",
        dosha="Vata (বায়ু)",
        root_cause_bn="পূর্ব বা পূর্ব-উত্তর-পূর্ব (ENE) জোনে স্টোর রুম, জেনারেটর বা ছাদে জলের ট্যাংক।",
        remedy_bn="ENE ও পূর্ব জোন জঞ্জালমুক্ত ও বায়ুচলাচলযোগ্য রাখুন; সবুজ গাছ ও তামার সূর্য লাগান।"
    ),
    MedicalVastuItem(
        ailment_id="gall_bladder_stones",
        name_bn="পিত্তথলির পাথর, প্রদাহ ও পিত্তবিকার",
        name_en="Gall Bladder Stones & Swelling",
        affected_zone="ESE / SE",
        affected_element="Fire & Air (অগ্নি ও বায়ু)",
        body_organ_bn="পিত্তথলি (Gall Bladder)",
        dosha="Pitta (পিত্ত)",
        root_cause_bn="ESE জোনে ওভারহেড ট্যাংক বা বার্নার এবং দক্ষিণ-পূর্ব (SE) জোনে স্টোর ও ডাস্টবিন থাকা।",
        remedy_bn="ESE জোনে ভারী স্টোরেজ সরিয়ে ফেলুন এবং রান্নাঘরে তামার ত্রিকোণ হেলিক্স স্থাপন করুন।"
    ),
    MedicalVastuItem(
        ailment_id="spleen_anemia_bleeding",
        name_bn="প্লীহা (Spleen) বৃদ্ধি, রক্তাল্পতা ও দুর্বলতা",
        name_en="Spleen Enlargement, Anemia & Low Hemoglobin",
        affected_zone="SSE / South",
        affected_element="Fire (অগ্নি)",
        body_organ_bn="প্লীহা ও রক্তকণিকা",
        dosha="Pitta-Kapha",
        root_cause_bn="দক্ষিণ-দক্ষিণ-পূর্ব (SSE) কাটা থাকা, খালি গর্ত, লোহার ভারী স্তূপ বা জলের বোরিং।",
        remedy_bn="SSE জোনে লাল বা কমলা শক্তির রঙ এবং তামার পিরামিড স্থাপন করুন; লোহার জঞ্জাল সরান।"
    ),
    MedicalVastuItem(
        ailment_id="stomach_acidity_ulcer",
        name_bn="গ্যাস, অ্যাসিডিটি, আলসার ও পেট ব্যথা",
        name_en="Hyper Acidity, Peptic Ulcer & Poor Absorption",
        affected_zone="East / South / SSW",
        affected_element="Fire & Earth (অগ্নি ও পৃথিবী)",
        body_organ_bn="পাকস্থলী (Stomach)",
        dosha="Pitta (পিত্ত)",
        root_cause_bn="পূর্ব দিকে রান্নাঘর, দক্ষিণ-পশ্চিমে/SSW-তে খাবার ঘর বা বোরিং ও নীল রঙ।",
        remedy_bn="পূর্বের চুল্লির নিচে সবুজ মার্বেল রাখুন এবং দক্ষিণ/SSW জোন শুষ্ক ও ভারী রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="colon_piles_constipation",
        name_bn="কোষ্ঠকাঠিন্য, অর্শ (Piles) ও বৃহদন্ত্রের সমস্যা",
        name_en="Chronic Constipation, Piles & Colon Disorder",
        affected_zone="West / WNW",
        affected_element="Space/Metal (আকাশ ও ধাতু)",
        body_organ_bn="বৃহদন্ত্র (Colon & Rectum)",
        dosha="Vata (বায়ু)",
        root_cause_bn="পশ্চিম বা WNW জোনে রান্নাঘরের আগুন, হিটার, ড্রেন পাইপ বা সেপটিক ট্যাংক।",
        remedy_bn="পশ্চিমে আগুন সরাতে না পারলে চুল্লির নিচে হলুদ জেসালমের পাথর ও WNW-তে অ্যালুমিনিয়াম স্ট্রিপ ব্যবহার করুন।"
    ),
    MedicalVastuItem(
        ailment_id="small_intestine_malabsorption",
        name_bn="ক্ষুদ্রান্ত্রের দুর্বলতা ও চর্বি হজমে সমস্যা",
        name_en="Small Intestine Obstruction & Fat Malabsorption",
        affected_zone="WNW / NW",
        affected_element="Air & Space (বায়ু ও আকাশ)",
        body_organ_bn="ক্ষুদ্রান্ত্র (Small Intestine)",
        dosha="Vata-Kapha",
        root_cause_bn="উত্তর-পশ্চিম (NW) বা WNW-তে সেপটিক ট্যাংক, বেসমেন্ট, বর্ধিত ছাদ বা প্যান্ট্রি।",
        remedy_bn="NW জোন সাদা ও হালকা রাখুন এবং ব্রাস/আয়রন স্ট্রিপ দিয়ে ভারসাম্য বজায় রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="migraine_headache_ne",
        name_bn="মাইগ্রেন, মাথাব্যথা ও স্নায়বিক চাপ",
        name_en="Migraine, Headaches & Neural Stress",
        affected_zone="NE",
        affected_element="Water/Ether (জল ও আকাশ)",
        body_organ_bn="মস্তিষ্ক ও শিরঃস্নায়ু",
        dosha="Pitta-Vata",
        root_cause_bn="ঈশান (NE) কোণে ভারী স্টোর, লাল রঙ বা ইনভার্টার ও তাপ সৃষ্টিকারী যন্ত্র।",
        remedy_bn="ঈশান কোণ সম্পূর্ণ ভারমুক্ত করে কাচের পাত্রে পরিষ্কার জল ও কর্পূর রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="joints_arthritis_legs",
        name_bn="হাঁটু, কোমর ও জয়েন্টের বাতব্যথা",
        name_en="Arthritis, Knee & Lower Back Joint Pain",
        affected_zone="SW / W",
        affected_element="Earth (পৃথিবী)",
        body_organ_bn="হাড়, জয়েন্ট ও মেরুদণ্ড",
        dosha="Vata (বায়ু)",
        root_cause_bn="নৈঋত (SW) জোনে টয়লেট, আন্ডারগ্রাউন্ড ট্যাংক, খানাখন্দ বা নীল রঙ।",
        remedy_bn="SW-তে ৪ মিমি লেড (সিসা) বা ব্রাস স্ট্রিপ বসান এবং হলুদ রঙের পাহাড়ের ছবি লাগান।"
    ),
    MedicalVastuItem(
        ailment_id="thyroid_ent_throat",
        name_bn="থাইরয়েড, গলাব্যথা ও নাক-কান-গলা (ENT) সমস্যা",
        name_en="Thyroid & ENT (Throat, Mucus & Voice)",
        affected_zone="WNW / ENE",
        affected_element="Space & Air (আকাশ ও বায়ু)",
        body_organ_bn="থাইরয়েড গ্রন্থি ও গলনালী",
        dosha="Kapha-Vata",
        root_cause_bn="WNW জোনে লাল রঙ বা ENE-তে টয়লেট ও বদ্ধ স্যাঁতসেঁতে পরিবেশ।",
        remedy_bn="WNW থেকে লাল রঙ সরিয়ে সাদা/হলুদ রাখুন এবং ENE জোন আলোকময় ও পরিষ্কার রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="fatigue_blue_se",
        name_bn="চরম ক্লান্তি, শক্তির অভাব ও অবসন্নতা (SE জলদোষ)",
        name_en="Chronic Fatigue & Low Energy (Blue/Water in SE)",
        affected_zone="SE",
        affected_element="Fire (অগ্নি)",
        body_organ_bn="অ্যাড্রেনাল গ্রন্থি ও বিপাকীয় শক্তি",
        dosha="Kapha-Pitta",
        root_cause_bn="১০০০+ মেডিকেল বাস্তু টিপস (#৬): দক্ষিণ-পূর্বে নীল বা কালো রঙ অথবা জলতত্ত্ব থাকা।",
        remedy_bn="SE জোন থেকে নীল/কালো রঙ সরিয়ে ফেলুন এবং ১৫ ওয়াটের লাল বাল্ব জ্বালান।"
    ),
    MedicalVastuItem(
        ailment_id="conceiving_ene_toilet",
        name_bn="সন্তানধারণে বিলম্ব ও গর্ভধারণ জটিলতা (ENE দোষ)",
        name_en="Conceiving Issues & Fertility Delay (ENE Toilet)",
        affected_zone="ENE",
        affected_element="Air & Water (বায়ু ও জল)",
        body_organ_bn="প্রজনন ও গর্ভধারণ শক্তি",
        dosha="Vata-Kapha",
        root_cause_bn="১০০০+ মেডিকেল বাস্তু টিপস (#৫): পূর্ব-উত্তর-পূর্ব (ENE) জোনে টয়লেট বা বদ্ধ স্টোর থাকা।",
        remedy_bn="ENE টয়লেটে সবুজ রঙের ফ্লোর স্ট্রিপ/টেপ দিয়ে জোনটি ব্যালেন্স করুন এবং তাজা ফুল রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="bladder_nnw_control",
        name_bn="অনিয়ন্ত্রিত মূত্রত্যাগ ও মূত্রাশয়ের দুর্বলতা",
        name_en="Bladder Weakness & Uncontrolled Urination",
        affected_zone="NNW / N",
        affected_element="Water (জল)",
        body_organ_bn="মূত্রাশয় (Bladder)",
        dosha="Vata-Kapha",
        root_cause_bn="ক্লায়েন্ট টেবিল (a0df3a72): NNW জোনে টয়লেট, ডাস্টবিন বা অগ্নিক্রিয়া থাকা।",
        remedy_bn="NNW জোনে অ্যালুমিনিয়াম বা স্টিল স্ট্রিপ ব্যবহার করুন এবং লাল রঙ এড়িয়ে চলুন।"
    ),
    MedicalVastuItem(
        ailment_id="eye_vision_east",
        name_bn="দৃষ্টিশক্তি হ্রাস ও চোখের সংক্রমণ",
        name_en="Eye Strain, Weak Vision & Kana Vedha",
        affected_zone="East / ENE",
        affected_element="Air/Wood & Sun (বায়ু ও সূর্য)",
        body_organ_bn="চক্ষু ও অপটিক নার্ভ",
        dosha="Pitta",
        root_cause_bn="পূর্ব দিকে অন্ধকার, মূল দরজার দু-পাশে জানালাবিহীনতা বা অসমান জানালা (Kana Vedha)।",
        remedy_bn="পূর্ব দিক সূর্যালোকে উন্মুক্ত রাখুন এবং পূর্ব দেওয়ালে ১২ ইঞ্চি পিতলের সূর্য স্থাপন করুন।"
    ),
    MedicalVastuItem(
        ailment_id="sse_water_rbc_drop",
        name_bn="লোহিত রক্তকণিকা (RBC/Hb) কমে যাওয়া ও আত্মবিশ্বাস হ্রাস",
        name_en="Low RBC / Hemoglobin Drop & Loss of Confidence",
        affected_zone="SSE",
        affected_element="Fire (অগ্নি)",
        body_organ_bn="রক্তকণিকা ও অস্থিমজ্জা",
        dosha="Pitta-Kapha",
        root_cause_bn="১০০০+ মেডিকেল বাস্তু টিপস (#১১): দক্ষিণ-দক্ষিণ-পূর্বে (SSE) স্টোর, বাথরুম, টয়লেট বা জলতত্ত্ব।",
        remedy_bn="SSE জোন থেকে জলতত্ত্ব ও স্টোর সরান এবং তামার স্ট্রিপ দিয়ে টয়লেট সিল করুন।"
    ),
    # 16 Additional granular Organ x Zone rows completing all 42+ clinical matrix entries
    MedicalVastuItem(
        ailment_id="heart_sw_fear",
        name_bn="হৃৎস্পন্দন বৃদ্ধি, ভয়, রাগ ও ঈর্ষা (SW হৃদয় দোষ)",
        name_en="Heart Tachycardia, Fear & Jealousy (SW Defect)",
        affected_zone="SW",
        affected_element="Earth (পৃথিবী)",
        body_organ_bn="হৃদযন্ত্র (Heart SW)",
        dosha="Pitta-Vata",
        root_cause_bn="দক্ষিণ-পশ্চিম (SW) জোনে গর্ত, বোরিং বা ভাঙা ছাদ থাকা।",
        remedy_bn="SW-তে লেড/ব্রাস স্ট্রিপ সিল ও ভারী হলুদ পাহাড়ের ছবি রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="heart_ssw_bradycardia",
        name_bn="ধীর হৃদগতি ও উচ্চ কোলেস্টেরল (SSW হৃদয় দোষ)",
        name_en="Low Heart Rate, Heart Enlargement & High Cholesterol",
        affected_zone="SSW",
        affected_element="Earth (পৃথিবী)",
        body_organ_bn="হৃদযন্ত্র ও ধমনী (Heart SSW)",
        dosha="Kapha",
        root_cause_bn="দক্ষিণ-দক্ষিণ-পশ্চিমে (SSW) বেডরুম, পূজা ঘর বা ডাইনিং স্থাপন।",
        remedy_bn="SSW থেকে শোবার ঘর বা পূজা ঘর সরিয়ে হলুদ বা মাটির রঙ রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="lung_wsw_bleeding",
        name_bn="ফুসফুসে ফোলা ও কাশির সাথে রক্তপাত (WSW দোষ)",
        name_en="Lung Inflammation & Bleeding Cough (WSW Defect)",
        affected_zone="WSW",
        affected_element="Space/Metal (আকাশ)",
        body_organ_bn="ফুসফুস (Lungs WSW)",
        dosha="Pitta-Kapha",
        root_cause_bn="WSW জোনে আগুনের বার্নার, হিটার বা লাল রঙ থাকা।",
        remedy_bn="WSW থেকে হিটার সরিয়ে হলুদ জেসালমের পাথর রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="lung_west_dry_cough",
        name_bn="শুকনো কাশি ও শ্বাসকষ্ট (West ফুসফুস)",
        name_en="Chronic Dry Cough & Breathing Difficulty (West)",
        affected_zone="West",
        affected_element="Space/Metal (আকাশ)",
        body_organ_bn="ফুসফুস (Lungs West)",
        dosha="Vata",
        root_cause_bn="পশ্চিমে সবুজ গাছপালা বা অগ্নির তাপ থাকা।",
        remedy_bn="পশ্চিম জোন সাদা ও ধাতব রাখুন; ৭-রড ধাতব উইন্ডচাইম লাগান।"
    ),
    MedicalVastuItem(
        ailment_id="colon_wnw_fissure",
        name_bn="মলদ্বারে ফিশার, ফিস্টুলা ও পলিপস (WNW কোলন)",
        name_en="Fistula, Fissure & Rectal Inflammation (WNW Colon)",
        affected_zone="WNW",
        affected_element="Space & Air (আকাশ ও বায়ু)",
        body_organ_bn="বৃহদন্ত্র (Colon WNW)",
        dosha="Vata-Pitta",
        root_cause_bn="WNW জোনে রান্নাঘর, লাল রঙ বা ড্রেন পাইপ আটকে থাকা।",
        remedy_bn="WNW থেকে লাল রঙ সরিয়ে অফ-হোয়াইট ও অ্যালুমিনিয়াম স্ট্রিপ দিন।"
    ),
    MedicalVastuItem(
        ailment_id="small_intestine_nw_fat",
        name_bn="ফ্যাট হজম না হওয়া ও কালো মল (NW ক্ষুদ্রান্ত্র)",
        name_en="Fat Indigestion & Bleeding Gut (NW Small Intestine)",
        affected_zone="NW",
        affected_element="Air (বায়ু)",
        body_organ_bn="ক্ষুদ্রান্ত্র (Small Intestine NW)",
        dosha="Pitta-Vata",
        root_cause_bn="NW জোনে প্যান্ট্রি/রান্না বা বেসমেন্ট ও সেপটিক দোষ।",
        remedy_bn="NW জোন পরিষ্কার সাদা ও রূপালী ধাতব জিনিসে ভারসাম্য করুন।"
    ),
    MedicalVastuItem(
        ailment_id="kidney_n_stone",
        name_bn="কিডনিতে পাথর ও তীব্র ব্যথা (North কিডনি)",
        name_en="Renal Calculi / Kidney Stones & Swelling (North)",
        affected_zone="North",
        affected_element="Water (জল)",
        body_organ_bn="বৃক্ক (Kidney North)",
        dosha="Kapha",
        root_cause_bn="উত্তর দিকে রান্নাঘর, হিটার বা লাল/কমলা রঙের আধিক্য।",
        remedy_bn="উত্তরে নীল রঙ ও জলতত্ত্ব সক্রিয় করুন এবং চুল্লির নিচে সবুজ পাথর দিন।"
    ),
    MedicalVastuItem(
        ailment_id="kidney_nne_failure",
        name_bn="স্বল্প মূত্রত্যাগ ও ডায়াবেটিক কিডনি ঝুঁকি (NNE কিডনি)",
        name_en="Scanty Urination & Kidney Weakness (NNE Defect)",
        affected_zone="NNE",
        affected_element="Water (জল)",
        body_organ_bn="বৃক্ক (Kidney NNE)",
        dosha="Kapha-Pitta",
        root_cause_bn="NNE-তে জেনারেটর, ইনভার্টার বা অতিরিক্ত ছাদের ওজন।",
        remedy_bn="NNE জোন হালকা ও পরিচ্ছন্ন রাখুন এবং ওষুধ সেখানে রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="liver_east_obesity",
        name_bn="স্থূলতা, উচ্চ বিপি ও হরমোনাল দুর্বলতা (East লিভার)",
        name_en="Obesity, High BP & Low Enzymes (East Liver)",
        affected_zone="East",
        affected_element="Air/Wood (বায়ু)",
        body_organ_bn="যকৃৎ (Liver East)",
        dosha="Pitta-Kapha",
        root_cause_bn="পূর্ব দিকে ওভারহেড ট্যাংক, ভারী স্টোর বা বদ্ধ অন্ধকার।",
        remedy_bn="পূর্ব দিক সূর্যালোকিত রাখুন ও তামার সূর্য স্থাপন করুন।"
    ),
    MedicalVastuItem(
        ailment_id="stomach_ssw_ulcer",
        name_bn="পাকস্থলীতে ঘা, ফোলা ও পুষ্টি শোষণ হ্রাস (SSW)",
        name_en="Stomach Ulcer & Nutrient Malabsorption (SSW)",
        affected_zone="SSW",
        affected_element="Earth (পৃথিবী)",
        body_organ_bn="পাকস্থলী (Stomach SSW)",
        dosha="Pitta-Vata",
        root_cause_bn="SSW জোনে খাবার রাখা, রান্না বা জলের বোরিং।",
        remedy_bn="SSW থেকে ডাইনিং বা খাবার সরিয়ে SSW শুষ্ক রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="spleen_s_swelling",
        name_bn="সমগ্র শরীরে ফোলাভাব ও প্লীহা বৃদ্ধি (South)",
        name_en="Full Body Edema & Enlarged Spleen (South)",
        affected_zone="South",
        affected_element="Fire (অগ্নি)",
        body_organ_bn="প্লীহা (Spleen South)",
        dosha="Kapha-Pitta",
        root_cause_bn="দক্ষিণ দিকে আন্ডারগ্রাউন্ড জলের ট্যাংক বা নীল রঙ।",
        remedy_bn="দক্ষিণে জলের প্রভাব কপার স্ট্রিপ ও লাল রঙে ব্যালেন্স করুন।"
    ),
    MedicalVastuItem(
        ailment_id="gall_bladder_se_stones",
        name_bn="পিত্তথলিতে পাথর ও অপাচ্যতা (SE)",
        name_en="Gall Bladder Enlargement & Calculi (SE)",
        affected_zone="SE",
        affected_element="Fire (অগ্নি)",
        body_organ_bn="পিত্তথলি (Gall Bladder SE)",
        dosha="Pitta",
        root_cause_bn="SE জোনে স্টোর রুম, ডাস্টবিন বা বোরিং থাকা।",
        remedy_bn="SE-তে তামার ত্রিকোণ ও ১৫ ওয়াটের লাল বাল্ব জ্বালান।"
    ),
    MedicalVastuItem(
        ailment_id="pericardium_water_accumulation",
        name_bn="বুকে জল জমা ও সম্পর্কের অভাববোধ (NE)",
        name_en="Fluid Retention & Emotional Coldness (NE)",
        affected_zone="NE",
        affected_element="Water (জল)",
        body_organ_bn="হৃদয়ের আবরণী ও ফুসফুস ঝিল্লি",
        dosha="Kapha",
        root_cause_bn="ঈশানে বর্ধিত ভারী ছাদ বা জলের ট্যাংক।",
        remedy_bn="ঈশানের ছাদ হালকা ও পরিষ্কার রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="circulation_cold_feet",
        name_bn="হাত-পা ঠান্ডা ও ঘর্মাক্ত তালু (ENE/East বায়ু)",
        name_en="Cold Palms/Feet & Pale Urine (ENE/East Vayu)",
        affected_zone="ENE",
        affected_element="Air (বায়ু)",
        body_organ_bn="পেরিফেরাল রক্ত সঞ্চালন",
        dosha="Vata",
        root_cause_bn="ENE-তে ডাস্টবিন, বার বা অগ্নি থাকা।",
        remedy_bn="ENE-তে সতেজ সবুজ গাছপালা ও হালকা বায়ুচলাচল রাখুন।"
    ),
    MedicalVastuItem(
        ailment_id="throat_mucus_appendicitis",
        name_bn="পায়ুদ্বারে রক্ত, শ্লেষ্মা ও অ্যাপেনডিসাইটিস (W/WNW)",
        name_en="Appendicitis, Worms & Mucus Stools (Colon Zone)",
        affected_zone="West / WNW",
        affected_element="Space (আকাশ)",
        body_organ_bn="অ্যাপেন্ডিক্স ও ক্ষুদ্রান্ত্র-বৃহদন্ত্র সংযোগ",
        dosha="Kapha-Vata",
        root_cause_bn="পশ্চিম ও WNW-তে হিটার বা ড্রেন আটকে থাকা।",
        remedy_bn="পশ্চিম জোন পরিষ্কার রেখে ব্রাস/স্টিল স্ট্রিপ লাগান।"
    ),
    MedicalVastuItem(
        ailment_id="skin_allergy_ene",
        name_bn="ত্বকের এলার্জি, র‍্যাশ ও ফাঙ্গাল সমস্যা (ENE/SE)",
        name_en="Skin Allergies, Eczema & Rashes (ENE/SE)",
        affected_zone="ENE / SE",
        affected_element="Air & Fire (বায়ু ও অগ্নি)",
        body_organ_bn="ত্বক ও লসিকা তন্ত্র",
        dosha="Pitta-Kapha",
        root_cause_bn="ENE বা SE জোনে স্যাঁতসেঁতে ড্যাম্প বা টয়লেট দোষ।",
        remedy_bn="ড্যাম্প দেওয়াল শুকনো রাখুন ও সঠিক মেটাল স্ট্রিপ ব্যবহার করুন।"
    ),
]


def get_medical_vastu_catalog() -> list[MedicalVastuItem]:
    """Returns the comprehensive Medical Vastu diagnostic catalog."""
    return MEDICAL_VASTU_CATALOG


# ---------------------------------------------------------------------------
# Astro-Vastu Synergy Engine
# ---------------------------------------------------------------------------
ASTROVASTU_RULES: list[AstroVastuRule] = [
    AstroVastuRule(
        planet_id="sun",
        planet_name_bn="রবি (Sun)",
        governing_direction="East (পূর্ব দিক)",
        element="Fire/Air (অগ্নি ও বায়ু)",
        importance_during_dasha_bn="সূর্যের মহাদশায় পদোন্নতি, সরকারি সাহায্য, আত্মমর্যাদা ও পিতা-পুত্রের সম্পর্ক বজায় রাখতে পূর্ব দিক সক্রিয় রাখা বাধ্যতামূলক।",
        critical_dos_bn=["পূর্ব দেওয়ালে ১২ ইঞ্চি পিতলের সূর্য টাঙান", "পূর্ব দিক সবসময় খোলা ও আলোকময় রাখুন", "সকালে সূর্য প্রণাম করুন"],
        critical_donts_bn=["পূর্বে কোনো ভারী স্টোররুম বা আবর্জনা রাখবেন না", "পূর্বে টয়লেট বা অন্ধকার রাখবেন না"],
        talismanic_remedy_bn="পূর্ব দেওয়ালে ৫ ফুট উচ্চতায় খাঁটি ব্রাস বা তামার সূর্যের প্রতিকৃতি স্থাপন করুন।"
    ),
    AstroVastuRule(
        planet_id="moon",
        planet_name_bn="চন্দ্র (Moon)",
        governing_direction="NW (উত্তর-পশ্চিম দিক)",
        element="Air/Water (বায়ু ও জল)",
        importance_during_dasha_bn="চন্দ্রের মহাদশায় মানসিক শান্তি, বিদেশযাত্রা, তরল অর্থ ও মাতার স্বাস্থ্য রক্ষায় উত্তর-পশ্চিম জোন ভারসাম্যপূর্ণ হওয়া আবশ্যক।",
        critical_dos_bn=["উত্তর-পশ্চিমে সিলভার উইন্ডচাইম বা পারদ শিবলিঙ্গ রাখুন", "সাদা ফুল বা রূপার স্বস্তিক লাগান"],
        critical_donts_bn=["উত্তর-পশ্চিমে অগ্নিতত্ত্ব বা গ্যাস ওভেন রাখবেন না", "অতিরিক্ত ভারী আলমারি রাখবেন না"],
        talismanic_remedy_bn="উত্তর-পশ্চিম কোণে কাচের পাত্রে খাঁটি কর্পূর ও রূপার চাঁদের প্রতীক স্থাপন করুন।"
    ),
    AstroVastuRule(
        planet_id="mars",
        planet_name_bn="মঙ্গল (Mars)",
        governing_direction="South (দক্ষিণ দিক)",
        element="Fire (অগ্নি)",
        importance_during_dasha_bn="মঙ্গলের মহাদশায় সাহস, জমি-সম্পত্তি, ভ্রাতৃসুখ ও রক্ত সংবহনের সুস্থতায় দক্ষিণ দিক ও অগ্নিকোণ সক্রিয় রাখা প্রয়োজন।",
        critical_dos_bn=["দক্ষিণ দেওয়ালে লাল রঙ বা লাল ঘোড়ার ছবি রাখুন", "অগ্নিকোণ পরিষ্কার রাখুন"],
        critical_donts_bn=["দক্ষিণে আন্ডারগ্রাউন্ড ওয়াটার বা নীল রঙ রাখবেন না", "দক্ষিণ খোলা রেখে উত্তর বন্ধ করবেন না"],
        talismanic_remedy_bn="দক্ষিণ দেওয়ালে উত্তরমূখী ১২টি তেজস্বী লাল ঘোড়ার প্রতিকৃতি স্থাপন করুন।"
    ),
    AstroVastuRule(
        planet_id="mercury",
        planet_name_bn="বুধ (Mercury)",
        governing_direction="North (উত্তর দিক)",
        element="Water/Earth (জল ও বুধ)",
        importance_during_dasha_bn="বুধের মহাদশায় ব্যবসা, বুদ্ধিদীপ্ত সিদ্ধান্ত, নতুন ক্লায়েন্ট ও তারল্য বৃদ্ধিতে উত্তর দিক সক্রিয় রাখা সর্বোত্তম।",
        critical_dos_bn=["উত্তরে সবুজ মানিপ্ল্যান্ট ও পিতলের কুবের মূর্তি রাখুন", "উত্তর দিক খোলামেলা ও পরিষ্কার রাখুন"],
        critical_donts_bn=["উত্তরে লাল/কমলা রঙ বা রান্নাঘরের বার্নার রাখবেন না", "উত্তরে ভারী লোহালক্কড় রাখবেন না"],
        talismanic_remedy_bn="উত্তর দেওয়ালে একটি সমৃদ্ধ সবুজ বনের দৃশ্য বা পিতলের কুবের যন্ত্র স্থাপন করুন।"
    ),
    AstroVastuRule(
        planet_id="jupiter",
        planet_name_bn="বৃহস্পতি (Jupiter)",
        governing_direction="NE (উত্তর-পূর্ব / ঈশান)",
        element="Water/Ether (জল ও আকাশ)",
        importance_during_dasha_bn="বৃহস্পতির মহাদশায় উচ্চশিক্ষা, আধ্যাত্মিক জ্ঞান, সুসন্তান ও দীর্ঘস্থায়ী ভাগ্যোন্নয়নে ঈশান কোণ ১০০% পবিত্র থাকতে হবে।",
        critical_dos_bn=["ঈশানে পূজা ঘর ও স্ফটিক মালা রাখুন", "হালকা হলুদ বা অফ-হোয়াইট রঙ রাখুন"],
        critical_donts_bn=["ঈশানে জুতো, ডাস্টবিন, ভারী সিঁড়ি বা টয়লেট রাখবেন না", "ঈশানে রান্নাঘর রাখবেন না"],
        talismanic_remedy_bn="ঈশান কোণে পিতলের পাত্রে পবিত্র গঙ্গাজল ও একটি কাঁচা হলুদ রাখুন।"
    ),
    AstroVastuRule(
        planet_id="venus",
        planet_name_bn="শুক্র (Venus)",
        governing_direction="SE (দক্ষিণ-পূর্ব / অগ্নিকোণ)",
        element="Fire (অগ্নি)",
        importance_during_dasha_bn="শুক্রের মহাদশায় বৈবাহিক সৌভাগ্য, লাক্সারি, নারী সঙ্গ ও নগদ অর্থের প্রাচুর্য পেতে দক্ষিণ-পূর্ব কোণ প্রজ্বলিত থাকা দরকার।",
        critical_dos_bn=["দক্ষিণ-পূর্বে রান্নাঘর রাখুন এবং ১৫ ওয়াট লাল বাল্ব জ্বালান", "রুপোর পাত্রে চন্দন রাখুন"],
        critical_donts_bn=["দক্ষিণ-পূর্বে জলের ট্যাপ, ওয়াশ বেসিন বা নীল রঙ রাখবেন না"],
        talismanic_remedy_bn="দক্ষিণ-পূর্ব দেওয়ালে একটি জ্বলন্ত প্রদীপের চিত্র বা গোলাপী কোয়ার্টজ ক্রিস্টাল রাখুন।"
    ),
    AstroVastuRule(
        planet_id="saturn",
        planet_name_bn="শনি (Saturn)",
        governing_direction="West (পশ্চিম দিক)",
        element="Space/Air (আকাশ ও বায়ু)",
        importance_during_dasha_bn="শনির মহাদশায় কর্মক্ষেত্রে দীর্ঘস্থায়ী লাভ, ধৈর্য ও স্থায়িত্ব অর্জনের জন্য পশ্চিম দিক সুশৃঙ্খল থাকা আবশ্যক।",
        critical_dos_bn=["পশ্চিমে ডাইনিং রুম বা অধ্যয়নের স্থান রাখুন", "ধাতব বা রূপালী আসবাব রাখুন"],
        critical_donts_bn=["পশ্চিমে আবর্জনা বা লাল রঙের ছটা রাখবেন না", "পশ্চিম দিক নিচু করবেন না"],
        talismanic_remedy_bn="পশ্চিম দিকে কালো ঘোড়ার নাল বা স্টেইনলেস স্টিল চক্র স্থাপন করুন।"
    ),
    # Rahu = SSW and Ketu = NNE, as in the client's planet-direction table
    # (a0df3a72402320df, page 5). The do's and don'ts follow the client's
    # zone data for SSW (disposal zone) and NNE (health zone).
    AstroVastuRule(
        planet_id="rahu",
        planet_name_bn="রাহু (Rahu)",
        governing_direction="SSW (দক্ষিণ-দক্ষিণ-পশ্চিম / বিসর্জন জোন)",
        element="Earth (পৃথিবী)",
        importance_during_dasha_bn="রাহুর মহাদশায় আকস্মিক বিভ্রান্তি, আইনি ঝামেলা ও অপ্রয়োজনীয় খরচ এড়াতে দক্ষিণ-দক্ষিণ-পশ্চিম (SSW) বিসর্জন জোন পরিষ্কার ও সঠিকভাবে ব্যবহার করা জরুরি।",
        critical_dos_bn=["SSW জোনে টয়লেট বা ডাস্টবিন রাখা উপযুক্ত", "SSW জোন নিয়মিত পরিষ্কার রাখুন ও অপ্রয়োজনীয় জিনিস বিসর্জন দিন", "হলুদ বা মাটির রঙ ব্যবহার করুন"],
        critical_donts_bn=["SSW জোনে শোবার ঘর, লকার বা পড়ার টেবিল রাখবেন না", "SSW জোনে পূজা ঘর রাখবেন না"],
        talismanic_remedy_bn="SSW জোনে লকার বা শোবার ঘর থাকলে মেঝের খাঁজে ৪ মিমি লেড (সিসা) স্ট্রিপ বসিয়ে জোনটি সিল করুন।"
    ),
    AstroVastuRule(
        planet_id="ketu",
        planet_name_bn="কেতু (Ketu)",
        governing_direction="NNE (উত্তর-উত্তর-পূর্ব / স্বাস্থ্য জোন)",
        element="Water (জল)",
        importance_during_dasha_bn="কেতুর মহাদশায় রোগ প্রতিরোধ ক্ষমতা, আরোগ্য ও আত্মিক জাগরণের জন্য উত্তর-উত্তর-পূর্ব (NNE) স্বাস্থ্য জোন হালকা, পরিষ্কার ও বাধামুক্ত রাখা উচিত।",
        critical_dos_bn=["NNE জোনে পরিবারের ওষুধ ও তুলসী রাখুন", "NNE জোনে ধ্যান বা প্রার্থনার স্থান রাখুন"],
        critical_donts_bn=["NNE জোনে টয়লেট, ইনভার্টার বা ডাস্টবিন রাখবেন না", "NNE জোনে রান্নাঘর বা ভারী আবর্জনা রাখবেন না"],
        talismanic_remedy_bn="NNE জোনে একটি জলের পাত্রে খাঁটি তুলসী পাতা রাখুন এবং জোনটি সর্বদা আলোকিত রাখুন।"
    ),
]


def get_astrovastu_rules(planet_id: str | None = None) -> list[AstroVastuRule]:
    """Returns AstroVastu planetary directions and guidelines."""
    if planet_id:
        return [r for r in ASTROVASTU_RULES if r.planet_id == planet_id.lower()]
    return ASTROVASTU_RULES

