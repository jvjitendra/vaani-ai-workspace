"""
Vaani AI — Automatic Multilingual Detection & Response Adaptation
Supports native scripts and Romanized Hindi / Punjabi, plus explicit language preferences.
"""

import re
from typing import Tuple

ROMAN_PUNJABI_WORDS = {
    "mainu", "dasso", "tuhada", "tuhade", "tusi", "kiddan", "kinna", "eh", "oh",
    "vich", "naal", "baare", "sadda", "saada", "karde", "chahida", "hun", "punjabi"
}
ROMAN_HINDI_WORDS = {
    "mujhe", "batao", "bataiye", "kya", "hai", "hain", "kaise", "mera", "mere",
    "apne", "baare", "mein", "karo", "kardo", "aaj", "kal", "kyun", "kahan",
    "samjhao", "hindi", "jawab", "dena", "hoon", "nahi", "acha", "theek"
}
MARATHI_WORDS = {"माझ्या", "बद्दल", "सांग", "माहिती", "द्या", "कसे", "आहे", "आहेत", "मराठी"}


def detect_response_language(message: str, explicit_pref: str = "") -> Tuple[str, str]:
    """Return (language_name, instruction) for the AI prompt."""
    msg = (message or "").strip()
    low = msg.lower()

    # Check explicit one-shot or preference overrides
    if any(p in low for p in ("reply in hindi", "hindi mein", "hindi me", "in hindi", "hindi")):
        if "always" in low or "mein" in low or "me" in low or "in hindi" in low:
            return "Hindi", "Respond strictly in natural Hindi (Devanagari script). Keep technical terms, project names, and code identifiers in English."
    if any(p in low for p in ("reply in english", "in english", "english mein", "english me")):
        return "English", "Respond in clear, natural English."
    if any(p in low for p in ("reply in punjabi", "punjabi mein", "punjabi me", "in punjabi")):
        return "Punjabi", "Respond in natural Punjabi (Gurmukhi script). Keep technical terms and project names unchanged."
    if any(p in low for p in ("reply in marathi", "in marathi", "marathi")):
        return "Marathi", "Respond in natural Marathi (Devanagari script). Keep technical terms and project names unchanged."

    # Script-based detection
    if any("\u0A00" <= ch <= "\u0A7F" for ch in msg):
        return "Punjabi", "Respond in natural Punjabi (Gurmukhi script). Keep technical terms, project names, and code identifiers unchanged."
    if any("\u0980" <= ch <= "\u09FF" for ch in msg):
        return "Bengali", "Respond in natural Bengali. Keep technical terms and project names unchanged."
    if any("\u0A80" <= ch <= "\u0AFF" for ch in msg):
        return "Gujarati", "Respond in natural Gujarati. Keep technical terms and project names unchanged."
    if any("\u0B80" <= ch <= "\u0BFF" for ch in msg):
        return "Tamil", "Respond in natural Tamil. Keep technical terms and project names unchanged."
    if any("\u0C00" <= ch <= "\u0C7F" for ch in msg):
        return "Telugu", "Respond in natural Telugu. Keep technical terms and project names unchanged."
    if any("\u0C80" <= ch <= "\u0CFF" for ch in msg):
        return "Kannada", "Respond in natural Kannada. Keep technical terms and project names unchanged."
    if any("\u0D00" <= ch <= "\u0D7F" for ch in msg):
        return "Malayalam", "Respond in natural Malayalam. Keep technical terms and project names unchanged."
    if any("\u0B00" <= ch <= "\u0B7F" for ch in msg):
        return "Odia", "Respond in natural Odia. Keep technical terms and project names unchanged."
    if any("\u0600" <= ch <= "\u06FF" for ch in msg):
        return "Urdu", "Respond in natural Urdu. Keep technical terms and project names unchanged."
    if any("\u0900" <= ch <= "\u097F" for ch in msg):
        if any(w in msg for w in MARATHI_WORDS):
            return "Marathi", "Respond in natural Marathi (Devanagari script). Keep technical terms, project names, and code identifiers unchanged."
        return "Hindi", "Respond in natural Hindi (Devanagari script). Keep technical terms, project names, and code identifiers unchanged."

    # Romanized detection
    tokens = set(re.findall(r"[a-z]+", low))
    if len(tokens & ROMAN_PUNJABI_WORDS) >= 2:
        return "Punjabi", "The user wrote in Romanized Punjabi. Respond naturally in Punjabi (Gurmukhi or clear Romanized Punjabi matching user comfort) while keeping technical terms unchanged."
    if len(tokens & ROMAN_HINDI_WORDS) >= 2:
        return "Hindi", "The user wrote in Romanized Hindi (Hinglish). Respond naturally in Hindi/Hinglish matching their tone while keeping technical terms, project names, and code identifiers unchanged."

    if explicit_pref and explicit_pref.lower() != "auto":
        return explicit_pref, f"Respond in {explicit_pref}."

    return "English", "Respond in the same language as the user's latest message (English)."
