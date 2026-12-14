"""Comprehensive tests for BNN 8-Domain Natal Engine, Gochar rules.docx triggers, and AI KB retrieval."""

from __future__ import annotations

import gzip
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.schemas.astrology import KundliCalculateRequest
from app.services.ai import retrieval
from app.services.astrology.bnn_natal_engine import evaluate_bnn_natal_analysis
from app.services.astrology.gochar import bnn_5year_event_timeline
from app.services.astrology.kundli_service import calculate_kundli

BN_RE = re.compile(r"[\u0980-\u09FF]")
HI_RE = re.compile(r"[\u0900-\u0963\u0966-\u097F]")
INDIC_RE = re.compile(r"[\u0900-\u0963\u0966-\u09FF]")


def _chart(
    *,
    asc: int = 1,
    retro: set[str] | None = None,
    houses: dict[str, int] | None = None,
    lons: dict[str, float] | None = None,
    **signs: int,
) -> tuple[list[SimpleNamespace], dict[str, dict[str, float]]]:
    retro = retro or set()
    houses = houses or {}
    planets = []
    raw: dict[str, dict[str, float]] = {}
    for name, s_num in signs.items():
        h_num = houses.get(name, ((s_num - asc) % 12) + 1)
        lon = (lons or {}).get(name, (s_num - 1) * 30.0 + 15.0)
        planets.append(
            SimpleNamespace(
                name=name,
                sign_num=s_num,
                house_num=h_num,
                is_retrograde=(name in retro),
            )
        )
        raw[name] = {"lon": lon, "is_retrograde": name in retro}
    return planets, raw


def test_bnn_natal_all_8_domains_and_specific_combinations():
    planets, raw = _chart(
        asc=1,
        retro={"Venus", "Mercury"},
        Sun=5,          # H5
        Moon=2,         # H2 (Exalted Moon + H2 from Asc)
        Mars=6,         # H6 (Medical critical H6)
        Mercury=10,     # H10 (trine to Venus=2, Mars=6; between Sat=10? let's put Sat=10)
        Jupiter=2,      # H2
        Venus=2,        # H2 (male marriage karaka + retro ex return + Ven+Mer+Jup)
        Saturn=10,      # H10 (outside Ketu=8 -> Rahu=2 arc? Let's place Rahu=2, Ketu=8)
        Rahu=2,         # H2 (foreign + Saturn in 10 sits on Ketu(8)->Rahu(2)? Wait: 240->60 crosses 300(Sat)!)
        Ketu=8,         # H8
        lons={"Saturn": 215.0, "Rahu": 45.0, "Ketu": 225.0, "Jupiter": 40.0, "Mercury": 285.0},
    )
    res = evaluate_bnn_natal_analysis(
        d1_planets=planets,
        d1_asc_sign=1,
        raw_planets=raw,
        gender="male",
        language="en",
    )
    keys = [d["key"] for d in res["domains"]]
    assert keys == [
        "retrograde_karma",
        "marriage_relationship",
        "love_loyalty",
        "disputes_legal",
        "foreign_travel",
        "childbirth_progeny",
        "property_vehicle",
        "medical_astrology",
    ]
    retro_text = " ".join(f"{i['badge']} {i['headline']} {i['detail']}" for i in res["domains"][0]["insights"])
    assert "Venus" in retro_text and "Mercury" in retro_text

    # Childbirth: Jupiter(2) -> Sun(5) is distance 4, Venus(2) is 1st -> Daughter promise!
    child_text = " ".join(i["headline"] + i["detail"] for i in res["domains"][5]["insights"])
    assert "Daughter" in child_text

    # Property: Mars(6) + Mercury(10) + Venus(2) in 1-5-9 earth trine -> regular lifetime rental income
    prop_text = " ".join(i["headline"] + i["detail"] for i in res["domains"][6]["insights"])
    assert "rental income" in prop_text.lower()


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_bnn_natal_trilingual_no_script_leaks(lang):
    planets, raw = _chart(
        asc=6,
        retro={"Mars", "Saturn", "Jupiter"},
        Sun=8, Moon=9, Mars=4, Mercury=8, Jupiter=10, Venus=7, Saturn=8, Rahu=8, Ketu=2,
        lons={"Saturn": 230.0, "Rahu": 235.0, "Ketu": 55.0, "Jupiter": 280.0, "Mercury": 220.0},
    )
    res = evaluate_bnn_natal_analysis(
        d1_planets=planets,
        d1_asc_sign=6,
        raw_planets=raw,
        gender="female",
        language=lang,
    )
    assert res["marriage_karaka"] == "Mars"
    for dom in res["domains"]:
        blob = f"{dom['title']} {dom['subtitle']} " + " ".join(
            f"{i['badge']} {i['headline']} {i['detail']}" for i in dom["insights"]
        )
        if lang == "en":
            assert not INDIC_RE.search(blob), blob
        elif lang == "bn":
            assert not HI_RE.search(blob), blob
        elif lang == "hi":
            assert not BN_RE.search(blob), blob


