"""
MultiSpeaker application entry point.
"""

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

from .audio.pipewire import PipeWireBackend
from .config import load_enabled_outputs, save_enabled_outputs
from .window import MultiSpeakerWindow


class MultiSpeakerApplication(Gtk.Application):
    """Main GTK application."""

    def __init__(self) -> None:
        super().__init__(
            application_id="io.amartya.MultiSpeaker",
        )

        self.backend = PipeWireBackend()
        self.window = None
        self._restart_source = None

    def do_activate(self) -> None:
        if self.window is not None:
            self.window.present()
            return

        outputs = self.backend.list_outputs()

        self.window = MultiSpeakerWindow(
            application=self,
            outputs=outputs,
            backend=self.backend,
            refresh_callback=self.backend.list_outputs,
        )

        self.window.present()


    def routing_changed(self, outputs) -> None:
        """
        Called by the window when the selected outputs change.

        Saves the choice for the engine, then restarts the engine
        shortly afterwards (so quick successive clicks cause only
        one restart).
        """

        present = (
            {output.name for output in self.window.outputs}
            if self.window is not None
            else set()
        )

        # Keep saved speakers that are just disconnected right now
        # (for example a Bluetooth speaker that is switched off).
        previous = load_enabled_outputs() or []
        absent = [name for name in previous if name not in present]

        try:
            save_enabled_outputs(
                [output.name for output in outputs] + absent
            )
        except OSError:
            return

        if self._restart_source is not None:
            GLib.source_remove(self._restart_source)

        self._restart_source = GLib.timeout_add(
            500,
            self._apply_routing,
        )

    def _apply_routing(self) -> bool:
        self._restart_source = None

        try:
            if self.backend.is_multispeaker_active():
                self.backend.restart_multispeaker()
        except Exception:
            pass

        return GLib.SOURCE_REMOVE


def main() -> None:
    application = MultiSpeakerApplication()
    application.run()


if __name__ == "__main__":
    main()
