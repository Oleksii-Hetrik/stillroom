# Building Lite

## macOS portable prototype

From the repository root with Git and Python 3.12, run `python3 lite/build_mac.py`. The ZIP and checksum appear in .runtime. The archive contains a Finder launcher, the Lite reader, documentation and two architecture-specific hash manifests. Only text files are permitted in this archive. File modes and newlines are set explicitly so a Windows-built ZIP can start on macOS.

On a Mac with port 8766 free, run `python3 lite/test_mac.py .runtime/*macOS*.zip` with a single matching ZIP. The [Mac workflow](../.github/workflows/mac.yml) also runs on both architectures. It checks first setup, the home page, table preparation, PCM output, relocation and restart. Test Finder launch, security prompts and browser controls separately on a personal Mac.

The [launcher](mac/Start%20Stillroom.command) verifies the [portable CPython archive](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215) before extraction. It selects a native runtime and keeps packages inside support. To refresh native wheels after reviewing the Windows manifest, run `python3 lite/mac_lock.py` with packaging installed. Verify architecture, minimum OS, package dependencies and pinned hashes before each release. Intel uses ONNX Runtime 1.23.2 with additional dependencies. Apple silicon uses 1.32.0. See the [Mac notices](mac/NOTICES.txt).

## Windows x64

From the repository root on Windows x64 with Python 3.12 and Git, run `python lite/build.py`. The output under .runtime includes the starter ZIP and its SHA-256 file. Build from a clean checkout. The builder reads app.py from HEAD and explicitly selects the other inputs. It downloads the [Python 3.12.10 embedded runtime](https://www.python.org/downloads/release/python-31210/) and verifies a pinned SHA-256. See [component notices](NOTICES.txt) and the [first-run manifest](files.json).

To test, install the root requirements.lock into a development environment with Edge available and run `python lite/check_zip.py PATH_TO_ZIP` with port 8766 free. This creates a temporary extraction, exercises the packaged runtime and refreshes the screenshot. The optional build flag `--offline` adds a local test bundle. Review redistribution terms and source obligations for each dependency before sharing a populated runtime. Publish the starter only.

To refresh the wheel list, run `python lite/lock.py` on Windows x64 CPython 3.12 with packaging installed. Review names, hashes, upstream changes and actual download sizes before updating documentation. Recheck all components and licenses on each release. The starter verifies the downloaded files before extraction. It relies on upstream availability and Windows curl.
