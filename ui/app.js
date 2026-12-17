"use strict";
const $ = (id) => document.getElementById(id);
const audio = new Audio();
let lines = [],
  index = 0,
  file = null,
  tone = "Soft",
  active = false,
  epoch = 0,
  generation = 0,
  current = -1;
let clips = new Map(),
  editing = false,
  generated = false,
  sourceEpoch = 0;
const setStatus = (s, error = false) => {
  $("status").textContent = s;
  $("status").className = error ? "error" : "";
};
const clock = (s) =>
  Math.floor(s / 60) + ":" + String(Math.floor(s % 60)).padStart(2, "0");
function updateTime() {
  let duration = audio.duration || 0;
  $("clock").textContent = clock(audio.currentTime) + " / " + clock(duration);
  $("seek").value = duration ? (audio.currentTime / duration) * 1000 : 0;
  $("seek").disabled = !duration;
}
function indicate() {
  $("play").textContent = active ? "Ⅱ" : "▶";
  $("play").setAttribute("aria-label", active ? "Pause" : "Play");
  $("position").textContent = "Sentence " + (index + 1) + " of " + lines.length;
  $("meta").textContent =
    lines.join(" ").trim().split(/\s+/).length +
    " words   ·   " +
    $("voice").value +
    "   ·   " +
    tone +
    (generated ? "   ·   AI interpretation, check the source" : "");
  for (let [i, el] of [...$("lines").children].entries())
    el.setAttribute("aria-current", i === index);
}
function pause() {
  active = false;
  epoch++;
  audio.pause();
  indicate();
}
function reset() {
  pause();
  generation++;
  audio.removeAttribute("src");
  audio.load();
  current = -1;
  for (let task of clips.values())
    task.then((c) => URL.revokeObjectURL(c.url)).catch(() => {});
  clips.clear();
  updateTime();
}
async function checked(response) {
  if (!response.ok) {
    let msg = await response
      .json()
      .catch(() => ({ detail: "The local reader did not respond." }));
    throw Error(
      typeof msg.detail === "string" ? msg.detail : JSON.stringify(msg.detail),
    );
  }
  return response;
}
function clip(i) {
  if (!clips.has(i)) {
    let body = JSON.stringify({
      text: lines[i],
      voice: $("voice").value,
      tone,
      engine: $("engine").value,
      comfy: $("comfy").checked,
    });
    const task = fetch("/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
    })
      .then(checked)
      .then((r) => r.blob())
      .then((blob) => ({ blob, url: URL.createObjectURL(blob) }));
    clips.set(i, task);
    task.catch(() => {
      if (clips.get(i) === task) clips.delete(i);
    });
  }
  return clips.get(i);
}
async function go(i, play = true) {
  if (editing || !lines.length) return;
  const token = ++epoch;
  audio.pause();
  active = play;
  index = Math.max(0, Math.min(i, lines.length - 1));
  if (current !== index) {
    audio.removeAttribute("src");
    audio.load();
    current = -1;
    updateTime();
  }
  indicate();
  let el = $("lines").children[index];
  let box = $("lines").getBoundingClientRect(),
    b = el.getBoundingClientRect();
  if (b.top < box.top || b.bottom > box.bottom)
    $("lines").scrollTop += b.top - box.top - box.height * 0.25;
  if (!play) {
    setStatus("Paused · press Play to continue");
    return;
  }
  try {
    if (current !== index) {
      setStatus(
        $("engine").value === "VoiceDesign"
          ? "Designing voice on GPU… this can take a while."
          : "Preparing audio…",
      );
      let c = await clip(index);
      if (epoch !== token) return;
      audio.src = c.url;
      current = index;
    }
    audio.playbackRate = Number($("speed").value);
    await audio.play();
    if (epoch !== token) return;
    setStatus("Playing · click a sentence to jump");
    if (index + 1 < lines.length) clip(index + 1).catch(() => {});
  } catch (e) {
    if (token === epoch) {
      pause();
      setStatus(e.message, true);
    }
  }
}
audio.ontimeupdate = audio.onloadedmetadata = updateTime;
audio.onended = () => {
  if (!active) return;
  if (index + 1 < lines.length) go(index + 1);
  else {
    pause();
    setStatus("Finished · press Play to start again");
  }
};
$("play").onclick = () => {
  if (active) {
    pause();
    setStatus("Paused");
    return;
  }
  go(audio.ended && index === lines.length - 1 ? 0 : index);
};
$("prev").onclick = () => {
  if (!index) audio.currentTime = 0;
  go(index - 1, active);
};
$("next").onclick = () => go(index + 1, active);
$("seek").oninput = () => {
  if (audio.duration)
    audio.currentTime = (Number($("seek").value) / 1000) * audio.duration;
};
$("speed").onchange = () => (audio.playbackRate = Number($("speed").value));
document.onkeydown = (e) => {
  if (
    $("gallery").open ||
    e.target.matches("input,textarea,select,button") ||
    editing
  )
    return;
  let control = { Space: "play", ArrowLeft: "prev", ArrowRight: "next" }[
    e.code
  ];
  if (control) {
    e.preventDefault();
    $(control).click();
  }
};
function show(data, title) {
  reset();
  index = 0;
  lines = data.lines;
  generated = data.generated;
  $("title").textContent = title;
  $("lines").replaceChildren(
    ...lines.map((text, i) => {
      let el = document.createElement("button");
      el.textContent = text;
      el.onclick = () => {
        if (current === i) audio.currentTime = 0;
        go(i);
      };
      return el;
    }),
  );
  $("lines").scrollTop = 0;
  indicate();
  setStatus("Ready · click a sentence or press Play");
}
function editingMode(value) {
  editing = value;
  $("editor").hidden = !value;
  $("lines").hidden = value;
  $("edit").textContent = value ? "Apply changes" : "Edit script";
  $("cancel").hidden = !value;
  for (let id of ["play", "prev", "next", "export", "prepare"])
    $(id).disabled = value;
}
async function prepare(edit = false) {
  const marker = ++sourceEpoch;
  pause();
  $("prepare").disabled = true;
  $("edit").disabled = true;
  setStatus("Preparing text… analyzing tables, images or code can take a moment.");
  if (!edit && !$("drop").hidden && !file) {
    setStatus("Choose a file first or switch to Paste text.", true);
    $("prepare").disabled = false;
    $("edit").disabled = false;
    return;
  }
  let body = new FormData();
  body.set("mode", edit ? "script" : $("mode").value);
  body.set("describe", $("describe").checked);
  if (!edit && file) body.set("file", file);
  else body.set("text", edit ? $("editor").value : $("source").value);
  try {
    let data = await (
      await checked(await fetch("/prepare", { method: "POST", body }))
    ).json();
    if (marker !== sourceEpoch) return;
    if (edit) data.generated = generated;
    show(
      data,
      edit
        ? $("title").textContent
        : file
          ? file.name.replace(/\.[^.]+$/, "")
          : "Reading session",
    );
    editingMode(false);
    if (innerWidth <= 820)
      document.querySelector("article").scrollIntoView({ behavior: "smooth" });
  } catch (e) {
    setStatus(e.message, true);
  } finally {
    $("prepare").disabled = editing;
    $("edit").disabled = false;
  }
}
$("cancel").onclick = () => {
  editingMode(false);
  setStatus("Changes discarded");
};
$("prepare").onclick = () => prepare();
$("edit").onclick = () => {
  if (editing) {
    prepare(true);
    return;
  }
  pause();
  $("editor").value = lines.join("\n");
  editingMode(true);
  $("editor").focus();
  setStatus("Edit the spoken text, then apply your changes.");
};
function tab(upload) {
  sourceEpoch++;
  $("paste").setAttribute("aria-pressed", !upload);
  $("upload").setAttribute("aria-pressed", upload);
  $("source").hidden = upload;
  $("drop").hidden = !upload;
  if (!upload) {
    file = null;
    $("file").value = "";
    $("filename").textContent = "Choose a file or drop it here";
  }
}
function choose(f) {
  if (f) {
    tab(true);
    file = f;
    $("filename").textContent = f.name;
    if ($("mode").value !== "mixed") $("mode").value = "auto";
  }
}
$("upload").onclick = () => {
  tab(true);
  $("file").click();
};
$("paste").onclick = () => tab(false);

