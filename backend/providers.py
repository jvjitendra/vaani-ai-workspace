"""
Vaani AI Workspace 2.0 — Centralized Provider Router & Registry
Architect & Creator: Jitendra Kumar Verma

Primary AI Ecosystem: NVIDIA Nemotron (NIM API Catalog)
Preserved Fallbacks: Groq Cloud (LPU), Google Gemini (Flash)
"""

import time
import os
import logging
from typing import Dict, List, Optional, Any, Tuple

logger = logging.getLogger("vaani.providers")


class FreeProviderAdapter:
    """Standard interface for AI inference providers with health, rate-limit, and token telemetry."""
    def __init__(self, name: str, cost_policy: str = "nvidia_nim_and_free_tiers"):
        self.name = name
        self.cost_policy = cost_policy
        self.is_healthy = True
        self.last_check = 0.0
        self.consecutive_errors = 0
        self.rate_limited_until = 0.0
        self.total_requests = 0
        self.successful_requests = 0
        self.avg_latency_ms = 0.0
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    def record_success(self, latency_ms: float, input_tokens: int = 0, output_tokens: int = 0):
        self.total_requests += 1
        self.successful_requests += 1
        self.consecutive_errors = 0
        self.is_healthy = True
        self.total_input_tokens += max(0, int(input_tokens or 0))
        self.total_output_tokens += max(0, int(output_tokens or 0))
        self.avg_latency_ms = (self.avg_latency_ms * 0.8) + (latency_ms * 0.2) if self.avg_latency_ms > 0 else latency_ms

    def record_rate_limit(self, cooldown_seconds: float = 60.0):
        self.total_requests += 1
        self.consecutive_errors += 1
        self.rate_limited_until = time.time() + cooldown_seconds
        logger.warning(f"Provider {self.name} rate-limited. Cooldown until {self.rate_limited_until}")

    def record_error(self):
        self.total_requests += 1
        self.consecutive_errors += 1
        self.last_check = time.time()
        if self.consecutive_errors >= 3:
            self.is_healthy = False

    def is_available(self) -> bool:
        if time.time() < self.rate_limited_until:
            return False
        if not self.is_healthy and (time.time() - self.last_check) < 120.0:
            return False
        return True

    def get_status(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "healthy": self.is_healthy,
            "rate_limited": time.time() < self.rate_limited_until,
            "cooldown_remaining_sec": max(0, int(self.rate_limited_until - time.time())),
            "total_requests": self.total_requests,
            "success_rate": round((self.successful_requests / max(1, self.total_requests)) * 100, 1),
            "avg_latency_ms": round(self.avg_latency_ms, 1),
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "cost_policy": self.cost_policy,
        }


class FreeProviderRegistry:
    """Central registry tracking NVIDIA Nemotron, Groq, and Gemini providers and capability routing."""
    def __init__(self):
        self.providers: Dict[str, FreeProviderAdapter] = {
            "nvidia": FreeProviderAdapter("NVIDIA Nemotron (NIM API)", "nvidia_nim_free_tier"),
            "groq": FreeProviderAdapter("Groq Cloud (LPU Free Tier)", "strictly_free"),
            "gemini": FreeProviderAdapter("Google Gemini (Flash Free Tier)", "strictly_free"),
        }

        nvidia_default = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
        nvidia_doc_vl = os.getenv("NVIDIA_DOC_MODEL", "nvidia/nemotron-nano-12b-v2-vl")
        nvidia_lightning = os.getenv("NVIDIA_LIGHTNING_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b")

        # Capability-based model routing tables (Nemotron Super VL -> Groq -> Gemini -> Nemotron Lightning/Nano VL)
        self.planet_routing = {
            "Saturn": {
                "role": "Fast Conversational Reasoning",
                "primary": ("nvidia", nvidia_default),
                "fallbacks": [
                    ("groq", "qwen/qwen3.8-27b"),
                    ("groq", "openai/gpt-oss-20b"),
                    ("gemini", "gemini-2.5-flash"),
                    ("nvidia", nvidia_lightning),
                ],
            },
            "Uranus": {
                "role": "Code Architecture & Syntax Precision",
                "primary": ("nvidia", nvidia_default),
                "fallbacks": [
                    ("groq", "qwen/qwen3.8-27b"),
                    ("groq", "openai/gpt-oss-120b"),
                    ("gemini", "gemini-2.5-flash"),
                    ("nvidia", nvidia_lightning),
                ],
            },
            "Neptune": {
                "role": "Deep Analytical Logic & Frontier Reasoning",
                "primary": ("nvidia", nvidia_default),
                "fallbacks": [
                    ("groq", "openai/gpt-oss-120b"),
                    ("gemini", "gemini-2.5-flash"),
                    ("nvidia", nvidia_lightning),
                ],
            },
            "Mars": {
                "role": "Multimodal Vision & Document Intelligence",
                "primary": ("nvidia", nvidia_default),
                "fallbacks": [
                    ("gemini", "gemini-2.5-flash"),
                    ("groq", "qwen/qwen3.8-27b"),
                    ("nvidia", nvidia_doc_vl),
                ],
            },
        }

    def get_provider(self, name: str) -> Optional[FreeProviderAdapter]:
        return self.providers.get(name)

    def route_request(self, target_planet: str, preferred_provider: Optional[str] = None) -> List[Tuple[str, str]]:
        """Returns prioritized list of (provider_name, model_id) tuples."""
        cfg = self.planet_routing.get(target_planet, self.planet_routing["Saturn"])
        chain = [cfg["primary"]] + cfg["fallbacks"]

        if preferred_provider and preferred_provider in self.providers:
            preferred = [item for item in chain if item[0] == preferred_provider]
            others = [item for item in chain if item[0] != preferred_provider]
            chain = preferred + others

        available_chain = []
        for prov_name, model_id in chain:
            prov = self.providers.get(prov_name)
            if prov and prov.is_available():
                available_chain.append((prov_name, model_id))

        return available_chain if available_chain else chain

    def get_telemetry(self) -> Dict[str, Any]:
        return {
            "registry_status": "ACTIVE_NEMOTRON_PRIMARY",
            "primary_ecosystem": "nvidia",
            "providers": {k: v.get_status() for k, v in self.providers.items()},
        }


# Global singleton instance
provider_registry = FreeProviderRegistry()


def classify_provider_error(err_str: str = "", status_code: Optional[int] = None) -> Dict[str, str]:
    """Classify provider failures accurately without exposing secrets."""
    s = (err_str or "").lower()
    if status_code in (401, 403) or "401" in s or "403" in s or "api key" in s or "unauthorized" in s:
        return {"state": "Authentication Error", "message": "Invalid or expired API key for this provider."}
    if status_code == 429 or "429" in s or "rate" in s or "quota" in s:
        return {"state": "Quota Exhausted", "message": "Rate limit or quota reached. Trying another compatible provider."}
    if status_code == 404 or "404" in s or "not found" in s:
        return {"state": "Model Unavailable", "message": "Selected model or endpoint is currently unavailable."}
    if "timeout" in s or "timed out" in s:
        return {"state": "Degraded / Slow", "message": "Provider request timed out. Retrying with a healthy fallback."}
    if (status_code and status_code >= 500) or "500" in s or "502" in s or "503" in s or "unavailable" in s:
        return {"state": "Temporarily Unavailable", "message": "External provider is temporarily experiencing an issue. Vaani itself is operational."}
    return {"state": "Temporarily Unavailable", "message": "Provider request failed. Vaani will try a compatible fallback."}
