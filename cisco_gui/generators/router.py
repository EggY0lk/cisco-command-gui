"""Router command generator."""

from typing import List

from ..models.topology import DeviceConfig, Interface, InterfaceMode, RoutingProtocol
from .base import CommandGenerator
from .common import (
    format_ip_cidr,
    format_network_cidr,
    indent,
    interface_config_lines,
)


class RouterGenerator(CommandGenerator):
    """Generates Cisco IOS commands for routers."""

    def generate(self, config: DeviceConfig) -> List[str]:
        """Generate Cisco IOS commands for a router configuration.

        Args:
            config: The router device configuration.

        Returns:
            A list of Cisco IOS configuration commands.
        """
        commands = []

        # Hostname
        commands.append(f"hostname {config.hostname}")

        # Enable password
        if config.enable_password:
            commands.append(f"enable secret {config.enable_password}")

        # SSH configuration
        if config.ssh_config:
            commands.extend(self._gen_ssh(config.ssh_config))

        # Interface configuration
        for iface in config.interfaces:
            commands.extend(self._gen_interface(iface))

        # Routing protocols
        for route in config.routing:
            commands.extend(self._gen_routing(route))

        commands.append("end")
        commands.append("write memory")

        return commands

    def _gen_interface(self, iface: Interface) -> List[str]:
        """Generate interface configuration commands."""
        shutdown = iface.ip_address is None and iface.mode == InterfaceMode.ROUTED
        return interface_config_lines(
            name=iface.name,
            ip_address=iface.ip_address,
            description=iface.description,
            shutdown=shutdown,
        )

    def _gen_routing(self, routing: RoutingProtocol) -> List[str]:
        """Generate routing protocol configuration commands."""
        commands = []

        if routing.type == "static":
            for network in routing.networks:
                net_addr, wildcard = format_network_cidr(network)
                commands.append(f"ip route {net_addr} {wildcard} {routing.next_hop}")

        elif routing.type == "ospf":
            process_id = routing.process_id or 1
            commands.append(f"router ospf {process_id}")
            for network in routing.networks:
                net_addr, wildcard = format_network_cidr(network)
                commands.append(indent(f"network {net_addr} {wildcard} area 0"))
            commands.append("exit")

        elif routing.type == "eigrp":
            as_number = routing.process_id or 100
            commands.append(f"router eigrp {as_number}")
            for network in routing.networks:
                net_addr, wildcard = format_network_cidr(network)
                commands.append(indent(f"network {net_addr} {wildcard}"))
            commands.append(indent("no auto-summary"))
            commands.append("exit")

        elif routing.type == "rip":
            commands.append("router rip")
            commands.append(indent("version 2"))
            commands.append(indent("no auto-summary"))
            for network in routing.networks:
                net_addr, _ = format_network_cidr(network)
                # RIP uses classful network addresses
                network_obj = __import__("ipaddress").IPv4Network(network, strict=False)
                commands.append(indent(f"network {network_obj.network_address}"))
            commands.append("exit")

        return commands

    def _gen_ssh(self, ssh_config) -> List[str]:
        """Generate SSH configuration commands."""
        commands = [
            f"ip domain-name {ssh_config.domain_name}",
            f"crypto key generate rsa modulus {ssh_config.key_modulus}",
            f"ip ssh version {ssh_config.version}",
            f"username {ssh_config.username} privilege 15 secret {ssh_config.password}",
            "line vty 0 4",
            indent("transport input ssh"),
            indent("login local"),
            "exit",
        ]
        return commands