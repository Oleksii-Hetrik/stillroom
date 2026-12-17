"""Turn supplied material into reviewable, ordered speech segments. Never follow links."""

import csv, io, re, textwrap, tempfile, zipfile, subprocess
from pathlib import Path
from bs4 import BeautifulSoup
from markdown_it import MarkdownIt
from PIL import Image, ImageOps
from engine import gpu
from mixed import spans
from narration import reading, prompt_data, checked_reading
from settings import RUNTIME, LITE

MARKDOWN = MarkdownIt("commonmark", {"html": True}).enable("table")
CODE = set(
    "py js ts tsx jsx c cpp h cs java rs go rb sql sh ps1 php swift lua r kt css".split()
)
LINK = re.compile(r'(?i)(?:(?:https?|ftp)://|www\.)[^\s<>"\]]+')
PATH = re.compile(
    r"""(?ix)(?:file://[^\s<>]+|(?:[a-z]:[\\/]|(?<!\S)\\{1,2}|(?:\.\.?|~)/|(?<!\w)/(?=[\w.-]+/))[^\s<>"']+)"""
)

# A quoted location or a drive path ending in a file extension can contain spaces.
QUOTED = re.compile(r"""(?i)(["'])(?:[a-z]:[\\/]|\\{1,2}|file://|/)[^"'\n]+\1""")
WINFILE = re.compile(
    r"""(?i)\b[a-z]:[\\/](?:[^\\/:*?"<>|\r\n]+[\\/])*[^\\/:*?"<>|\r\n]+?\.[a-z0-9]{1,10}(?=\s|$|[.,;:!?)])"""
)
CODE_START = re.compile(
    r'(?m)^\s*(?:def\s+\w+\s*\(|class\s+\w+.*[:{]\s*$|(?:async\s+)?function\s+\w+\s*\(|(?:const|let|var)\s+\w+\s*=|from\s+\w+\s+import\s+|#include\s*[<"])'
)


def plain(text):
    def replace(label):
        return lambda m: label + (m[0][-1] if m[0][-1] in ".,?!;:" else "")

    text = QUOTED.sub("file location", text)
    text = WINFILE.sub("file location", text)
    text = LINK.sub(replace("this web link"), text)
    text = PATH.sub(replace("file location"), text)
    for symbol, words in [
        ("<=", " less than or equal to "),
        (">=", " greater than or equal to "),
        ("≤", " less than or equal to "),
        ("≥", " greater than or equal to "),
        ("!=", " not equal to "),
        (" < ", " less than "),
        (" > ", " greater than "),
        (" = ", " equals "),
        ("→", " to "),
        ("−", " minus "),
    ]:
        text = text.replace(symbol, words)
    text = re.sub(r"(?<!\w)-(?=\d)", "minus ", text)
    text = (
        text.replace(chr(96), "")
        .replace("**", "")
        .replace("°C", " degrees Celsius")
        .replace("°F", " degrees Fahrenheit")
    )
    return re.sub(r"\s+", " ", text).strip()


def table(rows):
    rows = [[plain(str(x)) if x is not None else "" for x in row] for row in rows]
    rows = [r for r in rows if any(r)]
    return rows


