"""Switch command generator."""

from typing import List

from ..models.topology import DeviceConfig, Interface, InterfaceMode, VLAN
from .base import CommandGenerator
from .common import indent, interface_config_lines


class SwitchGenerator(CommandGenerator):
    """Generates Cisco IOS commands for switches."""

    def generate(self, config: DeviceConfig) -> List[str]:
        """Generate Cisco IOS commands for a switch configuration.

        Args:
            config: The switch device configuration.

        Returns:
            A list of Cisco IOS configuration commands.
        """
        commands = []

        # Hostname
        commands.append(f"hostname {config.hostname}")

        # Enable password
        if config.enable_password:
            commands.append(f"enable secret {config.enable_password}")

        # VLAN database
        commands.extend(self._gen_vlans(config.vlans))

        # VTP configuration (if VLANs exist)
        if config.vlans:
            commands.extend(self._gen_vtp())

        # Interface configuration
        for iface in config.interfaces:
            commands.extend(self._gen_interface(iface))

        commands.append("end")
        commands.append("write memory")

        return commands

    def _gen_vlans(self, vlans: List[VLAN]) -> List[str]:
        """Generate VLAN database configuration commands."""
        if not vlans:
            return []

        commands = []
        for vlan in vlans:
            commands.append(f"vlan {vlan.id}")
            commands.append(indent(f"name {vlan.name}"))
            commands.append("exit")
        return commands

    def _gen_vtp(self) -> List[str]:
        """Generate VTP configuration commands."""
        return [
            "vtp mode transparent",
            "vtp version 2",
        ]

    def _gen_interface(self, iface: Interface) -> List[str]:
        """Generate interface configuration commands."""
        shutdown = False  # Switch ports typically start up

        # For SVI (VLAN) interfaces, pass ip_address but not switchport mode
        is_svi = iface.name.lower().startswith("vlan")
        mode = None if is_svi else (iface.mode.value if iface.mode != InterfaceMode.ROUTED else None)

        return interface_config_lines(
            name=iface.name,
            ip_address=iface.ip_address if is_svi else None,
            description=iface.description,
            shutdown=shutdown,
            mode=mode,
            access_vlan=iface.vlan if iface.mode == InterfaceMode.ACCESS else None,
            trunk_allowed_vlans=iface.trunk_allowed_vlans if iface.mode == InterfaceMode.TRUNK else None,
        )