def test_rules_docx_5year_gochar_triggers_and_kundli_e2e():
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
            timezone=5.5,
            language="en",
        )
    )
    assert res.bnn_natal_analysis is not None
    assert len(res.bnn_natal_analysis["domains"]) == 8

    # 5-year timeline picks up Saturn in Pisces (2025-2027) -> health sole care
    tl = bnn_5year_event_timeline(
        datetime(2026, 12, 14, 12, 0, tzinfo=UTC),
        natal_asc_sign=6,
        d1_planets=res.d1_planets,
        gender="male",
        language="en",
        years=5,
    )
    all_desc = " ".join(w["description"] for w in tl["event_windows"])
    assert "foot sole" in all_desc.lower() or "home" in all_desc.lower() or "promotion" in all_desc.lower()


def test_ai_bundle_v4_full_coverage_and_retrieval():
    bundle_path = (
        Path(__file__).resolve().parents[1] / "app" / "data" / "ai_knowledge_bundle.json.gz"
    )
    with gzip.open(bundle_path, "rt", encoding="utf-8") as fh:
        payload = json.load(fh)
    assert payload["version"] >= 4
    assert payload["total_docs"] >= 4500

    bnn_docs = [d for d in payload["docs"] if d["category"] == "bnn_nadi"]
    assert len(bnn_docs) >= 40
    # Ensure zero CMap garble or personal WhatsApp numbers leaked
    for d in bnn_docs:
        assert "87278" not in d["content"]
        assert not any(ch in d["content"] for ch in ("ɟ", "ɜ", "ɠ", "ɣ"))

    # Verify newly ingested authoritative canons are present
    sources = {d["source_file"] for d in payload["docs"]}
    for expected_src in (
        "FACE-READING-CANON.md",
        "LAL-KITAB-REMEDIES-CANON.md",
        "REUSABLE-FROM-NEWMERICCOMPASS.md",
        "Resource Documents/BNN-NAADI-CANON.md",
        "app/services/astrology/lal_kitab_rules.py",
        "app/services/astrology/numerology_engine.py",
        "app/services/astrology/vastu_engine.py",
        "app/services/astrology/siddh_sutras_data.py",
        "app/services/astrology/nakshatra_rules.py",
        "app/services/astrology/jaimini.py",
        "vastu-a0df3a72402320df.txt",
    ):
        assert expected_src in sources, expected_src

    # Wrap dicts in lightweight SimpleNamespace to test real BM25 ranking
    wrapped = [SimpleNamespace(**d) for d in payload["docs"]]

    q_marriage = "How does BNN judge out of court settlement, alimony and child custody?"
    assert retrieval.is_answerable(q_marriage).answerable
    hits_m = retrieval.rank(q_marriage, wrapped, top_k=5)
    assert any(h.doc.category == "bnn_nadi" for h in hits_m)

    q_foreign = "BNN foreign travel PR visa country direction study abroad"
    hits_f = retrieval.rank(q_foreign, wrapped, top_k=5)
    assert any("PR" in h.doc.content or "Foreign" in h.doc.content for h in hits_f)

    q_medical = "BNN medical astrology Saturn 6 8 house prolongs illness"
    hits_med = retrieval.rank(q_medical, wrapped, top_k=5)
    assert any("Saturn" in h.doc.content and "prolongs" in h.doc.content for h in hits_med)

    # New canons retrieval accuracy
    hits_face = retrieval.rank("mole glabella right cheek male female ABCDE", wrapped, top_k=5)
    assert any(h.doc.category == "face_reading" for h in hits_face)

    hits_lk = retrieval.rank("Pitri Rin Father debt remedy and Masnui artificial planet", wrapped, top_k=5)
    assert any(h.doc.category == "lal_kitab" for h in hits_lk)

    hits_vastu = retrieval.rank("MahaVastu entrance pada N3 N4 WNW depression", wrapped, top_k=5)
    assert any(h.doc.category == "vastu" for h in hits_vastu)

    hits_num = retrieval.rank("Chaldean Compound Number 23 Royal Star Lion", wrapped, top_k=5)
    assert any(h.doc.category == "numerology" for h in hits_num)

    hits_jai = retrieval.rank("Jaimini Atmakaraka Karakamsha Yogini Dasha", wrapped, top_k=5)
    assert any("Atmakaraka" in h.doc.content for h in hits_jai)

    # Bengali & Hindi subject-gate coverage across newly indexed topics
    for q in (
        "ভৃগু নন্দী নাড়ী মতে প্রাক্তন ফিরে আসা ও ভরণপোষণ সূত্র কী?",
        "भृगु नंदी नाड़ी के अनुसार विदेश में PR व मकान का योग कब बनेगा?",
        "মুখের ডান গালে তিল ও পিতৃঋণ কাটানোর উপায় কী?",
        "मसनूई ग्रह और गंडांत नक्षत्र शांति कैसे देखें?",
    ):
        assert retrieval.is_answerable(q).answerable, q
