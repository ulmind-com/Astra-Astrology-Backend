"""The Badhak rule outside the Kundli page: other stones, the shop, and what the AI knows."""

import gzip
import json
import re

import pymupdf
import pytest

from app.schemas.astrology import NakshatraCalculateRequest, RashiCalculateRequest
from app.services.ai import feature_tools, knowledge_service, retrieval, router
from app.services.ai.knowledge_service import _CorpusDoc
from app.services.astrology import badhak_knowledge
from app.services.astrology.badhak import BADHAK_GEMS, SIGN_NAMES, badhak_lord, stone_caution
from app.services.astrology.calculator import calculate_nakshatra, calculate_rashi
from app.services.astrology.kundli_house_readings import PLANETS, _ord
from app.services.palm_cv.astrology_insights import synchronize_palm_with_kundli
from app.services.report_store.nakshatra_pdf import generate_nakshatra_pdf
from app.services.report_store.nakshatra_rashi_pdf import generate_rashi_pdf
from app.services.shop_remedy_recommender import build_varshphal_store_recommendations
from tests.test_ai_v5_upgrade import BUNDLE_PATH

BASE = {"name": "T", "gender": "male", "year": 1990, "period": "24H", "place": "Kolkata", "latitude": 22.57, "longitude": 88.36, "timezone": 5.5, "timezone_name": "Asia/Kolkata"}
FOREIGN = {"bn": r"[ऀ-ॣ]", "hi": r"[ঀ-৿]"}


@pytest.mark.parametrize(("request_type", "calculate"), [(RashiCalculateRequest, calculate_rashi), (NakshatraCalculateRequest, calculate_nakshatra)])
def test_lucky_stone_is_checked_against_the_lagna(request_type, calculate):
    warned = clean = 0
    for day in range(1, 28, 2):
        birth = {**BASE, "day": day, "month": day % 12 + 1, "hour": (day * 5) % 24, "minute": 10}
        r = calculate(request_type(**birth, language="en"))
        forbidden = BADHAK_GEMS[badhak_lord(r.ascendant_rashi_index)]
        if forbidden[0].lower() in r.traits.lucky_gemstone.lower():
            warned += 1
            for i, lang in enumerate(("en", "bn", "hi")):
                assert forbidden[i] in r.gemstone_caution[lang]
        else:
            clean += 1
            assert r.gemstone_caution is None
        assert calculate(request_type(**birth, unknown_time=True)).gemstone_caution is None
    assert clean and warned


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_rashi_and_nakshatra_pdfs_print_the_warning(lang):
    birth = {**BASE, "day": 16, "month": 6, "year": 1984, "hour": 2, "minute": 20, "place": "London", "latitude": 51.5074, "longitude": -0.1278, "timezone": 1, "timezone_name": "Europe/London"}

    def printed(make, data):
        with pymupdf.open(stream=make(data, subject_name="T", lang=lang), filetype="pdf") as doc:
            return "".join("".join(p.get_text().split()) for p in doc)

    for request_type, calculate, make in (
        (RashiCalculateRequest, calculate_rashi, generate_rashi_pdf),
        (NakshatraCalculateRequest, calculate_nakshatra, generate_nakshatra_pdf),
    ):
        data = calculate(request_type(**birth, language=lang)).model_dump(mode="json")
        said = data["gemstone_caution"][lang]
        with_it, without = printed(make, data), printed(make, data | {"gemstone_caution": None})
        # Joined Bengali letters do not read back as typed, so there only the length is compared.
        assert len(with_it) - len(without) >= len("".join(said.split())) * 0.7
        if lang == "en":
            assert "".join(said.split()) in with_it


def test_every_lagna_flags_only_its_own_stone():
    for asc in range(12):
        flagged = [p for p, stone in BADHAK_GEMS.items() if stone_caution(asc, f"{stone[0]} or Topaz")]
        assert flagged == [badhak_lord(asc)]


