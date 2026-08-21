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

gcc \
    -Inative/pipewire/include \
    native/pipewire/engine.c \
    native/pipewire/graph.c \
    -o "$PKG/usr/libexec/amartya-multispeaker/multispeaker-engine" \
    $(pkg-config --cflags --libs libpipewire-0.3)

chmod 755 "$PKG/usr/libexec/amartya-multispeaker/multispeaker-engine"

echo "==> Installing Python application"

cp -a src/amartya_multispeaker \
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

cat > "$PKG/usr/lib/systemd/user/amartya-multispeaker.service" <<'SERVICE'
[Unit]
Description=Amartya MultiSpeaker audio engine
After=pipewire.service pipewire-pulse.service wireplumber.service
Wants=pipewire.service pipewire-pulse.service wireplumber.service

[Service]
Type=simple
ExecStart=/usr/libexec/amartya-multispeaker/multispeaker-engine
Restart=on-failure
RestartSec=2

[Install]
WantedBy=default.target
SERVICE

echo "==> Creating Debian metadata"

cat > "$PKG/DEBIAN/control" <<'CONTROL'
Package: amartya-multispeaker
Version: 0.1.0~pre3
Section: sound
Priority: optional
Architecture: amd64
Maintainer: Amartya Singh Namra
Depends: python3 (>= 3.10), python3-gi, gir1.2-gtk-4.0, pipewire, pipewire-pulse, wireplumber, pulseaudio-utils
Description: Amartya Multi-Speaker
 Multi-output audio routing for PipeWire.
 .
 Provides a graphical GTK interface and a persistent user-level
 PipeWire audio engine for simultaneous playback through multiple
 physical audio outputs.
CONTROL

cat > "$PKG/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
systemctl --user daemon-reload 2>/dev/null || true
exit 0
POSTINST

cat > "$PKG/DEBIAN/prerm" <<'PRERM'
#!/bin/sh
set -e
systemctl --user disable --now amartya-multispeaker.service 2>/dev/null || true
exit 0
PRERM

chmod 755 "$PKG/DEBIAN/postinst"
chmod 755 "$PKG/DEBIAN/prerm"

echo "==> Building Debian package"

find "$PKG" -exec touch --date="@${SOURCE_DATE_EPOCH}" {} +

dpkg-deb --build --root-owner-group \
    "$PKG" \
    "$DIST/amartya-multispeaker_0.1.0~pre3_amd64.deb"

echo
echo "==> Package created:"
ls -lh "$DIST/amartya-multispeaker_0.1.0~pre3_amd64.deb"
