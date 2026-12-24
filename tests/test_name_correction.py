"""Name Correction: the name book's rules, spelling search and the three languages."""

import re

import pytest

from app.services.astrology import name_correction as nc
from app.services.astrology.name_vibration_i18n import SOUND_MEANINGS_I18N
from app.services.astrology.numerology_engine import (
    AUSPICIOUS_SOUNDS,
    CHALDEAN_MAP,
    COMPOUND_NAMES,
    INAUSPICIOUS_SOUNDS,
    calculate_name_numerology,
    correct_name_spelling,
    find_negative_syllables,
)
from app.services.report_store import numerology_text as nt

BN = re.compile(r"[\u0980-\u09FF]")
HI = re.compile(r"[\u0900-\u0963\u0966-\u097F]")

PEOPLE = [
    ("Samiran Sasmal", "1998-06-18"),
    ("Priya Sharma", "1995-08-06"),
    ("Dr. Ashish Kumar Chandra", "1979-11-27"),
    ("S. Ramesh", "1970-04-08"),
    ("Aditi Roy", "2000-02-29"),
    ("Devendra Rathore", "1975-05-05"),
    ("Mohammed Irfan", "1984-10-22"),
    ("Anjali", "1992-01-10"),
    ("Subhash Chandra Bose", "1987-09-11"),
    ("Kiran", "1969-12-30"),
]


def _status(n: int, day: int, life: int, initials: str = "S") -> str:
    m = nc.calculate_mulank(day)
    return nc.check_number(n, nc.Person(m, life, day), initials, "en")[0]


@pytest.mark.parametrize(
    ("number", "day", "life", "blocked"),
    [
        (37, 9, 1, True),
        (37, 18, 1, True),
        (37, 27, 1, True),
        (37, 1, 1, False),
        (45, 18, 9, True),
        (45, 9, 9, False),
        (45, 27, 9, False),
        (44, 18, 1, True),
        (46, 1, 9, True),  # life number 9
        (46, 27, 1, True),
        (46, 1, 5, False),
        (46, 3, 1, True),  # only day number 1
        (19, 1, 4, False),
        (19, 5, 1, False),
        (19, 5, 4, True),
        (64, 10, 4, False),
        (64, 4, 1, True),
        (21, 3, 1, False),
        (21, 5, 5, True),
        (24, 3, 5, True),
        (42, 1, 8, True),
        (73, 1, 6, True),
        (96, 2, 5, True),
        (28, 1, 1, True),
    ],
)
def test_book_rules(number, day, life, blocked):
    assert (_status(number, day, life) == "blocked") is blocked


def test_mercury_numbers_serve_everyone():
    for n in (23, 32, 41, 50):
        for m in range(1, 10):
            for b in range(1, 10):
                assert nc.check_number(n, nc.Person(m, b), "S", "en")[0] in ("best", "safe")


def test_initial_rules():
    assert _status(10, 1, 1, "D") == "blocked"
    assert _status(10, 1, 1, "S") != "blocked"
    assert _status(75, 3, 3, "P") == "blocked"
    assert _status(75, 3, 3, "S") == "best"


def test_date_rule_without_a_birth_date():
    """Day number 9 may be the 18th, so 37 and 45 are not offered until the date is known."""
    person = nc.Person(9, 1)
    for n in (37, 45):
        status, reasons = nc.check_number(n, person, "S", "en")
        assert status == "blocked"
        assert "birth date" in " ".join(reasons)


@pytest.mark.parametrize("mode", ["full_auto", "first_name", "surname", "initial_preserve"])
@pytest.mark.parametrize(("name", "born"), PEOPLE)
def test_every_suggestion_is_sound(name, born, mode):
    res = correct_name_spelling(name, 1, 1, None, "en", birth_date=born, correction_mode=mode)
    old_words = res.audit.spelling.replace(".", "").upper().split()
    old_bad = set(res.negative_syllables)
    assert res.suggestions or res.target_notice
    assert sum(t.value for t in res.audit.letters) == res.audit.compound == res.original_compound
    for s in res.suggestions:
        words = s.suggested_spelling.replace(".", "").upper().split()
        assert len(words) == len(old_words)
        total = sum(CHALDEAN_MAP[c] for w in words for c in w)
        assert total == s.new_compound == sum(t.value for t in s.letters)
        assert sum(p.compound for p in s.parts) == total
        assert s.number_check.status != "blocked"
        assert s.new_compound in nc.TARGETS
        assert "OO" not in "".join(words)
        # Added and removed letters turn the old name into the new one.
        letters = sorted("".join(old_words))
        for c in s.removed_letters:
            letters.remove(c)
        assert sorted(letters + s.added_letters) == sorted("".join(words))
        # No harmful sound that was not there before.
        assert set(s.remaining_syllables) <= old_bad
        assert set(s.broken_syllables) == old_bad - set(s.remaining_syllables)
        body = next(i for i, w in enumerate(old_words) if len(w) > 1 and w != "DR")
        changed = {i for i, (a, b) in enumerate(zip(old_words, words, strict=True)) if a != b}
        if mode == "first_name":
            assert changed <= {body}
        if mode == "surname":
            assert changed <= {len(words) - 1}
        if mode != "full_auto":
            assert [w[0] for w in words] == [w[0] for w in old_words]


