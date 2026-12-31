"""Refresh Mac-specific native wheels. Run from repo root with packaging installed."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from packaging.tags import mac_platforms, cpython_tags, compatible_tags
import lock


def resolve(arch):
    platforms = list(mac_platforms(version=(15, 0), arch=arch))
    tags = list(cpython_tags((3, 12), abis=["cp312"], platforms=platforms))
    tags.extend(compatible_tags((3, 12), interpreter="cp312", platforms=platforms))
    lock.tags = {tag: i for i, tag in enumerate(tags)}
    base = json.loads(Path("lite/files.json").read_text())
    files = [f for f in base if f["name"] != "colorama" and "win_amd64" not in f["url"]]
    specs = [f["name"] + "==" + f["version"] for f in base if "win_amd64" in f["url"]]
    if arch == "x86_64":
        specs = [s for s in specs if not s.startswith("onnxruntime==")]
        specs.extend(
            [
                "onnxruntime==1.23.2",
                "coloredlogs==15.0.1",
                "humanfriendly==10.0",
                "sympy==1.14.0",
                "mpmath==1.3.0",
            ]
        )
    with ThreadPoolExecutor(5) as pool:
        files.extend(pool.map(lock.wheel, specs))
    assert not any("win32" in f["url"] or "win_amd64" in f["url"] for f in files)
    Path(f"lite/mac/{arch}.json").write_text(json.dumps(files, indent=2) + "\n")
    print(arch, len(files), sum(f["size"] for f in files))


for architecture in ("arm64", "x86_64"):
    resolve(architecture)
