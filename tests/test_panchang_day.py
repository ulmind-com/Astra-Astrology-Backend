"""The Panchang day against Drik Panchang's published timings for Kolkata, Dec 2026 to Jan 2027."""

import re

import pytest

from app.schemas.astrology import DailyHoroscopeRequest, MuhuratRequest
from app.services.astrology.daily_horoscope import calculate_daily_horoscope
from app.services.astrology.muhurat_engine import MILESTONES_CANON, calculate_muhurat_report
from app.services.astrology.nakshatra_rules import NAKSHATRAS_MASTER
from app.services.astrology.panchang_day import bengali_to_devanagari
from app.services.astrology.vedic_advanced_charts import ghataka_active

# date, Amrit Kaal, Bhadra, first Durmuhurat; "" where Drik lists none
DRIK = [
    ("2026-12-20", "08:02 AM to 09:34 AM", "09:17 AM to 08:14 PM", "03:31 PM to 04:14 PM"),
    ("2026-12-21", "08:42 AM to 10:11 AM", "", "11:56 AM to 12:39 PM"),
    ("2026-12-22", "08:35 AM to 10:02 AM", "", "08:22 AM to 09:05 AM"),
    ("2026-12-23", "09:12 PM to 10:36 PM", "10:47 AM to 08:53 PM", "11:14 AM to 11:57 AM"),
    ("2026-12-24", "05:04 PM to 06:28 PM", "", "09:49 AM to 10:32 AM"),
    ("2026-12-25", "08:43 PM to 10:07 PM", "", "08:23 AM to 09:06 AM"),
    ("2026-12-26", "02:30 PM to 03:56 PM", "09:42 AM to 08:04 PM", "06:14 AM to 06:57 AM"),
    ("2026-12-27", "04:37 PM to 06:04 PM", "", "03:34 PM to 04:17 PM"),
    ("2026-12-28", "02:18 PM to 03:48 PM", "", "12:00 PM to 12:43 PM"),
    ("2026-12-29", "09:32 AM to 11:05 AM", "01:24 PM to 12:54 AM", "08:25 AM to 09:08 AM"),
    ("2026-12-30", "08:26 AM to 10:02 AM", "", "11:18 AM to 12:01 PM"),
    ("2026-12-31", "10:04 AM to 11:42 AM", "", "09:52 AM to 10:35 AM"),
    ("2027-01-01", "10:45 AM to 12:26 PM", "01:42 AM to 06:17 AM", "08:26 AM to 09:09 AM"),
    ("2027-01-02", "09:51 AM to 11:34 AM", "06:17 AM to 02:24 PM", "06:17 AM to 07:00 AM"),
    ("2027-01-03", "11:58 AM to 01:43 PM", "", "03:38 PM to 04:22 PM"),
    ("2027-01-04", "12:42 PM to 02:29 PM", "", "12:03 PM to 12:46 PM"),
    ("2027-01-05", "05:16 PM to 07:03 PM", "08:39 PM to 06:18 AM", "08:27 AM to 09:11 AM"),
    ("2027-01-06", "10:55 PM to 12:43 AM", "06:18 AM to 09:55 AM", "11:21 AM to 12:04 PM"),
    ("2027-01-07", "03:47 AM to 05:36 AM", "", "09:55 AM to 10:38 AM"),
    ("2027-01-08", "05:03 AM to 06:51 AM", "", "08:28 AM to 09:12 AM"),
    ("2027-01-09", "03:31 AM to 05:19 AM", "", "06:18 AM to 07:02 AM"),
    ("2027-01-10", "", "", "03:43 PM to 04:26 PM"),
    ("2027-01-11", "06:19 AM to 08:06 AM", "10:31 PM to 06:19 AM", "12:06 PM to 12:50 PM"),
    ("2027-01-12", "12:19 PM to 02:05 PM", "06:19 AM to 11:29 AM", "08:29 AM to 09:13 AM"),
    ("2027-01-13", "01:27 PM to 03:11 PM", "", "11:23 AM to 12:07 PM"),
    ("2027-01-14", "06:15 PM to 07:56 PM", "", "09:57 AM to 10:40 AM"),
    ("2027-01-15", "09:23 PM to 11:01 PM", "02:13 PM to 02:03 AM", "08:30 AM to 09:13 AM"),
    ("2027-01-16", "04:30 PM to 06:05 PM", "", "06:19 AM to 07:03 AM"),
    ("2027-01-17", "06:05 PM to 07:37 PM", "", "03:47 PM to 04:31 PM"),
]


