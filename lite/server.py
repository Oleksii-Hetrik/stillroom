"""Isolated Windows edition. No ComfyUI calls or model workers."""
import sys
import threading
import webbrowser
import urllib.request
import uvicorn
from app import app

URL = "http://127.0.0.1:8766/"


class Reader(uvicorn.Server):
    async def startup(self, sockets=None):
        await super().startup(sockets=sockets)
        if self.started and "--no-browser" not in sys.argv:
            threading.Thread(target=webbrowser.open, args=(URL,), daemon=True).start()


if __name__ == "__main__":
    print("Open", URL, "if the browser does not open automatically.", flush=True)
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(URL, timeout=1) as page:
            if b"<title>Stillroom Lite" in page.read(512):
                if "--no-browser" not in sys.argv:
                    webbrowser.open(URL)
                sys.exit(0)
    except OSError:
        pass
    Reader(uvicorn.Config(app, host="127.0.0.1", port=8766, access_log=False)).run()
