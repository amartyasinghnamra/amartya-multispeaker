Name:           amartya-multispeaker
Version:        0.1.0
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
install -D -m 0755 packaging/fedora/amartya-multispeaker-launcher \
    %{buildroot}%{_bindir}/amartya-multispeaker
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
* Thu Dec 11 2026 Amartya Singh Namra <maintainer@example.invalid> - 0.1.0-1
- Initial Fedora RPM packaging
