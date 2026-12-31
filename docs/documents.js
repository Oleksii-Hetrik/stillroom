// Load only the requested format's decoder. No document bytes go to the CDN.
async function library(path, hash) {
  const cache = await caches.open("stillroom-web-documents-1");
  const url = "https://cdn.jsdelivr.net/npm/" + path;
  const key = new URL("./modules/" + hash, location.href);
  let file = await cache.match(key);
  if (!file) {
    const res = await fetch(url, {
      credentials: "omit",
      referrerPolicy: "no-referrer",
    });
    if (!res.ok)
      throw Error("Open this type of document online once to save its reader.");
    const data = await res.arrayBuffer();
    const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
    if (
      Array.from(digest, (x) => x.toString(16).padStart(2, "0")).join("") !==
      hash
    )
      throw Error("Document reader verification failed.");
    file = new Response(data, {
      headers: { "Content-Type": "text/javascript" },
    });
    await cache.put(key, file.clone());
  }
  return URL.createObjectURL(await file.blob());
}
let pdfReader, zipReader;
async function loadPdf() {
  const path = "pdfjs-dist@6.5.438/legacy/build/";
  const [main, worker] = await Promise.all([
    library(
      path + "pdf.min.mjs",
      "522ad2c83bc8a0010e7f0cc60d0892b77c8d2bf2c9702dc12288311d94270f42",
    ),
    library(
      path + "pdf.worker.min.mjs",
      "b4c8353ded0d88d2e2009574a29eb4e0c3ff7e942ecdf51ef5f71566a9667f31",
    ),
  ]);
  const pdf = await import(main);
  pdf.GlobalWorkerOptions.workerSrc = worker;
  return pdf;
}
async function pdfText(file) {
  const pdf = (pdfReader ??= await loadPdf());
  const task = pdf.getDocument({
    data: await file.arrayBuffer(),
    isEvalSupported: false,
    useWorkerFetch: false,
    disableFontFace: true,
  });
  try {
    const doc = await task.promise;
    if (doc.numPages > 120) throw Error("Choose a PDF of 120 pages or fewer.");
    const pages = [];
    for (let i = 1; i <= doc.numPages; i++) {
      const page = await doc.getPage(i);
      const content = await page.getTextContent();
      const text = content.items
        .map((x) => (x.str || "") + (x.hasEOL ? "\n" : ""))
        .join("")
        .trim();
      if (text) pages.push(text);
      page.cleanup();
      if (pages.join("\n").length > 60000)
        throw Error("Please choose a shorter PDF.");
    }
    if (!pages.length)
      throw Error("This PDF has no selectable text. Scans need OCR.");
    return pages.join("\n\n");
  } finally {
    await task.destroy();
  }
}
const all = (node, tag) => Array.from(node.getElementsByTagNameNS("*", tag));
const words = (node) =>
  all(node, "t")
    .map((t) => t.textContent)
    .join("");
const field = (s) => s.replace(/\s+/g, " ").trim();
async function office(file, word) {
  const lib = (zipReader ??= await import(
    await library(
      "fflate@0.8.4/esm/browser.js",
      "5b481cfde32ce03ade6f88e8be3561ffacb56962ae4451da4506b0ed3a6c378c",
    )
  ));
  let bytes = 0;
  const data = lib.unzipSync(new Uint8Array(await file.arrayBuffer()), {
    filter: (entry) => {
      if (
        !/^(word\/document|xl\/(?:sharedStrings|workbook|_rels\/workbook\.xml|worksheets\/sheet\d+))\.xml$/.test(
          entry.name,
        ) &&
        entry.name !== "xl/_rels/workbook.xml.rels"
      )
        return false;
      bytes += entry.originalSize;
      if (bytes > 12000000)
        throw Error("Document too large. Try a short excerpt.");
      return true;
    },
  });
  function xml(key) {
    if (!data[key]) throw Error("Unsupported document layout.");
    const source = lib.strFromU8(data[key]);
    if (/<!DOCTYPE/i.test(source)) throw Error("Unsupported XML.");
    const doc = new DOMParser().parseFromString(source, "application/xml");
    if (doc.querySelector("parsererror")) throw Error("Invalid document.");
    return doc;
  }
  const lines = [];
  if (word) {
    for (const node of all(xml("word/document.xml"), "body")[0].children) {
      if (node.localName === "p") lines.push(words(node));
      if (node.localName === "tbl") {
        for (const row of all(node, "tr"))
          lines.push(
            all(row, "tc")
              .map((c) => field(words(c)))
              .join("\t"),
          );
        lines.push("");
      }
    }
  } else {
    const strings = data["xl/sharedStrings.xml"]
      ? all(xml("xl/sharedStrings.xml"), "si").map(words)
      : [];
    const targets = new Map(
      all(xml("xl/_rels/workbook.xml.rels"), "Relationship").map((n) => [
        n.getAttribute("Id"),
        n.getAttribute("Target"),
      ]),
    );
    for (const sheet of all(xml("xl/workbook.xml"), "sheet")) {
      if (["hidden", "veryHidden"].includes(sheet.getAttribute("state")))
        continue;
      const path = targets.get(sheet.getAttribute("r:id"));
      if (!path) throw Error("Unsupported sheet layout.");
      const doc = xml("xl/" + path.replace(/^\/?xl\//, ""));
      lines.push(sheet.getAttribute("name"));
      const rows = [];
      let width = 0;
      for (const row of all(doc, "row")) {
        if (row.getAttribute("hidden") === "1") continue;
        const values = [];
        for (const cell of all(row, "c")) {
          const ref = cell.getAttribute("r")?.match(/^[A-Z]+/)?.[0];
          const col = ref
            ? Array.from(ref).reduce(
                (a, c) => a * 26 + c.charCodeAt(0) - 64,
                0,
              ) - 1
            : values.length;
          if (col >= 100) throw Error("Choose a sheet with fewer columns.");
          const type = cell.getAttribute("t"),
            raw = all(cell, "v")[0]?.textContent ?? "";
          const value =
            type === "s"
              ? strings[raw]
              : type === "inlineStr"
                ? words(cell)
                : type === "b"
                  ? raw === "1"
                    ? "true"
                    : "false"
                  : raw;
          values[col] = field(value || "");
        }
        if (values.some(Boolean)) {
          rows.push(values);
          width = Math.max(width, values.length);
        }
        if (rows.length > 1200) throw Error("Choose a smaller sheet.");
      }
      for (const row of rows) {
        row.length = width;
        lines.push(row.join("\t"));
      }
      lines.push("");
    }
  }
  return lines.join("\n");
}
export async function readFile(file) {
  if (file.size > 12000000) throw Error("Choose a file under 12 MB.");
  if (/\.pdf$/i.test(file.name)) return pdfText(file);
  if (/\.(docx|xlsx)$/i.test(file.name))
    return office(file, /\.docx$/i.test(file.name));
  if (
    !/\.(txt|md|markdown|html?|csv|tsv|log|json)$/i.test(file.name) ||
    file.size > 300000
  )
    throw Error("Choose a supported document or paste a short text excerpt.");
  return file.text();
}