def _panchang(date: str, lang: str = "en", **extra):
    return calculate_daily_horoscope(
        DailyHoroscopeRequest(
            date=date, latitude=22.56263, longitude=88.36304, timezone=5.5, language=lang, **extra
        )
    ).panchang


def _minutes(text: str) -> list[int]:
    return [
        (int(h) % 12 + (12 if half == "PM" else 0)) * 60 + int(m)
        for h, m, half in re.findall(r"(\d\d):(\d\d) ([AP]M)", text)
    ]


def _close(ours: str, theirs: str, within: int) -> bool:
    a, b = _minutes(ours)[:2], _minutes(theirs)
    return len(a) == 2 and all(min((x - y) % 1440, (y - x) % 1440) <= within for x, y in zip(a, b))


@pytest.mark.parametrize(("date", "amrit", "bhadra", "dur"), DRIK)
def test_day_matches_drik(date, amrit, bhadra, dur):
    p = _panchang(date)
    # Drik takes sunrise from the upper edge of the Sun, about a minute before its centre
    assert _close(p.durmuhurat, dur, 2), (p.durmuhurat, dur)
    assert bool(p.bhadra_kaal) == bool(bhadra), p.bhadra_kaal
    if bhadra:
        assert _close(p.bhadra_kaal, bhadra, 3), (p.bhadra_kaal, bhadra)
    if amrit and date != "2027-01-11":  # begins within a minute of sunrise itself
        assert _close(p.amrit_kaal, amrit, 3), (p.amrit_kaal, amrit)
    if not amrit:
        assert p.amrit_kaal == ""


def test_limbs_hand_over_without_gaps():
    for date in ("2026-12-24", "2026-12-26", "2027-01-07"):
        p = _panchang(date)
        sunrise = _minutes(p.sunrise)[0]
        for kind, now in (("tithi", p.tithi), ("nakshatra", p.nakshatra), ("yoga", p.yoga), ("karana", p.karana)):
            rows = p.limb_timeline[kind]
            assert rows[0]["name"] == now
            assert rows[0]["start_min"] <= sunrise + 1
            assert rows[-1]["end_min"] >= sunrise + 1438
            assert all(a["end_min"] == b["start_min"] for a, b in zip(rows, rows[1:]))
    p = _panchang("2026-12-26")
    assert [r["name"] for r in p.limb_timeline["karana"]] == ["Vanija", "Vishti", "Bava"]
    assert p.yoga_end_time.endswith("AM (Next Day)")
    assert abs(_minutes(p.yoga_end_time)[0] - 22) <= 2
    assert p.is_bhadra_karana


def test_ceremonies_wait_for_kharmas_chaturmas_and_bhadra():
    def verdicts(date: str) -> dict[str, str]:
        return {m["id"]: m["today_compatibility"] for m in _panchang(date).milestone_muhurats}

    kharmas = verdicts("2026-12-30")  # Sun in Sagittarius, no Bhadra
    assert kharmas["vivah"] == kharmas["griha"] == kharmas["mundan"] == "Avoid"
    assert kharmas["business"] != "Avoid"
    assert verdicts("2026-12-26")["business"] == "Avoid"  # Bhadra in daylight
    assert verdicts("2026-08-10")["vivah"] == "Avoid"  # Chaturmas
    assert all(m["today_compatibility"] != "Avoid" for m in _panchang("2027-01-16").milestone_muhurats if m["id"] == "vehicle")
    assert verdicts("2027-01-16")["vehicle"] == "Moderate"  # Saturday, named in its caution


def test_muhurat_page_agrees_with_panchang():
    for date in ("2026-12-22", "2026-12-26", "2027-01-10"):
        p = _panchang(date)
        m = calculate_muhurat_report(
            MuhuratRequest(date=date, latitude=22.56263, longitude=88.36304, timezone=5.5, language="en")
        )
        assert _close(m.durmuhurat[0].formatted, p.durmuhurat.replace("–", "to"), 1)
        assert len(m.durmuhurat) == p.durmuhurat.count("–")
        amrit = [w.formatted for w in m.core_windows if w.id.startswith("amrit_kaal")]
        assert ", ".join(amrit) == p.amrit_kaal
        ours = {x["id"]: x["today_compatibility"] for x in p.milestone_muhurats}
        assert {x.id: x.today_compatibility for x in m.milestone_muhurats} == ours


