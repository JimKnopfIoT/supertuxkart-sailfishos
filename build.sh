#!/bin/bash
# Build SuperTuxKart for Sailfish OS (aarch64) with the Sailfish SDK (mb2).
#
#   ./build.sh                 download sources, patch, build RPMs into ./RPMS
#
# Environment:
#   MB2     path to mb2            (default: mb2 from PATH)
#   TARGET  Sailfish SDK target    (default: SailfishOS-5.2.0.18-aarch64)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
MB2="${MB2:-mb2}"
TARGET="${TARGET:-SailfishOS-5.2.0.18-aarch64}"
VERSION=1.5
SRC_URL="https://github.com/supertuxkart/stk-code/archive/refs/tags/${VERSION}.tar.gz"
SRC_SHA256=f650c9ebc7b0fd30c6425babfa0565f3ac263d4ec5388b726b7ef41a9af61754
ASSETS_URL="https://github.com/supertuxkart/stk-assets-mobile/releases/download/${VERSION}/stk-assets-lq.zip"
ASSETS_SHA256=a71746082a2fc6e165bbeceb30407b43e42e3d2a345795279a1c2a7cb98724d4

# Patch order must match %prep in rpm/supertuxkart.spec
PATCHES=(
    SailfishOS-Pulseaudio.patch
    SailfishOS-SailJail.patch
    0001-Work-around-libhybris-TLS-crash-in-the-Mali-driver.patch
    0002-Create-nested-XDG-data-directories-recursively.patch
    0003-Sailfish-OS-gyro-steering-and-tilt-speed-control-via.patch
    0004-Sailfish-OS-landscape-output-on-the-portrait-composi.patch
    0005-Sailfish-OS-first-run-defaults.patch
)

if [ $# -gt 0 ]; then
    echo "usage: [MB2=...] [TARGET=...] $0" >&2
    exit 1
fi

fetch() { # url sha256 file
    if [ ! -f "$3" ] || ! echo "$2  $3" | sha256sum -c --quiet - 2>/dev/null; then
        echo "=== download $(basename "$3")"
        curl -fL -o "$3" "$1"
    fi
    echo "$2  $3" | sha256sum -c --quiet -
}

mkdir -p "$HERE/sources"
fetch "$SRC_URL" "$SRC_SHA256" "$HERE/sources/stk-code-${VERSION}.tar.gz"
fetch "$ASSETS_URL" "$ASSETS_SHA256" "$HERE/sources/stk-assets-lq.zip"

WORK="$HERE/build"
TREE="$WORK/stk-code-${VERSION}"
if [ ! -f "$TREE/.patched" ]; then
    echo "=== prepare source tree"
    rm -rf "$WORK"
    mkdir -p "$WORK"
    tar xzf "$HERE/sources/stk-code-${VERSION}.tar.gz" -C "$WORK"
    for p in "${PATCHES[@]}"; do
        echo "--- $p"
        patch -d "$TREE" -p1 --no-backup-if-mismatch < "$HERE/patches/$p"
    done
    unzip -qq -d "$WORK/stk-assets" "$HERE/sources/stk-assets-lq.zip"
    touch "$TREE/.patched"
fi
# spec and sources next to the tree, as mb2 expects them in rpm/
mkdir -p "$TREE/rpm"
cp "$HERE/rpm/supertuxkart.spec" "$HERE/rpm/supertuxkart.svg" "$TREE/rpm/"

echo "=== build ($TARGET)"
cd "$TREE"
"$MB2" -t "$TARGET" build -j"$(nproc)"
mkdir -p "$HERE/RPMS"
cp RPMS/*.rpm "$HERE/RPMS/"
ls -l "$HERE/RPMS"