// Keep the user's plain text. Recover tabs only where a clipboard table
// supplies the same visible rows, even if the source app flattened its columns.
$("source").addEventListener("paste", (event) => {
  if (!["auto", "mixed"].includes($("mode").value)) return;
  const data = event.clipboardData;
  const text = data?.getData("text/plain");
  const html = data?.getData("text/html");
  if (!text || text.length > 60000 || !html || html.length > 2000000 ||
      !/<table\b/i.test(html)) return;
  const template = document.createElement("template");
  template.innerHTML = html;
  const normalize = (s) => s.trim().replace(/\s+/g, " ");
  const lines = text.split(/\r\n?|\n/);
  const normalized = lines.map(normalize);
  let cursor = 0, changed = false;
  for (const table of template.content.querySelectorAll("table")) {
    if (table.querySelector("table, [rowspan], [colspan]")) continue;
    const rows = Array.from(table.rows, (tr) =>
      Array.from(tr.cells, (cell) => normalize(cell.textContent)),
    );
    if (rows.length < 2 || rows[0].length < 2 ||
        rows.some((row) => row.length !== rows[0].length)) continue;
    const labels = rows.map((row) => normalize(row.join(" ")));
    const start = normalized.indexOf(labels[0], cursor);
    if (start < 0 || !labels.every((v, i) => normalized[start + i] === v)) continue;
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
    area.setRangeText(lines.join("\n"), area.selectionStart, area.selectionEnd, "end");
    area.dispatchEvent(new Event("input", { bubbles: true }));
  }
});
$("file").onchange = () => choose($("file").files[0]);
document.ondragover = (e) => e.preventDefault();
document.ondrop = (e) => {
  e.preventDefault();
  choose(e.dataTransfer.files[0]);
};
for (let btn of document.querySelectorAll("[data-n]"))
  btn.onclick = async () => {
    let n = Number(btn.dataset.n),
      res = await fetch("/example/" + n);
    if (n === 3) choose(new File([await res.blob()], "temperature.png"));
    else {
      tab(false);
      $("source").value = await res.text();
      $("mode").value = ["auto", "code", "table"][n];
    }
    if (!editing) await prepare();
  };
