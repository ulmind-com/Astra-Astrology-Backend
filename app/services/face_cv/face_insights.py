"""What the client's face-reading course says about THIS face.

Takes numbers already measured from the photo and picks the readings that
apply (`app/data/face_course_photo.py`). Nothing is guessed: a measurement that
is missing simply produces no reading, and an ordinary value says so only where
the course has a reading for "ordinary".

The cut-offs are percentiles of 98 frontal portraits measured with this same
code (roughly the outer 7-15% on each side), because the course describes
shapes in words and gives no numbers.

Everything returned is plain JSON with `_en`, `_bn` and `_hi` fields.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any

from app.data.face_course_photo import (
    AGE_REGIONS,
    BREAKS,
    BUILDS,
    CHAKRAS,
    CHIN_REMEDY_MEN,
    ELEMENT_NAMES,
    HEALTH_HINT,
    HEALTH_NOTE,
    HEALTH_ZONES,
    LINE_COMBOS,
    PAIR_COURSE,
    PAIR_GENERAL,
    PHOTO,
    PLANET_LINES,
    PLANETS,
    REGION_STATE,
    REMEDIES,
    SKIN_SIGNS,
    TOPICS,
    Tri,
)

# 2: `patches` kept, so the twelve life areas can be read from a saved scan.
INSIGHTS_VERSION = 2

# Lightness against the face's own skin: (10th, 50th percentile), and the 90th
# percentile of redness, for each patch of `course_measure.REGIONS`.
_TONE: dict[str, tuple[float, float, float]] = {
    "forehead_top": (-15, 4, 1.2),
    "forehead_mid": (-3, 8, 0.8),
    "forehead_low": (-32, -4, 3.2),
    "glabella": (-18, 2, 2.9),
    "above_brows": (-28, -9, 2.6),
    "below_brows": (-112, -36, 3.2),
    "temples": (-84, -42, 4.8),
    "under_eyes": (-44, -11, 5.2),
    "nose_bridge": (-2, 7, 1.1),
    "nose_tip": (-1, 8, 2.8),
    "nose_wings": (-49, -15, 6.8),
    "cheeks": (-16, -5, 6.1),
    "lower_cheeks": (-46, -25, 8.3),
    "upper_lip": (-66, -7, 2.8),
    "chin": (-27, 0, 3.6),
}

# Median and upper spread (85th − 50th percentile) of each feature's size.
_FEATURE_SIZE: dict[str, tuple[str, float, float]] = {
    "eyes": ("eye_size", 0.205, 0.013),
    "nose": ("nose_size", 0.082, 0.008),
    "lips": ("lip_thick", 0.368, 0.077),
    "forehead": ("forehead_h", 0.205, 0.015),
    "chin": ("chin_h", 0.207, 0.032),
    "cheeks": ("cheek_full", 0.895, 0.019),
}

# Turning the photo left-to-right turns these into each other.
_MIRROR = {
    "side.right": "side.left",
    "side.left": "side.right",
    "nose_tilt.right": "nose_tilt.left",
    "nose_tilt.left": "nose_tilt.right",
}


def tri(prefix: str, value: Tri) -> dict[str, str]:
    return {f"{prefix}_en": value[0], f"{prefix}_bn": value[1], f"{prefix}_hi": value[2]}


@lru_cache(maxsize=1)
def _main_rules() -> dict[str, list[dict[str, Any]]]:
    """The measured options of the main feature cards, strongest first."""
    from app.data.face_rules_seed import RULES

    out: dict[str, list[dict[str, Any]]] = {}
    for rule in sorted(RULES, key=lambda r: -r.get("priority", 0)):
        if rule.get("conditions"):
            out.setdefault(str(rule["feature"]), []).append(rule)
    return out


def _main_options(feature: str, m: dict[str, float]) -> list[str]:
    """What the main card of this feature may say of the same face."""
    return [
        rule["option"]
        for rule in _main_rules().get(feature, [])
        if all(
            m.get(c["metric"]) is not None
            and (c.get("min") is None or m[c["metric"]] >= c["min"])
            and (c.get("max") is None or m[c["metric"]] <= c["max"])
            for c in rule["conditions"]
        )
    ]


_SHAPE_ELEMENT = {
    "round": "water",
    "square": "earth",
    "long": "wood",
    "triangular": "fire",
    "heart": "metal",
    "diamond": "metal",
    "oval": "metal",
}


def face_element(m: dict[str, float]) -> str | None:
    """Wood, fire, earth, metal or water, from the shape named on the main card."""
    if any(m.get(k) is None for k in ("wh_ratio", "jaw_cheek", "brow_cheek")):
        return None
    return _SHAPE_ELEMENT[(_main_options("face_shape", m) or ["oval"])[0]]


# A finer trait is left out when the main card of the same face says the opposite.
_OPPOSITE: dict[str, tuple[str, set[str]]] = {
    "zone.mental_large": ("forehead", {"low"}),
    "zone.mental_small": ("forehead", {"high", "broad_high"}),
    "brow_density.light": ("eyebrows", {"thick"}),
    "brow_density.dense": ("eyebrows", {"thin"}),
    "nose_size.small": ("nose", {"long", "long_straight", "broad"}),
    "nose_size.big": ("nose", {"short", "narrow", "small_nostrils"}),
    "lip_balance.even": ("lips", {"uneven"}),
}


def _agrees(trait_id: str, m: dict[str, float]) -> bool:
    feature, options = _OPPOSITE.get(trait_id, ("", set()))
    return not (options and options & set(_main_options(feature, m)))


def _feature_scores(m: dict[str, float], course: dict[str, Any]) -> dict[str, float]:
    both = {**m, **{k: v for k, v in course.items() if isinstance(v, (int, float))}}
    # A smile thins the lips and lifts the cheeks, so they are not compared then.
    smiling = float(course.get("mouth_open") or 0) > 0.08
    return {
        name: (both[key] - mid) / spread
        for name, (key, mid, spread) in _FEATURE_SIZE.items()
        if key in both and not (smiling and name in ("lips", "cheeks"))
    }


def _trait_ids(
    m: dict[str, float], c: dict[str, Any], tri_zone: dict[str, Any] | None
) -> list[str]:
    ids: list[str] = []

    def band(key: str, low: float | None, high: float | None, below: str | None, above: str | None,
             middle: str | None = None) -> None:
        v = c.get(key)
        if v is None:
            return
        if high is not None and v > high:
            picked = above
        elif low is not None and v < low:
            picked = below
        else:
            picked = middle
        if picked:
            ids.append(picked)

    sizes = _feature_scores(m, c)
    if sizes:
        ids.append(f"standout.{max(sizes, key=sizes.get)}")
    element = face_element(m)
    if element:
        ids.append(f"element.{element}")
    band("side_balance", -0.08, 0.07, "side.left", "side.right", "side.even")

    if tri_zone:
        zones: list[str] = []
        up, mid, low = (tri_zone.get(k) for k in ("upper_pct", "middle_pct", "lower_pct"))
        # Without a visible hairline the upper zone is an estimate: not read.
        if up is not None and tri_zone.get("upper_zone_source") == "hairline":
            if up > 31.9:
                zones.append("zone.mental_large")
            elif up < 25.7:
                zones.append("zone.mental_small")
        if mid is not None:
            if mid > 39.3:
                zones.append("zone.social_large")
            elif mid < 34.5:
                zones.append("zone.social_small")
        if low is not None:
            if low > 36.9:
                zones.append("zone.physical_large")
            elif low < 31.3:
                zones.append("zone.physical_small")
        ids += zones or ["zone.even"]

    band("brow_set", 0.71, 0.89, "brow_set.low", "brow_set.high", "brow_set.normal")
    band("brow_density", 0.185, 0.55, "brow_density.light", "brow_density.dense")
    thirds = {k: c.get(f"brow_{k}") for k in ("plan", "manage", "act")}
    if all(v is not None for v in thirds.values()):
        # The outer end is naturally thinner; compare each part with its own usual.
        usual = {"plan": 0.452, "manage": 0.454, "act": 0.236}
        lead = {k: thirds[k] / usual[k] for k in usual}
        best = max(lead, key=lead.get)
        if lead[best] - sorted(lead.values())[-2] > 0.08:
            ids.append(f"brow_part.{best}")
    band("brow_rise", None, 0.045, None, "brow_line.up")
    band("nose_set", 0.408, 0.441, "nose_set.low", "nose_set.high")
    band("nose_size", 0.0755, 0.0905, "nose_size.small", "nose_size.big")
    band("nose_lean", -0.05, 0.05, "nose_tilt.right", "nose_tilt.left")
    band("philtrum_len", None, 0.098, None, "philtrum.long")
    band("philtrum_flare", 0.92, 1.07, "philtrum.narrowing", "philtrum.widening")
    if not ({"philtrum.narrowing", "philtrum.widening"} & set(ids)):
        band("philtrum_w", 0.284, 0.303, "philtrum.small", "philtrum.broad")
    band("lip_bow", None, 0.034, None, "philtrum.sharp_m")
    if float(c.get("mouth_open") or 0) <= 0.08:
        band("mouth_pupil", 0.73, 0.90, "mouth.small", "mouth.big")
        band("lip_ratio", 0.80, 0.97, "lip_balance.upper_thin", "lip_balance.upper_full",
             "lip_balance.even")
    right, left = c.get("cheek_line_right"), c.get("cheek_line_left")
    if right is not None and left is not None:
        if abs(right - left) > 0.06:
            ids.append("cheek_line.uneven")
        elif (right + left) / 2 > 0.05:
            ids.append("cheek_line.deep")
        else:
            ids.append("cheek_line.faint")
    return [i for i in ids if _agrees(i, m)]


def _trait(trait_id: str) -> dict[str, Any]:
    topic = trait_id.split(".")[0]
    title, text = PHOTO[trait_id]
    out: dict[str, Any] = {
        "id": trait_id, "topic": topic,
        **tri("topic", TOPICS[topic]), **tri("title", title), **tri("text", text),
    }
    if other := _MIRROR.get(trait_id):
        out |= {**tri("mirror_title", PHOTO[other][0]), **tri("mirror_text", PHOTO[other][1])}
    return out


def patch_state(regions: dict[str, Any], patch: str) -> str | None:
    """clear, normal or dull; None when the patch was not seen or hair covers it."""
    from app.services.face_cv.course_measure import beard_hides

    tone = regions.get(patch)
    if not tone:
        return None
    low, mid, red = _TONE[patch]
    if beard_hides(patch, tone) or (patch.startswith("forehead") and tone["dl"] < low - 25):
        return None
    if tone["dl"] < low or tone["da"] > red:
        return "dull"
    return "clear" if tone["dl"] >= mid else "normal"


def _worst(states: list[str | None]) -> str | None:
    seen = [s for s in states if s]
    if not seen:
        return None
    return "dull" if "dull" in seen else "normal" if "normal" in seen else "clear"


def read_forehead(lines: list[dict[str, Any]]) -> dict[str, Any]:
    """Planet of each line, then the combinations the course names.

    `lines` carry `planet` (set by height in `forehead_analyzer`) and
    `is_continuous`.
    """
    clear = {ln["planet"]: bool(ln["is_continuous"]) for ln in lines if ln.get("planet") in PLANETS}
    combos: list[str] = []
    broken = sum(1 for ln in lines if not ln["is_continuous"])
    if not lines:
        combos.append("none")
    if all(clear.get(p) for p in ("saturn", "jupiter", "mars")):
        combos.append("fortunate")
    elif len(lines) == 3 and broken == 0:
        combos.append("three_clear")
    if len(lines) >= 3 and broken * 3 >= len(lines) * 2:
        combos.append("many_broken")
    if clear.get("saturn") and clear.get("jupiter") is False:
        combos.append("saturn_jupiter_wavy")
    if clear.get("saturn") and clear.get("mars") is False:
        combos.append("saturn_mars_wavy")
    if clear.get("saturn") is False and clear.get("jupiter") is False:
        combos.append("saturn_jupiter_broken")
    if "sun" in clear and "moon" in clear:
        combos.append("sun_moon")
    return {
        "lines": [
            {
                "planet": p, "clear": ok, **tri("name", PLANETS[p]),
                **tri("text", PLANET_LINES[p][0 if ok else 1]),
            }
            for p, ok in clear.items()
        ],
        "combos": [
            {"id": k, **tri("title", LINE_COMBOS[k][0]), **tri("text", LINE_COMBOS[k][1])}
            for k in combos
        ],
    }


def _remedy_ids(sizes: dict[str, float], ids: list[str], regions: dict[str, Any], m: dict) -> list[str]:
    """Remedies for what this face shows, most specific first; at most four."""
    dull = {p for p in _TONE if patch_state(regions, p) == "dull"}
    out: list[str] = []

    def add(key: str, when: bool) -> None:
        if when and key not in out:
            out.append(key)

    add("forehead", bool(dull & {"forehead_top", "forehead_mid"}))
    add("eyes", "under_eyes" in dull)
    add("nose", bool(dull & {"nose_tip", "nose_bridge"}))
    add("brows", bool({"brow_set.low", "brow_density.light"} & set(ids)))
    add("smile", float(m.get("lip_corner") or 0) <= -0.075)
    add("skin", len(dull) >= 3)
    if sizes:
        weakest = {"eyes": "eyes", "nose": "nose", "lips": "smile", "chin": "chin",
                   "cheeks": "exercise", "forehead": "forehead"}
        for name in sorted(sizes, key=sizes.get)[:2]:
            add(weakest[name], True)
    return out[:4]


def _remedy_text(key: str, gender: str | None) -> Tri:
    en, bn, hi = REMEDIES[key][1]
    if key != "chin" or gender != "male":
        return en, bn, hi
    return en + CHIN_REMEDY_MEN[0], bn + CHIN_REMEDY_MEN[1], hi + CHIN_REMEDY_MEN[2]


def build_insights(
    measurements: dict[str, float],
    course: dict[str, Any] | None = None,
    tri_zone: dict[str, Any] | None = None,
    forehead_lines: list[dict[str, Any]] | None = None,
    gender: str | None = None,
) -> dict[str, Any]:
    """The course reading of one face, ready to store and to show."""
    c = course or {}
    regions = c.get("regions") or {}
    ids = _trait_ids(measurements, c, tri_zone)
    sizes = _feature_scores(measurements, c)
    element = face_element(measurements)

    ages = []
    for rid, span, name, theme, patches in AGE_REGIONS:
        state = _worst([patch_state(regions, p) for p in patches])
        if state:
            ages.append({
                "id": rid, "from_age": span[0] if span else None, "to_age": span[1] if span else None,
                "state": state, **tri("name", name), **tri("theme", theme),
                **tri("text", REGION_STATE[state]),
            })

    signs = []
    for sid, (patch, title, good, care) in SKIN_SIGNS.items():
        state = patch_state(regions, patch)
        if state in ("clear", "dull"):
            signs.append({"id": sid, "state": state, **tri("title", title),
                          **tri("text", good if state == "clear" else care)})

    health = [
        {
            "id": hid, "flag": patch_state(regions, patch) == "dull" if patch else False,
            **tri("area", area), **tri("organ", organ),
        }
        for hid, area, organ, patch in HEALTH_ZONES
    ] if regions else []

    chakras = [
        {
            "id": cid, "color": color, "flag": patch_state(regions, patch) == "dull" if patch else False,
            **tri("name", name), **tri("place", place), **tri("theme", theme), **tri("care", care),
        }
        for cid, name, place, theme, care, color, patch in CHAKRAS
    ] if regions else []

    return {
        "version": INSIGHTS_VERSION,
        "element": element,
        **(tri("element_name", ELEMENT_NAMES[element]) if element else {}),
        "traits": [_trait(i) for i in ids],
        "forehead": read_forehead(forehead_lines) if forehead_lines is not None else None,
        "ages": ages,
        "skin_signs": signs,
        "patches": {p: state for p in _TONE if (state := patch_state(regions, p))},
        "health": {**tri("note", HEALTH_NOTE), **tri("hint", HEALTH_HINT), "zones": health}
        if health else None,
        "chakras": chakras,
        "remedies": [
            {"id": k, **tri("title", REMEDIES[k][0]), **tri("text", _remedy_text(k, gender))}
            for k in _remedy_ids(sizes, ids, regions, measurements)
        ],
    }


def pair_elements(
    a: dict[str, float], b: dict[str, float],
    gender_a: str | None = None, gender_b: str | None = None,
) -> dict[str, Any] | None:
    """How two face elements get on, by the course's own table.

    A traditional side note of its own: it never enters the couple score.
    """
    ea, eb = face_element(a), face_element(b)
    if ea is None or eb is None:
        return None
    if ea == eb:
        relation = "same"
    elif BUILDS[ea] == eb or BUILDS[eb] == ea:
        relation = "builds"
    else:
        assert BREAKS[ea] == eb or BREAKS[eb] == ea
        relation = "breaks"
    couple = None
    if gender_a == "female" and gender_b == "male":
        couple = PAIR_COURSE.get((ea, eb))
    elif gender_a == "male" and gender_b == "female":
        couple = PAIR_COURSE.get((eb, ea))
    return {
        "a": ea, "b": eb, "relation": relation,
        **tri("a_name", ELEMENT_NAMES[ea]), **tri("b_name", ELEMENT_NAMES[eb]),
        **tri("text", PAIR_GENERAL[relation]),
        **(tri("couple", couple) if couple else {}),
    }


# ---------------------------------------------------------------- answers the person gives
def trait_catalogue() -> dict[str, Any]:
    """Questions for what a front photo cannot show, and the moles elsewhere."""
    from app.data.face_course_ask import GROUPS, QUESTIONS
    from app.data.face_course_moles import BODY, OFF_FACE_POINTS

    return {
        "groups": [{"id": g, **tri("name", name)} for g, name in GROUPS.items()],
        "questions": [
            {
                "id": qid, "group": group, **tri("question", question),
                "options": [{"id": oid, **tri("name", name)} for oid, name, _ in options],
            }
            for qid, group, question, options in QUESTIONS
        ],
        "body_moles": [
            *({"id": f"point_{p}", **tri("name", name)} for p, name in OFF_FACE_POINTS.items()),
            *({"id": k, **tri("name", v["name"])} for k, v in BODY.items()),
        ],
    }


_WHO = {"f": ("Woman", "নারী", "महिला"), "m": ("Man", "পুরুষ", "पुरुष")}


def interpret_traits(
    answers: dict[str, str], body_moles: list[str], gender: str | None = None
) -> list[dict[str, Any]]:
    """Readings for the chosen answers, in the catalogue's order. Unknown ids are skipped."""
    from app.data.face_course_ask import INDEX, QUESTIONS
    from app.data.face_course_moles import BODY, OFF_FACE_POINTS, POINTS

    places = {f"point_{p}": {**POINTS[p], "name": name} for p, name in OFF_FACE_POINTS.items()} | BODY
    out = []
    for qid, group, question, _ in QUESTIONS:
        picked = INDEX[qid].get(answers.get(qid) or "")
        if picked:
            out.append({
                "id": f"{qid}.{answers[qid]}", "group": group, **tri("question", question),
                **tri("title", picked[0]), **tri("text", picked[1]),
            })
    key = {"female": "f", "male": "m"}.get(gender or "")
    for mole, row in places.items():
        if mole not in body_moles:
            continue
        text = row.get(key) or row.get("b")
        if text is None:
            # Read differently for women and men, and the person has not said which.
            texts = [
                " · ".join(f"{who[i]}: {row[g][i]}" for g, who in _WHO.items() if g in row)
                for i in range(3)
            ]
            text = (texts[0], texts[1], texts[2])
        out.append({"id": f"mole.{mole}", "group": "body_moles",
                    **tri("title", row["name"]), **tri("text", text)})
    return out
