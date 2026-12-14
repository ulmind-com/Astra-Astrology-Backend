import re
import pytest
from app.schemas.astrology import KundliCalculateRequest
from app.services.astrology.kundli_service import calculate_kundli

_BENGALI_RE = re.compile(r"[\u0980-\u09FF]")
_DEVANAGARI_RE = re.compile(r"[\u0900-\u0963\u0966-\u097F]")
_INDIC_RE = re.compile(r"[\u0900-\u097F\u0980-\u09FF]")


def test_kundli_service_advancement_fields():
    payload = KundliCalculateRequest(
        name="Test Native",
        gender="male",
        day=15,
        month=8,
        year=1995,
        hour=10,
        minute=30,
        second=0,
        period="AM",
        place="Kolkata, West Bengal, India",
        latitude=22.5726,
        longitude=88.3639,
        language="bn",
    )

    res = calculate_kundli(payload)

    # 1. Base checks
    assert res.personal_details.name == "Test Native"
    assert len(res.d1_planets) >= 7
    assert len(res.d9_planets) >= 7

    # 2. Advanced Divisional Charts
    assert len(res.d10_planets) >= 7
    assert 1 <= res.d10_asc_sign <= 12
    assert len(res.d7_planets) >= 7
    assert 1 <= res.d7_asc_sign <= 12

    # 3. Planetary Dignities & Avasthas
    assert len(res.planetary_dignities) == 9
    for dig in res.planetary_dignities:
        assert dig.planet in ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
        assert dig.dignity in ["Exalted", "Debilitated", "Moolatrikona", "Own Sign", "Friendly Sign", "Neutral Sign", "Enemy Sign"]
        assert dig.avastha in ["Bal", "Kumar", "Yuva", "Vriddha", "Mrita"]
        assert dig.dignity_bn != ""

    # 4. 12 House Predictions
    assert len(res.house_predictions) == 12
    for h in res.house_predictions:
        assert 1 <= h.house_number <= 12
        assert h.house_name_bn != ""
        assert h.overview_bn != ""
        assert h.career_wealth_effect_bn != ""
        assert h.relationship_family_effect_bn != ""

    # 5. Extended Yogas & Raj Yogas
    assert len(res.extended_yogas) >= 1
    for y in res.extended_yogas:
        assert y.name_bn != ""
        assert y.description_bn != ""
        assert y.effects_bn != ""

    # 6. Doshas Analysis
    assert len(res.doshas_analysis) >= 4
    dosha_names = [d.dosha_name for d in res.doshas_analysis]
    assert "Manglik Dosha" in dosha_names
    assert "Kaal Sarp Dosha" in dosha_names
    assert "Pitra Dosha" in dosha_names
    assert "Guru Chandal Dosha" in dosha_names

    # 7. Remedies
    assert res.remedies is not None
    assert res.remedies.life_stone.stone_name_bn != ""
    assert res.remedies.lucky_stone.stone_name_bn != ""
    assert res.remedies.career_stone.stone_name_bn != ""
    assert res.remedies.rudraksha_recommendation_bn != ""
    assert res.remedies.ishta_devata_bn != ""

    # 8. Current Dasha Info
    assert res.current_dasha is not None
    assert res.current_dasha.mahadasha_lord != ""
    assert res.current_dasha.antardasha_lord != ""
    assert res.current_dasha.verdict_bn != ""


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_kundli_trilingual_fields_never_leak_across_languages(lang: str):
    payload = KundliCalculateRequest(
        name="Trilingual Test",
        gender="male",
        day=15,
        month=8,
        year=1995,
        hour=10,
        minute=30,
        second=0,
        period="AM",
        place="Kolkata, West Bengal, India",
        latitude=22.5726,
        longitude=88.3639,
        language=lang,
    )
    res = calculate_kundli(payload)

    def _assert_clean_en(value: str | None, field: str):
        assert value and value.strip(), f"[{lang}] missing English field {field}"
        assert not _INDIC_RE.search(value), f"[{lang}] Indic script leaked into {field}: {value!r}"

    def _assert_clean_bn(value: str | None, field: str):
        assert value and value.strip(), f"[{lang}] missing Bengali field {field}"
        assert not _DEVANAGARI_RE.search(value), f"[{lang}] Devanagari leaked into {field}: {value!r}"

    def _assert_clean_hi(value: str | None, field: str):
        assert value and value.strip(), f"[{lang}] missing Hindi field {field}"
        assert not _BENGALI_RE.search(value), f"[{lang}] Bengali leaked into {field}: {value!r}"

    # 1. 12 House Predictions
    assert len(res.house_predictions) == 12
    for h in res.house_predictions:
        for attr in ("overview", "career_wealth_effect", "relationship_family_effect"):
            _assert_clean_en(getattr(h, f"{attr}_en"), f"house[{h.house_number}].{attr}_en")
            _assert_clean_bn(getattr(h, f"{attr}_bn"), f"house[{h.house_number}].{attr}_bn")
            _assert_clean_hi(getattr(h, f"{attr}_hi"), f"house[{h.house_number}].{attr}_hi")

    # 2. Current Running Dasha
    assert res.current_dasha is not None
    for attr in ("verdict", "guidance"):
        _assert_clean_en(getattr(res.current_dasha, f"{attr}_en"), f"current_dasha.{attr}_en")
        _assert_clean_bn(getattr(res.current_dasha, f"{attr}_bn"), f"current_dasha.{attr}_bn")
        _assert_clean_hi(getattr(res.current_dasha, f"{attr}_hi"), f"current_dasha.{attr}_hi")

    # 3. Doshas Analysis
    assert len(res.doshas_analysis) >= 4
    for d in res.doshas_analysis:
        _assert_clean_en(d.remedy_en, f"dosha[{d.dosha_name}].remedy_en")
        _assert_clean_bn(d.remedy_bn, f"dosha[{d.dosha_name}].remedy_bn")
        _assert_clean_hi(d.remedy_hi, f"dosha[{d.dosha_name}].remedy_hi")
        if d.specific_type_en or d.specific_type_bn or d.specific_type_hi:
            _assert_clean_en(d.specific_type_en, f"dosha[{d.dosha_name}].specific_type_en")
            _assert_clean_bn(d.specific_type_bn, f"dosha[{d.dosha_name}].specific_type_bn")
            _assert_clean_hi(d.specific_type_hi, f"dosha[{d.dosha_name}].specific_type_hi")

    # 4. Remedies
    assert res.remedies is not None
    _assert_clean_en(res.remedies.rudraksha_recommendation_en, "remedies.rudraksha_en")
    _assert_clean_bn(res.remedies.rudraksha_recommendation_bn, "remedies.rudraksha_bn")
    _assert_clean_hi(res.remedies.rudraksha_recommendation_hi, "remedies.rudraksha_hi")
    _assert_clean_en(res.remedies.ishta_devata_en, "remedies.ishta_devata_en")
    _assert_clean_bn(res.remedies.ishta_devata_bn, "remedies.ishta_devata_bn")
    _assert_clean_hi(res.remedies.ishta_devata_hi, "remedies.ishta_devata_hi")
    _assert_clean_en(res.remedies.favorable_direction_en, "remedies.favorable_direction_en")
    _assert_clean_bn(res.remedies.favorable_direction_bn, "remedies.favorable_direction_bn")
    _assert_clean_hi(res.remedies.favorable_direction_hi, "remedies.favorable_direction_hi")
    for stone_key in ("life_stone", "lucky_stone", "career_stone"):
        stone = getattr(res.remedies, stone_key)
        _assert_clean_en(stone.category_en, f"{stone_key}.category_en")
        _assert_clean_en(stone.beej_mantra_en, f"{stone_key}.beej_mantra_en")
        _assert_clean_bn(stone.beej_mantra_bn, f"{stone_key}.beej_mantra_bn")
        _assert_clean_hi(stone.beej_mantra_hi, f"{stone_key}.beej_mantra_hi")

    # 5. Yogas status & Active Yogas Details
    assert len(res.yogas_status) >= 1
    for y in res.yogas_status:
        _assert_clean_en(y.description_en, f"yoga[{y.name}].description_en")
        _assert_clean_bn(y.description_bn, f"yoga[{y.name}].description_bn")
        _assert_clean_hi(y.description_hi, f"yoga[{y.name}].description_hi")

    assert len(res.active_yogas_details) >= 1
    for ay in res.active_yogas_details:
        _assert_clean_en(ay.description_en, f"active_yoga[{ay.name}].description_en")
        _assert_clean_bn(ay.description_bn, f"active_yoga[{ay.name}].description_bn")
        _assert_clean_hi(ay.description_hi, f"active_yoga[{ay.name}].description_hi")
        _assert_clean_en(ay.effects_en, f"active_yoga[{ay.name}].effects_en")
        _assert_clean_bn(ay.effects_bn, f"active_yoga[{ay.name}].effects_bn")
        _assert_clean_hi(ay.effects_hi, f"active_yoga[{ay.name}].effects_hi")


