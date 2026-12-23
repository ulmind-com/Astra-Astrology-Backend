"""The AI astrologer's feature tools agree with each other and with the app's pages.

The client's requirement is that the chat never contradicts itself or a page:
one birth gives one lagna, one moon sign, one nakshatra and one set of dasha
dates whichever tool the model happens to call.
"""

from __future__ import annotations

import json
import re

import pytest

from app.schemas.astrology import KundliCalculateRequest
from app.services.ai import feature_tools, groq_service, router
from app.services.astrology.kundli_service import calculate_kundli

#: A morning birth: the case the "PM" schema default used to turn into 22:30.
MORNING = {
    "name": "Test",
    "gender": "male",
    "day": 15,
    "month": 8,
    "year": 1990,
    "hour": 10,
    "minute": 30,
    "place": "Kolkata",
    "lat": 22.5726,
    "lon": 88.3639,
}


async def _run(name: str, args: dict, lang: str = "en", stored: dict | None = None) -> dict:
    raw, _ = await groq_service._execute_local_tool(name, dict(args), lang, None, stored)
    return json.loads(raw)


def _page_lagna() -> str:
    """What the Kundli page shows for the same birth (it sends a 24-hour clock)."""
    resp = calculate_kundli(
        KundliCalculateRequest(
            name="Test", day=15, month=8, year=1990, hour=10, minute=30, period="24H",
            latitude=22.5726, longitude=88.3639, timezone=5.5, place="Kolkata",
        )
    )  # fmt: skip
    return groq_service._sign_name(resp.d1_asc_sign, "en")


@pytest.mark.asyncio
async def test_morning_birth_is_not_read_as_evening():
    chart = await _run("calculate_kundli_tool", MORNING)
    assert chart["ascendant_sign"] == _page_lagna() == "Libra"


@pytest.mark.asyncio
async def test_every_tool_names_the_same_lagna_moon_and_nakshatra():
    chart = await _run("calculate_kundli_tool", MORNING)
    nak = await _run("nakshatra_rashi_tool", {}, stored=MORNING)
    gochar = await _run("calculate_gochar_tool", {}, stored=MORNING)
    kp = await _run("calculate_kp_tool", {}, stored=MORNING)

    assert (
        chart["ascendant_sign"] == nak["lagna"] == gochar["natal_lagna"] == kp["cusps"]["1st"]["sign"]
    )
    assert chart["moon_sign"] == nak["moon_sign"] == gochar["natal_moon_sign"]
    assert chart["moon_nakshatra"] == nak["nakshatra"]


@pytest.mark.asyncio
async def test_dasha_tool_dates_match_the_birth_chart():
    chart = await _run("calculate_kundli_tool", MORNING)
    dasha = await _run("dasha_periods_tool", {}, stored=MORNING)

    running = dasha["running"]
    cur = chart["current_dasha"]
    assert running["ad_start"] == cur["runs_from"] and running["ad_end"] == cur["runs_until"]
    md = next(t for t in chart["dashas_timeline"] if t["is_current"])
    assert (running["md_start"], running["md_end"]) == (md["start"], md["end"])

    # Pratyantars nest exactly inside the running antardasha.
    pds = dasha["pratyantars_of_running_antardasha"]
    assert pds[0]["start"] == running["ad_start"] and pds[-1]["end"] == running["ad_end"]
    assert sum(p["current"] for p in pds) == 1


@pytest.mark.asyncio
async def test_saved_birth_details_are_used_and_missing_ones_reported():
    assert (await _run("dasha_periods_tool", {}, stored=MORNING)).get("running")
    missing = await _run("dasha_periods_tool", {}, stored=None)
    assert missing["error"] == "birth_details_missing"
    live = await _run("calculate_gochar_tool", {"rashi": 4}, stored=None)
    assert live["mode"] == "live_sky" and len(live["planets"]) >= 9


@pytest.mark.asyncio
async def test_vastu_answers_from_the_compass_engine():
    out = await _run(
        "calculate_vastu_tool",
        {"room": "kitchen", "zone": "NE", "degree": 52, "length": 40, "width": 30},
    )
    assert out["room_zone_effect"]["verdict"] == "avoid"
    assert "SSE" in out["room_placement"]["best_zones"]
    assert out["entrance_pada"]["pada_id"] == "E2"
    assert out["ayadi_shadvarga"]["kshetraphala"] == 133


