// Dedicated speech worker. Only fixed assets from voices.json may be downloaded.
const manifest = fetch("./voices.json").then((r) => r.json());
const storage = self.caches;
const base = new URL("./voice-data/", location.href);
const key = (file) => new URL(file.sha, base).href;
let model;
const notify = (data) => self.postMessage(data);

async function assets(download) {
  const files = await manifest;
  if (!storage)
    throw Error("Browser storage unavailable. Try a regular Safari window.");
  const cache = await storage.open("stillroom-web-kokoro-1");
  const present = new Set((await cache.keys()).map((k) => k.url));
  let done = 0;
  for (const file of files) {
    if (!present.has(key(file))) {
      if (!download) return false;
      notify({ progress: done, name: file.name });
      const response = await fetch(file.url, {
        credentials: "omit",
        referrerPolicy: "no-referrer",
      });
      if (!response.ok) throw Error("Could not download " + file.name);
      // Bound the download and report progress for the large model.
      const bytes = new Uint8Array(file.size);
      let offset = 0;
      const reader = response.body.getReader();
      while (true) {
        const { done: finished, value } = await reader.read();
        if (finished) break;
        bytes.set(value, offset);
        offset += value.byteLength;
        if (file.size > 1000000) notify({ progress: done + offset });
      }
      if (offset !== file.size)
        throw Error("Incomplete download for " + file.name);
      const buffer = bytes.buffer;
      const hash = new Uint8Array(
        await crypto.subtle.digest("SHA-256", buffer),
      );
      if (
        Array.from(hash, (b) => b.toString(16).padStart(2, "0")).join("") !==
        file.sha
      )
        throw Error("File verification failed for " + file.name);
      const type = file.name.endsWith(".wasm")
        ? "application/wasm"
        : file.name.endsWith(".js")
          ? "text/javascript"
          : "application/octet-stream";
      await cache.put(
        key(file),
        new Response(buffer, {
          headers: {
            "Content-Type": type,
            "Content-Length": buffer.byteLength,
          },
        }),
      );
    }
    done += file.size;
  }
  return true;
}

async function start() {
  const files = await manifest;
  const cache = await storage.open("stillroom-web-kokoro-1");
  // Transformers and Kokoro have their own remote paths and caches. Map these
  // requests to our pinned local files and avoid duplicating a 92 MB model.
  Object.defineProperty(self, "caches", {
    value: {
      open: async () => ({
        match: async () => undefined,
        put: async () => {},
      }),
    },
  });
  self.fetch = async (input) => {
    const name = (input.url || String(input)).split("/").pop();
    const file = files.find((f) => f.name === name);
    if (!file) return new Response("", { status: 404 });
    const response = await cache.match(key(file));
    if (!response)
      throw Error("Voice files are missing. Please download again.");
    return response;
  };
  const script = await (await self.fetch("kokoro.web.js")).blob();
  const url = URL.createObjectURL(script);
  try {
    const { KokoroTTS, env } = await import(url);
    env.wasmPaths = {
      wasm: new URL("ort-wasm-simd-threaded.jsep.wasm", base).href,
    };
    return await KokoroTTS.from_pretrained(
      "onnx-community/Kokoro-82M-v1.0-ONNX",
      { dtype: "q8", device: "wasm" },
    );
  } finally {
    URL.revokeObjectURL(url);
  }
}

let queue = Promise.resolve();
self.onmessage = ({ data }) => {
  queue = queue
    .then(async () => {
      const { action, id, text, voice, speed } = data;
      if (action === "check" || action === "download") {
        const installed = await assets(action === "download");
        notify({ id, installed });
      } else {
        model ??= await start();
        const result = await model.generate(text, { voice, speed });
        const pcm = result.audio;
        if (!pcm.length || !pcm.every(Number.isFinite))
          throw Error("No usable audio returned.");
        self.postMessage({ id, pcm }, [pcm.buffer]);
      }
    })
    .catch((e) => {
      console.error(e);
      notify({ id: data.id, error: e.message || String(e) });
    });
};
