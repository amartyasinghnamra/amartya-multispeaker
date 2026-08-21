"""
Elastic audio-device manager.

The DeviceManager maintains a persistent registry of audio outputs.

Important distinction:

    known
        We have seen this device before.

    available
        The device is currently present in the audio graph.

    enabled
        The user wants MultiSpeaker to use this device.

A device may therefore be:

    known=True
    available=False
    enabled=True

That means:

    "The user wants this device, but it is currently disconnected."

When the device returns, its previous preference is automatically
restored.

This is the foundation of MultiSpeaker's elastic device discovery.
"""

from dataclasses import dataclass

from ..audio.backend import AudioBackend, AudioOutput


@dataclass
class DeviceState:
    """
    Persistent state associated with one physical audio output.

    The dictionary key used by DeviceManager is the output's stable
    backend identity, not its temporary numeric PipeWire object ID.
    """

    output: AudioOutput
    available: bool = True
    enabled: bool = False


class DeviceManager:
    """
    Maintain an elastic registry of audio outputs.

    The manager intentionally does not create PipeWire links.
    It only maintains knowledge about devices and user preferences.
    """

    def __init__(self, backend: AudioBackend) -> None:
        self.backend = backend

        # Stable device identity -> persistent state.
        self.devices: dict[str, DeviceState] = {}

    def refresh(self) -> list[DeviceState]:
        """
        Reconcile the registry with the current audio graph.

        This operation is deliberately idempotent:

        Running refresh() repeatedly should not reset user choices.

        New device:
            Create a new registry entry.

        Existing device:
            Update its current backend information.

        Missing device:
            Mark it unavailable, but KEEP its state.
        """

        current_outputs = self.backend.list_outputs()

        current_ids = {
            self._identity(output)
            for output in current_outputs
        }

        # First mark previously known devices that disappeared.
        for identity, state in self.devices.items():
            if identity not in current_ids:
                state.available = False

        # Then reconcile currently present devices.
        for output in current_outputs:
            identity = self._identity(output)

            existing = self.devices.get(identity)

            if existing is None:
                # We have never seen this device before.
                self.devices[identity] = DeviceState(
                    output=output,
                    available=True,
                    enabled=False,
                )
            else:
                # The device returned or its backend metadata changed.
                #
                # Crucially, we DO NOT reset `enabled`.
                existing.output = output
                existing.available = True

        return list(self.devices.values())

    @staticmethod
    def _identity(output: AudioOutput) -> str:
        """
        Return the stable identity used by the registry.

        AudioOutput.name is the backend's machine-readable identity.

        The numeric `index` is intentionally NOT used because PipeWire
        object IDs can change when devices disappear and reappear.
        """

        return output.name

    def set_enabled(
        self,
        output_name: str,
        enabled: bool,
    ) -> None:
        """
        Change the user's routing preference.

        The preference is retained even if the device is currently
        unavailable.
        """

        identity = self._find_identity(output_name)

        self.devices[identity].enabled = enabled

    def _find_identity(self, output_name: str) -> str:
        """
        Resolve a backend output name to its registry identity.
        """

        for identity, state in self.devices.items():
            if state.output.name == output_name:
                return identity

        raise KeyError(
            f"Unknown audio output: {output_name}"
        )

    def enabled_outputs(self) -> list[AudioOutput]:
        """
        Return outputs that should currently receive MultiSpeaker audio.

        A device must satisfy BOTH conditions:

            enabled == True
            available == True
        """

        return [
            state.output
            for state in self.devices.values()
            if state.enabled and state.available
        ]

    def available_outputs(self) -> list[AudioOutput]:
        """Return all outputs currently available."""

        return [
            state.output
            for state in self.devices.values()
            if state.available
        ]

    def unavailable_outputs(self) -> list[AudioOutput]:
        """
        Return known devices that are currently unavailable.

        These can later be displayed separately in the GUI.
        """

        return [
            state.output
            for state in self.devices.values()
            if not state.available
        ]

    def all_devices(self) -> list[DeviceState]:
        """Return the complete persistent device registry."""

        return list(self.devices.values())
