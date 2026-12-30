"""Foreign Travel, Visa and Settlement: from measured signs to a reading.

The index is a plain sum of points for signs that were actually seen, so every
number on the screen can be traced to a line on the hand. Signs that could not be
seen are reported as such and never lower or raise it.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np
from loguru import logger

from app.data import foreign_travel_text as text
from app.services.astrology.vastu_astro import PLANET_LABEL, SIGN_LABEL
from app.services.palm_cv.travel_lines import SIGN_IDS, TravelSigns, read_travel_signs

SIGN_POINTS: dict[str, int] = {
    "life_moon_fork": 35,
    "life_ends_moon": 35,
    "fate_from_moon": 18,
    "life_break_fate_cover": 15,
    "double_life_line": 12,
    "chandra_triangle": 12,
    "bracelet_to_moon": 12,
    "mercury_triangle": 10,
    "chandra_rekha": 10,
    "life_returns_home": 5,
    "moon_cross": 0,
    "moon_grille": 0,
}
_TRAVEL_LINE_POINTS = {1: 12, 2: 20}
_MONTHS: tuple[tuple[str, ...], ...] = (
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    ("জানু", "ফেব্রু", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টে", "অক্টো", "নভে", "ডিসে"),
    ("जन", "फ़र", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अग", "सित", "अक्टू", "नव", "दिस"),
)
_BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


def _put(target: dict[str, Any], key: str, value: text.T3) -> None:
    target[key], target[f"{key}_bn"], target[f"{key}_hi"] = value


def assess_foreign_travel(
    image_rgb: np.ndarray | None,
    landmarks_px: list[tuple[float, float]] | None,
    birth_details: dict[str, Any] | None = None,
    now: datetime | None = None,
) -> tuple[dict[str, Any], TravelSigns]:
    """The complete section, and the raw signs for the rules and the overlay."""
    seen = TravelSigns(signs=dict.fromkeys(SIGN_IDS))
    if image_rgb is not None and landmarks_px:
        try:
            seen = read_travel_signs(image_rgb, landmarks_px)
        except Exception as exc:
            logger.warning(f"travel signs could not be read: {type(exc).__name__}: {exc}")
    return build_result(seen, _kundli(birth_details, now)), seen


def _points(seen: TravelSigns) -> dict[str, int]:
    earned = {k: SIGN_POINTS[k] for k, on in seen.signs.items() if on and k in SIGN_POINTS}
    if "life_moon_fork" in earned and "life_ends_moon" in earned:
        earned["life_ends_moon"] = 5  # two views of the same turn of the life line
    if seen.signs.get("travel_lines"):
        count = len(seen.travel_lines)
        value = _TRAVEL_LINE_POINTS.get(count, 25)
        value -= 4 * sum(1 for line in seen.travel_lines if line["direction"] == "falling")
        earned["travel_lines"] = max(value, 4)
    return earned


def _verdict(seen: TravelSigns, earned: dict[str, int], level: str) -> str:
    on = {k for k, v in seen.signs.items() if v}
    if level == "unreadable":
        return "unreadable"
    if on & {"life_moon_fork", "life_ends_moon"}:
        return "settlement"
    journeys = on & {
        "travel_lines",
        "bracelet_to_moon",
        "double_life_line",
        "chandra_triangle",
        "chandra_rekha",
    }
    if on & {"fate_from_moon", "life_break_fate_cover", "mercury_triangle"}:
        return "work_abroad"
    if "life_returns_home" in on and journeys:
        return "travel_return"
    if len(seen.travel_lines) >= 2 or len(journeys) >= 2 or "double_life_line" in on:
        return "frequent_travel"
    return "short_trip" if journeys else "home_rooted"


def build_result(seen: TravelSigns, kundli: dict[str, Any]) -> dict[str, Any]:
    earned = _points(seen)
    index = min(100, sum(earned.values()))
    areas = {
        "life_line": seen.signs.get("life_moon_fork") is not None,
        "moon_edge": seen.signs.get("travel_lines") is not None,
        "moon_mount": seen.signs.get("fate_from_moon") is not None,
        "mercury_mount": seen.signs.get("mercury_triangle") is not None,
        "wrist": seen.bracelet_count is not None,
    }
    visible = sum(areas.values())
    if index >= 45:
        level = "strong"
    elif index >= 25:
        level = "moderate"
    elif index >= 8:
        level = "mild"
    else:
        # "Nothing there" may only be said when the places were really visible.
        level = (
            "low"
            if areas["life_line"] and areas["moon_edge"] and areas["moon_mount"]
            else "unreadable"
        )

    out: dict[str, Any] = {
        "readable": level != "unreadable",
        "index": index if level != "unreadable" else None,
        "level": level,
        "areas_seen": visible,
        "areas_total": len(areas),
        "areas": areas,
        "bracelet_count": seen.bracelet_count,
    }
    _put(out, "level_label", text.LEVELS[level])
    verdict = _verdict(seen, earned, level)
    out["verdict"] = verdict
    _put(out, "verdict_title", text.VERDICTS[verdict][0])
    _put(out, "verdict_text", text.VERDICTS[verdict][1])
    _put(out, "disclaimer", text.DISCLAIMER)

    signs = []
    for key, (title, meaning, source) in text.PALM_SIGNS.items():
        state = seen.signs.get(key)
        row: dict[str, Any] = {
            "id": key,
            "state": "found" if state else "absent" if state is False else "not_visible",
            "points": earned.get(key, 0),
            "source": source,
        }
        _put(row, "title", title)
        _put(row, "meaning", meaning)
        signs.append(row)
    rank = {"found": 0, "absent": 1, "not_visible": 2}
    out["signs"] = sorted(signs, key=lambda s: (rank[s["state"]], -s["points"]))

    lines = []
    for line in seen.travel_lines:
        row = dict(line)
        _put(row, "period_label", text.PERIODS[line["period"]])
        _put(row, "direction_label", text.DIRECTIONS[line["direction"]])
        lines.append(row)
    out["travel_lines"] = lines

    palm_purposes = []
    if seen.signs.get("fate_from_moon"):
        palm_purposes.append("career")
    if seen.signs.get("mercury_triangle"):
        palm_purposes.append("business")
    if verdict == "settlement":
        palm_purposes.append("residence")
    out["purposes"] = []
    for key in dict.fromkeys(palm_purposes + kundli.pop("purposes", [])):
        row = {"id": key}
        _put(row, "label", text.PURPOSES[key])
        out["purposes"].append(row)

    warnings = [k for k in ("moon_cross", "moon_grille") if seen.signs.get(k)]
    if any(line["crossed"] for line in seen.travel_lines):
        warnings.insert(0, "crossed_line")
    if any(line["direction"] == "falling" for line in seen.travel_lines):
        warnings.append("falling_line")
    if seen.signs.get("chandra_rekha"):
        warnings.append("water")
    out["cautions"] = [_row(text.CAUTIONS[k]) for k in warnings]
    out["remedies"] = [_row(text.REMEDIES[k]) for k in ("moon", "papers")]
    out["check_by_eye"] = []
    for title, meaning, source in text.CHECK_BY_EYE:
        row = {"source": source}
        _put(row, "title", title)
        _put(row, "meaning", meaning)
        out["check_by_eye"].append(row)

    out["kundli"] = kundli
    if kundli.get("status") == "ok" and level != "unreadable":
        palm_high, chart_high = index >= 25, kundli["index"] >= 20
        key = (
            "both_strong"
            if palm_high and chart_high
            else "palm_only"
            if palm_high
            else "chart_only"
            if chart_high
            else "both_low"
        )
        out["agreement"] = key
        _put(out, "agreement_text", text.AGREEMENT[key])
    return out


def apply_to_relationships(
    relationships: dict[str, Any], seen: TravelSigns, section: dict[str, Any]
) -> None:
    """Let the measured signs settle what the four-crease trace could only guess.

    The square frame of the main trace ends before the base of the life line and
    the Moon edge, so its "settles abroad" and "Moon-born fate line" are kept only
    when this module saw them.
    """
    on = seen.signs.get
    if relationships.get("fate_origin") in ("moon", "base"):
        relationships["fate_origin"] = "moon" if on("fate_from_moon") else "base"
    current = relationships.get("earth_variation")
    if current and current != "none":
        if on("life_moon_fork") or on("life_ends_moon"):
            current = "3_foreign_settlement"
        elif on("life_returns_home"):
            current = "4_return_homeland"
        elif on("life_break_fate_cover"):
            current = "6_fate_supported_shift"
        elif current in ("3_foreign_settlement", "4_return_homeland", "6_fate_supported_shift"):
            current = "balanced_roots"
        relationships["earth_variation"] = current
    relationships["foreign_travel_verdict"] = str(section.get("verdict") or "unreadable")


def _row(value: text.T3) -> dict[str, str]:
    row: dict[str, str] = {}
    _put(row, "text", value)
    return row


def _month(when: datetime, language: int) -> str:
    label = f"{_MONTHS[language][when.month - 1]} {when.year}"
    return label.translate(_BN_DIGITS) if language == 1 else label


def _kundli(birth: dict[str, Any] | None, now: datetime | None) -> dict[str, Any]:
    from app.services.astrology import foreign_yoga

    try:
        raw = foreign_yoga.analyse(birth or {}, now)
    except Exception as exc:
        logger.warning(f"foreign yoga skipped: {type(exc).__name__}: {exc}")
        raw = {"status": "unavailable"}
    out: dict[str, Any] = {"status": raw["status"]}
    if raw["status"] != "ok":
        _put(out, "message", text.KUNDLI_STATUS[raw["status"]])
        return out
    index = int(raw["index"])
    level = (
        "strong" if index >= 35 else "moderate" if index >= 20 else "mild" if index >= 10 else "low"
    )
    out |= {"index": index, "level": level, "lagna_index": raw["lagna"] - 1}
    _put(out, "level_label", text.LEVELS[level])
    _put(out, "lagna", SIGN_LABEL[raw["lagna"] - 1])
    _put(out, "moon_sign", SIGN_LABEL[raw["moon_sign"] - 1])
    fired = [k for k in foreign_yoga.RULE_POINTS if raw["rules"].get(k)]
    out["yogas"] = []
    for key in fired:
        row: dict[str, Any] = {"id": key, "points": foreign_yoga.RULE_POINTS[key]}
        _put(row, "title", text.KUNDLI_RULES[key][0])
        _put(row, "meaning", text.KUNDLI_RULES[key][1])
        out["yogas"].append(row)
    out["windows"] = []
    for window in raw["windows"]:
        row = {
            "start": window["start"].date().isoformat(),
            "end": window["end"].date().isoformat(),
            "transit_support": bool(window["transit"]),
        }
        major, minor = PLANET_LABEL[window["major"]], PLANET_LABEL[window["minor"]]
        _put(row, "dasha", tuple(f"{major[i]} - {minor[i]}" for i in range(3)))  # type: ignore[arg-type]
        _put(
            row,
            "label",
            tuple(f"{_month(window['start'], i)} - {_month(window['end'], i)}" for i in range(3)),
        )  # type: ignore[arg-type]
        out["windows"].append(row)
    if not out["windows"]:
        _put(out, "message", text.KUNDLI_STATUS["no_window"])
    purpose_of = {
        "career_abroad": "career",
        "study_abroad": "study",
        "marriage_abroad": "marriage",
        "exchange_4_12": "residence",
        "lord9_in_12": "fortune",
    }
    out["purposes"] = [purpose_of[k] for k in fired if k in purpose_of]
    return out
