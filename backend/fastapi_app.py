"""
Vaani AI Workspace — FastAPI Production Gateway
Migrated from Flask with Pydantic validation, async HTTPX, and centralized provider routing.
"""

import os
import json
import time
import base64
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

from app import (
    APP_VERSION,
    BASE_DIR,
    GROQ_API_KEY,
    GROQ_BASE,
    GROQ_FALLBACK_MODELS,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_VISION_FALLBACKS,
    NVIDIA_API_KEY,
    NVIDIA_BASE_URL,
    NVIDIA_COSMOS_MODEL,
    NVIDIA_COSMOS_URL,
    NVIDIA_KEYS,
    NVIDIA_MODEL,
    PLANET_MODELS,
    build_context,
    build_text_messages,
    check_auto_memory,
    gemini_client,
    gemini_text_complete,
    gemini_text_stream,
    groq_complete,
    has_attachments,
    now_ist,
    nvidia_complete,
    route_model_for_query,
)
import brain_db
import tools
from providers import provider_registry

fastapi_app = FastAPI(
    title="Vaani AI Workspace API",
    version=APP_VERSION,
    description="Centralized AI Gateway for NVIDIA Nemotron, Cosmos3 Nano, Groq, Gemini, and Ollama.",
)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=20000)
    history: List[Dict[str, Any]] = Field(default_factory=list)
    mode: str = "General"
    model: str = "Saturn"
    preferred_provider: Optional[str] = None
    chat_id: Optional[str] = None
    live_context: Dict[str, Any] = Field(default_factory=dict)


class CosmosRequest(BaseModel):
    model_mode: str = Field("text2video", pattern="^(text2video|text2image|image2video|video2video)$")
    prompt: str = Field(..., min_length=1, max_length=4000)
    resolution: str = "480p"
    num_frames: int = Field(25, ge=1, le=257)
    fps: int = Field(24, ge=1, le=60)
    num_inference_steps: int = Field(20, ge=1, le=100)
    guidance_scale: float = Field(5.0, ge=0.0, le=20.0)
    flow_shift: float = Field(5.0, ge=0.0, le=20.0)
    negative_prompt: Optional[str] = None
    input_media: Optional[str] = None


@fastapi_app.get("/api/health")
async def health():
    return {
        "ok": True,
        "framework": "FastAPI",
        "app": "Vaani AI Workspace",
        "version": APP_VERSION,
        "primary_ecosystem": "NVIDIA Nemotron",
        "nvidia_configured": bool(NVIDIA_KEYS),
        "groq_configured": bool(GROQ_API_KEY),
        "gemini_configured": bool(GEMINI_API_KEY),
        "providers": provider_registry.get_telemetry(),
        "time_ist": now_ist(),
    }


