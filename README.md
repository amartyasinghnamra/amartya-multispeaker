# MultiSpeaker

**Use all your available speakers together.**

MultiSpeaker is an independent Linux desktop utility for PipeWire systems. It turns multiple audio outputs into one virtual output so normal desktop applications can play through them together.

## Product

- **App name:** MultiSpeaker
- **Package name:** `amartya-multispeaker`
- **Application ID:** `io.amartya.MultiSpeaker`
- **Backend:** PipeWire via its PulseAudio compatibility server
- **Desktop:** independent of GNOME, KDE Plasma, XFCE, Cinnamon, etc.
- **GUI:** GTK4, following the desktop's GTK appearance rather than requiring a GNOME shell component

## MVP behavior

1. Detect available audio outputs.
2. Let the user select 2–4 outputs.
3. Create one virtual **Amartya MultiSpeaker** output.
4. Make it the desktop default output.
5. Restore the previous default when stopped.
6. Remember the selected outputs.

No root access is required for normal operation.

## Install development dependencies

```bash
sudo apt install python3 python3-gi gir1.2-gtk-4.0 pulseaudio-utils
```

## Run from source

```bash
python3 src/amartya_multispeaker.py
```

## Roadmap

- Robust PipeWire-native backend
- Automatic reconnection when a speaker disappears/reappears
- Per-output latency measurement and compensation
- Profiles
- Startup/restore support
- Better device icons and descriptions
- CLI for scripting and diagnostics
- `.deb` packaging
- Amartya OS PPA distribution

> MultiSpeaker combines speakers; it does not replace the acoustic role of a subwoofer.

## v0.1.0-pre1

First functional pre-release of Amartya MultiSpeaker.

### Included
- PipeWire-based MultiSpeaker virtual audio sink
- Simultaneous playback through multiple physical audio outputs
- Dynamic output discovery through PipeWire
- Persistent user-level systemd service
- Automatic startup with the user audio session

### Current limitations
- Graphical control interface is still under development.
- Output routing is currently automatic rather than fully user-selectable from the GUI.
- A brief startup synchronization offset may occur on first playback activation on some output paths.

This release is intended for developer and early-user testing.
