"""Unit tests for 16-Zone, 32-Pada Vastu Shastra Engine."""

import pytest
from app.services.astrology.vastu_engine import (
    PADA_DEFINITIONS,
    ZONE_METADATA,
    perform_vastu_audit,
    resolve_entrance_pada,
)


def test_pada_count_and_anchors():
    assert len(PADA_DEFINITIONS) == 32
    # Verify N5 is centered at 0.0° (spans 354.375° to 5.625°)
    n5 = [p for p in PADA_DEFINITIONS if p["pada_id"] == "N5"][0]
    assert n5["quadrant"] == "North"
    assert n5["center"] == 0.0  # Centered at 0.0° True North


def test_auspicious_entrances():
    # The client's entrance lists (vastu-fdceabd8c2a79bfd, vastu-a0df3a72402320df): the eight
    # golden doors plus N8 (good for businesses) and S2 (growth in jobs).
    auspicious_ids = {p["pada_id"] for p in PADA_DEFINITIONS if p["auspicious"]}
    expected = {"N3", "N4", "N8", "E3", "E4", "S2", "S3", "S4", "W3", "W4"}
    assert auspicious_ids == expected


def test_resolve_pada_trigonometry():
    # 0.0° should resolve to N5
    p0 = resolve_entrance_pada(0.0)
    assert p0.pada_id == "N5"

    # 65.0° should resolve to E3 (Jayanta - Auspicious, span 61.875° - 73.125°)
    p_e3 = resolve_entrance_pada(65.0)
    assert p_e3.pada_id == "E3"
    assert p_e3.is_auspicious is True
    assert p_e3.deity == "Jayanta (জয়ন্ত)"

    # 175.0° should resolve to S5 (Yama - Malefic, span 174.375° - 185.625°)
    p_s5 = resolve_entrance_pada(175.0)
    assert p_s5.pada_id == "S5"
    assert p_s5.is_auspicious is False


def test_16_zones_metadata():
    assert len(ZONE_METADATA) == 16
    for code, z in ZONE_METADATA.items():
        assert "element" in z
        assert "dosha" in z
        assert "organs" in z
        assert "self_colors" in z
        assert len(z["ideal"]) > 0
        assert len(z["prohibited"]) > 0


def test_full_vastu_audit_excellent():
    res = perform_vastu_audit(
        main_entrance_degree=65.0,  # E3 Jayanta (Auspicious, 61.875° - 73.125°)
        placements={
            "kitchen": "SE",
            "master_bed": "SW",
            "toilet": "SSW",
            "puja_room": "NE",
            "underground_water": "N",
            "overhead_tank": "W",
            "locker": "N",
        }
    )
    assert res.overall_score >= 90
    assert "A+" in res.grade
    assert res.main_entrance_pada.is_auspicious is True
    assert len(res.evaluations) == 7
    assert len(res.warnings_critical) == 0


def test_full_vastu_audit_critical_defects():
    res = perform_vastu_audit(
        main_entrance_degree=175.0,  # S5 Yama
        placements={
            "kitchen": "NE",  # Severe Fire in Ishanya
            "toilet": "NE",   # Severe Defect
            "puja_room": "SW", # Severe Defect
        }
    )
    assert res.overall_score <= 40
    assert "C" in res.grade
    assert len(res.warnings_critical) >= 3
    # Check that metal strip blocking is provided for toilet in NE
    toilet_eval = [e for e in res.evaluations if e.category_id == "toilet"][0]
    assert toilet_eval.metal_strip_blocking is not None


