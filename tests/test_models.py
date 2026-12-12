"""Tests for data models."""

from cisco_gui.models.topology import (
    VLAN,
    Connection,
    Device,
    DeviceConfig,
    DeviceType,
    Interface,
    InterfaceMode,
    Position,
    RoutingProtocol,
    Topology,
)


class TestPosition:
    def test_position_creation(self):
        pos = Position(x=100.0, y=200.0)
        assert pos.x == 100.0
        assert pos.y == 200.0


class TestInterface:
    def test_interface_defaults(self):
        iface = Interface(name="GigabitEthernet0/0")
        assert iface.name == "GigabitEthernet0/0"
        assert iface.mode == InterfaceMode.ROUTED
        assert iface.ip_address is None
        assert iface.vlan is None
        assert iface.trunk_allowed_vlans == []

    def test_interface_with_ip(self):
        iface = Interface(name="GigabitEthernet0/0", ip_address="192.168.1.1/24")
        assert iface.ip_address == "192.168.1.1/24"

    def test_interface_access_mode(self):
        iface = Interface(name="FastEthernet0/1", mode=InterfaceMode.ACCESS, vlan=10)
        assert iface.mode == InterfaceMode.ACCESS
        assert iface.vlan == 10

    def test_interface_trunk_mode(self):
        iface = Interface(
            name="GigabitEthernet0/1", mode=InterfaceMode.TRUNK, trunk_allowed_vlans=[10, 20, 30]
        )
        assert iface.mode == InterfaceMode.TRUNK
        assert iface.trunk_allowed_vlans == [10, 20, 30]


class TestVLAN:
    def test_vlan_creation(self):
        vlan = VLAN(id=10, name="Users")
        assert vlan.id == 10
        assert vlan.name == "Users"
        assert vlan.interfaces == []

    def test_vlan_with_interfaces(self):
        vlan = VLAN(id=20, name="Servers", interfaces=["Gi0/1", "Gi0/2"])
        assert vlan.interfaces == ["Gi0/1", "Gi0/2"]


class TestRoutingProtocol:
    def test_static_route(self):
        route = RoutingProtocol(type="static", networks=["0.0.0.0/0"], next_hop="192.168.1.254")
        assert route.type == "static"
        assert route.networks == ["0.0.0.0/0"]
        assert route.next_hop == "192.168.1.254"

    def test_static_route_with_process_id(self):
        route = RoutingProtocol(type="static", networks=["0.0.0.0/0"], process_id=1)
        assert route.type == "static"
        assert route.networks == ["0.0.0.0/0"]
        assert route.process_id == 1

    def test_ospf_route(self):
        route = RoutingProtocol(type="ospf", networks=["192.168.1.0/24"], process_id=1)
        assert route.type == "ospf"
        assert route.process_id == 1

    def test_eigrp_route(self):
        route = RoutingProtocol(type="eigrp", networks=["10.0.0.0/8"], process_id=100)
        assert route.type == "eigrp"
        assert route.process_id == 100


class TestDeviceConfig:
    def test_device_config_creation(self):
        config = DeviceConfig(hostname="Router1")
        assert config.hostname == "Router1"
        assert config.interfaces == []
        assert config.vlans == []
        assert config.routing == []

    def test_device_config_with_ssh(self):
        from cisco_gui.models.topology import SSHConfig

        ssh = SSHConfig(username="admin", password="cisco")
        config = DeviceConfig(hostname="Router1", ssh_config=ssh)
        assert config.ssh_config is not None
        assert config.ssh_config.username == "admin"


class TestDevice:
    def test_device_creation(self):
        config = DeviceConfig(hostname="Router1")
        device = Device(
            id="r1",
            type=DeviceType.ROUTER,
            name="Router1",
            position=Position(x=100, y=100),
            config=config,
        )
        assert device.id == "r1"
        assert device.type == DeviceType.ROUTER
        assert device.name == "Router1"


class TestConnection:
    def test_connection_creation(self):
        conn = Connection(
            id="c1",
            from_device="r1",
            from_interface="GigabitEthernet0/0",
            to_device="s1",
            to_interface="FastEthernet0/1",
        )
        assert conn.from_device == "r1"
        assert conn.to_device == "s1"


class TestTopology:
    def test_empty_topology(self):
        topo = Topology()
        assert topo.devices == []
        assert topo.connections == []

    def test_topology_with_devices(self):
        config = DeviceConfig(hostname="Router1")
        device = Device(
            id="r1",
            type=DeviceType.ROUTER,
            name="Router1",
            position=Position(x=100, y=100),
            config=config,
        )
        topo = Topology(devices=[device])
        assert len(topo.devices) == 1

    def test_topology_serialization(self):
        config = DeviceConfig(hostname="Router1")
        device = Device(
            id="r1",
            type=DeviceType.ROUTER,
            name="Router1",
            position=Position(x=100, y=100),
            config=config,
        )
        topo = Topology(devices=[device])

        # Test model_dump
        data = topo.model_dump()
        assert "devices" in data
        assert len(data["devices"]) == 1
        assert data["devices"][0]["name"] == "Router1"

        # Test model_validate
        topo2 = Topology.model_validate(data)
        assert len(topo2.devices) == 1
        assert topo2.devices[0].name == "Router1"