def test_unified_kundli_enrichment_and_siddh_rule38():
    """Verify Avakhada, 337-bindu SAV, Kaal Purusha, Topic Reports, Numerology Sync & Rule #38."""
    for lang in ("en", "bn", "hi"):
        res = calculate_kundli(
            KundliCalculateRequest(
                name="Test Native",
                gender="male",
                day=15,
                month=8,
                year=1995,
                hour=10,
                minute=30,
                second=0,
                period="AM",
                place="Kolkata, West Bengal, India",
                latitude=22.5726,
                longitude=88.3639,
                language=lang,
            )
        )
        assert res.planetary_info.varna
        assert res.planetary_info.vashya
        assert res.planetary_info.paya
        assert res.avakhada_chakra is not None
        assert res.ashtakavarga is not None
        assert len(res.ashtakavarga.sav) == 12
        assert sum(res.ashtakavarga.sav) == 337
        assert len(res.chalit_planets) == len(res.d1_planets)
        assert len(res.moon_chart_planets) == len(res.d1_planets)
        assert len(res.kaal_purusha_insights) == 12
        assert res.jaimini_summary is not None
        assert res.jaimini_summary.get("chara_karakas")
        assert res.graha_drishti is not None
        assert len(res.graha_drishti.get("houses", [])) == 12
        assert res.rashi_profile_lagna is not None
        assert res.rashi_profile_moon is not None
        assert res.client_nakshatra_techniques is not None
        assert len(res.topic_reports) == 6
        assert res.numerology_name_sync is not None
        assert 1 <= res.numerology_name_sync.mulank <= 9
        assert 1 <= res.numerology_name_sync.bhagyank <= 9
        assert res.siddh_sutras is not None
        assert res.siddh_sutras.birth_time_sun_check is not None
        assert 1 <= res.siddh_sutras.birth_time_sun_check.actual_sun_house <= 12
        # Verify localized Jaimini, Graha Drishti, Nakshatra Techniques & Tajika Annual
        first_karaka = next(iter(res.jaimini_summary["chara_karakas"].values()))
        assert first_karaka.get("planet_local")
        assert first_karaka.get("sign_local")
        first_house_drishti = res.graha_drishti["houses"][0]
        assert first_house_drishti.get("verdict_local")
        assert res.client_nakshatra_techniques.get("nakshatra_name_local")
        for m in res.client_nakshatra_techniques.get("matched", []):
            assert m.get("theme_local")
        assert res.tajika_annual is not None
        assert res.tajika_annual.get("year_lord_local")
        assert res.tajika_annual.get("muntha_sign_local")
        assert len(res.tajika_annual.get("office_bearers", [])) == 5
        assert len(res.tajika_annual.get("planets", [])) == 9


