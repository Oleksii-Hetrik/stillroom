from pathlib import Path
from engine import gpu
from time import perf_counter
import json

start = perf_counter()
items = [
    dict(kind="code", text=Path("examples/threshold.py").read_text()),
    dict(kind="image", image=str(Path("examples/temperature.png").resolve())),
    dict(kind="ocr", image=str(Path("examples/temperature.png").resolve())),
]
res = gpu(dict(op="interpret", items=items))
print(res, perf_counter() - start)
Path(".runtime/vision-check.json").write_text(json.dumps(res), encoding="utf8")
