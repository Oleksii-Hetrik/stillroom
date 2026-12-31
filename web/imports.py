"""Regression test browser document readers. Use the project test environment."""

import io
import threading, functools, http.server, sys
from playwright.sync_api import sync_playwright
from docx import Document
from openpyxl import Workbook


def fixtures():
    doc = Document()
    doc.add_paragraph("First paragraph.")
    table = doc.add_table(rows=2, cols=2)
    for i, v in enumerate(["City", "Count", "Oslo", "49"]):
        table.cell(*divmod(i, 2)).text = v
    doc.add_paragraph("Last paragraph.")
    buf = io.BytesIO()
    doc.save(buf)
    yield "example.docx", buf.getvalue(), "For Oslo, the count is 49."
    wb = Workbook()
    wb.active.append(["Country", "Units"])
    wb.active.append(["Finland", 21])
    buf = io.BytesIO()
    wb.save(buf)
    yield "example.xlsx", buf.getvalue(), "For Finland, there are 21 units."
    header = b"%PDF-1.4\n"
    stream = b"BT /F1 14 Tf 16 90 Td (Study notes.) Tj ET"
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 250 120] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    entries = b"0000000000 65535 f \n"
    for i, obj in enumerate(objs, 1):
        entries += b"%010d 00000 n \n" % len(header)
        header += b"%d 0 obj\n" % i + obj + b"\nendobj\n"
    raw = (
        header
        + b"xref\n0 6\n"
        + entries
        + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n" % len(header)
        + b"%%EOF"
    )
    yield "sample.pdf", raw, "Study notes."


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


server = http.server.ThreadingHTTPServer(
    ("127.0.0.1", 0), functools.partial(Quiet, directory="docs")
)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = sys.argv[1] if len(sys.argv) > 1 else f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    for engine in ("webkit", "edge"):
        b = (
            pw.webkit.launch()
            if engine == "webkit"
            else pw.chromium.launch(channel="msedge", args=["--mute-audio"])
        )
        c = b.new_context(viewport={"width": 768, "height": 1024})
        p = c.new_page()
        p.on("pageerror", lambda e: print(e, flush=True))
        p.on(
            "console",
            lambda msg: (
                print(msg.type, msg.text[:220], flush=True)
                if msg.type in ("error", "warning")
                else None
            ),
        )
        p.goto(url)
        for offline in (False, True):
            if offline:
                c.set_offline(True)
                p.reload()
            for filename, data, expected in fixtures():
                p.locator("#file").set_input_files(
                    dict(
                        name=filename, mimeType="application/octet-stream", buffer=data
                    )
                )
                for i in range(250):
                    p.wait_for_timeout(80)
                    if expected in p.inner_text(
                        "#lines"
                    ) or "Could not read" in p.inner_text("#issue"):
                        break
                print(
                    engine,
                    offline,
                    filename,
                    p.inner_text("#issue"),
                    p.inner_text("#lines")[:140],
                    flush=True,
                )
                assert expected in p.inner_text("#lines")
        b.close()
