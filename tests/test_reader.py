import io
from pathlib import Path

from fastapi.testclient import TestClient
from app import app
from prepare import prepare
from docx import Document
from openpyxl import Workbook

client = TestClient(app)


def test_mixed():
    text = r"""# **Results**
Use [the full class notes here](https://example.org/n?token=xyz) or C:\Program Files\Study\sheet.xlsx.
The limit is -5 °C and x < 8. <script>hidden()</script>"""
    lines = " ".join(prepare(text, describe=True)["lines"])
    assert "this web link, the full class" in lines and "notes here" not in lines
    assert "file location." in lines and "sheet" not in lines
    assert "minus 5 degrees Celsius" in lines and "less than 8" in lines
    assert all(x not in lines for x in ("token", "hidden", "**", "https:"))


def test_markup_and_link_defaults():
    result = prepare(
        '<h2>Hello</h2><p><a href="https://example.org">my source</a></p>',
        filename="test.html",
    )
    assert result["lines"] == ["Hello", "this web link"]
    assert prepare(r'Use "\\server\Study notes\group" or /usr/bin/python.')[
        "lines"
    ] == ["Use file location or file location."]


def test_tables():
    raw = b'Name,Score,Unit\n"Lee, Ada",0,points\nBen,,points'
    lines = prepare(raw=raw, filename="test.csv")["lines"]
    assert len(lines) == 2 and "Lee, Ada" in lines[0] and "score is 0" in lines[0]
    assert "no score is given" in lines[1]
    assert len(prepare("Name\tScore\nAda\t8")["lines"]) == 1


def test_office_documents():
    doc = Document()
    doc.add_paragraph("First paragraph.")
    table = doc.add_table(rows=2, cols=2)
    for i, v in enumerate(["City", "Count", "Oslo", "49"]):
        table.cell(*divmod(i, 2)).text = v
    doc.add_paragraph("Last paragraph.")
    buf = io.BytesIO()
    doc.save(buf)
    lines = client.post(
        "/prepare", files={"file": ("test.docx", buf.getvalue())}
    ).json()["lines"]
    assert lines == [
        "First paragraph.",
        "For Oslo, the count is 49.",
        "Last paragraph.",
    ]
    wb = Workbook()
    wb.active.append(["Country", "Units"])
    wb.active.append(["Finland", 21])
    buf = io.BytesIO()
    wb.save(buf)
    assert (
        "For Finland, there are 21 units"
        in prepare(filename="test.xlsx", raw=buf.getvalue())["lines"][1]
    )


def test_pdf():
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
    assert prepare(filename="sample.pdf", raw=raw)["lines"] == ["Study notes."]


def test_code_as_data(monkeypatch):
    def fake(job):
        assert job["items"][0]["kind"] == "code"
        return ["This defines a function."]

    monkeypatch.setattr("prepare.gpu", fake)
    src = "def demo():\n    raise SystemExit\n\ndemo()"
    assert prepare(src)["generated"]
    assert prepare(
        "Intro\n\n" + chr(96) * 3 + "py\n" + src + "\n" + chr(96) * 3 + "\nEnd"
    )["lines"] == ["Intro", "This defines a function.", "End"]


def test_boundary():
    assert (
        client.post("/prepare", files={"file": ("no.exe", b"hello")}).status_code == 400
    )
    assert (
        client.post(
            "/prepare", data={"text": "ok"}, headers={"origin": "https://other.example"}
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/speak", json=dict(text="ok", voice="none", tone="Soft", engine="Kokoro")
        ).status_code
        == 400
    )
    assert client.post("/prepare", data={"text": "  "}).status_code == 400
