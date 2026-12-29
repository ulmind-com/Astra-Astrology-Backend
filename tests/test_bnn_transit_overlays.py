"""Bhrigu Nandi Nadi transit overlays and the client's transit event rules.

Signs are numbered 1 (Aries) .. 12 (Pisces). The event rules are checked
against the client's own text: "EVENT — JUPITER TRANSIT ON LAGAN KUNDALI
PLANETS" and the transit health rules in siddh-jyotish-sutra-evam-upay.
"""

from types import SimpleNamespace

import pytest

from app.services.astrology.siddh_sutras import (
    JUPITER_NATAL_PLANET_EFFECTS,
    SATURN_NATAL_PLANET_EFFECTS,
    bnn_relation,
    evaluate_lagna_gochar_overlays,
)


def chart(asc: int = 1, **natal: int) -> list[SimpleNamespace]:
    planets = [SimpleNamespace(name="Asc", sign_num=asc)]
    planets += [SimpleNamespace(name=name, sign_num=sign) for name, sign in natal.items()]
    return planets


def run(natal, transits, gender="male", language="en"):
    return evaluate_lagna_gochar_overlays(
        d1_planets=natal,
        transit_positions={k: {"sign_num": v} for k, v in transits.items()},
        gender=gender,
        language=language,
    )


def events(result) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for ev in result["event_triggers"]:
        out.setdefault(ev["event"], []).append(ev["trigger"])
    return out


# ---------------------------------------------------------------- sign links


@pytest.mark.parametrize(
    ("distance", "expected"),
    [
        (1, 1),
        (2, 2),
        (3, 3),
        (4, None),
        (5, 5),
        (6, None),
        (7, 7),
        (8, None),
        (9, 9),
        (10, None),
        (11, 11),
        (12, 12),
    ],
)
def test_bnn_links_are_1_5_9_7_2_12_3_11(distance, expected):
    natal_sign = 4  # Cancer
    transit_sign = (natal_sign + distance - 2) % 12 + 1
    assert bnn_relation(transit_sign, natal_sign) == expected


@pytest.mark.parametrize("bad", [0, 13, -1])
def test_bnn_relation_rejects_invalid_signs(bad):
    assert bnn_relation(bad, 4) is None
    assert bnn_relation(4, bad) is None


def test_relation_codes_strengths_and_labels():
    natal = chart(Sun=1)
    cases = {
        1: ("conjunction", "strong"),
        5: ("5/9", "strong"),
        9: ("5/9", "strong"),
        7: ("1/7", "strong"),
        2: ("2/12", "moderate"),
        12: ("2/12", "moderate"),
        3: ("3/11", "mild"),
        11: ("3/11", "mild"),
    }
    for distance, (code, strength) in cases.items():
        ov = run(natal, {"Rahu" if distance != 7 else "Saturn": distance})[
            "rahu_overlays" if distance != 7 else "saturn_overlays"
        ]
        assert len(ov) == 1, distance
        assert (ov[0]["relation"], ov[0]["strength"], ov[0]["sign_distance"]) == (
            code,
            strength,
            distance,
        )
        assert ov[0]["relation_label"]
    for distance in (4, 6, 8, 10):
        assert run(natal, {"Mars": distance})["mars_overlays"] == []


def test_mars_and_venus_are_strong_only_within_three_degrees():
    def mars(degree):
        return evaluate_lagna_gochar_overlays(
            d1_planets=[SimpleNamespace(name="Sun", sign_num=1, degree_in_sign=10.0)],
            transit_positions={"Mars": {"sign_num": 1, "degree_in_sign": degree}},
        )["mars_overlays"][0]["strength"]

    assert mars(12.5) == "strong"
    assert mars(20.0) == "moderate"
    assert run(chart(Sun=1), {"Mars": 1})["mars_overlays"][0]["strength"] == "moderate"


# ---------------------------------------------------------------- overlays


