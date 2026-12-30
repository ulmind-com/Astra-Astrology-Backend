"""The long form of one face reading, worked out when it is shown.

Nothing here is stored: it is computed from what a reading already keeps
(measurements, matched feature options, `face_insights`, element scores), so
readings saved earlier get the same detail and wording can be corrected
without touching the database.

Two things leave this module:
  * `enrich_insights` adds the longer lines to each part of `face_insights`;
  * `build_details` adds planets, twelve life areas, symmetry, life topics,
    a comparison of measurements and the five elements in words.

Every text comes from `app/data/face_detail_*.py` as `_en`, `_bn`, `_hi`.
Whatever was not measured is left out, never filled in.
"""

from __future__ import annotations

from bisect import bisect_right
from math import erf, sqrt
from typing import Any

from app.data.face_course_photo import PLANETS, Tri
from app.data.face_detail_life import FACETS
from app.data.face_detail_maps import (
    AGE_TEXT,
    BHUTA,
    BHUTA_NAMES,
    CHAKRA_MORE,
    HEALTH_MORE,
    LINE_MORE,
    MEASURES,
    PALACES,
    PLANET_FACE,
    REMEDY_STEPS,
    SYMMETRY,
    TRAIT_MORE,
    UNEVEN_PART,
)

# The measuring method the tables below belong to (services/face_cv/config.py).
MEASURED_WITH = "pixel_478_v3"

# Deciles (0th, 10th … 100th) of each ratio over the 98 calibration portraits.
_DECILES: dict[str, tuple[float, ...]] = {
    "brow_cheek": (0.6237, 0.6805, 0.7016, 0.7142, 0.725, 0.7282, 0.7312, 0.7383, 0.7505, 0.7613, 0.7978),
    "brow_thick": (0.1659, 0.1756, 0.1856, 0.1914, 0.1993, 0.2036, 0.2072, 0.2104, 0.2146, 0.2209, 0.244),
    "cheek_full": (0.8296, 0.8619, 0.8676, 0.879, 0.8857, 0.8945, 0.9014, 0.908, 0.9135, 0.9169, 0.9532),
    "chin_h": (0.1128, 0.1704, 0.1879, 0.193, 0.2015, 0.2071, 0.2127, 0.2187, 0.2272, 0.2458, 0.2711),
    "eye_asym": (0.0001, 0.0056, 0.0109, 0.0159, 0.0204, 0.0297, 0.0374, 0.0462, 0.055, 0.0715, 0.1616),
    "eye_gap": (0.9018, 1.0682, 1.1126, 1.1318, 1.1674, 1.2022, 1.2378, 1.2558, 1.2793, 1.316, 1.492),
    "eye_size": (0.172, 0.1873, 0.1943, 0.1992, 0.2021, 0.2051, 0.2091, 0.2127, 0.2166, 0.2225, 0.2455),
    "eye_tilt": (-0.059, 0.0108, 0.0318, 0.0441, 0.0539, 0.0711, 0.082, 0.0924, 0.1034, 0.1206, 0.1687),
    "forehead_h": (0.1576, 0.1821, 0.1911, 0.1942, 0.1994, 0.2051, 0.2099, 0.2137, 0.2183, 0.2246, 0.2378),
    "jaw_cheek": (0.7282, 0.7646, 0.7781, 0.7842, 0.7912, 0.7987, 0.8095, 0.8145, 0.8226, 0.8281, 0.8601),
    "lip_asym": (0.0001, 0.0078, 0.0125, 0.0207, 0.0272, 0.0358, 0.0507, 0.0621, 0.0739, 0.1033, 0.1921),
    "lip_corner": (-0.2395, -0.0937, -0.0588, -0.0345, -0.0246, -0.0154, 0.0021, 0.0115, 0.0287, 0.0394, 0.1928),
    "lip_thick": (0.2059, 0.2603, 0.293, 0.326, 0.3494, 0.3684, 0.3834, 0.4172, 0.4385, 0.4706, 0.5472),
    "mouth_w": (0.2254, 0.338, 0.35, 0.3607, 0.37, 0.3835, 0.3915, 0.405, 0.4285, 0.4685, 0.5187),
    "nose_dev": (0.0005, 0.0027, 0.0058, 0.0101, 0.0131, 0.0171, 0.0258, 0.032, 0.0437, 0.0634, 0.1239),
    "nose_len": (0.2684, 0.2873, 0.2943, 0.2962, 0.2991, 0.3044, 0.3066, 0.3102, 0.3149, 0.3229, 0.3581),
    "nose_w": (0.2151, 0.2489, 0.2574, 0.2606, 0.2657, 0.2696, 0.274, 0.2833, 0.29, 0.2984, 0.3125),
    "nostril": (0.8277, 0.8459, 0.8593, 0.8694, 0.8747, 0.882, 0.8963, 0.9111, 0.921, 0.9334, 0.9672),
    "wh_ratio": (0.7616, 0.793, 0.8207, 0.8381, 0.8493, 0.8639, 0.876, 0.8906, 0.905, 0.9351, 1.159),
}

