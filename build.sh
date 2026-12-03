#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
JOBS="${JOBS:-$(nproc)}"
for cmd in git tar make cmake gcc g++ dpkg-deb dpkg-architecture dpkg-shlibdeps; do
  command -v "$cmd" >/dev/null || { echo "Missing tool: $cmd. See README build prerequisites." >&2; exit 1; }
done
[[ "$JOBS" =~ ^[1-9][0-9]*$ ]] || { echo "Invalid JOBS" >&2; exit 1; }
# Build committed source in isolation; never overwrite tracked build artifacts.
WORK="$(mktemp -d)"
trap 'rm -rf -- "$WORK"' EXIT
git -C "$ROOT" archive HEAD | tar -xf - -C "$WORK"
SRC="$WORK/pCloudCC"
STAGE="$WORK/package"
mkdir -p "$STAGE/DEBIAN" "$WORK/debian"
make -C "$SRC/lib/pclsync" clean
make -C "$SRC/lib/pclsync" -j"$JOBS" fs
# Old upstream trees may contain committed CMake caches and binaries.
for dir in "$SRC/lib/mbedtls" "$SRC"; do
  rm -f "$dir/CMakeCache.txt" "$dir/cmake_install.cmake"
  rm -rf "$dir/CMakeFiles"
done
cmake -S "$SRC/lib/mbedtls" -B "$SRC/lib/mbedtls" -DCMAKE_BUILD_TYPE=Release -DCMAKE_POSITION_INDEPENDENT_CODE=ON
cmake --build "$SRC/lib/mbedtls" --target clean
cmake --build "$SRC/lib/mbedtls" --parallel "$JOBS"
cmake -S "$SRC" -B "$WORK/build" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr
cmake --build "$WORK/build" --parallel "$JOBS"
DESTDIR="$STAGE" cmake --install "$WORK/build"
ARCH="$(dpkg --print-architecture)"
VERSION="2.0.1+git$(git -C "$ROOT" rev-parse --short HEAD)"
printf 'Source: pcloudcc\nSection: utils\nPriority: optional\nMaintainer: console-client contributors <noreply@github.com>\n\nPackage: pcloudcc\nArchitecture: any\nDescription: pCloud console client\n' > "$WORK/debian/control"
DEPS="$(cd "$WORK" && dpkg-shlibdeps -O -l"$STAGE/usr/lib" -e"$STAGE/usr/bin/pcloudcc" -e"$STAGE/usr/lib/libpcloudcc_lib.so" | sed -n 's/^shlibs:Depends=//p')"
[[ -n "$DEPS" ]] || { echo "Dependency detection failed" >&2; exit 1; }
cat > "$STAGE/DEBIAN/control" <<EOF
Package: pcloudcc
Version: $VERSION
Architecture: $ARCH
Maintainer: console-client contributors <noreply@github.com>
Section: utils
Priority: optional
Depends: $DEPS, fuse
Description: pCloud console client
 Unofficial build of the upstream pCloud console client.
EOF
printf '#!/bin/sh\nset -e\nldconfig\n' > "$STAGE/DEBIAN/postinst"
cp "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/postrm"
chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/postrm"
mkdir -p "$ROOT/dist"
OUT="$ROOT/dist/pcloudcc_${VERSION}_${ARCH}.deb"
dpkg-deb --root-owner-group --build "$STAGE" "$OUT"
dpkg-deb --info "$OUT"
printf '\nPackage: %s\nInstall: sudo apt install "%s"\n' "$OUT" "$OUT"