def test_birth_date_decides_the_numbers():
    res = correct_name_spelling("Samiran", 1, 1, None, "en", birth_date="1998-06-18")
    assert (res.mulank, res.bhagyank) == (9, 6)
    assert {m.digit for m in res.missing_numbers} == {2, 3, 4, 5, 7}
    by_digit = {m.digit: m for m in res.missing_numbers}
    assert by_digit[5].supplied_by == ["N"]
    assert by_digit[7].supplied is False
    blocked = {g.compound for g in res.number_guide if g.status == "blocked"}
    assert {37, 45, 46} <= blocked


def test_blocked_target_is_refused_with_a_reason():
    res = correct_name_spelling("Samiran", 1, 1, 37, "bn", birth_date="1998-06-18")
    assert res.target_notice and "37" in res.target_notice
    assert all(s.new_compound != 37 for s in res.suggestions)
    ok = correct_name_spelling("Samiran", 3, 6, 23, "en")
    assert ok.suggestions[0].new_compound == 23
    assert ok.target_notice is None


def test_common_names_get_usual_spellings():
    """Short everyday names must not come back empty for most birth numbers."""
    names = "Priya Yash Arjun Pooja Zoya Harsh Sneha Riya Rahul Neha Amit Ravi".split()  # noqa: SIM905
    empty = 0
    for name in names:
        for m in range(1, 10):
            for b in range(1, 10):
                res = correct_name_spelling(name, m, b, None, "en")
                empty += not res.suggestions
                assert res.suggestions or res.target_notice
    assert empty <= len(names) * 81 * 0.05


def test_good_name_is_kept():
    res = correct_name_spelling("Samiraann", 3, 6, None, "en")
    assert res.audit.compound == 23
    assert res.audit.verdict_key == "keep"
    assert res.suggestions[0].is_current
    assert res.suggestions[0].added_letters == []


def test_sounds_are_read_word_by_word():
    # "Asha Rmitra" style joins must not create a sound across two words.
    assert find_negative_syllables(["RENU", "NATH"]) == []
    assert find_negative_syllables("LOSS") == ["LOSS"]
    assert calculate_name_numerology("Renu Nath", 1, 1).negative_syllables_found == []


def test_name_reading():
    assert correct_name_spelling("José D'Souza", 1, 1, None, "en").audit.spelling == "Jose Dsouza"
    assert correct_name_spelling("S.K. Roy", 1, 1, None, "en").audit.spelling == "S. K. Roy"
    bn = correct_name_spelling("সমীর", 1, 1, None, "bn")
    assert bn.notice
    for bad in ("123", "...", "   "):
        with pytest.raises(ValueError):
            correct_name_spelling(bad, 1, 1, None, "en")


def test_tables_are_complete():
    for syl in (  # noqa: SIM905
        "NUN NAN DI DYE DHI RUN HIT DAM OO KU BAN BAR NONE GONE ASH BORE TRICK FLEECE "
        "SCAR STRIKE LASH MESH KANT NO MAR WAR END ILL LO SAD MAD NIL"
    ).split():
        assert syl in INAUSPICIOUS_SOUNDS
    for syl in {**INAUSPICIOUS_SOUNDS, **AUSPICIOUS_SOUNDS}:
        for lang in ("en", "bn", "hi"):
            entry = SOUND_MEANINGS_I18N[syl][lang]
            assert entry["category"]
            assert entry["hazard" if syl in INAUSPICIOUS_SOUNDS else "meaning"]
    assert 108 in COMPOUND_NAMES and 108 in nt.COMPOUND
    for n in nc.TARGETS:
        assert n in COMPOUND_NAMES


def _texts(value, skip=("original_name", "letters", "supplied_by")):
    if isinstance(value, dict):
        for k, v in value.items():
            if k not in skip:
                yield from _texts(v, skip)
    elif isinstance(value, list):
        for v in value:
            yield from _texts(v, skip)
    elif isinstance(value, str):
        yield value


@pytest.mark.parametrize(("name", "born"), PEOPLE)
def test_one_language_at_a_time(name, born):
    out = {
        lang: correct_name_spelling(
            name, 1, 1, None, lang, birth_date=born, calling_names_count=3
        ).model_dump(mode="json")
        for lang in ("en", "bn", "hi")
    }
    for text in _texts(out["en"]):
        assert not BN.search(text) and not HI.search(text), text
    for lang, other in (("bn", HI), ("hi", BN)):
        for text in _texts(out[lang], ("original_name", "letters", "supplied_by", "text")):
            assert not other.search(text), text
            assert not re.search("[\u09e6-\u09ef]", text), text
        for part in (*out[lang]["sutras"], out[lang]["first_letter"]):
            for text in _texts(part, ("letter",)):
                assert not re.search(r"\([A-Za-z][A-Za-z ]{2,}", text), text
    # The same spellings in every language.
    spell = [[s["suggested_spelling"] for s in out[x]["suggestions"]] for x in out]
    assert spell[0] == spell[1] == spell[2]
    for lang, script in (("bn", BN), ("hi", HI)):
        for s in out[lang]["suggestions"]:
            for key in ("compound_title", "compound_meaning", "sound_harmony", "why_auspicious"):
                assert script.search(s[key]), s[key]
        for group in (out[lang]["audit"]["bad_sounds"], out[lang]["audit"]["good_sounds"]):
            for item in group:
                assert script.search(item["meaning"]) and script.search(item["category"])
        for su in out[lang]["sutras"]:
            assert script.search(su["title"] + su["text"]) and script.search(su["guidance"])