# Which measured signs speak for each planet (+ more of it, - less of it).
_PLANET_SIGNS: dict[str, tuple[str, ...]] = {
    "sun": ("+forehead_h", "+brow_cheek", "+jaw_cheek", "-nose_dev"),
    "moon": ("+eye_size", "+lip_thick", "-jaw_cheek", "+cheek_full"),
    "mars": ("+brow_thick", "+jaw_cheek", "+nostril", "-lip_thick"),
    "mercury": ("+wh_ratio", "+mouth_w", "-lip_asym", "-eye_asym"),
    "jupiter": ("+forehead_h", "+cheek_full", "+nose_w", "+chin_h"),
    "venus": ("+eye_size", "+lip_thick", "+nose_len", "+lip_corner"),
    "saturn": ("-eye_size", "-cheek_full", "-lip_thick", "-wh_ratio"),
}
_BHUTA_OF = {
    "mars": "Agni (Fire)", "mercury": "Prithvi (Earth)", "venus": "Jala (Water)",
    "saturn": "Vayu (Air)", "jupiter": "Akasha (Ether)",
}
# Mean and spread of each planet's raw score over the same portraits.
_PLANET_NORMS: dict[str, tuple[float, float]] = {
    "sun": (0.5, 0.119), "moon": (0.497, 0.121), "mars": (0.501, 0.094), "mercury": (0.501, 0.107),
    "jupiter": (0.5, 0.166), "venus": (0.498, 0.115), "saturn": (0.503, 0.119),
}

TOPIC_NAMES: dict[str, Tri] = {
    "mind": ("Nature and mind", "স্বভাব ও মন", "स्वभाव और मन"),
    "work": ("Work and career", "কাজ ও কর্মজীবন", "काम और करियर"),
    "money": ("Money", "অর্থ", "धन"),
    "love": ("Love and family", "ভালোবাসা ও পরিবার", "प्रेम और परिवार"),
}
# Two leading planets this close (percent) may change places in another photo.
_NEAR_TIE = 8
_TIE_NOTE: Tri = (
    "On your face {a} and {b} are almost equal, so read both as your main planets. ",
    "আপনার মুখে {a} ও {b} প্রায় সমান, তাই দুটিকেই আপনার প্রধান গ্রহ হিসেবে পড়ুন। ",
    "आपके चेहरे पर {a} और {b} लगभग बराबर हैं, इसलिए दोनों को अपना मुख्य ग्रह मानकर पढ़ें। ",
)
_PLANET_NOTE: Tri = (
    "This order comes from single features. The type under the five elements comes from the build of the whole face, so the two may name different planets.",
    "এই ক্রম আলাদা আলাদা অঙ্গ দেখে ঠিক হয়। পঞ্চ তত্ত্বের ধরনটি পুরো মুখের গড়ন দেখে, তাই দুটিতে আলাদা গ্রহ আসতে পারে।",
    "यह क्रम अलग-अलग अंगों से तय होता है। पंच तत्व का प्रकार पूरे चेहरे की बनावट से आता है, इसलिए दोनों में अलग ग्रह आ सकते हैं।",
)


def _tri(prefix: str, value: Tri) -> dict[str, str]:
    return {f"{prefix}_en": value[0], f"{prefix}_bn": value[1], f"{prefix}_hi": value[2]}


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _place(metric: str, value: float) -> float:
    """Share of the calibration portraits below this value, 0..1."""
    knots = _DECILES[metric]
    if value <= knots[0]:
        return 0.0
    if value >= knots[-1]:
        return 1.0
    i = bisect_right(knots, value) - 1
    return (i + (value - knots[i]) / (knots[i + 1] - knots[i])) / 10


def _level(percent: int) -> str:
    return "high" if percent >= 65 else "low" if percent <= 35 else "mid"


