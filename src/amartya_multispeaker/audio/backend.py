"""
Audio backend abstractions for MultiSpeaker.

The application talks to audio systems through this interface
instead of directly depending on PipeWire or another backend.

Architecture:

    MultiSpeaker
         |
         v
    AudioBackend
         |
         +---- PipeWireBackend
         |
         +---- Future backends
"""


from dataclasses import dataclass
from enum import Enum, auto


class BackendCapability(Enum):
    """Features that an audio backend may support."""

    LIST_OUTPUTS = auto()
    CREATE_MULTISPEAKER = auto()
    REMOVE_MULTISPEAKER = auto()
    SET_DEFAULT_OUTPUT = auto()
    GET_DEFAULT_OUTPUT = auto()
    GET_OUTPUT_VOLUME = auto()
    SET_OUTPUT_VOLUME = auto()
    MONITOR_DEVICES = auto()
    LATENCY_COMPENSATION = auto()


@dataclass(frozen=True)
class AudioOutput:
    """
    Represents one audio output.

    `name` is the machine-readable backend identifier.

    `description` is the full human-readable system description.

    `display_name` is the short name shown in the MultiSpeaker GUI.

    `index` is an optional backend-specific numeric identifier.
    """

    name: str
    description: str
    display_name: str
    index: int | None = None


class AudioBackend:
    """
    Common interface for MultiSpeaker audio backends.

    The GUI and application core depend on this class, not on
    PipeWire-specific implementation details.
    """

    def capabilities(self) -> set[BackendCapability]:
        """Return the capabilities supported by this backend."""

        return set()

    def list_outputs(self) -> list[AudioOutput]:
        """Return currently available audio outputs."""

        raise NotImplementedError

    def create_multispeaker(
        self,
        outputs: list[AudioOutput],
    ) -> None:
        """Create a combined MultiSpeaker output."""

        raise NotImplementedError

    def remove_multispeaker(self) -> None:
        """Remove the MultiSpeaker output."""

        raise NotImplementedError

    def restart_multispeaker(self) -> None:
        """Restart MultiSpeaker so a changed output set takes effect."""

        raise NotImplementedError

    def is_multispeaker_active(self) -> bool:
        """Return True if the MultiSpeaker output currently exists."""

        return False

    def get_output_volume(
        self,
        output: AudioOutput,
    ) -> int:
        """Return the current output volume as a percentage."""

        raise NotImplementedError

    def set_output_volume(
        self,
        output: AudioOutput,
        volume: int,
    ) -> None:
        """Set one output's volume."""

        raise NotImplementedError

    def set_outputs_volume(
        self,
        outputs: list[AudioOutput],
        volume: int,
    ) -> None:
        """Set the volume of multiple outputs."""

        for output in outputs:
            self.set_output_volume(output, volume)

    def set_default_output(
        self,
        output: AudioOutput,
    ) -> None:
        """Set an audio output as the system default."""

        raise NotImplementedError

    def get_default_output(self) -> AudioOutput | None:
        """Return the current default output."""

        raise NotImplementedError
