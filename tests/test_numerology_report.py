"""The Numerology report: real engine, all three languages, no wrong-script text.

A PDF can only draw the script its font has, so a Bengali sentence in the
English report would print as empty boxes. These tests run the real engine
over many names, dates and numbers and check every section's text.
"""

from __future__ import annotations

import random
import re

import pymupdf
import pytest

from app.models.report_store import ReportPerson
from app.schemas.report_store import NumerologyOptionsIn
from app.services.astrology.numerology_engine import (
    COMPOUND_NAMES,
    calculate_mobile_numerology,
    correct_mobile_number,
)
from app.services.report_store import numerology_pdf as npdf
from app.services.report_store import numerology_text as nt

LANGS = ("en", "bn", "hi")
_DEVA_SPAN = re.compile(r"<span class='deva'>.*?</span>", re.S)


def _person(name: str, day: int, month: int, year: int, gender: str = "male") -> ReportPerson:
    return ReportPerson(
        name=name,
        gender=gender,
        day=day,
        month=month,
        year=year,
        hour=12,
        minute=0,
        time_known=False,
    )


def _sections(person: ReportPerson, data: dict, lang: str) -> str:
    nd = data["numerology"]
    return (
        npdf._core(nd, data, lang)
        + npdf._mulank(nd, lang)
        + npdf._bhagyank(nd, lang)
        + npdf._year_and_kua(nd, data, lang)
        + npdf._grid(nd, lang)
        + npdf._dasha(nd, lang)
        + npdf._name(nd, data["name_correction"], lang)
        + npdf._calling_names(data, nd, lang)
        + npdf._mobile(nd, lang)
        + npdf._mobile_correction(data, lang)
        + npdf._mobile_compare(data, lang)
        + npdf._business_and_assets(data, nd, lang)
        + npdf._remedies(nd, lang)
    )


def test_every_compound_10_to_100_has_bengali_and_hindi() -> None:
    assert set(COMPOUND_NAMES) == set(nt.COMPOUND)
    for n, ((t_bn, t_hi), (m_bn, m_hi)) in nt.COMPOUND.items():
        assert t_bn and t_hi and m_bn and m_hi, n
        assert npdf.fits_script(t_bn + m_bn, "bn") and npdf.fits_script(t_hi + m_hi, "hi"), n


def test_every_mobile_pair_shape_and_tip_has_words() -> None:
    for a in range(10):
        for b in range(10):
            mo = calculate_mobile_numerology(f"{a}{b}13579246", 1, 1)
            first = mo.conjunction_pairs[0]
            if first.category != "Neutral":
                assert first.pair in nt.MOBILE_PAIR, first.pair
    every = calculate_mobile_numerology("1234567890", 1, 1)
    assert {s.shape_code for s in every.l_shapes_formed} <= set(nt.L_SHAPE)
    assert len(every.l_shapes_formed) == 16
    assert set(every.profession_affinity) <= set(nt.PROFESSION)
    assert len(every.profession_affinity) == 7
    assert set(every.remedial_injections) <= set(nt.MOBILE_TIP)


def test_every_mulank_and_bhagyank_has_all_fields() -> None:
    for n in range(1, 10):
        for field in ("deity", "metal", "direction", "gemstone", "daan", "health", "profession"):
            triple = nt.MULANK[n][field]
            assert all(triple), (n, field)
            for lang, text in zip(LANGS, triple, strict=True):
                assert npdf.fits_script(text, lang), (n, field, lang)
        assert all(nt.BHAGYANK[n]["summary"]) and all(nt.YEAR[n])


@pytest.mark.parametrize("lang", LANGS)
def test_no_section_mixes_scripts(lang: str) -> None:
    rng = random.Random(7)
    first = ["Asha", "Rahul", "Venkata", "Mohammed", "Priya", "Subhankar", "Zoya", "Om"]
    last = ["Sharma", "Banerjee", "Iyer", "Khan", "Das", "Chattopadhyay", "Patel", ""]
    for i in range(24):
        name = f"{rng.choice(first)} {rng.choice(last)}".strip()
        person = _person(
            name,
            rng.randint(1, 28),
            rng.randint(1, 12),
            rng.randint(1940, 2015),
            rng.choice(["male", "female"]),
        )
        mobile = "".join(str(rng.randint(0, 9)) for _ in range(10))
        data = npdf.build_numerology_data(person, mobile if i % 5 else None, lang, 2027)
        html = _DEVA_SPAN.sub("", _sections(person, data, lang))
        assert npdf.fits_script(html, lang), (name, mobile)