def _planets(m: dict[str, Any], scores: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[tuple[float, str, int]] = []
    for planet, signs in _PLANET_SIGNS.items():
        parts = []
        for sign in signs:
            value = _number(m.get(sign[1:]))
            if value is None:
                return []
            place = _place(sign[1:], value)
            parts.append(place if sign[0] == "+" else 1 - place)
        if planet in _BHUTA_OF:
            score = _number(scores.get(_BHUTA_OF[planet]))
            if score is None:
                return []
            # The element is the older rule for these five, so it counts twice.
            parts += [score / 100] * 2
        mean, spread = _PLANET_NORMS[planet]
        z = (sum(parts) / len(parts) - mean) / spread
        percent = min(99, max(1, round(50 * (1 + erf(z / sqrt(2))))))
        out.append((z, planet, percent))
    out.sort(reverse=True)

    # The planet named by the dominant element is never called the quiet one.
    named = max(scores, key=lambda k: _number(scores[k]) or 0)
    quiet = next(p for _, p, _ in reversed(out) if _BHUTA_OF.get(p) != named)
    return [
        {
            "id": planet, "percent": percent, "level": _level(percent),
            "role": "lead" if i == 0 else "second" if i == 1 else "quiet" if planet == quiet else "other",
            **_tri("name", PLANETS[planet]),
            **{k: v for key, text in PLANET_FACE[planet].items() for k, v in _tri(key, text).items()},
        }
        for i, (_, planet, percent) in enumerate(out)
    ]


def _planet_note(planets: list[dict[str, Any]]) -> Tri:
    first, second = planets[0], planets[1]
    if first["percent"] - second["percent"] > _NEAR_TIE:
        return _PLANET_NOTE
    pair = (PLANETS[first["id"]], PLANETS[second["id"]])
    lines = [
        tie.format(a=pair[0][i], b=pair[1][i]) + note
        for i, (tie, note) in enumerate(zip(_TIE_NOTE, _PLANET_NOTE, strict=True))
    ]
    return (lines[0], lines[1], lines[2])


def _palaces(patches: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for pid, name, place, governs, clear, normal, dull, spots in PALACES:
        seen = [patches[s] for s in spots if patches.get(s)]
        if not seen:
            continue
        state = "dull" if "dull" in seen else "normal" if "normal" in seen else "clear"
        out.append({
            "id": pid, "state": state, **_tri("name", name), **_tri("place", place),
            **_tri("governs", governs),
            **_tri("text", {"clear": clear, "normal": normal, "dull": dull}[state]),
        })
    return out


def _symmetry(m: dict[str, Any], options: set[str], traits: set[str]) -> dict[str, Any] | None:
    values = [(k, _number(m.get(k))) for k in ("eye_asym", "lip_asym", "nose_dev")]
    if any(v is None for _, v in values):
        return None
    # A part is called uneven only where the feature card says so too.
    uneven = [
        part for part, on in (
            ("eye_asym", "eyes:uneven" in options),
            ("lip_asym", "lips:uneven" in options),
            ("side_balance", bool({"side.left", "side.right"} & traits)),
        ) if on
    ]
    spread = sum(_place(k, abs(v)) for k, v in values if v is not None) / len(values)
    if len(uneven) >= 2 or spread > 0.85:
        level = "low"
    elif not uneven and "nose:deviated" not in options and spread < 0.45:
        level = "high"
    else:
        level = "mid"
    title, text = SYMMETRY[level]
    return {
        "level": level, **_tri("title", title), **_tri("text", text),
        "parts": [
            {"id": p, **_tri("name", UNEVEN_PART[p][0]), **_tri("text", UNEVEN_PART[p][1])}
            for p in uneven
        ],
    }


def _topics(sections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from app.data.face_rule_text import FEATURE_NAMES, RULE_TEXT

    out = []
    for topic, name in TOPIC_NAMES.items():
        items = []
        for s in sections:
            key = f"{s.get('feature')}:{s.get('option')}"
            text = FACETS.get(key, {}).get(topic)
            feature = FEATURE_NAMES.get(str(s.get("feature")))
            if text and feature and key in RULE_TEXT:
                option = (str(s.get("label") or ""), *RULE_TEXT[key]["label"])
                items.append({"key": key, **_tri("feature", feature), **_tri("option", option),
                              **_tri("text", text)})
        if items:
            out.append({"id": topic, **_tri("title", name), "items": items})
    return out


def _measures(m: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for key, (name, low, high) in MEASURES.items():
        value = _number(m.get(key))
        if value is None:
            continue
        percent = min(99, max(1, round(100 * _place(key, value))))
        level = _level(percent)
        middle: Tri = ("in the middle range: balanced", "মাঝামাঝি: সুষম", "बीच की श्रेणी: संतुलित")
        out.append({"id": key, "percent": percent, "level": level, **_tri("name", name),
                    **_tri("text", {"low": low, "high": high, "mid": middle}[level])})
    return out


def _elements(scores: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for key, raw in scores.items():
        score, eid = _number(raw), key.split(" ")[0].lower()
        if score is None or eid not in BHUTA:
            continue
        about, high, low, middle = BHUTA[eid]
        level = "high" if score >= 60 else "low" if score <= 40 else "mid"
        out.append({"id": eid, "score": round(score), "level": level,
                    **_tri("name", BHUTA_NAMES[eid]), **_tri("about", about),
                    **_tri("text", {"high": high, "low": low, "mid": middle}[level])})
    return sorted(out, key=lambda e: -e["score"])


def feature_tip(key: str) -> dict[str, str]:
    """The practical suggestion of one `feature:option`, or nothing."""
    text = FACETS.get(key, {}).get("tip")
    return _tri("tip", text) if text else {}


def build_details(reading: dict[str, Any], measurement_version: str | None = MEASURED_WITH) -> dict[str, Any]:
    """Everything this face says beyond the feature cards. Safe on partial data."""
    raw = reading.get("measurements")
    # Older measuring methods are on another scale and cannot be compared.
    m = raw if isinstance(raw, dict) and measurement_version == MEASURED_WITH else {}
    sections = [s for s in reading.get("sections") or [] if isinstance(s, dict)]
    pancha = reading.get("pancha_mahabhuta")
    scores = pancha.get("scores") if isinstance(pancha, dict) else None
    scores = scores if isinstance(scores, dict) else {}
    insights = reading.get("face_insights")
    insights = insights if isinstance(insights, dict) else {}
    patches = insights.get("patches")
    options = {f"{s.get('feature')}:{s.get('option')}" for s in sections}
    traits = {str(t.get("id")) for t in insights.get("traits") or [] if isinstance(t, dict)}
    planets = _planets(m, scores) if m and scores else []
    return {
        "topics": _topics(sections),
        "planets": planets,
        **(_tri("planet_note", _planet_note(planets)) if planets else {}),
        "palaces": _palaces(patches) if isinstance(patches, dict) else [],
        "symmetry": _symmetry(m, options, traits) if m else None,
        "measures": _measures(m),
        "elements": _elements(scores),
    }


def enrich_insights(insights: Any) -> dict[str, Any] | None:
    """`face_insights` with the longer line of every part; the input is not changed."""
    if not isinstance(insights, dict):
        return None
    out = dict(insights)

    def rows(name: str, add: Any, source: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        box = insights if source is None else source
        return [{**r, **add(r)} for r in box.get(name) or [] if isinstance(r, dict)]

    def more(table: dict[str, Any], key: Any, *names: str) -> dict[str, str]:
        row = table.get(str(key))
        return {k: v for n, t in zip(names, row, strict=True) for k, v in _tri(n, t).items()} if row else {}

    def age(r: dict[str, Any]) -> dict[str, str]:
        state = str(r.get("state"))
        text = AGE_TEXT.get(str(r.get("id")), {}).get(state)
        return _tri("text", text) if text else {}

    out["traits"] = rows("traits", lambda r: _tri("more", TRAIT_MORE[r["id"]]) if r.get("id") in TRAIT_MORE else {})
    out["ages"] = rows("ages", age)
    out["chakras"] = rows("chakras", lambda r: more(CHAKRA_MORE, r.get("id"), "balanced", "low"))
    out["remedies"] = rows(
        "remedies",
        lambda r: {"steps": [_tri("text", s) for s in REMEDY_STEPS.get(str(r.get("id")), ())]},
    )
    if isinstance(health := insights.get("health"), dict):
        out["health"] = {
            **health, "zones": rows("zones", lambda r: more(HEALTH_MORE, r.get("id"), "sign", "care"), health),
        }
    if isinstance(forehead := insights.get("forehead"), dict):
        def line(r: dict[str, Any]) -> dict[str, str]:
            row = LINE_MORE.get(str(r.get("planet")))
            return {**_tri("about", row[0]), **_tri("more", row[1 if r.get("clear") else 2])} if row else {}

        out["forehead"] = {**forehead, "lines": rows("lines", line, forehead)}
    return out
