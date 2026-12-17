"""Verify local weights, or fetch only missing pinned model files. Python 3.12 stdlib."""

import argparse, hashlib, json, subprocess
from pathlib import Path
from settings import MODELS

tts = MODELS / "tts" / "Kokoro-82M"
base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
assets = [
    (tts / name, base + name, digest)
    for name, digest in {
        "kokoro-v1.0.onnx": "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
        "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
    }.items()
]


def hf(folder, model, revision, names, hashes):
    for name in names.split():
        assets.append(
            (
                MODELS / folder / model / name,
                f"https://huggingface.co/Qwen/{model}/resolve/{revision}/{name}",
                hashes.get(name),
            )
        )


hf(
    "LLM",
    "Qwen3-VL-2B-Instruct",
    "89644892e4d85e24eaac8bacfd4f463576704203",
    "chat_template.json config.json generation_config.json merges.txt preprocessor_config.json tokenizer.json tokenizer_config.json video_preprocessor_config.json vocab.json model.safetensors",
    {
        "model.safetensors": "7de1838c87a5349b016c26a1c3f7d2bc400a3d485f95ef39a7059ffd734977a0"
    },
)
hf(
    "tts",
    "Qwen3-TTS-12Hz-1.7B-VoiceDesign",
    "5ecdb67327fd37bb2e042aab12ff7391903235d3",
    "config.json generation_config.json merges.txt model.safetensors preprocessor_config.json speech_tokenizer/config.json speech_tokenizer/configuration.json speech_tokenizer/model.safetensors speech_tokenizer/preprocessor_config.json tokenizer_config.json vocab.json",
    {
        "model.safetensors": "391e8db219f292c515297cdceeb43e4eae67cdde35fa57e79a6a8a532fca0522",
        "speech_tokenizer/model.safetensors": "836b7b357f5ea43e889936a3709af68dfe3751881acefe4ecf0dbd30ba571258",
    },
)


def check(path, digest):
    if not path.is_file() or path.stat().st_size == 0:
        raise FileNotFoundError(path)
    if digest:
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise ValueError("Unexpected SHA256 for " + str(path))
    elif ".json" in path.name:
        json.loads(path.read_text(encoding="utf8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    for dest, url, digest in assets:
        if not dest.exists() and args.download:
            dest.parent.mkdir(parents=True, exist_ok=True)
            part = dest.with_name(dest.name + ".part")
            subprocess.run(
                ["curl.exe", "-fL", "--retry", "3", "-o", str(part), url], check=True
            )
            check(part, digest)
            part.rename(dest)
        check(dest, digest)
    print(
        len(assets), "files available. All five binary weight and voice hashes match."
    )