@fastapi_app.get("/api/diagnostics/live")
async def diagnostics_live():
    results = [{"name": "Backend", "status": "Online", "verified": True}]
    async with httpx.AsyncClient(timeout=5.0) as client:
        async def _check(url: str, headers: Optional[Dict[str, str]] = None) -> bool:
            try:
                r = await client.get(url, headers=headers or {})
                return r.status_code < 400
            except Exception:
                return False

        results.append({
            "name": "Groq AI",
            "status": "Online" if (GROQ_API_KEY and await _check(f"{GROQ_BASE}/models", {"Authorization": f"Bearer {GROQ_API_KEY}"})) else "Offline",
            "verified": bool(GROQ_API_KEY),
        })
        results.append({
            "name": "Gemini AI",
            "status": "Online" if (GEMINI_API_KEY and await _check(f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}")) else "Offline",
            "verified": bool(GEMINI_API_KEY),
        })
        results.append({
            "name": "NVIDIA Nemotron",
            "status": "Online" if (NVIDIA_API_KEY and await _check(f"{NVIDIA_BASE_URL}/models", {"Authorization": f"Bearer {NVIDIA_API_KEY}"})) else "Offline",
            "verified": bool(NVIDIA_API_KEY),
        })

        if NVIDIA_API_KEY:
            try:
                rc = await client.head(NVIDIA_COSMOS_URL, headers={"Authorization": f"Bearer {NVIDIA_API_KEY}"})
                cosmos_ok = rc.status_code not in (404, 401, 403) and rc.status_code < 500
            except Exception:
                cosmos_ok = False
            results.append({"name": "NVIDIA Cosmos", "status": "Online" if cosmos_ok else "Offline", "verified": True})
        else:
            results.append({"name": "NVIDIA Cosmos", "status": "Offline", "verified": False})

        if await _check("http://127.0.0.1:11434/api/tags"):
            results.append({"name": "Local AI (Ollama)", "status": "Online", "verified": True})

        weather_ok = await _check("https://api.open-meteo.com/v1/forecast?latitude=28.61&longitude=77.21&current_weather=true")
        results.append({"name": "Weather API (Open-Meteo)", "status": "Online" if weather_ok else "Offline", "verified": True})

    return {"ok": True, "providers": results}


@fastapi_app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest):
    message = req.message.strip()
    live = req.live_context
    if has_attachments(live):
        return JSONResponse({"ok": False, "error": "Multimodal requests use /api/chat.", "code": "multimodal_use_chat"}, status_code=409)

    chat_id = req.chat_id or str(int(time.time()))
    workspace = str(live.get("workspace") or "Personal")
    brain_db.save_chat_message(chat_id, "user", message, workspace=workspace)
    check_auto_memory(message)

    tool_data = tools.route_and_execute_tools(message, live, history=req.history, mode=req.mode)
    tool_evidence = tool_data.get("evidence_block", "")
    target_planet, routing_reason = route_model_for_query(message, req.model, has_media=False, mode=req.mode)
    planet_cfg = PLANET_MODELS.get(target_planet, PLANET_MODELS["Saturn"])
    target_temp = 0.2 if req.mode == "Coding Assistant" or target_planet == "Uranus" else planet_cfg["temperature"]
    start_time = time.perf_counter()

    def generate():
        collected: List[str] = []
        streamed_any = False
        provider_used = planet_cfg["provider"]
        model_used = planet_cfg["model_id"]
        fallback_reason = None
        text_messages = build_text_messages(message, req.history, req.mode, live, tool_evidence)

        if NVIDIA_KEYS and req.preferred_provider not in ("groq", "gemini"):
            nvidia_chain = [m for p, m in provider_registry.route_request(target_planet, "nvidia") if p == "nvidia"]
            for nv_model in (nvidia_chain or [NVIDIA_MODEL]):
                try:
                    stream = nvidia_complete(text_messages, True, model=nv_model, temperature=target_temp)
                    for chunk in stream:
                        delta = chunk.choices[0].delta.content if chunk.choices and chunk.choices[0].delta else None
                        if delta:
                            collected.append(delta)
                            streamed_any = True
                            yield "data: " + json.dumps({"text": delta}) + "\n\n"
                    if streamed_any:
                        model_used = nv_model
                        provider_used = "nvidia"
                        break
                except Exception as nve:
                    fallback_reason = f"NVIDIA ({nv_model}) unavailable: {str(nve)[:80]}"
                    if streamed_any:
                        break

        if not streamed_any and GROQ_API_KEY:
            for g_model in planet_cfg.get("fallback_models", GROQ_FALLBACK_MODELS):
                try:
                    stream = groq_complete(text_messages, True, model=g_model, temperature=target_temp)
                    for chunk in stream:
                        delta = chunk.choices[0].delta.content if chunk.choices else None
                        if delta:
                            collected.append(delta)
                            streamed_any = True
                            yield "data: " + json.dumps({"text": delta}) + "\n\n"
                    if streamed_any:
                        model_used = g_model
                        provider_used = "groq"
                        break
                except Exception:
                    if streamed_any:
                        break

        if not streamed_any and gemini_client:
            try:
                ans, gem_model = gemini_text_complete(message)
                if ans:
                    collected.append(ans)
                    streamed_any = True
                    yield "data: " + json.dumps({"text": ans}) + "\n\n"
                    model_used = gem_model
                    provider_used = "gemini"
            except Exception:
                pass

        full_reply = "".join(collected)
        if not streamed_any and not full_reply:
            yield "data: " + json.dumps({"error": "All AI providers are currently unavailable.", "code": "provider_unavailable"}) + "\n\n"
            yield "data: [DONE]\n\n"
            return

        if full_reply:
            brain_db.save_chat_message(chat_id, "assistant", full_reply, workspace=workspace)

        latency_ms = round((time.perf_counter() - start_time) * 1000, 1)
        yield "data: " + json.dumps({
            "meta": {
                "model_used": model_used,
                "provider": provider_used,
                "planet": target_planet,
                "routing_reason": routing_reason,
                "fallback_reason": fallback_reason,
                "latency_ms": latency_ms,
                "tools_used": tool_data.get("executed_tools", []),
            }
        }) + "\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@fastapi_app.post("/api/cosmos/generate")
