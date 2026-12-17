"""Run with the developer environment. Test the actual archive in a fresh path."""

import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zipfile

import httpx
import soundfile as sf
from playwright.sync_api import sync_playwright


def verify(archive):
    base = "http://127.0.0.1:8766/"
    with tempfile.TemporaryDirectory(dir=".runtime", prefix="Lite test ") as d:
        with zipfile.ZipFile(archive) as z:
            assert all(
                "cache/" not in n and "local.json" not in n for n in z.namelist()
            )
            z.extractall(d)
        support = Path(d).resolve() / "Stillroom Lite" / "support"
        cmd = [str(support / "python" / "python.exe"), "-B"]
        env = dict(os.environ, PATH=os.environ["SystemRoot"] + r"\System32")
        subprocess.run(cmd + ["setup_lite.py"], cwd=support, env=env, check=True)
        with httpx.Client(base_url=base, trust_env=False, timeout=60) as client:
            try:
                client.get("/")
            except httpx.ConnectError:
                pass
            else:
                raise RuntimeError("Port 8766 already in use")
            proc = subprocess.Popen(
                cmd + ["server.py", "--no-browser"], cwd=support, env=env
            )
            try:
                for _ in range(60):
                    if proc.poll() is not None:
                        raise RuntimeError("Lite failed to start")
                    try:
                        assert "Stillroom Lite" in client.get("/").text
                        break
                    except httpx.ConnectError:
                        time.sleep(0.25)
                for voice in ["Velvet", "Atlas", "Piper", "Scout", "Major"]:
                    r = client.post(
                        "/speak",
                        json=dict(
                            text="Let's take a moment to review.",
                            voice=voice,
                            tone="Soft",
                            engine="Kokoro",
                        ),
                    )
                    assert r.status_code == 200, r.text[:500]
                    audio, rate = sf.read(io.BytesIO(r.content))
                    assert (
                        rate == 24000 and len(audio) > 12000 and max(abs(audio)) > 0.01
                    )
                    print(voice, len(audio) / rate, flush=True)
                for mode in ["auto", "mixed"]:
                    r = client.post(
                        "/prepare",
                        data=dict(
                            mode=mode, text="Before.\nName\tScore\nAda\t8\nAfter."
                        ),
                    )
                    assert r.json() == dict(
                        lines=["Before.", "For Ada, the score is 8.", "After."],
                        generated=False,
                    ), r.text
                assert (
                    client.post(
                        "/prepare", data=dict(mode="explain", text="Hello")
                    ).status_code
                    == 400
                )
                with sync_playwright() as p:
                    browser = p.chromium.launch(
                        channel="msedge", headless=True, args=["--mute-audio"]
                    )
                    page = browser.new_page(viewport={"width": 1440, "height": 920})
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))

                    def wait(condition):
                        for _ in range(400):
                            if page.evaluate(condition):
                                return
                            page.wait_for_timeout(75)
                        raise AssertionError(
                            (condition, page.inner_text("#status"), errors)
                        )

                    page.goto(base)
                    for selector in [
                        "#samples",
                        "#comfy",
                        '[data-n="1"]',
                        '[data-n="3"]',
                    ]:
                        assert not page.locator(selector).is_visible()
                    assert page.locator("#engine option:enabled").count() == 1
                    page.click('[data-n="0"]')
                    wait("lines.join(' ').includes('morning session')")
                    page.click("#play")
                    wait("audio.currentTime>0.1")
                    page.click("#play")
                    page.click("#next")
                    assert page.evaluate("index===1 && audio.paused")
                    page.screenshot(path="review/lite.png")
                    page.click('[data-n="2"]')
                    wait("lines.length===2")
                    with page.expect_download() as dl:
                        page.click("#export")
                    info = sf.info(dl.value.path())
                    assert info.duration > 2 and not errors
                    print("Edge playback, navigation, export passed", info.duration)
                    browser.close()
            finally:
                proc.terminate()
                proc.wait(timeout=10)


if __name__ == "__main__":
    verify(sys.argv[1])