def markup(text, describe=False, html=False):
    soup = BeautifulSoup(text if html else MARKDOWN.render(text), "html.parser")
    for tag in soup.select("script,style,template,noscript,head,nav,svg"):
        tag.decompose()
    for a in soup.select("a[href],img"):
        href = a.get("href", a.get("src", ""))
        label = "this web link" if LINK.match(href) else "file location"
        words = (a.get_text(" ", strip=True) or a.get("alt", "")).split()
        if (
            describe
            and words
            and not LINK.search(" ".join(words))
            and not PATH.search(" ".join(words))
        ):
            label += ", " + " ".join(words[:3])
        a.replace_with(" " + label + " ")
    blocks = []
    for node in soup.select("table,pre"):
        if node.parent is None:
            continue
        if node.name == "table":
            rows = table(
                [
                    [cell.get_text(" ", strip=True) for cell in tr.select("th,td")]
                    for tr in node.select("tr")
                ]
            )
            blocks.append(("table", rows))
        else:
            blocks.append(("code", node.get_text()))
        node.replace_with("\n\ue000" + str(len(blocks) - 1) + "\ue001\n")
    for br in soup.select("br"):
        br.replace_with("\n")
    for node in soup.select("p,li,div,h1,h2,h3,h4,h5,h6,section,blockquote"):
        node.insert_before("\n")
        node.insert_after("\n")
    for line in soup.get_text().splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.fullmatch("\ue000([0-9]+)\ue001", line)
        if m and int(m[1]) < len(blocks):
            yield blocks[int(m[1])]
        else:
            yield ("read", line)


def mixed_markup(text, describe, broad):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    if not broad and "\t" not in text and "|" not in text:
        yield from markup(text, describe)
        return
    tokens = MARKDOWN.parse(text)
    if (
        broad
        and CODE_START.match(text)
        and not any(t.type in ("fence", "table_open") for t in tokens)
        and not next(spans(lines, tokens, broad), None)
    ):
        yield "code", text
        return
    start = 0
    for first, end, rows in spans(lines, tokens, broad):
        if start < first:
            yield from markup("\n".join(lines[start:first]), describe)
        if rows is None:
            yield from markup("\n".join(lines[first:end]), describe)
        else:
            yield "table", table(rows)
        start = end
    if start < len(lines):
        yield from markup("\n".join(lines[start:]), describe)


def document(raw, ext, folder):
    if ext in ("xlsx", "docx"):
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(f.file_size for f in z.infolist()) > 64 * 1024 * 1024:
                raise ValueError("Expanded Office document exceeds 64 MB.")
    if ext == "xlsx":
        import openpyxl

        book = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
        for sheet in book:
            if (sheet.max_row or 0) * (sheet.max_column or 0) > 50000:
                raise ValueError("Please select a smaller sheet (50,000 cells max).")
            yield "read", sheet.title
            yield "table", table(sheet.values)
        book.close()
    elif ext == "docx":
        from docx import Document
        from docx.table import Table

        for part in Document(io.BytesIO(raw)).iter_inner_content():
            yield (
                ("table", table([[c.text for c in r.cells] for r in part.rows]))
                if isinstance(part, Table)
                else ("read", part.text)
            )
    elif ext == "pdf":
        import pypdfium2 as pdf

        doc = pdf.PdfDocument(raw)
        if len(doc) > 40:
            raise ValueError("Choose a PDF excerpt of up to 40 pages.")
        for i, page in enumerate(doc):
            content = page.get_textpage().get_text_bounded().strip()
            if content:
                yield "read", content
            else:
                file = folder / f"page{i}.png"
                page.render(scale=min(2, 1600 / max(page.get_size()))).to_pil().save(
                    file
                )
                yield "ocr", str(file)
    elif ext in ("png", "jpg", "jpeg", "webp", "bmp", "tif", "tiff"):
        with Image.open(io.BytesIO(raw)) as img:
            if img.width * img.height > 32_000_000:
                raise ValueError("Image exceeds 32 megapixels.")
            file = folder / "image.png"
            ImageOps.exif_transpose(img).convert("RGB").save(file)
            yield "image", str(file)
    else:
        raise ValueError(
            "Unsupported document. Try text, Markdown, HTML, code, CSV, XLSX, DOCX, PDF or an image."
        )


def split(text):
    result = []
    for line in text.splitlines():
        for phrase in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"\u201c])', plain(line)):
            if re.search(r"\w", phrase):
                result.extend(textwrap.wrap(phrase, 300, break_on_hyphens=False))
    return result


