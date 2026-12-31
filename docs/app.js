import { readFile } from "./documents.js";
import { prepare } from "./parser.js";
const $ = (id) => document.getElementById(id);
const status = (msg, err = false) => {
  $("status").textContent = msg;
  $("status").classList.toggle("error", err);
};
const hint = (msg) => ($("hint").textContent = msg);
const voices = {
  af_heart: "Velvet · warm",
  am_fenrir: "Scout · casual",
  am_onyx: "Major · firm",
  bm_george: "Atlas · British",
  af_bella: "Piper · bright",
};
const local = () => Boolean(voices[$("voice").value]);
const speed = () => Number($("speed").value);
const pace = () => ({ Soft: 0.87, Natural: 1, Focused: 1.08 })[tone];
const level = () => (tone === "Soft" ? 0.76 : 1);
const synth = window.speechSynthesis;
let tone = "Soft",
  lines = [],
  index = 0,
  playing = false,
  paused = false,
  editing = false,
  finished = false;
let context,
  node,
  offset = 0,
  started = 0,
  rate = 1,
  token = 0,
  generation = 0,
  utterance = null;
let worker,
  id = 0,
  installed = false,
  downloading = false,
  exporting = false;
const pending = new Map(),
  clips = new Map();
const remember = (name, value) => {
  try {
    localStorage.setItem("stillroom." + name, value);
  } catch {}
};
const recall = (name) => {
  try {
    return localStorage.getItem("stillroom." + name);
  } catch {
    return null;
  }
};

