"""Run the existing portable installation with a separate local user, queue and outputs."""

import subprocess
from settings import PORTABLE, ROOT, RUNTIME, COMFY

if __name__ == "__main__":
    user = RUNTIME / "comfy-user"
    user.mkdir(exist_ok=True)
    import shutil

    shutil.copytree(
        ROOT / "workflows" / "editor",
        user / "default" / "workflows" / "Stillroom",
        dirs_exist_ok=True,
    )
    cmd = [
        str(PORTABLE / "python_embeded" / "python.exe"),
        "-s",
        str(COMFY / "main.py"),
        "--listen",
        "127.0.0.1",
        "--port",
        "8191",
        "--cpu",
        "--user-directory",
        str(user),
        "--temp-directory",
        str(RUNTIME / "comfy-temp"),
        "--output-directory",
        str(RUNTIME / "comfy-output"),
        "--disable-all-custom-nodes",
        "--whitelist-custom-nodes",
        "stillroom_reader",
    ]
    raise SystemExit(subprocess.call(cmd, cwd=PORTABLE))
