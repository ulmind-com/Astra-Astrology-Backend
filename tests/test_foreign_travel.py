"""Foreign travel and settlement: chart rules, palm signs, wording and delivery."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.api.v1.palm_reading import _birth_certainty
from app.data import foreign_travel_text as text
from app.data.palm_i18n import localize_section
from app.data.palm_rules_extra import BN_HI, SEED
from app.data.palm_rules_seed import PALM_RULES_SEED
from app.services.astrology import foreign_yoga
from app.services.palm_cv import travel_lines as tl
from app.services.palm_cv.detector import get_landmarker
from app.services.palm_cv.foreign_travel import (
    apply_to_relationships,
    assess_foreign_travel,
    build_result,
)
from app.services.palm_cv.quality import decode_image
from app.services.palm_reading import build_reading
from app.services.report_store.palm_pdf import generate_palmistry_pdf

NOW = datetime(2026, 12, 24, tzinfo=UTC)
FIXTURE = Path(__file__).parent / "fixtures" / "palm.jpg"
MUMBAI = {
    "birth_date": "1970-09-21",
    "birth_time": "21:45",
    "latitude": 19.076,
    "longitude": 72.8777,
    "timezone_offset": 5.5,
}
VADODARA = {
    "birth_date": "1973-04-19",
    "birth_time": "23:55",
    "latitude": 22.3072,
    "longitude": 73.1812,
    "timezone_offset": 5.5,
}


def _signs(**found) -> tl.TravelSigns:
    """Everything visible and absent, except what the test sets."""
    seen = tl.TravelSigns(signs=dict.fromkeys(tl.SIGN_IDS, False))
    seen.bracelet_count = 2
    for key, value in found.items():
        seen.signs[key] = value
    return seen


def _line(direction="rising", period="early", crossed=False):
    return {
        "length": 0.2,
        "height": 0.4,
        "direction": direction,
        "period": period,
        "crossed": crossed,
    }


# ---------------------------------------------------------------- birth chart


def test_first_worked_example_of_the_reference():
    """Venus-ruled lagna; 9th lord in the 12th, 4th pressed by malefics: always travelling."""
    result = foreign_yoga.analyse(MUMBAI, NOW)
    fired = {k for k, on in result["rules"].items() if on}
    assert result["lagna"] == 2
    assert {"lord9_in_12", "home_afflicted", "nodes_4"} <= fired
    assert result["index"] >= 35


def test_second_worked_example_studied_abroad():
    result = foreign_yoga.analyse(VADODARA, NOW)
    assert result["lagna"] == 9
    assert result["rules"]["study_abroad"]


@pytest.mark.parametrize(
    ("change", "status"),
    [
        ({"birth_date": ""}, "needs_birth_date"),
        ({"birth_date": "not-a-date"}, "needs_birth_date"),
        ({"birth_time_known": False}, "needs_birth_time"),
        ({"birth_place_known": False}, "needs_birth_place"),
        ({"latitude": None}, "needs_birth_place"),
    ],
)
def test_houses_are_never_guessed(change, status):
    assert foreign_yoga.analyse(MUMBAI | change, NOW) == {"status": status}


def test_windows_are_in_the_future_and_in_order():
    windows = foreign_yoga.analyse(VADODARA, NOW)["windows"]
    assert windows
    assert all(w["start"] >= NOW and w["end"] > w["start"] for w in windows)
    assert windows == sorted(windows, key=lambda w: w["start"])


def test_exchange_of_fourth_and_twelfth_lords():
    # Aries lagna: Moon rules the 4th (Cancer), Jupiter the 12th (Pisces).
    signs = dict.fromkeys(foreign_yoga.PLANETS, 2) | {"Moon": 12, "Jupiter": 4}
    fired = foreign_yoga.rules(foreign_yoga.Chart(signs, 1, 350.0))
    assert fired["exchange_4_12"] and fired["lord4_dusthana"] and not fired["home_away_bond"]


def test_birth_certainty():
    given = {"birth_time": "10:20", "latitude": "22.5", "longitude": "88.3"}
    assert _birth_certainty(given) == {"birth_time_known": True, "birth_place_known": True}
    assert not _birth_certainty({})["birth_time_known"]
    assert not _birth_certainty(given | {"birth_time_known": "false"})["birth_time_known"]
    assert not _birth_certainty(given | {"birth_place_known": False})["birth_place_known"]


# ---------------------------------------------------------------- reading


def test_fork_to_the_moon_reads_as_settlement():
    out = build_result(_signs(life_moon_fork=True), {"status": "needs_birth_date"})
    assert (out["verdict"], out["index"]) == ("settlement", 35)


def test_index_is_the_sum_of_the_points_shown():
    seen = _signs(life_moon_fork=True, life_ends_moon=True, travel_lines=True, chandra_rekha=True)
    seen.travel_lines = [_line(), _line("falling", "middle", True)]
    out = build_result(seen, {"status": "needs_birth_date"})
    assert out["index"] == sum(s["points"] for s in out["signs"])
    assert len(out["cautions"]) == 3  # crossed line, falling line, water


def test_no_sign_and_not_visible_are_different_answers():
    clear = build_result(_signs(), {"status": "needs_birth_date"})
    assert (clear["verdict"], clear["index"]) == ("home_rooted", 0)
    hidden = build_result(
        tl.TravelSigns(signs=dict.fromkeys(tl.SIGN_IDS)), {"status": "needs_birth_date"}
    )
    assert (hidden["verdict"], hidden["index"]) == ("unreadable", None)


@pytest.mark.parametrize(
    ("found", "verdict"),
    [
        ({"fate_from_moon": True}, "work_abroad"),
        ({"life_break_fate_cover": True}, "work_abroad"),
        ({"bracelet_to_moon": True}, "short_trip"),
        ({"bracelet_to_moon": True, "life_returns_home": True}, "travel_return"),
        ({"double_life_line": True}, "frequent_travel"),
    ],
)
def test_verdicts(found, verdict):
    assert build_result(_signs(**found), {"status": "needs_birth_date"})["verdict"] == verdict


def test_measured_signs_replace_the_guess_of_the_main_trace():
    guess = {"fate_origin": "moon", "earth_variation": "3_foreign_settlement"}
    apply_to_relationships(guess, _signs(), {"verdict": "home_rooted"})
    assert guess["fate_origin"] == "base"
    assert guess["earth_variation"] == "balanced_roots"
    apply_to_relationships(guess, _signs(life_break_fate_cover=True), {"verdict": "work_abroad"})
    assert guess["earth_variation"] == "6_fate_supported_shift"


def test_the_finding_always_agrees_with_the_card():
    from tests.test_palm_scanning import seeded_rules

    for verdict in set(text.VERDICTS) - {"unreadable"}:
        scan = {"crease_relationships": {"foreign_travel_verdict": verdict}}
        sections, _ = build_reading(scan, seeded_rules())
        mine = [s for s in sections if s.feature == "foreign_travel"]
        assert [s.option for s in mine] == [f"travel_{verdict}"]


# ---------------------------------------------------------------- wording


def _triples(value):
    if isinstance(value, tuple) and len(value) == 3 and all(isinstance(x, str) for x in value):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _triples(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _triples(item)


def test_every_sentence_exists_in_three_clean_languages():
    count = 0
    for name in dir(text):
        if not name.isupper():
            continue
        for en, bn, hi in _triples(getattr(text, name)):
            count += 1
            assert en and bn and hi
            assert not re.search("[\u0900-\u097f\u0980-\u09ff]", en), en
            assert re.search("[\u0980-\u09ff]", bn) and re.search("[\u0900-\u097f]", hi)
            # The danda is shared; no other Devanagari may sit in Bengali, or the reverse.
            assert not re.search("[\u0900-\u0963\u0966-\u097f]", bn), bn
            assert not re.search("[\u0980-\u09ff]", hi), hi
            assert not re.search("[A-Za-z]{2,}", bn + hi), bn
    assert count > 90


def test_new_rules_are_translated():
    for entry in SEED:
        label_bn, meaning_bn, label_hi, meaning_hi = BN_HI[entry["option"]]
        assert re.search("[\u0980-\u09ff]", label_bn) and re.search("[\u0980-\u09ff]", meaning_bn)
        assert re.search("[\u0900-\u097f]", label_hi) and re.search("[\u0900-\u097f]", meaning_hi)
        bn = localize_section(
            {**entry, "feature_label": "", "because": ["earth variation is 3_foreign_settlement"]},
            "bn",
        )
        assert bn["label"] == label_bn and bn["meaning"] == meaning_bn
        assert not re.search("[A-Za-z]", " ".join(bn["because"]))
    assert all(entry in PALM_RULES_SEED for entry in SEED)


# ---------------------------------------------------------------- photographs


@pytest.fixture(scope="module")
def palm():
    image = decode_image(FIXTURE.read_bytes())
    image = image[0] if isinstance(image, tuple) else image
    return image, get_landmarker().detect(image).landmarks_px


def _draw(image, landmarks, lines):
    """Darkens the skin by a fifth along lines given in the hand's own frame."""
    surface = tl.build_surface(image, landmarks)
    out = image.astype(np.float32)
    size = float(np.hypot(*(np.array(landmarks[9][:2]) - np.array(landmarks[0][:2]))))
    for line in lines:
        points = np.array(line, dtype=float)
        t, fine = np.linspace(0, 1, len(points)), np.linspace(0, 1, 80)
        degree = min(2, len(points) - 1)
        u = np.polyval(np.polyfit(t, points[:, 0], degree), fine)
        v = np.polyval(np.polyfit(t, points[:, 1], degree), fine)
        pixels = surface.to_image(np.column_stack([tl._OX + u * tl._UNIT, tl._OY - v * tl._UNIT]))
        mask = np.zeros(image.shape[:2], np.float32)
        cv2.polylines(
            mask,
            [(pixels * 8).astype(np.int32)],
            False,
            1.0,
            max(1, round(0.006 * size)),
            cv2.LINE_AA,
            3,
        )
        mask = cv2.GaussianBlur(mask, (0, 0), max(0.6, 0.002 * size))
        out *= 1 - 0.2 * (mask / mask.max())[..., None]
    return out.clip(0, 255).astype(np.uint8)


