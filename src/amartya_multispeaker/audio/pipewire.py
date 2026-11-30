"""
PipeWire audio backend.

This module connects MultiSpeaker to PipeWire through its
PulseAudio compatibility interface.

The backend keeps machine-readable names separate from the
human-readable names shown in the GUI.
"""

import re
import subprocess

from .backend import (
    AudioBackend,
    AudioOutput,
    BackendCapability,
)


class PipeWireBackend(AudioBackend):
    """Audio backend implementation using PipeWire's pactl interface."""

    def capabilities(self) -> set[BackendCapability]:
        """
        Return the capabilities currently implemented by this backend.

        We deliberately advertise only functionality that has
        actually been implemented.
        """

        return {
            BackendCapability.LIST_OUTPUTS,
            BackendCapability.CREATE_MULTISPEAKER,
            BackendCapability.REMOVE_MULTISPEAKER,
            BackendCapability.GET_OUTPUT_VOLUME,
            BackendCapability.SET_OUTPUT_VOLUME,
        }

    def _run(self, *command: str) -> str:
        """Run a system command and return its standard output."""

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
        )

        return result.stdout

    @staticmethod
    def _make_display_name(description: str) -> str:
        """Create a concise name for the GUI."""

        if description.endswith(" Speaker"):
            return "Laptop Speaker"

        match = re.search(
            r"HDMI / DisplayPort (\d+) Output$",
            description,
        )

        if match:
            return f"DisplayPort {match.group(1)}"

        return description

    def list_outputs(self) -> list[AudioOutput]:
        """Discover audio outputs currently known to PipeWire."""

        output = self._run("pactl", "list", "sinks")

        devices: list[AudioOutput] = []

        current_name: str | None = None
        current_description: str | None = None
        current_index: int | None = None

        for line in output.splitlines():
            stripped = line.strip()

            if stripped.startswith("Sink #"):
                if current_name is not None:
                    description = (
                        current_description or current_name
                    )

                    devices.append(
                        AudioOutput(
                            name=current_name,
                            description=description,
                            display_name=self._make_display_name(
                                description
                            ),
                            index=current_index,
                        )
                    )

                current_name = None
                current_description = None
                current_index = int(
                    stripped.removeprefix("Sink #")
                )

            elif stripped.startswith("Name:"):
                current_name = (
                    stripped.removeprefix("Name:").strip()
                )

            elif stripped.startswith("Description:"):
                current_description = (
                    stripped.removeprefix("Description:").strip()
                )

        if current_name is not None:
            description = (
                current_description or current_name
            )

            devices.append(
                AudioOutput(
                    name=current_name,
                    description=description,
                    display_name=self._make_display_name(
                        description
                    ),
                    index=current_index,
                )
            )

        return devices

    def get_output_volume(
        self,
        output: AudioOutput,
    ) -> int:
        """Return the current sink volume as a percentage."""

        try:
            result = subprocess.run(
                [
                    "pactl",
                    "get-sink-volume",
                    output.name,
                ],
                capture_output=True,
                text=True,
                check=False,
            )

            for token in result.stdout.split():
                if token.endswith("%"):
                    return int(token.rstrip("%"))

        except (OSError, ValueError):
            pass

        return 100

    def set_output_volume(
        self,
        output: AudioOutput,
        volume: int,
    ) -> None:
        """Set one sink's volume."""

        volume = max(0, min(150, int(volume)))

        try:
            subprocess.run(
                [
                    "pactl",
                    "set-sink-volume",
                    output.name,
                    f"{volume}%",
                ],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass

    ENGINE_SERVICE = "amartya-multispeaker.service"

    def _engine(self, action: str) -> bool:
        """Run a systemctl --user action on the engine service."""

        try:
            result = subprocess.run(
                ["systemctl", "--user", action, self.ENGINE_SERVICE],
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError:
            return False

        return result.returncode == 0

    def create_multispeaker(
        self,
        outputs: list[AudioOutput],
    ) -> None:
        """
        Turn the MultiSpeaker virtual output on.

        The native engine owns the virtual sink, so enabling it
        means starting the engine service.
        """

        if not self._engine("start"):
            raise RuntimeError(
                "Could not start the MultiSpeaker engine"
            )

    def remove_multispeaker(self) -> None:
        """Turn the MultiSpeaker virtual output off."""

        if not self._engine("stop"):
            raise RuntimeError(
                "Could not stop the MultiSpeaker engine"
            )

    def restart_multispeaker(self) -> None:
        """Restart the engine so it re-reads the selected outputs."""

        if not self._engine("restart"):
            raise RuntimeError(
                "Could not restart the MultiSpeaker engine"
            )

    def is_multispeaker_active(self) -> bool:
        """Return True if the engine service is running."""

        return self._engine("is-active")

    def set_default_output(
        self,
        output: AudioOutput,
    ) -> None:
        """Set an output as the system default."""

        raise NotImplementedError

    def get_default_output(self) -> AudioOutput | None:
        """Return the current default output."""

        raise NotImplementedError
