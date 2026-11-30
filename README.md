# Amartya Multi-Speaker

**Use multiple audio outputs together as one speaker system.**

Amartya Multi-Speaker is a Linux desktop application that combines
multiple physical audio outputs into a single virtual PipeWire audio
system.

It provides a graphical interface for selecting and controlling
multiple speakers while a persistent native PipeWire engine handles
the audio routing.
<p align="center">
  <img
    src="https://github.com/user-attachments/assets/02fd1206-9afe-4b90-9332-946581a690aa"
    alt="Amartya Multi-Speaker"
    width="1920"
  />
</p>

## Features

- Multiple simultaneous audio outputs
- GTK4 graphical interface
- PipeWire-based audio routing
- Virtual `MultiSpeaker` audio output
- Individual output volume control
- Master Multi-Speaker volume control
- Audio output discovery and refresh
- Persistent user-level PipeWire engine
- systemd user-service integration
- Desktop application entry
- Application icon
- Native Debian package
- Reproducible Debian package builds

## Architecture

```text
                 Amartya Multi-Speaker
                          │
             ┌────────────┴────────────┐
             │                         │
        GTK4 GUI                 Native engine
             │                         │
             └────────────┬────────────┘
                          │
                       PipeWire
                          │
             ┌────────────┼────────────┐
             │            │            │
          Speaker 1    Speaker 2    Speaker N
```

The graphical application is implemented in Python/GTK4.

The persistent audio engine is implemented in C against PipeWire.

The engine runs as a user-level systemd service and does not require
root access for normal operation.

## Package

- **Application name:** Amartya Multi-Speaker
- **Package name:** `amartya-multispeaker`
- **Application ID:** `io.amartya.MultiSpeaker`
- **Current version:** `0.1.0-pre3`
- **Architecture:** `amd64`

## Requirements

Runtime:

- Linux
- Python 3
- GTK4
- PyGObject
- PipeWire
- pipewire-pulse
- WirePlumber
- PulseAudio compatibility utilities

Build:

- GCC
- `pkg-config`
- PipeWire development headers
- Python build tooling
- `dpkg-deb`

On Debian/Ubuntu-based systems:

```bash
sudo apt install \
    python3 \
    python3-gi \
    gir1.2-gtk-4.0 \
    pulseaudio-utils \
    pipewire \
    pipewire-pulse \
    wireplumber \
    gcc \
    pkg-config \
    libpipewire-0.3-dev \
    dpkg-dev
```

## Building the Debian package

The repository contains a self-contained Debian package builder:

```bash
./packaging/build-deb.sh
```

The generated package is placed in:

```text
dist/
```

For example:

```text
dist/amartya-multispeaker_0.1.0~pre6_amd64.deb
```

## Installing

Install the generated package with:

```bash
sudo apt install ./dist/amartya-multispeaker_0.1.0~pre6_amd64.deb
```

After installation, the application is available as:

```bash
amartya-multispeaker
```

It also appears as a normal desktop application through the installed
`.desktop` entry.

## Audio engine

The native PipeWire engine is installed at:

```text
/usr/libexec/amartya-multispeaker/multispeaker-engine
```

The user-level systemd service is:

```text
amartya-multispeaker.service
```

Inspect it with:

```bash
systemctl --user status amartya-multispeaker.service
```

The service operates inside the user's PipeWire session.

## Choosing which speakers are used

The app saves your choice to:

```text
~/.config/amartya-multispeaker/outputs.conf
```

It is a plain text file with one PipeWire output name per line
(lines starting with `#` are comments). The audio engine reads it
when it starts:

- no file: MultiSpeaker plays through **all** outputs
- file present: MultiSpeaker plays **only** through the listed outputs

You normally never edit it by hand. The app rewrites it and restarts
the engine whenever you switch a speaker on or off. Names can be
listed with `pactl list sinks short`.

## Reproducible builds

The Debian package build is designed to be reproducible.

The build system sets `SOURCE_DATE_EPOCH` and normalizes generated
package file timestamps before creating the Debian archive.

The build has been verified to produce identical Debian packages
byte-for-byte when run repeatedly from the same source tree.

Verify reproducibility with:

```bash
./packaging/build-deb.sh
cp dist/amartya-multispeaker_0.1.0~pre6_amd64.deb /tmp/build-1.deb

./packaging/build-deb.sh

cmp -s \
    /tmp/build-1.deb \
    dist/amartya-multispeaker_0.1.0~pre6_amd64.deb \
    && echo "BYTE-FOR-BYTE REPRODUCIBLE"
```

## Volume control

Multi-Speaker provides two levels of volume control.

The system volume acts as the overall audio level, while each selected
output can be controlled independently relative to the Multi-Speaker
output.

Conceptually:

```text
System volume
      ↓
Multi-Speaker level
      ↓
Individual output level
      ↓
Physical output
```

## Development

The source tree is organized into several layers:

```text
src/
└── amartya_multispeaker/
    ├── app.py
    ├── window.py
    ├── audio/
    └── core/

native/
└── pipewire/
    ├── engine.c
    ├── graph.c
    ├── observer.c
    └── include/

packaging/
├── build-deb.sh
└── desktop/

systemd/
└── amartya-multispeaker.service
```

## Project status

**v0.1.0-pre3 — development release**

The current release provides the core Multi-Speaker application,
graphical interface, persistent PipeWire engine, desktop integration,
Debian packaging, and reproducible package generation.

The project is still under active development.

## Roadmap

Planned improvements include:

- More robust device reconnection
- Automatic handling of speakers appearing/disappearing
- Per-output latency measurement and compensation
- Profiles
- Improved device metadata and icons
- CLI tools for diagnostics and scripting
- Wider distribution through Amartya OS packaging infrastructure

## Part of Amartya OS

Amartya Multi-Speaker is being developed as a component of the
**Amartya OS** ecosystem while remaining usable as an independent
Linux application.

## License

Amartya Multi-Speaker is free software, licensed under the
GNU General Public License v3.0 or later (GPL-3.0-or-later).
See `LICENSE` for the full text.