@pytest.mark.parametrize("lang", LANGS)
def test_the_pdf_builds_from_the_saved_snapshot(lang: str) -> None:
    person = _person("Asha Sharma", 12, 1, 1995, "female")
    data = npdf.build_numerology_data(person, "9876543210", lang, 2027)
    pdf = npdf.render_numerology_pdf_from_data(person, lang, data)
    assert pdf.startswith(b"%PDF")
    with pymupdf.open("pdf", pdf) as doc:
        assert len(doc) >= 5
        text = "".join(page.get_text() for page in doc)
    assert "Asha Sharma" in text
    assert "9876543210" in text or "৯৮৭৬৫৪৩২১০" in text


@pytest.mark.parametrize("lang", LANGS)
def test_numerology_pdf_supports_full_dynamic_options_and_masks_bank(lang: str) -> None:
    person = _person("Samiran Samanta", 25, 10, 1995, "male")
    opts = {
        "calling_names": ["Sam", "Sami"],
        "compare_mobiles": ["9123456780", "9988776655"],
        "profession": "technology",
        "business_name": "DivinLink Labs",
        "business_industry": "technology",
        "vehicle_number": "WB02AB1234",
        "bank_account_number": "501009988776655",
        "prediction_year": 2027,
    }
    data = npdf.build_numerology_data(person, "9876543210", lang, options=opts)
    assert len(data["calling_names"]) == 2
    assert len(data["mobile_comparison"]["items"]) == 3
    assert data["business_analysis"]["brand_name"] == "DivinLink Labs"
    assert data["vehicle_audit"]["input_string"] == "WB02AB1234"
    assert data["bank_audit"]["masked_account"] == "••••6655"
    assert "501009988776655" not in str(data["bank_audit"])

    html = _DEVA_SPAN.sub("", _sections(person, data, lang))
    assert npdf.fits_script(html, lang), f"script mismatch in {lang}"

    pdf = npdf.render_numerology_pdf_from_data(person, lang, data)
    assert pdf.startswith(b"%PDF")
    with pymupdf.open("pdf", pdf) as doc:
        assert len(doc) >= 7
        text = "".join(page.get_text() for page in doc)
    assert "DivinLink Labs" in text
    assert "WB02AB1234" in text
    assert "••••6655" in text
    assert "501009988776655" not in text


@pytest.mark.parametrize("lang", LANGS)
def test_mobile_correction_engine_and_pdf_section(lang: str) -> None:
    res = correct_mobile_number(
        "9848024800",
        mulank=5,
        bhagyank=6,
        birth_date="1995-10-25",
        profession="business",
        target_goal="wealth",
        language=lang,
    )
    assert res.original_number == "9848024800"
    assert res.needs_correction is True
    assert len(res.suggestions) >= 3
    for sug in res.suggestions:
        assert sug.suggested_number.startswith("984802") or sug.suggested_number.startswith("9848")
        assert len(sug.suggested_number) == 10
        assert sug.compatibility_score >= res.original_score
    assert res.non_change_remedies
    assert res.switching_protocol
    assert res.charging_direction

    opts = NumerologyOptionsIn(target_goal="wealth", profession="business")
    assert opts.to_template_options()["target_goal"] == "wealth"

    person = _person("Samiran Samanta", 25, 10, 1995, "male")
    data = npdf.build_numerology_data(
        person,
        "9848024800",
        lang,
        options={"target_goal": "wealth", "profession": "business"},
    )
    assert data["mobile_correction"] is not None
    assert len(data["mobile_correction"]["suggestions"]) >= 3
    html = _DEVA_SPAN.sub("", npdf._mobile_correction(data, lang))
    assert npdf.fits_script(html, lang)

    pdf = npdf.render_numerology_pdf_from_data(person, lang, data)
    assert pdf.startswith(b"%PDF")
    with pymupdf.open("pdf", pdf) as doc:
        text = "".join(page.get_text() for page in doc)
    assert "9848024800" in text or "৯৮৪৮০২৪৮০০" in text


def test_mobile_correction_api_endpoint() -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from app.api.v1.numerology import router as numerology_router

    app = FastAPI()
    app.include_router(numerology_router, prefix="/api/v1")
    tc = TestClient(app)

    resp = tc.post(
        "/api/v1/numerology/mobile-correction",
        json={
            "mobile_number": "9848024800",
            "mulank": 5,
            "bhagyank": 6,
            "birth_date": "1995-10-25",
            "profession": "business",
            "target_goal": "wealth",
            "language": "en",
        },
    )
    assert resp.status_code == 200
    body = resp.json()["data"]
    assert body["original_number"] == "9848024800"
    assert len(body["suggestions"]) >= 3
    assert body["charging_direction"]
