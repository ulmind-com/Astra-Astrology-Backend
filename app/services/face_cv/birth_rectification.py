"""Birth-time check from the face (Lagna physiognomy).

Classical texts describe the build of a person by their ascendant lord: Mars
lean and strong-jawed, Venus full-lipped and rounded, Saturn long and spare,
and so on. This module scores how well the measured face fits each of the
seven lords, then compares the lord of the chart's lagna with the best fits.

What it can say honestly:

* whether the face agrees with the lagna of the birth time given;
* if it does not, whether the lagna just before or just after fits better,
  and how many minutes away that lagna boundary is (from the ascendant's
  degree; the ascendant moves about one degree every four minutes).

What it cannot do is prove a birth time. The result is a hint for an
astrologer to weigh, and the wording says so.
"""

from __future__ import annotations

from typing import Any

from app.services.face_cv.measurements import REFERENCE_RANGES

SIGNS = [
    ("Aries", "Mars", "মেষ", "मेष"),
    ("Taurus", "Venus", "বৃষ", "वृषभ"),
    ("Gemini", "Mercury", "মিথুন", "मिथुन"),
    ("Cancer", "Moon", "কর্কট", "कर्क"),
    ("Leo", "Sun", "সিংহ", "सिंह"),
    ("Virgo", "Mercury", "কন্যা", "कन्या"),
    ("Libra", "Venus", "তুলা", "तुला"),
    ("Scorpio", "Mars", "বৃশ্চিক", "वृश्चिक"),
    ("Sagittarius", "Jupiter", "ধনু", "धनु"),
    ("Capricorn", "Saturn", "মকর", "मकर"),
    ("Aquarius", "Saturn", "কুম্ভ", "कुंभ"),
    ("Pisces", "Jupiter", "মীন", "मीन"),
]

_RANGES = {
    k: REFERENCE_RANGES[k]
    for k in ("wh_ratio", "jaw_cheek", "forehead_h", "lip_thick", "cheek_full", "eye_size", "nose_w")
}

# For each lord, the features its classical description names:
# (measurement, +1 = high fits, -1 = low fits)
LORD_SIGNS: dict[str, list[tuple[str, int]]] = {
    "Mars": [("jaw_cheek", +1), ("cheek_full", -1), ("lip_thick", -1)],
    "Venus": [("lip_thick", +1), ("eye_size", +1), ("wh_ratio", +1)],
    "Mercury": [("wh_ratio", -1), ("nose_w", -1), ("jaw_cheek", -1)],
    "Moon": [("wh_ratio", +1), ("cheek_full", +1), ("eye_size", +1)],
    "Sun": [("forehead_h", +1), ("jaw_cheek", +1), ("wh_ratio", +1)],
    "Jupiter": [("forehead_h", +1), ("cheek_full", +1), ("nose_w", +1)],
    "Saturn": [("wh_ratio", -1), ("cheek_full", -1), ("lip_thick", -1)],
}

LORD_NAMES = {
    "Sun": ("Sun", "সূর্য", "सूर्य"),
    "Moon": ("Moon", "চন্দ্র", "चंद्र"),
    "Mars": ("Mars", "মঙ্গল", "मंगल"),
    "Mercury": ("Mercury", "বুধ", "बुध"),
    "Jupiter": ("Jupiter", "বৃহস্পতি", "बृहस्पति"),
    "Venus": ("Venus", "শুক্র", "शुक्र"),
    "Saturn": ("Saturn", "শনি", "शनि"),
}

MINUTES_PER_DEGREE = 4.0
CONSISTENT_GAP = 0.08  # within this of the best fit counts as agreeing


def lord_fit(measurements: dict[str, float]) -> dict[str, float] | None:
    """0..1 fit of the face to each lord's classical build, or None without data."""
    if not all(k in measurements for k in _RANGES):
        return None
    pos = {
        k: min(1.0, max(0.0, (measurements[k] - lo) / (hi - lo)))
        for k, (lo, hi) in _RANGES.items()
    }
    return {
        lord: sum(pos[k] if sgn > 0 else 1.0 - pos[k] for k, sgn in feats) / len(feats)
        for lord, feats in LORD_SIGNS.items()
    }


