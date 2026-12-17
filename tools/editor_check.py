"""Load each saved graph in the actual local ComfyUI editor and verify its prompt."""

from playwright.sync_api import sync_playwright
from pathlib import Path
import json, time

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True, args=["--mute-audio"])
    page = browser.new_page(viewport={"width": 1540, "height": 900})
    page.goto("http://127.0.0.1:8191/")
    for _ in range(120):
        if page.evaluate(
            "!!window.app?.graph && !!window.LiteGraph?.registered_node_types?.StillroomSpeak"
        ):
            break
        page.wait_for_timeout(250)
    for f in sorted(Path("workflows/editor").glob("*.json")):
        graph = json.loads(f.read_text(encoding="utf8"))
        api = json.loads((Path("workflows/api") / f.name).read_text(encoding="utf8"))
        result = page.evaluate(
            """async (graph) => {
          const { app } = await import('/scripts/app.js');
          await app.loadGraphData(graph,true,true);
          return (await app.graphToPrompt()).output;
        }""",
            graph,
        )
        print(f.name, list(result), flush=True)
        for k in api:
            assert result[k]["class_type"] == api[k]["class_type"]
            for field, value in api[k]["inputs"].items():
                assert result[k]["inputs"][field] == value, (
                    k,
                    field,
                    result[k]["inputs"][field],
                    value,
                )
    browser.close()