@pytest.mark.asyncio
async def test_panchang_lists_coming_ekadashis():
    out = await _run(
        "calculate_panchang_muhurat_tool",
        {"date": "2026-12-23", "festival_query": "ekadashi"},
        "bn",
    )
    assert out["sunrise"] and out["rahu_kaal"]["time"] and out["panchang"]["tithi"]
    assert out["festivals_and_vrats"] and all(
        f["category"] == "ekadashi" for f in out["festivals_and_vrats"]
    )
    assert all(f["date"] >= "2026-12-23" for f in out["festivals_and_vrats"])


_DEVANAGARI = re.compile(r"[\u0900-\u0963\u0966-\u097F]")  # the danda is shared with Bengali
_BENGALI = re.compile(r"[\u0980-\u09FF]")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("name", "args", "stored"),
    [
        ("dasha_periods_tool", {}, MORNING),
        ("nakshatra_rashi_tool", {}, MORNING),
        ("calculate_gochar_tool", {}, MORNING),
        ("calculate_vastu_tool", {"room": "toilet", "zone": "SW"}, None),
    ],
)
async def test_bengali_output_carries_no_hindi_script(name, args, stored):
    raw = json.dumps(await _run(name, args, "bn", stored), ensure_ascii=False)
    assert _BENGALI.search(raw)
    assert not _DEVANAGARI.search(raw)


@pytest.mark.asyncio
async def test_tool_outputs_fit_the_free_tier():
    """Every tool result is re-sent on each round; none may swamp the minute's budget."""
    chart = json.dumps(await _run("calculate_kundli_tool", MORNING, "bn"), ensure_ascii=False)
    assert len(chart) < 14_000
    for name, args, stored in (
        ("dasha_periods_tool", {}, MORNING),
        ("calculate_kp_tool", {"topic": "marriage"}, MORNING),
        ("calculate_gochar_tool", {}, MORNING),
        ("calculate_panchang_muhurat_tool", {}, MORNING),
        ("calculate_vastu_tool", {"room": "kitchen", "zone": "SE"}, None),
    ):
        raw = json.dumps(await _run(name, args, "bn", stored), ensure_ascii=False)
        assert len(raw) < 7_000, (name, len(raw))


def test_one_tool_per_feature_and_every_tool_has_a_status():
    names = [t["function"]["name"] for t in groq_service.ASTRO_TOOLS]
    assert len(names) == len(set(names))
    for name in feature_tools.FEATURE_TOOL_NAMES:
        assert name in groq_service._TOOL_STATUS


@pytest.mark.parametrize(
    ("question", "tool"),
    [
        ("আমার এখন কোন দশা চলছে আর অন্তর্দশা কবে শেষ?", "dasha_periods_tool"),
        ("आज का पंचांग और राहुकाल बताइए", "calculate_panchang_muhurat_tool"),
        ("what is my nakshatra and gana", "nakshatra_rashi_tool"),
        ("রান্নাঘর দক্ষিণ-পূর্বে থাকলে বাস্তু মতে কি ঠিক?", "calculate_vastu_tool"),
    ],
)
def test_router_offers_the_matching_tool(question, tool):
    assert tool in router.select_tool_names(question)


def test_vastu_question_gets_no_birth_chart_tools():
    names = router.select_tool_names("210 degree entrance pada and 40x30 feet ayadi vastu")
    assert not set(names) & (feature_tools.CHART_TOOLS | {"calculate_kundli_tool"})


def test_tool_names_never_reach_the_reader():
    reply = "চলছে (১৫-১০-২০২৬ থেকে)【dasha_periods_tool】।\nas per calculate_vastu_tool the kitchen [calculate_kp_tool] is fine"
    clean = groq_service._scrub_internal(reply)
    assert "_tool" not in clean and "【" not in clean
    assert clean.endswith("as per the kitchen is fine")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("question", "expect"),
    [
        ("দীপাবলি কবে?", "2027-10-29"),
        ("होली कब है", "2027-03-22"),
        ("When is the next Ekadashi?", "2027-01-03"),
    ],
)
async def test_festival_named_in_any_language_is_found(question, expect):
    out = await _run(
        "calculate_panchang_muhurat_tool", {"date": "2026-12-23", "festival_query": question}, "bn"
    )
    assert out["festivals_and_vrats"][0]["date"] == expect
