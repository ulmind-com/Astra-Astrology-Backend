"""Unit tests for Vedic, Chaldean, Name, and Mobile Numerology Engine."""

from app.services.astrology.numerology_engine import (
    calculate_bhagyank,
    calculate_couple_compatibility,
    calculate_full_numerology,
    calculate_kua_number,
    calculate_lo_shu_grid,
    calculate_mobile_numerology,
    calculate_mulank,
    calculate_name_numerology,
    calculate_numerology_dasha,
    compare_mobile_numbers,
    evaluate_mobile_pin,
    reduce_to_single_digit,
)


def test_core_reductions():
    assert reduce_to_single_digit(28) == 1  # 2+8 = 10 -> 1
    assert reduce_to_single_digit(29) == 2  # 2+9 = 11 -> 2
    assert reduce_to_single_digit(19) == 1
    assert reduce_to_single_digit(45) == 9
    assert reduce_to_single_digit(11, preserve_master=True) == 11
    assert reduce_to_single_digit(22, preserve_master=True) == 22


def test_mulank_and_bhagyank():
    # Day 25 -> 2+5 = 7 (Ketu)
    assert calculate_mulank(25) == 7
    # 1995-10-25 -> 1+9+9+5+1+0+2+5 = 32 -> 3+2 = 5 (Mercury)
    assert calculate_bhagyank("1995-10-25") == 5


def test_kua_number():
    # Standard Eight Mansions formula: s = last two digits of the year, reduced.
    # 1990 male: s = 9; 10 - 9 = 1
    assert calculate_kua_number(1990, "male") == 1
    # 1990 female: 5 + 9 = 14 -> 5, and a woman's 5 becomes 8
    assert calculate_kua_number(1990, "female") == 8
    # 1995 male: s = 14 -> 5; 10 - 5 = 5, and a man's 5 becomes 2
    assert calculate_kua_number(1995, "male") == 2
    # 1995 female: 5 + 5 = 10 -> 1
    assert calculate_kua_number(1995, "female") == 1
    # 1900 male: s = 0; 10 - 0 = 10 -> 1
    assert calculate_kua_number(1900, "male") == 1
    # 2005 male: 9 - 5 = 4; 2005 female: 6 + 5 = 11 -> 2
    assert calculate_kua_number(2005, "male") == 4
    assert calculate_kua_number(2005, "female") == 2
    # 2009 male: 9 - 9 = 0 -> 9; 2000 female: 6 + 0 = 6
    assert calculate_kua_number(2009, "male") == 9
    assert calculate_kua_number(2000, "female") == 6
    # Kua never comes out as 5
    for year in range(1900, 2100):
        for gender in ("male", "female", "other"):
            assert calculate_kua_number(year, gender) in {1, 2, 3, 4, 6, 7, 8, 9}


def test_name_numerology_chaldean():
    # "SAMIRAN" -> S(3)+A(1)+M(4)+I(1)+R(2)+A(1)+N(5) = 17
    # "SASMAL" -> S(3)+A(1)+S(3)+M(4)+A(1)+L(3) = 15
    # Total = 17 + 15 = 32 ("The Magnetic Word") -> 3+2 = 5
    res = calculate_name_numerology("Samiran Sasmal", mulank=7, bhagyank=5, language="en")
    assert res.chaldean_total == 32
    assert res.single_number == 5
    assert res.compound_number == 32
    assert "Magnetic Word" in res.compound_name
    assert len(res.letters) == 13
    # "RA" is detected as auspicious authority sound from name sound.docx
    assert any(a.cluster == "RA" for a in res.auspicious_sounds)
    # "RAN" is detected as heavy struggle sound from name sound.docx line 72
    assert "RAN" in res.negative_syllables_found
    # First letter 'S' triggers Sutra 6 (Postural Immobility Trap)
    assert any(s.sutra_id == 6 for s in res.active_sutras)


