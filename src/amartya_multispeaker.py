#!/usr/bin/env python3
"""Amartya MultiSpeaker - desktop-independent GTK4 frontend for PipeWire audio grouping."""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

APP_ID = "io.amartya.MultiSpeaker"
APP_NAME = "MultiSpeaker"
SINK_NAME = "amartya_multispeaker"
SINK_DESCRIPTION = "Amartya MultiSpeaker"
CONFIG_PATH = Path.home() / ".config" / "amartya-multispeaker" / "config.json"


@dataclass(frozen=True)
class Sink:
    name: str
    description: str
    state: str = ""


def run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, text=True, capture_output=True, check=False)


def pactl(*args: str) -> subprocess.CompletedProcess[str]:
    return run(["pactl", *args])


def load_config() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text())
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def save_config(config: dict) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, indent=2) + "\n")


def friendly_name(name: str) -> str:
    if name == SINK_NAME:
        return SINK_DESCRIPTION
    text = name
    text = re.sub(r"^alsa_output\.", "", text)
    text = text.replace(".platform-", " ")
    text = text.replace("__", " ").replace("_", " ")
    text = re.sub(r"\.sink$", "", text)
    text = re.sub(r"\bpci-[0-9a-f:]+\b", "", text, flags=re.I)
    text = re.sub(r"\s+", " ", text).strip()
    return text or name


def list_sinks() -> list[Sink]:
    result = pactl("list", "sinks", "short")
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "Could not connect to PipeWire.")

    sinks: list[Sink] = []
    for line in result.stdout.splitlines():
        fields = line.split("\t")
        if len(fields) < 5:
            continue
        name = fields[1]
        if name == SINK_NAME:
            continue
        sinks.append(Sink(name=name, description=friendly_name(name), state=fields[4]))
    return sinks


def default_sink() -> str:
    result = pactl("get-default-sink")
    return result.stdout.strip() if result.returncode == 0 else ""


def combine_module_id() -> str | None:
    result = pactl("list", "modules", "short")
    if result.returncode:
        return None
    for line in result.stdout.splitlines():
        fields = line.split("\t", 2)
        if len(fields) >= 3 and fields[1] == "module-combine-sink" and SINK_NAME in fields[2]:
            return fields[0]
    return None


def stop_combined() -> None:
    module_id = combine_module_id()
    if module_id is not None:
        pactl("unload-module", module_id)


class MultiSpeakerWindow(Gtk.ApplicationWindow):
    def __init__(self, app: Gtk.Application):
        super().__init__(application=app, title=APP_NAME)
        self.set_default_size(620, 560)
        self.set_resizable(False)
        self.checks: dict[str, Gtk.CheckButton] = {}
        self.status = Gtk.Label()
        self.status.set_wrap(True)
        self.status.set_xalign(0)
        self.saved = load_config()
        self.previous_default = self.saved.get("previous_default", "")

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        root.set_margin_top(28)
        root.set_margin_bottom(28)
        root.set_margin_start(28)
        root.set_margin_end(28)
        self.set_child(root)

        title = Gtk.Label(label=APP_NAME)
        title.add_css_class("title-1")
        root.append(title)

        subtitle = Gtk.Label(label="Use multiple speakers as one system")
        subtitle.add_css_class("dim-label")
        root.append(subtitle)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        self.listbox.add_css_class("boxed-list")
        root.append(self.listbox)

        actions = Gtk.Box(spacing=10)
        root.append(actions)

        refresh = Gtk.Button(label="Refresh")
        refresh.connect("clicked", lambda _: self.refresh())
        actions.append(refresh)

        self.combine_button = Gtk.Button(label="Combine Speakers")
        self.combine_button.add_css_class("suggested-action")
        self.combine_button.connect("clicked", self.combine)
        actions.append(self.combine_button)

        self.stop_button = Gtk.Button(label="Stop")
        self.stop_button.connect("clicked", self.stop)
        actions.append(self.stop_button)

        root.append(self.status)
        self.refresh()

    def set_status(self, text: str) -> None:
        self.status.set_text(text)

    def refresh(self) -> None:
        while child := self.listbox.get_first_child():
            self.listbox.remove(child)
        self.checks.clear()

        try:
            sinks = list_sinks()
        except RuntimeError as exc:
            self.set_status(str(exc))
            return

        selected = set(self.saved.get("sinks", []))
        for sink in sinks:
            check = Gtk.CheckButton(label=sink.description)
            check.set_active(sink.name in selected)
            self.checks[sink.name] = check

            row = Gtk.ListBoxRow()
            row.set_child(check)
            self.listbox.append(row)

        active = combine_module_id() is not None
        self.combine_button.set_label("Recreate MultiSpeaker" if active else "Combine Speakers")
        self.set_status(f"{len(sinks)} audio outputs available. Select 2–4 speakers.")

    def selected(self) -> list[str]:
        return [name for name, check in self.checks.items() if check.get_active()]

    def combine(self, _button: Gtk.Button) -> None:
        selected = self.selected()
        if not 2 <= len(selected) <= 4:
            self.set_status("Select between 2 and 4 speakers.")
            return

        old_default = default_sink()
        stop_combined()

        args = [
            f"sink_name={SINK_NAME}",
            f"sink_properties=device.description='{SINK_DESCRIPTION}'",
            "slaves=" + ",".join(selected),
        ]
        result = pactl("load-module", "module-combine-sink", *args)
        if result.returncode:
            self.set_status("Could not create MultiSpeaker: " + result.stderr.strip())
            return

        if old_default and old_default != SINK_NAME:
            self.previous_default = old_default
        pactl("set-default-sink", SINK_NAME)
        self.saved = {"sinks": selected, "previous_default": self.previous_default}
        save_config(self.saved)
        self.combine_button.set_label("Recreate MultiSpeaker")
        self.set_status("✓ MultiSpeaker is active. All selected outputs now receive desktop audio.")

    def stop(self, _button: Gtk.Button) -> None:
        stop_combined()
        if self.previous_default:
            pactl("set-default-sink", self.previous_default)
        self.set_status("MultiSpeaker stopped. Your hardware outputs are untouched.")
        self.combine_button.set_label("Combine Speakers")


class MultiSpeakerApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self) -> None:
        win = self.props.active_window
        if win is None:
            win = MultiSpeakerWindow(self)
        win.present()


def main() -> int:
    return MultiSpeakerApp().run(None)


if __name__ == "__main__":
    raise SystemExit(main())
