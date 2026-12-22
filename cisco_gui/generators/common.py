"""Shared command generation helpers."""

import ipaddress


def indent(text: str, spaces: int = 1) -> str:
    """Add indentation to a line.

    Args:
        text: The text to indent.
        spaces: Number of indentation levels (each level = 1 space).

    Returns:
        Indented text.
    """
    return " " * spaces + text


def format_ip_cidr(ip_cidr: str) -> tuple[str, str]:
    """Parse CIDR notation and return (ip, wildcard_mask).

    Args:
        ip_cidr: IP address in CIDR notation (e.g., "192.168.1.1/24").

    Returns:
        Tuple of (ip_address, wildcard_mask).
    """
    network = ipaddress.IPv4Interface(ip_cidr)
    ip = str(network.ip)
    # Calculate wildcard mask from netmask
    netmask = network.network.netmask
    wildcard = ipaddress.IPv4Address(int(netmask) ^ 0xFFFFFFFF)
    return ip, str(netmask)


def format_network_cidr(network_cidr: str) -> tuple[str, str]:
    """Parse network CIDR and return (network_address, wildcard_mask).

    Args:
        network_cidr: Network in CIDR notation (e.g., "192.168.1.0/24").

    Returns:
        Tuple of (network_address, wildcard_mask).
    """
    network = ipaddress.IPv4Network(network_cidr, strict=False)
    return str(network.network_address), str(network.hostmask)


def interface_config_lines(
    name: str,
    ip_address: str | None = None,
    description: str | None = None,
    shutdown: bool = False,
    mode: str | None = None,
    access_vlan: int | None = None,
    trunk_allowed_vlans: list[int] | None = None,
) -> list[str]:
    """Generate interface configuration commands.

    Args:
        name: Interface name (e.g., "GigabitEthernet0/0").
        ip_address: IP address in CIDR notation for routed interfaces.
        description: Interface description.
        shutdown: Whether to shutdown the interface.
        mode: Switchport mode ("access" or "trunk").
        access_vlan: Access VLAN ID.
        trunk_allowed_vlans: List of allowed VLANs for trunk.

    Returns:
        List of interface configuration commands.
    """
    commands = [f"interface {name}"]

    if description:
        commands.append(indent(f"description {description}"))

    if mode == "access":
        commands.append(indent("switchport mode access"))
        if access_vlan:
            commands.append(indent(f"switchport access vlan {access_vlan}"))
    elif mode == "trunk":
        commands.append(indent("switchport mode trunk"))
        if trunk_allowed_vlans:
            vlans_str = ",".join(str(v) for v in trunk_allowed_vlans)
            commands.append(indent(f"switchport trunk allowed vlan {vlans_str}"))

    if ip_address:
        ip, wildcard = format_ip_cidr(ip_address)
        commands.append(indent(f"ip address {ip} {wildcard}"))

    if shutdown:
        commands.append(indent("shutdown"))
    else:
        commands.append(indent("no shutdown"))

    commands.append("exit")
    return commands


def acl_address(value: str) -> str:
    """Turn any / host / CIDR into IOS ACL syntax."""
    if "/" not in value:
        try:
            return f"host {ipaddress.IPv4Address(value)}"
        except ValueError:
            return value
    net = ipaddress.IPv4Network(value, strict=False)
    if net.prefixlen == 32:
        return f"host {net.network_address}"
    return "any" if net.prefixlen == 0 else f"{net.network_address} {net.hostmask}"
