"""Stillroom bridge. All model dependencies stay in the reader's environments."""

import json, tempfile, subprocess, wave, os
from pathlib import Path
import torch
import numpy as np
from PIL import Image

ROOT = Path(
    (Path(__file__).parent / "workspace.txt").read_text(encoding="utf-8-sig").strip()
)


def run(job, image=None):
    with tempfile.TemporaryDirectory(prefix="stillroom-") as name:
        wd = Path(name)
        (wd / "in.json").write_text(json.dumps(job), encoding="utf8")
        if image is not None:
            if image.shape[0] != 1:
                raise ValueError("Select one image at a time")
            Image.fromarray(
                (image[0].cpu().numpy().clip(0, 1) * 255).astype(np.uint8)
            ).save(wd / "source.png")
        p = subprocess.run(
            [
                str(ROOT / ".venv" / "Scripts" / "python.exe"),
                str(ROOT / "bridge.py"),
                name,
            ],
            cwd=ROOT,
            capture_output=True,
            timeout=720,
            creationflags=subprocess.CREATE_NO_WINDOW,
            env={**os.environ, "PYTHONUTF8": "1"},
        )
        if p.returncode:
            raise RuntimeError(p.stderr.decode("utf8", "replace")[-1600:])
        if job["op"] != "voice":
            return ((wd / "out.txt").read_text(encoding="utf8"),)
        with wave.open(str(wd / "out.wav"), "rb") as f:
            data = (
                np.frombuffer(f.readframes(f.getnframes()), dtype="<i2").astype(
                    "float32"
                )
                / 32768
            )
            audio = torch.from_numpy(
                data.reshape(-1, f.getnchannels()).T.copy()
            ).unsqueeze(0)
            return ({"waveform": audio, "sample_rate": f.getframerate()},)


class Prepare:
    CATEGORY = "Stillroom"
    FUNCTION = "process"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("script",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "source": ("STRING", {"multiline": True, "dynamicPrompts": False}),
                "mode": (["auto", "mixed", "code", "table", "explain", "script"],),
                "describe_links": ("BOOLEAN", {"default": False}),
            }
        }

    def process(self, source, mode, describe_links):
        return run(dict(op="prepare", text=source, mode=mode, describe=describe_links))


class See:
    CATEGORY = "Stillroom"
    FUNCTION = "process"
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("script",)

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",), "mode": (["image", "ocr"],)}}

    def process(self, image, mode):
        return run(dict(op="image", mode=mode), image)


class Speak:
    CATEGORY = "Stillroom"
    FUNCTION = "speak"
    RETURN_TYPES = ("AUDIO",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "script": ("STRING", {"forceInput": True}),
                "engine": (["Kokoro", "VoiceDesign"],),
                "voice": (["Velvet", "Scout", "Major", "Atlas", "Piper"],),
                "tone": (["Soft", "Natural", "Focused"],),
            }
        }

    def speak(self, script, voice, tone, engine):
        return run(dict(op="voice", text=script, voice=voice, tone=tone, engine=engine))


NODE_CLASS_MAPPINGS = {
    "StillroomPrepare": Prepare,
    "StillroomImage": See,
    "StillroomSpeak": Speak,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "StillroomPrepare": "01  /  Prepare narration",
    "StillroomImage": "01  /  Read image",
    "StillroomSpeak": "02  /  English voice",
}
