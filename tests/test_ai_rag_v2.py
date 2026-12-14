"""Tests for Production Hybrid RAG v2 upgrades (pre-RAG, Int8 vectors, RRF, caching, tags)."""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services.ai import groq_service, knowledge_service, retrieval


def _load_bundle_corpus_docs() -> list[knowledge_service._CorpusDoc]:
    bundle = Path(__file__).resolve().parents[1] / "app" / "data" / "ai_knowledge_bundle.json.gz"
    with gzip.open(bundle, "rt", encoding="utf-8") as fh:
        raw = json.load(fh)
    items = raw["docs"] if isinstance(raw, dict) else raw
    return [
        knowledge_service._CorpusDoc(
            id=str(i),
            title=str(d.get("title", "") or ""),
            category=str(d.get("category", "") or ""),
            content=str(d.get("content", "") or ""),
            tags=tuple(str(t) for t in (d.get("tags") or ()) if t),
            source_file=str(d.get("source_file", "") or ""),
            content_hash=retrieval.doc_content_hash(str(d.get("content", "") or "")),
        )
        for i, d in enumerate(items)
        if d.get("content")
    ]


def test_semantic_vector_bundle_and_hybrid_rank_cross_lingual():
    """Quantized Int8 SVD index loads cleanly and retrieves BNN canon from Bengali loanwords."""
    retrieval.reset_semantic_index()
    idx = retrieval._load_semantic_index()
    assert idx is not None
    assert idx["docs_int8"].shape[0] > 4000
    assert idx["term_proj"].shape[1] == idx["docs_int8"].shape[1]

    expanded = retrieval.expand(["কোর্ট", "মিউচুয়াল", "সেটেলমেন্ট", "marriage"], bidirectional=True)
    assert "court" in expanded
    assert "settlement" in expanded
    assert "বিয়ে" in expanded

    # Default expand remains backwards-compatible (non-bidirectional)
    assert retrieval.expand(["manglik", "dosha"]) == ["manglik", "dosha"]

    docs = _load_bundle_corpus_docs()
    snap = knowledge_service._build_corpus_snapshot(docs)
    terms = retrieval.expand(
        retrieval.tokenize("কোর্ট কেস ছাড়াই মিউচুয়াল সেটেলমেন্ট হবে কি?"),
        bidirectional=True,
    )
    cands = knowledge_service._snapshot_candidates(snap, terms, None)
    ranked = retrieval.hybrid_rank(
        "কোর্ট কেস ছাড়াই মিউচুয়াল সেটেলমেন্ট হবে কি?",
        cands,
        top_k=5,
        max_per_source=2,
    )
    assert ranked
    assert "BNN-NAADI-CANON" in (ranked[0].doc.source_file or "")

    # Diversity: max 2 per source bucket in top 5
    from collections import Counter

    buckets = Counter(retrieval._source_bucket(s.doc) for s in ranked)
    assert all(count <= 2 for count in buckets.values())


def test_condense_followup_query_carries_subject_only_when_anaphoric():
    """Follow-ups inherit prior user subjects; fresh topics stay independent."""
    msgs_followup = [
        {"role": "user", "content": "শনি বক্রী হলে বিবাহে কী সমস্যা হয়?"},
        {"role": "assistant", "content": "শনি বক্রী হলে বিবাহে বিলম্ব ও পরীক্ষা আসে।"},
        {"role": "user", "content": "এর প্রতিকার কী?"},
    ]
    condensed = retrieval.condense_followup_query(msgs_followup, "এর প্রতিকার কী?")
    assert condensed == condensed and (
        "শনি" in condensed or "বক্রী" in condensed or "বিবাহে" in condensed
    )

    msgs_fresh = [
        {"role": "user", "content": "আমার লগ্ন মেষ।"},
        {"role": "assistant", "content": "ধন্যবাদ।"},
        {"role": "user", "content": "হস্তরেখায় বিবাহ রেখা ও হৃদয়রেখা কী বলে?"},
    ]
    q_fresh = "হস্তরেখায় বিবাহ রেখা ও হৃদয়রেখা কী বলে?"
    fresh = retrieval.condense_followup_query(msgs_fresh, q_fresh)
    assert fresh == q_fresh