def test_name_sound_canon_features():
    # 1. Test Auspicious Sound Detection: Pravin Jayam
    res_ausp = calculate_name_numerology("Pravin Jayam", mulank=1, bhagyank=5)
    ausp_clusters = [a.cluster for a in res_ausp.auspicious_sounds]
    assert "VIN" in ausp_clusters  # Pravin has VIN (Victory & Power)
    assert (
        "JAYA" in ausp_clusters
        or "JAI" in ausp_clusters
        or "JOY" in ausp_clusters
        or "RA" in ausp_clusters
    )
    # Initial P triggers Sutra 1 (Cut/Scar Mark) and Sutra 8 (Ergonomic Strain)
    assert any(s.sutra_id == 1 for s in res_ausp.active_sutras)
    assert any(s.sutra_id == 8 for s in res_ausp.active_sutras)

    # 2. Test Inauspicious Sound Detection: Maheswari Nilesh
    res_inausp = calculate_name_numerology("Maheswari Nilesh", mulank=5, bhagyank=6)
    inausp_clusters = [ina.cluster for ina in res_inausp.inauspicious_sounds]
    assert "WARI" in inausp_clusters  # Maheswari has WARI (Conflict & Stress)
    assert "NIL" in inausp_clusters  # Nilesh has NIL (Loss & Void)
    assert res_inausp.is_favorable_compound is False

    # 3. Test Sutra 11: Vowel initial + two consonants (e.g. Ankur)
    res_ankur = calculate_name_numerology("Ankur Sharma", mulank=1, bhagyank=1)
    assert any(s.sutra_id == 11 for s in res_ankur.active_sutras)  # Vowel + 2 consonants blockage

    # 4. Test Sutra 2: 6th Sense / Clairvoyance (e.g. Omkar or Zoya)
    res_om = calculate_name_numerology("Omkar Gupta", mulank=7, bhagyank=7)
    assert any(s.sutra_id == 2 for s in res_om.active_sutras)

    # 5. Test Sutra 4: Multiple Nicknames Energy Dissipation
    res_nick = calculate_name_numerology("Rahul Kumar", mulank=5, bhagyank=1, calling_names_count=3)
    assert any(s.sutra_id == 4 for s in res_nick.active_sutras)
    assert res_nick.calling_names_warning is not None


def test_name_numerology_negative_syllable():
    res = calculate_name_numerology("Sadasivam War", mulank=1, bhagyank=1)
    assert "SAD" in res.negative_syllables_found
    assert "WAR" in res.negative_syllables_found
    assert res.is_favorable_compound is False


def test_mobile_numerology_conjunctions_and_grid():
    # Test number with 98, 86, 66, 68...
    res = calculate_mobile_numerology(
        "9866847273", mulank=1, bhagyank=1, birth_date_str="1990-01-01"
    )
    assert len(res.conjunction_pairs) == 9
    assert res.total_sum == 60
    assert res.single_digit == 6

    # Verify 60%/40% dominance formula string
    assert "৬০% প্রভাব" in res.conjunction_pairs[0].dominance_formula

    # Check pair categories
    pair_dict = {p.pair: p.category for p in res.conjunction_pairs}
    assert pair_dict.get("98") == "Malefic"  # 98 is in malefic list
    assert pair_dict.get("84") == "Malefic"  # 84 is in malefic list
    assert pair_dict.get("27") == "Malefic"  # 27 is in malefic list

    # Check Sepharial Grid
    assert "9" in res.sepharial_grid
    assert res.sepharial_grid["8"] >= 2


def test_lo_shu_grid_and_dasha():
    res = calculate_full_numerology(
        full_name="Samiran Sasmal",
        birth_date_str="1995-10-25",
        gender="male",
        mobile_number="9876543210",
        prediction_year=2026,
    )
    assert res.mulank.number == 7
    assert res.bhagyank.number == 5
    assert res.kua_number == 2
    assert len(res.lo_shu_grid) == 9
    assert len(res.planes) == 6
    assert len(res.raj_yogas) == 2

    # Check Dasha timeline levels
    levels = [d.level for d in res.dasha_timeline]
    assert any("MD" in lvl for lvl in levels)
    assert any("AD" in lvl for lvl in levels)
    assert any("PD" in lvl for lvl in levels)