def test_all_six_transit_planets_are_read():
    res = run(
        chart(Sun=1), dict.fromkeys(("Jupiter", "Saturn", "Mars", "Venus", "Rahu", "Ketu"), 1)
    )
    for key in ("jupiter", "saturn", "mars", "venus", "rahu", "ketu"):
        assert len(res[f"{key}_overlays"]) == 1, key


def test_jupiter_and_saturn_strong_links_use_the_client_canon_word_for_word():
    res = run(chart(Venus=3, Moon=3), {"Jupiter": 7, "Saturn": 3})  # Jupiter 5th, Saturn 1/1
    jup = {o["natal_planet"]: o for o in res["jupiter_overlays"]}
    sat = {o["natal_planet"]: o for o in res["saturn_overlays"]}
    assert jup["Venus"]["effect"] == JUPITER_NATAL_PLANET_EFFECTS["Venus"][0]
    assert jup["Venus"]["source"] == "client_canon"
    assert sat["Moon"]["effect"] == SATURN_NATAL_PLANET_EFFECTS["Moon"][0]


def test_weak_jupiter_links_are_not_given_the_canon_text():
    ov = run(chart(Venus=3), {"Jupiter": 4})["jupiter_overlays"][0]  # 2nd from Venus
    assert ov["relation"] == "2/12"
    assert ov["source"] == "bnn"
    assert ov["effect"] != JUPITER_NATAL_PLANET_EFFECTS["Venus"][0]
    assert ov["effect"].startswith("Coming phase:")


def test_mars_venus_rahu_ketu_read_from_bnn_significations():
    res = run(chart(Venus=6, Moon=6), {"Mars": 6, "Venus": 6, "Rahu": 6, "Ketu": 12})
    mars_on_venus = next(o for o in res["mars_overlays"] if o["natal_planet"] == "Venus")
    assert mars_on_venus["source"] == "bnn"
    assert "injury" in mars_on_venus["effect"] and "wife or partner" in mars_on_venus["effect"]
    venus_on_moon = next(o for o in res["venus_overlays"] if o["natal_planet"] == "Moon")
    assert "love" in venus_on_moon["effect"].lower() and "mother" in venus_on_moon["effect"]
    assert {o["natal_planet"] for o in res["rahu_overlays"]} == {"Venus", "Moon"}


def test_node_opposition_is_not_listed_twice():
    # Rahu in Aries, Ketu in Libra, natal Sun in Libra: Ketu sits on the Sun.
    res = run(chart(Sun=7), {"Rahu": 1, "Ketu": 7})
    assert res["rahu_overlays"] == []
    assert [o["relation"] for o in res["ketu_overlays"]] == ["conjunction"]


def test_ketu_links_to_natal_nodes_are_not_mirrored():
    res = run(chart(Rahu=1, Ketu=7), {"Rahu": 11, "Ketu": 5})
    assert {o["natal_planet"] for o in res["rahu_overlays"]} == {"Rahu", "Ketu"}
    assert res["ketu_overlays"] == []


def test_bengali_possessive_forms():
    res = run(chart(Rahu=1, Saturn=1, Venus=1), {"Mars": 1}, language="bn")
    text = " ".join(o["effect"] for o in res["all_overlays"])
    assert "রাহুর বিষয়ে" in text and "শনির বিষয়ে" in text and "শুক্রের বিষয়ে" in text
    assert "-এর" not in text
    marriage = run(chart(Venus=1), {"Jupiter": 1}, language="bn")["event_triggers"][0][
        "description"
    ]
    assert "শুক্রের ওপর" in marriage


def test_bnn_gender_roles():
    male = run(chart(Venus=2, Mars=2, Jupiter=2), {"Mars": 2}, gender="male")["mars_overlays"]
    female = run(chart(Venus=2, Mars=2, Jupiter=2), {"Mars": 2}, gender="female")["mars_overlays"]
    by = lambda items: {o["natal_planet"]: o["effect"] for o in items}  # noqa: E731
    assert "wife or partner" in by(male)["Venus"]
    assert "self (jeeva)" in by(male)["Jupiter"]
    assert "husband" not in by(male)["Mars"]
    assert "husband" in by(female)["Mars"]
    assert "touching natal Venus: self," in by(female)["Venus"]


