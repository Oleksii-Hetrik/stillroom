# Stillroom · Listen while you study

Stillroom turns English notes, documents and tables into speech on your Mac or Windows PC. Follow the highlighted sentence, click to hear a difficult section again, or edit the words before listening. For example, a spreadsheet entry becomes “The morning session lasted 25 minutes, with 8 questions solved.”

## Try the iPad web prototype

**[Open Stillroom in Safari](https://oleksii-hetrik.github.io/stillroom/)** · [Features, privacy and limitations](web/README.md)

1. In Safari tap **Share → More → Add to Home Screen**. If offered, turn on **Open as Web App** and tap **Add**.
2. Launch **Stillroom** from the new icon while online. Tap **Notes → Play** to try an installed English voice.
3. For the five Kokoro voices, tap **Get 5 Kokoro voices** (119 MB). Wait for the voices to finish saving. Try **Table → Play**.

This experimental version runs on the device. No desktop computer, App Store account or ComfyUI needed. Keep it in the foreground. Office and PDF readers download on first use. Reloading clears your text. Browser storage can be evicted. Features may change.

## Download a portable prototype

**Early preview. Features, setup and file formats may change.** Choose your computer below. Both downloads run from an extracted folder, use the CPU and work offline after the first setup. You need a browser, a writable folder and about 1 GB of free space. No separate Python installation, account, ComfyUI or dedicated GPU is needed.

| Your computer | Portable download | First launch | Version and checksum |
| --- | --- | --- | --- |
| macOS 15 or newer · Apple silicon or Intel | **[Mac ZIP · 100 KB](https://github.com/Oleksii-Hetrik/stillroom/releases/download/v0.1.0-alpha.2/Stillroom-Lite-0.1.0-alpha.2-macOS-Portable-Prototype.zip)** | About 207 MB | [0.1.0-alpha.2](https://github.com/Oleksii-Hetrik/stillroom/releases/tag/v0.1.0-alpha.2) |
| Windows x64 · Intel or AMD | **[Windows ZIP · 11.2 MB](https://github.com/Oleksii-Hetrik/stillroom/releases/download/v0.1.0-alpha.1/Stillroom-Lite-0.1.0-alpha.1-windows-x64.zip)** | 182 MB | [0.1.0-alpha.1](https://github.com/Oleksii-Hetrik/stillroom/releases/tag/v0.1.0-alpha.1) |

Use the links above. GitHub’s automatically generated **Source code** archives are for developers.

![Stillroom Lite showing the original study table and its spoken sentences side by side](review/lite.png)

## Start on a Mac

1. Double-click the ZIP if Safari has not already expanded it. Move **Stillroom Lite** to a writable location, such as your home folder. Keep the **support** folder inside.
2. Double-click **Start Stillroom.command**. Leave Terminal open. The launcher detects your processor and downloads a private copy of Python, the speech model, voices and supporting files from GitHub and PyPI. It checks each download. The folder occupies about 371 MB on Apple silicon or 385 MB on Intel before audio caching.
3. When the browser opens, choose **Notes** and press **Play**. To stop the reader, press **Control+C** in Terminal.

This prototype is **unsigned and not notarized**. If macOS blocks an unverified developer, verify the release source and read [Apple’s guidance](https://support.apple.com/en-us/102445). Only if you trust this copy and your policy allows it, use **System Settings → Privacy & Security → Open Anyway** after attempting to open it. Keep system protections enabled. Stop if macOS reports malware or a damaged file.

## Start on Windows

1. Right-click the Windows ZIP in File Explorer and choose **Extract All**. Pick a short, writable location such as Downloads.
2. Open **Stillroom Lite** and double-click **Start Stillroom.cmd**. Windows may hide the .cmd ending. Leave the black window open while it downloads the model, voices and supporting files.
3. Choose **Notes** and press **Play**. To stop, press **Ctrl+C** in the black window.

[Mac test results and limitations](TESTING.md) · [Mac files and licenses](lite/mac/NOTICES.txt)

## Read your own material

Paste text or choose **Open file**, select **Prepare narration**, review the script and press **Play**. On either platform, the browser connects to the reader on your own computer. To move it, stop the reader first and move the entire folder. For another platform or processor family, start with a fresh ZIP.

## Make it yours

- **Auto · detect content** works well for ordinary prose, Markdown and tab-separated tables. **Auto · mixed content** also checks paragraphs for tables separated by commas, semicolons, pipes or repeated spaces. Select it before pasting. Both modes in Lite use local rules. Check ambiguous layouts or missing headings.
- Choose **Read a table** for a standalone CSV or tab-separated table. **Plain script** skips detection. **Edit script** lets you fix pronunciation or wording.
- Choose Velvet, Scout, Major, Atlas or Piper. Soft slows the voice and lowers volume. Natural uses the standard pace. Focused is quicker. These are delivery presets, with no voice cloning.
- Click any sentence or use the arrows. Drag the slider within a sentence. Change playback speed without re-generating the audio. **Save WAV** exports up to 120 segments.

## What works in each edition?

| Feature | Portable Lite · Mac and Windows | [Full Windows experimental setup](FULL.md) |
| --- | --- | --- |
| Speech | Kokoro 82M, compact INT8, CPU | Full-size Kokoro on CPU and Qwen3-TTS VoiceDesign on GPU |
| Notes, Markdown, HTML, CSV, TSV, DOCX, XLSX and text PDFs | Yes | Yes |
| Tables inside prose | Rule-based sentences | Rules plus optional local Qwen interpretation |
| Code | Literal reading | AI explanation |
| Images and scanned pages | Unsupported | Description and OCR |
| AI rewrite, voice design, sample gallery, ComfyUI workflows | Unavailable | Separate setup and sample generation |
| Space | Allow 1 GB plus recordings | About 9.1 GB of models plus Python environments and ComfyUI |

Lite keeps its CPU engine even if ComfyUI is installed. No extension or extra model is required for basic reading. English only. Use trusted files up to 20 MB and text excerpts up to 60,000 characters. Complex PDFs, merged cells and long passages can need manual editing.

## Help and privacy

- **No browser?** While the launcher window is open, visit [the local reader](http://127.0.0.1:8766/). Close an older Lite session if that port is in use.
- **Setup stopped?** Check internet access, disk space and that you extracted the entire ZIP. Start again. If needed, extract to a fresh folder. On Windows, for missing MSVCP140.dll see [Microsoft’s Visual C++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
- **Windows warning?** This prototype is unsigned. Verify the source and follow your computer’s security policy. Keep security features enabled.
- **Local data.** The app processes notes and speech locally. It keeps generated audio in `support/.runtime/cache`. Stop the app before clearing that folder. Avoid sharing a used installation. To uninstall, delete the extracted folder. Separately saved WAV files remain.
- **Updates.** This first version has no auto-updater. Extract future releases into a new folder. Planned work includes improving table phrasing, testing installation on other PCs and making long reading sessions smoother. No dates are promised.

[Report a problem or suggest an improvement](https://github.com/Oleksii-Hetrik/stillroom/issues). Include your operating system version and processor, the steps you took and a short invented example. Leave private documents and personal paths out.

## For developers

[Portable build and component sources](lite/README.md) · [Full setup and workflows](FULL.md) · [Test record](TESTING.md)

The Windows ZIP includes Python. The Mac ZIP downloads a portable Python runtime. Both fetch pinned packages at first use. See [Mac notices](lite/mac/NOTICES.txt) and [Windows notices](lite/NOTICES.txt). No standalone open-source license has been assigned to the project code.