def test_siddh_expanded_gender_conjunction_d9_career():
    """Verify Male vs Female marriage rules, conjunctions, D9 Navamsa & career sutras."""
    from types import SimpleNamespace
    from app.services.astrology.siddh_sutras import evaluate_kundli_siddh_sutras

    def _pl(name, house, sign, d9_sign=None, d9_house=None, retro=False):
        return SimpleNamespace(
            name=name,
            house_num=house,
            sign_num=sign,
            d9_sign_num=d9_sign or sign,
            d9_house_num=d9_house or house,
            is_retrograde=retro,
        )

    planets = [
        _pl("Sun", 10, 1, d9_sign=1, d9_house=10),
        _pl("Moon", 4, 2, d9_sign=2, d9_house=4),      # Moon exalted in Taurus (Female #102) & Vargottama
        _pl("Mars", 7, 10, d9_sign=10, d9_house=7),
        _pl("Mercury", 9, 6, d9_sign=6, d9_house=9),    # Exalted Mercury in Virgo
        _pl("Jupiter", 3, 12, d9_sign=12, d9_house=3),  # Jupiter 6th from Mercury -> Vaak Siddhi (#222)
        _pl("Venus", 6, 12, d9_sign=12, d9_house=6),    # Venus in Pisces (Male #218) & 6th (Male #198)
        _pl("Saturn", 3, 11, d9_sign=11, d9_house=3),
        _pl("Rahu", 12, 8, d9_sign=8, d9_house=12),     # 10th from Saturn -> Rise away (#230)
        _pl("Ketu", 6, 2, d9_sign=2, d9_house=6),
    ]

    for lang in ("en", "bn", "hi"):
        male_res = evaluate_kundli_siddh_sutras(
            d1_asc_sign=4, d1_planets=planets, gender="male", language=lang, birth_hour=12, native_name="Aarav"
        )
        female_res = evaluate_kundli_siddh_sutras(
            d1_asc_sign=4, d1_planets=planets, gender="female", language=lang, birth_hour=12, native_name="Meera"
        )
        m_codes = {s["code"] for s in male_res["sutras"]}
        f_codes = {s["code"] for s in female_res["sutras"]}
        assert "sutra_male_venus_pisces" in m_codes
        assert "sutra_male_venus_6th_spouse_care" in m_codes
        assert "sutra_female_exalted_moon_inlaws" in f_codes
        assert "sutra_d9_vargottama_planets" in m_codes
        assert "sutra_d9_marriage_dharma" in m_codes
        assert "sutra_career_saturn_10th_rahu" in m_codes
        assert "sutra_career_vaak_siddhi_yoga" in m_codes
        assert "sutra_career_10th_house_field" in m_codes
        for bucket in ("sutras", "medical_yogas", "remedies", "astro_vastu"):
            for item in male_res[bucket] + female_res[bucket]:
                txt = item["title"] + " " + item["description"]
                if lang == "en":
                    assert not _INDIC_RE.search(txt), txt
                elif lang == "bn":
                    assert not _DEVANAGARI_RE.search(txt), txt
                elif lang == "hi":
                    assert not _BENGALI_RE.search(txt), txt


