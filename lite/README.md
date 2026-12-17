# Building Lite

From the repository root on Windows x64 with Python 3.12 and Git, run `python lite/build.py`. The output under .runtime includes the starter ZIP and its SHA-256 file. Build from a clean checkout. The builder reads app.py from HEAD and explicitly selects the other inputs. It downloads the [Python 3.12.10 embedded runtime](https://www.python.org/downloads/release/python-31210/) and verifies a pinned SHA-256. See [component notices](NOTICES.txt) and the [first-run manifest](files.json).

To test, install the root requirements.lock into a development environment with Edge available and run `python lite/check_zip.py PATH_TO_ZIP` with port 8766 free. This creates a temporary extraction, exercises the packaged runtime and refreshes the screenshot. The optional build flag `--offline` adds a local test bundle. Review redistribution terms and source obligations for each dependency before sharing a populated runtime. Publish the starter only.

To refresh the wheel list, run `python lite/lock.py` on Windows x64 CPython 3.12 with packaging installed. Review names, hashes, upstream changes and actual download sizes before updating documentation. Recheck all components and licenses on each release. The starter verifies the downloaded files before extraction. It relies on upstream availability and Windows curl.
