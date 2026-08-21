#!/usr/bin/env python3
import json
import os
import re
import subprocess
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

APP_NAME = "Amartya Multi-Speaker"
SINK_NAME = "amartya_multi_speaker"
CONFIG = Path.home() / ".config" / "amartya-multispeaker" / "config.json"


def run(cmd):
    return subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def parse_sinks():
    p = run(["pactl", "list", "sinks", "short"])
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or "Unable to contact PipeWire PulseAudio.")
    sinks = []
    for line in p.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        try:
            idx = int(parts[0])
        except ValueError:
            continue
        name = parts[1]
        if name == SINK_NAME:
            continue
        sinks.append((idx, name))
    return sinks


def friendly(name):
    n = name
    n = re.sub(r"^alsa_output\\.", "", n)
    n = n.replace(".platform-", " ")
    n = n.replace("__", " ").replace("_", " ")
    n = re.sub(r"\\.sink$", "", n)
    n = n.replace("HiFi", "").replace("pci-", "PCI ")
    return " ".join(n.split())


def saved():
    try:
        return json.loads(CONFIG.read_text()).get("sinks", [])
    except Exception:
        return []


def save(names):
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps({"sinks": names}, indent=2))


def module_ids():
    p = run(["pactl", "list", "modules", "short"])
    if p.returncode != 0:
        return []
    ids = []
    for line in p.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[1] == "module-combine-sink":
            if len(parts) > 0 and parts[0].isdigit():
                ids.append(parts[0])
    return ids


def stop_existing():
    for mid in module_ids():
        # Only unload modules whose argument identifies our sink.
        details = run(["pactl", "list", "modules"])
        if details.returncode == 0:
            blocks = re.split(r"(?=Module #)", details.stdout)
            for block in blocks:
                if f"Module #{mid}" in block and SINK_NAME in block:
                    run(["pactl", "unload-module", mid])


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.amartya.MultiSpeaker")
        self.checks = []
        self.status = None

    def do_activate(self):
        win = Gtk.ApplicationWindow(application=self, title=APP_NAME)
        win.set_default_size(560, 520)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        root.set_margin_top(24); root.set_margin_bottom(24)
        root.set_margin_start(24); root.set_margin_end(24)
        win.set_child(root)

        title = Gtk.Label(label="Amartya Multi-Speaker")
        title.add_css_class("title-1")
        root.append(title)
        sub = Gtk.Label(label="Use multiple audio outputs as one speaker system")
        sub.add_css_class("dim-label")
        root.append(sub)

        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        root.append(self.listbox)

        buttons = Gtk.Box(spacing=10)
        root.append(buttons)
        refresh = Gtk.Button(label="Refresh")
        refresh.connect("clicked", lambda _: self.populate())
        buttons.append(refresh)
        self.toggle = Gtk.Button(label="Combine Speakers")
        self.toggle.connect("clicked", self.toggle_combine)
        buttons.append(self.toggle)
        stop = Gtk.Button(label="Stop")
        stop.connect("clicked", self.stop_combine)
        buttons.append(stop)

        self.status = Gtk.Label(label="Select 2–4 outputs.")
        self.status.set_wrap(True)
        self.status.add_css_class("dim-label")
        root.append(self.status)

        self.populate()
        win.present()

    def populate(self):
        while child := self.listbox.get_first_child():
            self.listbox.remove(child)
        self.checks = []
        try:
            sinks = parse_sinks()
        except Exception as e:
            self.status.set_text(str(e)); return
        old = saved()
        for _, name in sinks:
            row = Gtk.ListBoxRow()
            box = Gtk.Box(spacing=12)
            box.set_margin_top(10); box.set_margin_bottom(10)
            box.set_margin_start(12); box.set_margin_end(12)
            check = Gtk.CheckButton(label=friendly(name))
            check.set_active(name in old)
            box.append(check); row.set_child(box)
            self.listbox.append(row)
            self.checks.append((name, check))
        if not sinks:
            self.status.set_text("No output sinks detected.")
        else:
            self.status.set_text(f"{len(sinks)} outputs detected. Choose 2–4.")

    def selected(self):
        return [name for name, check in self.checks if check.get_active()]

    def stop_combine(self, _):
        stop_existing()
        self.status.set_text("Multi-Speaker stopped. Hardware outputs are untouched.")
        self.toggle.set_label("Combine Speakers")

    def toggle_combine(self, _):
        names = self.selected()
        if not 2 <= len(names) <= 4:
            self.status.set_text("Choose between 2 and 4 outputs.")
            return
        stop_existing()
        save(names)
        args = [
            "sink_name=" + SINK_NAME,
            "sink_properties=device.description=Amartya Multi-Speaker",
            "slaves=" + ",".join(names),
        ]
        p = run(["pactl", "load-module", "module-combine-sink"] + args)
        if p.returncode == 0:
            self.status.set_text("✓ Amartya Multi-Speaker is active. Select it as your output.")
            self.toggle.set_label("Recreate Multi-Speaker")
        else:
            self.status.set_text("Failed: " + p.stderr.strip())


def main():
    app = App()
    return app.run([])

if __name__ == "__main__":
    main()
