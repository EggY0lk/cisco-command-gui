"""Topology models for Cisco Command GUI.

Pydantic v2 models for network topology representation including devices,
interfaces, VLANs, routing protocols, and connections.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class DeviceType(str, Enum):
    """Network device types supported in the topology."""

    ROUTER = "router"
    SWITCH = "switch"
    PC = "pc"
    FIREWALL = "firewall"


class InterfaceMode(str, Enum):
    """Switch interface modes."""

    ACCESS = "access"
    TRUNK = "trunk"
    ROUTED = "routed"


@dataclass(frozen=True, slots=True)
class Position:
    """2D canvas position for device placement."""

    x: float
    y: float

    def to_dict(self) -> dict[str, float]:
        """Convert to dictionary for JSON serialization."""
        return {"x": self.x, "y": self.y}

    @classmethod
    def from_dict(cls, data: dict[str, float]) -> Position:
        """Create Position from dictionary."""
        return cls(x=data["x"], y=data["y"])


class Interface(BaseModel):
    """Network interface configuration."""

    name: str = Field(..., description="Interface name (e.g., GigabitEthernet0/0)")
    ip_address: str | None = Field(
        None, description="IP address in CIDR notation (e.g., 192.168.1.1/24)"
    )
    vlan: int | None = Field(None, description="Access VLAN ID", ge=1, le=4094)
    trunk_allowed_vlans: list[int] = Field(
        default_factory=list, description="Allowed VLANs on trunk interface"
    )
    mode: InterfaceMode = Field(default=InterfaceMode.ROUTED, description="Interface mode")
    description: str | None = Field(None, description="Interface description")

    @model_validator(mode="after")
    def validate_vlan_consistency(self) -> Interface:
        """Validate VLAN settings match interface mode."""
        if self.mode == InterfaceMode.ACCESS and self.trunk_allowed_vlans:
            raise ValueError("Access interfaces cannot have trunk_allowed_vlans")
        if self.mode == InterfaceMode.TRUNK and self.vlan is not None:
            raise ValueError("Trunk interfaces use trunk_allowed_vlans, not vlan")
        if self.mode == InterfaceMode.ROUTED and (
            self.vlan is not None or self.trunk_allowed_vlans
        ):
            raise ValueError("Routed interfaces cannot have VLAN settings")
        return self


class VLAN(BaseModel):
    """VLAN configuration."""

    id: int = Field(..., description="VLAN ID", ge=1, le=4094)
    name: str = Field(..., description="VLAN name", min_length=1, max_length=32)
    interfaces: list[str] = Field(
        default_factory=list, description="Interface names assigned to this VLAN"
    )


class RoutingProtocol(BaseModel):
    """Routing protocol configuration."""

    type: Literal["static", "ospf", "eigrp", "rip"] = Field(
        ..., description="Routing protocol type"
    )
    networks: list[str] = Field(
        default_factory=list, description="Network statements for dynamic routing"
    )
    process_id: int | None = Field(None, description="Process ID for OSPF/EIGRP", ge=1, le=65535)
    next_hop: str | None = Field(None, description="Next-hop IP for static routes")

    @model_validator(mode="after")
    def validate_process_id(self) -> RoutingProtocol:
        """Validate process_id is present for protocols that require it."""
        if self.type in ("ospf", "eigrp") and self.process_id is None:
            raise ValueError(f"{self.type.upper()} requires a process_id")
        if self.type in ("rip",) and self.process_id is not None:
            raise ValueError(f"{self.type.upper()} does not use process_id")
        if self.type == "static" and self.next_hop is None and self.process_id is None:
            raise ValueError("Static routes require a next_hop or process_id (as next-hop IP)")
        return self


class SSHConfig(BaseModel):
    """SSH configuration for device."""

    enabled: bool = True
    username: str = Field(..., min_length=1)
    password: str | None = Field(None, description="SSH password (optional if key-based)")
    key_path: str | None = Field(None, description="Path to SSH private key")
    port: int = Field(default=22, ge=1, le=65535)
    version: int = Field(default=2, description="SSH version (1 or 2)")
    domain_name: str = Field(default="local", description="Domain name for crypto keys")
    key_modulus: int = Field(default=2048, description="RSA key modulus size")


class DHCPPool(BaseModel):
    """DHCP address pool configuration."""

    name: str = Field(..., min_length=1)
    network: str = Field(..., description="Network in CIDR notation (e.g., 192.168.1.0/24)")
    default_router: str | None = Field(None, description="Default gateway IP")
    dns_servers: list[str] = Field(default_factory=list, description="DNS server IPs")
    lease_days: int = Field(default=1, ge=0, le=365)
    excluded_addresses: list[str] = Field(default_factory=list, description="Excluded IP ranges")


class NATConfig(BaseModel):
    """NAT/PAT configuration."""

    inside_interfaces: list[str] = Field(
        default_factory=list, description="Inside (private) interfaces"
    )
    outside_interfaces: list[str] = Field(
        default_factory=list, description="Outside (public) interfaces"
    )
    static_mappings: list[dict[str, str]] = Field(
        default_factory=list, description="Static NAT mappings {inside_ip: outside_ip}"
    )
    pat_interface: str | None = Field(None, description="Interface for PAT (overload)")
    access_list: str | None = Field(None, description="ACL for NAT traffic")


class ACLRule(BaseModel):
    """Access Control List rule."""

    action: Literal["permit", "deny"] = Field(..., description="Permit or deny")
    protocol: Literal["ip", "tcp", "udp", "icmp"] = Field(default="ip")
    source: str = Field(
        default="any", description="Source IP/network (e.g., 192.168.1.0/24 or any)"
    )
    source_port: str | None = Field(
        None, description="Source port/range (e.g., eq 80, range 1024 65535)"
    )
    destination: str = Field(default="any", description="Destination IP/network")
    destination_port: str | None = Field(None, description="Destination port/range")
    log: bool = Field(default=False, description="Log matches")


class ACL(BaseModel):
    """Access Control List configuration."""

    name: str = Field(..., min_length=1, description="ACL name or number")
    type: Literal["standard", "extended"] = Field(default="extended")
    rules: list[ACLRule] = Field(default_factory=list)
    applied_interfaces: list[str] = Field(
        default_factory=list, description="Interfaces where ACL is applied"
    )
    direction: Literal["in", "out"] = Field(default="in")


class PortSecurityConfig(BaseModel):
    """Port Security configuration for switch interfaces."""

    enabled: bool = False
    max_mac_addresses: int = Field(default=1, ge=1, le=1024)
    violation_mode: Literal["protect", "restrict", "shutdown"] = Field(default="shutdown")
    mac_addresses: list[str] = Field(
        default_factory=list, description="Sticky/static MAC addresses"
    )
    aging_time: int = Field(default=0, description="Aging time in minutes (0 = no aging)")
    aging_type: Literal["absolute", "inactivity"] = Field(default="absolute")


class STPConfig(BaseModel):
    """Spanning Tree Protocol configuration."""

    mode: Literal["pvst", "rapid-pvst", "mst"] = Field(default="pvst")
    priority: int = Field(default=32768, ge=0, le=61440)
    hello_time: int = Field(default=2, ge=1, le=10)
    forward_delay: int = Field(default=15, ge=4, le=30)
    max_age: int = Field(default=20, ge=6, le=40)
    portfast_interfaces: list[str] = Field(default_factory=list)
    bpduguard_interfaces: list[str] = Field(default_factory=list)


class EtherChannelConfig(BaseModel):
    """EtherChannel (LACP/PAgP) configuration."""

    group_number: int = Field(..., ge=1, le=48)
    protocol: Literal["lacp", "pagp", "on"] = Field(default="lacp")
    mode: Literal["active", "passive", "desirable", "auto", "on"] = Field(default="active")
    member_interfaces: list[str] = Field(default_factory=list)
    load_balance: Literal["src-mac", "dst-mac", "src-dst-mac", "src-ip", "dst-ip", "src-dst-ip"] = (
        Field(default="src-dst-mac")
    )


class HSRPConfig(BaseModel):
    """HSRP/VRRP/GLBP First Hop Redundancy Protocol configuration."""

    protocol: Literal["hsrp", "vrrp", "glbp"] = Field(default="hsrp")
    group: int = Field(..., ge=0, le=255)
    virtual_ip: str = Field(..., description="Virtual IP address")
    priority: int = Field(default=100, ge=1, le=255)
    preempt: bool = Field(default=True)
    authentication: str | None = Field(None, description="Authentication string")
    timers: dict[str, int] | None = Field(None, description="Hello/hold timers {hello: x, hold: y}")
    interface: str = Field(..., description="Interface for HSRP")


class DeviceHardeningConfig(BaseModel):
    """Device security hardening configuration."""

    banner_motd: str | None = Field(None, description="Message of the Day banner")
    banner_login: str | None = Field(None, description="Login banner")
    banner_exec: str | None = Field(None, description="Exec banner")
    password_encryption: bool = Field(
        default=True, description="Enable password encryption (service password-encryption)"
    )
    exec_timeout: int = Field(default=10, description="Exec timeout in minutes")
    login_block_for: int = Field(
        default=120, description="Login block duration in seconds after failed attempts"
    )
    login_attempts: int = Field(default=3, description="Max failed login attempts before blocking")
    logging_host: str | None = Field(None, description="Syslog server IP")
    logging_trap: str | None = Field(None, description="Logging severity level")
    ntp_server: str | None = Field(None, description="NTP server IP")
    snmp_community: str | None = Field(None, description="SNMP community string")
    snmp_location: str | None = Field(None, description="SNMP location")
    snmp_contact: str | None = Field(None, description="SNMP contact")


class DeviceConfig(BaseModel):
    """Complete device configuration."""

    hostname: str = Field(..., min_length=1, max_length=64)
    interfaces: list[Interface] = Field(default_factory=list)
    vlans: list[VLAN] = Field(default_factory=list)
    routing: list[RoutingProtocol] = Field(default_factory=list)
    enable_password: str | None = Field(None, description="Enable secret password")
    ssh_config: SSHConfig | None = None
    dhcp_pools: list[DHCPPool] = Field(default_factory=list)
    nat_config: NATConfig | None = None
    acls: list[ACL] = Field(default_factory=list)
    port_security: PortSecurityConfig | None = None
    stp_config: STPConfig | None = None
    etherchannels: list[EtherChannelConfig] = Field(default_factory=list)
    hsrp_configs: list[HSRPConfig] = Field(default_factory=list)
    hardening: DeviceHardeningConfig | None = None

    @model_validator(mode="after")
    def validate_unique_interface_names(self) -> DeviceConfig:
        """Ensure all interface names are unique within the device."""
        names = [iface.name for iface in self.interfaces]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate interface names found")
        return self

    @model_validator(mode="after")
    def validate_unique_vlan_ids(self) -> DeviceConfig:
        """Ensure all VLAN IDs are unique within the device."""
        ids = [vlan.id for vlan in self.vlans]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate VLAN IDs found")
        return self


class Device(BaseModel):
    """Network device in the topology."""

    id: str = Field(..., description="Unique device identifier")
    type: DeviceType
    name: str = Field(..., min_length=1, max_length=64)
    position: Position
    config: DeviceConfig

    def model_dump_json(self, **kwargs: Any) -> str:
        """Serialize to JSON with Position handling."""
        data = self.model_dump(mode="json")
        data["position"] = self.position.to_dict()
        import json

        return json.dumps(data, **kwargs)

    @classmethod
    def model_validate_json(cls, json_data: str | bytes, **kwargs: Any) -> Device:
        """Deserialize from JSON with Position handling."""
        import json

        data = json.loads(json_data)
        if "position" in data and isinstance(data["position"], dict):
            data["position"] = Position.from_dict(data["position"])
        return cls.model_validate(data, **kwargs)


class Connection(BaseModel):
    """Connection between two device interfaces."""

    id: str = Field(..., description="Unique connection identifier")
    from_device: str = Field(..., description="Source device ID")
    from_interface: str = Field(..., description="Source interface name")
    to_device: str = Field(..., description="Destination device ID")
    to_interface: str = Field(..., description="Destination interface name")

    @model_validator(mode="after")
    def validate_not_self_connection(self) -> Connection:
        """Ensure connection is not to the same device."""
        if self.from_device == self.to_device and self.from_interface == self.to_interface:
            raise ValueError("Cannot connect an interface to itself")
        return self


class Topology(BaseModel):
    """Complete network topology."""

    devices: list[Device] = Field(default_factory=list)
    connections: list[Connection] = Field(default_factory=list)
    ui_state: dict = Field(
        default_factory=dict, description="UI state: panel widths, accordion states, zoom, pan"
    )

    def model_dump_json(self, **kwargs: Any) -> str:
        """Serialize to JSON with Position handling."""
        data = self.model_dump(mode="json")
        for device_data in data.get("devices", []):
            if "position" in device_data and isinstance(device_data["position"], dict):
                # Position is already serialized as dict by model_dump(mode="json")
                pass
        import json

        return json.dumps(data, **kwargs)

    @classmethod
    def model_validate_json(cls, json_data: str | bytes, **kwargs: Any) -> Topology:
        """Deserialize from JSON with Position handling."""
        import json

        data = json.loads(json_data)
        for device_data in data.get("devices", []):
            if "position" in device_data and isinstance(device_data["position"], dict):
                device_data["position"] = Position.from_dict(device_data["position"])
        return cls.model_validate(data, **kwargs)

    def get_device(self, device_id: str) -> Device | None:
        """Get device by ID."""
        for device in self.devices:
            if device.id == device_id:
                return device
        return None

    def get_connections_for_device(self, device_id: str) -> list[Connection]:
        """Get all connections for a device."""
        return [
            conn
            for conn in self.connections
            if conn.from_device == device_id or conn.to_device == device_id
        ]

    def add_device(self, device: Device) -> None:
        """Add device to topology, ensuring unique ID."""
        if any(d.id == device.id for d in self.devices):
            raise ValueError(f"Device with ID '{device.id}' already exists")
        self.devices.append(device)

    def add_connection(self, connection: Connection) -> None:
        """Add connection to topology, ensuring unique ID and valid devices."""
        if any(c.id == connection.id for c in self.connections):
            raise ValueError(f"Connection with ID '{connection.id}' already exists")
        if not self.get_device(connection.from_device):
            raise ValueError(f"From device '{connection.from_device}' not found")
        if not self.get_device(connection.to_device):
            raise ValueError(f"To device '{connection.to_device}' not found")
        self.connections.append(connection)

    def remove_device(self, device_id: str) -> bool:
        """Remove device and its connections. Returns True if removed."""
        device = self.get_device(device_id)
        if not device:
            return False
        self.devices = [d for d in self.devices if d.id != device_id]
        self.connections = [
            c for c in self.connections if c.from_device != device_id and c.to_device != device_id
        ]
        return True

    def remove_connection(self, connection_id: str) -> bool:
        """Remove connection by ID. Returns True if removed."""
        original_len = len(self.connections)
        self.connections = [c for c in self.connections if c.id != connection_id]
        return len(self.connections) < original_len
