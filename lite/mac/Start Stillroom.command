#!/bin/bash
set -euo pipefail
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
cd "$(dirname "$0")/support"
echo "Stillroom Lite | Portable macOS prototype 0.1.0-alpha.2"
echo "Keep Terminal open while reading. Press Control+C here to stop."
trap 'echo "Start failed. Check READ ME FIRST.txt and retry from a writable folder."' ERR
if [ "$(uname -s)" != Darwin ] || [ "$(sw_vers -productVersion | cut -d. -f1)" -lt 15 ]; then
    echo "Use a Mac running macOS 15 or newer."
    exit 1
fi
if [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then
    machine=arm64
    runtime=aarch64
    sha=608715a9847420a9928bdf8d2fb8138b85fdd688880a5f957c25513160597255
else
    machine=x86_64
    runtime=x86_64
    sha=c6383b7e07bfda82bde259e716b1a66b57e794601bc883c4a60a14d5685fa995
fi
if [ -f runtime-arch ] && [ "$(cat runtime-arch)" != "$machine" ]; then
    echo "This folder was set up on a different Mac processor. Extract a fresh ZIP."
    exit 1
fi
if [ ! -x python/bin/python3.12 ]; then
    echo "First start downloads about 207 MB including Python, speech and voices."
    echo "Getting the $machine runtime from GitHub..."
    url="https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.12.16%2B20261215-$runtime-apple-darwin-install_only_stripped.tar.gz"
    stage=$(mktemp -d ./bootstrap.XXXXXXXX)
    curl -q --proto '=https' -fL --retry 2 --connect-timeout 20 --max-time 600 -o "$stage/python.tar.gz" "$url"
    if [ "$(shasum -a 256 "$stage/python.tar.gz" | cut -d' ' -f1)" != "$sha" ]; then
        echo "Python download did not match its checksum. Please retry."
        exit 1
    fi
    tar -xzf "$stage/python.tar.gz" -C "$stage"
    test -x "$stage/python/bin/python3.12"
    echo "$machine" > runtime-arch
    mv "$stage/python" ./python
    unlink "$stage/python.tar.gz"
    rmdir "$stage"
fi
py=(/usr/bin/arch "-$machine" "$PWD/python/bin/python3.12" -I -B)
"${py[@]}" setup_lite.py
exec "${py[@]}" start_mac.py "$@"
