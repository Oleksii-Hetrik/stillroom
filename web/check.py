from playwright.sync_api import sync_playwright
import threading, functools, http.server, sys, time, wave
from pathlib import Path


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


server = http.server.ThreadingHTTPServer(
    ("127.0.0.1", 0), functools.partial(Quiet, directory="docs")
)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = sys.argv[2] if len(sys.argv) > 2 else f"http://127.0.0.1:{server.server_port}/"
name = sys.argv[1]
with sync_playwright() as pw:
    b = (
        pw.webkit.launch()
        if name == "webkit"
        else pw.chromium.launch(channel="msedge", args=["--mute-audio"])
    )
    c = b.new_context(viewport=dict(width=820, height=1180), has_touch=True)
    p = c.new_page()
    p.on("pageerror", lambda e: print("ERROR", e, flush=True))
    p.on(
        "console",
        lambda msg: (
            print(msg.type, msg.text[:350], flush=True)
            if msg.type in ("error", "warning")
            else None
        ),
    )

    def wait(expr, seconds=50):
        start = time.monotonic()
        while time.monotonic() - start < seconds:
            if p.evaluate(expr):
                return
            p.wait_for_timeout(120)
            if (
                "Setup paused" in p.inner_text("#hint")
                or p.locator("#status.error").count()
            ):
                break
        raise RuntimeError(
            [
                expr,
                p.inner_text("#hint"),
                p.inner_text("#status"),
                p.inner_text("#offline"),
            ]
        )

    p.goto(url)
    wait("document.querySelector('#lines button')!=null", 6)
    p.tap("#table")
    assert "morning session lasted 25 minutes" in p.inner_text("#lines"), p.inner_text(
        "#lines"
    )
    p.screenshot(path=".runtime/" + name + ".png")
    print("shell", p.inner_text("#offline"), flush=True)
    p.screenshot(path=".runtime/" + name + "-table.png")
    p.tap("#get")
    wait("document.querySelector('#get').hidden", 160)
    print("downloaded", p.inner_text("#offline"), flush=True)
    playback = p.evaluate("typeof AudioContext !== 'undefined'")
    if playback:
        p.tap("#play")
        wait("document.querySelector('#status').textContent.startsWith('Playing')")
        p.wait_for_timeout(260)
        p.tap("#play")
        print("Paused", p.input_value("#seek"), flush=True)
        p.locator("#seek").evaluate(
            "e=>{e.value=500;e.dispatchEvent(new Event('input'))}"
        )
        assert float(p.input_value("#seek")) > 490
    else:
        print("No Web Audio in this browser build, testing WAV only")
    p.tap("#next")
    assert "Sentence 2" in p.inner_text("#position")
    p.tap("#edit")
    p.fill("#editor", "Listen carefully.")
    p.tap("#edit")
    for voice in ["af_heart", "am_fenrir", "am_onyx", "bm_george", "af_bella"]:
        p.select_option("#voice", voice)
        with p.expect_download(timeout=60000) as dl:
            p.tap("#export")
        with wave.open(str(dl.value.path()), "rb") as f:
            assert f.getframerate() == 24000 and f.getnframes() > 8000
            assert max(memoryview(f.readframes(f.getnframes())).cast("h")) > 500
            print(voice, f.getnframes(), flush=True)
    print("cache", p.evaluate("async()=>await caches.keys()"), flush=True)
    c.set_offline(True)
    p.reload(wait_until="domcontentloaded")
    wait("document.querySelector('#get')?.hidden", 12)
    p.fill(
        "#source",
        "This new sentence was made offline. And so was this second sentence.",
    )
    p.tap("#prepare")
    if playback:
        p.tap("#play")
        wait("document.querySelector('#position').textContent.startsWith('Sentence 2')")
        wait("document.querySelector('#status').textContent.startsWith('Finished')")
    else:
        with p.expect_download(timeout=40000) as dl:
            p.tap("#export")
        assert dl.value.path().stat().st_size > 50000
    for width, height in [(1024, 768), (768, 1024), (390, 844)]:
        p.set_viewport_size(dict(width=width, height=height))
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    print(name, "offline speech and widths passed. Playback tested:", playback)
    b.close()
