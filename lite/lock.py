"""Refresh trusted Windows wheel hashes from PyPI, then review the lock diff."""

import concurrent.futures
import json
import subprocess
from pathlib import Path
from packaging.tags import sys_tags
from packaging.utils import parse_wheel_filename

tags = {tag: n for n, tag in enumerate(sys_tags())}
skip = "playwright pytest pluggy greenlet iniconfig pygments".split()


def wheel(spec):
    name, version = spec.split("==")
    response = subprocess.check_output(
        [
            "curl.exe",
            "-fsSL",
            "--retry",
            "2",
            f"https://pypi.org/pypi/{name}/{version}/json",
        ]
    )
    matches = []
    for item in json.loads(response)["urls"]:
        if not item["filename"].endswith(".whl") or item["yanked"]:
            continue
        compatible = parse_wheel_filename(item["filename"])[3] & tags.keys()
        if compatible:
            matches.append(
                (
                    min(tags[tag] for tag in compatible),
                    item["url"],
                    item["digests"]["sha256"],
                    item["size"],
                )
            )
    if not matches:
        raise ValueError(spec)
    _, url, digest, size = min(matches)
    assert url.startswith("https://files.pythonhosted.org/")
    return dict(name=name, version=version, url=url, sha256=digest, size=size)


if __name__ == "__main__":
    specs = [
        s
        for s in Path("requirements.lock").read_text().splitlines()
        if s and s.split("==")[0] not in skip
    ]
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        wheels = list(pool.map(wheel, specs))
    base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
    files = wheels + [
        dict(
            name="kokoro-v1.0.int8.onnx",
            url=base + "kokoro-v1.0.int8.onnx",
            sha256="6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
            size=92361271,
        ),
        dict(
            name="voices-v1.0.bin",
            url=base + "voices-v1.0.bin",
            sha256="bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
            size=28214398,
        ),
    ]
    Path("lite/files.json").write_text(json.dumps(files, indent=2) + "\n")
    print(len(files), sum(f["size"] for f in files))
