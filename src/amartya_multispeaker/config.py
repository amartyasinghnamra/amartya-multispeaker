"""
MultiSpeaker user configuration.

The only setting stored is which outputs MultiSpeaker routes to.
It is shared with the native engine through a plain text file:

    $XDG_CONFIG_HOME/amartya-multispeaker/outputs.conf
    (default: ~/.config/amartya-multispeaker/outputs.conf)

One PipeWire node name per line; blank lines and lines starting
with '#' are ignored.

    file missing  -> the engine routes to ALL outputs
    file present  -> the engine routes ONLY to the listed outputs
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Iterable

_HEADER = (
    "# Amartya Multi-Speaker: outputs to play through.\n"
    "# One PipeWire node name per line. Edited by the app.\n"
)


def outputs_file() -> Path:
    """Return the path of the outputs config file."""

    base = os.environ.get("XDG_CONFIG_HOME", "")

    if base and os.path.isabs(base):
        root = Path(base)
    else:
        root = Path.home() / ".config"

    return root / "amartya-multispeaker" / "outputs.conf"


def load_enabled_outputs() -> list[str] | None:
    """
    Return the saved output names, or None if nothing was saved yet
    (meaning "use all outputs").
    """

    try:
        text = outputs_file().read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError):
        return None

    names: list[str] = []

    for line in text.splitlines():
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        if line not in names:
            names.append(line)

    return names


def save_enabled_outputs(names: Iterable[str]) -> None:
    """Atomically save the list of enabled output names."""

    path = outputs_file()
    path.parent.mkdir(parents=True, exist_ok=True)

    unique: list[str] = []

    for name in names:
        # One name per line: never let a name break the format.
        if not name or any(ord(c) < 32 for c in name):
            continue

        if name not in unique:
            unique.append(name)

    fd, tmp = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=".outputs.",
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(_HEADER)
            for name in unique:
                handle.write(name + "\n")

        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