function dispose() {
  worker?.terminate();
  worker = null;
  for (const entry of pending.values()) entry.reject(Error("Speech stopped."));
  pending.clear();
  clips.clear();
}
function request(options) {
  if (!worker) {
    worker = new Worker("./voice.js", { type: "module" });
    worker.onerror = () => {
      dispose();
      hint("Cannot start voice engine. Reopen online or use a device voice.");
    };
    worker.onmessage = ({ data }) => {
      if ("progress" in data) {
        $("progress").value = data.progress;
        hint(
          "Saving voices · " + Math.floor(data.progress / 1e6) + " of 119 MB",
        );
        return;
      }
      const job = pending.get(data.id);
      if (!job) return;
      pending.delete(data.id);
      if (data.error) job.reject(Error(data.error));
      else job.resolve(data);
    };
  }
  return new Promise((resolve, reject) => {
    pending.set(++id, { resolve, reject });
    worker.postMessage({ ...options, id });
  });
}
function deviceVoices() {
  return (synth?.getVoices() || []).filter(
    (v) => v.localService && /^en\b/i.test(v.lang),
  );
}
function populate() {
  const selected = $("voice").value || recall("voice");
  const devices = deviceVoices();
  $("voice").replaceChildren();
  if (installed)
    for (const [v, label] of Object.entries(voices))
      $("voice").add(new Option(label, v));
  for (const v of devices)
    $("voice").add(
      new Option(
        v.name.replace(/^Microsoft /, "").split(" - ")[0] + " · " + v.lang,
        "device:" + v.voiceURI,
      ),
    );
  if (!devices.length && !installed)
    $("voice").add(new Option("Choose Kokoro below", ""));
  if (Array.from($("voice").options).some((o) => o.value === selected))
    $("voice").value = selected;
  indicate();
}
function voiceUI() {
  $("get").hidden = installed;
  $("remove").hidden = !installed;
  $("get").disabled = downloading;
  $("progress").hidden = !downloading;
  if (!downloading && !$("voice").value)
    return hint("No local English voice found. Download Kokoro to listen.");
  if (!downloading)
    hint(
      local()
        ? "Kokoro · 5 voices saved on this device."
        : "Device voice · sentence navigation. Kokoro adds timeline seeking and WAV export.",
    );
}
function indicate() {
  $("play").textContent = playing ? "Ⅱ" : "▶";
  $("play").setAttribute("aria-label", playing ? "Pause" : "Play");
  $("meta").textContent =
    lines.join(" ").split(/\s+/).length +
    " words · " +
    ($("voice").selectedOptions[0]?.text.split(" · ")[0] || "Device") +
    " · " +
    tone;
  $("position").textContent = "Sentence " + (index + 1) + " of " + lines.length;
  $("export").hidden = !local();
  $("seek").hidden = !local();
  $("clock").hidden = !local();
  Array.from($("lines").children).forEach((el, k) =>
    el.setAttribute("aria-current", String(k === index)),
  );
  updateTime();
}
function position() {
  return offset + (node ? (context.currentTime - started) * rate : 0);
}
function format(t) {
  return Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
}
function updateTime() {
  const duration = (clips.get(index)?.pcm?.length || 0) / 24000;
  const time = Math.max(0, Math.min(position(), duration));
  $("seek").disabled = !duration || editing;
  $("seek").value = duration ? (time * 1000) / duration : 0;
  $("clock").textContent = format(time) + " / " + format(duration);
}
setInterval(() => {
  if (node) updateTime();
}, 200);
function halt(keep = false) {
  token++;
  if (node) {
    if (keep) offset = position();
    node.onended = null;
    node.stop();
    node.disconnect();
    node = null;
  }
  if (utterance) {
    if (keep) {
      synth.pause();
      paused = true;
    } else {
      utterance.onend = utterance.onerror = null;
      synth.cancel();
      utterance = null;
      paused = false;
    }
  }
  if (!keep) offset = 0;
  playing = false;
}
function reset() {
  halt();
  clips.clear();
  generation++;
  finished = false;
  if (pending.size && !downloading) dispose();
  indicate();
}
function clip(i) {
  if (!clips.has(i)) {
    const task = request({
      text: lines[i],
      voice: $("voice").value,
      speed: pace(),
    }).then(({ pcm }) => {
      task.pcm = pcm;
      return pcm;
    });
    clips.set(i, task);
    task.catch(() => {
      if (clips.get(i) === task) clips.delete(i);
    });
  }
  return clips.get(i);
}
function advance() {
  utterance = null;
  node = null;
  offset = 0;
  if (index + 1 < lines.length) go(index + 1);
  else {
    playing = false;
    finished = true;
    indicate();
    status("Finished · tap Play to restart");
  }
}
function spoken() {
  if (paused && utterance) {
    synth.resume();
    paused = false;
    return;
  }
  const voice =
    deviceVoices().find((v) => "device:" + v.voiceURI === $("voice").value) ||
    deviceVoices()[0];
  if (!voice)
    throw Error(
      "No local English voice found. Download Kokoro under Narrator.",
    );
  const u = new SpeechSynthesisUtterance(lines[index]);
  u.lang = voice.lang;
  u.voice = voice;
  u.rate = pace() * speed();
  u.volume = level();
  utterance = u;
  u.onend = () => {
    if (u === utterance && playing) advance();
  };
  u.onerror = () => {
    if (u === utterance) {
      halt();
      indicate();
      status("Device voice unavailable. Try Kokoro.", true);
    }
  };
  synth.resume();
  synth.speak(u);
}
async function go(i, play = true, keep = false) {
  if (editing || exporting) return;
  if (!keep) halt();
  index = Math.max(0, Math.min(lines.length - 1, i));
  const guard = ++token;
  playing = play;
  finished = false;
  indicate();
  const list = $("lines"),
    el = list.children[index];
  if (el) {
    const bounds = list.getBoundingClientRect(),
      box = el.getBoundingClientRect();
    if (box.top < bounds.top || box.bottom > bounds.bottom)
      list.scrollTop += box.top - bounds.top - bounds.height * 0.25;
  }
  if (!play) {
    status("Paused · tap Play");
    return;
  }
  try {
    if (local()) {
      if (!window.AudioContext)
        throw Error(
          "Playback unavailable here. Use Save WAV or open in Safari.",
        );
      context ??= new AudioContext();
      status("Preparing speech on this device…");
      const [, pcm] = await Promise.all([context.resume(), clip(index)]);
      if (guard !== token) return;
      const buffer = context.createBuffer(1, pcm.length, 24000);
      buffer.copyToChannel(pcm, 0);
      node = context.createBufferSource();
      node.buffer = buffer;
      const volume = context.createGain();
      volume.gain.value = level();
      node.connect(volume).connect(context.destination);
      rate = speed();
      node.playbackRate.value = rate;
      node.onended = () => {
        if (guard === token && playing) advance();
      };
      started = context.currentTime;
      if (offset >= buffer.duration) offset = 0;
      node.start(0, offset);
      if (index + 1 < lines.length) clip(index + 1).catch(() => {});
      for (const k of clips.keys())
        if (Math.abs(k - index) > 2) clips.delete(k);
    } else spoken();
    status("Playing · tap any sentence to jump");
  } catch (e) {
    if (guard !== token) return;
    halt();
    indicate();
    status(e.message, true);
    if (local() && /missing/i.test(e.message)) {
      dispose();
      installed = false;
      populate();
      voiceUI();
    }
  }
}
$("play").onclick = () => {
  if (playing) {
    halt(true);
    indicate();
    status("Paused");
  } else go(finished ? 0 : index, true, !finished);
};
$("prev").onclick = () => go(index - 1, playing);
$("next").onclick = () => go(index + 1, playing);
$("seek").oninput = () => {
  const playingNow = playing;
  halt();
  offset =
    ((Number($("seek").value) / 1000) * (clips.get(index)?.pcm?.length || 0)) /
    24000;
  go(index, playingNow, true);
};
$("speed").onchange = () => {
  if (node) {
    offset = position();
    started = context.currentTime;
    rate = speed();
    node.playbackRate.value = rate;
  } else if (utterance) go(index, playing);
};
$("voice").onchange = () => {
  reset();
  remember("voice", $("voice").value);
  voiceUI();
  status("Voice changed · tap Play");
};
for (const btn of $("tones").children)
  btn.onclick = () => {
    tone = btn.textContent;
    for (const b of $("tones").children)
      b.setAttribute("aria-pressed", String(b === btn));
    reset();
    status("Tone changed · tap Play");
  };
