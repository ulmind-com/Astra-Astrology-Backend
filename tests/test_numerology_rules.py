"""The client's numerology rules, one test for each that was wrong or missing."""

import random
import re
from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api.v1 import numerology as api
from app.schemas.numerology import (
    CoupleNumerologyRequest,
    CoupleNumerologyResponse,
    MobileCompareRequest,
    NumerologyCalculateRequest,
    VehicleBankAuditRequest,
)
from app.services.astrology import numerology_engine as eng
from app.services.astrology.numerology_profiles import PROFILE_FACTS, yantra
from app.services.astrology.vedic_numerology import calculate_vedic_numerology

LANGS = ("en", "bn", "hi")
LATIN = re.compile(r"[A-Za-z]{3,}")


def test_year_number_adds_the_weekday_of_the_birthday() -> None:
    # 12 May 1991 was a Sunday: 5 + 12 + 91 + 1 = 109.
    assert eng.personal_year_number(5, 12, 1991) == 1
    # 28 February 2027 is a Sunday: 2 + 29 + 27 + 1 = 59.
    assert eng.personal_year_number(2, 29, 2027) == 5


def test_varshphal_uses_the_same_year_number() -> None:
    from app.models.report_store import ReportPerson
    from app.services.report_store.varshphal_pdf import _personal_year

    p = ReportPerson(name="A", gender="male", day=12, month=5, year=1991, hour=1, minute=0)
    assert _personal_year(p, 2027) == eng.personal_year_number(5, 12, 2027)


@pytest.mark.parametrize("n", range(1, 10))
def test_every_profile_is_complete_in_each_language(n: int) -> None:
    square = yantra(n)
    sums = {sum(r) for r in square} | {sum(c) for c in zip(*square, strict=True)}
    assert len(sums) == 1
    for lang in LANGS:
        p = eng.build_mulank_profile(n, lang)
        assert p.lucky_dates == list(PROFILE_FACTS[n]["lucky_dates"])
        assert p.items and p.lucky_years and len(p.colors) == len(p.color_keys)
        if lang != "en":
            assert not LATIN.search(" ".join([p.items, p.deity, p.direction, *p.colors]))


def test_vedic_cells_carry_reading_work_health_and_remedy() -> None:
    v = calculate_vedic_numerology("1998-05-14", 5, 1)
    for cell in v["grid_cells"]:
        for lang in LANGS:
            assert all(cell[f"{k}_{lang}"] for k in ("verdict", "work", "health", "remedy"))
    assert all(m["direction_bn"] and m["direction_hi"] for m in v["missing_numbers"])


@pytest.mark.parametrize("lang", LANGS)
def test_name_advice_agrees_with_the_correction_tool(lang: str) -> None:
    from app.services.astrology import name_correction as nc

    for m in range(1, 10):
        for b in range(1, 10):
            res = eng.calculate_name_numerology("Rahul Sharma", m, b, language=lang)
            for n in res.suitable_numbers:
                status, _ = nc.check_number(n, nc.Person(m, b, None), "RS", lang)
                assert status in ("best", "safe"), (m, b, n)


def test_names_with_accents_and_other_scripts() -> None:
    assert eng.read_name("José D'Souza")[0] == ["JOSE", "DSOUZA"]
    assert eng.read_name("রাহুল শর্মা")[0]
    for lang in LANGS:
        with pytest.raises(ValueError, match="."):
            eng.read_name("123 !!", lang)


def test_mobile_numbers_are_read_or_refused() -> None:
    assert eng.clean_mobile("+91 98765 43210") == "9876543210"
    assert eng.clean_mobile("09876543210") == "9876543210"
    assert eng.clean_mobile("৯৮৭৬৫৪৩২১০") == "9876543210"
    for bad in ("98765", "0000000000", "", "98765432101234"):
        with pytest.raises(ValueError, match="."):
            eng.clean_mobile(bad)