def test_ayadi_shadvarga_calculation():
    from app.services.astrology.vastu_engine import calculate_ayadi_shadvarga
    # Test a plot of 40ft x 30ft = 1200 sqft
    res = calculate_ayadi_shadvarga(length=40.0, width=30.0, unit="feet")
    assert res.area_sqft == 1200.0
    assert 1 <= res.aaya_number <= 8
    assert res.aaya_name is not None
    assert res.structure_longevity_years > 0
    assert res.building_nakshatra_number >= 1
    assert 1 <= res.yoni_number <= 8
    assert res.varna_name_bn != ""
    assert res.tithi_name_bn != ""
    assert res.vara_name_bn != ""
    assert res.shadvarga_score > 0
    assert len(res.rectification_suggestions_bn) > 0

    # Test hasta units (1 hasta = 1.5 feet)
    res_hasta = calculate_ayadi_shadvarga(length=20.0, width=15.0, unit="hasta")
    assert res_hasta.length == 20.0
    assert res_hasta.area_sqft == (20.0 * 1.5) * (15.0 * 1.5)


def test_medical_vastu_catalog():
    from app.services.astrology.vastu_engine import get_medical_vastu_catalog
    catalog = get_medical_vastu_catalog()
    assert len(catalog) >= 10
    depression = [c for c in catalog if c.ailment_id == "depression_sorrow"][0]
    assert depression.affected_zone == "WNW"
    assert "Space/Metal" in depression.affected_element


def test_astrovastu_rules():
    from app.services.astrology.vastu_engine import get_astrovastu_rules
    rules = get_astrovastu_rules()
    assert len(rules) == 9
    rahu = [r for r in rules if r.planet_id == "rahu"][0]
    ketu = [r for r in rules if r.planet_id == "ketu"][0]
    # Client's planet-direction table (a0df3a72402320df, p.5): Rahu SSW, Ketu NNE.
    assert rahu.governing_direction.startswith("SSW")
    assert ketu.governing_direction.startswith("NNE")
    assert len(rahu.critical_dos_bn) > 0



# ---------------------------------------------------------------- Ayadi (Essentials of Vastu)
def test_ayadi_matches_the_books_worked_example():
    """Book p.31-34: K.P. 143 (11 x 13 yards) gives Gaja aaya, Magha, Amsa 3, Rina > Dhana, 4 of 6 good."""
    from app.services.astrology.vastu_engine import calculate_ayadi_shadvarga

    r = calculate_ayadi_shadvarga(11, 13, "yard", "en")
    assert r.kshetraphala == 143
    assert r.aaya_number == 7 and r.aaya_name == "Gaja Aaya" and r.is_auspicious
    assert r.building_nakshatra_name == "Magha" and r.is_nakshatra_auspicious
    assert r.amsa_number == 3 and r.is_amsa_auspicious
    assert r.rina_score > r.dhana_score
    assert r.shadvarga_good_count == 4


def test_ayadi_aaya_is_not_stuck_on_kaka():
    """The old formula (K.P. x 8 mod 8) always gave Kaka (8); every aaya must now occur."""
    from app.services.astrology.vastu_ayadi import vargas

    seen = {vargas(kp)["aaya"] for kp in range(1, 200)}
    assert seen == set(range(1, 9))


def test_ayadi_formulas():
    from app.services.astrology.vastu_ayadi import vargas

    v = vargas(100)
    assert v["aaya"] == (100 * 9) % 8 or 8
    assert v["vara"] == ((100 * 9) % 7 or 7)
    assert v["amsa"] == ((100 * 6) % 9 or 9)
    assert v["dhana"] == ((100 * 8) % 12 or 12)
    assert v["rina"] == ((100 * 3) % 8 or 8)
    assert v["nakshatra"] == ((100 * 8) % 27 or 27)
    assert v["tithi"] == ((100 * 8) % 30 or 30)
    assert v["yoga"] == ((100 * 4) % 27 or 27)
    assert v["ayu"] == (100 * 8) % 120


def test_ayadi_suggests_better_dimensions_for_an_even_aaya():
    from app.services.astrology.vastu_engine import calculate_ayadi_shadvarga

    r = calculate_ayadi_shadvarga(50, 40, "feet", "en")
    assert not r.is_auspicious
    assert r.better_dimensions and all(o.good_vargas > r.shadvarga_good_count for o in r.better_dimensions)


