"""First start uses only embedded Python and Windows curl. Later starts are offline."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
LOCK = ROOT / "files.json"
PACKAGES = ROOT / "packages"
MODELS = ROOT / "models" / "tts" / "Kokoro-82M"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def install(item):
    filename = item["url"].split("/")[-1]
    wheel = filename.endswith(".whl")
    dest = ROOT / "downloads" if wheel else MODELS
    dest.mkdir(parents=True, exist_ok=True)
    file = dest / filename
    marker = PACKAGES / (item["sha256"] + ".installed")
    if wheel and marker.exists():
        return
    if not file.exists() or digest(file) != item["sha256"]:
        print("Downloading", item["name"], flush=True)
        tmp = file.with_suffix(".part")
        subprocess.run([str(Path(os.environ["SystemRoot"]) / "System32" / "curl.exe"),
            "-q", "--fail", "--silent", "--show-error", "--location", "--proto", "=https",
            "--retry", "2", "--connect-timeout", "20", "--max-time", "600",
            "-o", str(tmp), item["url"]], check=True)
        if digest(tmp) != item["sha256"]:
            raise ValueError(f"Download verification failed for {filename}.")
        tmp.replace(file)
    if wheel:
        with zipfile.ZipFile(file) as archive:
            for name in archive.namelist():
                if ".data/platlib/" in name or ".data/purelib/" in name:
                    raise ValueError(f"Wheel layout needs review: {filename}")
            archive.extractall(PACKAGES)
        marker.touch()
        file.unlink()


def setup():
    ready = ROOT / "ready.txt"
    if ready.exists() and ready.read_text() == digest(LOCK):
        return
    print("First launch downloads 182 MB from PyPI and GitHub. Keep this window open.")
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(install, json.loads(LOCK.read_text())))
    ready.write_text(digest(LOCK))
    print("Setup complete. You can now use Stillroom offline.")


if __name__ == "__main__":
    try:
        setup()
    except Exception as error:
        print("Setup paused.", error, file=sys.stderr)
        print("Check your connection and free space, then reopen Start Stillroom.")
        sys.exit(1)
