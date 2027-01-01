"""Test for Comprehensive Kundli PDF Generation and Endpoint."""

import io
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pypdf
import pytest
from beanie import PydanticObjectId
from fastapi.testclient import TestClient

from app.api.dependencies import get_optional_user
from app.main import create_app
from app.schemas.astrology import KundliCalculateRequest
from app.services import kundli_pdf_jobs
from app.services.astrology.kundli_pdf_generator import generate_comprehensive_kundli_pdf


@pytest.fixture
def client():
    app = create_app()
    return TestClient(app)


def test_generate_comprehensive_kundli_pdf_direct():
    req = KundliCalculateRequest(
        name="Arjun Roy",
        day=15,
        month=8,
        year=1995,
        hour=14,
        minute=30,
        second=0,
        period="24H",
        place="Kolkata, West Bengal, India",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        language="en",
    )
    pdf_bytes = generate_comprehensive_kundli_pdf(req)
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 20000

    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) >= 30
    # Verify title & cover
    cover_text = reader.pages[0].extract_text()
    assert "DIVINLINK" in cover_text
    assert "Arjun Roy" in cover_text
    assert "VEDIC HOROSCOPE MASTER DOSSIER" in cover_text


def test_download_kundli_pdf_endpoint(client: TestClient):
    payload = {
        "name": "Arjun Roy",
        "day": 15,
        "month": 8,
        "year": 1995,
        "hour": 14,
        "minute": 30,
        "second": 0,
        "period": "24H",
        "place": "Kolkata, West Bengal, India",
        "latitude": 22.5726,
        "longitude": 88.3639,
        "timezone": 5.5,
        "language": "en",
    }
    # A paid report: a guest is refused, so stand in for a signed-in purchase.
    # Coins are taken only after the real PDF has been built.
    user = SimpleNamespace(id=PydanticObjectId(), full_name="Arjun Roy")
    client.app.dependency_overrides[get_optional_user] = lambda: user
    previous = kundli_pdf_jobs.set_store(kundli_pdf_jobs.MemoryJobStore())
    try:
        with (
            patch("app.services.feature_billing.check_feature_access", AsyncMock(return_value=50)),
            patch("app.services.feature_billing.debit_feature", AsyncMock(return_value=450)) as debit,
        ):
            response = client.post("/api/v1/astrology/kundli/pdf", json=payload)
    finally:
        kundli_pdf_jobs.set_store(previous)
        client.app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.headers["x-coins-spent"] == "50"
    assert response.headers["x-wallet-balance"] == "450"
    assert debit.await_count == 1 and debit.call_args.kwargs["cost"] == 50
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment; filename=" in response.headers["content-disposition"]
    assert len(response.content) > 20000

    # Ensure valid PDF binary
    reader = pypdf.PdfReader(io.BytesIO(response.content))
    assert len(reader.pages) >= 30


def test_shodashvarga_and_chart_alignment_in_pdf():
    """Verify that Shodashvarga charts have diverse, correct divisional mappings and no planet clustering."""
    req = KundliCalculateRequest(
        name="Samiran Samanta",
        day=30,
        month=6,
        year=2004,
        hour=12,
        minute=0,
        second=0,
        period="24H",
        place="Kolkata, West Bengal, India",
        latitude=22.5726,
        longitude=88.3639,
        timezone=5.5,
        language="en",
    )
    pdf_bytes = generate_comprehensive_kundli_pdf(req)
    reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) >= 30

    full_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    assert "SHODASHVARGA DIVISIONAL CHARTS (GROUP 1" in full_text
    assert "Lagna Chart (D1)" in full_text
    assert "Hora Chart (D2 - Wealth)" in full_text
    assert "SUDARSHAN CHAKRA" in full_text
    assert "Samiran Samanta" in full_text
    assert "Lagna: Rasi 6" in full_text