async def cosmos_generate(req: CosmosRequest):
    if not NVIDIA_API_KEY:
        raise HTTPException(status_code=401, detail="NVIDIA_API_KEY is not configured")

    payload: Dict[str, Any] = {
        "model_mode": req.model_mode,
        "prompt": req.prompt,
        "resolution": req.resolution,
        "num_inference_steps": req.num_inference_steps,
        "guidance_scale": req.guidance_scale,
    }
    if req.model_mode in ("text2video", "image2video", "video2video"):
        payload["num_frames"] = req.num_frames
        payload["fps"] = req.fps
        payload["flow_shift"] = req.flow_shift
    if req.negative_prompt:
        payload["negative_prompt"] = req.negative_prompt
    if req.input_media and req.model_mode in ("image2video", "video2video"):
        payload["input_media"] = req.input_media

    async with httpx.AsyncClient(timeout=120.0) as client:
        r = await client.post(
            NVIDIA_COSMOS_URL,
            headers={"Authorization": f"Bearer {NVIDIA_API_KEY}", "Content-Type": "application/json"},
            json=payload,
        )

    if r.status_code == 404:
        return JSONResponse(
            {"ok": False, "error": "NVIDIA Cosmos3 Nano endpoint returned HTTP 404 (page not found).", "code": "cosmos_endpoint_unavailable"},
            status_code=404,
        )
    if r.status_code >= 400:
        return JSONResponse({"ok": False, "error": f"HTTP {r.status_code}: {r.text[:200]}"}, status_code=r.status_code)

    body = r.json()
    out_dir = BASE_DIR / "data" / "library" / "cosmos"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = int(time.time())
    if body.get("b64_video"):
        raw = base64.b64decode(body["b64_video"])
        out_path = out_dir / f"cosmos_{ts}.mp4"
        out_path.write_bytes(raw)
        return {"ok": True, "type": "video/mp4", "file": str(out_path), "bytes": len(raw)}
    if body.get("b64_image"):
        raw = base64.b64decode(body["b64_image"])
        out_path = out_dir / f"cosmos_{ts}.jpg"
        out_path.write_bytes(raw)
        return {"ok": True, "type": "image/jpeg", "file": str(out_path), "bytes": len(raw)}
    return JSONResponse({"ok": False, "error": "No media returned"}, status_code=502)


@fastapi_app.get("/api/models")
async def list_models():
    return {"ok": True, "models": PLANET_MODELS}


@fastapi_app.get("/api/brain/history")
async def brain_history():
    return {"ok": True, "conversations": brain_db.list_conversations()}


@fastapi_app.get("/api/brain/memory")
async def brain_memory():
    return {"ok": True, "memories": brain_db.get_memories()}