def test_a_palm_without_the_signs_reports_none(palm):
    signs = tl.read_travel_signs(*palm).signs
    assert not [k for k, on in signs.items() if on]
    assert signs["travel_lines"] is False  # looked at, not skipped


def test_drawn_signs_are_found(palm):
    image, marks = palm
    life = tl.follow_life_line(tl.build_surface(image, marks))
    joint = life.path[60 + int(np.argmin(np.abs(life.path[60:, 1] - 0.28)))]
    fork = [tuple(joint), (joint[0] + 0.03, joint[1] - 0.09), (joint[0] + 0.10, joint[1] - 0.20)]
    assert tl.read_travel_signs(_draw(image, marks, [fork]), marks).signs["life_moon_fork"]
    # The same split curling back under the thumb is not a road away from home.
    curl = [tuple(joint), (joint[0] + 0.03, joint[1] - 0.12), (joint[0] - 0.05, joint[1] - 0.26)]
    assert not tl.read_travel_signs(_draw(image, marks, [curl]), marks).signs["life_moon_fork"]
    fate = [(0.24, 0.08), (0.12, 0.40), (0.02, 0.85)]
    assert tl.read_travel_signs(_draw(image, marks, [fate]), marks).signs["fate_from_moon"]


def test_missing_hand_gives_an_honest_empty_result():
    out, seen = assess_foreign_travel(None, None, None, NOW)
    assert out["verdict"] == "unreadable" and out["kundli"]["status"] == "needs_birth_date"
    assert seen.drawings == []