$("get").onclick = async () => {
  downloading = true;
  voiceUI();
  hint("Starting voice download…");
  try {
    await request({ action: "download" });
    installed = true;
    reset();
    populate();
    $("voice").value = "af_heart";
    $("voice").onchange();
    downloading = false;
    voiceUI();
    status("Five voices ready · tap Play");
  } catch (e) {
    downloading = false;
    voiceUI();
    hint("Setup paused. Check storage and internet, then retry. " + e.message);
  }
};
$("remove").onclick = async () => {
  if (!confirm("Remove the five downloaded Kokoro voices and model?")) return;
  reset();
  dispose();
  await caches.delete("stillroom-web-kokoro-1");
  installed = false;
  populate();
  voiceUI();
  $("gallery").close();
  status("Kokoro files removed");
};

const notes =
  "Take a slow breath.\nWe can go through this one sentence at a time.\nTap a sentence to hear it again, or use the arrows to move through your notes.";
const table =
  "Here’s how the two study sessions went.\nSession\tDuration\tQuestions solved\nMorning\t25 minutes\t8\nEvening\t20 minutes\t6\nWhich session felt more comfortable?";
function edit(value) {
  editing = value;
  $("editor").hidden = !value;
  $("lines").hidden = value;
  $("cancel").hidden = !value;
  $("edit").textContent = value ? "Apply changes" : "Edit script";
  for (const id of [
    "play",
    "prev",
    "next",
    "export",
    "prepare",
    "file",
    "open",
    "clear",
    "table",
    "notes",
  ])
    $(id).disabled = value;
}
function show(title = "Reading session", scroll = false) {
  try {
    const result = prepare(
      editing ? $("editor").value : $("source").value,
      editing ? "script" : $("mode").value,
      $("describe").checked,
    );
    reset();
    edit(false);
    lines = result;
    index = 0;
    $("issue").hidden = true;
    $("title").textContent = title;
    $("lines").replaceChildren(
      ...lines.map((text, i) => {
        const el = document.createElement("button");
        el.textContent = text;
        el.onclick = () => go(i);
        return el;
      }),
    );
    $("lines").scrollTop = 0;
    indicate();
    status("Ready · tap Play or a sentence");
    if (scroll && innerWidth <= 680)
      document.querySelector("article").scrollIntoView();
  } catch (e) {
    if (!editing) {
      $("issue").hidden = false;
      $("issue").textContent = e.message;
    }
    status(e.message, true);
  }
}
$("edit").onclick = () => {
  if (editing) return show($("title").textContent);
  halt();
  edit(true);
  indicate();
  $("editor").value = lines.join("\n");
  $("editor").focus();
  status("Edit the words you will hear");
};
$("cancel").onclick = () => {
  edit(false);
  indicate();
  status("Changes discarded");
};
$("prepare").onclick = () => show("Reading session", true);
$("open").onclick = () => $("file").click();
$("file").onchange = async () => {
  const f = $("file").files[0];
  if (!f) return;
  $("file").value = "";
  $("open").disabled = true;
  $("issue").hidden = false;
  $("issue").textContent = "Opening on this device…";
  try {
    const text = await readFile(f);
    if (text.length > 60000) throw Error("Choose up to 60,000 characters.");
    if (editing) return;
    $("source").value = text;
    $("mode").value = /\.(csv|tsv)$/i.test(f.name) ? "table" : "mixed";
    show(f.name, true);
  } catch (e) {
    $("issue").textContent = "Could not read the file. " + e.message;
  } finally {
    $("open").disabled = editing;
  }
};
$("clear").onclick = () => {
  $("source").value = "";
  $("source").focus();
  $("issue").hidden = true;
};
$("notes").onclick = () => {
  $("source").value = notes;
  $("mode").value = "mixed";
  show("The quiet hour", true);
};
$("table").onclick = () => {
  $("source").value = table;
  $("mode").value = "mixed";
  show("Study sessions", true);
};
$("close").onclick = () => $("gallery").close();
$("samples").onclick = () => $("gallery").showModal();

