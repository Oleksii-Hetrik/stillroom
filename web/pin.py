"""Pin browser speech files. Run from repository root and review changes."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess, json, hashlib

hf = "https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX/resolve/1939ad2a8e416c0acfeecc08a694d14ef25f2231/"
urls = {
    "kokoro.web.js": "https://cdn.jsdelivr.net/npm/kokoro-js@1.2.1/dist/kokoro.web.js",
    "ort-wasm-simd-threaded.jsep.wasm": "https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.5.1/dist/ort-wasm-simd-threaded.jsep.wasm",
}
for path in [
    "config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "onnx/model_quantized.onnx",
    *[
        "voices/" + v + ".bin"
        for v in ("af_heart", "am_fenrir", "am_onyx", "bm_george", "af_bella")
    ],
]:
    urls[path.split("/")[-1]] = hf + path


def pin(name):
    data = subprocess.check_output(["curl", "-q", "-fsSL", "--retry", "2", urls[name]])
    print(name, len(data))
    return dict(
        name=name, url=urls[name], size=len(data), sha=hashlib.sha256(data).hexdigest()
    )


with ThreadPoolExecutor(4) as pool:
    entries = list(pool.map(pin, urls))
print(sum(item["size"] for item in entries))
Path("docs/voices.json").write_text(json.dumps(entries, indent=2) + "\n")
