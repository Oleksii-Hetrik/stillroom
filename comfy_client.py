import time, json, io, uuid
import httpx, soundfile as sf
import numpy as np
from settings import ROOT, COMFY_URL


def submit(prompt):
    with httpx.Client(base_url=COMFY_URL, timeout=20, trust_env=False) as client:
        resp = client.post(
            "/prompt", json=dict(prompt=prompt, client_id=str(uuid.uuid4()))
        )
        if not resp.is_success:
            raise ValueError(resp.text[:1000])
        job = resp.json()["prompt_id"]
        deadline = time.monotonic() + 1200
        while time.monotonic() < deadline:
            entry = client.get("/history/" + job).raise_for_status().json().get(job)
            if entry:
                if entry["status"]["status_str"] != "success":
                    raise RuntimeError(str(entry["status"]["messages"][-1])[:1500])
                info = entry["outputs"]["3"]["audio"][0]
                return client.get("/view", params=info).raise_for_status().content
            time.sleep(0.35)
        raise TimeoutError("No result from ComfyUI within 20 minutes.")


def speech(text, voice, tone, engine):
    graph = json.loads(
        (ROOT / "workflows/api/01 Quiet study.json").read_text(encoding="utf8")
    )
    graph["1"]["inputs"].update(source=text, mode="script", describe_links=False)
    graph["2"]["inputs"].update(voice=voice, tone=tone, engine=engine)
    graph["3"]["inputs"]["filename_prefix"] = "Stillroom/player"
    return sf.read(io.BytesIO(submit(graph)), dtype="float32")


if __name__ == "__main__":
    import sys

    out = ROOT / "review"
    out.mkdir(exist_ok=True)
    for f in sorted((ROOT / "workflows/api").glob("*.json")):
        if sys.argv[1:] and f.stem[:2] not in sys.argv[1:]:
            continue
        start = time.monotonic()
        try:
            audio = submit(json.loads(f.read_text(encoding="utf8")))
            data, rate = sf.read(io.BytesIO(audio))
            assert (
                rate == 24000
                and len(data) > rate
                and np.isfinite(data).all()
                and np.max(np.abs(data)) > 0.01
            )
            (out / (f.stem + ".flac")).write_bytes(audio)
            print(
                f.stem,
                round(len(data) / rate, 2),
                "s audio in",
                round(time.monotonic() - start, 2),
                "s",
                flush=True,
            )
        except Exception as e:
            print(f.stem, "FAILED", str(e), flush=True)
            raise
