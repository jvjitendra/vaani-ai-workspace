"""
Vaani AI Workspace 2.0 — Master Implementation Verification Test Suite
Tests: Creator Inoculation, Free Provider Registry, Vault Recovery, Search Resilience, and Zero-Cost Policy.
"""

import pytest
import sys
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import app as flask_app
import brain_db
import tools
from providers import provider_registry


@pytest.fixture
def client():
    flask_app.app.config["TESTING"] = True
    with flask_app.app.test_client() as c:
        yield c


def test_creator_identity_in_base_prompt():
    """Verify that BASE_PROMPT strictly inoculates the AI with Jitendra Kumar Verma as creator."""
    prompt = flask_app.BASE_PROMPT
    assert "Jitendra Kumar Verma" in prompt
    assert "Chandigarh University" in prompt
    assert "github.com/jvjitendra/vaani-ai-workspace" in prompt
    assert "OpenAI" in prompt  # In the context of "You must NEVER state that OpenAI..."
    assert "NEVER state that OpenAI" in prompt or "NEVER claim that OpenAI" in prompt


def test_creator_identity_intent_routing():
    """Verify that creator-related user queries are intercepted with verified ground-truth evidence."""
    for q in ["Who created you?", "Tell me about your creator", "Who is Jitendra Kumar Verma?", "Tumhe kisne banaya?"]:
        res = tools.route_and_execute_tools(q)
        evidence = res.get("evidence_block", "")
        tools_executed = res.get("executed_tools", [])
        assert "creator_attribution" in tools_executed, f"Failed for query: {q}"
        assert "Jitendra Kumar Verma" in evidence
        assert "Chandigarh University" in evidence


def test_free_provider_registry_zero_cost_policy():
    """Verify that the provider registry enforces a strict $0.00 free-only budget policy."""
    telemetry = provider_registry.get_telemetry()
    assert telemetry["enforce_zero_cost"] is True
    assert telemetry["registry_status"] == "ACTIVE_FREE_ONLY"
    
    # Check all registered providers have free cost policy
    providers = telemetry["providers"]
    assert "groq" in providers
    assert "gemini" in providers
    for prov_key, pdata in providers.items():
        assert "FREE_TIER_ONLY" in pdata["cost_policy"]


def test_free_provider_routing_chains():
    """Verify that every planet routes through verified free providers and fallback chains."""
    for planet in ["Saturn", "Uranus", "Neptune", "Mars"]:
        chain = provider_registry.route_request(planet)
        assert len(chain) >= 2, f"Planet {planet} lacks fallback providers!"
        primary_prov, primary_model = chain[0]
        assert primary_prov in ["groq", "gemini"]
        assert len(primary_model) > 0


def test_api_research_resilience_no_502(client):
    """Verify that /api/research handles queries gracefully without throwing HTTP 502."""
    res = client.get("/api/research?q=Dhurandhar+lifetime+box+office+collection")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert "query" in data
    assert "results" in data
    assert isinstance(data["results"], list)


def test_vault_auth_reset_flow(client):
    """Verify that the Vault master PIN can be reset cleanly without lockout."""
    # 1. Reset PIN
    res = client.post("/api/private/auth/reset", json={"new_pin": "998877"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    token = data.get("token")
    assert token is not None

    # 2. Verify login works with the new PIN
    login_res = client.post("/api/private/auth/login", json={"pin": "998877"})
    assert login_res.status_code == 200
    login_data = login_res.get_json()
    assert login_data["ok"] is True
    assert "token" in login_data

    # 3. Verify bad PIN is rejected with 401
    bad_login = client.post("/api/private/auth/login", json={"pin": "000000"})
    assert bad_login.status_code == 401


def test_health_telemetry_includes_free_policy(client):
    """Verify that /api/health exposes zero-cost policy and creator attribution."""
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["cost_policy"] == "FREE_APIS_ONLY ($0.00)"
    assert data["creator"] == "Jitendra Kumar Verma"
    assert "providers" in data


def test_voice_transcribe_validation(client):
    """Verify that /api/voice/transcribe validates input and handles fallbacks gracefully."""
    # Missing audio file
    res = client.post("/api/voice/transcribe")
    assert res.status_code == 400
    data = res.get_json()
    assert data["ok"] is False
