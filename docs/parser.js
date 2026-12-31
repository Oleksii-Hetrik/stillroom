// English study material. Never execute markup or fetch links from an input.
function unmark(text, labels) {
  return text
    .replace(/!?\[([^\]]+)\]\(([^)]+)\)/g, (_, title, target) => {
      const label = /^(https?:|www\.)/i.test(target)
        ? "this web link"
        : "file location";
      return labels && !/[:/\\]/.test(title)
        ? label + ", " + title.trim().split(/\s+/).slice(0, 3).join(" ")
        : label;
    })
    .replace(/(?:https?:\/\/|www\.)[^\s<>]+/gi, "this web link")
    .replace(
      /(?:file:\/\/|[a-z]:[\\/]|\\\\|(?:^|\s)\/(?=[\w.-]+\/))\S+/gi,
      " file location",
    )
    .replace(/^\s*(?:#{1,6}\s+|[-*+>]\s+|[•–]\s+)/, "")
    .replace(/<\/?[A-Za-z][^>\n]*>/g, " ")
    .replace(/[*_]{2}|~{2}/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

function speakable(s) {
  return s
    .replace(/(?<!\w)[−-](?=\d)/g, "minus ")
    .replace(/°C\b/g, " degrees Celsius")
    .replace(/°F\b/g, " degrees Fahrenheit")
    .replace(/\s*→\s*/g, " to ")
    .replace(/[≤]|<=/g, " less than or equal to ")
    .replace(/[≥]|>=/g, " greater than or equal to ")
    .replace(/ < /g, " less than ")
    .replace(/ > /g, " greater than ")
    .replaceAll(String.fromCharCode(96), "")
    .replace(/\s+/g, " ")
    .trim();
}

function cells(line, sep) {
  if (sep === "|")
    return line
      .trim()
      .replace(/^\||\|$/g, "")
      .split("|")
      .map((s) => s.trim());
  if (sep === "spaces") return line.trim().split(/ {2,}/);
  const fields = [];
  let quoted = false,
    value = "";
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (c === '"' && (quoted || !value.trim())) {
      if (quoted && line[i + 1] === '"') {
        value += '"';
        i++;
      } else quoted = !quoted;
    } else if (c === sep && !quoted) {
      fields.push(value.trim());
      value = "";
    } else value += c;
  }
  fields.push(value.trim());
  return quoted ? [] : fields;
}

function record(head, row, i) {
  const [name, v] = row,
    keys = head.map((x) => x.toLowerCase());
  if (row.length === 2 && name && v) {
    if (/^(setting|settings|option|parameter|preference)$/.test(keys[0])) {
      if (
        /^(your selection|your choice|selected value|your setting)$/.test(
          keys[1],
        )
      ) {
        if (/^input$/i.test(name))
          return "You selected " + v + " as your input";
        if (/^voice$/i.test(name)) return "You chose " + v + " as your voice";
        if (/^tone$/i.test(name)) return "Your tone is set to " + v;
        return i % 2
          ? "For " + name + ", you selected " + v
          : "You set " + name + " to " + v;
      }
      if (keys[1] === "value") return name + " is set to " + v;
    }
    if (["meaning", "definition"].includes(keys[1]))
      return name + " means " + v;
    if (["purpose", "use"].includes(keys[1])) return name + " is used for " + v;
  }
  if (
    row.every(Boolean) &&
    keys.join("|") === "session|duration|questions solved"
  )
    return (
      "The " +
      name.toLowerCase() +
      " session lasted " +
      v +
      ", with " +
      row[2] +
      " questions solved"
    );
  if (row.every(Boolean) && keys.join("|") === "model|size|device")
    return name + " takes up " + v + " and runs on the " + row[2];
  const facts = head.slice(1).map((label, j) => {
    const key =
      label.replace(/^[A-Z](?=[a-z])/, (s) => s.toLowerCase()) ||
      "unlabeled value";
    const val = row[j + 1];
    if (!val) return "no value is given for " + key;
    if (
      /^(units|items|points|votes|moons|pages)$/.test(key) &&
      /^\d+$/.test(val)
    )
      return val === "1"
        ? "there is one " + key.slice(0, -1)
        : "there are " + val + " " + key;
    return "the " + key + (/(?<!s|u|i)s$/.test(key) ? " are " : " is ") + val;
  });
  const last = facts.pop();
  return (
    "For " +
    (name || "the unnamed entry") +
    ", " +
    (facts.length ? facts.join(", ") + " and " : "") +
    last
  );
}

function htmlText(source) {
  const box = document.createElement("template");
  box.innerHTML = source;
  const root = box.content;
  root
    .querySelectorAll("script,style,svg,noscript,nav,head,template")
    .forEach((n) => n.remove());
  root
    .querySelectorAll("a[href]")
    .forEach((n) =>
      n.replaceWith("[" + n.textContent + "](" + n.getAttribute("href") + ")"),
    );
  root
    .querySelectorAll("table")
    .forEach((n) =>
      n.replaceWith(
        "\n" +
          Array.from(n.rows, (r) =>
            Array.from(r.cells, (c) =>
              c.textContent.trim().replace(/\s+/g, " "),
            ).join("\t"),
          ).join("\n") +
          "\n",
      ),
    );
  root
    .querySelectorAll("br,p,h1,h2,h3,h4,li,div,section,blockquote")
    .forEach((n) => {
      n.before("\n");
      n.after("\n");
    });
  return root.textContent;
}

export function prepare(input, mode = "mixed", labels = true) {
  if (input.length > 60000)
    throw Error("Choose a passage up to 60,000 characters.");
  if (
    mode !== "script" &&
    /<(?:html|p|table|div|script|h[1-6]|a|ul|strong)\b[^>]*>/i.test(input)
  )
    input = htmlText(input);
  const lines = input.replace(/\r\n?/g, "\n").split("\n"),
    out = [];
  let fence = false;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim()) continue;
    if (mode === "script") {
      out.push(line);
      continue;
    }
    if (/^\s*(?:\x60{3}|~~~)/.test(line)) {
      fence = !fence;
      continue;
    }
    if (fence) {
      out.push(line);
      continue;
    }
    let found = false;
    const seps =
      mode === "auto" ? ["\t", "|"] : ["\t", "|", ";", ",", "spaces"];
    for (const sep of seps) {
      if (!line.includes(sep === "spaces" ? "  " : sep)) continue;
      const head = cells(line, sep);
      if (head.length < 2 || !head[0]) continue;
      const weak = sep !== "|" && sep !== "\t";
      if (
        mode !== "table" &&
        weak &&
        (/[.!?]$/.test(line.trim()) || !/[A-Za-z]/.test(line))
      )
        continue;
      let j = i + 1;
      const md =
        sep === "|" &&
        cells(lines[j] || "", sep).every((c) => /^:?-{2,}:?$/.test(c));
      if (md) j++;
      if (mode === "auto" && sep === "|" && !md) continue;
      const rows = [];
      for (; j < lines.length && lines[j].trim(); j++) {
        if (
          mode !== "table" &&
          weak &&
          /[.!?]$/.test(lines[j].trim()) &&
          (sep === "spaces" || lines[j].includes(sep + " "))
        )
          break;
        const row = cells(lines[j], sep);
        if (row.length !== head.length) break;
        rows.push(row);
      }
      if (
        !rows.length ||
        (mode !== "table" &&
          weak &&
          (rows.length < 2 ||
            (sep === "," &&
              line.includes(", ") &&
              !rows.some((r) => r.some((c) => /\d/.test(c))))))
      )
        continue;
      const titles = head.map((h) => unmark(h, labels));
      rows.forEach((r, k) => {
        const sentence = record(
          titles,
          r.map((c) => unmark(c, labels)),
          k,
        );
        out.push(sentence + (/[.!?]$/.test(sentence) ? "" : "."));
      });
      i = j - 1;
      found = true;
      break;
    }
    if (!found) out.push(unmark(line, labels));
  }
  const result = [];
  const segmenter =
    typeof Intl.Segmenter === "function"
      ? new Intl.Segmenter("en", { granularity: "sentence" })
      : null;
  for (const s of out.map(speakable)) {
    if (!/[\p{L}\d]/u.test(s)) continue;
    const parts = segmenter
      ? Array.from(segmenter.segment(s), (x) => x.segment.trim())
      : s.split(/(?<=[.!?])\s+/);
    for (let part of parts) {
      while (part.length > 240) {
        const cut = part.lastIndexOf(" ", 240);
        const n = cut < 60 ? 240 : cut;
        result.push(part.slice(0, n));
        part = part.slice(n).trim();
      }
      if (part) result.push(part);
    }
  }
  if (!result.length) throw Error("Paste something to read first.");
  if (result.length > 1200) throw Error("Please choose a shorter excerpt.");
  return result;
}