def test_all_overlays_sorted_strongest_first():
    res = run(chart(Sun=1, Moon=2, Mars=3), {"Jupiter": 1, "Mars": 2, "Venus": 4})
    order = [o["strength"] for o in res["all_overlays"]]
    rank = {"strong": 0, "moderate": 1, "mild": 2}
    assert order == sorted(order, key=rank.get)
    assert len(res["all_overlays"]) == sum(
        len(res[f"{p}_overlays"]) for p in ("jupiter", "saturn", "mars", "venus", "rahu", "ketu")
    )


# ---------------------------------------------------------------- client event rules


def test_marriage_male_counts_trine_and_opposition_but_not_2_12():
    for jup in (5, 9, 1, 7):  # natal Venus in Aries
        assert "Marriage / Relationship" in events(run(chart(Venus=1), {"Jupiter": jup}))
    assert "Marriage / Relationship" not in events(run(chart(Venus=1), {"Jupiter": 2}))
    assert "Marriage / Relationship" not in events(run(chart(Venus=1), {"Jupiter": 3}))


def test_marriage_female_uses_natal_mars():
    ev = events(run(chart(Venus=1, Mars=4), {"Jupiter": 4}, gender="female"))
    assert ev["Marriage / Relationship"] == ["Jupiter → Natal Mars (conjunction)"]
    assert "Marriage / Relationship" not in events(
        run(chart(Venus=1, Mars=4), {"Jupiter": 1}, gender="female")
    )


def test_childbirth_jupiter_over_jupiter_sun_5th_house_or_leo():
    assert "Childbirth / Family Growth" in events(run(chart(Sun=3), {"Jupiter": 3}))
    assert "Childbirth / Family Growth" in events(run(chart(Jupiter=8), {"Jupiter": 8}))
    assert "Childbirth / Family Growth" in events(
        run(chart(asc=2), {"Jupiter": 6})
    )  # 5th from Taurus
    assert "Childbirth / Family Growth" in events(run(chart(asc=1), {"Jupiter": 5}))  # Leo
    # "Over" means the same sign: a trine to the natal Sun is not enough.
    assert "Childbirth / Family Growth" not in events(run(chart(asc=4, Sun=3), {"Jupiter": 7}))


def test_job_is_jupiter_over_saturn_or_sun_not_saturn_over_saturn():
    assert events(run(chart(Saturn=10), {"Jupiter": 10}))["Job & Promotion"] == [
        "Jupiter → Natal Saturn"
    ]
    assert events(run(chart(Sun=10), {"Jupiter": 10}))["Job & Promotion"] == [
        "Jupiter → Natal Sun"
    ]
    assert "Job & Promotion" not in events(run(chart(Saturn=10), {"Saturn": 10}))


@pytest.mark.parametrize("target", ["Venus", "Mars", "Mercury"])
def test_property_and_vehicle(target):
    ev = events(run(chart(**{target: 6}), {"Jupiter": 6}))
    assert ev["Property & Vehicle"] == [f"Jupiter → Natal {target}"]


def test_sudden_wealth_needs_jupiter_on_a_venus_rahu_conjunction():
    assert "Sudden Wealth Gain" in events(run(chart(Venus=9, Rahu=9), {"Jupiter": 9}))
    assert "Sudden Wealth Gain" not in events(run(chart(Venus=9, Rahu=10), {"Jupiter": 9}))
    assert "Sudden Wealth Gain" not in events(run(chart(Venus=9, Rahu=9), {"Jupiter": 1}))