def test_extract_chart_rag_tags_and_boosting():
    """Chart metadata extractor captures Lagna, Nakshatra, Retrograde, Dasha & Dosha cleanly."""
    sample_chart = (
        "Ascendant (Lagna): Sagittarius\n"
        "Moon Rashi: Scorpio | Janma Nakshatra: Anuradha Pada 2\n"
        "Planets: Saturn [R] in 4th, Jupiter in 10th\n"
        "Active Vimshottari Mahadasha: Rahu -> Antardasha: Saturn\n"
        "Doshas: Mild Manglik, Shani Dhaiya active\n"
    )
    tags = knowledge_service.extract_chart_rag_tags(
        chart_text=sample_chart,
        lal_kitab_text="Rin / Karmic Debt: Pitri Rin detected",
    )
    tag_set = set(tags)
    assert "sagittarius" in tag_set
    assert "scorpio" in tag_set
    assert "anuradha" in tag_set
    assert "retrograde" in tag_set
    assert "rahu" in tag_set
    assert "manglik" in tag_set
    assert "dhaiya" in tag_set
    assert "rin" in tag_set

    # Verify boosting elevates retrograde-tagged document among tied candidates
    d_plain = SimpleNamespace(
        id="p1",
        title="Saturn in 7th House General Rule",
        category="kundli",
        content="Saturn in 7th house delays marriage and teaches patience in partnership.",
        tags=[],
        source_file="s1.md",
    )
    d_retro = SimpleNamespace(
        id="p2",
        title="Saturn Retrograde in 7th House Rule",
        category="bnn_nadi",
        content="Saturn in 7th house delays marriage and teaches patience in partnership.",
        tags=["retrograde"],
        source_file="s2.md",
    )
    ranked = retrieval.hybrid_rank(
        "Saturn 7th house marriage delay",
        [d_plain, d_retro],
        top_k=2,
        chart_tags=("retrograde",),
    )
    assert len(ranked) == 2
    assert ranked[0].doc.id == "p2"


@pytest.mark.asyncio
async def test_search_knowledge_uses_snapshot_without_db_queries(monkeypatch):
    """search_knowledge should serve from in-process snapshot without invoking _text_candidates."""
    from app.db import mongodb

    monkeypatch.setattr(mongodb, "is_ready", lambda: True)
    docs = _load_bundle_corpus_docs()[:60]
    snap = knowledge_service._build_corpus_snapshot(docs)

    async def fake_snapshot():
        return snap

    async def forbid_db(*_args, **_kwargs):
        raise AssertionError("MongoDB _text_candidates should not be hit when snapshot is warm")

    async def bypass_cache(_key, fetcher, **_kwargs):
        return await fetcher()

    monkeypatch.setattr(knowledge_service, "_get_corpus_snapshot", fake_snapshot)
    monkeypatch.setattr(knowledge_service, "_text_candidates", forbid_db)
    monkeypatch.setattr(knowledge_service, "cached_fetch", bypass_cache)

    sample_word = retrieval.tokenize(docs[0].content)[0]
    res = await knowledge_service.search_knowledge(sample_word, top_k=3)
    assert res
    assert {"id", "title", "category", "content", "source_file", "score"}.issubset(res[0].keys())

    # Cache invalidation clears snapshot without errors
    knowledge_service._CORPUS_SNAPSHOT = snap
    knowledge_service.invalidate_corpus_cache()
    assert knowledge_service._CORPUS_SNAPSHOT is None


