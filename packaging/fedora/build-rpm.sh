#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VERSION="$(sed -n 's/^version = "\([^"]*\)"/\1/p' "$ROOT/pyproject.toml" | head -n1)"
VERSION="${VERSION:-0.1.0}"
RPM_TOP="${RPM_TOPDIR:-$ROOT/dist/rpmbuild}"
SOURCES="$RPM_TOP/SOURCES"
SPECS="$RPM_TOP/SPECS"
BUILD="$RPM_TOP/BUILD"
RPMS="$RPM_TOP/RPMS"
SRPMS="$RPM_TOP/SRPMS"

for tool in rpmbuild gcc pkg-config python3 tar; do
    command -v "$tool" >/dev/null 2>&1 || {
        echo "Missing build tool: $tool" >&2
        exit 1
    }
done

pkg-config --exists libpipewire-0.3 || {
    echo "PipeWire development files not found (pkg-config libpipewire-0.3)." >&2
    exit 1
}

mkdir -p "$SOURCES" "$SPECS" "$BUILD" "$RPMS" "$SRPMS"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

STAGE="$TMP/amartya-multispeaker-$VERSION"
mkdir -p "$STAGE"
cp -a "$ROOT"/. "$STAGE"/
rm -rf "$STAGE/.git" "$STAGE/dist" "$STAGE/packaging/.build"
find "$STAGE" -type d -name __pycache__ -prune -exec rm -rf {} +

tar --sort=name --owner=0 --group=0 --numeric-owner \
    --mtime="@${SOURCE_DATE_EPOCH:-0}" \
    -czf "$SOURCES/amartya-multispeaker-$VERSION.tar.gz" \
    -C "$TMP" "amartya-multispeaker-$VERSION"

cat > "$SPECS/amartya-multispeaker.spec" <<'SPEC'
Name:           amartya-multispeaker
Version:        VERSION_PLACEHOLDER
Release:        1%{?dist}
Summary:        Multi-output audio routing for PipeWire
License:        GPL-3.0-or-later
URL:            https://github.com/amartyasinghnamra/amartya-multispeaker
Source0:        %{name}-%{version}.tar.gz
BuildRequires:  gcc
BuildRequires:  pkgconf-pkg-config
BuildRequires:  pipewire-devel
BuildRequires:  python3-devel
Requires:       python3 >= 3.10
Requires:       python3-gobject
Requires:       gtk4
Requires:       pipewire
Requires:       pipewire-pulseaudio
Requires:       wireplumber
Requires:       pulseaudio-utils
BuildArch:      x86_64

%description
Amartya Multi-Speaker combines multiple physical audio outputs into
one virtual PipeWire output, with a GTK4 graphical interface and a
persistent user-level native audio engine.

%prep
%autosetup

%build
gcc -Inative/pipewire/include \
    native/pipewire/engine.c native/pipewire/graph.c \
    -o multispeaker-engine \
    $(pkg-config --cflags --libs libpipewire-0.3)

%install
install -D -m 0755 multispeaker-engine \
    %{buildroot}%{_libexecdir}/amartya-multispeaker/multispeaker-engine

install -d %{buildroot}%{_libdir}/python3.*/site-packages
cp -a src/amartya_multispeaker \
    %{buildroot}%{_libdir}/python3.*/site-packages/

install -D -m 0755 /dev/null \
    %{buildroot}%{_bindir}/amartya-multispeaker
cat > %{buildroot}%{_bindir}/amartya-multispeaker <<'LAUNCHER'
#!/bin/sh
exec /usr/bin/python3 -c 'from amartya_multispeaker.app import main; main()'
LAUNCHER

install -D -m 0644 systemd/amartya-multispeaker.service \
    %{buildroot}%{_userunitdir}/amartya-multispeaker.service
install -D -m 0644 packaging/desktop/io.amartya.MultiSpeaker.desktop \
    %{buildroot}%{_datadir}/applications/io.amartya.MultiSpeaker.desktop
install -D -m 0644 packaging/icons/hicolor/scalable/apps/io.amartya.MultiSpeaker.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/io.amartya.MultiSpeaker.svg
install -D -m 0644 LICENSE \
    %{buildroot}%{_licensedir}/%{name}/LICENSE

%files
%{_bindir}/amartya-multispeaker
%{_libexecdir}/amartya-multispeaker/multispeaker-engine
%{_libdir}/python3.*/site-packages/amartya_multispeaker/
%{_userunitdir}/amartya-multispeaker.service
%{_datadir}/applications/io.amartya.MultiSpeaker.desktop
%{_datadir}/icons/hicolor/scalable/apps/io.amartya.MultiSpeaker.svg
%license %{_licensedir}/%{name}/LICENSE

%post
%{_bindir}/systemctl --global enable amartya-multispeaker.service >/dev/null 2>&1 || :

%preun
if [ "$1" -eq 0 ]; then
    %{_bindir}/systemctl --global disable amartya-multispeaker.service >/dev/null 2>&1 || :
fi

%postun
%{_bindir}/systemctl --global daemon-reload >/dev/null 2>&1 || :

%changelog
* Thu Dec 11 2026 Amartya Singh Namra <maintainer@example.invalid> - VERSION_PLACEHOLDER-1
- Initial Fedora RPM packaging
SPEC

sed -i "s/VERSION_PLACEHOLDER/$VERSION/g" "$SPECS/amartya-multispeaker.spec"

rpmbuild -ba \
    --define "_topdir $RPM_TOP" \
    "$SPECS/amartya-multispeaker.spec"

mkdir -p "$ROOT/dist"
find "$RPMS" -type f -name '*.rpm' -exec cp -f {} "$ROOT/dist/" \;
find "$SRPMS" -type f -name '*.src.rpm' -exec cp -f {} "$ROOT/dist/" \;

echo
echo "RPM build complete. Artifacts:"
find "$ROOT/dist" -maxdepth 1 -type f \( -name '*.rpm' -o -name '*.src.rpm' \) -print
