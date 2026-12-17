"""Fixed command-line bridge called by the local ComfyUI nodes."""

from pathlib import Path
from prepare import prepare
from engine import render
import sys, json, shutil


def dispatch(directory):
    job = json.loads((directory / "in.json").read_text(encoding="utf8"))
    if job["op"] == "voice":
        path = render(job["text"], job["voice"], job["tone"], job["engine"])
        shutil.copyfile(path, directory / "out.wav")
    else:
        kwargs = {}
        if job["op"] == "image":
            kwargs = dict(
                filename="source.png", raw=(directory / "source.png").read_bytes()
            )
        data = prepare(
            job.get("text", ""), job["mode"], job.get("describe", False), **kwargs
        )
        (directory / "out.txt").write_text("\n".join(data["lines"]), encoding="utf8")


if __name__ == "__main__":
    dispatch(Path(sys.argv[1]))
