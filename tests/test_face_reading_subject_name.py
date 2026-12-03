"""Unit tests for Face Reading subject name resolution, Kundli gating, and schemas."""

from datetime import UTC, datetime
from types import SimpleNamespace

from app.schemas.face_reading import FaceReadingOut, FaceScanResponse, QualityChecksOut
from app.services.astrology.numerology_engine import generate_name_vibration_insight
from app.services.face_reading import has_birth_details_for_kundli, resolve_subject_name_and_lang


def _mock_user() -> SimpleNamespace:
    return SimpleNamespace(
        full_name="Samiran Das",
        first_name="Samiran",
        numerology_name="Samiran Das",
        language="en",
    )


def test_family_member_name_overrides_account_holder_name() -> None:
    user = _mock_user()

    # Family member scanned via birth_details.name (Kundli Sync OFF, no dob)
    name, lang = resolve_subject_name_and_lang(
        user,
        birth_details={"name": "Ananya Roy", "language": "en"},
    )
    assert name == "Ananya Roy"
    assert lang == "en"

    vib = generate_name_vibration_insight(name, language=lang)
    assert vib["initial_letter"] == "A"
    assert vib["clean_name"] == "ANANYAROY"

    # Explicit top-level multipart/JSON name also wins over account owner
    name2, lang2 = resolve_subject_name_and_lang(
        user,
        birth_details={"name": "Samiran Das"},
        explicit_name="Rohan Sen",
        explicit_lang="bn",
    )
    assert name2 == "Rohan Sen"
    assert lang2 == "bn"
    vib2 = generate_name_vibration_insight(name2, language=lang2)
    assert vib2["initial_letter"] == "R"
    assert vib2["clean_name"] == "ROHANSEN"


def test_empty_name_falls_back_to_user_profile_and_language_syncs() -> None:
    user = _mock_user()
    name, lang = resolve_subject_name_and_lang(user, birth_details={"name": "   ", "language": "hi"})
    assert name == "Samiran Das"
    assert lang == "hi"


def test_kundli_sync_requires_explicit_birth_date() -> None:
    assert has_birth_details_for_kundli(None) is False
    assert has_birth_details_for_kundli({}) is False
    assert has_birth_details_for_kundli({"name": "Ananya Roy", "language": "en"}) is False
    assert has_birth_details_for_kundli({"name": "Ananya Roy", "dob": ""}) is False
    assert has_birth_details_for_kundli({"name": "Ananya Roy", "dob": "1998-04-12"}) is True
    assert has_birth_details_for_kundli({"day": 12, "month": 4, "year": 1998}) is True


def test_face_reading_schemas_support_subject_name() -> None:
    out = FaceReadingOut(
        id="r1",
        sections=[],
        coins_charged=0,
        quality=0.95,
        created_at=datetime.now(UTC),
        subject_name="Ananya Roy",
        name_vibration_insight={"initial_letter": "A", "clean_name": "ANANYAROY"},
    )
    assert out.subject_name == "Ananya Roy"

    scan = FaceScanResponse(
        scan_id="s1",
        status="ACCEPTED",
        quality_checks=QualityChecksOut(),
        reading=out,
        subject_name="Ananya Roy",
        name_vibration_insight={"initial_letter": "A", "clean_name": "ANANYAROY"},
    )
    assert scan.subject_name == "Ananya Roy"


def test_indic_names_resolve_name_vibration_insight() -> None:
    vib_bn = generate_name_vibration_insight("রাহুল রায়", language="bn")
    assert vib_bn["initial_letter"] == "R"

    vib_hi = generate_name_vibration_insight("अनन्या", language="hi")
    assert vib_hi["initial_letter"] == "A"


def test_kundli_sync_uses_exact_place_time_24h_and_real_nakshatra() -> None:
    from app.services.face_reading_kundli import synchronize_face_with_kundli

    meas = {"forehead_h": 0.25, "cheek_full": 0.92, "lip_thick": 0.35}
    london = synchronize_face_with_kundli(
        birth_data={
            "dob": "1995-08-15",
            "tob": "06:45",
            "lat": 51.5074,
            "lon": -0.1278,
            "tz": 1.0,
            "timezone_name": "Europe/London",
            "name": "Alice",
        },
        measurements=meas,
    )
    kolkata = synchronize_face_with_kundli(
        birth_data={
            "dob": "1995-08-15",
            "tob": "14:30",
            "lat": 22.5726,
            "lon": 88.3639,
            "tz": 5.5,
            "timezone_name": "Asia/Kolkata",
            "name": "Alice",
        },
        measurements=meas,
    )
    assert london["sync_available"] is True
    assert kolkata["sync_available"] is True
    assert london["ascendant_sign"] != kolkata["ascendant_sign"]
    # 1995-08-15 14:30 IST Moon is in Revati (Mercury), never hardcoded Rohini
    assert kolkata["kalpurush_highlight"]["nakshatra"] == "Revati"
    assert "Mercury" in kolkata["kalpurush_highlight"]["lord"]
