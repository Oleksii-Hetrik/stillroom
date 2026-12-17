"""Build from the repository root using a clean, explicitly selected file list."""

import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

BASE = Path(".runtime")
NAME = "Stillroom-Lite-0.1.0-alpha.1-windows-x64"
PYTHON = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pack(root, suffix):
    dest = BASE / (NAME + suffix + ".zip")
    size = 0
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(root.rglob("*")):
            if path.is_file():
                assert ".runtime" not in path.relative_to(root).parts
                size += path.stat().st_size
                z.write(path, path.relative_to(root.parent))
    dest.with_suffix(".zip.sha256").write_text(f"{sha(dest)}  {dest.name}\n")
    print(dest, dest.stat().st_size, "extracted", size, flush=True)


def build(offline):
    BASE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BASE) as folder:
        root = Path(folder).resolve() / "Stillroom Lite"
        support = root / "support"
        python = support / "python"
        python.mkdir(parents=True)
        runtime = Path(folder) / "runtime.zip"
        subprocess.run(
            [
                "curl.exe",
                "-q",
                "-fsSL",
                "--proto",
                "=https",
                "-o",
                str(runtime),
                PYTHON,
            ],
            check=True,
        )
        if (
            sha(runtime)
            != "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3"
        ):
            raise ValueError("Unexpected embedded Python download")
        with zipfile.ZipFile(runtime) as z:
            z.extractall(python)
        (python / "python312._pth").write_text("python312.zip\n.\n..\n..\\packages\n")
        for file in ("Start Stillroom.cmd", "READ ME FIRST.txt", "NOTICES.txt"):
            (root / file).write_text(
                (Path("lite") / file).read_text(encoding="utf8"), encoding="utf8"
            )
        for file in ("files.json", "setup_lite.py", "server.py", "comfy_client.py"):
            shutil.copyfile(Path("lite") / file, support / file)
        (support / "lite.flag").touch()
        # Exclude uncommitted changes to the full-edition launcher.
        (support / "app.py").write_bytes(
            subprocess.check_output(["git", "show", "HEAD:app.py"])
        )
        for file in (
            "engine.py",
            "settings.py",
            "prepare.py",
            "mixed.py",
            "narration.py",
            "ui/app.js",
            "ui/style.css",
            "ui/index.html",
            "examples/field-notes.md",
            "examples/results.csv",
        ):
            (support / file).parent.mkdir(exist_ok=True)
            shutil.copyfile(file, support / file)
        for file, pairs in {
            "ui/index.html": [
                ("<title>Stillroom ", "<title>Stillroom Lite "),
                ("Local reader", "Lite · CPU · Prototype"),
                ('id="samples"', 'hidden id="samples"'),
                ("Documents, images, tables or code", "Text, documents or tables"),
                ("notes, or code", "notes, or a table"),
                ('data-n="1"', 'hidden data-n="1"'),
                ('data-n="3"', 'hidden data-n="3"'),
                ('value="Kokoro">Kokoro · fast', 'value="Kokoro">Kokoro · CPU'),
                (
                    '<label class="check"\n          ><input id="comfy"',
                    '<label hidden class="check"\n          ><input disabled id="comfy"',
                ),
                *[
                    (f'option value="{v}"', f'option disabled hidden value="{v}"')
                    for v in ("ocr", "explain", "code", "VoiceDesign")
                ],
            ],
            "ui/app.js": [
                (
                    "analyzing tables, images or code can take a moment.",
                    "checking the reading order.",
                ),
                ("a table, or a piece of code", "a table, or your notes"),
            ],
        }.items():
            path = support / file
            text = path.read_text(encoding="utf8")
            for before, after in pairs:
                if text.count(before) != 1:
                    raise ValueError(before)
                text = text.replace(before, after)
            path.write_text(text, encoding="utf8")
        pack(root, "")
        if offline:
            subprocess.run(
                [python / "python.exe", "-B", support / "setup_lite.py"], check=True
            )
            pack(root, "-offline-local")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--offline", action="store_true", help="Also build a local offline test archive"
    )
    build(parser.parse_args().offline)
