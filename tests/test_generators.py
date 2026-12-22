"""Tests for command generators."""

from cisco_gui.generators.router import RouterGenerator
from cisco_gui.generators.switch import SwitchGenerator
from cisco_gui.models.topology import VLAN, DeviceConfig, Interface, InterfaceMode, RoutingProtocol


class TestRouterGenerator:
    def setup_method(self):
        self.generator = RouterGenerator()

    def test_basic_hostname(self):
        config = DeviceConfig(hostname="Router1")
        commands = self.generator.generate(config)
        assert "hostname Router1" in commands

    def test_enable_password(self):
        config = DeviceConfig(hostname="Router1", enable_password="cisco")
        commands = self.generator.generate(config)
        assert "enable secret cisco" in commands

    def test_interface_routed(self):
        config = DeviceConfig(
            hostname="Router1",
            interfaces=[Interface(name="GigabitEthernet0/0", ip_address="192.168.1.1/24")],
        )
        commands = self.generator.generate(config)

        # Check interface config
        assert "interface GigabitEthernet0/0" in commands
        assert any("ip address 192.168.1.1 255.255.255.0" in cmd for cmd in commands)
        assert any("no shutdown" in cmd for cmd in commands)
        assert "exit" in commands

    def test_interface_with_description(self):
        config = DeviceConfig(
            hostname="Router1",
            interfaces=[
                Interface(
                    name="GigabitEthernet0/0", ip_address="192.168.1.1/24", description="WAN Link"
                )
            ],
        )
        commands = self.generator.generate(config)
        assert any("description WAN Link" in cmd for cmd in commands)

    def test_static_routing(self):
        config = DeviceConfig(
            hostname="Router1",
            routing=[
                RoutingProtocol(type="static", networks=["0.0.0.0/0"], next_hop="192.168.1.254")
            ],
        )
        commands = self.generator.generate(config)
        assert any("ip route 0.0.0.0 0.0.0.0 192.168.1.254" in cmd for cmd in commands)

    def test_ospf_routing(self):
        config = DeviceConfig(
            hostname="Router1",
            routing=[
                RoutingProtocol(
                    type="ospf", networks=["192.168.1.0/24", "10.0.0.0/8"], process_id=1
                )
            ],
        )
        commands = self.generator.generate(config)
        assert "router ospf 1" in commands
        assert any("network 192.168.1.0 0.0.0.255 area 0" in cmd for cmd in commands)
        assert any("network 10.0.0.0 0.255.255.255 area 0" in cmd for cmd in commands)

    def test_eigrp_routing(self):
        config = DeviceConfig(
            hostname="Router1",
            routing=[RoutingProtocol(type="eigrp", networks=["10.0.0.0/8"], process_id=100)],
        )
        commands = self.generator.generate(config)
        assert "router eigrp 100" in commands
        assert any("network 10.0.0.0 0.255.255.255" in cmd for cmd in commands)
        assert any("no auto-summary" in cmd for cmd in commands)

    def test_rip_routing(self):
        config = DeviceConfig(
            hostname="Router1", routing=[RoutingProtocol(type="rip", networks=["192.168.1.0/24"])]
        )
        commands = self.generator.generate(config)
        assert "router rip" in commands
        assert any("version 2" in cmd for cmd in commands)
        assert any("network 192.168.1.0" in cmd for cmd in commands)

    def test_ssh_config(self):
        from cisco_gui.models.topology import SSHConfig

        config = DeviceConfig(
            hostname="Router1", ssh_config=SSHConfig(username="admin", password="cisco")
        )
        commands = self.generator.generate(config)
        assert "ip domain-name local" in commands
        assert "crypto key generate rsa modulus 2048" in commands
        assert "ip ssh version 2" in commands
        assert "username admin privilege 15 secret cisco" in commands

    def test_interface_access_mode(self):
        config = DeviceConfig(
            hostname="Router1",
            interfaces=[Interface(name="GigabitEthernet0/1", mode=InterfaceMode.ACCESS, vlan=10)],
        )
        commands = self.generator.generate(config)
        assert "interface GigabitEthernet0/1" in commands
        assert any("switchport mode access" in cmd for cmd in commands)
        assert any("switchport access vlan 10" in cmd for cmd in commands)
        assert any("no shutdown" in cmd for cmd in commands)

    def test_interface_trunk_mode(self):
        config = DeviceConfig(
            hostname="Router1",
            interfaces=[
                Interface(
                    name="GigabitEthernet0/1",
                    mode=InterfaceMode.TRUNK,
                    trunk_allowed_vlans=[10, 20, 30],
                )
            ],
        )
        commands = self.generator.generate(config)
        assert "interface GigabitEthernet0/1" in commands
        assert any("switchport mode trunk" in cmd for cmd in commands)
        assert any("switchport trunk allowed vlan 10,20,30" in cmd for cmd in commands)

    def test_interface_svi(self):
        config = DeviceConfig(
            hostname="Router1", interfaces=[Interface(name="Vlan10", ip_address="192.168.10.1/24")]
        )
        commands = self.generator.generate(config)
        assert "interface Vlan10" in commands
        assert any("ip address 192.168.10.1 255.255.255.0" in cmd for cmd in commands)
        # SVI should not have switchport commands
        assert not any("switchport" in cmd for cmd in commands)

    def test_end_and_write_memory(self):
        config = DeviceConfig(hostname="Router1")
        commands = self.generator.generate(config)
        assert "end" in commands
        assert "write memory" in commands


