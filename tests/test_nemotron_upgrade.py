import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import app as vaani_app
from providers import provider_registry


def test_provider_registry_has_nvidia_primary():
    assert "nvidia" in provider_registry.providers
    assert "groq" in provider_registry.providers
    assert "gemini" in provider_registry.providers
    for planet in ("Saturn", "Uranus", "Neptune", "Mars"):
        chain = provider_registry.route_request(planet)
        assert chain[0][0] == "nvidia", f"{planet} should route to nvidia primary"


def test_health_endpoint_reports_nvidia():
    client = vaani_app.app.test_client()
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["ok"] is True
    assert data["primary_ecosystem"] == "NVIDIA Nemotron"
    assert "nvidia_model" in data
    assert "nvidia_base_url" in data
    assert "nvidia" in data["providers"]["providers"]


def test_chat_stream_mocked_nvidia():
    mock_chunk = MagicMock()
    mock_chunk.choices = [MagicMock(delta=MagicMock(content="Hello from Nemotron!"))]

    client = vaani_app.app.test_client()
    with patch.object(vaani_app, "NVIDIA_KEYS", ["nvapi-mock-key"]), \
         patch.object(vaani_app, "nvidia_complete", return_value=iter([mock_chunk])):
        res = client.post(
            "/api/chat/stream",
            json={"message": "Hi", "model": "Saturn", "history": []},
        )
        assert res.status_code == 200
        body = res.get_data(as_text=True)
        assert "Hello from Nemotron!" in body
        assert '"provider": "nvidia"' in body
        assert "data: [DONE]" in body


def test_chat_stream_all_providers_unavailable_emits_error():
    client = vaani_app.app.test_client()
    with patch.object(vaani_app, "NVIDIA_KEYS", []), \
         patch.object(vaani_app, "GROQ_API_KEY", ""), \
         patch.object(vaani_app, "gemini_client", None), \
         patch.object(vaani_app, "gemini_clients", []):
        res = client.post(
            "/api/chat/stream",
            json={"message": "Hi", "model": "Saturn", "history": []},
        )
        assert res.status_code == 200
        body = res.get_data(as_text=True)
        assert "provider_unavailable" in body
        assert "data: [DONE]" in body


def test_voice_transcribe_requires_audio():
    client = vaani_app.app.test_client()
    res = client.post("/api/voice/transcribe")
    assert res.status_code == 400


def test_build_text_messages_bounds_history():
    long_history = [
        {"role": "user" if i % 2 == 0 else "assistant", "content": f"msg {i} " + ("x" * 500)}
        for i in range(20)
    ]
    msgs = vaani_app.build_text_messages("latest question", long_history, "General", {})
    # system prompt + omitted-turns note + at most 8 history + 1 latest user = <= 11
    assert len(msgs) <= 11
    assert any("earlier conversation turns omitted" in m["content"] for m in msgs if m["role"] == "system")


def test_cosmos_generate_handles_404_honestly():
    client = vaani_app.app.test_client()
    mock_resp = MagicMock(status_code=404, text="404 page not found", headers={"content-type": "text/plain"})
    with patch.object(vaani_app, "NVIDIA_API_KEY", "nvapi-mock"), \
         patch("httpx.post", return_value=mock_resp):
        res = client.post("/api/cosmos/generate", json={"model_mode": "text2video", "prompt": "purple nebula"})
        assert res.status_code == 404
        data = res.get_json()
        assert data["ok"] is False
        assert data["code"] == "cosmos_endpoint_unavailable"


def test_cosmos_generate_decodes_b64_video(tmp_path):
    import base64
    client = vaani_app.app.test_client()
    fake_mp4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 120
    mock_resp = MagicMock(
        status_code=200,
        headers={"content-type": "application/json"},
        json=lambda: {"b64_video": base64.b64encode(fake_mp4).decode()},
    )
    with patch.object(vaani_app, "NVIDIA_API_KEY", "nvapi-mock"), \
         patch.object(vaani_app, "BASE_DIR", tmp_path), \
         patch("httpx.post", return_value=mock_resp):
        res = client.post("/api/cosmos/generate", json={"model_mode": "text2video", "prompt": "purple nebula"})
        assert res.status_code == 200
        data = res.get_json()
        assert data["ok"] is True
        assert data["type"] == "video/mp4"
        assert data["bytes"] == len(fake_mp4)
