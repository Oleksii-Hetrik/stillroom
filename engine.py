"""Speech engines and GPU process isolation."""

import json, subprocess, tempfile, threading, functools, os, sys, hashlib
from pathlib import Path
import numpy as np
import soundfile as sf
from settings import ROOT, MODELS, PORTABLE, CACHE, RUNTIME, VOICES, TONES, LITE

gpu_lock = threading.Lock()
speech_lock = threading.Lock()


def gpu(job):
    if LITE:
        raise ValueError("Stillroom Lite reads text and tables. Images, scans, AI explanations and VoiceDesign require the full edition.")
    exe = (
        PORTABLE / "python_embeded" / "python.exe"
        if job["op"] == "interpret"
        else ROOT / ".expressive" / "Scripts" / "python.exe"
    )
    with gpu_lock, tempfile.TemporaryDirectory(dir=RUNTIME) as d:
        req, res = Path(d) / "request.json", Path(d) / "reply.json"
        req.write_text(json.dumps(job), encoding="utf8")
        proc = subprocess.run(
            [str(exe), "-s", str(ROOT / "inference.py"), str(req), str(res)],
            capture_output=True,
            timeout=600,
            cwd=ROOT,
            creationflags=subprocess.CREATE_NO_WINDOW,
            env={**os.environ, "PYTHONUTF8": "1"},
        )
        if proc.returncode:
            raise RuntimeError(
                proc.stderr.decode("utf8", "replace")[-1500:]
                or "GPU worker stopped. Check available memory."
            )
        return json.loads(res.read_text(encoding="utf8"))


@functools.lru_cache(maxsize=1)
def kokoro():
    import onnxruntime as ort
    from kokoro_onnx import Kokoro

    folder = MODELS / "tts" / "Kokoro-82M"
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 4
    session = ort.InferenceSession(
        str(folder / ("kokoro-v1.0.int8.onnx" if LITE else "kokoro-v1.0.onnx")),
        sess_options=opt,
        providers=["CPUExecutionProvider"],
    )
    return Kokoro.from_session(session, str(folder / "voices-v1.0.bin"))


def render(text, voice="Velvet", tone="Soft", engine="Kokoro"):
    text = text.strip()
    if (
        voice not in VOICES
        or tone not in TONES
        or engine not in ("Kokoro", "VoiceDesign")
    ):
        raise ValueError("Unknown speech preset")
    if not text or len(text) > 5000 or (engine == "VoiceDesign" and len(text) > 480):
        raise ValueError("Use 1–480 characters for VoiceDesign, up to 5000 for Kokoro.")
    key = hashlib.sha256(
        json.dumps([text, voice, tone, engine, VOICES[voice], TONES[tone], 2]).encode()
    ).hexdigest()
    dest = CACHE / (key + ".wav")
    with speech_lock:
        if dest.exists():
            return dest
        with tempfile.TemporaryDirectory(dir=RUNTIME) as d:
            wav = Path(d) / "take.wav"
            if engine == "VoiceDesign":
                gpu(
                    {
                        "op": "design",
                        "rows": [
                            dict(text=text, voice=voice, tone=tone, output=str(wav))
                        ],
                    }
                )
            else:
                name = VOICES[voice][0]
                samples, rate = kokoro().create(
                    text,
                    voice=name,
                    speed=TONES[tone][0],
                    lang="en-gb" if name.startswith("b") else "en-us",
                )
                sf.write(wav, samples * (0.76 if tone == "Soft" else 1), rate)
            data, rate = sf.read(wav, dtype="float32")
            if (
                len(data) < rate * 0.08
                or not np.isfinite(data).all()
                or np.max(np.abs(data)) < 0.001
            ):
                raise ValueError("Speech model returned no usable audio")
            os.replace(wav, dest)
    return dest
