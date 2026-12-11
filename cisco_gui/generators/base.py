"""Base command generator."""

from abc import ABC, abstractmethod
from typing import List

from ..models.topology import DeviceConfig


class CommandGenerator(ABC):
    """Abstract base class for Cisco IOS command generators."""

    @abstractmethod
    def generate(self, config: DeviceConfig) -> List[str]:
        """Generate Cisco IOS commands for a device configuration.

        Args:
            config: The device configuration to generate commands for.

        Returns:
            A list of Cisco IOS configuration commands.
        """
        pass