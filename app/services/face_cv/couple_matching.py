"""Couple face reading (Mukha Milan).

Compares two measured faces on three things a Samudrika reading of a couple
looks at:

* **Element (tattva) friendship** — each face's dominant element from
  `calculate_pancha_mahabhuta`. Classical pairings: Fire–Air and Earth–Water
  feed each other, Fire–Water and Earth–Air pull apart, the same element is
  harmonious but can amplify its own excess, Ether sits well with all.
* **Dosha balance** — the two faces' Vata/Pitta/Kapha shares; a couple whose
  combined shares are even is steadier than one where both lean the same way.
* **Feature harmony** — lips (speech and warmth), eyes (emotional openness) and
  jaw (will): close values read as ease, distant values as friction.

Every number comes from the two faces. Without both faces measured there is
no result: the caller gets a ValueError rather than a made-up score.
"""

from __future__ import annotations

from typing import Any

from app.services.face_cv.ayurveda import dosha_scores
from app.services.face_cv.measurements import calculate_pancha_mahabhuta

REQUIRED_KEYS = (
    "wh_ratio",
    "jaw_cheek",
    "forehead_h",
    "lip_thick",
    "cheek_full",
    "eye_open",
    "eye_size",
    "nose_w",
)

_SHORT = {
    "Agni (Fire)": "Agni",
    "Prithvi (Earth)": "Prithvi",
    "Jala (Water)": "Jala",
    "Vayu (Air)": "Vayu",
    "Akasha (Ether)": "Akasha",
}

# 0..1, symmetric
_ELEMENT_FRIENDSHIP = {
    frozenset(["Agni", "Vayu"]): 0.9,
    frozenset(["Prithvi", "Jala"]): 0.9,
    frozenset(["Agni", "Jala"]): 0.35,
    frozenset(["Prithvi", "Vayu"]): 0.4,
    frozenset(["Agni", "Prithvi"]): 0.6,
    frozenset(["Jala", "Vayu"]): 0.55,
}
_SAME_ELEMENT = 0.75
_WITH_AKASHA = 0.8

_ELEMENT_NAMES = {
    "Agni": ("Fire", "অগ্নি", "अग्नि"),
    "Prithvi": ("Earth", "পৃথ্বী", "पृथ्वी"),
    "Jala": ("Water", "জল", "जल"),
    "Vayu": ("Air", "বায়ু", "वायु"),
    "Akasha": ("Ether", "আকাশ", "आकाश"),
}


def has_face_measurements(m: dict[str, float] | None) -> bool:
    return bool(m) and all(k in m for k in REQUIRED_KEYS)


def _element_friendship(a: str, b: str) -> float:
    if a == b:
        return _SAME_ELEMENT
    if "Akasha" in (a, b):
        return _WITH_AKASHA
    return _ELEMENT_FRIENDSHIP.get(frozenset([a, b]), 0.6)


def _closeness(x: float, y: float, spread: float) -> float:
    """1 when equal, 0 when `spread` or more apart."""
    return max(0.0, 1.0 - abs(x - y) / spread)


# What the screens fill in until someone types a name.
_NO_NAME = {
    "", "partner", "partner 1", "partner 2", "partner a", "partner b", "you",
    "আপনি", "জীবনসঙ্গী", "आप", "जीवनसाथी",
}


def partner_label(name: str | None, index: int) -> tuple[str, str, str]:
    """The name as given, or "partner 1 / 2" in each language when none was."""
    given = (name or "").strip()
    if given.lower() not in _NO_NAME:
        return given, given, given
    n = index + 1
    return f"Partner {n}", f"সঙ্গী {'১২'[index]}", f"साथी {n}"


def calculate_couple_face_compatibility(
    partner_a_measurements: dict[str, float],
    partner_b_measurements: dict[str, float],
    partner_a_name: str = "Partner 1",
    partner_b_name: str = "Partner 2",
) -> dict[str, Any]:
    """Compatibility of two measured faces. Raises ValueError if either is missing."""
    if not has_face_measurements(partner_a_measurements):
        raise ValueError(f"{partner_a_name}'s face has not been measured.")
    if not has_face_measurements(partner_b_measurements):
        raise ValueError(f"{partner_b_name}'s face has not been measured.")
    a, b = partner_a_measurements, partner_b_measurements

    el_a = _SHORT[calculate_pancha_mahabhuta(a)["dominant_element"]]
    el_b = _SHORT[calculate_pancha_mahabhuta(b)["dominant_element"]]
    element = _element_friendship(el_a, el_b)

    da, db = dosha_scores(a), dosha_scores(b)
    assert da is not None and db is not None
    combined = {k: (da[k] + db[k]) / 2.0 for k in da}
    # 0 when the couple's combined doshas are perfectly even, 1 when both
    # are entirely one dosha
    lean = (max(combined.values()) - 1.0 / 3.0) / (2.0 / 3.0)
    dosha = 1.0 - min(1.0, lean * 2.5)
    shared_dosha = max(combined, key=combined.get)

    lips = _closeness(a["lip_thick"], b["lip_thick"], 0.20)
    eyes = _closeness(a["eye_open"], b["eye_open"], 0.20)
    jaw = _closeness(a["jaw_cheek"], b["jaw_cheek"], 0.14)

    communication = 100.0 * (0.6 * lips + 0.4 * eyes)
    destiny = 100.0 * (0.6 * element + 0.4 * jaw)
    overall = 100.0 * (0.40 * element + 0.25 * dosha + 0.15 * lips + 0.10 * eyes + 0.10 * jaw)
    overall = round(overall, 1)

    na, na_bn, na_hi = partner_label(partner_a_name, 0)
    nb, nb_bn, nb_hi = partner_label(partner_b_name, 1)
    ea, eb = _ELEMENT_NAMES[el_a], _ELEMENT_NAMES[el_b]
    strengths_en: list[str] = []
    strengths_bn: list[str] = []
    strengths_hi: list[str] = []
    challenges_en: list[str] = []
    challenges_bn: list[str] = []
    challenges_hi: list[str] = []

    pair_en = f"{na} reads {ea[0]}, {nb} reads {eb[0]}"
    pair_bn = f"{na_bn}-এর মুখে {ea[1]} তত্ত্ব, {nb_bn}-এর মুখে {eb[1]} তত্ত্ব"
    pair_hi = f"{na_hi} के चेहरे में {ea[2]} तत्व, {nb_hi} के चेहरे में {eb[2]} तत्व"
    if element >= 0.75:
        strengths_en.append(f"{pair_en}: elements that support each other.")
        strengths_bn.append(f"{pair_bn}: এই দুই তত্ত্ব একে অপরকে পুষ্ট করে।")
        strengths_hi.append(f"{pair_hi}: ये दोनों तत्व एक-दूसरे को पोषित करते हैं।")
    elif element <= 0.45:
        challenges_en.append(f"{pair_en}: elements that pull in different directions; patience is needed.")
        challenges_bn.append(f"{pair_bn}: এই দুই তত্ত্ব ভিন্ন দিকে টানে; ধৈর্য প্রয়োজন।")
        challenges_hi.append(f"{pair_hi}: ये तत्व अलग दिशाओं में खींचते हैं; धैर्य आवश्यक है।")
    else:
        strengths_en.append(f"{pair_en}: a workable, neutral pairing.")
        strengths_bn.append(f"{pair_bn}: সহনীয়, নিরপেক্ষ জুটি।")
        strengths_hi.append(f"{pair_hi}: सामान्य, संतुलित जोड़ी।")

    if lips >= 0.7:
        strengths_en.append("Similar lip fullness: an easy, matching way of expressing warmth and talking things through.")
        strengths_bn.append("ঠোঁটের গঠন কাছাকাছি: ভালোবাসা প্রকাশ ও কথা বলার ধরন সহজে মেলে।")
        strengths_hi.append("होंठों की बनावट मिलती-जुलती: स्नेह जताने और बातचीत का ढंग सहज मेल खाता है।")
    elif lips < 0.4:
        challenges_en.append("Very different lip fullness: one tends to say more than the other; make room for both.")
        challenges_bn.append("ঠোঁটের গঠনে বড় পার্থক্য: একজন বেশি বলেন, অন্যজন কম; দুজনের কথার জায়গা রাখুন।")
        challenges_hi.append("होंठों की बनावट में बड़ा अंतर: एक अधिक बोलता है, दूसरा कम; दोनों को अवसर दें।")

    if eyes >= 0.7:
        strengths_en.append("Similar eye openness: a shared level of emotional openness.")
        strengths_bn.append("চোখের গঠন কাছাকাছি: আবেগ প্রকাশে দুজনের মাত্রা মেলে।")
        strengths_hi.append("आँखों की बनावट मिलती-जुलती: भावनाएँ खोलने का स्तर समान।")
    elif eyes < 0.4:
        challenges_en.append("Different eye openness: one shares feelings readily, the other more slowly.")
        challenges_bn.append("চোখের গঠনে পার্থক্য: একজন সহজে মন খোলেন, অন্যজন ধীরে।")
        challenges_hi.append("आँखों की बनावट में अंतर: एक सहजता से मन खोलता है, दूसरा धीरे।")

    if jaw < 0.4:
        challenges_en.append("Different jaw strength: decisions may need explicit give-and-take.")
        challenges_bn.append("চোয়ালের গঠনে পার্থক্য: সিদ্ধান্তে খোলাখুলি আপস দরকার হতে পারে।")
        challenges_hi.append("जबड़े की बनावट में अंतर: निर्णयों में स्पष्ट तालमेल ज़रूरी।")

    dosha_names = {"Vata": ("Vata", "বাত", "वात"), "Pitta": ("Pitta", "পিত্ত", "पित्त"), "Kapha": ("Kapha", "কফ", "कफ")}
    dn = dosha_names[shared_dosha]
    if dosha < 0.5:
        challenges_en.append(f"Both faces lean {dn[0]}: together the couple can amplify {dn[0]} excess.")
        challenges_bn.append(f"দুজনের মুখেই {dn[1]} প্রবণতা: একসাথে {dn[1]}-এর আধিক্য বাড়তে পারে।")
        challenges_hi.append(f"दोनों चेहरों में {dn[2]} की प्रवृत्ति: साथ में {dn[2]} की अधिकता बढ़ सकती है।")
    else:
        strengths_en.append("Your doshas balance each other across the couple.")
        strengths_bn.append("দুজনের দোষ (বাত-পিত্ত-কফ) একে অপরকে ভারসাম্যে রাখে।")
        strengths_hi.append("दोनों के दोष (वात-पित्त-कफ) एक-दूसरे को संतुलित करते हैं।")

    advice = {
        "Vata": (
            "Keep a shared routine: regular meals, sleep and quiet time together steady a Vata-leaning couple.",
            "একসাথে নিয়মিত রুটিন রাখুন: সময়ে খাওয়া, ঘুম ও শান্ত সময় বাত-প্রবণ জুটিকে স্থির রাখে।",
            "साझा दिनचर्या रखें: समय पर भोजन, नींद और शांत समय वात-प्रधान जोड़ी को स्थिर रखते हैं।",
        ),
        "Pitta": (
            "Cool disagreements down before deciding: pause, then talk. A Pitta-leaning couple wins by patience.",
            "মতভেদে সিদ্ধান্তের আগে একটু থামুন, তারপর কথা বলুন। পিত্ত-প্রবণ জুটির জয় ধৈর্যে।",
            "मतभेद में निर्णय से पहले रुकें, फिर बात करें। पित्त-प्रधान जोड़ी धैर्य से जीतती है।",
        ),
        "Kapha": (
            "Try new things together: shared activity and change keep a Kapha-leaning couple lively.",
            "একসাথে নতুন কিছু করুন: যৌথ কাজ ও বৈচিত্র্য কফ-প্রবণ জুটিকে প্রাণবন্ত রাখে।",
            "साथ मिलकर नया करें: साझा गतिविधि और बदलाव कफ-प्रधान जोड़ी को जीवंत रखते हैं।",
        ),
    }[shared_dosha]

    return {
        "overall_compatibility_score": overall,
        "is_harmonious": overall >= 65.0,
        "communication_harmony_score": round(communication, 1),
        "destiny_alignment_score": round(destiny, 1),
        "partner_a_element": ea[0],
        "partner_b_element": eb[0],
        "partner_a_element_bn": ea[1],
        "partner_a_element_hi": ea[2],
        "partner_b_element_bn": eb[1],
        "partner_b_element_hi": eb[2],
        "strengths_en": strengths_en,
        "strengths_bn": strengths_bn,
        "strengths_hi": strengths_hi,
        "challenges_en": challenges_en,
        "challenges_bn": challenges_bn,
        "challenges_hi": challenges_hi,
        "harmonizing_advice_en": advice[0],
        "harmonizing_advice_bn": advice[1],
        "harmonizing_advice_hi": advice[2],
    }