# ---------------------------------------------------------------- audit
def test_property_type_changes_the_rooms_and_notes():
    from app.services.astrology.vastu_audit import perform_audit

    office = perform_audit(270, {"owner_cabin": "SW", "accounts_cash": "N", "conference": "E"}, "commercial", "en")
    assert {e.category_id for e in office.evaluations} == {"owner_cabin", "accounts_cash", "conference"}
    assert all(e.score >= 90 for e in office.evaluations)
    assert any("West-facing door" in n for n in office.property_notes)
    bad = perform_audit(270, {"generator": "NE", "machinery": "NE"}, "industrial", "en")
    assert bad.overall_score < 40


def test_remedies_follow_the_faults_and_are_empty_when_all_is_well():
    from app.services.astrology.vastu_audit import perform_audit

    good = perform_audit(65.0, {"kitchen": "SE", "master_bed": "SW", "toilet": "SSW", "puja_room": "NE"}, "residential", "en")
    assert good.key_remedies == []
    bad = perform_audit(65.0, {"toilet": "NE"}, "residential", "en")
    assert any(r.remedy_id == 9 for r in bad.key_remedies)  # metal strip for the toilet
    assert all("NE" in r.zones or r.source == "catalog" for r in bad.key_remedies)


def test_staircase_scores_each_good_zone():
    from app.services.astrology.vastu_audit import perform_audit

    for z in ("S", "SW", "W"):
        ev = perform_audit(65.0, {"staircase": z}, "residential", "en").evaluations[0]
        assert "heavy staircase" in ev.impact_bn


def test_plan_report_and_cuts():
    from app.services.astrology.vastu_audit import perform_audit

    r = perform_audit(65.0, {"kitchen": "SE", "master_bed": "SW", "puja_room": "NE", "toilet": "W"},
                      "residential", "en", cuts=[], centre_open=True)
    assert r.plan_score == 100
    r2 = perform_audit(45.0, {"kitchen": "NE"}, "residential", "en", cuts=["NE"], centre_open=False)
    assert r2.plan_score is not None and r2.plan_score < 50
    assert any("North-East" in c for c in r2.cut_effects)


def test_all_remedies_include_every_client_tip():
    from app.services.astrology.vastu_audit import all_remedies
    from app.services.astrology.vastu_tips_data import TIPS

    items = all_remedies(lang="en")
    assert len(items) == 10 + len(TIPS)
    assert len(TIPS) >= 150
    assert all(r.zones for r in all_remedies(zone="NE", lang="en"))


# ---------------------------------------------------------------- languages
_BN = __import__("re").compile(r"[\u0980-\u09FF]")
_DEV = __import__("re").compile(r"[\u0900-\u0963\u0966-\u097F]")


def _strings(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)
    elif isinstance(obj, str):
        yield obj


@pytest.mark.parametrize("lang", ["en", "hi"])
def test_no_bengali_in_english_or_hindi_output(lang):
    from app.services.astrology import vastu_audit as va
    from app.services.astrology.vastu_engine import calculate_ayadi_shadvarga

    payloads = [va.all_zones(lang), va.all_padas(lang), va.all_remedies(lang=lang), va.medical_catalog(lang),
                va.astrovastu_rules(None, lang)]
    rooms = {
        "residential": {"kitchen": "NE", "master_bed": "SE", "toilet": "NE", "puja_room": "SW", "underground_water": "SE",
                        "overhead_tank": "NE", "locker": "SSW", "staircase": "NE", "living_room": "S", "bathroom": "E"},
        "commercial": {"owner_cabin": "NE", "accounts_cash": "SSW", "conference": "SE", "reception": "SW",
                       "sales_marketing": "SW", "generator": "NE"},
        "industrial": {"machinery": "NE", "raw_material": "NE", "finished_goods": "SW", "generator": "E"},
    }
    for ptype, pl in rooms.items():
        for deg in range(0, 360, 15):
            payloads.append(va.perform_audit(deg, pl, ptype, lang, ["NE", "SSW", "W"], False))
    for dims in [(40, 30, "feet"), (11, 13, "yard"), (12, 9, "meter"), (20, 15, "hasta"), (50, 40, "feet")]:
        payloads.append(calculate_ayadi_shadvarga(*dims, language=lang, owner_nakshatra=10))
    for p in payloads:
        data = [x.model_dump() for x in p] if isinstance(p, list) else p.model_dump()
        for s in _strings(data):
            assert not _BN.search(s), s
            if lang == "en":
                assert not _DEV.search(s), s


