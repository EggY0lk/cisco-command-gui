"""Router command generator."""

from ..models.topology import (
    ACL,
    DeviceConfig,
    DeviceHardeningConfig,
    DHCPPool,
    EtherChannelConfig,
    HSRPConfig,
    Interface,
    InterfaceMode,
    NATConfig,
    RoutingProtocol,
)
from .base import CommandGenerator
from .common import format_network_cidr, indent, interface_config_lines


class RouterGenerator(CommandGenerator):
    """Generates Cisco IOS commands for routers."""

    def generate(self, config: DeviceConfig) -> list[str]:
        """Generate Cisco IOS commands for a router configuration."""
        commands = []

        # Hostname
        commands.append(f"hostname {config.hostname}")

        # Enable password
        if config.enable_password:
            commands.append(f"enable secret {config.enable_password}")

        # Device hardening (banners, security, logging, SNMP)
        if config.hardening:
            commands.extend(self._gen_hardening(config.hardening))

        # SSH configuration
        if config.ssh_config:
            commands.extend(self._gen_ssh(config.ssh_config))

        # Interface configuration
        for iface in config.interfaces:
            commands.extend(self._gen_interface(iface))

        # DHCP pools
        for pool in config.dhcp_pools:
            commands.extend(self._gen_dhcp_pool(pool))

        # NAT configuration
        if config.nat_config:
            commands.extend(self._gen_nat(config.nat_config))

        # ACLs
        for acl in config.acls:
            commands.extend(self._gen_acl(acl))

        # HSRP/VRRP/GLBP
        for hsrp in config.hsrp_configs:
            commands.extend(self._gen_hsrp(hsrp))

        # EtherChannel
        for ec in config.etherchannels:
            commands.extend(self._gen_etherchannel(ec))

        # Routing protocols
        for route in config.routing:
            commands.extend(self._gen_routing(route))

        commands.append("end")
        commands.append("write memory")

        return commands

    def _gen_interface(self, iface: Interface) -> list[str]:
        """Generate interface configuration commands."""
        # For routed interfaces without IP, shutdown; switch ports typically start up
        is_svi = iface.name.lower().startswith("vlan")
        shutdown = False
        if iface.mode == InterfaceMode.ROUTED and iface.ip_address is None:
            shutdown = True
        # For SVI (VLAN) interfaces, pass ip_address but not switchport mode
        mode = (
            None if is_svi else (iface.mode.value if iface.mode != InterfaceMode.ROUTED else None)
        )

        return interface_config_lines(
            name=iface.name,
            ip_address=iface.ip_address if is_svi or iface.mode == InterfaceMode.ROUTED else None,
            description=iface.description,
            shutdown=shutdown,
            mode=mode,
            access_vlan=iface.vlan if iface.mode == InterfaceMode.ACCESS else None,
            trunk_allowed_vlans=iface.trunk_allowed_vlans
            if iface.mode == InterfaceMode.TRUNK
            else None,
        )

    def _gen_routing(self, routing: RoutingProtocol) -> list[str]:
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
                network_obj = __import__("ipaddress").IPv4Network(network, strict=False)
                commands.append(indent(f"network {network_obj.network_address}"))
            commands.append("exit")

        return commands

    def _gen_ssh(self, ssh_config) -> list[str]:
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

    def _gen_hardening(self, hardening: DeviceHardeningConfig) -> list[str]:
        """Generate device hardening commands."""
        commands = []

        if hardening.banner_motd:
            commands.append(f"banner motd #{hardening.banner_motd}#")
        if hardening.banner_login:
            commands.append(f"banner login #{hardening.banner_login}#")
        if hardening.banner_exec:
            commands.append(f"banner exec #{hardening.banner_exec}#")

        if hardening.password_encryption:
            commands.append("service password-encryption")

        commands.append("line vty 0 4")
        commands.append(indent(f"exec-timeout {hardening.exec_timeout} 0"))
        commands.append("exit")

        if hardening.login_block_for and hardening.login_attempts:
            commands.append(
                f"login block-for {hardening.login_block_for} attempts {hardening.login_attempts} within 60"
            )

        if hardening.logging_host:
            commands.append(f"logging host {hardening.logging_host}")
        if hardening.logging_trap:
            commands.append(f"logging trap {hardening.logging_trap}")

        if hardening.ntp_server:
            commands.append(f"ntp server {hardening.ntp_server}")

        if hardening.snmp_community:
            commands.append(f"snmp-server community {hardening.snmp_community} RO")
        if hardening.snmp_location:
            commands.append(f"snmp-server location {hardening.snmp_location}")
        if hardening.snmp_contact:
            commands.append(f"snmp-server contact {hardening.snmp_contact}")

        return commands

    def _gen_dhcp_pool(self, pool: DHCPPool) -> list[str]:
        """Generate DHCP pool configuration commands."""
        commands = [f"ip dhcp pool {pool.name}", indent(f"network {pool.network}")]
        if pool.default_router:
            commands.append(indent(f"default-router {pool.default_router}"))
        for dns in pool.dns_servers:
            commands.append(indent(f"dns-server {dns}"))
        if pool.lease_days > 0:
            commands.append(indent(f"lease {pool.lease_days}"))
        for excluded in pool.excluded_addresses:
            commands.append(f"ip dhcp excluded-address {excluded}")
        commands.append("exit")
        return commands

    def _gen_nat(self, nat: NATConfig) -> list[str]:
        """Generate NAT/PAT configuration commands."""
        commands = []

        for iface in nat.inside_interfaces:
            commands.append(f"interface {iface}")
            commands.append(indent("ip nat inside"))
            commands.append("exit")

        for iface in nat.outside_interfaces:
            commands.append(f"interface {iface}")
            commands.append(indent("ip nat outside"))
            commands.append("exit")

        if nat.pat_interface and nat.access_list:
            commands.append(
                f"ip nat inside source list {nat.access_list} interface {nat.pat_interface} overload"
            )

        for mapping in nat.static_mappings:
            for inside, outside in mapping.items():
                commands.append(f"ip nat inside source static {inside} {outside}")

        return commands

    def _gen_acl(self, acl: ACL) -> list[str]:
        """Generate ACL configuration commands."""
        commands = []

        acl_type_str = "extended" if acl.type == "extended" else "standard"
        commands.append(f"ip access-list {acl_type_str} {acl.name}")

        for rule in acl.rules:
            rule_parts = [rule.action, rule.protocol]

            if rule.source != "any":
                rule_parts.append(rule.source)
            else:
                rule_parts.append("any")

            if rule.source_port:
                rule_parts.append(rule.source_port)

            if rule.destination != "any":
                rule_parts.append(rule.destination)
            else:
                rule_parts.append("any")

            if rule.destination_port:
                rule_parts.append(rule.destination_port)

            if rule.log:
                rule_parts.append("log")

            commands.append(indent(" ".join(rule_parts)))

        commands.append("exit")

        # Apply ACL to interfaces
        for iface in acl.applied_interfaces:
            commands.append(f"interface {iface}")
            commands.append(indent(f"ip access-group {acl.name} {acl.direction}"))
            commands.append("exit")

        return commands

    def _gen_hsrp(self, hsrp: HSRPConfig) -> list[str]:
        """Generate HSRP/VRRP/GLBP configuration commands."""
        commands = [f"interface {hsrp.interface}"]

        if hsrp.protocol == "hsrp":
            commands.append(indent(f"standby {hsrp.group} ip {hsrp.virtual_ip}"))
            commands.append(indent(f"standby {hsrp.group} priority {hsrp.priority}"))
            if hsrp.preempt:
                commands.append(indent(f"standby {hsrp.group} preempt"))
            if hsrp.authentication:
                commands.append(
                    indent(f"standby {hsrp.group} authentication {hsrp.authentication}")
                )
            if hsrp.timers:
                hello = hsrp.timers.get("hello", 3)
                hold = hsrp.timers.get("hold", 10)
                commands.append(indent(f"standby {hsrp.group} timers {hello} {hold}"))

        elif hsrp.protocol == "vrrp":
            commands.append(indent(f"vrrp {hsrp.group} ip {hsrp.virtual_ip}"))
            commands.append(indent(f"vrrp {hsrp.group} priority {hsrp.priority}"))
            if hsrp.preempt:
                commands.append(indent(f"vrrp {hsrp.group} preempt"))

        elif hsrp.protocol == "glbp":
            commands.append(indent(f"glbp {hsrp.group} ip {hsrp.virtual_ip}"))
            commands.append(indent(f"glbp {hsrp.group} priority {hsrp.priority}"))
            if hsrp.preempt:
                commands.append(indent(f"glbp {hsrp.group} preempt"))

        commands.append("exit")
        return commands

    def _gen_etherchannel(self, ec: EtherChannelConfig) -> list[str]:
        """Generate EtherChannel configuration commands."""
        commands = []

        for iface in ec.member_interfaces:
            commands.append(f"interface {iface}")
            if ec.protocol == "lacp" or ec.protocol == "pagp":
                commands.append(indent(f"channel-group {ec.group_number} mode {ec.mode}"))
            else:  # "on"
                commands.append(indent(f"channel-group {ec.group_number} mode on"))
            commands.append("exit")

        # Port-channel interface
        commands.append(f"interface Port-channel{ec.group_number}")
        commands.append(indent(f"port-channel load-balance {ec.load_balance}"))
        commands.append("exit")

        return commands