@pytest.mark.asyncio
async def test_prepare_injects_pre_rag_cleanly_and_skips_greetings(monkeypatch):
    """_prepare injects compact [RETRIEVED CLASSICAL CANON] & skips greetings."""
    monkeypatch.setattr(groq_service.settings, "GROQ_API_KEY", "test-key")
    fake_docs = [
        {
            "id": "mongo-internal-123",
            "title": "BNN Saturn Retrograde Rule (শনি বক্রী)",
            "category": "bnn_nadi",
            "content": (
                "Saturn retrograde in karma bhava delays sudden job switches "
                "until effort matures."
            ),
            "source_file": "Resource Documents/BNN-NAADI-CANON.md",
            "score": 0.0312,
        }
    ]

    async def fake_search_knowledge(_q, category=None, top_k=5, chart_tags=()):
        return fake_docs

    monkeypatch.setattr(groq_service, "search_knowledge", fake_search_knowledge)
    monkeypatch.setattr(groq_service, "match_custom_rules", lambda _q: _async_empty())
    monkeypatch.setattr(groq_service, "corpus_vocabulary", lambda: _async_empty_set())

    prep_q = await groq_service._prepare(
        messages=[{"role": "user", "content": "Will Saturn retrograde delay my career promotion?"}],
        preferred_language="en",
    )
    sys_q = prep_q["api_messages"][0]["content"]
    assert "[RETRIEVED CLASSICAL CANON" in sys_q
    assert "mongo-internal-123" not in sys_q
    assert "BNN-NAADI-CANON.md" not in sys_q
    # Zero Bengali leakage in English prompt
    assert not groq_service._is_wrong_language(sys_q, "en")
    assert "search_vedic_rules_tool" in prep_q["tools_called"]

    # Hindi target strips any Bengali parentheticals cleanly
    prep_hi = await groq_service._prepare(
        messages=[{"role": "user", "content": "शनि वक्री करियर में क्या फल देता है?"}],
        preferred_language="hi",
    )
    sys_hi = prep_hi["api_messages"][0]["content"]
    assert "[RETRIEVED CLASSICAL CANON" in sys_hi
    assert all(not (0x0980 <= ord(c) <= 0x09FF) for c in sys_hi)

    # Casual greeting must NOT waste TPM on Pre-RAG injection
    prep_greet = await groq_service._prepare(
        messages=[{"role": "user", "content": "নমস্কার"}],
        preferred_language="bn",
    )
    assert "[RETRIEVED CLASSICAL CANON" not in prep_greet["api_messages"][0]["content"]


@pytest.mark.asyncio
async def test_local_fallback_preserves_english_canons_in_bn_and_hi(monkeypatch):
    """Local offline fallback keeps English KB canons in bn/hi without script leaks."""
    fake_docs = [
        {
            "id": "d1",
            "title": "BNN Venus Mars Transit (শুক্র মঙ্গল)",
            "category": "bnn_nadi",
            "content": (
                "When transit Jupiter aspects natal Venus in trine 1-5-9 houses, "
                "marriage proposals gain strong momentum and family approval follows."
            ),
            "source_file": "BNN-NAADI-CANON.md",
            "score": 0.03,
        }
    ]

    async def fake_search_knowledge(_q, category=None, top_k=5, chart_tags=()):
        return fake_docs

    monkeypatch.setattr(groq_service, "search_knowledge", fake_search_knowledge)

    fb_bn = await groq_service._local_astrological_fallback(
        latest_user_text="বিয়ে কবে হবে?",
        custom_rules=[],
        user_birth_details=None,
        preferred_language="bn",
    )
    assert "search_vedic_rules_tool" in fb_bn["tools_called"]
    assert "Jupiter aspects natal Venus" in fb_bn["reply"]
    # Note: U+0964 ('।') and U+0965 ('॥') are shared danda punctuation used in Bengali.
    assert all(
        not (0x0900 <= ord(c) <= 0x0963 or 0x0966 <= ord(c) <= 0x097F)
        for c in fb_bn["reply"]
    )

    fb_hi = await groq_service._local_astrological_fallback(
        latest_user_text="शादी कब होगी?",
        custom_rules=[],
        user_birth_details=None,
        preferred_language="hi",
    )
    assert "search_vedic_rules_tool" in fb_hi["tools_called"]
    assert "Jupiter aspects natal Venus" in fb_hi["reply"]
    assert all(not (0x0980 <= ord(c) <= 0x09FF) for c in fb_hi["reply"])


async def _async_empty():
    return []


async def _async_empty_set():
    return set()