function wav(samples) {
  const n = samples.length * 2;
  const bytes = new ArrayBuffer(44 + n),
    v = new DataView(bytes);
  const word = (i, s) =>
    Array.from(s).forEach((c, j) => v.setUint8(i + j, c.charCodeAt(0)));
  word(0, "RIFF");
  word(8, "WAVEfmt ");
  word(36, "data");
  for (const [i, x] of [
    [4, n + 36],
    [16, 16],
    [24, 24000],
    [28, 48000],
    [40, n],
  ])
    v.setUint32(i, x, true);
  for (const [i, x] of [
    [20, 1],
    [22, 1],
    [32, 2],
    [34, 16],
  ])
    v.setUint16(i, x, true);
  samples.forEach((s, i) =>
    v.setInt16(
      44 + 2 * i,
      Math.max(-1, Math.min(1, s * level())) * 32767,
      true,
    ),
  );
  return new Blob([bytes], { type: "audio/wav" });
}
$("export").onclick = async () => {
  if (exporting) {
    generation++;
    return;
  }
  if (lines.length > 60)
    return status("Export up to 60 sentences at once.", true);
  halt();
  indicate();
  const version = generation;
  exporting = true;
  $("export").textContent = "Cancel export";
  try {
    const parts = [];
    let total = 0;
    for (let i = 0; i < lines.length; i++) {
      status("Rendering " + (i + 1) + " of " + lines.length + "…");
      const samples = await clip(i);
      if (version !== generation) throw Error("Export stopped.");
      parts.push(samples);
      total += samples.length;
      clips.delete(i);
      if (total > 24000 * 240)
        throw Error("Choose a passage shorter than four minutes.");
    }
    const audio = new Float32Array(total);
    let start = 0;
    for (const part of parts) {
      audio.set(part, start);
      start += part.length;
    }
    const link = document.createElement("a");
    link.href = URL.createObjectURL(wav(audio));
    link.download = "Stillroom.wav";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
    status("WAV ready · original playback speed");
  } catch (e) {
    status(e.message, true);
  } finally {
    exporting = false;
    $("export").textContent = "Save WAV ↓";
    indicate();
  }
};
// Keep the user's plain text. Recover tabs only where a clipboard table
// supplies the same visible rows, even if the source app flattened its columns.
$("source").addEventListener("paste", (event) => {
  if (!["auto", "mixed"].includes($("mode").value)) return;
  const data = event.clipboardData;
  const text = data?.getData("text/plain");
  const html = data?.getData("text/html");
  if (
    !text ||
    text.length > 60000 ||
    !html ||
    html.length > 2000000 ||
    !/<table\b/i.test(html)
  )
    return;
  const template = document.createElement("template");
  template.innerHTML = html;
  const normalize = (s) => s.trim().replace(/\s+/g, " ");
  const lines = text.split(/\r\n?|\n/);
  const normalized = lines.map(normalize);
  let cursor = 0,
    changed = false;
  for (const table of template.content.querySelectorAll("table")) {
    if (table.querySelector("table, [rowspan], [colspan]")) continue;
    const rows = Array.from(table.rows, (tr) =>
      Array.from(tr.cells, (cell) => normalize(cell.textContent)),
    );
    if (
      rows.length < 2 ||
      rows[0].length < 2 ||
      rows.some((row) => row.length !== rows[0].length)
    )
      continue;
    const labels = rows.map((row) => normalize(row.join(" ")));
    const start = normalized.indexOf(labels[0], cursor);
    if (start < 0 || !labels.every((v, i) => normalized[start + i] === v))
      continue;
    for (const [i, row] of rows.entries()) {
      if (!lines[start + i].includes("\t")) {
        lines[start + i] = row.join("\t");
        changed = true;
      }
    }
    cursor = start + rows.length;
  }
  if (changed) {
    event.preventDefault();
    const area = $("source");
    area.setRangeText(
      lines.join("\n"),
      area.selectionStart,
      area.selectionEnd,
      "end",
    );
    area.dispatchEvent(new Event("input", { bubbles: true }));
  }
});

document.addEventListener("visibilitychange", () => {
  if (document.hidden && playing) {
    halt(true);
    indicate();
    status("Paused while away · tap Play");
  }
});
$("source").value = notes;
populate();
show("The quiet hour");
synth?.addEventListener("voiceschanged", () => {
  if (!playing && !paused) {
    populate();
    voiceUI();
  }
});
request({ action: "check" })
  .then((data) => {
    installed = data.installed;
    if (!playing && !paused) {
      populate();
      voiceUI();
    }
  })
  .catch(() =>
    hint("Voice setup unavailable. Check Safari storage and reload."),
  );
$("cacheInfo").textContent =
  "Offline setup is pending. Reopen online if needed.";
if ("serviceWorker" in navigator) {
  navigator.serviceWorker
    .register("./sw.js")
    .then(() => navigator.serviceWorker.ready)
    .then(() => {
      $("offline").textContent = "Web prototype · cached";
      $("cacheInfo").textContent =
        "Reader saved for offline use. Voices are stored separately.";
    })
    .catch(() => {
      $("offline").textContent = "Web prototype · online only";
    });
}
