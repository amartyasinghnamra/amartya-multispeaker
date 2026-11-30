"""
Amartya Multi-Speaker GTK4 interface.

The UI intentionally knows only about AudioOutput objects and
the backend operations exposed to it.

PipeWire implementation details stay outside the UI.
"""

from __future__ import annotations

import subprocess
from typing import Callable

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Pango

from .audio.backend import AudioOutput
from .config import load_enabled_outputs


class DeviceRow(Gtk.Box):
    """Visual representation of one physical audio output."""

    def __init__(
        self,
        output: AudioOutput,
        enabled: bool,
        volume: int,
        on_enabled_changed: Callable[
            [AudioOutput, bool], None
        ],
        on_volume_changed: Callable[
            [AudioOutput, int], None
        ],
    ) -> None:
        super().__init__(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=8,
        )

        self.output = output
        self._updating_volume = False

        self.add_css_class("device-card")
        self.set_margin_top(4)
        self.set_margin_bottom(4)

        # ---------------------------------------------------------
        # Header
        # ---------------------------------------------------------

        header = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=14,
        )

        header.set_margin_top(14)
        header.set_margin_start(14)
        header.set_margin_end(14)

        # Device icon
        icon = Gtk.Image.new_from_icon_name(
            self._icon_name(output)
        )

        icon.set_pixel_size(42)
        icon.set_valign(Gtk.Align.CENTER)

        header.append(icon)

        # Name + description
        text_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=2,
        )

        text_box.set_hexpand(True)

        name = Gtk.Label(
            label=self._display_name(output)
        )

        name.set_halign(Gtk.Align.START)
        name.set_ellipsize(Pango.EllipsizeMode.END)
        name.add_css_class("device-name")

        description = Gtk.Label(
            label=self._description(output)
        )

        description.set_halign(Gtk.Align.START)
        description.set_ellipsize(Pango.EllipsizeMode.END)
        description.add_css_class("device-description")

        text_box.append(name)
        text_box.append(description)

        header.append(text_box)

        # Enable switch
        self.switch = Gtk.Switch()

        self.switch.set_active(enabled)
        self.switch.set_valign(Gtk.Align.CENTER)

        self.switch.connect(
            "state-set",
            self._on_switch_changed,
            on_enabled_changed,
        )

        header.append(self.switch)

        self.append(header)

        # ---------------------------------------------------------
        # Volume
        # ---------------------------------------------------------

        volume_box = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=10,
        )

        volume_box.set_margin_start(58)
        volume_box.set_margin_end(14)
        volume_box.set_margin_bottom(12)

        mute_button = Gtk.Button()

        mute_button.set_icon_name(
            "audio-volume-high-symbolic"
        )

        mute_button.add_css_class("flat")

        mute_button.connect(
            "clicked",
            self._toggle_mute,
        )

        self.mute_button = mute_button

        volume_box.append(mute_button)

        self.volume_scale = Gtk.Scale(
            orientation=Gtk.Orientation.HORIZONTAL,
        )

        self.volume_scale.set_range(0, 100)
        self.volume_scale.set_value(volume)
        self.volume_scale.set_draw_value(False)
        self.volume_scale.set_hexpand(True)

        self.volume_scale.connect(
            "value-changed",
            self._on_volume_changed,
            on_volume_changed,
        )

        volume_box.append(self.volume_scale)

        self.volume_label = Gtk.Label(
            label=f"{volume}%"
        )

        self.volume_label.set_width_chars(4)
        self.volume_label.set_halign(Gtk.Align.END)

        volume_box.append(self.volume_label)

        self.append(volume_box)

    # -------------------------------------------------------------
    # Device information
    # -------------------------------------------------------------

    @staticmethod
    def _display_name(output: AudioOutput) -> str:
        if output.display_name:
            return output.display_name

        return output.description or output.name

    @staticmethod
    def _description(output: AudioOutput) -> str:
        description = output.description or ""

        if description == output.display_name:
            return "Audio Output"

        return description

    @staticmethod
    def _icon_name(output: AudioOutput) -> str:
        text = (
            f"{output.name} "
            f"{output.description} "
            f"{output.display_name}"
        ).lower()

        if "bluetooth" in text or "bluez" in text:
            return "audio-headphones-symbolic"

        if "hdmi" in text or "displayport" in text:
            return "video-display-symbolic"

        if "usb" in text:
            return "audio-card-symbolic"

        if "headphone" in text:
            return "audio-headphones-symbolic"

        return "audio-speakers-symbolic"

    # -------------------------------------------------------------
    # Callbacks
    # -------------------------------------------------------------

    def _on_switch_changed(
        self,
        switch: Gtk.Switch,
        state: bool,
        callback: Callable[[AudioOutput, bool], None],
    ) -> bool:
        callback(self.output, state)
        return False

    def _on_volume_changed(
        self,
        scale: Gtk.Scale,
        callback: Callable[[AudioOutput, int], None],
    ) -> None:
        if self._updating_volume:
            return

        value = round(scale.get_value())

        self.volume_label.set_text(
            f"{value}%"
        )

        callback(
            self.output,
            value,
        )

    def _toggle_mute(
        self,
        button: Gtk.Button,
    ) -> None:
        value = round(
            self.volume_scale.get_value()
        )

        if value > 0:
            self._previous_volume = value

            self._updating_volume = True
            self.volume_scale.set_value(0)
            self._updating_volume = False

            self.volume_label.set_text("0%")

            self.mute_button.set_icon_name(
                "audio-volume-muted-symbolic"
            )

            self._set_volume(0)

        else:
            restore = getattr(
                self,
                "_previous_volume",
                100,
            )

            self._updating_volume = True
            self.volume_scale.set_value(restore)
            self._updating_volume = False

            self.volume_label.set_text(
                f"{restore}%"
            )

            self.mute_button.set_icon_name(
                "audio-volume-high-symbolic"
            )

            self._set_volume(restore)

    def _set_volume(
        self,
        value: int,
    ) -> None:
        """Apply physical sink volume immediately."""

        try:
            subprocess.run(
                [
                    "pactl",
                    "set-sink-volume",
                    self.output.name,
                    f"{value}%",
                ],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass


class MultiSpeakerWindow(Gtk.ApplicationWindow):
    """Main Multi-Speaker window."""

    def __init__(
        self,
        application: Gtk.Application,
        outputs: list[AudioOutput],
        backend: AudioBackend,
        refresh_callback: Callable[[], list[AudioOutput]] | None = None,
    ) -> None:
        self.backend = backend

        super().__init__(
            application=application,
            title="Amartya Multi-Speaker",
            default_width=620,
            default_height=700,
        )

        self.outputs = self._filter_outputs(outputs)
        self.refresh_callback = refresh_callback

        self.selected: set[str] = self._saved_selection(
            self.outputs,
            known=set(),
            previous=set(),
        )

        self.device_rows: dict[
            str,
            DeviceRow,
        ] = {}

        self._build_css()
        self._build_ui()

    # =============================================================
    # UI
    # =============================================================

    def _build_ui(self) -> None:
        root = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
        )

        self.set_child(root)

        # ---------------------------------------------------------
        # Header
        # ---------------------------------------------------------

        header = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=8,
        )

        header.set_margin_start(24)
        header.set_margin_end(18)
        header.set_margin_top(12)
        header.set_margin_bottom(10)

        title = Gtk.Label(
            label="Multi-Speaker"
        )

        title.add_css_class("window-title")
        title.set_hexpand(True)
        title.set_halign(Gtk.Align.START)

        header.append(title)

        refresh = Gtk.Button()

        refresh.set_icon_name(
            "view-refresh-symbolic"
        )

        refresh.add_css_class("flat")
        refresh.set_tooltip_text(
            "Refresh audio devices"
        )

        refresh.connect(
            "clicked",
            self._refresh_devices,
        )

        header.append(refresh)

        self.engine_switch = Gtk.Switch()
        self.engine_switch.set_valign(Gtk.Align.CENTER)
        self.engine_switch.set_tooltip_text(
            "Turn MultiSpeaker on or off"
        )

        self._engine_toggle_busy = True
        self.engine_switch.set_active(
            self.backend.is_multispeaker_active()
        )
        self._engine_toggle_busy = False

        self.engine_switch.connect(
            "state-set",
            self._on_engine_toggled,
        )

        header.append(self.engine_switch)

        root.append(header)

        # ---------------------------------------------------------
        # Scrollable content
        # ---------------------------------------------------------

        scrolled = Gtk.ScrolledWindow()

        scrolled.set_vexpand(True)
        scrolled.set_policy(
            Gtk.PolicyType.NEVER,
            Gtk.PolicyType.AUTOMATIC,
        )

        root.append(scrolled)

        content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=18,
        )

        content.set_margin_start(28)
        content.set_margin_end(28)
        content.set_margin_top(22)
        content.set_margin_bottom(22)

        scrolled.set_child(content)

        # ---------------------------------------------------------
        # Title
        # ---------------------------------------------------------

        title_box = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
        )

        title_text = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=4,
        )

        heading = Gtk.Label(
            label="Multi-Speaker"
        )

        heading.add_css_class("heading-large")
        heading.set_halign(Gtk.Align.START)

        subtitle = Gtk.Label(
            label=(
                "Use multiple audio outputs together "
                "as one speaker system."
            )
        )

        subtitle.add_css_class("subtitle")
        subtitle.set_halign(Gtk.Align.START)

        title_text.append(heading)
        title_text.append(subtitle)

        title_box.append(title_text)

        self.status_dot = Gtk.Label(
            label="● Active"
        )

        self.status_dot.add_css_class("status-active")
        self.status_dot.set_halign(Gtk.Align.END)
        self.status_dot.set_hexpand(True)

        title_box.append(self.status_dot)

        content.append(title_box)

        # ---------------------------------------------------------
        # Master volume
        # ---------------------------------------------------------

        master_card = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=16,
        )

        master_card.add_css_class("master-card")

        master_card.set_margin_top(2)

        icon = Gtk.Image.new_from_icon_name(
            "audio-volume-high-symbolic"
        )

        icon.set_pixel_size(32)

        master_card.append(icon)

        master_content = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=5,
        )

        master_content.set_hexpand(True)

        master_label = Gtk.Label(
            label="Multi-Speaker volume"
        )

        master_label.set_halign(Gtk.Align.START)
        master_label.add_css_class("master-label")

        master_content.append(master_label)

        master_row = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=10,
        )

        self.master_scale = Gtk.Scale(
            orientation=Gtk.Orientation.HORIZONTAL,
        )

        self.master_scale.set_range(0, 100)
        self.master_scale.set_value(85)
        self.master_scale.set_draw_value(False)
        self.master_scale.set_hexpand(True)

        self.master_scale.connect(
            "value-changed",
            self._on_master_volume_changed,
        )

        master_row.append(self.master_scale)

        self.master_value = Gtk.Label(
            label="85%"
        )

        self.master_value.set_width_chars(4)

        master_row.append(self.master_value)

        master_content.append(master_row)

        master_card.append(master_content)

        content.append(master_card)

        # ---------------------------------------------------------
        # Speakers heading
        # ---------------------------------------------------------

        speakers_heading = Gtk.Label(
            label="Speakers"
        )

        speakers_heading.add_css_class(
            "section-heading"
        )

        speakers_heading.set_halign(
            Gtk.Align.START
        )

        content.append(speakers_heading)

        # ---------------------------------------------------------
        # Device list
        # ---------------------------------------------------------

        self.device_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=4,
        )

        content.append(self.device_box)

        self._populate_devices()

        # ---------------------------------------------------------
        # Bottom status
        # ---------------------------------------------------------

        self.bottom_status = Gtk.Label()

        self.bottom_status.add_css_class(
            "bottom-status"
        )

        self.bottom_status.set_halign(
            Gtk.Align.START
        )

        content.append(self.bottom_status)

        self._update_status()

    # =============================================================
    # Devices
    # =============================================================

    @staticmethod
    def _saved_selection(
        outputs: list[AudioOutput],
        known: set[str],
        previous: set[str],
    ) -> set[str]:
        """
        Work out which outputs are switched on.

        With a saved choice, exactly the saved outputs are on (this
        is what the engine routes to). With no saved choice the
        engine uses every output, so every output is shown as on,
        including ones that appeared since the last refresh.
        """

        saved = load_enabled_outputs()

        if saved is not None:
            wanted = set(saved)
            return {o.name for o in outputs if o.name in wanted}

        return {
            o.name
            for o in outputs
            if o.name in previous or o.name not in known
        }

    @staticmethod
    def _filter_outputs(
        outputs: list[AudioOutput],
    ) -> list[AudioOutput]:
        """Never show MultiSpeaker as one of its own outputs."""

        return [
            output
            for output in outputs
            if output.name != "amartya_multispeaker"
        ]

    def _populate_devices(self) -> None:
        child = self.device_box.get_first_child()

        while child is not None:
            next_child = child.get_next_sibling()
            self.device_box.remove(child)
            child = next_child

        self.device_rows.clear()

        for output in self.outputs:
            row = DeviceRow(
                output=output,
                enabled=(
                    output.name in self.selected
                ),
                volume=self._get_volume(output),
                on_enabled_changed=(
                    self._device_enabled_changed
                ),
                on_volume_changed=(
                    self._device_volume_changed
                ),
            )

            self.device_rows[
                output.name
            ] = row

            self.device_box.append(row)

    # =============================================================
    # State
    # =============================================================

    def _device_enabled_changed(
        self,
        output: AudioOutput,
        enabled: bool,
    ) -> None:
        if enabled:
            self.selected.add(output.name)
        else:
            self.selected.discard(output.name)

        self._update_status()

        # Backend routing hook.
        self._notify_routing_change()

    def _device_volume_changed(
        self,
        output: AudioOutput,
        volume: int,
    ) -> None:
        """Apply an individual output volume through the audio backend."""

        self.backend.set_output_volume(
            output,
            volume,
        )

    def _on_master_volume_changed(
        self,
        scale: Gtk.Scale,
    ) -> None:
        value = round(
            scale.get_value()
        )

        self.master_value.set_text(
            f"{value}%"
        )

        # Apply master scaling to selected sinks.
        for output in self.outputs:
            if output.name not in self.selected:
                continue

            self._set_sink_volume(
                output,
                value,
            )

    def _set_sink_volume(
        self,
        output: AudioOutput,
        value: int,
    ) -> None:
        """Apply a sink volume through the audio backend."""

        self.backend.set_output_volume(
            output,
            value,
        )

    def _get_volume(
        self,
        output: AudioOutput,
    ) -> int:
        """Read an output volume through the audio backend."""

        return self.backend.get_output_volume(output)

    # =============================================================
    # Refresh
    # =============================================================

    def _refresh_devices(
        self,
        button: Gtk.Button,
    ) -> None:
        if self.refresh_callback is None:
            return

        try:
            outputs = self.refresh_callback()
        except Exception:
            return

        old_selected = set(
            self.selected
        )

        known = {
            output.name
            for output in self.outputs
        }

        self.outputs = self._filter_outputs(
            outputs
        )

        self.selected = self._saved_selection(
            self.outputs,
            known=known,
            previous=old_selected,
        )

        self._populate_devices()
        self._update_status()

    # =============================================================
    # MultiSpeaker on/off
    # =============================================================

    def _on_engine_toggled(
        self,
        switch: Gtk.Switch,
        state: bool,
    ) -> bool:
        if self._engine_toggle_busy:
            return False

        try:
            if state:
                self.backend.create_multispeaker(
                    [
                        output
                        for output in self.outputs
                        if output.name in self.selected
                    ]
                )
            else:
                self.backend.remove_multispeaker()
        except Exception:
            # Keep the switch in sync with what really happened.
            self._engine_toggle_busy = True
            switch.set_active(not state)
            self._engine_toggle_busy = False
            self._update_status()
            return True

        switch.set_state(state)
        self._update_status()
        return True

    # =============================================================
    # Routing
    # =============================================================

    def _notify_routing_change(self) -> None:
        """
        Notify the application core that the selected output set
        changed.

        This is intentionally kept separate from the GTK widgets.
        """

        application = self.get_application()

        callback = getattr(
            application,
            "routing_changed",
            None,
        )

        if callback is not None:
            callback(
                [
                    output
                    for output in self.outputs
                    if output.name in self.selected
                ]
            )

    # =============================================================
    # Status
    # =============================================================

    def _update_status(self) -> None:
        count = len(self.selected)

        engine_switch = getattr(self, "engine_switch", None)

        if engine_switch is not None and not engine_switch.get_active():
            self.status_dot.set_text("● Off")
            self.status_dot.remove_css_class("status-active")
            self.status_dot.add_css_class("status-idle")
            self.bottom_status.set_text(
                "○ MultiSpeaker is off"
            )

        elif count:
            self.status_dot.set_text(
                "● Active"
            )

            self.status_dot.remove_css_class(
                "status-idle"
            )

            self.status_dot.add_css_class(
                "status-active"
            )

            self.bottom_status.set_text(
                f"● MultiSpeaker is active  |  "
                f"{count} speakers selected"
            )

        else:
            self.status_dot.set_text(
                "● Idle"
            )

            self.status_dot.remove_css_class(
                "status-active"
            )

            self.status_dot.add_css_class(
                "status-idle"
            )

            self.bottom_status.set_text(
                "○ MultiSpeaker is idle  |  "
                "No speakers selected"
            )

    # =============================================================
    # CSS
    # =============================================================

    def _build_css(self) -> None:
        css = Gtk.CssProvider()

        css.load_from_data(
            b"""
            .window-title {
                font-size: 17px;
                font-weight: 700;
            }

            .heading-large {
                font-size: 30px;
                font-weight: 700;
            }

            .subtitle {
                opacity: 0.65;
                font-size: 15px;
            }

            .section-heading {
                font-size: 18px;
                font-weight: 700;
                margin-top: 4px;
            }

            .master-card {
                background-color: alpha(@theme_fg_color, 0.08);
                border-radius: 16px;
                padding: 16px;
            }

            .master-label {
                font-size: 16px;
                font-weight: 600;
            }

            .device-card {
                background-color: alpha(@theme_fg_color, 0.07);
                border-radius: 16px;
                margin-bottom: 8px;
            }

            .device-name {
                font-size: 17px;
                font-weight: 700;
            }

            .device-description {
                opacity: 0.60;
                font-size: 14px;
            }

            .status-active {
                color: #65c466;
                font-size: 16px;
                font-weight: 600;
            }

            .status-idle {
                opacity: 0.55;
                font-size: 16px;
                font-weight: 600;
            }

            .bottom-status {
                opacity: 0.70;
                font-size: 14px;
                margin-top: 4px;
            }

            scale trough {
                min-height: 6px;
            }

            scale highlight {
                min-height: 6px;
            }

            scale slider {
                min-width: 18px;
                min-height: 18px;
            }
            """
        )

        Gtk.StyleContext.add_provider_for_display(
            self.get_display(),
            css,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )
