"""Produce a reproducible macOS starter ZIP on any development host."""

import shutil
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from build import BASE, copy_reader, sha

NAME = "Stillroom-Lite-0.1.0-alpha.2-macOS-Portable-Prototype.zip"
MAC = Path("lite/mac")


def build():
    BASE.mkdir(exist_ok=True)
    dest = BASE / NAME
    with tempfile.TemporaryDirectory(dir=BASE) as folder:
        root = Path(folder) / "Stillroom Lite"
        support = root / "support"
        support.mkdir(parents=True)
        copy_reader(support)
        for file in ("server.py", "comfy_client.py", "setup_lite.py"):
            shutil.copyfile(Path("lite") / file, support / file)
        for file in ("arm64.json", "x86_64.json", "start_mac.py"):
            shutil.copyfile(MAC / file, support / file)
        for file in ("Start Stillroom.command", "READ ME FIRST.txt", "NOTICES.txt"):
            shutil.copyfile(MAC / file, root / file)
        # All files in the allowlist are text. Set Unix modes even on Windows.
        with ZipFile(dest, "w") as archive:
            for file in sorted(root.rglob("*"), key=lambda f: f.as_posix()):
                if file.is_file():
                    info = ZipInfo(
                        file.relative_to(folder).as_posix(), (2026, 12, 17, 0, 0, 0)
                    )
                    info.create_system = 3
                    info.external_attr = (
                        0o100755 if file.suffix == ".command" else 0o100644
                    ) << 16
                    archive.writestr(info, file.read_bytes().replace(b"\r\n", b"\n"))
    dest.with_suffix(".zip.sha256").write_text(
        f"{sha(dest)}  {NAME}\n", encoding="ascii", newline="\n"
    )
    print(sha(dest), dest, dest.stat().st_size)


if __name__ == "__main__":
    build()