def test_health_rules():
    health = "Health & Surgery Care"
    assert events(run(chart(Rahu=2), {"Jupiter": 2}))[health] == ["Jupiter → Natal Rahu"]
    assert events(run(chart(Ketu=8), {"Jupiter": 8}))[health] == ["Jupiter → Natal Ketu"]
    # Rahu over the Lagna: this branch could never fire before.
    assert events(run(chart(asc=11), {"Rahu": 11}))[health] == ["Rahu → Lagna"]
    assert events(run(chart(Rahu=3), {"Rahu": 3}))[health] == ["Rahu → Natal Rahu"]
    assert events(run(chart(Mercury=5), {"Ketu": 5}))[health] == ["Ketu → Natal Mercury"]
    assert events(run(chart(asc=1), {"Saturn": 10}))[health] == ["Saturn → 10th house"]
    assert events(run(chart(asc=1), {"Saturn": 11}))[health] == ["Saturn → 11th house"]
    assert health not in events(run(chart(asc=1), {"Saturn": 12}))
    # Not a client rule: Ketu over natal Ketu.
    assert health not in events(run(chart(asc=1, Ketu=4), {"Ketu": 4}))


def test_mars_rahu_link_blood_and_hormonal_care():
    male = run(chart(Rahu=4), {"Mars": 4}, gender="male")
    female = run(chart(Rahu=4), {"Mars": 4}, gender="female")
    assert events(male)["Blood & Hormonal Care"] == ["Mars → Natal Rahu"]
    desc_m = next(
        e["description"] for e in male["event_triggers"] if e["event"] == "Blood & Hormonal Care"
    )
    desc_f = next(
        e["description"] for e in female["event_triggers"] if e["event"] == "Blood & Hormonal Care"
    )
    assert "hormonal" not in desc_m and "hormonal" in desc_f
    # Together in the sky they concern only the person whose Lagna or Moon they sit on.
    assert "Blood & Hormonal Care" not in events(run(chart(), {"Mars": 2, "Rahu": 2}))
    assert "Blood & Hormonal Care" in events(run(chart(asc=2), {"Mars": 2, "Rahu": 2}))
    assert "Blood & Hormonal Care" in events(run(chart(Moon=2), {"Mars": 2, "Rahu": 2}))


def test_no_events_when_nothing_lines_up():
    assert (
        run(chart(asc=1, Venus=1, Saturn=4), {"Jupiter": 3, "Saturn": 2, "Rahu": 9, "Mars": 6})[
            "event_triggers"
        ]
        == []
    )


# ---------------------------------------------------------------- languages & robustness


@pytest.mark.parametrize("lang", ["bn", "hi"])
def test_translated_text(lang):
    res = run(chart(Sun=1, Venus=1), {"Jupiter": 1, "Mars": 1, "Venus": 2}, language=lang)
    for ov in res["all_overlays"]:
        assert ov["effect"] and not ov["effect"].isascii()
        assert not ov["relation_label"].isascii()
    for ev in res["event_triggers"]:
        assert not ev["event"].isascii() and not ev["description"].isascii()


@pytest.mark.parametrize(
    "transits",
    [
        {},
        {"Jupiter": {"sign_num": None}},
        {"Jupiter": {"sign_num": 13}},
        {"Jupiter": {"sign_num": "x"}},
        {"Jupiter": None},
    ],
)
def test_bad_transit_data_does_not_crash(transits):
    res = evaluate_lagna_gochar_overlays(d1_planets=chart(Sun=1), transit_positions=transits)
    assert res["all_overlays"] == [] and res["event_triggers"] == []


def test_bad_natal_data_is_skipped():
    natal = [
        SimpleNamespace(name="Sun", sign_num="bad"),
        SimpleNamespace(name="Moon", sign_num=0),
        SimpleNamespace(name="Pluto", sign_num=3),
        SimpleNamespace(name="Venus", sign_num=3),
    ]
    res = run(natal, {"Jupiter": 3})
    assert [o["natal_planet"] for o in res["all_overlays"]] == ["Venus"]