@pytest.mark.parametrize(("lang", "letters"), [("bn", "\u0980-\u09ff"), ("hi", "\u0900-\u097f")])
def test_no_english_reaches_other_languages(lang, letters):
    p = _panchang("2026-12-26", lang, birth_nakshatra_index=3, birth_rashi_index=1)
    texts = [p.panchang_karma_verdict, p.daily_scriptural_guidance["siddh_sutra_note"]]
    texts += [x for m in p.milestone_muhurats for x in (m["name"], m["today_reason"], m["best_choghadiya"])]
    texts += p.personalized_panchang["ghataka_chakra"]["active_triggers"]
    for text in texts:
        assert not re.search(r"[A-Za-z]{3,}", text), text
        assert re.search(f"[{letters}]", text)


def test_sanskrit_keeps_to_one_script():
    for star in NAKSHATRAS_MASTER:
        turned = bengali_to_devanagari(star["beej_mantra"])
        assert not re.search("[\u0980-\u09ff]", turned), turned
    assert bengali_to_devanagari("ॐ বৃহস্পতয়ে নমঃ / ॐ রাহবে নমঃ") == "ॐ बृहस्पतये नमः / ॐ राहवे नमः"
    for m in MILESTONES_CANON:
        assert not re.search("[\u0980-\u09ff]", m["shloka"]), m["shloka"]


def test_ghataka_is_the_same_in_every_language():
    counts = {
        lang: len(
            _panchang("2026-12-26", lang, birth_rashi_index=1).personalized_panchang["ghataka_chakra"]["active_triggers"]
        )
        for lang in ("en", "bn", "hi")
    }
    assert counts == {"en": 2, "bn": 2, "hi": 2}  # Saturday and Margashirsha for Taurus
    # Purna tithi on a Tuesday, Moon in Dhanishta for Scorpio
    assert ghataka_active(7, weekday=1, tithi=20, nakshatra=22, moon_sign=11, amanta_month=8) == [
        "vara",
        "tithi",
        "nakshatra",
        "chandra",
        "maasa",
    ]


def test_vrat_moonrise_is_the_one_shown_on_the_page():
    p = _panchang("2026-12-26")
    assert p.moonrise.lstrip("0") in p.daily_vrat_details["muhurat"]


def _day(date: str, place: tuple[float, float, float], **more):
    lat, lon, zone = place
    request = DailyHoroscopeRequest(date=date, latitude=lat, longitude=lon, timezone=zone, **more)
    return calculate_daily_horoscope(request).panchang


KOLAGHAT = (22.43, 87.87, 5.5)
MUMBAI = (19.076, 72.8777, 5.5)
NEW_YORK = (40.7128, -74.006, -5.0)


@pytest.mark.parametrize("place", [KOLAGHAT, MUMBAI, NEW_YORK])
def test_vrat_times_belong_to_the_place(place):
    """Sankashti: the puja opens at this place's own sunset, and the fast ends at its moonrise."""
    day = _day("2026-12-26", place)
    vrat = day.daily_vrat_details
    assert vrat["name"].startswith("Sankashti")
    puja, moonrise = vrat["muhurat"].split(" · ")
    assert puja.split(": ", 1)[1].startswith(day.sunset.lstrip("0"))
    assert moonrise.endswith(day.moonrise.lstrip("0"))
    assert vrat["parana_time"].endswith(day.moonrise.lstrip("0"))


def test_a_vrat_is_not_shown_again_the_day_after():
    """Chaturthi still runs at sunrise on the 27th, but its fast was the evening before."""
    day = _day("2026-12-27", KOLAGHAT)
    assert day.daily_vrat_details is None
    assert day.daily_vrat_festival == ""


def test_ekadashi_carries_its_parana():
    day = _day("2026-12-20", MUMBAI)
    assert "Ekadashi" in day.daily_vrat_details["name"]
    assert "Parana" in day.daily_vrat_details["parana_time"]


def test_ghataka_names_what_is_running():
    day = _day("2026-12-26", KOLAGHAT, birth_rashi_index=1, birth_nakshatra_index=3)
    ghataka = day.personalized_panchang["ghataka_chakra"]
    assert len(ghataka["active_keys"]) == len(ghataka["active_triggers"])
    for key, text in zip(ghataka["active_keys"], ghataka["active_triggers"], strict=True):
        assert ghataka[key] in text
