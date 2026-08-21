"""
MultiSpeaker routing policy.

This module decides which physical outputs should currently be
connected to the MultiSpeaker virtual output.

It does NOT know how PipeWire links are created.

That work belongs to the audio backend.
"""


from ..audio.backend import AudioOutput
from .device_manager import DeviceManager


class RoutingManager:
    """
    Converts device state into the currently desired routing set.
    """

    def __init__(self, device_manager: DeviceManager) -> None:
        self.device_manager = device_manager

    def desired_outputs(self) -> list[AudioOutput]:
        """
        Return the physical outputs that should currently receive
        MultiSpeaker audio.
        """

        return self.device_manager.enabled_outputs()
