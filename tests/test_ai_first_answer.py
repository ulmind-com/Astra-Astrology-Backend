"""The first answer must be the right one.

A busy minute used to be answered with the reader's lagna, dasha and gemstones,
whatever they had asked, and name questions with rules the model made up.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import httpx
import pytest

from app.services.ai import groq_service as g
from app.services.ai import personal, retrieval
from app.services.ai.knowledge_service import keyword_in

BIRTH = {
    "name": "Swati Roy", "gender": "female", "day": 12, "month": 11, "year": 1995,
    "hour": 10, "minute": 30, "place": "Kolkata", "lat": 22.57, "lon": 88.36,
}  # fmt: skip
A, B, C = g.MODEL_CHAIN


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    g._exhausted_until.clear()
    g._busy_until.clear()

    async def none(*_a, **_k):
        return []

    async def words():
        return set()

    monkeypatch.setattr(g, "match_custom_rules", none)
    monkeypatch.setattr(g, "search_knowledge", none)
    monkeypatch.setattr(g, "corpus_vocabulary", words)
    monkeypatch.setattr(g.settings, "GROQ_API_KEY", "test-key")
    yield
    g._exhausted_until.clear()
    g._busy_until.clear()


# --------------------------------------------------------------- known answers
@pytest.mark.parametrize(
    ("question", "kind"),
    [
        ("Amar name Ki?", "own_name"),
        ("Ami ask korlam amar name ki?", "own_name"),
        ("আমার নাম কী?", "own_name"),
        ("मेरा नाम क्या है?", "own_name"),
        ("Amar name e ki correction kora jay?", "name_fix"),
        ("আমার নামের বানান কি শুভ?", "name_fix"),
        ("amake 10ta name suggest kor", "name_list"),
        ("আমাকে ১০টি নাম সাজেস্ট করুন", "name_list"),
    ],
)
def test_the_readers_own_name_questions_are_recognised(question, kind):
    assert personal.classify(question, BIRTH)[0] == kind


@pytest.mark.parametrize(
    "question",
    [
        "Is Rahul a good name for my son?",
        "amar cheler jonno 10ta name suggest kor",
        "Rahul name ta amar jonno thik?",
        "amar dokaner name ki debo",
        "amar bhagyank koto",
        "amar mobile number ki shubh?",
        "amar biye kobe hobe",
        "hi",
    ],
)
def test_other_questions_are_left_to_the_model(question):
    assert personal.classify(question, BIRTH) is None


def test_ten_spellings_come_from_the_numerology_page_engine():
    from app.services.astrology.name_correction import build_name_correction

    reply = personal.answer("amake 10ta name suggest kor", BIRTH, "bn")["reply"]
    engine = build_name_correction("Swati Roy", 1, 1, language="bn", birth_date="1995-11-12", limit=10)
    offered = [s for s in engine.suggestions if not s.is_current]
    assert offered
    for s in offered:
        assert f"**{s.suggested_spelling}** → {s.new_compound}" in reply
        assert s.number_check.status != "blocked"


def test_the_page_still_shows_five():
    from app.services.astrology.name_correction import build_name_correction

    assert len(build_name_correction("Samir Roy", 1, 1, birth_date="1995-11-12").suggestions) <= 5


@pytest.mark.asyncio
async def test_a_name_question_never_calls_the_model(monkeypatch):
    def boom(*_a, **_k):
        raise AssertionError("the model was called")

    monkeypatch.setattr(httpx.AsyncClient, "stream", boom)
    events = [
        e
        async for e in g.stream_astrology_response(
            [{"role": "user", "content": "Amar name Ki?"}], BIRTH, preferred_language="bn"
        )
    ]
    assert events[-1]["reply"] == "আপনার নাম Swati Roy।"
    assert events[-1]["answered"] is True


# --------------------------------------------------------------- limits
class FakeStream:
    def __init__(self, status, text="", retry_after=None):
        self.status_code = status
        self.text = text
        self.headers = {"retry-after": str(retry_after), "x-ratelimit-reset-tokens": "58s"} if retry_after else {}

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_a):
        return None

    async def aread(self):
        return self.text.encode()

    async def aiter_lines(self):
        if self.text:
            yield "data: " + json.dumps({"choices": [{"delta": {"content": self.text}}]})
        yield "data: [DONE]"


def _script(monkeypatch, replies):
    """`replies` maps a model to what it says each time it is asked."""
    asked: list[str] = []
    slept: list[float] = []

    def stream(self, _m, _u, headers=None, json=None):
        asked.append(json["model"])
        return replies[json["model"]].pop(0)

    async def sleep(seconds):
        slept.append(seconds)
        for m in g._busy_until:
            g._busy_until[m] -= seconds + 0.01

    monkeypatch.setattr(httpx.AsyncClient, "stream", stream)
    monkeypatch.setattr(g.asyncio, "sleep", sleep)
    return asked, slept


async def _ask(question="Will my career improve this year?"):
    out = [e async for e in g.stream_astrology_response([{"role": "user", "content": question}], None, "en")]
    return out[-1]


GOOD = "Yes, steady progress is likely in your work this year."


@pytest.mark.asyncio
async def test_a_busy_model_is_stepped_over_without_waiting(monkeypatch):
    asked, slept = _script(monkeypatch, {A: [FakeStream(429, "tokens per minute", 30)], B: [FakeStream(200, GOOD)]})
    done = await _ask()
    assert done["answered"] is True and done["reply"] == GOOD
    assert asked == [A, B] and slept == []


@pytest.mark.asyncio
async def test_all_busy_waits_for_the_soonest(monkeypatch):
    asked, slept = _script(
        monkeypatch,
        {
            A: [FakeStream(429, "tokens per minute", 30)],
            B: [FakeStream(429, "tokens per minute", 8), FakeStream(200, GOOD)],
            C: [FakeStream(429, "tokens per minute", 40)],
        },
    )
    done = await _ask()
    assert done["reply"] == GOOD
    assert asked == [A, B, C, B]
    assert len(slept) == 1 and 7 < slept[0] < 9, "retry-after, not the time to a completely full bucket"


@pytest.mark.asyncio
async def test_an_empty_reply_goes_to_another_model(monkeypatch):
    asked, _ = _script(monkeypatch, {A: [FakeStream(200, "")], B: [FakeStream(200, GOOD)]})
    assert (await _ask())["reply"] == GOOD
    assert asked == [A, B]


@pytest.mark.asyncio
async def test_too_large_a_request_asks_for_a_shorter_reply(monkeypatch):
    big = "Request too large on tokens per minute (TPM): Limit 8000, Requested 8232"
    asked, _ = _script(monkeypatch, {A: [FakeStream(413, big), FakeStream(200, GOOD)]})
    assert (await _ask())["reply"] == GOOD
    assert asked == [A, A]


@pytest.mark.asyncio
async def test_when_nothing_answers_the_reader_is_told_so(monkeypatch):
    _script(monkeypatch, {m: [FakeStream(429, "tokens per day (TPD)")] for m in g.MODEL_CHAIN})
    done = await _ask("Will my career improve this year?")
    assert done["answered"] is False
    assert done["reply"] == g._BUSY_NOTE["en"]
    assert done["suggested_followups"][0] == "Will my career improve this year?"


# --------------------------------------------------------------- relevance
@pytest.mark.asyncio
async def test_fallback_adds_only_what_was_asked():
    res = await g._local_astrological_fallback("আমার বর্তমান মহাদশা কেমন?", [], BIRTH, "bn")
    assert "মহাদশা" in res["reply"]
    assert "রত্ন" not in res["reply"] and "রুদ্রাক্ষ" not in res["reply"]


@pytest.mark.asyncio
async def test_fallback_skips_a_rule_from_an_earlier_topic():
    vastu = SimpleNamespace(
        rule_title="Vastu", category="vastu", trigger_keywords=["vastu"],
        response_en="Sixteen zones.", response_bn="ষোলটি দিক।", response_hi="",
    )  # fmt: skip
    res = await g._local_astrological_fallback("will I get the job", [vastu], None, "en")
    assert "zones" not in res["reply"]


def test_rule_triggers_are_whole_words():
    assert not keyword_in("pr", "what is the problem in my life")
    assert not keyword_in("ese", "explain these planets")
    assert not keyword_in("king", "making money")
    assert not keyword_in("শনি", "শনিবার কেমন যাবে")
    assert keyword_in("শনি", "শনির প্রভাব কী")
    assert keyword_in("pr", "will i get pr in canada")


def test_a_question_with_its_own_subject_carries_nothing_over():
    turns = [{"role": "user", "content": "রান্নাঘরের বাস্তু কেমন হবে?"}, {"role": "user", "content": "amar bhagyank koto"}]
    assert retrieval.condense_followup_query(turns, "amar bhagyank koto") == "amar bhagyank koto"


def test_english_names_are_translated_but_not_the_readers_own():
    text = "Swati, আপনার চন্দ্র Scorpio রাশিতে, নক্ষত্র Anuradha, দশা কেতু (Ketu)"
    assert (
        personal.localize_terms(text, "bn", "Swati Roy")
        == "Swati, আপনার চন্দ্র বৃশ্চিক রাশিতে, নক্ষত্র অনুরাধা, দশা কেতু"
    )


@pytest.mark.asyncio
async def test_missing_birth_fields_are_the_readers_own():
    raw, _ = await g._execute_local_tool("calculate_numerology_tool", {}, "en", user_birth_details=BIRTH)
    assert json.loads(raw)["mulank"] == 3
    raw, _ = await g._execute_local_tool("calculate_numerology_tool", {}, "en")
    assert json.loads(raw)["error"] == "birth_date_needed"


# --------------------------------------------------------------- the chart facts
@pytest.fixture(scope="module")
def chart():
    from app.schemas.astrology import KundliCalculateRequest
    from app.services.astrology.kundli_service import calculate_kundli

    def make(lang):
        return calculate_kundli(
            KundliCalculateRequest(
                name="Test", gender="male", day=12, month=11, year=1995, hour=10, minute=30, period="24H",
                latitude=22.57, longitude=88.36, timezone=5.5, place="Kolkata", language=lang,
            )
        )  # fmt: skip

    return {lang: make(lang) for lang in ("en", "bn", "hi")}


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_the_model_gets_the_engines_own_verdict(chart, lang):
    from app.services.ai import chart_focus

    facts = chart_focus.build(chart[lang], "amar career kemon hobe?", lang)
    report = next(t for t in chart[lang].topic_reports if t.topic_key == "career_authority")
    assert facts["verdict_career"]["strength"].startswith(f"{report.strength_score}/100")
    assert facts["verdict_career"]["windows"]
    assert "remedies" not in facts and "doshas" not in facts, "nothing that was not asked"
    for p in chart[lang].d1_planets:
        if p.name != "Asc":
            assert any(v.startswith(f"house {p.house_num},") for v in facts["planets"].values())


def test_manglik_comes_with_its_real_reasons(chart):
    from app.services.ai import chart_focus

    facts = chart_focus.build(chart["en"], "is there manglik dosha", "en")
    row = facts["doshas"]["Manglik Dosha"]
    engine = next(d for d in chart["en"].doshas_analysis if d.dosha_name == "Manglik Dosha")
    assert row["present"] is engine.is_present
    assert "house 12" in row["these_raise_it"]


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
@pytest.mark.parametrize("q", ["career", "marriage", "manglik dosha", "which gem", "raj yoga", "how is my chart"])
def test_the_chart_facts_stay_small(chart, lang, q):
    from app.services.ai import chart_focus

    facts = chart_focus.build(chart[lang], q, lang)
    assert len(json.dumps(facts, ensure_ascii=False)) < 4200


def test_each_yoga_is_listed_once(chart):
    from app.services.ai import chart_focus

    names = list(chart_focus.build(chart["bn"], "রাজযোগ আছে কি", "bn")["yogas_present"])
    assert names and all(not n.isascii() for n in names)


def test_a_childs_name_needs_the_childs_birth():
    ask = personal.child_name_question("amar cheler jonno name suggest kor", [], "bn")
    assert ask and "জন্ম তারিখ" in ask["reply"]
    assert personal.child_name_question("amar cheler jonno name suggest kor, 12-03-2026", [], "bn") is None
    assert personal.child_name_question("amar cheler jonno name suggest kor", ["born 12/03/2026"], "bn") is None
    assert personal.child_name_question("Is Rahul a good name for my son?", [], "en") is None


def test_a_question_about_the_spelling_just_offered_has_its_numbers():
    facts = personal.facts_for_model("Prothom banan ta keno bhalo?", BIRTH, "bn", "Amar name e ki correction kora jay?")
    assert facts["suitable_spellings"][0]["why"]
    assert personal.facts_for_model("Prothom banan ta keno bhalo?", BIRTH, "bn", "amar biye kobe") is None


def test_follow_up_lines_are_split():
    assert personal.follow_ups("[FOLLOW_UP: one? | two?]") == ["one?", "two?"]


def test_questions_under_an_empty_tag_become_buttons():
    text, chips = personal.split_follow_ups("Yes.\n\n[FOLLOW_UP: ...]\n- Which gem?\n- When?")
    assert text == "Yes." and chips == ["Which gem?", "When?"]
    text, chips = personal.split_follow_ups("Two things:\n- Are you ready?\n[FOLLOW_UP: Which gem?]")
    assert "Are you ready?" in text and chips == ["Which gem?"]


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_manglik_causes_and_cancellations_are_apart(chart, lang):
    from app.services.ai import chart_focus

    row = next(iter(chart_focus.build(chart[lang], "manglik dosha", lang)["doshas"].values()))
    assert row["these_raise_it"] and row["these_cancel_it"]
    assert row["these_cancel_it"] not in row["these_raise_it"]


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_why_a_spelling_is_good_uses_its_own_reasons(lang):
    from app.services.astrology.name_correction import build_name_correction

    res = personal.explain_spelling("Prothom banan ta keno bhalo?", BIRTH, lang, "Amar name e ki correction kora jay?")
    first = next(
        s
        for s in build_name_correction("Swati Roy", 1, 1, language=lang, birth_date="1995-11-12", limit=5).suggestions
        if not s.is_current
    )
    assert first.suggested_spelling in res["reply"]
    assert all(r in res["reply"] for r in first.number_check.reasons)
    assert personal.explain_spelling("Prothom banan ta keno bhalo?", BIRTH, lang, "amar biye kobe") is None


def test_common_bengali_misspellings():
    assert personal.localize_terms("রাহু অন্টারদশা ও শনি মহাদাশা, দাশার", "bn") == "রাহু অন্তর্দশা ও শনি মহাদশা, দশার"
    assert personal.localize_terms("অন্তর্দশা মহাদশা", "bn") == "অন্তর্দশা মহাদশা"


# --------------------------------------------------------------- plain chart questions
@pytest.mark.parametrize(
    ("question", "kind"),
    [
        ("kon ratno porle bhalo hobe?", "gems"),
        ("আমার জন্য সবচেয়ে অনুকূল রত্ন কোনটি?", "gems"),
        ("আমার কুন্ডলীতে মাঙ্গলিক দোষ আছে কি?", "dosha:manglik"),
        ("क्या मुझे मांगलिक दोष है?", "dosha:manglik"),
        ("আমার কুণ্ডলীতে কী কী দোষ আছে?", "dosha:all"),
        ("Which raja yogas are in my chart?", "yogas"),
        ("amar ekhon ki dasha cholche", "dasha"),
        ("আমার রাশি ও নক্ষত্র কী?", "signs"),
        ("আমার বর্তমান মহাদশা ও অন্তর্দশা কেমন?", None),
        ("can I wear blue sapphire", None),
        ("amar cheler manglik dosh ache?", None),
        ("kon ratno keno porbo", None),
        ("mesh rashi kemon", None),
        ("ajker rashifol", None),
    ],
)
def test_plain_chart_questions_are_recognised(question, kind):
    from app.services.ai import chart_answers

    assert chart_answers.classify(question, BIRTH) == kind


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
def test_every_lagna_gets_its_own_gems_and_never_the_badhaks(lang):
    from app.services.ai import chart_answers

    replies = set()
    for hour in range(0, 24, 2):
        birth = {**BIRTH, "hour": hour}
        resp = g._own_chart(birth, lang)
        reply = chart_answers.answer("which gem suits me", birth, lang, lambda r=resp: r)["reply"]
        replies.add(reply)
        rem = resp.remedies
        for stone in (rem.life_stone, rem.lucky_stone, rem.career_stone):
            if stone.avoid:
                assert chart_answers.say(stone, "benefit", lang) in reply
            else:
                assert chart_answers.say(stone, "stone_name", lang) in reply
    assert len(replies) >= 6, "different charts, different gems"


@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
@pytest.mark.parametrize("q", ["am I manglik", "which doshas do I have", "which dasha is running now", "what is my rashi", "which yogas do I have"])
def test_chart_answers_agree_with_the_engine(lang, q):
    from app.services.ai import chart_answers

    for hour in (3, 10, 17):
        birth = {**BIRTH, "hour": hour}
        resp = g._own_chart(birth, lang)
        reply = chart_answers.answer(q, birth, lang, lambda r=resp: r)["reply"]
        assert "None" not in reply and "{" not in reply
        if "manglik" in q:
            d = next(x for x in resp.doshas_analysis if x.dosha_name == "Manglik Dosha")
            yes = {"en": "Yes", "bn": "হ্যাঁ", "hi": "हाँ"}[lang]
            assert reply.startswith(yes) is d.is_present
        if "dasha is" in q:
            assert resp.current_dasha.start_date in reply and resp.current_dasha.end_date in reply


def test_an_attached_chart_of_someone_else_is_not_overruled():
    from app.services.ai import chart_answers

    mine = g._own_chart(BIRTH, "en")
    digest = g.sanitize_kundli_context(mine.model_dump())
    assert chart_answers.same_chart(digest, mine)
    other = g._own_chart({**BIRTH, "hour": 18}, "en")
    assert not chart_answers.same_chart(digest, other)
    assert chart_answers.answer("which gem suits me", BIRTH, "en", lambda: other, digest) is None


@pytest.mark.asyncio
async def test_a_model_stuck_on_one_word_is_replaced(monkeypatch):
    stuck = "Wear it on Thursday: " + "growth-" * 40
    asked, _ = _script(monkeypatch, {A: [FakeStream(200, stuck)], B: [FakeStream(200, GOOD)]})
    events = [e async for e in g.stream_astrology_response([{"role": "user", "content": "Will my career improve?"}], None, "en")]
    assert asked == [A, B]
    assert events[-1]["reply"] == GOOD
    assert [e for e in events if e["type"] == "replace"][-1]["text"] == GOOD


def test_a_table_is_not_a_loop():
    assert not g._is_looping("| a | b |\n|" + "-" * 80 + "|\n" + "| 1 | 2 |\n" * 3)
    assert g._is_looping("বৃদ্ধি‑" * 12)


# --------------------------------------------------------------- hora, today, a child's name
@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
@pytest.mark.parametrize("hour", [0, 6, 9, 14, 20, 23])
def test_the_hora_offered_is_a_good_one_still_to_come(lang, hour):
    from datetime import datetime, timedelta, timezone

    from app.services.ai import chart_answers as c

    q = {
        "en": "Which hora is good today to start work?",
        "bn": "আজকের দিনে কোন হোরায় শুভ কাজ শুরু করব?",
        "hi": "आज किस होरा में शुभ कार्य शुरू करें?",
    }[lang]
    ist = timezone(timedelta(hours=5, minutes=30))
    got = c.hora_answer(q, BIRTH, lang, datetime(2026, 12, 31, hour, 30, tzinfo=ist))
    assert got["answered"]
    first = got["reply"].split("**")[1]
    end = c._minutes(first.split(" – ")[1])
    assert end > hour * 60 + 30 or end < 6 * 60, "not one that is already over"
    assert "Saturn" not in got["reply"] and "শনি" not in got["reply"] and "शनि" not in got["reply"]


@pytest.mark.parametrize(
    ("question", "today"),
    [
        ("ajker din ta kemon jabe?", True),
        ("আজ আমার দিন কেমন", True),
        ("आज मेरा दिन कैसा रहेगा", True),
        ("ajker rashifol", True),
        ("mesh rashir aj kemon jabe", False),
        ("ajke biye korle kemon hobe amar jibon", False),
        ("amar cheler ajker din kemon jabe", False),
        ("amar career kemon hobe", False),
    ],
)
def test_how_today_goes_is_recognised(question, today):
    assert g._asks_how_today_goes(question) is today


@pytest.mark.asyncio
async def test_today_is_answered_from_todays_sky_not_the_birth_houses(monkeypatch):
    asked, sent = _script(monkeypatch, {A: [FakeStream(200, GOOD)]})
    prepared = await g._prepare([{"role": "user", "content": "ajker din ta kemon jabe?"}], BIRTH, "bn", None)
    text = json.dumps(prepared, ensure_ascii=False, default=str)
    assert "TODAY FOR THIS USER" in text and "day_in_short" in text
    assert "these_raise_it" not in text and "running_dasha" not in text


@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("12-03-2026, sokal 10:30, Kolkata, chele", (12, 3, 2026, 10, 30, "kolkata")),
        ("12 march 2026 raat 9:15 siliguri meye", (12, 3, 2026, 21, 15, "siliguri")),
        ("১২/০৩/২০২৬ রাত ২:৩০ কলকাতা", (12, 3, 2026, 2, 30, "কলকাতা")),
        ("12th March 2026, 4 pm, Delhi", (12, 3, 2026, 16, 0, "delhi")),
        ("2026-03-12", (12, 3, 2026, None, None, None)),
    ],
)
def test_a_birth_written_in_the_chat_is_read(text, want):
    b = personal.parse_birth(text)
    assert tuple(b.get(k) for k in ("day", "month", "year", "hour", "minute", "place")) == want


def test_a_wrong_date_is_not_read():
    assert personal.parse_birth("31-02-2026") is None
    assert personal.parse_birth("amar number 9830012345") is None


def test_the_childs_birth_replaces_the_readers_only_while_naming():
    ask, born = "amar cheler jonno name suggest kor", "12-03-2026, sokal 10:30, Kolkata"
    child = personal.child_from_chat([ask, born])
    assert (child["day"], child["gender"]) == (12, "male")
    assert personal.child_from_chat([ask, born, "aro 5ta name dao"])["day"] == 12
    assert personal.child_from_chat([ask, born, "amar career kemon hobe"]) is None
    assert personal.child_from_chat([born]) is None
    facts = personal.child_facts(child, "en")
    assert (facts["mulank"], facts["for"]) == (3, "a boy")
    assert facts["first_letter"]["english"] in ("Ye", "Yo", "Bha", "Bhi"), "Mula's four letters"


@pytest.mark.asyncio
async def test_child_names_that_do_not_fit_are_never_handed_over_as_suitable():
    born = personal.parse_birth("12-03-2026 10:30 Kolkata")
    raw, _ = await g._execute_local_tool("calculate_numerology_tool", {"names": ["Yogesh", "Yogendra", "Yojit", "Yohan", "Yogit"]}, "en", user_birth_details=born)
    got = json.loads(raw)
    assert set(got) == {"suitable", "do_not_offer"}
    assert len(got["suitable"]) + len(got["do_not_offer"]) == 5
    assert len({n["name"].lower() for n in got["suitable"]}) == len(got["suitable"]) >= 2
    raw, _ = await g._execute_local_tool("calculate_numerology_tool", {"names": ["Yogit"] * 6}, "en", user_birth_details=born)
    assert len(json.loads(raw)["suitable"]) == 1, "one name, once"
    assert all("suitable" not in n for n in got["suitable"])


def test_the_name_list_is_complete_and_has_no_repeats():
    from app.services.ai import child_names as c

    assert len({n["en"] for n in c.NAMES}) == len(c.NAMES)
    for n in c.NAMES:
        assert n["sex"] in ("m", "f") and all(n.values())
        assert not any(ch.isascii() and ch.isalpha() for k in ("bn", "hi", "m_bn", "m_hi") for ch in n[k]), n["en"]


@pytest.mark.parametrize("sex", ["male", "female"])
def test_every_birth_star_gets_names_of_the_right_kind(sex):
    from app.services.ai import child_names as c

    stars = set()
    for day in range(1, 29):
        child = {"day": day, "month": 6, "year": 2026, "hour": 11, "minute": 0, "place": "Kolkata", "lat": 22.57, "lon": 88.36, "gender": sex}
        got = c.pick(child)
        stars.add(got["star"])
        assert len(got["names"]) >= 6
        assert {n["sex"] for n in got["names"]} == {sex[0]}
        assert len({n["en"] for n in got["names"]}) == len(got["names"])
        checked = personal.check_names([n["spelling"] for n in got["names"]], got["born"], "en")
        assert all(n["suitable"] for n in checked)
        assert [n["total"] for n in checked] == [n["total"] for n in got["names"]], "the spelling shown has the total shown"
    assert len(stars) >= 25


@pytest.mark.asyncio
@pytest.mark.parametrize("lang", ["en", "bn", "hi"])
async def test_a_child_is_named_without_the_model(monkeypatch, lang):
    asked, _ = _script(monkeypatch, {})
    talk = [
        {"role": "user", "content": "amar cheler jonno name suggest kor"},
        {"role": "assistant", "content": "?"},
        {"role": "user", "content": "12-03-2026, sokal 10:30, Kolkata"},
    ]
    events = [e async for e in g.stream_astrology_response(talk, BIRTH, lang)]
    first = events[-1]["reply"]
    assert asked == [] and events[-1]["answered"] and "Bhaskar" in first and "Yogita" not in first
    talk += [{"role": "assistant", "content": first}, {"role": "user", "content": "aro 5ta name dao"}]
    again = [e async for e in g.stream_astrology_response(talk, BIRTH, lang)][-1]["reply"]
    assert asked == [] and "Bhaskar" not in again and "Bhishma" not in again


def test_a_question_about_one_name_is_left_to_the_model():
    from app.services.ai import child_names as c

    assert c.answer(["amar cheler jonno name suggest kor", "12-03-2026 10:30", "Yogesh name ta kemon"], [], "bn") is None


def test_hindi_numbers_are_written_with_the_digits_everyone_knows():
    assert personal.localize_terms("कुल २८ / ३६ गुण", "hi") == "कुल 28 / 36 गुण"
    assert personal.localize_terms("মোট ২৮ / ৩৬ গুণ", "bn") == "মোট ২৮ / ৩৬ গুণ"
