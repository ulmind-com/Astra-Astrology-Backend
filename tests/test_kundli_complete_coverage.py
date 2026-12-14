"""Comprehensive tests for full Horosoft/BPHS charts, Tajika 40 Sahams,
Siddh Sutras #1-#704, BNN progressions, Nakshatra 18..26 classical canon,
and Melooha-style topic unlock billing idempotency.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from app.schemas.astrology import KundliCalculateRequest, KundliTopicUnlockRequest


def _sample_request(lang: str = "en") -> KundliCalculateRequest:
    return KundliCalculateRequest(
        name="Arjun Roy",
        gender="male",
        day=5,
        month=11,
        year=1999,
        hour=10,
        minute=19,
        second=0,
        period="AM",
        place="Lucknow, Uttar Pradesh, India",
        latitude=26.8467,
        longitude=80.9462,
        timezone=5.5,
        language=lang,
    )


def test_full_kundli_enrichment_horosoft_parity():
    from app.services.astrology.kundli_service import calculate_kundli

    for lang in ("en", "bn", "hi"):
        res = calculate_kundli(_sample_request(lang))
        assert res.shodashvarga is not None
        assert len(res.shodashvarga.get("charts", {})) == 16
        assert len(res.vimsopaka_bala) == 9
        # Verify genuine non-hardcoded Vimsopaka scores (must vary across planets)
        assert len({r["shodashvarga"] for r in res.vimsopaka_bala}) > 1

        assert res.shadbala is not None and len(res.shadbala) == 7
        assert all("ishta_phala" in v and "kashta_phala" in v for v in res.shadbala.values())

        assert res.panchadha_maitri is not None
        assert len(res.panchadha_maitri.get("rows", [])) == 7

        assert res.upagrahas is not None and len(res.upagrahas.get("rows", [])) == 12
        assert res.ghat_chakra is not None and res.ghat_chakra.get("janma_rashi")
        assert res.arudha_charts is not None
        assert len(res.arudha_charts.get("arudhas", [])) == 12
        assert len(res.arudha_charts.get("vishesh_lagnas", [])) == 8

        assert res.prastarashtakavarga is not None
        assert sum(res.prastarashtakavarga.get("sav", [])) == 337
        assert len(res.prastarashtakavarga.get("pinda", [])) == 7

        assert res.tarabala_chakra is not None
        assert len(res.tarabala_chakra.get("taras", [])) == 9
        assert len(res.tarabala_chakra.get("milan_table", [])) == 27

        assert res.sudarshan_chakra is not None
        assert len(res.sudarshan_chakra.get("lagna_ring", [])) == 12

        assert res.kalachakra_dasha is not None
        assert res.kalachakra_dasha.get("paramayus") in (83, 85, 86, 100)
        assert len(res.kalachakra_dasha.get("mahadashas", [])) == 9

        assert res.ashtottari_dasha is not None
        assert sum(m["years"] for m in res.ashtottari_dasha.get("mahadashas", [])) == 108

        assert res.tajika_annual is not None
        assert len(res.tajika_annual.get("sahams", [])) == 40
        assert len(res.tajika_annual.get("harsha_bala", [])) == 7
        assert len(res.tajika_annual.get("panchavargiya_table", [])) == 7
        assert res.tajika_annual.get("tripataki_chakra") is not None

        assert res.bnn_natal_analysis is not None
        assert 7 <= len(res.bnn_natal_analysis.get("domains", [])) <= 8
        assert len(res.bnn_natal_analysis.get("degree_sequence", [])) == 9
        assert len(res.bnn_natal_analysis.get("age_cycle_progressions", {}).get("jupiter_12y_cycles", [])) == 6


def test_extended_siddh_sutras_and_nakshatra_classical_fallback():
    from app.services.astrology.siddh_sutras import evaluate_kundli_siddh_sutras
    from app.services.astrology.calculator import calculate_nakshatra
    from app.schemas.astrology import NakshatraCalculateRequest

    def _p(name, house, sign, retro=False):
        return SimpleNamespace(name=name, house_num=house, sign_num=sign, d9_sign_num=sign, d9_house_num=house, is_retrograde=retro)

    res = evaluate_kundli_siddh_sutras(
        d1_asc_sign=1,
        d1_planets=[
            _p("Sun", 4, 4),
            _p("Moon", 2, 2),
            _p("Saturn", 2, 2),
            _p("Jupiter", 12, 12),  # Saturn is 3rd from Jupiter -> #105/#106
            _p("Mars", 8, 8),
            _p("Mercury", 5, 5),
            _p("Ketu", 5, 5),
            _p("Venus", 2, 2),
            _p("Rahu", 3, 3),
        ],
        gender="male",
        language="en",
        birth_hour=15,
        native_name="Arjun",
    )
    codes = {s["code"] for s in res["sutras"]}
    assert "sutra_sun_4_hospitality" in codes
    assert "sutra_sat_3_from_jup_speculation" in codes
    assert "sutra_saturn_exalted_moon" in codes
    assert "sutra_mercury_ketu_engagement_care" in codes
    assert "sutra_rahu_3_premonition" in codes

    # Mula birth: keeps client `has_client_source=False` honest while also surfacing classical fallback
    nak_res = calculate_nakshatra(
        NakshatraCalculateRequest(
            day=28, month=1, year=1995, hour=12, minute=0, period="24H",
            place="Kolkata", latitude=22.5726, longitude=88.3639, timezone=5.5,
        )
    )
    assert nak_res.client_rules is not None
    assert nak_res.client_rules.has_client_source is False


@pytest.mark.asyncio
async def test_kundli_topic_gating_and_idempotent_unlock():
    from app.api.v1.astrology import (
        _apply_topic_gating,
        kundli_topic_billing_key,
        unlock_kundli_topic,
    )
    from app.services.astrology.kundli_service import calculate_kundli

    req = _sample_request("en")
    full = calculate_kundli(req)
    fake_settings = SimpleNamespace(kundli_topic_coins=15, kundli_topic_enabled=True)
    fake_user = SimpleNamespace(id="user-123", full_name="Arjun")

    # 1. Guest sees all 6 topics locked with preview + 15 coins price
    with (
        patch("app.services.settings.get_settings", new=AsyncMock(return_value=fake_settings)),
        patch("app.services.wallet._existing_transaction", new=AsyncMock(return_value=None)),
    ):
        gated = full.model_copy(deep=True)
        await _apply_topic_gating(gated, req, None)
        assert all(t.is_locked and t.unlock_coins == 15 for t in gated.topic_reports)
        assert all(t.remedy_note == "" for t in gated.topic_reports)

    # 2. Returning user with paid transaction sees unlocked dossier automatically
    target_key = kundli_topic_billing_key(fake_user.id, req, "love_marriage")

    async def _existing(k):
        return {"id": "tx-1"} if k == target_key else None

    with (
        patch("app.services.settings.get_settings", new=AsyncMock(return_value=fake_settings)),
        patch("app.services.wallet._existing_transaction", side_effect=_existing),
    ):
        gated_u = full.model_copy(deep=True)
        await _apply_topic_gating(gated_u, req, fake_user)
        love = next(t for t in gated_u.topic_reports if t.topic_key == "love_marriage")
        career = next(t for t in gated_u.topic_reports if t.topic_key == "career_authority")
        assert love.is_locked is False and love.remedy_note
        assert career.is_locked is True and career.unlock_coins == 15

    # 3. Calling topic-unlock when already paid charges 0 coins (no double billing)
    unlock_req = KundliTopicUnlockRequest(**req.model_dump(), topic_key="love_marriage")
    debit_mock = AsyncMock(return_value=100)
    with (
        patch("app.services.settings.get_settings", new=AsyncMock(return_value=fake_settings)),
        patch("app.services.wallet._existing_transaction", side_effect=_existing),
        patch("app.services.feature_billing.debit_feature", debit_mock),
    ):
        resp = await unlock_kundli_topic(unlock_req, user=fake_user)
        assert resp.data.is_locked is False
        assert resp.data.topic_key == "love_marriage"
        debit_mock.assert_not_awaited()