# ---------------------------------------------------------------- PDF


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_pdf_has_the_chapter(lang):
    import pymupdf

    seen = _signs(life_moon_fork=True, travel_lines=True)
    seen.travel_lines = [_line()]
    from app.services.palm_cv.foreign_travel import _kundli

    reading = {
        "hand_type": {"type": "Earth"},
        "foreign_travel": build_result(seen, _kundli(MUMBAI, NOW)),
    }
    with pymupdf.open(
        stream=generate_palmistry_pdf(reading, subject_name="Test", lang=lang)
    ) as doc:
        body = " ".join(page.get_text() for page in doc)
    if lang == "en":
        assert "Foreign Travel, Visa" in body and "Settling abroad" in body and "35" in body
    else:
        assert "Settling abroad" not in body and "Moon mount" not in body
    # A reading saved before this section existed still prints.
    assert generate_palmistry_pdf({"hand_type": {"type": "Earth"}}, lang=lang)[:4] == b"%PDF"


# ---------------------------------------------------------------- through the API


@pytest.fixture
async def api(monkeypatch):
    """The palm routes on a database holding only the collections they touch.

    The full `client` fixture creates every collection of the app, and the shared
    test cluster allows 500 in total.
    """
    from beanie import init_beanie
    from fastapi import FastAPI
    from httpx import ASGITransport, AsyncClient
    from pymongo import AsyncMongoClient

    from app.api.dependencies import get_current_user
    from app.api.v1.palm_reading import router
    from app.models.palm_reading import PalmReading, PalmRule
    from app.models.settings import PlatformSettings
    from app.models.user import User
    from app.models.wallet import Wallet
    from app.services import settings as settings_service
    from tests.conftest import TEST_DB_NAME, _mongo_uri

    if _mongo_uri() is None:
        pytest.skip("MONGODB_URI is not set")
    name = f"{TEST_DB_NAME}_palm"
    mongo = AsyncMongoClient(_mongo_uri())
    try:
        await init_beanie(
            database=mongo[name],
            document_models=[PalmReading, PalmRule, PlatformSettings, User, Wallet],
        )
        settings_service.invalidate_settings_cache()
        platform = await settings_service.get_settings()
        platform.palm_reading_coins = 0
        await platform.save()
        user = User(email="palm@test.dev", first_name="Palm")
        await user.insert()
        app = FastAPI()
        app.include_router(router, prefix="/api/v1")
        app.dependency_overrides[get_current_user] = lambda: user
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test/api/v1/palm-reading"
        ) as http:
            yield http
    finally:
        await mongo.drop_database(name)
        await mongo.close()
        settings_service.invalidate_settings_cache()


