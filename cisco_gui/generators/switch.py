"""Switch command generator."""

from typing import List

from ..models.topology import (
    DeviceConfig, Interface, InterfaceMode, VLAN,
    PortSecurityConfig, STPConfig, EtherChannelConfig,
    HSRPConfig, DeviceHardeningConfig, ACL
)
from .base import CommandGenerator
from .common import indent, interface_config_lines


class SwitchGenerator(CommandGenerator):
    """Generates Cisco IOS commands for switches."""

    def generate(self, config: DeviceConfig) -> List[str]:
        """Generate Cisco IOS commands for a switch configuration."""
        commands = []

        # Hostname
        commands.append(f"hostname {config.hostname}")

        # Enable password
        if config.enable_password:
            commands.append(f"enable secret {config.enable_password}")

        # Device hardening (banners, security, logging, SNMP)
        if config.hardening:
            commands.extend(self._gen_hardening(config.hardening))

        # VLAN database
        commands.extend(self._gen_vlans(config.vlans))

        # VTP configuration (if VLANs exist)
        if config.vlans:
            commands.extend(self._gen_vtp())

        # STP configuration
        if config.stp_config:
            commands.extend(self._gen_stp(config.stp_config))

        # Interface configuration
        for iface in config.interfaces:
            commands.extend(self._gen_interface(iface))

        # Port Security
        if config.port_security:
            commands.extend(self._gen_port_security(config.port_security))

        # EtherChannel
        for ec in config.etherchannels:
            commands.extend(self._gen_etherchannel(ec))

        # HSRP/VRRP/GLBP on SVI
        for hsrp in config.hsrp_configs:
            commands.extend(self._gen_hsrp(hsrp))

        # ACLs
        for acl in config.acls:
            commands.extend(self._gen_acl(acl))

        # Device hardening
        if config.hardening:
            commands.extend(self._gen_hardening(config.hardening))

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

    def _gen_port_security(self, port_security: PortSecurityConfig) -> List[str]:
        """Generate port security commands (applied to access interfaces)."""
        commands = []

        # Apply to access interfaces that have port security enabled
        # Note: In practice, port security is configured per interface
        # This is a global config template - actual application is per interface
        if port_security.enabled:
            commands.append("!")
            commands.append("! Port Security Configuration Template")
            commands.append("! Apply to access interfaces with:")
            commands.append("!  switchport port-security")
            commands.append(f"!  switchport port-security maximum {port_security.max_mac_addresses}")
            commands.append(f"!  switchport port-security violation {port_security.violation_mode}")
            if port_security.aging_time > 0:
                commands.append(f"!  switchport port-security aging time {port_security.aging_time}")
            commands.append(f"!  switchport port-security aging type {port_security.aging_type}")
            for mac in port_security.mac_addresses:
                commands.append(f"!  switchport port-security mac-address {mac}")

        return commands

    def _gen_stp(self, stp: STPConfig) -> List[str]:
        """Generate Spanning Tree Protocol configuration commands."""
        commands = [
            f"spanning-tree mode {stp.mode}",
            f"spanning-tree vlan 1-4094 priority {stp.priority}",
            f"spanning-tree vlan 1-4094 hello-time {stp.hello_time}",
            f"spanning-tree vlan 1-4094 forward-time {stp.forward_delay}",
            f"spanning-tree vlan 1-4094 max-age {stp.max_age}",
        ]

        for iface in stp.portfast_interfaces:
            commands.append(f"interface {iface}")
            commands.append(indent("spanning-tree portfast"))
            commands.append("exit")

        for iface in stp.bpduguard_interfaces:
            commands.append(f"interface {iface}")
            commands.append(indent("spanning-tree bpduguard enable"))
            commands.append("exit")

        return commands

    def _gen_etherchannel(self, ec: EtherChannelConfig) -> List[str]:
        """Generate EtherChannel configuration commands."""
        commands = []

        for iface in ec.member_interfaces:
            commands.append(f"interface {iface}")
            if ec.protocol == "lacp":
                commands.append(indent(f"channel-group {ec.group_number} mode {ec.mode}"))
            elif ec.protocol == "pagp":
                commands.append(indent(f"channel-group {ec.group_number} mode {ec.mode}"))
            else:  # "on"
                commands.append(indent(f"channel-group {ec.group_number} mode on"))
            commands.append("exit")

        # Port-channel interface
        commands.append(f"interface Port-channel{ec.group_number}")
        commands.append(indent(f"port-channel load-balance {ec.load_balance}"))
        commands.append("exit")

        return commands

    def _gen_hsrp(self, hsrp: HSRPConfig) -> List[str]:
        """Generate HSRP/VRRP/GLBP configuration commands for SVI."""
        commands = [
            f"interface {hsrp.interface}",
        ]

        if hsrp.protocol == "hsrp":
            commands.append(indent(f"standby {hsrp.group} ip {hsrp.virtual_ip}"))
            commands.append(indent(f"standby {hsrp.group} priority {hsrp.priority}"))
            if hsrp.preempt:
                commands.append(indent(f"standby {hsrp.group} preempt"))
            if hsrp.authentication:
                commands.append(indent(f"standby {hsrp.group} authentication {hsrp.authentication}"))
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

    def _gen_acl(self, acl: ACL) -> List[str]:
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

    def _gen_hardening(self, hardening: DeviceHardeningConfig) -> List[str]:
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

        commands.append(f"line vty 0 4")
        commands.append(indent(f"exec-timeout {hardening.exec_timeout} 0"))
        commands.append("exit")

        if hardening.login_block_for and hardening.login_attempts:
            commands.append(f"login block-for {hardening.login_block_for} attempts {hardening.login_attempts} within 60")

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