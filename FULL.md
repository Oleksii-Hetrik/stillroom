# Stillroom · Full edition

[Looking for the portable Windows download?](README.md)

An English study reader for Windows. Paste a passage or drop a file, inspect the words that will be spoken, and listen one sentence at a time. All inference runs locally on this setup.

![Stillroom reading window](review/reader.png)

## First session after [setup](#reproduce-on-another-windows-machine)

1. Double-click **Start Reader.cmd**. Keep the console open. The app opens at http://127.0.0.1:8765. If a test instance is already running, the launcher opens that instance.
2. After [generating the optional clips](#reproduce-on-another-windows-machine), choose **Voice samples**. Takes 06, 07 and 08 use the same words. Compare VoiceDesign Soft, Kokoro Soft and VoiceDesign Focused. The eight local FLACs in the review folder also play without a server.
3. Press **Play** on the initial passage. Click a sentence to hear it, use the arrows to move between sentences, or drag the slider within the current sentence. The active sentence is highlighted. A paused sentence retains its position. Speed changes playback without new synthesis.
4. Choose **Notes**, **Code**, **Table** or **Chart** to load and prepare a demonstration. For your own material, paste text or drop one file and choose **Prepare narration**. Check generated explanations with **Edit script**. Use **Save WAV** for a full reading of up to 120 segments.
5. For visual graphs, run **Start Comfy.cmd** and open http://127.0.0.1:8191. Select the Stillroom folder in Workflows. This instance uses your existing portable ComfyUI with a separate queue, output directory and user profile. Use Ctrl+C in a launcher console to stop its server.

The default direct route works without a running ComfyUI server. The optional checkbox sends each prepared sentence through the dedicated ComfyUI server on 8191. The same six graphs are also installed in the main profile. Restart the main installation when convenient to load the new nodes. No restart is needed for the separate launcher.

## Reading copied answers with tables

Use **Auto · detect content** for prose with tab-separated tables or standard Markdown tables. Choose **Auto · mixed content** for copied answers with multiple table formats. It also looks for consistent pipe, comma, semicolon or repeated-space columns among paragraphs. For comma, semicolon and space layouts, include a header and at least two data rows. For short or irregular tables use **Read a table** with CSV or tabs. Select a mode before pasting to use rich clipboard recovery. When a matching HTML table is available, both Auto modes can restore missing tabs from the visible cells.

The first line supplies the headings. Both Auto modes and **Read a table** turn the entries into sentences in source order. The reader adapts to the headings. For instance, a setting becomes “You chose Velvet as your voice.” A session becomes “The morning session lasted 25 minutes, with 8 questions solved.” Missing values are called out and zero stays zero.

- **Auto · detect content** uses the fast local formatter for tables. Use this for clearly structured documents or when checking numbers. Code and images can still use the GPU.
- **Auto · mixed content** also tries local Qwen3-VL for unfamiliar, complete tables. Only the table goes through this extra step. Surrounding paragraphs keep their place. There can be a GPU startup delay even when Kokoro speaks the result. Familiar layouts such as settings and definitions use the same direct phrasing as Auto.
- **Explain content** asks Qwen to explain the entire passage. Use this when a shorter interpretation is useful. It can add context or omit details and does not run the table checks below.

Mixed requests up to four table rewrites per preparation, each with 1–8 entries, 2–6 fields and at most 900 characters including separators. It skips uneven tables, blanks and certain unit labels. It checks the number of lines, the presence and order of each entry’s values and numeric tokens. Failed checks or an unavailable model fall back to the local formatter. The checks cannot prove the relationships are correct. Review the script when the AI interpretation notice appears.

Fenced code still follows the code explanation route. Plain script bypasses detection. When the source loses all delimiters and contains no matching HTML, single spaces alone cannot reliably identify cell boundaries. Check the prepared script for ambiguous prose, wrapped cells and merged headers. The ComfyUI Prepare narration node offers the same mixed mode for text. Clipboard recovery belongs to the reader UI.

## Inputs and interpretation

- Auto handles plain text, Markdown, HTML, common code files, fenced code blocks, CSV/TSV, XLSX, DOCX, PDF and common image formats. Text files use UTF-8. Select Explain code for fragments the detector misses. Inputs are treated as data. Links are never opened and user code is never executed.
- Links become “this web link” or “file location”. The optional label uses up to three words from a source link label. Quote ambiguous paths containing spaces. The first table row supplies column labels. Spreadsheet formulas depend on saved cell results.
- Images default to a generated description. Choose Transcribe image for text. PDF pages with no extractable text go through OCR. Multi-column layout, embedded graphics in documents and partially scanned pages can lose detail. Explain content is a generative rewrite. Verify numbers, negations and code before relying on them.
- Limit each upload to 20 MB, 40 PDF pages, eight scans or code blocks, and 60,000 extracted characters. A code block or explanation input can have up to 12,000 characters. The visual graphs accept short scripts up to 5,000 characters for Kokoro and 480 for VoiceDesign. The player splits long text into smaller units.
- Audio is cached locally in `.runtime/cache`. A jump to uncached text may wait for synthesis. Pausing does not cancel running inference. ComfyUI also retains history, audio and potentially prompt metadata. Close the servers before clearing local runtime data. Keep private readings out of Git.

## Voices

| Selection | Default voice | Intended character |
| --- | --- | --- |
| Velvet | af_heart | Soft, reassuring study companion |
| Scout | am_fenrir | Casual conversational guide |
| Major | am_onyx | Firm coach |
| Atlas | bm_george | Steady British narrator |
| Piper | af_bella | Bright expressive guide |

Kokoro uses fixed voices, pace and volume. VoiceDesign receives a character description and delivery instructions. It can vary between sentences and takes longer to start. Soft requests a whisper in VoiceDesign. Its acoustic quality still needs listening feedback. See [test results](TESTING.md).

## Reproduce on another Windows machine

Use a Windows NVIDIA portable installation with a compatible CUDA driver and a working embedded Python that imports torch, torchvision and Qwen3VLForConditionalGeneration. The tested configuration is listed in [TESTING.md](TESTING.md). Install a Windows Python launcher with pip. From a PowerShell prompt in this repository run

```powershell
.\Setup.ps1 -Portable 'D:\YourPath\ComfyUI_windows_portable' -Download -InstallBridge
```

Use the directory containing both ComfyUI and python_embeded. The script prepares two Python 3.12 environments, checks the portable interpreter, writes ignored local.json, downloads missing models when requested and verifies the binaries. Allow space for approximately 9.1 GB of models plus environments, caches and audio. The install switch copies the custom node, workflows and chart to the portable installation. Back up local edits to these named assets before reinstalling. Rerun after moving the repository. This setup was verified against the existing machine. A fresh second PC remains untested.

Weights, environments, local recordings and private runtime files are excluded from Git. To regenerate all eight gallery samples after setup, start both servers and run

```powershell
.\.venv\Scripts\python.exe comfy_client.py
.\.venv\Scripts\python.exe -m tools.integration_check
```

## Model sources

Checked 2026-12-11. See [Kokoro ONNX release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0), [Kokoro voices](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md), [Qwen3-VL](https://huggingface.co/Qwen/Qwen3-VL-2B-Instruct), [Qwen3-TTS VoiceDesign](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign), and the [ComfyUI server API](https://docs.comfy.org/development/comfyui-server/comms_routes). Exact revisions, URLs and binary SHA-256 values are in [tools/models.py](tools/models.py). Check upstream terms before redistributing models or recordings. The portable edition uses a separate dependency list.