async def test_scan_save_and_pdf_through_the_api(api):
    import base64

    from app.models.palm_reading import PalmRule

    # A rule already in the database, and one that has since left the seed.
    first = SEED[0]
    await PalmRule(feature="hand_type", option="retired", label="Old", meaning="Old").insert()

    photo = "data:image/jpeg;base64," + base64.b64encode(FIXTURE.read_bytes()).decode()
    sent = await api.post("/scan", json={"image": photo, "language": "bn", **MUMBAI})
    assert sent.status_code == 200, sent.text
    data = sent.json()["data"]
    assert data["status"] == "ok"
    assert await PalmRule.find_one(PalmRule.option == first["option"])  # synced on first use

    travel = data["foreign_travel"]
    assert travel["verdict"] == "home_rooted" and travel["kundli"]["status"] == "ok"
    finding = next(s for s in data["sections"] if s["feature"] == "foreign_travel")
    assert re.search("[\u0980-\u09ff]", finding["translations"]["bn"]["meaning"])
    assert re.search("[\u0900-\u097f]", finding["translations"]["hi"]["meaning"])

    saved = await api.get(f"/mine/{data['reading_id']}")
    assert saved.json()["data"]["foreign_travel"]["verdict"] == "home_rooted"

    pdf = await api.get(f"/mine/{data['reading_id']}/pdf", params={"language": "hi"})
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"

    # No birth time or place sent: the chart part asks for them instead of guessing.
    partial = await api.post("/scan", json={"image": photo, "birth_date": "1970-09-21"})
    assert partial.json()["data"]["foreign_travel"]["kundli"]["status"] == "needs_birth_time"

    nested = await api.post(
        "/scan",
        json={
            "image": photo,
            "birth_details": {"birth_date": "1970-09-21", "birth_time": "21:45"},
        },
    )
    assert nested.json()["data"]["foreign_travel"]["kundli"]["status"] == "needs_birth_place"