def test_bengali_output_has_no_hindi():
    from app.services.astrology import vastu_audit as va

    r = va.perform_audit(200, {"kitchen": "NE", "generator": "NE"}, "commercial", "bn", ["NE"], False)
    for s in _strings(r.model_dump()):
        assert not _DEV.search(s), s


def test_astrovastu_element_balance():
    from app.services.astrology.vastu_astro import element_balance

    els = {e.element: e for e in element_balance({"Sun": 1, "Moon": 5, "Mars": 9, "Saturn": 2}, "en")}
    assert els["fire"].percent == 100.0 and els["fire"].status == "strong"
    assert els["earth"].percent == 33.33 and els["earth"].status == "weak" and els["earth"].remedies
    assert els["air"].percent == 0.0


def test_devtas_mandala_45_and_gramarambha_book_example():
    from app.services.astrology.vastu_audit import perform_audit
    from app.services.astrology.vastu_engine import ROOM_EVALUATION_RULES, get_medical_vastu_catalog
    from app.services.astrology.vastu_mandala import (
        calculate_gramarambha,
        get_devtas_mandala,
        get_goal_checklists,
        get_plot_vedha_guide,
        get_therapies_catalog,
    )

    assert len(get_medical_vastu_catalog()) >= 42
    assert len(ROOM_EVALUATION_RULES) >= 39
    for lang in ("en", "bn", "hi"):
        devtas = get_devtas_mandala(lang)
        therapies = get_therapies_catalog(lang)
        goals = get_goal_checklists(lang)
        plot_guide = get_plot_vedha_guide(lang)
        assert len(devtas) == 45
        assert len(therapies) == 15
        assert len(goals) == 8
        assert len(plot_guide) >= 6

        extended_audit = perform_audit(
            main_entrance_degree=65.0,
            placements={
                "dustbin": "NE",
                "washing_machine": "SW",
                "study_room": "WSW",
                "septic_tank": "NE",
                "inverter": "NNE",
                "mirror": "SE",
                "medicine_box": "NE",
                "bar": "NE",
                "aquarium": "SE",
                "shoe_rack": "NE",
                "servant_room": "SW",
                "store_room": "NE",
                "family_photos": "SW",
                "ac_cooler": "SE",
                "shaft": "SW",
                "drain_pipes": "NE",
                "crockery": "SSW",
                "pet_place": "NE",
                "security_room": "SW",
                "tv_music": "NE",
                "plants": "SW",
                "heater": "NE",
            },
            property_type="residential",
            language=lang,
            cuts=["SE"],
            extensions=["NE", "SW"],
            focus_goal="marriage",
            zone_colors={"SE": "blue", "NE": "red"},
            plot_shape="gomukhi",
            plot_slope="ne_low",
            centre_open=True,
        )
        assert len(extended_audit.evaluations) == 22
        assert len(extended_audit.extension_effects) == 2
        assert len(extended_audit.goal_findings) >= 3
        assert len(extended_audit.color_warnings) == 2
        assert extended_audit.plot_verdict != ""

        gram = calculate_gramarambha("Raman", "Bangalore", lang)
        assert gram.overall_result == "favorable"
        assert len(gram.methods) == 3

        for bundle in (devtas, therapies, goals, plot_guide, [extended_audit], [gram]):
            for item in bundle:
                for s in _strings(item.model_dump()):
                    if lang in ("en", "hi"):
                        assert not _BN.search(s), s
                    if lang == "en":
                        assert not _DEV.search(s), s
                    if lang == "bn":
                        assert not _DEV.search(s), s


