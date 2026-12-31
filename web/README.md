# Stillroom for iPad · Web prototype 0.1

**[Launch in Safari](https://oleksii-hetrik.github.io/stillroom/)** · [Windows and Mac downloads](../README.md#download-a-portable-prototype)

The browser prepares and speaks English study material on the device. GitHub Pages serves static files. There is no application backend, PC connection or App Store installation. The prototype may change.

## Set up once

- Use a recent iPadOS version and regular Safari. Tap **Share → More → Add to Home Screen**, turn on **Open as Web App** if available, then **Add**. [Apple’s instructions](https://support.apple.com/en-gb/guide/ipad/ipad8f1f7a29/ipados).
- Open the Home Screen icon **before** downloading optional voices. The installed app may have storage separate from the Safari tab. Try **Table**, then **Play**.
- A local English system voice can start immediately when available. If no voice is listed, tap **Get 5 Kokoro voices**. Keep the screen awake while the 119 MB pack downloads. Choose Velvet, Scout, Major, Atlas or Piper. Change delivery with Soft, Natural or Focused.
- For offline use wait until the download finishes, play one passage, then try another in airplane mode. Open each desired document type online once. A browser may [clear cached files](https://webkit.org/blog/14403/updates-to-storage-policy/) under storage pressure. Retry an interrupted download with the same button.
- **Install & help** includes an option to remove downloaded Kokoro files. Deleting the website data also clears offline files and settings.

## Reading

Paste text, use **Open file** or try the examples. Auto · mixed looks for embedded tables including repeated spaces and CSV. Auto · detect is more conservative. Use **Read a table** for standalone data, and **Plain script** to skip structure detection. Check the reading window, especially numbers, headings and missing values. Tap **Edit script** to fix a phrase.

Tap a sentence to jump. Pause, resume and move between sentences with the transport buttons. Kokoro adds timeline seeking and WAV export (up to 60 segments and four minutes). The speed menu changes playback only and can affect pitch. WAV uses the selected tone at original speed. On iPad a download may open a preview. Use Share → Save to Files.

## Current limits

- Keep Stillroom visible. It pauses on leaving the app. No lock-screen player. On older devices Kokoro may generate slower than real time. Try the device voice for lower memory use.
- Text, Markdown, HTML, CSV, TSV, text PDFs, DOCX and XLSX. Use short trusted files up to 12 MB and 60,000 extracted characters. The reader handles simple layouts. It can miss PDF text, skip scanned pages, use raw spreadsheet numbers for dates or percentages, or miss formulas without cached values. No OCR, code explanations, VoiceDesign or ComfyUI.
- The script is held in memory. Keep the original file. Reopening or reloading the app can lose unsaved changes. Physical iPad performance, sound quality and Home Screen behavior need user feedback.

## Network and components

The application sends no document or speech text to a server. It lists only system voices reported as local. GitHub Pages serves the app. jsDelivr and Hugging Face serve fixed downloads, which expose ordinary connection details such as IP addresses. The voice worker verifies [pinned hashes](../docs/voices.json) and uses Cache Storage for local synthesis. Office and PDF modules are independently verified and cached when needed. Third-party components retain their own terms.

- [Kokoro.js](https://www.npmjs.com/package/kokoro-js/v/1.2.1), [Transformers.js](https://github.com/huggingface/transformers.js), [ONNX Runtime](https://onnxruntime.ai/), [Kokoro model and voices](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX)
- [PDF.js](https://github.com/mozilla/pdf.js), [fflate](https://github.com/101arrowz/fflate)

## Maintaining the preview

Only docs/ is served. Keep URLs relative. Bump the shell version in docs/sw.js on any asset change. Update web/pin.py and review the resulting voices.json hashes when changing model revisions. No downloaded model weights are in Git.

From the repo root, use Node 24 for `node --test web/parser.test.mjs`. With the development Python packages and Playwright WebKit and Edge installed, run `python web/imports.py`, `python web/check.py edge` and `python web/check.py webkit`. They serve a temporary loopback copy for development only. Append the public URL to test the hosted app. Avoid private examples in screenshots and logs.
