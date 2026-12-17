"""Local paths. Keep machine-specific information out of version control."""

from pathlib import Path
import json, os

ROOT = Path(__file__).resolve().parent
LITE = (ROOT / "lite.flag").is_file()
CFG = {"portable": str(ROOT)} if LITE else json.loads((ROOT / "local.json").read_text(encoding="utf-8-sig"))
PORTABLE = Path(CFG["portable"])
COMFY = PORTABLE / "ComfyUI"
MODELS = (ROOT if LITE else COMFY) / "models"
RUNTIME = ROOT / ".runtime"
CACHE = RUNTIME / "cache"
CACHE.mkdir(exist_ok=True, parents=True)
COMFY_URL = "http://127.0.0.1:8191"
VOICES = {
    "Velvet": (
        "af_heart",
        "An adult American woman with a warm, intimate, smooth voice, gentle and reassuring.",
    ),
    "Scout": (
        "am_fenrir",
        "A friendly young adult American man with an easy conversational rhythm and a relaxed smile.",
    ),
    "Major": (
        "am_onyx",
        "A mature American man, projected, precise and authoritative, a focused training coach.",
    ),
    "Atlas": (
        "bm_george",
        "A mature British man with a deep, resonant, unhurried documentary voice.",
    ),
    "Piper": (
        "af_bella",
        "A bright young adult American woman with a playful, melodic, enthusiastic voice.",
    ),
}
TONES = {
    "Soft": (
        0.87,
        "Deliver a soft close-mic ASMR whisper, airy and calm, slowly and clearly.",
    ),
    "Natural": (
        1.0,
        "Use natural and measured study narration with clear articulation.",
    ),
    "Focused": (1.08, "Be energetic and decisive with crisp emphasis on key words."),
}