function preset() {
  reset();
  indicate();
  $("hint").textContent =
    $("engine").value === "VoiceDesign"
      ? "GPU · expressive, slower, voice may vary by sentence."
      : "Tone changes pace and volume. Soft is gentle speech.";
  setStatus("Voice updated · press Play");
}
for (let id of ["voice", "engine", "comfy"]) $(id).onchange = preset;
for (let btn of $("tones").children)
  btn.onclick = () => {
    tone = btn.textContent;
    for (let other of $("tones").children)
      other.setAttribute("aria-pressed", other === btn);
    preset();
  };
$("samples").onclick = () => {
  pause();
  $("gallery").showModal();
};
$("close").onclick = () => $("gallery").close();
$("gallery").onclose = () => $("sample").pause();
[
  "Velvet · Quiet study",
  "Scout · Code walkthrough",
  "Major · Table review",
  "Atlas · Describe a chart",
  "Piper · Read a scan",
  "Velvet · VoiceDesign whisper",
  "Velvet · Kokoro soft",
  "Velvet · VoiceDesign focused",
].forEach((name, i) => {
  const btn = document.createElement("button");
  btn.textContent = "0" + (i + 1) + "     " + name;
  btn.onclick = () => {
    for (let other of $("takes").children)
      other.classList.toggle("active", other === btn);
    $("sample").src = "/review/" + (i + 1);
    $("sample")
      .play()
      .catch(() => {
        btn.textContent = "Sample missing · run comfy_client.py";
      });
  };
  $("takes").append(btn);
});
$("export").onclick = async () => {
  const start = generation;
  $("export").disabled = true;
  try {
    if (lines.length > 120)
      throw Error("Export up to 120 sentences at a time.");
    let parts = [],
      size = 0,
      header;
    for (let i = 0; i < lines.length; i++) {
      setStatus("Rendering " + (i + 1) + " of " + lines.length + "…");
      let bytes = await (await clip(i)).blob.arrayBuffer();
      if (start !== generation)
        throw Error("Export stopped because settings changed.");
      let v = new DataView(bytes);
      if (
        v.getUint32(36) !== 0x64617461 ||
        v.getUint32(24, true) !== 24000 ||
        v.getUint16(22, true) !== 1 ||
        v.getUint16(34, true) !== 16
      )
        throw Error("Unexpected WAV format.");
      header = bytes.slice(0, 44);
      parts.push(bytes.slice(44));
      size += bytes.byteLength - 44;
    }
    let view = new DataView(header);
    view.setUint32(4, size + 36, true);
    view.setUint32(40, size, true);
    let link = document.createElement("a");
    link.href = URL.createObjectURL(
      new Blob([header, ...parts], { type: "audio/wav" }),
    );
    link.download = "Stillroom-" + $("voice").value + ".wav";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    setStatus("WAV ready");
  } catch (e) {
    setStatus(e.message, true);
  } finally {
    $("export").disabled = editing;
  }
};
const intro = [
  "Take a slow breath.",
  "We can go through this one sentence at a time.",
  "Start with a short passage, a table, or a piece of code.",
  "You can pause wherever you like, or choose a sentence to hear it again.",
];
$("source").value = intro.join("\n");
show({ lines: intro, generated: false }, "The quiet hour");