def test_unknown_language_and_gender_fall_back():
    res = run(chart(Venus=1, Mars=1), {"Jupiter": 1}, gender="other", language="fr")
    assert res["all_overlays"][0]["effect"].isascii()
    triggers = events(res)["Marriage / Relationship"]
    assert triggers == [
        "Jupiter → Natal Venus (conjunction)",
        "Jupiter → Natal Mars (conjunction)",
    ]


@pytest.mark.parametrize("saturn", [12, 1, 2])  # natal Moon in Aries(1): Pisces, Aries, Taurus
def test_sade_sati_text_only_in_the_three_sade_sati_signs(saturn):
    ov = run(chart(Moon=1), {"Saturn": saturn})["saturn_overlays"][0]
    assert ov["effect"] == SATURN_NATAL_PLANET_EFFECTS["Moon"][0]
    assert ov["source"] == "client_canon"


@pytest.mark.parametrize("saturn", [5, 7, 9, 3, 11])  # trine, 1/7, 3/11 from natal Moon
def test_no_sade_sati_text_outside_sade_sati(saturn):
    for lang in ("en", "bn", "hi"):
        ov = run(chart(Moon=1), {"Saturn": saturn}, language=lang)["saturn_overlays"][0]
        assert ov["source"] == "bnn"
        assert ov["effect"] != SATURN_NATAL_PLANET_EFFECTS["Moon"][("en", "bn", "hi").index(lang)]
        assert "Sade Sati" not in ov["effect"] and "সাড়ে সাতি" not in ov["effect"]


def test_double_transit_houses_aspect_math():
    from app.services.astrology.gochar import _double_transit_houses

    # Aries Lagna (1) → 7th house is Libra (7).
    # Jupiter in Gemini (3) aspects 5th sign Libra (7); Saturn in Aries (1) aspects 7th sign Libra (7).
    dt = _double_transit_houses(jup_sign=3, sat_sign=1, asc_sign=1)
    assert 7 in dt
    # Jupiter in Taurus (2) aspects Virgo, Scorpio, Capricorn (not Libra) → H7 not double-transited
    dt2 = _double_transit_houses(jup_sign=2, sat_sign=1, asc_sign=1)
    assert 7 not in dt2


def test_bnn_5year_event_timeline_trilingual_and_no_script_leaks():
    import re
    from datetime import UTC, datetime
    from app.services.astrology.gochar import bnn_5year_event_timeline

    bn_re = re.compile(r"[\u0980-\u09FF]")
    hi_re = re.compile(r"[\u0900-\u0963\u0966-\u097F]")
    indic_re = re.compile(r"[\u0900-\u0963\u0966-\u09FF]")

    sample = chart(asc=6, Sun=5, Moon=11, Mars=1, Mercury=6, Jupiter=12, Venus=7, Saturn=1, Rahu=2, Ketu=8)
    start_dt = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)

    for lang in ("en", "bn", "hi"):
        res = bnn_5year_event_timeline(
            start_dt,
            natal_asc_sign=6,
            d1_planets=sample,
            gender="male",
            language=lang,
            years=5,
        )
        assert len(res["yearly_timeline"]) >= 5
        assert any(y["double_transit_houses"] for y in res["yearly_timeline"])
        assert len(res["event_windows"]) > 0
        assert any(w["double_transit"] for w in res["event_windows"])

        for w in res["event_windows"]:
            assert w["start_date"] <= w["end_date"]
            txt = f"{w['category_label']} {w['title']} {w['trigger']} {w['dasha_context']} {w['description']}"
            if lang == "en":
                assert not indic_re.search(txt), txt
            elif lang == "bn":
                assert not hi_re.search(txt), txt
            elif lang == "hi":
                assert not bn_re.search(txt), txt

        for y in res["yearly_timeline"]:
            txt = " ".join([y["year_summary"], *y["jupiter_signs"], *y["saturn_signs"], *y["double_transit_houses"]])
            if lang == "en":
                assert not indic_re.search(txt), txt
            elif lang == "bn":
                assert not hi_re.search(txt), txt
            elif lang == "hi":
                assert not bn_re.search(txt), txt
