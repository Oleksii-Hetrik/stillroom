"""Local-only reader and speech API."""

import io, threading, webbrowser, sys
from fastapi import FastAPI, UploadFile, Form, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
import soundfile as sf
from engine import render
from prepare import prepare
from settings import ROOT
from comfy_client import speech

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
app.mount("/ui", StaticFiles(directory=ROOT / "ui"), name="ui")


@app.middleware("http")
async def local(request: Request, call_next):
    origin = request.headers.get("origin")
    if (
        request.method == "POST"
        and origin
        and origin != str(request.base_url).rstrip("/")
    ):
        return Response(status_code=403)
    if int(request.headers.get("content-length", "0")) > 21 * 1024 * 1024:
        return JSONResponse({"detail": "File exceeds 20 MB."}, 413)
    result = await call_next(request)
    result.headers["Cache-Control"] = "no-store"
    result.headers["X-Content-Type-Options"] = "nosniff"
    result.headers["Content-Security-Policy"] = (
        "default-src 'self'; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    )
    return result


@app.get("/")
def home():
    return FileResponse(ROOT / "ui/index.html")


@app.get("/example/{num}")
def example(num: int):
    files = ["field-notes.md", "threshold.py", "results.csv", "temperature.png"]
    if num not in range(len(files)):
        return Response(status_code=404)
    return FileResponse(ROOT / "examples" / files[num])


@app.get("/review/{num}")
def review(num: int):
    matches = list((ROOT / "review").glob(f"{num:02d} *.flac"))
    if not matches:
        return Response(status_code=404)
    return FileResponse(matches[0], media_type="audio/flac")


@app.post("/prepare")
def preprocess(
    text: str = Form(""),
    mode: str = Form("auto"),
    describe: bool = Form(False),
    file: UploadFile | None = None,
):
    try:
        data = file.file.read(20 * 1024 * 1024 + 1) if file else None
        if data is not None and len(data) > 20 * 1024 * 1024:
            raise ValueError("File exceeds 20 MB.")
        return prepare(text, mode, describe, file.filename if file else "", data)
    except Exception as exc:
        return JSONResponse(
            {"detail": str(exc)[-500:] or "Unable to process this file."}, 400
        )


class Take(BaseModel):
    text: str = Field(min_length=1, max_length=480)
    voice: str
    tone: str
    engine: str
    comfy: bool = False


@app.post("/speak")
def speak(take: Take):
    try:
        if take.comfy:
            data, rate = speech(take.text, take.voice, take.tone, take.engine)
            buf = io.BytesIO()
            sf.write(buf, data, rate, format="WAV")
            return Response(buf.getvalue(), media_type="audio/wav")
        return FileResponse(
            render(take.text, take.voice, take.tone, take.engine),
            media_type="audio/wav",
        )
    except Exception as exc:
        msg = str(exc)[-500:]
        if take.comfy:
            msg = "Check the reader ComfyUI server on port 8191. " + msg
        return JSONResponse({"detail": msg}, 400)


if __name__ == "__main__":
    import uvicorn

    if "--open" in sys.argv:
        import httpx

        try:
            response = httpx.get("http://127.0.0.1:8765/", timeout=1, trust_env=False)
            if "<title>Stillroom" in response.text:
                webbrowser.open("http://127.0.0.1:8765")
                raise SystemExit(0)
        except httpx.HTTPError:
            pass
        threading.Timer(1.4, lambda: webbrowser.open("http://127.0.0.1:8765")).start()
    uvicorn.run(app, host="127.0.0.1", port=8765, access_log=False)