def evaluate_birth_time_rectification(
    birth_lagna_sign: str,
    lagna_lord: str,
    measurements: dict[str, float],
    ascendant_degree: float | None = None,
) -> dict[str, Any] | None:
    """How well the face agrees with the chart's lagna. None without data."""
    fits = lord_fit(measurements)
    idx = next((i for i, s in enumerate(SIGNS) if s[0] == birth_lagna_sign), None)
    if fits is None or idx is None or lagna_lord not in fits:
        return None

    ranked = sorted(fits.items(), key=lambda kv: kv[1], reverse=True)
    best_lord, best_fit = ranked[0]
    own = fits[lagna_lord]
    rank = [lord for lord, _ in ranked].index(lagna_lord) + 1
    consistent = best_fit - own <= CONSISTENT_GAP

    prev_sign = SIGNS[(idx - 1) % 12]
    next_sign = SIGNS[(idx + 1) % 12]
    candidates = []
    for sign, direction in ((prev_sign, "earlier"), (next_sign, "later")):
        gain = fits[sign[1]] - own
        if gain > CONSISTENT_GAP:
            minutes = None
            if ascendant_degree is not None and 0 <= ascendant_degree <= 30:
                deg = ascendant_degree if direction == "earlier" else 30.0 - ascendant_degree
                minutes = int(round(deg * MINUTES_PER_DEGREE))
            candidates.append((gain, sign, direction, minutes))
    candidates.sort(key=lambda c: c[0], reverse=True)

    lord_en, lord_bn, lord_hi = LORD_NAMES[lagna_lord]
    sign_en, sign_bn, sign_hi = SIGNS[idx][0], SIGNS[idx][2], SIGNS[idx][3]
    match_pct = round(own * 100.0, 1)

    if consistent:
        en = (
            f"Your face fits the build classically given to {sign_en} lagna "
            f"(lord {lord_en}): {match_pct}% fit, rank {rank} of 7 lords. "
            "The face does not contradict your recorded birth time."
        )
        bn = (
            f"আপনার মুখের গঠন {sign_bn} লগ্নের (অধিপতি {lord_bn}) শাস্ত্রীয় বর্ণনার সাথে মেলে: "
            f"{match_pct}% মিল, ৭টি গ্রহের মধ্যে {rank} নম্বরে। মুখ আপনার দেওয়া জন্মসময়ের বিরোধী নয়।"
        )
        hi = (
            f"आपकी मुखाकृति {sign_hi} लग्न (स्वामी {lord_hi}) के शास्त्रीय वर्णन से मेल खाती है: "
            f"{match_pct}% मेल, 7 ग्रहों में {rank}वाँ स्थान। चेहरा आपके दिए जन्म समय का विरोध नहीं करता।"
        )
    else:
        b_en, b_bn, b_hi = LORD_NAMES[best_lord]
        en = (
            f"Your face fits {b_en} more than {lord_en}, the lord of your {sign_en} lagna "
            f"({match_pct}% fit, rank {rank} of 7)."
        )
        bn = (
            f"আপনার মুখ {sign_bn} লগ্নের অধিপতি {lord_bn}-এর চেয়ে {b_bn}-এর বর্ণনার সাথে বেশি মেলে "
            f"({match_pct}% মিল, ৭টির মধ্যে {rank} নম্বরে)।"
        )
        hi = (
            f"आपका चेहरा {sign_hi} लग्न के स्वामी {lord_hi} की तुलना में {b_hi} के वर्णन से अधिक मेल खाता है "
            f"({match_pct}% मेल, 7 में {rank}वाँ स्थान)।"
        )
        if candidates:
            _, sign, direction, minutes = candidates[0]
            when_en = f"about {minutes} minutes {direction}" if minutes is not None else f"a little {direction}"
            dir_bn = "আগে" if direction == "earlier" else "পরে"
            dir_hi = "पहले" if direction == "earlier" else "बाद"
            when_bn = f"প্রায় {minutes} মিনিট {dir_bn}" if minutes is not None else f"কিছুটা {dir_bn}"
            when_hi = f"लगभग {minutes} मिनट {dir_hi}" if minutes is not None else f"थोड़ा {dir_hi}"
            en += (
                f" {sign[0]} lagna, which rises {when_en}, fits better. If your birth time "
                "is not certain, have an astrologer check it."
            )
            bn += f" {when_bn} উদিত {sign[2]} লগ্ন বেশি মেলে। জন্মসময় নিশ্চিত না হলে জ্যোতিষীকে দিয়ে যাচাই করান।"
            hi += f" {when_hi} उदित {sign[3]} लग्न अधिक मेल खाता है। जन्म समय निश्चित न हो तो ज्योतिषी से जाँच कराएँ।"
        else:
            en += " Neither neighbouring lagna fits better, so this does not point to a different birth time."
            bn += " পাশের কোনো লগ্নও বেশি মেলে না, তাই এটি অন্য জন্মসময়ের ইঙ্গিত দেয় না।"
            hi += " पड़ोसी कोई लग्न भी अधिक मेल नहीं खाता, इसलिए यह अलग जन्म समय का संकेत नहीं है।"

    en += " A face can support or question a birth time; it cannot prove one."
    bn += " মুখ জন্মসময়কে সমর্থন বা প্রশ্ন করতে পারে, প্রমাণ করতে পারে না।"
    hi += " चेहरा जन्म समय का समर्थन या प्रश्न कर सकता है, प्रमाण नहीं।"

    best_alt = candidates[0] if candidates and not consistent else None
    offset = 0
    if best_alt and best_alt[3] is not None:
        offset = -best_alt[3] if best_alt[2] == "earlier" else best_alt[3]

    return {
        "birth_lagna": sign_en,
        "lagna_lord": lagna_lord,
        "match_confidence_pct": match_pct,
        "lord_rank": rank,
        "best_fit_lord": best_lord,
        "lord_fit_pct": {k: round(v * 100.0, 1) for k, v in ranked},
        "is_exact_match": consistent,
        "suggested_lagna": best_alt[1][0] if best_alt else None,
        "suggested_lagna_bn": best_alt[1][2] if best_alt else None,
        "suggested_lagna_hi": best_alt[1][3] if best_alt else None,
        "suggested_offset_minutes": offset,
        "rectification_guidance_en": en,
        "rectification_guidance_bn": bn,
        "rectification_guidance_hi": hi,
    }
