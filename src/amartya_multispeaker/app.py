"""
MultiSpeaker application entry point.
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

        self.backend = PipeWireBackend()
        self.window = None

    def do_activate(self) -> None:
        if self.window is not None:
            self.window.present()
            return

        outputs = self.backend.list_outputs()

        self.window = MultiSpeakerWindow(
            application=self,
            outputs=outputs,
            backend=self.backend,
        )

        self.window.present()


def main() -> None:
    application = MultiSpeakerApplication()
    application.run()


if __name__ == "__main__":
    main()
