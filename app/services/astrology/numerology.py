"""Canonical Numerology Bridge (AI & Tool Facade).

Delegates all Vedic, Chaldean, Name, and Mobile calculations directly to the
canonical engines (`numerology_engine.py` & `vedic_numerology.py`) so AI tools,
REST APIs, Web, Mobile App, and PDF reports share a single source of truth.
"""

from __future__ import annotations

from typing import Any

from app.services.astrology.numerology_engine import (
    CHALDEAN_MAP,
    MULANK_MASTER,
    calculate_full_numerology,
)
from app.services.astrology.numerology_engine import (
    calculate_bhagyank as _engine_bhagyank,
)
from app.services.astrology.numerology_engine import (
    calculate_mobile_numerology as _engine_mobile,
)
from app.services.astrology.numerology_engine import (
    calculate_mulank as _engine_mulank,
)
from app.services.astrology.numerology_engine import (
    calculate_name_numerology as _engine_name,
)
from app.services.astrology.vedic_numerology import calculate_vedic_numerology


def calculate_mulank(day: int) -> dict[str, Any]:
    """Calculates canonical Mulank (Driver/Psychic Number) from birth day."""
    mulank_num = _engine_mulank(day)
    data = MULANK_MASTER.get(mulank_num, MULANK_MASTER[1])
    return {
        "number": mulank_num,
        "planet": data["planet"],
        "deity": data["deity"],
        "gemstone": data["gemstone"],
        "lucky_colors": data["colors"],
        "unlucky_colors": data["unlucky_colors"],
        "lucky_numbers": data["lucky_numbers"],
        "unlucky_numbers": data["unlucky_numbers"],
        "beej_mantra": data["beej_mantra"],
        "jap_count": data["jap_count"],
        "lucky_days": data["lucky_days"],
        "direction": data["direction"],
        "grains_daan": data["grains_daan"],
        "health_traits": data["health_traits"],
        "profession": data["profession"],
    }


def calculate_bhagyank(day: int, month: int, year: int) -> dict[str, Any]:
    """Calculates canonical Bhagyank (Conductor/Destiny Number) from birth date."""
    birth_date_str = f"{year:04d}-{month:02d}-{day:02d}"
    bhagyank_num = _engine_bhagyank(birth_date_str)
    data = MULANK_MASTER.get(bhagyank_num, MULANK_MASTER[1])
    return {
        "number": bhagyank_num,
        "planet": data["planet"],
        "deity": data["deity"],
        "gemstone": data["gemstone"],
        "direction": data["direction"],
        "beej_mantra": data["beej_mantra"],
        "life_path_advice": f"আপনার জীবনের মূল লক্ষ্য পরিচালিত হয় {data['planet']} দ্বারা। {data['profession']}",
    }


def calculate_chaldean_name(full_name: str, mulank: int = 1, bhagyank: int = 1, language: str = "bn") -> dict[str, Any]:
    """Delegates Chaldean name analysis (including Indic phonetic fallback) to canonical engine."""
    res = _engine_name(full_name, mulank=mulank, bhagyank=bhagyank, language=language)
    first_char = res.letters[0].letter if res.letters else "A"
    return {
        "clean_name": "".join(l.letter for l in res.letters) or full_name.upper(),
        "compound_total": res.compound_number,
        "name_number": res.single_number,
        "compound_name": res.compound_name,
        "first_letter": first_char,
        "first_letter_val": CHALDEAN_MAP.get(first_char, 1),
        "component_breakdown": res.component_breakdown,
        "eligibility": res.name_number_eligibility,
        "overall_verdict": res.overall_name_verdict,
    }


def calculate_mobile_numerology(
    mobile_str: str, mulank: int, bhagyank: int, birth_date_str: str = "", language: str = "bn"
) -> dict[str, Any]:
    """Delegates 10-digit mobile audit to canonical engine (`01/02/03.pdf`)."""
    res = _engine_mobile(
        mobile_str,
        mulank=mulank,
        bhagyank=bhagyank,
        birth_date_str=birth_date_str,
        language=language,
    )
    benefic = [p.pair for p in res.conjunction_pairs if p.category == "Good"]
    malefic = [p.pair for p in res.conjunction_pairs if p.category == "Malefic"]
    return {
        "mobile_number": res.mobile_number,
        "compound_sum": res.total_sum,
        "single_digit": res.single_digit,
        "compatibility_status": res.overall_verdict,
        "mulank_compatibility": res.mulank_compatibility,
        "bhagyank_compatibility": res.bhagyank_compatibility,
        "benefic_pairs_present": benefic,
        "malefic_pairs_present": malefic,
        "warnings_avoid": res.warnings_avoid,
        "fourth_aspects": res.fourth_aspects,
        "charging_direction": res.charging_direction,
        "lucky_pins": res.lucky_pins,
        "compound_verdict": f"{res.compound_quality} — {res.overall_verdict}",
    }


def calculate_vedic_grid(day: int, month: int, year: int) -> dict[str, Any]:
    """Delegates Indian Vedic 3x3 Grid (`3-1-9 / 6-7-5 / 2-8-4`) & 6 Yogas to `vedic_numerology`."""
    birth_date_str = f"{year:04d}-{month:02d}-{day:02d}"
    mulank = _engine_mulank(day)
    bhagyank = _engine_bhagyank(birth_date_str)
    vedic = calculate_vedic_numerology(birth_date_str, mulank, bhagyank)
    counts = {int(c["digit"]): int(c["count"]) for c in vedic["grid_cells"]}
    yogas_map = {y["code"]: bool(y["is_active"]) for y in vedic["yogas"]}
    missing_nums = [int(m["digit"]) for m in vedic["missing_numbers"]]
    return {
        "grid_counts": counts,
        "mulank": mulank,
        "bhagyank": bhagyank,
        "planes": yogas_map,
        "missing_numbers": missing_nums,
        "summary_bn": f"বৈদিক গ্রিডে মূল শক্তি {mulank} (মূলাঙ্ক) ও {bhagyank} (ভাগ্যাঙ্ক)। সক্রিয় যোগ: {', '.join(y['name_bn'] for y in vedic['yogas'] if y['is_active']) or 'নেই'}।",
    }


__all__ = [
    "calculate_mulank",
    "calculate_bhagyank",
    "calculate_chaldean_name",
    "calculate_mobile_numerology",
    "calculate_vedic_grid",
    "calculate_full_numerology",
]
