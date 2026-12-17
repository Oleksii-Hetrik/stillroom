# Stillroom · Listen while you study

Stillroom turns English notes, documents and tables into speech on your Windows PC. Follow the highlighted sentence, click to hear a difficult section again, or edit the words before listening. For example, a spreadsheet entry becomes “The morning session lasted 25 minutes, with 8 questions solved.”

**[Download Stillroom Lite for Windows x64](https://github.com/Oleksii-Hetrik/stillroom/releases/download/v0.1.0-alpha.1/Stillroom-Lite-0.1.0-alpha.1-windows-x64.zip)** · [Release notes and checksum](https://github.com/Oleksii-Hetrik/stillroom/releases/tag/v0.1.0-alpha.1)

First public prototype · 0.1.0-alpha.1 · 11.2 MB ZIP · 182 MB first launch · Works offline after setup

![Stillroom Lite showing the original study table and its spoken sentences side by side](review/lite.png)

## Start in three steps

You need a 64-bit Intel or AMD Windows PC, a recent browser such as Edge, an internet connection for setup and about 1 GB of free space. You can start without an account, programming tools, a dedicated GPU or ComfyUI.

1. **Download** the Windows ZIP above. In File Explorer, right-click it and select **Extract All**. Choose a short, writable location such as Downloads. The green Code menu and GitHub’s source archives are for developers.
2. **Open** the extracted **Stillroom Lite** folder. Double-click **Start Stillroom.cmd** (Windows may hide the .cmd ending). Leave the black window open. The first launch downloads and checks the speech model, voices and supporting files from GitHub and PyPI. The folder then occupies about 310 MB before cached recordings.
3. **Listen.** Your browser opens automatically. Choose **Notes** then **Play** to try a passage with a table. To read your own material, paste it or choose **Open file**, select **Prepare narration**, review the script and press **Play**.

The browser is the interface for a program running on your own computer. To stop it, press **Ctrl+C** in the black window and close the tab. Next time, double-click the same launcher. To move it, stop the reader and move the whole extracted folder.

## Make it yours

- **Auto · detect content** works well for ordinary prose, Markdown and tab-separated tables. **Auto · mixed content** also checks paragraphs for tables separated by commas, semicolons, pipes or repeated spaces. Select it before pasting. Both modes in Lite use local rules. Check ambiguous layouts or missing headings.
- Choose **Read a table** for a standalone CSV or tab-separated table. **Plain script** skips detection. **Edit script** lets you fix pronunciation or wording.
- Choose Velvet, Scout, Major, Atlas or Piper. Soft slows the voice and lowers volume. Natural uses the standard pace. Focused is quicker. These are delivery presets, with no voice cloning.
- Click any sentence or use the arrows. Drag the slider within a sentence. Change playback speed without re-generating the audio. **Save WAV** exports up to 120 segments.

## What works in each edition?

| Feature | Lite for Windows | [Full experimental setup](FULL.md) |
| --- | --- | --- |
| Speech | Kokoro 82M, compact INT8, CPU | Full-size Kokoro on CPU and Qwen3-TTS VoiceDesign on GPU |
| Notes, Markdown, HTML, CSV, TSV, DOCX, XLSX and text PDFs | Yes | Yes |
| Tables inside prose | Rule-based sentences | Rules plus optional local Qwen interpretation |
| Code | Literal reading | AI explanation |
| Images and scanned pages | Unsupported | Description and OCR |
| AI rewrite, voice design, sample gallery, ComfyUI workflows | Unavailable | Separate setup and sample generation |
| Space | About 310 MB plus recordings | About 9.1 GB of models plus Python environments and ComfyUI |

Lite keeps its CPU engine even if ComfyUI is installed. No extension or extra model is required for basic reading. English only. Use trusted files up to 20 MB and text excerpts up to 60,000 characters. Complex PDFs, merged cells and long passages can need manual editing.

## Help and privacy

- **No browser?** While the black window is open, visit [the local reader](http://127.0.0.1:8766/). Close an older Lite session if that port is in use.
- **Setup stopped?** Check internet access, disk space and that you extracted the entire ZIP. Start again. If needed, extract to a fresh folder. For missing MSVCP140.dll see [Microsoft’s Visual C++ x64 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
- **Windows warning?** This prototype is unsigned. Verify the source and follow your computer’s security policy. Keep security features enabled.
- **Local data.** The app processes notes and speech locally. It keeps generated audio in `support\.runtime\cache`. Stop the app before clearing that folder. Avoid sharing a used installation. To uninstall, delete the extracted folder. Separately saved WAV files remain.
- **Updates.** This first version has no auto-updater. Extract future releases into a new folder. Planned work includes improving table phrasing, testing installation on other PCs and making long reading sessions smoother. No dates are promised.

[Report a problem or suggest an improvement](https://github.com/Oleksii-Hetrik/stillroom/issues). Include your Windows version, the steps you took and a short invented example. Leave private documents and personal paths out.

## For developers

[Portable build and component sources](lite/README.md) · [Full setup and workflows](FULL.md) · [Test record](TESTING.md)

The starter includes embedded Python and downloads pinned third-party files at first use. See [component notices](lite/NOTICES.txt). No standalone open-source license has been assigned to the project code.
