"""
MultiSpeaker application entry point.

This module starts GTK and connects the graphical application
to the audio backend.

Architecture:

    app.py
       ↓
    PipeWireBackend
       ↓
    AudioOutput objects
       ↓
    MultiSpeakerWindow
"""

import gi

gi.require_version("Gtk", "4.0")

from gi.repository import Gtk

from .audio.pipewire import PipeWireBackend
from .window import MultiSpeakerWindow


class MultiSpeakerApplication(Gtk.Application):
    """Main GTK application."""

    def __init__(self) -> None:
        super().__init__(
            application_id="io.amartya.MultiSpeaker",
        )

    def do_activate(self) -> None:
        """Create and display the main application window."""

        backend = PipeWireBackend()
        outputs = backend.list_outputs()

        window = MultiSpeakerWindow(
            application=self,
            outputs=outputs,
        )

        window.present()


def main() -> None:
    """Start MultiSpeaker."""

    application = MultiSpeakerApplication()

    application.run()


if __name__ == "__main__":
    main()
