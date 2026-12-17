"""Run against the reader, or pass the URL of an isolated test server."""
import sys
from playwright.sync_api import sync_playwright, expect

before = "You selected the following configuration."
after = "When you pressed Play, those sentences went to VoiceDesign."
rows = [
    ("Setting", "Your selection"),
    ("Input", "Pasted table"),
    ("Read as", "Explain content"),
    ("Voice", "Velvet"),
    ("Tone", "Focused"),
    ("Engine", "VoiceDesign"),
]


def clip(sep):
    return "\n".join([before, *(sep.join(r) for r in rows), after])


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True, args=["--mute-audio"])
    page = browser.new_page()
    page.goto(sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8765/")
    expected = [before] + [
        "You selected Pasted table as your input.",
        "For Read as, you selected Explain content.",
        "You chose Velvet as your voice.",
        "Your tone is set to Focused.",
        "VoiceDesign is the speech engine you selected.",
    ] + [after]
    for mode, sep in [("auto","\t"),("mixed","    "),("mixed"," ")]:
        page.select_option("#mode", mode)
        if sep == " ":
            html = "<table>"+"".join(
                f"<tr><td>{a}</td><td>{b}</td></tr>" for a,b in rows
            )+"</table>"
            page.fill("#source","")
            page.locator("#source").evaluate("""(el,[text,html])=>{
                const data = new DataTransfer();
                data.setData("text/plain",text);
                data.setData("text/html",html);
                el.dispatchEvent(new ClipboardEvent("paste",{clipboardData:data,cancelable:true}));
            }""",[clip(sep),html])
            expect(page.locator("#source")).to_have_value(clip("\t"))
        else:
            page.fill("#source", clip(sep))
        with page.expect_response("**/prepare") as response:
            page.click("#prepare")
        assert response.value.json()["lines"]==expected
        expect(page.locator("#lines button")).to_have_text(expected)
        print(mode,repr(sep),"passed")
    browser.close()
