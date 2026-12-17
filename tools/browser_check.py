"""Exercise the actual browser audio element, navigation, template flow and export."""

from playwright.sync_api import sync_playwright
from pathlib import Path
import soundfile as sf

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True, args=["--mute-audio"])
    page = browser.new_page(viewport={"width": 1380, "height": 900})
    page.set_default_timeout(90000)
    import time

    def wait(expr):
        end = time.monotonic() + 80
        while time.monotonic() < end:
            if page.evaluate(expr):
                return
            if page.locator("#status").get_attribute("class") == "error":
                raise AssertionError(page.locator("#status").inner_text())
            page.wait_for_timeout(75)
        raise AssertionError((expr, page.locator("#status").inner_text()))

    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8765/")
    page.screenshot(path=".runtime/reader.png", full_page=True)
    page.click("#play")
    wait("audio.currentTime > 0.12")
    page.click("#play")
    assert page.evaluate("audio.paused && audio.currentTime>0")
    page.locator("#seek").evaluate(
        "e=>{e.value=500;e.dispatchEvent(new Event('input'))}"
    )
    wait("Math.abs(audio.currentTime/audio.duration-.5)<.05")
    page.click("#play")
    wait("!audio.paused && audio.currentTime>audio.duration*.5")
    page.click("#play")
    page.click("#next")
    assert page.locator("#position").inner_text() == "Sentence 2 of 4"
    page.click("#play")
    wait("current===1 && audio.currentTime>0")
    page.click("#prev")
    wait("current===0 && !audio.paused")
    page.locator("#lines button").nth(2).click()
    wait("current===2 && !audio.paused")
    page.click("#play")
    print("Playback, pause, seek and sentence navigation passed", flush=True)
    page.click("#edit")
    page.fill("#editor", "A single sample.\nA second line.")
    page.click("#edit")
    wait("lines.length===2")
    with page.expect_download() as dl:
        page.click("#export")
    dl.value.save_as(".runtime/export.wav")
    info = sf.info(".runtime/export.wav")
    assert info.samplerate == 24000 and info.duration > 1.5
    print("Export", info.duration, flush=True)
    page.click('[data-n="2"]')
    wait("lines.join(' ').includes('questions solved')")
    page.click("#edit")
    page.fill("#editor", "")
    page.click("#cancel")
    assert "questions solved" in page.locator("#lines").inner_text()
    page.click("#samples")
    assert page.locator("#takes button").count() == 8
    for btn in page.locator("#takes button").all():
        btn.click()
        wait("document.querySelector('#sample').currentTime>0")
    page.click("#close")
    page.locator("#file").set_input_files("examples/field-notes.md")
    page.click("#prepare")
    wait("lines.join(' ').includes('file location')")
    assert "the study notes" in page.locator("#lines").inner_text()
    page.check("#comfy")
    page.click("#play")
    wait("current===0 && audio.currentTime>0")
    page.click("#play")
    print("Eight samples and ComfyUI route passed", flush=True)
    page.set_viewport_size(dict(width=390, height=844))
    page.screenshot(path=".runtime/narrow.png", full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    browser.close()
