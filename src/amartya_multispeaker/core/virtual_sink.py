"""
MultiSpeaker virtual sink abstraction.

The virtual sink represents the single logical audio destination
seen by applications.

Applications should never need to know which physical speakers
are behind it.

The concrete audio backend will eventually implement the actual
PipeWire graph.
"""


from dataclasses import dataclass


@dataclass(frozen=True)
class VirtualSink:
    """
    Description of the MultiSpeaker virtual output.

    The object represents identity, not the implementation details
    of the PipeWire graph.
    """

    name: str = "multispeaker"
    display_name: str = "MultiSpeaker"


class VirtualSinkManager:
    """
    Owns the lifecycle of the MultiSpeaker virtual sink.

    For now this is an abstraction layer. The actual PipeWire
    implementation will be added through the backend.
    """

    def __init__(self) -> None:
        self.sink = VirtualSink()
        self.active = False

    def mark_active(self) -> None:
        """Record that the virtual sink currently exists."""

        self.active = True

    def mark_inactive(self) -> None:
        """Record that the virtual sink no longer exists."""

        self.active = False
