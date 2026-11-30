#!/bin/bash
set -euo pipefail

export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="$ROOT/packaging/.build"
PKG="$BUILD/deb"
DIST="$ROOT/dist"

rm -rf "$BUILD" "$DIST"
mkdir -p \
    "$PKG/DEBIAN" \
    "$PKG/usr/bin" \
    "$PKG/usr/lib/python3/dist-packages" \
    "$PKG/usr/libexec/amartya-multispeaker" \
    "$PKG/usr/lib/systemd/user" \
    "$PKG/usr/share/applications" \
    "$PKG/usr/share/icons/hicolor/scalable/apps" \
    "$DIST"

echo "==> Building native PipeWire engine"

cd "$ROOT"

gcc \
    -Inative/pipewire/include \
    native/pipewire/engine.c \
    native/pipewire/graph.c \
    -o "$PKG/usr/libexec/amartya-multispeaker/multispeaker-engine" \
    $(pkg-config --cflags --libs libpipewire-0.3)

chmod 755 "$PKG/usr/libexec/amartya-multispeaker/multispeaker-engine"

echo "==> Installing Python application"

cp -a "$ROOT/src/amartya_multispeaker" \
    "$PKG/usr/lib/python3/dist-packages/"

find "$PKG/usr/lib/python3/dist-packages" \
    -type d -name '__pycache__' \
    -prune -exec rm -rf {} +

cat > "$PKG/usr/bin/amartya-multispeaker" <<'LAUNCHER'
#!/bin/sh
exec /usr/bin/python3 -c 'from amartya_multispeaker.app import main; main()'
LAUNCHER

chmod 755 "$PKG/usr/bin/amartya-multispeaker"

echo "==> Installing desktop integration"

cp \
    "$ROOT/packaging/desktop/io.amartya.MultiSpeaker.desktop" \
    "$PKG/usr/share/applications/"

cp \
    "$ROOT/packaging/icons/hicolor/scalable/apps/io.amartya.MultiSpeaker.svg" \
    "$PKG/usr/share/icons/hicolor/scalable/apps/"

echo "==> Installing systemd user service"

cp "$ROOT/systemd/amartya-multispeaker.service" \
    "$PKG/usr/lib/systemd/user/"

# Enable at every login for all users (ships the symlink in the package)
mkdir -p "$PKG/usr/lib/systemd/user/default.target.wants"
ln -s ../amartya-multispeaker.service \
    "$PKG/usr/lib/systemd/user/default.target.wants/amartya-multispeaker.service"

echo "==> Installing Debian metadata"

cp "$ROOT/packaging/debian/control" \
   "$ROOT/packaging/debian/postinst" \
   "$ROOT/packaging/debian/prerm" \
   "$PKG/DEBIAN/"

chmod 755 "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/prerm"

echo "==> Building Debian package"

find "$PKG" -exec touch --date="@${SOURCE_DATE_EPOCH}" {} +

dpkg-deb --build --root-owner-group \
    "$PKG" \
    "$DIST/amartya-multispeaker_0.1.0~pre3_amd64.deb"

echo
echo "==> Package created:"
ls -lh "$DIST/amartya-multispeaker_0.1.0~pre3_amd64.deb"
