# Test record

## 2026-12-31 · macOS portable prototype 0.1.0-alpha.2

[GitHub Actions run 52965315236](https://github.com/Oleksii-Hetrik/stillroom/actions/runs/52965315236) passed on Apple silicon macOS 15 and 26 and Intel macOS 15. All three builds matched the 99,742-byte release ZIP, SHA-256 `4ac44a2d51dd83c1bd9dfe4fe70bf3fd27f5d6b06bad0aab8b38e2610ea6b3d7`. The test extracted with ditto, started the executable .command, downloaded and verified dependencies, checked the home page and mixed table preparation, and measured non-silent mono 24 kHz PCM for all five voices. The bundled interpreter passed Word, Excel and text PDF fixtures. After shutdown the folder was moved to a path containing spaces and an accented character. The launcher restarted and generated fresh speech.

Installed file bytes excluding cache and symlinks measured 371,026,475 on Apple silicon and 384,857,445 on Intel. The browser auto-open was disabled in CI. Finder, Gatekeeper, Safari playback and listening quality on a personal Mac remain untested. A Windows regression build on the development machine passed five voices, muted Edge playback, navigation and WAV export. The published Windows archive was unchanged.

## 2026-12-17 · Lite 0.1.0-alpha.1

On one Windows x64 development PC, extracted the starter and offline test archives into separate temporary paths containing spaces. Ran embedded Python with PATH restricted to Windows System32. The starter retrieved 46 verified files totaling 182,028,440 bytes. The local offline copy skipped downloads. All five voices produced non-silent 24 kHz samples in both builds. Both Auto modes preserved surrounding text and the table value. Muted Edge exercised playback, pause, next sentence, Notes and Table examples and an 8.66 second WAV export. The check launched the bundled server with browser auto-open suppressed. No second PC, human listening assessment or isolated network test yet.

## 2026-12-16 · Natural table speech

Direct checks on the local Windows reader, RTX 4070, Qwen3-VL 2B and Kokoro. 29 pytest cases passed including the previous input types and new cases for missing entries, signs, swapped values, extra numbers, unavailable GPU and familiar formats. The automated tests stub optional model responses. Muted Edge ran tools/mixed_check.py against the restarted reader on 8765. The API and rendered sentences matched the reconstructed settings paste with tabs, repeated spaces and simulated rich clipboard recovery. A separate live request kept two different tables and their surrounding paragraphs in order.

An early prompt-only trial repeated and confused settings. Both modes now render familiar headings directly. With the same two-planet table, Auto produced “For Earth, the orbital period is 365 days and there is one moon.” Mixed accepted Qwen’s “Earth has an orbital period of 365 days and orbits with 1 moon.” The separate Explain content prompt produced a shorter comparison after tuning but still inferred details absent from the source. Automated checks cannot assess factual meaning or listening comfort. Kokoro Velvet Soft rendered the five settings as a 14.3 second mono 24 kHz preview in the ignored local review folder. No human listening score or new full ComfyUI workflow run.

## 2026-12-15 · Mixed clipboard regression

Reproduced the reported issue locally with a reconstructed tab-separated Settings table. The baseline recognized the isolated rows and flattened them to ordinary speech when surrounded by prose. The new block scanner runs before whitespace normalization. It also keeps a sentence directly after a Markdown table outside the last row.

18 pytest cases passed including the original seven. Additional coverage includes the two automatic modes, CRLF, multiple tables, CSV quoting, empty values, prose, fenced code with a stubbed GPU response, Markdown and HTML. The Edge check in tools/mixed_check.py passed on a separate server and on the restarted reader at 8765. It compares all five rows and surrounding prose in the API and reading window. Inputs were reconstructed tabs, repeated spaces and a simulated HTML clipboard with flattened plain text. The original clipboard bytes were unavailable. The installed custom node separately returned both correctly labeled sample rows under portable ComfyUI Python. Existing ComfyUI processes were left running. No speech engine changes or listening evaluation in this check.

## 2026-12-11 · Direct local checks

Windows, NVIDIA GeForce RTX 4070 with 12 GB reported by the user, NVIDIA driver 610.62. Local nvidia-smi showed 10,570 MiB free at initial inspection. Portable ComfyUI 0.39.1 with embedded Python 3.13.12, torch 2.12.0+cu130, transformers 5.9.0. Reader and VoiceDesign use Python 3.12.10 in separate environments. VoiceDesign uses torch 2.8.0+cu128, qwen-tts 0.1.1 and transformers 4.57.3. The local app uses kokoro-onnx 0.6.1. Exact packages are locked.

All six API graphs executed on the isolated instance of the installed ComfyUI. FLACs were fetched through the API and checked for 24 kHz, finite samples, a nontrivial peak and duration over one second. The editor test loaded every visual graph in Edge and compared node classes and inputs against the API prompts. The main already-running ComfyUI process was left alone.

| Review file | Audio seconds | Elapsed seconds | Route |
| --- | ---: | ---: | --- |
| 01 Quiet study | 21.46 | 5.95 | ComfyUI with cleaned Markdown |
| 02 Code walkthrough | 19.61 | 15.34 | ComfyUI with Qwen3-VL |
| 03 Table review | 9.11 | 3.67 | ComfyUI with CSV |
| 04 Describe a chart | 22.74 | 15.70 | ComfyUI with Qwen3-VL |
| 05 Read a scan | 7.30 | 11.81 | ComfyUI with OCR |
| 06 Whisper experiment | 4.72 | 22.36 | ComfyUI with VoiceDesign Soft, first run |
| 07 Soft baseline | 3.82 | 1.62 | Reader API with Kokoro Soft |
| 08 Focused experiment | 4.64 | 17.84 | Reader API with VoiceDesign Focused |

Rows 01–05 are a repeat after text cleanup changes and can include cache hits. Repeating 06 returned the cached result in 0.86 seconds. Timings include local overhead and may include queue time. These are single observations. Clips 06–08 share the same text and Velvet preset. Kokoro uses a fixed speaker and VoiceDesign synthesizes from a description, so identity can differ.

Qwen3-VL described the Python default of 70 and inclusive threshold correctly. It described the morning 16 °C and evening 22 °C chart correctly and also transcribed both labels and values. The three-task batch took 11.67 seconds. These simple fixtures provide limited coverage. No human has rated intelligibility, ASMR realism or listening comfort here.

## Recheck from the repository root

Use the reader environment. Start both launchers first for browser, integration and graph checks. The integration and graph commands replace the numbered local demo files.

```powershell
.\.venv\Scripts\python.exe -m tools.models
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m tools.check_vl
.\.venv\Scripts\python.exe comfy_client.py
.\.venv\Scripts\python.exe -m tools.integration_check
.\.venv\Scripts\python.exe tools\editor_check.py
.\.venv\Scripts\python.exe tools\browser_check.py
```

- Verified presence of 23 model files and five binary SHA-256 values. Qwen hashes came from the pinned upstream revisions. Kokoro hashes are local baselines from the GitHub release download.
- Seven pytest cases passed. Covered cleanup, link labels, quoted network paths, signed numbers, CSV/TSV, DOCX, XLSX, text PDF, code routing and API input boundaries. One deprecation warning concerns Starlette's httpx test client.
- Real API uploads passed for Python, PNG, Markdown and CSV. Both audio engines produced comparison clips.
- Muted Edge passed playback, pause/resume, seeking, sentence changes, clickable script, edit/apply/cancel, Markdown upload, playback of all eight samples, ComfyUI routing and a 2.432-second two-line WAV export. The narrow layout fit 390 CSS pixels. No browser JavaScript errors were observed.
- Setup.ps1 completed against installed environments and verified models. The first installation used equivalent individual commands. A new-machine run, very long input, overlapping GPU workloads, and perceptual audio assessment remain open.