def test_name_correction_engine():
    from app.services.astrology.numerology_engine import correct_name_spelling

    res = correct_name_spelling("Amit", mulank=1, bhagyank=1)
    assert res.original_name == "Amit"
    assert res.original_compound > 0
    assert len(res.suggestions) > 0
    # Every suggestion must have auspicious compound and positive single digit
    for s in res.suggestions:
        assert s.new_compound in (
            10,
            14,
            15,
            19,
            21,
            23,
            24,
            27,
            32,
            33,
            37,
            41,
            42,
            45,
            46,
            50,
            51,
            55,
            59,
            60,
            64,
            73,
        )
        assert s.new_single_digit in (1, 2, 3, 5, 6, 7, 9)


def test_mobile_compare_engine():
    from app.services.astrology.numerology_engine import compare_mobile_numbers

    numbers = ["9876543210", "9812356789", "9900112233"]
    res = compare_mobile_numbers(numbers, mulank=1, bhagyank=5, profession="it")
    assert len(res.items) == 3
    assert res.best_number in numbers
    assert res.items[0].compatibility_score >= res.items[-1].compatibility_score
    for item in res.items:
        assert item.compatibility_score >= 10
        assert item.grade != ""


def test_business_numerology_engine():
    from app.services.astrology.numerology_engine import evaluate_business_numerology

    # Favorable brand: "Astra Tech" -> Chaldean: Astra(11) + Tech(17) = 28 -> 2+8 = 10 -> 1 (Sun)
    # Sun (1) is best friend with Mulank 1 (Sun) and Bhagyank 5 (Mercury)
    res = evaluate_business_numerology(
        "Astra Tech", industry="technology", owner_mulank=1, owner_bhagyank=5
    )
    assert res.chaldean_compound == 28
    assert res.single_digit == 1
    assert res.industry_fit_score >= 80
    assert res.owner_harmony_score >= 80
    assert len(res.actionable_recommendations) >= 3

    # Conflicting brand: "Astra Technologies" -> 62 -> 8 (Saturn), enemy to Mulank 1
    res_enemy = evaluate_business_numerology(
        "Astra Technologies", industry="technology", owner_mulank=1, owner_bhagyank=5
    )
    assert res_enemy.single_digit == 8
    assert res_enemy.owner_harmony_score < 50  # Strictly penalizes enemy number under 18 Oct Table


def test_vehicle_bank_audit_engine():
    from app.services.astrology.numerology_engine import audit_vehicle_bank_numerology

    # Vehicle Plate
    v_res = audit_vehicle_bank_numerology(
        "WB 02 AK 1234", audit_type="vehicle", mulank=1, bhagyank=5
    )
    assert v_res.audit_type == "vehicle"
    assert v_res.total_sum > 0
    assert 1 <= v_res.single_digit <= 9
    assert v_res.safety_rating != ""

    # Bank Account
    b_res = audit_vehicle_bank_numerology("123456789012", audit_type="bank", mulank=5, bhagyank=6)
    assert b_res.audit_type == "bank"
    assert b_res.total_sum > 0
    assert 1 <= b_res.single_digit <= 9
    assert b_res.remedy_bn != ""


