# Fedora packaging

This directory contains native RPM packaging for Fedora. It does not change
the Debian builder or the application runtime.

## Build dependencies

```bash
sudo dnf install gcc make pkgconf-pkg-config pipewire-devel python3-devel \
    rpm-build python3-gobject gtk4 pipewire pipewire-pulseaudio \
    wireplumber pulseaudio-utils
```

## Build an RPM

From the repository root:

```bash
./packaging/fedora/build-rpm.sh
```

The builder creates RPM and source RPM artifacts under `dist/`.

## Install

Use the RPM produced for the current Fedora release and architecture:

```bash
sudo dnf install ./dist/amartya-multispeaker-*.rpm
```

Launch from the application menu or run:

```bash
amartya-multispeaker
```

The package installs a user systemd unit. It is enabled globally for user
sessions; it runs as the logged-in user, not as root.

Check the engine with:

```bash
systemctl --user status amartya-multispeaker.service
```

## Remove

```bash
sudo dnf remove amartya-multispeaker
```

User configuration under `~/.config/amartya-multispeaker/` is not removed
by uninstalling the RPM.

## Runtime notes

The app requires a running PipeWire session with PipeWire's PulseAudio
compatibility service and WirePlumber. Ensure those user services are
active in the desktop session. No root daemon is required for audio routing.