def test_gramarambha_matches_the_books_example():
    """Essentials of Vastu p.1-2: Raman (Ra, varga 7) in Bangalore (Ba, varga 6)."""
    from app.services.astrology.vastu_mandala import _detect_varga, calculate_gramarambha

    r = calculate_gramarambha("Raman", "Bangalore", "en")
    concat, kakini = r.methods[0], r.methods[1]
    assert (concat.dhana, concat.rina) == (76 % 8, 67 % 8)
    assert (kakini.dhana, kakini.rina) == (20 % 8, 19 % 8)
    assert concat.result == kakini.result == "favorable"
    assert _detect_varga("Neha")[0] == 5 and _detect_varga("নেহা")[0] == 5 and _detect_varga("नेहा")[0] == 5


def test_kshetraphala_rounds_half_up():
    from app.services.astrology.vastu_ayadi import kshetraphala_from

    assert kshetraphala_from(27, 13.5, "feet")[1] == 41  # 40.5 sq yd
    assert kshetraphala_from(11, 13, "yard")[1] == 143


# ---------------------------------------------------------------- one verdict per door and room
def test_a_door_has_the_same_verdict_everywhere():
    from app.services.astrology.vastu_audit import DOOR_POINTS, perform_audit
    from app.services.astrology.vastu_entrance_padas import ENTRANCE_PADAS

    word = {"positive": "Auspicious", "neutral": "Neutral", "negative": "Unfavourable"}
    base = perform_audit(0, {"kitchen": "NE"}, "residential", "en").overall_score  # N5, neutral
    for pada in PADA_DEFINITIONS:
        rating = ENTRANCE_PADAS[pada["pada_id"]][0]
        r = perform_audit(pada["center"], {"kitchen": "SE", "toilet": "NE"}, "residential", "en")
        assert r.main_entrance_pada.entrance_rating == rating
        assert r.main_entrance_pada.entrance_effect
        assert r.entrance_verdict.startswith(word[rating])
        assert r.plan_score_items[0].points == DOOR_POINTS[rating]
        assert any("main entrance" in w for w in r.warnings_critical) == (rating == "negative")
    assert base == perform_audit(0, {"kitchen": "NE"}, "residential", "hi").overall_score


def test_rooms_follow_the_zone_table_of_the_compass():
    from app.services.astrology.vastu_audit import ROOM_TABLE, VERDICT_BAND, ZONES, perform_audit
    from app.services.astrology.vastu_zone_effects import ZONE_EFFECTS

    for room, table in ROOM_TABLE.items():
        for zone in ZONES:
            if zone not in ZONE_EFFECTS[table]:
                continue
            low, high, _ = VERDICT_BAND[ZONE_EFFECTS[table][zone][0]]
            ev = perform_audit(65.0, {room: zone}, "residential", "en").evaluations[0]
            assert low <= ev.score <= high, (room, zone, ev.score)
            assert "gives average results" not in ev.impact_bn


@pytest.mark.parametrize("lang", ["bn", "hi"])
def test_audit_sentences_have_no_latin_names(lang):
    from app.services.astrology.vastu_audit import perform_audit

    r = perform_audit(200, {"kitchen": "NE", "toilet": "N", "living_room": "SW"}, "residential", lang, ["NE"], False,
                      ["SW"], "health", {"SE": "blue"})
    latin = __import__("re").compile(r"[A-Za-z]{3,}")
    for s in [r.entrance_verdict, *r.goal_findings, *r.color_warnings, *(e.category_name for e in r.evaluations)]:
        assert not latin.search(s), s


def test_no_reading_speaks_of_its_sources():
    from app.services.astrology.vastu_audit import perform_audit
    from app.services.astrology.vastu_compass import CATEGORY_SLUGS, category_analysis

    r = perform_audit(65, {"living_room": "N", "dining": "S", "locker": "ENE"}, "residential", "en")
    texts = [*_strings(r.model_dump()), *(z["text"] for s in CATEGORY_SLUGS for z in category_analysis(s, "en")["zones"])]
    assert not [t for t in texts if "client" in t.lower() or "deepak" in t.lower()]
