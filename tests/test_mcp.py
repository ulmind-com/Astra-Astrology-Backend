"""Tests for DivinLink Stateless Streamable HTTP MCP Server."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.rate_limit import InMemoryRateLimiter
from app.main import app

client = TestClient(app)


def _rpc(method: str, params: dict | None = None, req_id: int | str | None = 1):
    body: dict = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        body["params"] = params
    if req_id is not None:
        body["id"] = req_id
    return client.post("/api/v1/mcp", json=body)


def test_mcp_discovery_and_transport_headers():
    res = client.get("/api/v1/mcp")
    assert res.status_code == 200
    data = res.json()
    assert data["transport"] == "streamable-http"
    assert data["stateless"] is True
    assert len(data["tools"]) == 8
    assert len(data["resources"]) == 4
    assert len(data["prompts"]) == 2

    wk = client.get("/.well-known/mcp.json")
    assert wk.status_code == 200
    assert wk.json()["server"]["name"] == "divinlink-astrology-mcp"

    sse_probe = client.get("/api/v1/mcp", headers={"Accept": "text/event-stream"})
    assert sse_probe.status_code == 405

    del_res = client.delete("/api/v1/mcp")
    assert del_res.status_code == 204


def test_mcp_initialize_ping_and_notification():
    init = _rpc(
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "pytest-mcp", "version": "1.0"},
        },
        req_id=10,
    )
    assert init.status_code == 200
    assert init.headers.get("mcp-protocol-version") == "2025-03-26"
    res = init.json()["result"]
    assert res["protocolVersion"] == "2025-03-26"
    assert res["serverInfo"]["name"] == "divinlink-astrology-mcp"
    assert "tools" in res["capabilities"]
    assert "resources" in res["capabilities"]
    assert "prompts" in res["capabilities"]

    notif = _rpc("notifications/initialized", req_id=None)
    assert notif.status_code == 202

    ping = _rpc("ping", req_id=11)
    assert ping.status_code == 200
    assert ping.json()["result"] == {}


def test_mcp_tools_list_and_tarot_tools():
    tools_resp = _rpc("tools/list", req_id=20)
    assert tools_resp.status_code == 200
    tool_names = {t["name"] for t in tools_resp.json()["result"]["tools"]}
    assert tool_names == {
        "get_tarot_card",
        "search_tarot_cards",
        "draw_tarot_spread",
        "get_daily_tarot_card",
        "get_daily_panchang",
        "calculate_kundli_summary",
        "check_numerology",
        "audit_vastu_direction",
    }

    # 1. get_tarot_card (Hermit NO Card override from Deepali PDF)
    hermit = _rpc(
        "tools/call",
        {"name": "get_tarot_card", "arguments": {"card_query": "The Hermit", "lang": "en"}},
        req_id=21,
    )
    assert hermit.status_code == 200
    h_res = hermit.json()["result"]
    assert h_res["isError"] is False
    h_data = h_res["structuredContent"]
    assert h_data["id"] == "the_hermit"
    assert "no" in h_data["yes_no"].lower()
    assert h_data["space_element"] is not None

    # 2. search_tarot_cards
    search = _rpc(
        "tools/call",
        {
            "name": "search_tarot_cards",
            "arguments": {"element": "Fire", "yes_no": "yes", "lang": "bn", "limit": 5},
        },
        req_id=22,
    )
    assert search.status_code == 200
    s_data = search.json()["result"]["structuredContent"]
    assert s_data["total_matched"] >= 1
    assert s_data["language"] == "bn"
    assert len(s_data["cards"]) <= 5

    # 3. draw_tarot_spread with Moon Sign & Dasha resonance
    draw = _rpc(
        "tools/call",
        {
            "name": "draw_tarot_spread",
            "arguments": {
                "spread_id": "past_present_future",
                "category": "career",
                "question": "Will my engineering leadership grow in 2027?",
                "user_moon_sign": "Scorpio",
                "active_dasha_lord": "Guru",
                "lang": "en",
            },
        },
        req_id=23,
    )
    assert draw.status_code == 200
    d_data = draw.json()["result"]["structuredContent"]
    assert len(d_data["cards"]) == 3
    assert d_data["detected_moon_sign"] == "Scorpio"
    assert d_data["detected_dasha_lord"] == "Guru"
    assert d_data["links"]["interactive_tarot"] == "https://divinlink.com/tarot"

    # 4. get_daily_tarot_card determinism across languages
    daily_en = _rpc(
        "tools/call",
        {"name": "get_daily_tarot_card", "arguments": {"date_str": "2026-12-18", "lang": "en"}},
        req_id=24,
    ).json()["result"]["structuredContent"]
    daily_bn = _rpc(
        "tools/call",
        {"name": "get_daily_tarot_card", "arguments": {"date_str": "2026-12-18", "lang": "bn"}},
        req_id=25,
    ).json()["result"]["structuredContent"]
    assert daily_en["cards"][0]["id"] == daily_bn["cards"][0]["id"]


def test_mcp_vedic_tools():
    # 5. get_daily_panchang
    panchang = _rpc(
        "tools/call",
        {"name": "get_daily_panchang", "arguments": {"date": "2026-12-18", "lang": "en"}},
        req_id=31,
    )
    assert panchang.status_code == 200
    p_data = panchang.json()["result"]["structuredContent"]
    assert p_data["date"] == "2026-12-18"
    assert p_data["tithi"]
    assert p_data["nakshatra"]
    assert p_data["sunrise"]

    # 6. calculate_kundli_summary
    kundli = _rpc(
        "tools/call",
        {
            "name": "calculate_kundli_summary",
            "arguments": {
                "name": "Arjun",
                "year": 1992,
                "month": 5,
                "day": 10,
                "hour": 14,
                "minute": 20,
                "lang": "en",
            },
        },
        req_id=32,
    )
    assert kundli.status_code == 200
    k_data = kundli.json()["result"]["structuredContent"]
    assert k_data["ascendant"]
    assert k_data["moon_sign"]
    assert len(k_data["planets"]) >= 9
    assert k_data["current_dasha"] is not None

    # 7. check_numerology
    numero = _rpc(
        "tools/call",
        {
            "name": "check_numerology",
            "arguments": {
                "full_name": "Samiran",
                "birth_date": "1995-08-14",
                "mobile_number": "9830012345",
                "lang": "en",
            },
        },
        req_id=33,
    )
    assert numero.status_code == 200
    n_data = numero.json()["result"]["structuredContent"]
    assert n_data["mulank"]["number"] == 5
    assert n_data["mobile_analysis"]["single_digit"] >= 1

    # 8. audit_vastu_direction with Ayadi dimensions
    vastu = _rpc(
        "tools/call",
        {
            "name": "audit_vastu_direction",
            "arguments": {
                "main_entrance_degree": 45,
                "placements": {"kitchen": "SE", "master_bedroom": "SW"},
                "plot_length": 40,
                "plot_width": 30,
                "lang": "en",
            },
        },
        req_id=34,
    )
    assert vastu.status_code == 200
    v_data = vastu.json()["result"]["structuredContent"]
    assert 0 <= v_data["overall_score"] <= 100
    assert v_data["main_entrance_pada"]["pada_id"]
    assert v_data["ayadi_shadvarga"]["kshetraphala_sq_yards"] > 0


def test_mcp_resources_prompts_batch_and_errors():
    res_list = _rpc("resources/list", req_id=40).json()["result"]["resources"]
    uris = [r["uri"] for r in res_list]
    assert uris == [
        "tarot://deck/index",
        "tarot://canon/time-events",
        "tarot://canon/court-personas",
        "tarot://canon/major-archetypes",
    ]
    for uri in uris:
        read_res = _rpc("resources/read", {"uri": uri}, req_id=41).json()["result"]
        parsed = json.loads(read_res["contents"][0]["text"])
        assert parsed

    prompts_list = _rpc("prompts/list", req_id=42).json()["result"]["prompts"]
    assert {p["name"] for p in prompts_list} == {"astro-tarot-synergy", "yes-no-decision-audit"}
    p_res = _rpc(
        "prompts/get",
        {
            "name": "astro-tarot-synergy",
            "arguments": {"question": "Career shift?", "moon_sign": "Cancer", "lang": "bn"},
        },
        req_id=43,
    ).json()["result"]
    assert "Career shift?" in p_res["messages"][0]["content"]["text"]
    assert "Cancer" in p_res["messages"][0]["content"]["text"]

    # Batch request support
    batch = client.post(
        "/api/v1/mcp",
        json=[
            {"jsonrpc": "2.0", "id": 1, "method": "ping"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        ],
    )
    assert batch.status_code == 200
    assert len(batch.json()) == 2

    # Unknown tool / invalid params / invalid JSON
    bad_tool = _rpc("tools/call", {"name": "no_such_tool", "arguments": {}}, req_id=50)
    assert bad_tool.json()["error"]["code"] == -32601

    bad_card = _rpc(
        "tools/call",
        {"name": "get_tarot_card", "arguments": {"card_query": "totally_invalid_xyz"}},
        req_id=51,
    )
    assert bad_card.json()["result"]["isError"] is True

    bad_json = client.post(
        "/api/v1/mcp", content="{not valid json", headers={"Content-Type": "application/json"}
    )
    assert bad_json.status_code == 400
    assert bad_json.json()["error"]["code"] == -32700


def test_mcp_optional_bearer_auth_and_rate_limit(monkeypatch):
    monkeypatch.setattr(settings, "MCP_API_KEY", "divinlink-mcp-secret-token")
    denied = _rpc("ping", req_id=60)
    assert denied.status_code == 401

    allowed = client.post(
        "/api/v1/mcp",
        json={"jsonrpc": "2.0", "id": 61, "method": "ping"},
        headers={"Authorization": "Bearer divinlink-mcp-secret-token"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["result"] == {}

    limiter = InMemoryRateLimiter()
    for _ in range(60):
        ok, _, _ = limiter.check_rate_limit("9.8.7.6", "/api/v1/mcp")
        assert ok is True
    blocked, retry_after, rem = limiter.check_rate_limit("9.8.7.6", "/api/v1/mcp")
    assert blocked is False
    assert retry_after >= 1
    assert rem == 0