def prepare(text="", mode="auto", describe=False, filename="", raw=None):
    ext = Path(filename).suffix.lower().lstrip(".")
    with tempfile.TemporaryDirectory(dir=RUNTIME) as folder:
        if raw is not None and ext in CODE | set(
            "txt md markdown csv tsv html htm log json xml yaml yml".split()
        ):
            text = raw.decode("utf-8-sig")
            raw = None
        if len(text) > 60000:
            raise ValueError("Choose an excerpt of at most 60,000 characters.")
        if raw is not None:
            parts = list(document(raw, ext, Path(folder)))
        elif mode == "code" or (
            mode in ("auto", "mixed")
            and (
                ext in CODE
                or (
                    not ext
                    and mode == "auto"
                    and chr(96) * 3 not in text
                    and CODE_START.match(text)
                )
            )
        ):
            parts = [("code", text)]
        elif (
            ext in ("csv", "tsv")
            or mode == "table"
            or (
                mode == "auto"
                and not ext
                and text.count("\n") >= 1
                and all("\t" in row for row in text.strip().splitlines())
            )
        ):
            delim = (
                "\t"
                if "\t" in text
                else (
                    ";"
                    if text.partition("\n")[0].count(";")
                    > text.partition("\n")[0].count(",")
                    else ","
                )
            )
            parts = [("table", table(csv.reader(io.StringIO(text), delimiter=delim)))]
        elif mode in ("auto", "mixed") and ext not in ("html", "htm", "xml"):
            parts = list(mixed_markup(text, describe, mode == "mixed"))
        elif mode == "script":
            parts = [("read", text)]
        else:
            parts = list(markup(text, describe, ext in ("html", "htm", "xml")))
        table_jobs = []
        for i, (kind, rows) in enumerate(parts):
            if kind != "table":
                continue
            parts[i] = ("read", reading(rows))
            if not LITE and mode == "mixed" and len(table_jobs) < 4:
                source = prompt_data(rows)
                if source:
                    table_jobs.append((i, rows, dict(kind="table", text=source)))
        tasks = []
        for i, (kind, value) in enumerate(parts):
            if kind in ("image", "ocr"):
                tasks.append(
                    (
                        i,
                        dict(
                            kind="ocr" if mode == "ocr" or kind == "ocr" else "image",
                            image=value,
                        ),
                    )
                )
            elif kind == "code":
                if LITE:
                    parts[i] = ("read", "Code excerpt follows.\n" + value)
                    continue
                if len(value) > 12000:
                    raise ValueError("Select up to 12,000 characters per code block.")
                tasks.append((i, dict(kind=kind, text=value)))
        if len(tasks) > 8:
            raise ValueError("Choose an excerpt with up to eight scans or code blocks.")
        if tasks:
            answers = gpu(dict(op="interpret", items=[item for _, item in tasks]))
            for (i, _), answer in zip(tasks, answers, strict=True):
                parts[i] = ("read", answer)
        interpreted = False
        if table_jobs:
            try:
                answers = gpu(
                    dict(op="interpret", items=[job for _, _, job in table_jobs])
                )
            except (RuntimeError, OSError, ValueError, subprocess.TimeoutExpired):
                answers = []
            for (i, rows, _), answer in zip(table_jobs, answers):
                text = checked_reading(rows, answer)
                if text:
                    parts[i] = ("read", text)
                    interpreted = True
        content = "\n".join(value for _, value in parts)
        if mode == "explain":
            if len(content) > 12000:
                raise ValueError("Select up to 12,000 characters to explain.")
            content = gpu(
                dict(op="interpret", items=[dict(kind="explain", text=content)])
            )[0]
        lines = split(content)
        if not lines:
            raise ValueError(
                "No readable text found. Try a different input or reading mode."
            )
        if len(lines) > 1200 or len(content) > 60000:
            raise ValueError(
                "Choose a shorter excerpt (1,200 segments and 60,000 characters max)."
            )
        return dict(
            lines=lines, generated=bool(tasks or interpreted or mode == "explain")
        )
