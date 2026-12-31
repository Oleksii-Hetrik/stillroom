"""Render the existing Stillroom waveform mark as a Home Screen icon."""

from playwright.sync_api import sync_playwright
from pathlib import Path

src = Path("docs/index.html").read_text(encoding="utf-8")
svg = src[src.index("<svg") : src.index("</svg")] + "</svg>"
with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 512, "height": 512})
    page.set_content(
        "<style>body{margin:0;background:#174e43;display:grid;place-items:center}svg{width:360px;stroke:#ffb18b;stroke-width:3.4;stroke-linecap:round}</style>"
        + svg
    )
    page.screenshot(path="docs/icon.png")
    browser.close()