def test_suggested_numbers_and_pins_always_suit() -> None:
    rng = random.Random(11)
    start = date(1950, 1, 1)
    for _ in range(120):
        born = (start + timedelta(days=rng.randrange(25000))).isoformat()
        m, b = eng.calculate_mulank(int(born[8:])), eng.calculate_bhagyank(born)
        number = str(rng.randint(6, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(9))
        res = eng.correct_mobile_number(number, m, b, birth_date=born, language="en")
        assert len(res.suggestions) >= 3, (number, born)
        for s in res.suggestions:
            total = sum(map(int, s.suggested_number))
            assert total == s.new_total_sum and total not in eng.BAD_TOTALS
            assert s.new_single_digit in res.recommended_roots
            pairs = {s.suggested_number[i : i + 2] for i in range(len(s.prefix_kept), 9)}
            assert not pairs & eng.MALEFIC_PAIRS.keys()
        audit = eng.calculate_mobile_numerology(number, m, b, born, language="en")
        for pin in audit.lucky_pins:
            text = pin["pin_suggestion"]
            assert len(text) == pin["length"] and "0" not in text
            check = eng.evaluate_mobile_pin(
                pin=text, mulank=m, bhagyank=b, birth_date=born, language="en"
            )
            assert check.is_auspicious, (text, m, b)
        for group in audit.purpose_pins:
            for d in group["details"]:
                assert eng.reduce_to_single_digit(sum(map(int, d["pin"]))) == d["root"]


@pytest.mark.parametrize("lang", LANGS)
def test_no_source_file_is_named(lang: str) -> None:
    res = eng.calculate_full_numerology(
        "Asha Sharma", "1998-05-14", "female", "9449188128", 2027, language=lang
    )
    text = res.model_dump_json()
    assert not re.search(r"\.pdf|পিডিএফ|\.docx", text)
    fix = eng.correct_mobile_number("9449188128", 5, 1, "1998-05-14", language=lang)
    assert not re.search(r"\.pdf|পিডিএফ|\.docx", fix.model_dump_json())


@pytest.mark.parametrize("lang", LANGS)
def test_couple_score_does_not_depend_on_order(lang: str) -> None:
    def score(a: tuple[str, str], b: tuple[str, str]) -> CoupleNumerologyResponse:
        return eng.calculate_couple_compatibility(
            partner_a_name=a[0],
            partner_a_dob=a[1],
            partner_b_name=b[0],
            partner_b_dob=b[1],
            language=lang,
        )

    asha, rahul = ("Asha", "1998-05-14"), ("Rahul", "1994-11-08")
    one, two = score(asha, rahul), score(rahul, asha)
    assert one.compatibility_score == two.compatibility_score
    assert "Asha" in one.summary and "[" not in one.summary


def test_business_industry_must_be_known() -> None:
    with pytest.raises(ValueError, match="."):
        eng.evaluate_business_numerology("Astra", "quantum gardening", language="en")
    res = eng.evaluate_business_numerology("Astra", "real_estate", language="bn")
    assert res.industry_label and not LATIN.search(res.industry_label)


def test_vehicle_harmony_only_when_the_owner_is_known() -> None:
    alone = eng.audit_vehicle_bank_numerology("WB 02 AB 1234", "vehicle", language="en")
    owned = eng.audit_vehicle_bank_numerology("WB 02 AB 1234", "vehicle", 5, 1, "en")
    assert alone.owner_harmony is None and owned.owner_harmony
    with pytest.raises(ValueError, match="."):
        eng.audit_vehicle_bank_numerology("WB AB", "vehicle", language="en")


@pytest.mark.parametrize("bad", ["2001-02-30", "2999-01-01", "1700-01-01", "", "14-05-1998"])
def test_impossible_birth_dates_are_refused(bad: str) -> None:
    with pytest.raises(ValidationError):
        NumerologyCalculateRequest(full_name="Asha", birth_date=bad)
    with pytest.raises(ValidationError):
        CoupleNumerologyRequest(
            partner_a_name="A", partner_a_dob=bad, partner_b_name="B", partner_b_dob="1998-05-14"
        )


def test_tools_explain_bad_input_in_the_users_language() -> None:
    assert MobileCompareRequest(numbers=["1"], birth_date=" ").birth_date is None
    with pytest.raises(HTTPException) as err:
        api.compare_mobile_endpoint(MobileCompareRequest(numbers=["98765"], language="bn"))
    assert err.value.status_code == 400 and "১০" in str(err.value.detail)
    with pytest.raises(HTTPException) as err:
        api.audit_vehicle_bank_endpoint(
            VehicleBankAuditRequest(input_string="ABC", language="hi")
        )
    assert err.value.status_code == 400 and not LATIN.search(str(err.value.detail))