class TestSwitchGenerator:
    def setup_method(self):
        self.generator = SwitchGenerator()

    def test_basic_hostname(self):
        config = DeviceConfig(hostname="Switch1")
        commands = self.generator.generate(config)
        assert "hostname Switch1" in commands

    def test_vlan_database(self):
        config = DeviceConfig(
            hostname="Switch1", vlans=[VLAN(id=10, name="Users"), VLAN(id=20, name="Servers")]
        )
        commands = self.generator.generate(config)
        assert "vlan 10" in commands
        assert any("name Users" in cmd for cmd in commands)
        assert "vlan 20" in commands
        assert any("name Servers" in cmd for cmd in commands)

    def test_vtp_config(self):
        config = DeviceConfig(hostname="Switch1", vlans=[VLAN(id=10, name="Users")])
        commands = self.generator.generate(config)
        assert "vtp mode transparent" in commands
        assert "vtp version 2" in commands

    def test_access_interface(self):
        config = DeviceConfig(
            hostname="Switch1",
            interfaces=[Interface(name="FastEthernet0/1", mode=InterfaceMode.ACCESS, vlan=10)],
        )
        commands = self.generator.generate(config)
        assert "interface FastEthernet0/1" in commands
        assert any("switchport mode access" in cmd for cmd in commands)
        assert any("switchport access vlan 10" in cmd for cmd in commands)
        assert any("no shutdown" in cmd for cmd in commands)

    def test_trunk_interface(self):
        config = DeviceConfig(
            hostname="Switch1",
            interfaces=[
                Interface(
                    name="GigabitEthernet0/1",
                    mode=InterfaceMode.TRUNK,
                    trunk_allowed_vlans=[10, 20, 30],
                )
            ],
        )
        commands = self.generator.generate(config)
        assert "interface GigabitEthernet0/1" in commands
        assert any("switchport mode trunk" in cmd for cmd in commands)
        assert any("switchport trunk allowed vlan 10,20,30" in cmd for cmd in commands)

    def test_svi_interface(self):
        config = DeviceConfig(
            hostname="Switch1", interfaces=[Interface(name="Vlan10", ip_address="192.168.10.1/24")]
        )
        commands = self.generator.generate(config)
        assert "interface Vlan10" in commands
        assert any("ip address 192.168.10.1 255.255.255.0" in cmd for cmd in commands)

    def test_ssh_config(self):
        from cisco_gui.models.topology import SSHConfig

        config = DeviceConfig(
            hostname="Switch1", ssh_config=SSHConfig(username="admin", password="cisco")
        )
        commands = self.generator.generate(config)
        assert "ip domain-name local" in commands
        assert "crypto key generate rsa modulus 2048" in commands
        assert "ip ssh version 2" in commands
        assert "username admin privilege 15 secret cisco" in commands

    def test_static_routing(self):
        config = DeviceConfig(
            hostname="Switch1",
            routing=[
                RoutingProtocol(type="static", networks=["0.0.0.0/0"], next_hop="192.168.1.254")
            ],
        )
        commands = self.generator.generate(config)
        assert any("ip route 0.0.0.0 0.0.0.0 192.168.1.254" in cmd for cmd in commands)

    def test_ospf_routing(self):
        config = DeviceConfig(
            hostname="Switch1",
            routing=[
                RoutingProtocol(
                    type="ospf", networks=["192.168.1.0/24", "10.0.0.0/8"], process_id=1
                )
            ],
        )
        commands = self.generator.generate(config)
        assert "router ospf 1" in commands
        assert any("network 192.168.1.0 0.0.0.255 area 0" in cmd for cmd in commands)
        assert any("network 10.0.0.0 0.255.255.255 area 0" in cmd for cmd in commands)

    def test_eigrp_routing(self):
        config = DeviceConfig(
            hostname="Switch1",
            routing=[RoutingProtocol(type="eigrp", networks=["10.0.0.0/8"], process_id=100)],
        )
        commands = self.generator.generate(config)
        assert "router eigrp 100" in commands
        assert any("network 10.0.0.0 0.255.255.255" in cmd for cmd in commands)
        assert any("no auto-summary" in cmd for cmd in commands)

    def test_rip_routing(self):
        config = DeviceConfig(
            hostname="Switch1", routing=[RoutingProtocol(type="rip", networks=["192.168.1.0/24"])]
        )
        commands = self.generator.generate(config)
        assert "router rip" in commands
        assert any("version 2" in cmd for cmd in commands)
        assert any("network 192.168.1.0" in cmd for cmd in commands)

    def test_port_security_on_access_interface(self):
        from cisco_gui.models.topology import PortSecurityConfig

        config = DeviceConfig(
            hostname="Switch1",
            interfaces=[Interface(name="FastEthernet0/1", mode=InterfaceMode.ACCESS, vlan=10)],
            port_security=PortSecurityConfig(
                enabled=True,
                max_mac_addresses=2,
                violation_mode="restrict",
                mac_addresses=["00:11:22:33:44:55"],
            ),
        )
        commands = self.generator.generate(config)
        # Should have port security commands on the access interface
        assert any("switchport port-security" in cmd for cmd in commands)
        assert any("switchport port-security maximum 2" in cmd for cmd in commands)
        assert any("switchport port-security violation restrict" in cmd for cmd in commands)
        assert any(
            "switchport port-security mac-address 00:11:22:33:44:55" in cmd for cmd in commands
        )

    def test_port_security_not_on_trunk_interface(self):
        from cisco_gui.models.topology import PortSecurityConfig

        config = DeviceConfig(
            hostname="Switch1",
            interfaces=[
                Interface(
                    name="GigabitEthernet0/1",
                    mode=InterfaceMode.TRUNK,
                    trunk_allowed_vlans=[10, 20],
                )
            ],
            port_security=PortSecurityConfig(enabled=True, max_mac_addresses=2),
        )
        commands = self.generator.generate(config)
        # Should NOT have port security commands on trunk interfaces
        assert not any("switchport port-security" in cmd for cmd in commands)

    def test_hardening_called_only_once(self):
        from cisco_gui.models.topology import DeviceHardeningConfig

        config = DeviceConfig(
            hostname="Switch1",
            hardening=DeviceHardeningConfig(banner_motd="Authorized access only"),
        )
        commands = self.generator.generate(config)
        # Hardening should only be called once - check banner appears once
        banner_count = sum(1 for cmd in commands if "banner motd #Authorized access only#" in cmd)
        assert banner_count == 1

    def test_end_and_write_memory(self):
        config = DeviceConfig(hostname="Switch1")
        commands = self.generator.generate(config)
        assert "end" in commands
        assert "write memory" in commands