def test_kundli_pdf_trilingual_script_consistency():
    """Verify Kundli PDF generates 114 pages with zero cross-script leaks or Helvetica tofu."""
    import io
    import re

    from pypdf import PdfReader

    from app.schemas.astrology import KundliCalculateRequest
    from app.services.astrology.kundli_pdf_generator import generate_comprehensive_kundli_pdf

    bn_re = re.compile(r"[\u0980-\u09FF]")
    # Exclude Danda U+0964 / Double Danda U+0965 which also appear in Bengali punctuation.
    hi_re = re.compile(r"[\u0900-\u0963\u0966-\u097F]")
    tofu_re = re.compile(r"I{5,}")

    for lang in ("en", "bn", "hi"):
        req = KundliCalculateRequest(
            name="Samiran Samanta",
            day=14,
            month=9,
            year=1998,
            hour=8,
            minute=30,
            period="AM",
            place="Kolkata, West Bengal, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            language=lang,
        )
        pdf_bytes = generate_comprehensive_kundli_pdf(req)
        assert len(pdf_bytes) > 50_000

        reader = PdfReader(io.BytesIO(pdf_bytes))
        assert len(reader.pages) >= 70, (
            f"Expected >= 70 dense story-style pages for {lang}, got {len(reader.pages)}"
        )

        full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert not tofu_re.search(full_text), f"Helvetica tofu 'IIIII+' found in {lang} PDF"
        empty_pages = [idx + 1 for idx, p in enumerate(reader.pages) if not (p.extract_text() or "").strip()]
        assert not empty_pages, f"Blank pages in {lang} PDF: {empty_pages}"

        if lang == "en":
            assert not bn_re.search(full_text), "Bengali characters leaked into English Kundli PDF"
            assert not hi_re.search(full_text), "Devanagari characters leaked into English Kundli PDF"
            assert "Year Lord" in full_text and "Pancha-adhikari" in full_text or "Muntha" in full_text
        elif lang == "bn":
            assert len(bn_re.findall(full_text)) > 1000, "Expected rich Bengali content in bn PDF"
            assert "Year Lord" in full_text and "UTC+" in full_text, "Expected real Tajika Annual in bn PDF"
            assert not hi_re.search(full_text), "Devanagari characters leaked into Bengali Kundli PDF"
        elif lang == "hi":
            assert len(hi_re.findall(full_text)) > 1000, "Expected rich Devanagari content in hi PDF"
            assert "Year Lord" in full_text and "UTC+" in full_text, "Expected real Tajika Annual in hi PDF"
            assert not bn_re.search(full_text), "Bengali characters leaked into Hindi Kundli PDF"


def test_kundli_calculation_trilingual_no_cross_script_leaks():
    """Verify calculate_kundli never leaks Bengali into English/Hindi or Hindi into Bengali/English."""
    import re

    from app.schemas.astrology import KundliCalculateRequest
    from app.services.astrology.kundli_service import calculate_kundli

    bn_re = re.compile(r"[\u0980-\u09FF]")
    hi_re = re.compile(r"[\u0900-\u0963\u0966-\u097F]")

    def _collect_strings(obj):
        out: list[str] = []
        if isinstance(obj, str):
            out.append(obj)
        elif isinstance(obj, list):
            for item in obj:
                out.extend(_collect_strings(item))
        elif isinstance(obj, dict):
            for k, v in obj.items():
                # Skip explicit language-tagged schema fields (*_bn / *_hi),
                # and audit all generic user-facing fields.
                if k.endswith(("_bn", "_hi")):
                    continue
                out.extend(_collect_strings(v))
        return out

    for lang in ("en", "bn", "hi"):
        req = KundliCalculateRequest(
            name="Aarav Sharma",
            day=14,
            month=9,
            year=1998,
            hour=8,
            minute=30,
            period="AM",
            place="Kolkata, West Bengal, India",
            latitude=22.5726,
            longitude=88.3639,
            timezone=5.5,
            language=lang,
        )
        res = calculate_kundli(req).model_dump()
        all_text = "\n".join(_collect_strings(res))

        if lang == "en":
            assert not bn_re.search(all_text), "Bengali leaked into calculate_kundli(en)"
            assert not hi_re.search(all_text), "Devanagari leaked into calculate_kundli(en)"
        elif lang == "bn":
            assert not hi_re.search(all_text), "Devanagari leaked into calculate_kundli(bn)"
        elif lang == "hi":
            assert not bn_re.search(all_text), "Bengali leaked into calculate_kundli(hi)"
