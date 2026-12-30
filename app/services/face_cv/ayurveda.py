"""Ayurvedic Tridosha (Vata, Pitta, Kapha) & Ojas Skin Radiance Diagnostic Engine.

Analyzes facial structure, angularity, lips, eyes, and skin undertone to determine
the native's dominant Ayurvedic constitution (Prakriti) and prescribed diet/lifestyle.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from app.services.face_cv.measurements import REFERENCE_RANGES


def _pos(x: float, lo: float, hi: float) -> float:
    """Where x sits between lo and hi, clamped to 0..1."""
    return min(1.0, max(0.0, (x - lo) / (hi - lo)))


def _low(x: float, lo: float, hi: float) -> float:
    return 1.0 - _pos(x, lo, hi)


def _high(x: float, lo: float, hi: float) -> float:
    return _pos(x, lo, hi)


def _mid(x: float, lo: float, hi: float) -> float:
    return 0.5 * (1.0 - abs(2.0 * _pos(x, lo, hi) - 1.0))


RANGES = {
    k: REFERENCE_RANGES[k]
    for k in ("wh_ratio", "jaw_cheek", "lip_thick", "eye_size", "nose_w", "cheek_full")
}


def dosha_raw(m: dict[str, float]) -> dict[str, float] | None:
    """Vata/Pitta/Kapha from the classical facial signs, or None without data.

    Vata: thin, long or narrow face, thin lips, small eyes, tapered jaw.
    Pitta: medium proportions, sharp narrow nose, medium lips and jaw.
    Kapha: broad round face, full lips, large eyes, wide jaw, full cheeks.
    """
    if not all(k in m for k in RANGES):
        return None
    r = {k: (m[k], *RANGES[k]) for k in RANGES}
    vata = (
        _low(*r["wh_ratio"]) + _low(*r["lip_thick"]) + _low(*r["eye_size"])
        + _low(*r["jaw_cheek"]) + _low(*r["cheek_full"])
    ) / 5.0
    pitta = (
        _mid(*r["wh_ratio"]) + _mid(*r["lip_thick"]) + _mid(*r["jaw_cheek"])
        + _low(*r["nose_w"]) + _mid(*r["eye_size"])
    ) / 5.0
    kapha = (
        _high(*r["wh_ratio"]) + _high(*r["lip_thick"]) + _high(*r["eye_size"])
        + _high(*r["jaw_cheek"]) + _high(*r["cheek_full"])
    ) / 5.0
    return {"Vata": vata, "Pitta": pitta, "Kapha": kapha}


# Mean and spread of each raw score over the 98 calibration faces. Without
# this Pitta, whose signs are middling proportions, could never come first.
DOSHA_NORMS: dict[str, tuple[float, float]] = {
    "Vata": (0.497, 0.113),
    "Pitta": (0.313, 0.098),
    "Kapha": (0.503, 0.113),
}


def dosha_scores(m: dict[str, float]) -> dict[str, float] | None:
    """Shares of the three doshas; an ordinary face is close to a third each."""
    raw = dosha_raw(m)
    if raw is None:
        return None
    weight = {
        k: math.exp(0.4 * max(-2.5, min(2.5, (raw[k] - mean) / sd)))
        for k, (mean, sd) in DOSHA_NORMS.items()
    }
    total = sum(weight.values())
    return {k: v / total for k, v in weight.items()}


_DOSHA_WORDS = {
    "Vata": ("বাত", "वात"),
    "Pitta": ("পিত্ত", "पित्त"),
    "Kapha": ("কফ", "कफ"),
    "Sama (balanced)": ("সম প্রকৃতি", "सम प्रकृति"),
}


def _dosha_text(prakriti: str, lang: int) -> str:
    if prakriti in _DOSHA_WORDS:
        return _DOSHA_WORDS[prakriti][lang]
    return "-".join(_DOSHA_WORDS[d][lang] for d in prakriti.split("-"))


def analyze_ayurvedic_prakriti(
    measurements: dict[str, float],
    img_rgb: np.ndarray | None = None,
) -> dict[str, Any]:
    """Vata, Pitta and Kapha shares read from face shape.

    `img_rgb` is accepted for compatibility and not used: an "Ojas" or skin
    radiance score from a phone photo measures the lighting and the camera,
    not the person, so none is given (`ojas_score` is None).

    This is the face-shape part of a prakriti assessment only; pulse, body
    build and digestion are not seen in a photo, and the result says so.
    """
    scores = dosha_scores(measurements)
    if scores is None:
        return {}
    vata_pct = round(scores["Vata"] * 100.0, 1)
    pitta_pct = round(scores["Pitta"] * 100.0, 1)
    kapha_pct = round(100.0 - vata_pct - pitta_pct, 1)

    ranked = sorted(
        (("Vata", vata_pct), ("Pitta", pitta_pct), ("Kapha", kapha_pct)),
        key=lambda x: x[1],
        reverse=True,
    )
    dominant_dosha = ranked[0][0]
    secondary_dosha = ranked[1][0]
    # within 3 points the face does not single out one dosha
    if ranked[0][1] - ranked[2][1] < 3.0:
        prakriti_type = "Sama (balanced)"
    elif ranked[0][1] - ranked[1][1] < 3.0:
        prakriti_type = f"{dominant_dosha}-{secondary_dosha}"
    else:
        prakriti_type = dominant_dosha

    ojas_score = None

    recommendations = {
        "Vata": {
            "nature_en": "Air & Ether — Quick, intuitive, creative, prone to overthinking & fatigue.",
            "nature_bn": "বায়ু ও আকাশ তত্ত্ব — ক্ষিপ্র বুদ্ধি, সৃজনশীল ও সংবেদনশীল, তবে চঞ্চলতা ও ক্লান্তির প্রবণতা।",
            "nature_hi": "वायु व आकाश तत्व — चंचल बुद्धि, सृजनशील, लेकिन थकान व चिंता की संभावना।",
            "diet_en": "Warm, grounding, nourished foods (ghee, cooked oats, nuts, sweet fruits, warm milk). Avoid iced drinks and dry raw snacks.",
            "diet_bn": "উষ্ণ ও স্নিগ্ধ খাবার (ঘি, ওটস, বাদাম, মিষ্টি পাকা ফল, উষ্ণ দুধ)। অতিরিক্ত ঠান্ডা পানীয় বা শুকনো খাবার পরিহার্য।",
            "diet_hi": "गर्म, पौष्टिक व स्निग्ध आहार (घी, दलिया, बादाम, मीठे फल, गुनगुना दूध)। ठंडे पेय व सूखा भोजन टालें।",
            "lifestyle_en": "Consistent sleep schedule, grounding yoga, warm sesame oil massage (Abhyanga), and daily quiet contemplation.",
            "lifestyle_bn": "নির্দিষ্ট সময়ে ঘুম, ধীরগতির প্রাণায়াম, তিলের তেল মালিশ (অভ্যঙ্গ) এবং মানসিক শান্ত অভ্যাস।",
            "lifestyle_hi": "नियमित दिनचर्या, शांत योग, तिल के तेल से मालिश और पर्याप्त विश्राम।",
        },
        "Pitta": {
            "nature_en": "Fire & Water — Dynamic leader, razor-sharp analytical focus, courageous, prone to heat & irritability.",
            "nature_bn": "অগ্নি ও জল তত্ত্ব — প্রখর মেধা, নেতৃত্বের গুণ ও নির্ভীক সংকল্প, তবে অতিরিক্ত উত্তাপ ও ক্রোধের প্রবণতা।",
            "nature_hi": "अग्नि व जल तत्व — नेतृत्व क्षमता, तीक्ष्ण विश्लेषण और निर्भीकता, लेकिन क्रोध व पित्त का प्रकोप संभव।",
            "diet_en": "Cooling, alkalizing foods (coconut water, sweet melons, cucumbers, fennel, basmati rice). Moderate spicy, fried, and fermented foods.",
            "diet_bn": "শীতল ও মৃদু খাবার (ডাবের জল, শসা, তরমুজ, মৌরি, বাসমতি চাল)। অতিরিক্ত ঝাল, ভাজাভুজি বা অম্ল খাবার কম গ্রহণীয়।",
            "diet_hi": "शीतल व सुपाच्य आहार (नारियल पानी, खीरा, तरबूज, सौंफ)। अत्यधिक मिर्च-मसालेदार व तले भोजन से बचें।",
            "lifestyle_en": "Cool evening walks under moonlight, swimming, avoiding midday sun, practicing compassion and forgiveness.",
            "lifestyle_bn": "সন্ধ্যার মুক্ত বাতাসে ভ্রমণ, সাঁতার, অতিরিক্ত রোদে না থাকা এবং মনের শীতলতা বজায় রাখা।",
            "lifestyle_hi": "शीतल वातावरण में टहलना, तैराकी, दोपहर की धूप से बचना और शांत चित्त रखना।",
        },
        "Kapha": {
            "nature_en": "Earth & Water — Enduring patience, loving stability, strong immunity, prone to inertia and lethargy.",
            "nature_bn": "পৃথ্বী ও জল তত্ত্ব — অগাধ ধৈর্য, অপরিসীম মানসিক স্থিরতা ও দীর্ঘায়ু, তবে অলসতা ও ভারাক্রান্ততার সম্ভাবনা।",
            "nature_hi": "पृथ्वी व जल तत्व — असीम धैर्य, स्थिरता व मजबूत रोग प्रतिरोधक क्षमता, लेकिन आलस्य की संभावना।",
            "diet_en": "Light, warm, pungent and stimulating foods (ginger, black pepper, steamed vegetables, honey, barley). Limit heavy dairy and sweets.",
            "diet_bn": "হালকা, গরম ও মশলাদার খাবার (আদা, গোলমরিচ, সিদ্ধ শাকসবজি, মধু)। মিষ্টি ও অতিরিক্ত দুগ্ধজাত খাবার কমানো উচিত।",
            "diet_hi": "हल्का, गर्म व पाचक भोजन (अदरक, काली मिर्च, उबली सब्जियां, शहद)। भारी मिठाई व वसायुक्त भोजन कम करें।",
            "lifestyle_en": "Vigorous morning workouts, brisk walking, adopting novelty, staying actively motivated and avoiding daytime naps.",
            "lifestyle_bn": "সকালের শরীরচর্চা, নিয়মিত হাঁটা, নতুন কাজের উদ্যোগ এবং দিনের বেলা ঘুম পরিহার।",
            "lifestyle_hi": "प्रातःकाल तीव्र व्यायाम, सक्रिय जीवनशैली और दिन में सोने से बचना।",
        },
    }

    rec = recommendations.get(dominant_dosha, recommendations["Pitta"])

    return {
        "prakriti_type": prakriti_type,
        "prakriti_type_bn": _dosha_text(prakriti_type, 0),
        "prakriti_type_hi": _dosha_text(prakriti_type, 1),
        "dominant_dosha": dominant_dosha,
        "secondary_dosha": secondary_dosha,
        "vata_percentage": vata_pct,
        "pitta_percentage": pitta_pct,
        "kapha_percentage": kapha_pct,
        "ojas_score": ojas_score,
        "basis_note_en": (
            "Read from face shape only. A full prakriti assessment also looks at "
            "pulse, body build and digestion; consult an Ayurvedic practitioner "
            "before changing diet or treatment."
        ),
        "basis_note_bn": (
            "শুধু মুখের গঠন থেকে পড়া। পূর্ণ প্রকৃতি নির্ণয়ে নাড়ি, দেহের গঠন ও হজমও "
            "দেখা হয়; খাদ্য বা চিকিৎসা বদলানোর আগে আয়ুর্বেদ চিকিৎসকের পরামর্শ নিন।"
        ),
        "basis_note_hi": (
            "केवल चेहरे की बनावट से पढ़ा गया। पूर्ण प्रकृति निर्धारण में नाड़ी, शरीर की "
            "बनावट और पाचन भी देखे जाते हैं; आहार या उपचार बदलने से पहले आयुर्वेद "
            "चिकित्सक से सलाह लें।"
        ),
        "constitution_en": rec["nature_en"],
        "constitution_bn": rec["nature_bn"],
        "constitution_hi": rec["nature_hi"],
        "diet_advice_en": rec["diet_en"],
        "diet_advice_bn": rec["diet_bn"],
        "diet_advice_hi": rec["diet_hi"],
        "lifestyle_advice_en": rec["lifestyle_en"],
        "lifestyle_advice_bn": rec["lifestyle_bn"],
        "lifestyle_advice_hi": rec["lifestyle_hi"],
    }
