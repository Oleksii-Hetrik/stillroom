"""Exercise the actual ZIP and macOS launcher, then move it and restart."""

import io
import json
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import wave
from pathlib import Path

BASE = "http://127.0.0.1:8766/"
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def request(path, data=None, mime="application/json"):
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": mime})
    with opener.open(req, timeout=60) as response:
        return response.read()


def check(folder, voices):
    proc = subprocess.Popen([str(folder / "Start Stillroom.command"), "--no-browser"])
    try:
        for _ in range(600):
            if proc.poll() is not None:
                raise RuntimeError(f"Launcher exited with {proc.returncode}")
            try:
                assert b"Stillroom Lite" in request("")
                break
            except urllib.error.URLError:
                time.sleep(0.5)
        else:
            raise TimeoutError("Reader did not start")
        form = urllib.parse.urlencode(
            dict(mode="mixed", text="Before.\nName\tScore\nAda\t8\nAfter.")
        )
        result = json.loads(
            request("prepare", form.encode(), "application/x-www-form-urlencoded")
        )
        assert result["lines"] == ["Before.", "For Ada, the score is 8.", "After."], (
            result
        )
        for voice in voices:
            payload = dict(
                voice=voice,
                tone="Soft",
                text=f"Hello from {voice}. Let's review these notes."
                if len(voices) > 1
                else "Fresh audio after moving the folder.",
                engine="Kokoro",
            )
            try:
                wav = request("speak", json.dumps(payload).encode())
            except urllib.error.HTTPError as error:
                print(error.read())
                raise
            with wave.open(io.BytesIO(wav)) as f:
                frames = f.getnframes()
                assert f.getframerate() == 24000 and frames > 12000
                assert f.getsampwidth() == 2 and f.getnchannels() == 1
                assert max(memoryview(f.readframes(frames)).cast("h")) > 300
                print(voice, frames, "frames at 24 kHz")
    finally:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
            assert proc.wait(timeout=20) == 0


if __name__ == "__main__":
    assert platform.system() == "Darwin"
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        subprocess.run(["ditto", "-x", "-k", sys.argv[1], tmp], check=True)
        folder = base / "Stillroom Lite"
        check(folder, ["Velvet", "Atlas", "Piper", "Scout", "Major"])
        support = folder / "support"
        assert (support / "runtime-arch").read_text().strip() == platform.machine()
        print(
            "Installed bytes",
            sum(
                p.stat().st_size
                for p in folder.rglob("*")
                if p.is_file() and not p.is_symlink() and ".runtime" not in p.parts
            ),
        )
        # Run existing document fixtures with the actual packaged native libraries.
        tests = Path("tests/test_reader.py").resolve()
        subprocess.run(
            [
                support / "python/bin/python3.12",
                "-I",
                "-B",
                "-c",
                "import runpy,sys; sys.path[:0]=['.', 'packages']; "
                "cases=runpy.run_path(sys.argv[1]); "
                "cases['test_office_documents'](); cases['test_pdf'](); "
                "print('DOCX XLSX PDF passed')",
                str(tests),
            ],
            cwd=support,
            check=True,
        )
        moved = base / "Moved reader é"
        shutil.move(folder, moved)
        check(moved, ["Velvet"])
        print("Moved-folder restart passed on", platform.machine())
