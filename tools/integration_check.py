"""Exercise browser-facing routes, including actual local model inference."""

from pathlib import Path
import io, time, httpx, soundfile as sf
from settings import ROOT

with httpx.Client(base_url="http://127.0.0.1:8765", timeout=600, trust_env=False) as c:
    for name, expected in [
        ("threshold.py", ["70", "threshold"]),
        ("temperature.png", ["16", "22"]),
        ("field-notes.md", ["file location", "this web link"]),
        ("results.csv", ["morning session", "evening session"]),
    ]:
        result = (
            c.post(
                "/prepare",
                files={"file": (name, (ROOT / "examples" / name).read_bytes())},
            )
            .raise_for_status()
            .json()
        )
        text = " ".join(result["lines"])
        assert all(s in text for s in expected), text
        print(name, text[:120], flush=True)
    for engine, tone, filename in [
        ("Kokoro", "Soft", "07 Soft baseline"),
        ("VoiceDesign", "Focused", "08 Focused experiment"),
    ]:
        start = time.monotonic()
        r = c.post(
            "/speak",
            json=dict(
                engine=engine,
                tone=tone,
                voice="Velvet",
                text="Take a slow breath. We can go through this one sentence at a time.",
            ),
        )
        if r.status_code != 200:
            raise RuntimeError(r.text)
        samples, rate = sf.read(io.BytesIO(r.content))
        assert rate == 24000 and len(samples) > rate and abs(samples).max() > 0.01
        (ROOT / "review").mkdir(exist_ok=True)
        sf.write(ROOT / "review" / (filename + ".flac"), samples, rate)
        print(
            filename,
            round(len(samples) / rate, 2),
            round(time.monotonic() - start, 2),
            flush=True,
        )
