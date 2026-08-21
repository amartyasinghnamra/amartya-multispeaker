"""
MultiSpeaker main window.

This module contains the user interface.

The window deliberately knows nothing about PipeWire commands.
It receives AudioOutput objects from the audio backend and turns
them into user interface elements.

Architecture:

    PipeWireBackend
          ↓
      AudioOutput
          ↓
        Window
"""

import gi

gi.require_version("Gtk", "4.0")

from gi.repository import Gtk

from .audio.backend import AudioOutput


class MultiSpeakerWindow(Gtk.ApplicationWindow):
    """Main application window for MultiSpeaker."""

    def __init__(
        self,
        application: Gtk.Application,
        outputs: list[AudioOutput],
    ) -> None:
        super().__init__(
            application=application,
            title="MultiSpeaker",
            default_width=520,
            default_height=600,
        )

        self.outputs = outputs
        self.output_checkboxes: list[Gtk.CheckButton] = []

        self._build_ui()

    def _build_ui(self) -> None:
        """
        Build the complete window.

        We keep UI construction in a dedicated method so that
        future screens/preferences can be added without turning
        __init__ into a giant block of code.
        """

        main_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=18,
        )

        main_box.set_margin_top(24)
        main_box.set_margin_bottom(24)
        main_box.set_margin_start(24)
        main_box.set_margin_end(24)

        self.set_child(main_box)

        # ---------------------------------------------------------
        # Header
        # ---------------------------------------------------------

        title = Gtk.Label(label="MultiSpeaker")

        title.add_css_class("title-1")
        title.set_halign(Gtk.Align.START)

        main_box.append(title)

        subtitle = Gtk.Label(
            label="Use multiple speakers together as one audio system."
        )

        subtitle.set_wrap(True)
        subtitle.set_halign(Gtk.Align.START)
        subtitle.add_css_class("dim-label")

        main_box.append(subtitle)

        # ---------------------------------------------------------
        # Speaker list
        # ---------------------------------------------------------

        section_title = Gtk.Label(label="Available speakers")

        section_title.set_halign(Gtk.Align.START)
        section_title.add_css_class("heading")

        main_box.append(section_title)

        speaker_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=8,
        )

        for output in self.outputs:
            checkbox = Gtk.CheckButton(label=output.display_name)

            checkbox.set_halign(Gtk.Align.FILL)

            self.output_checkboxes.append(checkbox)
            speaker_box.append(checkbox)

        main_box.append(speaker_box)

        # ---------------------------------------------------------
        # Spacer
        # ---------------------------------------------------------

        spacer = Gtk.Box()
        spacer.set_vexpand(True)

        main_box.append(spacer)

        # ---------------------------------------------------------
        # Status
        # ---------------------------------------------------------

        self.status_label = Gtk.Label(
            label="MultiSpeaker is currently disabled."
        )

        self.status_label.set_wrap(True)
        self.status_label.set_halign(Gtk.Align.START)
        self.status_label.add_css_class("dim-label")

        main_box.append(self.status_label)

        # ---------------------------------------------------------
        # Enable button
        # ---------------------------------------------------------

        enable_button = Gtk.Button(label="Enable MultiSpeaker")

        enable_button.add_css_class("suggested-action")
        enable_button.set_hexpand(True)

        enable_button.connect(
            "clicked",
            self._on_enable_clicked,
        )

        main_box.append(enable_button)

    def _on_enable_clicked(
        self,
        button: Gtk.Button,
    ) -> None:
        """
        Handle the Enable button.

        For now this only reports the selected speakers.

        The actual PipeWire virtual sink will be implemented after
        the GUI is proven to work.
        """

        selected: list[str] = []

        for output, checkbox in zip(
            self.outputs,
            self.output_checkboxes,
        ):
            if checkbox.get_active():
                selected.append(output.description)

        if not selected:
            self.status_label.set_text(
                "Select at least two speakers first."
            )
            return

        self.status_label.set_text(
            "Selected: " + ", ".join(selected)
        )