class TestCommonHelpers:
    def test_format_ip_cidr(self):
        from cisco_gui.generators.common import format_ip_cidr

        ip, wildcard = format_ip_cidr("192.168.1.1/24")
        assert ip == "192.168.1.1"
        assert wildcard == "255.255.255.0"

    def test_format_network_cidr(self):
        from cisco_gui.generators.common import format_network_cidr

        net, wildcard = format_network_cidr("192.168.1.0/24")
        assert net == "192.168.1.0"
        assert wildcard == "0.0.0.255"

    def test_interface_config_lines_routed(self):
        from cisco_gui.generators.common import interface_config_lines

        commands = interface_config_lines(
            name="GigabitEthernet0/0", ip_address="192.168.1.1/24", description="WAN"
        )
        assert "interface GigabitEthernet0/0" in commands
        assert any("description WAN" in cmd for cmd in commands)
        assert any("ip address 192.168.1.1 255.255.255.0" in cmd for cmd in commands)
        assert any("no shutdown" in cmd for cmd in commands)
        assert "exit" in commands

    def test_interface_config_lines_access(self):
        from cisco_gui.generators.common import interface_config_lines

        commands = interface_config_lines(name="FastEthernet0/1", mode="access", access_vlan=10)
        assert "interface FastEthernet0/1" in commands
        assert any("switchport mode access" in cmd for cmd in commands)
        assert any("switchport access vlan 10" in cmd for cmd in commands)

    def test_interface_config_lines_trunk(self):
        from cisco_gui.generators.common import interface_config_lines

        commands = interface_config_lines(
            name="GigabitEthernet0/1", mode="trunk", trunk_allowed_vlans=[10, 20, 30]
        )
        assert "interface GigabitEthernet0/1" in commands
        assert any("switchport mode trunk" in cmd for cmd in commands)
        assert any("switchport trunk allowed vlan 10,20,30" in cmd for cmd in commands)
