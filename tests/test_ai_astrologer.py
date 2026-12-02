import json
import pytest
from app.services.ai.knowledge_service import _chunk_text, _clean_text
from app.services.ai.groq_service import _execute_local_tool


def test_text_cleaning_and_chunking():
    raw_sample = "  বৃহৎ পরাশর হোরাশাস্ত্র মতে লগ্ন বিচার।\n\n\n  মঙ্গল যদি ৪র্থ বা ৭ম ভাবে থাকে তবে মাঙ্গলিক যোগ হয়।  "
    cleaned = _clean_text(raw_sample)
    assert "বৃহৎ পরাশর" in cleaned
    assert "\n\n\n" not in cleaned

    long_text = "\n\n".join([f"প্যারাগ্রাফ {i}: বৃহস্পতি গ্রহ জ্ঞান ও ধর্মের কারক। নবম ও পঞ্চম ভাবে শুভ দৃষ্টি।" for i in range(20)])
    chunks = _chunk_text(long_text, chunk_size=300, overlap=50)
    assert len(chunks) > 1
    assert "বৃহস্পতি" in chunks[0]


@pytest.mark.asyncio
async def test_local_tool_execution():
    # 1. Test kundli tool execution
    kundli_args = {
        "name": "Arjun",
        "day": 10,
        "month": 5,
        "year": 1992,
        "hour": 14,
        "minute": 20,
        "lat": 22.5726,
        "lon": 88.3639,
        "place": "Kolkata",
    }
    raw_res, citations = await _execute_local_tool("calculate_kundli_tool", kundli_args)
    data = json.loads(raw_res)
    assert "ascendant_sign" in data
    assert "moon_sign" in data
    assert "current_dasha" in data
    assert len(citations) > 0

    # 2. Test daily horoscope tool execution
    horo_args = {"rashi_index": 0}  # Aries
    horo_res, horo_citations = await _execute_local_tool("get_daily_horoscope_tool", horo_args)
    horo_data = json.loads(horo_res)
    assert "sign_name" in horo_data
    assert "beej_mantra" in horo_data


@pytest.mark.asyncio
async def test_groq_astrology_response():
    from app.services.ai.groq_service import generate_astrology_response

    messages = [
        {"role": "user", "content": "জ্যোতিষ শাস্ত্রে সূর্য গ্রহের মূল কারকতা কি কি?"}
    ]
    res = await generate_astrology_response(messages)
    assert "reply" in res
    assert len(res["reply"]) > 20
    assert "suggested_followups" in res


def test_knowledge_bundle_integrity_and_multilingual_retrieval():
    import gzip
    import json
    from pathlib import Path
    from types import SimpleNamespace
    from app.services.ai import retrieval

    bundle_path = Path(__file__).resolve().parents[1] / "app" / "data" / "ai_knowledge_bundle.json.gz"
    assert bundle_path.exists()
    with gzip.open(bundle_path, "rt", encoding="utf-8") as fh:
        payload = json.load(fh)
    docs = payload["docs"]
    assert payload["version"] >= 2
    assert len(docs) >= 3000

    cats = {d["category"] for d in docs}
    for required in ("kundli", "nakshatra", "rashi", "lal_kitab", "tarot", "palmistry", "face_reading", "numerology", "vastu", "matchmaking"):
        assert required in cats, f"Missing category {required}"

    for d in docs:
        c = d["content"]
        assert 70 <= len(c) <= 950, f"Bad chunk len {len(c)} in {d['title']}"
        assert "\x00" not in c
        assert "#N/A" not in c
        assert "Zcsla" not in c and "Mstrhbhfy" not in c

    fake_docs = [SimpleNamespace(title=d["title"], content=d["content"], category=d["category"]) for d in docs]
    assert retrieval.rank("ট্যারো কার্ড The Fool সূচনা রাহু", fake_docs, top_k=3)
    assert retrieval.rank("Sun in 1st House Lal Kitab remedy", fake_docs, top_k=3)
    assert retrieval.rank("Suwon crease Heart line Money Security", fake_docs, top_k=3)
    assert retrieval.rank("লুনুলা নখের চাঁদ ও স্বাস্থ্য", fake_docs, top_k=3)
    assert retrieval.rank("43 days red ink Royal name Chaldean", fake_docs, top_k=3)


def test_new_disciplines_pass_gate_and_route_cleanly():
    from app.services.ai import retrieval, router

    assert retrieval.is_answerable("ট্যারো কার্ডে দ্য ফুলের অর্থ কী?").answerable
    assert retrieval.is_answerable("लाल किताब में सूर्य प्रथम भाव के उपाय बताओ").answerable
    assert retrieval.is_answerable("লুনুলা নখের গোড়া থেকে মুছে গেলে কী বোঝায়?").answerable
    assert not router.needs_chart("ট্যারো কার্ডে দ্য ফুলের অর্থ কী?")
    assert not router.needs_chart("লুনুলা নখের গোড়া থেকে মুছে গেলে কী বোঝায়?")
    assert "calculate_numerology_tool" in router.select_tool_names("রাজকীয় নাম সংশোধন কীভাবে করব?")


@pytest.mark.asyncio
async def test_kundli_timezone_dignity_and_numerology_mobile_localization():
    from app.services.ai.groq_service import _execute_local_tool

    # Sydney Australia in Jan (AEDT UTC+11) must NOT fall back to IST +5.5
    raw, citations = await _execute_local_tool(
        "calculate_kundli_tool",
        {"name": "Alex", "day": 15, "month": 1, "year": 1995, "hour": 10, "minute": 30, "place": "Sydney, Australia"},
        language="en",
    )
    data = json.loads(raw)
    assert data["timezone_offset"] == 11.0
    assert "d9_asc_sign" in data
    assert "lagna_nakshatra" in data
    assert all("deg" in p for p in data["planets"])
    assert citations and "Vedic Birth Chart" in citations[0]["source"]

    # Mobile numerology tool must not raise KeyError and must stay clean
    num_raw, _ = await _execute_local_tool(
        "calculate_numerology_tool",
        {"name": "Samiran", "day": 12, "month": 4, "year": 1994, "mobile_number": "9830012345"},
        language="en",
    )
    num_data = json.loads(num_raw)
    assert num_data["mobile_analysis"]["total_sum"] > 0
    assert "vedic_grid_summary" not in num_data

    # Daily horoscope language="en" respects English
    horo_raw, _ = await _execute_local_tool(
        "get_daily_horoscope_tool",
        {"rashi_index": 0},
        language="en",
    )
    horo_data = json.loads(horo_raw)
    assert horo_data["sign_name"] == "Aries"