async def test_api_endpoints_numerology(client):
    # 1. Name Correct Endpoint
    resp = await client.post(
        "/api/v1/numerology/name/correct", json={"name": "Rahul", "mulank": 1, "bhagyank": 5}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert "suggestions" in data["data"]

    # 2. Mobile Compare Endpoint
    resp = await client.post(
        "/api/v1/numerology/mobile/compare",
        json={"numbers": ["9830123456", "9810654321"], "mulank": 1, "bhagyank": 5},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["best_number"] != ""

    # 3. Business Endpoint
    resp = await client.post(
        "/api/v1/numerology/business",
        json={
            "brand_name": "Zenith AI",
            "industry": "technology",
            "owner_mulank": 1,
            "owner_bhagyank": 5,
        },
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["industry_fit_score"] > 0

    # 4. Vehicle/Bank Endpoint
    resp = await client.post(
        "/api/v1/numerology/vehicle-bank",
        json={"input_string": "DL 01 AB 9999", "audit_type": "vehicle", "mulank": 1, "bhagyank": 5},
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["safety_rating"] != ""


def test_name_vibration_cross_linking():
    from app.schemas.face_reading import FaceScanResponse, QualityChecksOut
    from app.schemas.palm_reading import PalmScanResponse
    from app.services.astrology.numerology_engine import generate_name_vibration_insight

    # 1. Somya ('S' initial - Jupiter / Aggressive & Respect Archetype)
    somya_insight = generate_name_vibration_insight("Somya")
    assert somya_insight["initial_letter"] == "S"
    assert "Jupiter" in somya_insight["ruling_graha"]
    assert "Respected Luminary" in somya_insight["archetype_title"]
    assert any("Posture Locking" in s for s in somya_insight["active_sutras"])
    assert len(somya_insight["personality_traits"]) > 50

    # 2. Rahul ('R' initial - Moon / Compassionate Guardian)
    rahul_insight = generate_name_vibration_insight("Rahul")
    assert rahul_insight["initial_letter"] == "R"
    assert "Moon" in rahul_insight["ruling_graha"]
    assert "Compassionate Guardian" in rahul_insight["archetype_title"]

    # 3. Graceful handling of empty or invalid input
    assert generate_name_vibration_insight("") == {}
    assert generate_name_vibration_insight("123#$") == {}

    # 4. Schema verification in PalmScanResponse
    palm_resp = PalmScanResponse(
        scan_id="test_palm_scan",
        status="ok",
        name_vibration_insight=somya_insight,
    )
    assert palm_resp.name_vibration_insight["initial_letter"] == "S"

    # 5. Schema verification in FaceScanResponse
    face_resp = FaceScanResponse(
        scan_id="test_face_scan",
        status="ACCEPTED",
        quality_checks=QualityChecksOut(),
        name_vibration_insight=somya_insight,
    )
    assert face_resp.name_vibration_insight["initial_letter"] == "S"


def test_name_correction_negative_syllables_and_multilingual():
    import re

    from app.services.astrology.name_correction import TARGETS
    from app.services.astrology.numerology_engine import correct_name_spelling

    # 1. User-reported failure case: "Samiran" (Driver 3, Destiny 6) contains "RAN"
    res = correct_name_spelling("Samiran", mulank=3, bhagyank=6, language="bn")
    assert res.original_compound == 17
    assert "RAN" in res.negative_syllables
    assert 3 <= len(res.suggestions) <= 5
    for s in res.suggestions:
        assert "RAN" not in s.suggested_spelling.upper()
        assert s.new_compound in TARGETS

    # 2. Broad coverage: short, negative-syllable, multi-word & prefixed names must never return 0 results
    for nm in (
        "Samiran Samanta",
        "Kiran",
        "Alok",
        "Pranab",
        "Madhav",
        "Sadanand",
        "Om",
        "Dr. Samiran Kumar Samanta",
    ):
        out = correct_name_spelling(nm, mulank=3, bhagyank=6, language="en")
        # 3 / 6 rules out many numbers for "Pranab", and "Om" has only two letters. An honest
        # note is given instead of a spelling on a number the book forbids.
        if nm in ("Om", "Pranab"):
            assert out.suggestions or out.target_notice
        else:
            assert len(out.suggestions) >= 2, (
                f"Expected suggestions for {nm!r}, got {len(out.suggestions)}"
            )
        if " " in nm and not nm.startswith("Dr."):
            assert any(" " in sug.suggested_spelling for sug in out.suggestions)

    # 3. Target compounds explicitly selected in dropdown must match cleanly
    for tc in (23, 27, 32):
        targeted = correct_name_spelling(
            "Samiran", mulank=3, bhagyank=6, target_compound=tc, language="en"
        )
        assert len(targeted.suggestions) > 0
        assert targeted.suggestions[0].new_compound == tc
    # 17 -> 41 would need letters worth 24 more, which no natural spelling has.
    far = correct_name_spelling("Samiran", 3, 6, target_compound=41, language="en")
    assert far.suggestions and far.target_notice and "41" in far.target_notice

    # 4. Script purity across en / bn / hi
    bn_re = re.compile(r"[\u0980-\u09FF]")
    hi_re = re.compile(r"[\u0900-\u0963\u0966-\u097F]")

    en_out = correct_name_spelling("Samiran", mulank=3, bhagyank=6, language="en")
    en_text = (
        en_out.original_quality
        + en_out.general_guidance
        + "".join(
            s.sound_harmony + s.why_auspicious + s.compound_quality for s in en_out.suggestions
        )
    )
    assert not bn_re.search(en_text)
    assert not hi_re.search(en_text)

    hi_out = correct_name_spelling("Samiran", mulank=3, bhagyank=6, language="hi")
    hi_text = (
        hi_out.original_quality
        + hi_out.general_guidance
        + "".join(
            s.sound_harmony + s.why_auspicious + s.compound_quality for s in hi_out.suggestions
        )
    )
    assert len(hi_re.findall(hi_text)) > 20
    assert not bn_re.search(hi_text)


def test_numerology_dasha_matches_vedic_engine_and_client_rules():
    """dasha_timeline and vedic_numerology.dasha_cycle must agree, on every day."""
    from datetime import date, timedelta

    from app.services.astrology.vedic_numerology import calculate_vedic_numerology

    for birth, mulank in (
        ("1990-05-30", 3),
        ("1996-02-29", 2),
        ("1987-08-12", 3),
        ("2001-12-31", 4),
    ):
        vedic = calculate_vedic_numerology(birth, mulank, 1)["dasha_cycle"]
        day = date.fromisoformat(birth)
        for _ in range(400):
            day += timedelta(days=37)
            if day.year > int(birth[:4]) + 80:
                break
            md, ad, pd = calculate_numerology_dasha(birth, mulank, 1, today=day)
            cur = next(x for x in vedic if x["start_date"] <= day.isoformat() < x["end_date"])
            cur_ad = next(
                a for a in cur["antardashas"] if a["start_date"] <= day.isoformat() < a["end_date"]
            )
            assert (md.number, md.start_date, md.end_date) == (
                cur["number"],
                cur["start_date"],
                cur["end_date"],
            )
            assert (ad.number, ad.start_date, ad.end_date) == (
                cur_ad["number"],
                cur_ad["start_date"],
                cur_ad["end_date"],
            )
            assert pd.start_date <= day.isoformat() <= pd.end_date
            # PD sequence starts with the AD number.
            assert md.start_date[5:] == birth[5:] or birth[5:] == "02-29"


def test_numerology_dasha_antardasha_starts_with_mahadasha_number():
    from datetime import date

    md, ad, pd = calculate_numerology_dasha("1990-05-30", 3, 1, today=date(2023, 6, 1))
    assert (md.number, md.start_date, md.end_date) == (9, "2023-05-30", "2032-05-30")
    assert ad.number == 9 and ad.start_date == "2023-05-30"  # MD 9 opens with AD 9
    assert pd.number == 9  # and AD 9 opens with PD 9
    md, ad, pd = calculate_numerology_dasha("1990-05-30", 3, 1, today=date(2026, 12, 9))
    assert (ad.number, ad.start_date, ad.end_date) == (4, "2026-05-30", "2027-03-18")


def test_lo_shu_uses_true_chinese_order_distinct_from_vedic():
    """Chinese Lo Shu must use 4-9-2 / 3-5-7 / 8-1-6 & Golden 4-5-6 / Silver 2-5-8."""
    grid_cells, planes, raj_yogas, _, _ = calculate_lo_shu_grid(
        "1995-05-24", 6, 8, 4, language="en"
    )
    order = [c.digit for c in grid_cells]
    assert order == [4, 9, 2, 3, 5, 7, 8, 1, 6]
    plane_names = [p.name for p in planes]
    assert any("Mental" in p for p in plane_names)  # 4-9-2 present
    assert any("Golden" in y.name and y.is_active for y in raj_yogas)  # 4, 5, 6 present


def test_mobile_repetition_and_avoid_pairs_canon():
    """11/33/55/66 at 2x are positive; 22/44/77/88/99 at 2x+ and 36/63/49/94/58/85 must be flagged."""
    mob_warn = calculate_mobile_numerology(
        "9836224477", mulank=3, bhagyank=6, birth_date_str="1990-05-12", language="en"
    )
    rep_map = {r.digit: r for r in mob_warn.digit_repetitions}
    assert "Caution" in rep_map[2].effect
    assert "Avoid" in rep_map[4].effect
    assert any("36" in w for w in mob_warn.warnings_avoid)
    assert len(mob_warn.fourth_aspects) >= 1
    assert len(mob_warn.lucky_pins) == 2
    assert mob_warn.charging_direction
    assert mob_warn.last_six_summary
    assert mob_warn.last_two_digits_alert

    # 11 / 55 at 2x must NOT be flagged as warnings
    mob_good = calculate_mobile_numerology(
        "9115523468", mulank=1, bhagyank=5, birth_date_str="1990-05-10", language="en"
    )
    rep_good = {r.digit: r for r in mob_good.digit_repetitions}
    assert rep_good[1].count == 2 and rep_good[1].effect not in mob_good.warnings_avoid
    assert (
        rep_good[5].count == 2
        and "Auspicious" in rep_good[5].effect
        and rep_good[5].effect not in mob_good.warnings_avoid
    )


def test_indic_phonetic_name_and_components():
    """Bengali/Hindi names should phonetically compute non-zero Chaldean values & 4-component breakdown."""
    res_bn = calculate_name_numerology(
        "রাহুল শর্মা", mulank=1, bhagyank=5, birth_date_str="1995-08-15", language="bn"
    )
    assert res_bn.chaldean_total > 0
    assert 1 <= res_bn.single_number <= 9
    assert len(res_bn.component_breakdown) >= 2
    assert res_bn.name_number_eligibility

    res_hi = calculate_name_numerology("राहुल शर्मा", mulank=1, bhagyank=5, language="hi")
    assert res_hi.chaldean_total > 0


def test_full_numerology_en_hi_no_bengali_leak_and_deep_dasha():
    import re

    bn_re = re.compile("[\u0980-\u09ff]")
    en_res = calculate_full_numerology(
        "Rahul Kumar Sharma",
        "1990-05-30",
        "male",
        "9830155661",
        prediction_year=2026,
        calling_names=["Sunny"],
        language="en",
    )
    d = en_res.model_dump(mode="json")
    # Exclude explicit trilingual fields (*_bn keys in vedic_numerology / active_sutras)
    d.pop("vedic_numerology", None)
    if d.get("name_analysis"):
        d["name_analysis"].pop("active_sutras", None)
    assert not bn_re.search(str(d)), "English full numerology leaked Bengali script"
    assert en_res.active_dasha_insight is not None
    assert "sd" in en_res.active_dasha_insight
    assert "four_domains" in en_res.active_dasha_insight
    assert len(en_res.name_analysis.calling_names_analyses) == 1


def test_couple_compatibility_endpoint_engine():
    compat = calculate_couple_compatibility(
        partner_a_name="Rahul Sharma",
        partner_a_dob="1990-05-30",
        partner_b_name="Priya Das",
        partner_b_dob="1992-08-14",
        profession="business",
        language="en",
    )
    assert 0 <= compat.compatibility_score <= 100
    assert compat.partner_a["mulank"] == 3
    assert compat.partner_b["mulank"] == 5
    assert isinstance(compat.partner_a_fills_b_missing, list)
    assert compat.profession_note and "Business" in compat.profession_note


def test_mobile_03_switching_protocol_pin_audit_and_19_professions():
    """03.pdf pp.149-176: switching protocol, 19 professions, DOB-unknown Total 5, & PIN auditor."""
    mob = calculate_mobile_numerology(
        "9830155661", mulank=1, bhagyank=5, birth_date_str="", language="en"
    )
    assert len(mob.switching_protocol) == 3
    assert any("WhatsApp" in s for s in mob.switching_protocol)
    assert len(mob.purpose_pins) >= 6
    assert mob.dob_unknown_note and "5" in mob.dob_unknown_note

    pin_res = evaluate_mobile_pin(
        pin="3569", mulank=1, bhagyank=5, birth_date="1990-05-12", language="en"
    )
    assert pin_res.root_total == 5
    assert pin_res.is_auspicious is True

    # Test newly added 03.pdf professions (lawyer, politician, events, sports)
    cmp = compare_mobile_numbers(
        ["9838173155", "9844882244"],
        mulank=3,
        bhagyank=5,
        profession="lawyer",
        birth_date=None,
        language="en",
    )
    assert cmp.items[0].profession_match is True
    assert cmp.best_number == "9838173155"


def test_sd_schedule_and_canonical_numerology_facade():
    """vedic-numero.txt hourly SD schedule & single canonical source in numerology.py facade."""
    from app.services.astrology.numerology import (
        calculate_chaldean_name,
        calculate_vedic_grid,
    )
    from app.services.astrology.numerology import (
        calculate_mobile_numerology as facade_mob,
    )

    full_res = calculate_full_numerology(
        "Aarav D. Mehta", "1990-05-30", "male", "9830155661", language="en"
    )
    sd_slots = full_res.active_dasha_insight.get("sd_schedule", [])
    assert len(sd_slots) == 9
    assert sum(1 for s in sd_slots if s["is_current"]) == 1

    # Single-digit 1..9 compound lookup works even on single letter "A"
    short_name = calculate_chaldean_name("A", mulank=1, bhagyank=1, language="en")
    assert short_name["compound_total"] == 1 and short_name["compound_name"]

    # Facade Vedic Grid returns Indian 3-1-9 grid matching vedic_numerology
    v_grid = calculate_vedic_grid(30, 5, 1990)
    assert "mental_plane" in v_grid["planes"]
    m_res = facade_mob("9830155661", mulank=3, bhagyank=1, language="en")
    assert len(m_res["fourth_aspects"]) >= 1


def _strings(obj, path=""):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield from _strings(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for value in obj:
            yield from _strings(value, f"{path}[]")
    elif isinstance(obj, str):
        yield path, obj


def test_each_language_uses_its_own_script():
    """English output has no Bengali/Hindi text, Hindi has no Bengali, Bengali has no Hindi-only lines."""
    import re

    bengali = re.compile(r"[ঀ-৿]")
    hindi = re.compile(r"[ऀ-ॣ०-ॿ]")  # the danda is shared by both scripts
    skip = re.compile(
        r"(_bn|_hi|_en|hindi_sutra|english_sutra|bengali_sutra|mantra|\.name$|full_name)"
    )
    for lang in ("en", "bn", "hi"):
        for name, dob in (
            ("Abhinav Dhruv Hari", "1990-08-14"),
            ("Pooja Rani Sharma", "1972-01-19"),
        ):
            res = calculate_full_numerology(
                full_name=name,
                birth_date_str=dob,
                gender="female",
                mobile_number="9876543210",
                prediction_year=2027,
                calling_names=["Raju", "Munna"],
                language=lang,
            )
            for path, text in _strings(res.model_dump()):
                if skip.search(path):
                    continue
                if lang == "en":
                    assert not (bengali.search(text) or hindi.search(text)), (lang, path, text[:60])
                elif lang == "hi":
                    assert not bengali.search(text), (lang, path, text[:60])
                else:
                    assert not (hindi.search(text) and not bengali.search(text)), (
                        lang,
                        path,
                        text[:60],
                    )


def test_birth_date_decides_the_numbers_of_every_tool() -> None:
    """14 May 1998 is mulank 5 and bhagyank 1, also when the caller sends only the date."""
    from app.api.v1.numerology import MobileOnlyRequest, NameOnlyRequest, correct_mobile_endpoint
    from app.schemas.numerology import (
        MobileCompareRequest,
        MobileCorrectionRequest,
        MobilePinAuditRequest,
    )

    born = {"birth_date": "1998-05-14"}
    for made in (
        NameOnlyRequest(name="Rahul", **born),
        MobileOnlyRequest(mobile_number="9830012345", **born),
        MobileCompareRequest(numbers=["9830012345"], **born),
        MobilePinAuditRequest(pin="3673", **born),
        MobileCorrectionRequest(mobile_number="9830012345", mulank=3, **born),
    ):
        assert (made.mulank, made.bhagyank) == (5, 1)
    without = MobileOnlyRequest(mobile_number="9830012345", mulank=7, bhagyank=2)
    assert (without.mulank, without.bhagyank) == (7, 2)

    answer = correct_mobile_endpoint(
        MobileCorrectionRequest(mobile_number="9830012345", language="en", **born)
    ).data
    assert answer is not None
    assert all("numbers 5 and 1" in s.why_lucky for s in answer.suggestions)