def test_client_nakshatra_95_techniques_and_other_star_matches():
    """Verify 95 authentic Part 1-2 techniques (Ashwini-Jyeshtha) and other_star_matches coverage."""
    from app.schemas.astrology import KundliCalculateRequest
    from app.services.astrology import client_nakshatra_rules
    from app.services.astrology.kundli_service import calculate_kundli

    summary = client_nakshatra_rules.coverage_summary()
    assert summary["techniques_total"] == 95
    assert summary["nakshatras_with_source"] == 18

    for t in client_nakshatra_rules.TECHNIQUES:
        assert 0 <= t["nak"] < 18
        assert t["theme"] in client_nakshatra_rules.THEME_LABELS_TRI
        en_t = t["rule"]["en"]
        bn_t = t["rule"]["bn"]
        hi_t = t["rule"]["hi"]
        assert en_t and not _INDIC_RE.search(en_t), t["no"]
        assert bn_t and not _DEVANAGARI_RE.search(bn_t), t["no"]
        assert hi_t and not _BENGALI_RE.search(hi_t), t["no"]

    for lang in ("en", "bn", "hi"):
        # 2004-04-30 has Moon in Purva Phalguni/Uttara Phalguni + other natal stars in Ashwini-Jyeshtha
        req = KundliCalculateRequest(
            name="Samiran Samanta",
            day=30,
            month=4,
            year=2004,
            hour=10,
            minute=30,
            period="AM",
            place="Kolaghat, West Bengal, India",
            latitude=22.43,
            longitude=87.87,
            timezone=5.5,
            language=lang,
        )
        res = calculate_kundli(req)
        cnt = res.client_nakshatra_techniques or {}
        assert "other_star_matches" in cnt
        assert isinstance(cnt["other_star_matches"], list)
        assert len(cnt.get("matched", [])) + len(cnt["other_star_matches"]) > 0
        for item in cnt["other_star_matches"]:
            txt = f"{item.get('theme_local', '')} {item.get('nakshatra_name_local', '')} {item.get('occupants_label', '')} {item.get('rule', '')}"
            if lang == "en":
                assert not _INDIC_RE.search(txt), txt
            elif lang == "bn":
                assert not _DEVANAGARI_RE.search(txt), txt
            elif lang == "hi":
                assert not _BENGALI_RE.search(txt), txt