def test_shop_never_offers_the_badhak_stone():
    planets = [{"planet_id": "Mars", "nature": "ashubh"}, {"planet_id": "Saturn", "nature": "mixed"}]
    offered = {r["id"] for r in build_varshphal_store_recommendations(planets, lang="en")}
    assert "rem-mars" in offered
    kept = {r["id"] for r in build_varshphal_store_recommendations(planets, lang="en", avoid_stone_of="Mars")}
    assert "rem-mars" not in kept and "rem-saturn" in kept
    # A rudraksha is not a gemstone, so Saturn's stays even where Saturn is the Badhak planet.
    assert "rem-saturn" in {r["id"] for r in build_varshphal_store_recommendations(planets, lang="en", avoid_stone_of="Saturn")}


def test_palm_page_marks_the_badhak_stone_only_when_the_lagna_is_known():
    def stones(lagna):
        return {p["english_name"]: p["gemstone_upaya"] for p in synchronize_palm_with_kundli(None, {}, {}, {}, lagna_index=lagna)["planets"]}

    assert not any("Do not wear" in s for s in stones(None).values())
    for asc in range(12):
        assert [p for p, s in stones(asc).items() if "Do not wear" in s] == [badhak_lord(asc)]


def test_ai_tools_carry_the_badhak_planet():
    birth = {k: v for k, v in BASE.items()} | {"day": 8, "month": 6, "hour": 20, "minute": 20}
    for lang in ("en", "bn", "hi"):
        dasha = feature_tools._dasha(birth, lang)["badhak_planet"]
        assert all(dasha.values())
        kp = feature_tools._kp(birth, None, None, lang)["badhaka_maraka"]
        assert kp["badhaka_house"] in (7, 9, 11) and kp["badhaka_lord"]
        assert "gem_warning" in feature_tools._nakshatra(birth, lang)
        if lang in FOREIGN:
            assert not re.search(FOREIGN[lang], json.dumps(dasha, ensure_ascii=False))


@pytest.fixture(scope="module")
def corpus():
    with gzip.open(BUNDLE_PATH, "rt", encoding="utf-8") as fh:
        docs = json.load(fh)["docs"]
    return knowledge_service._build_corpus_snapshot([_CorpusDoc(id=f"b{i}", **{k: d[k] for k in ("title", "category", "content", "tags", "source_file")}) for i, d in enumerate(docs)])


def _found(corpus, question):
    terms = retrieval.expand(retrieval.tokenize(question), bidirectional=True)
    hits = retrieval.hybrid_rank(question, knowledge_service._snapshot_candidates(corpus, terms, None), top_k=5, max_per_source=2)
    return [h.doc.title for h in hits]


def test_every_fact_of_the_document_is_in_the_bundle(corpus):
    passages = badhak_knowledge.passages()
    assert len(passages) == 4 + 12 + 12 + 12 + len(PLANETS)
    stored = {d.title for d in corpus.docs}
    for title, text, _ in passages:
        assert title in stored
        assert all(re.search(script, text) for script in (r"[A-Za-z]{4}", r"[ঀ-৿]{3}", r"[ऀ-ॣ]{3}"))
        english, bengali, hindi = text.split("\n")
        assert not re.search(FOREIGN["bn"], bengali) and not re.search(FOREIGN["hi"], hindi)


def test_ai_finds_the_right_lagna_and_house_in_three_languages(corpus):
    for name in SIGN_NAMES:
        for q in (f"badhak planet for {name[0]} lagna", f"{name[1]} লগ্নের বাধক গ্রহ কে?", f"{name[2]} लग्न का बाधक ग्रह कौन है"):
            assert any(f"for {name[0]} Lagna" in t for t in _found(corpus, q)), q
    for house in range(1, 13):
        o = _ord(house)
        for q in (f"badhak planet in {o[0]} house", f"বাধক গ্রহ {o[1]} ঘরে থাকলে", f"बाधक ग्रह {o[2]} भाव में"):
            assert any(f"in the {o[0]} house" in t for t in _found(corpus, q)), q


@pytest.mark.parametrize("question", [
    "amar badhak groho kon ta", "বাধক গ্রহ কী?", "बाधक ग्रह क्या है", "মুক্তা পরা কি আমার জন্য ঠিক?",
    "क्या मैं मूंगा पहन सकता हूँ", "can I wear pearl", "neelam pehnna chahiye ya nahi", "আমি কি পান্না পরতে পারি",
])
def test_badhak_and_gemstone_questions_are_answered_from_the_chart(question):
    assert retrieval.is_answerable(question).answerable
    assert "calculate_kundli_tool" in router.select_tool_names(question)
