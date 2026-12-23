"""The live compass categories: client-sourced verdicts and readings for all 16 zones."""

from __future__ import annotations

import re

import pytest

from app.services.astrology import vastu_compass
from app.services.astrology.vastu_zone_effects import ZONE_EFFECTS

BENGALI = re.compile(r"[\u0980-\u09FF]")
# The danda (U+0964, U+0965) is shared punctuation in Bengali and Hindi.
DEVANAGARI = re.compile(r"[\u0900-\u0963\u0966-\u097F]")


def test_every_zone_table_covers_all_16_zones_in_three_languages():
    for key, zones in ZONE_EFFECTS.items():
        assert set(zones) == set(vastu_compass.ZONES_16), key
        for zone, (verdict, en, bn, hi) in zones.items():
            assert verdict in ("best", "good", "neutral", "avoid"), (key, zone)
            assert en and not BENGALI.search(en) and not DEVANAGARI.search(en), (key, zone)
            assert BENGALI.search(bn) and not DEVANAGARI.search(bn), (key, zone)
            assert DEVANAGARI.search(hi) and not BENGALI.search(hi), (key, zone)


def test_all_38_categories_list():
    cats = vastu_compass.list_categories("en")
    assert len(cats) == 38
    assert len({c["slug"] for c in cats}) == 38
    for c in cats:
        assert c["best_directions"], c["slug"]
        assert not set(c["best_directions"]) & set(c["avoid_directions"]), c["slug"]


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_no_language_leaks_in_any_reading(lang):
    other = {"en": (BENGALI, DEVANAGARI), "bn": (DEVANAGARI,), "hi": (BENGALI,)}[lang]
    for slug in vastu_compass.CATEGORY_SLUGS:
        data = vastu_compass.category_analysis(slug, lang)
        assert data is not None and len(data["zones"]) == 16
        texts = [data["name"], data["benefit"], data["remedy"]] + [
            z["text"] for z in data["zones"]
        ] + [z["zone_name"] for z in data["zones"]]
        for text in texts:
            for script in other:
                assert not script.search(text), (lang, slug, text)


def test_bedroom_follows_the_client_on_ssw():
    """The client's table calls a south-south-west bedroom a drain on vitality."""
    bed = vastu_compass.category_analysis("bedroom", "en")
    assert "SSW" in bed["avoid_directions"]
    assert bed["best_directions"] == ["S", "SW"]


def test_entrance_zone_uses_the_pada_on_its_centre():
    entrance = vastu_compass.category_analysis("main-entrance", "en")
    north = entrance["zones"][0]
    assert north["zone"] == "N" and "pada N5" in north["text"]
    assert "N4" in north["text"] and "N6" in north["text"]


def test_unknown_category_is_none():
    assert vastu_compass.category_analysis("spaceship", "en") is None


@pytest.mark.asyncio
async def test_compass_endpoints(client):
    r = await client.get("/api/v1/vastu/compass/categories", params={"language": "hi"})
    assert r.status_code == 200
    body = r.json()["data"]
    assert len(body) == 38 and "zones" not in body[0]

    r = await client.get("/api/v1/vastu/compass/categories/kitchen", params={"language": "bn"})
    assert r.status_code == 200
    data = r.json()["data"]
    assert len(data["zones"]) == 16 and data["best_directions"] == ["SSE", "W"]

    r = await client.get("/api/v1/vastu/compass/categories/spaceship")
    assert r.status_code == 404
