"""Configuration panel for device settings."""

import ipaddress
import tkinter as tk
from tkinter import ttk

import customtkinter as ctk

from cisco_gui.models.topology import (
    ACL,
    ACLRule,
    VLAN,
    Device,
    DeviceHardeningConfig,
    DHCPPool,
    EtherChannelConfig,
    HSRPConfig,
    Interface,
    InterfaceMode,
    NATConfig,
    RoutingProtocol,
    STPConfig,
)


def parse_rule(line, kind):
    words = line.split()
    action = words.pop(0)
    extended = kind == "extended"
    protocol = words.pop(0) if extended else "ip"

    def address():
        word = words.pop(0)
        if word == "host":
            word = words.pop(0) + "/32"
        if word != "any":
            ipaddress.IPv4Network(word, strict=False)
        return word

    def port():
        if not words or words[0] not in ("eq", "gt", "lt", "neq", "range"):
            return None
        size = 3 if words[0] == "range" else 2
        if len(words) < size:
            raise ValueError("missing port")
        taken = " ".join(words[:size])
        del words[:size]
        return taken

    data = {"action": action, "protocol": protocol, "source": address()}
    if extended:
        data.update(source_port=port(), destination=address(), destination_port=port())
    if words not in ([], ["log"]):
        raise ValueError("unexpected text")
    return ACLRule(log=bool(words), **data)


def format_rule(r, kind):
    extended = kind == "extended"
    parts = [r.action, r.protocol if extended else None, r.source,
             r.source_port, r.destination if extended else None,
             r.destination_port, "log" if r.log else None]
    return " ".join(p for p in parts if p)


def _edit(name):
    """Keep the selected row while typing, and report bad input."""
    def deco(fn):
        def wrapper(self, event=None):
            w = getattr(self, name) if name else None
            is_list = name == "interface_listbox"
            sel = (w.curselection() if is_list else w.selection()) if w else ()
            idx = (sel[0] if is_list else w.index(sel[0])) if sel else None
            try:
                fn(self, event)
            except ValueError:
                self.app.status_var.set("Please enter whole numbers only in number fields")
            if idx is not None:
                w.selection_set(idx if is_list else w.get_children()[idx])
        return wrapper
    return deco


# tree: (config list, {form widget: model field})
ROWS = {
    "vlan_tree": ("vlans", {"vlan_id": "id", "vlan_name": "name"}),
    "route_tree": ("routing", {"route_type": "type", "route_networks": "networks",
                   "route_process": "process_id", "route_hop": "next_hop"}),
    "dhcp_tree": ("dhcp_pools", {"dhcp_name": "name", "dhcp_network": "network",
                  "dhcp_router": "default_router", "dhcp_dns": "dns_servers",
                  "dhcp_lease": "lease_days"}),
    "acl_tree": ("acls", {"acl_name": "name", "acl_type": "type", "acl_apply": "applied_interfaces",
                 "acl_dir": "direction", "acl_rules": "rules"}),
    "ec_tree": ("etherchannels", {"ec_group": "group_number", "ec_protocol": "protocol",
                "ec_mode": "mode", "ec_members": "member_interfaces", "ec_lb": "load_balance"}),
    "hsrp_tree": ("hsrp_configs", {"hsrp_protocol": "protocol", "hsrp_group": "group",
                  "hsrp_vip": "virtual_ip", "hsrp_priority": "priority",
                  "hsrp_preempt": "preempt", "hsrp_interface": "interface"}),
}


class ConfigPanel(ctk.CTkFrame):
    """Right-side configuration panel for selected device."""

    def __init__(self, parent, app):
        super().__init__(parent, width=350)
        self.pack_propagate(False)
        self.app = app
        self.current_device: Device | None = None

        self._filled = {}
        self._setup_ui()
        self.interface_listbox.configure(exportselection=False)
        for name in ROWS:
            getattr(self, name).bind("<<TreeviewSelect>>", lambda e, n=name: self._fill_row(n))

    def _fill_row(self, name):
        tree = getattr(self, name)
        sel = tree.selection()
        if not sel or not self.current_device:
            self._filled.pop(name, None)
            return
        idx = tree.index(sel[0])
        if self._filled.get(name) == idx:
            return  # same row: don't overwrite what is being typed
        self._filled[name] = idx
        attr, fields = ROWS[name]
        row = getattr(self.current_device.config, attr)[idx]
        for widget_name, field in fields.items():
            widget, value = getattr(self, widget_name), getattr(row, field)
            if widget_name == "acl_rules":
                widget.delete("1.0", "end")
                widget.insert("1.0", "\n".join(format_rule(r, row.type) for r in value))
                continue
            if isinstance(widget, ctk.CTkCheckBox):
                widget.select() if value else widget.deselect()
                continue
            text = ", ".join(value) if isinstance(value, list) else "" if value is None else str(value)
            if isinstance(widget, ctk.CTkComboBox):
                widget.set(text)
            else:
                widget.delete(0, "end")
                widget.insert(0, text)

    def _setup_ui(self):
        # Title
        self.title_label = ctk.CTkLabel(
            self, text="Device Configuration", font=("Arial", 16, "bold")
        )
        self.title_label.pack(pady=10)

        # Device info (synced with the selected device by show_device / clear)
        self.device_info = ctk.CTkLabel(self, text="No device selected", text_color="gray")
        self.device_info.pack(pady=5)

        # Scrollable container so every form field stays reachable
        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=8, pady=8)

        self.sections = {}
        self._create_all_sections()
        for section in self.sections.values():
            section.pack(fill="x", pady=2)

    def _create_all_sections(self):
        """Build every config section inside an AccordionSection in the scroll frame."""
        from cisco_gui.gui import AccordionSection

        section_defs = [
            ("general", "General", self._setup_general_section),
            ("interfaces", "Interfaces", self._setup_interfaces_section),
            ("vlans", "VLANs", self._setup_vlans_section),
            ("routing", "Routing", self._setup_routing_section),
            ("ssh", "SSH", self._setup_ssh_section),
            ("dhcp", "DHCP", self._setup_dhcp_section),
            ("nat", "NAT", self._setup_nat_section),
            ("acl", "ACL", self._setup_acl_section),
            ("portsec", "Port Security", self._setup_portsec_section),
            ("stp", "STP", self._setup_stp_section),
            ("etherchannel", "EtherChannel", self._setup_etherchannel_section),
            ("hsrp", "HSRP/VRRP/GLBP", self._setup_hsrp_section),
            ("hardening", "Hardening", self._setup_hardening_section),
        ]
        for key, title, setup_method in section_defs:
            section = AccordionSection(
                self.scroll_frame, title, expanded=(key in ("general", "interfaces"))
            )
            section.pack(fill="x", pady=2)
            self.sections[key] = section
            setup_method(section.content)

    def _setup_general_section(self, parent):
        frame = parent

        # Hostname
        ctk.CTkLabel(frame, text="Hostname:").pack(anchor="w", padx=10, pady=(10, 0))
        self.hostname_entry = ctk.CTkEntry(frame, placeholder_text="Router1")
        self.hostname_entry.pack(fill="x", padx=10, pady=5)
        self.hostname_entry.bind("<KeyRelease>", self._on_hostname_change)

        # Enable password
        ctk.CTkLabel(frame, text="Enable Secret:").pack(anchor="w", padx=10, pady=(10, 0))
        self.enable_entry = ctk.CTkEntry(frame, placeholder_text="cisco", show="*")
        self.enable_entry.pack(fill="x", padx=10, pady=5)
        self.enable_entry.bind("<KeyRelease>", self._on_enable_change)

        # Device type display
        ctk.CTkLabel(frame, text="Device Type:").pack(anchor="w", padx=10, pady=(10, 0))
        self.type_label = ctk.CTkLabel(frame, text="—", text_color="gray")
        self.type_label.pack(anchor="w", padx=10, pady=5)

    def _setup_interfaces_section(self, parent):
        frame = parent

        # Toolbar
        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(toolbar, text="+ Add Interface", width=120, command=self._add_interface).pack(
            side="left", padx=5
        )
        ctk.CTkButton(toolbar, text="− Remove", width=80, command=self._remove_interface).pack(
            side="left", padx=5
        )

        # Interface list (tk.Listbox is a native widget, so style it directly)
        self.interface_listbox = tk.Listbox(
            frame,
            bg="#16161e",
            fg="#c0caf5",
            selectbackground="#7aa2f7",
            selectforeground="#1a1b26",
            activestyle="none",
            font=("Consolas", 10),
        )
        self.interface_listbox.pack(fill="both", expand=True, padx=5, pady=5)
        self.interface_listbox.bind("<<ListboxSelect>>", self._on_interface_select)

        # Interface config frame
        self.iface_config = ctk.CTkFrame(frame)
        self.iface_config.pack(fill="x", padx=5, pady=5)

        self._setup_interface_config()

    def _setup_interface_config(self):
        """Setup interface configuration form."""
        frame = self.iface_config

        # Name
        ctk.CTkLabel(frame, text="Interface Name:").grid(
            row=0, column=0, sticky="w", padx=5, pady=2
        )
        self.iface_name = ctk.CTkEntry(frame, placeholder_text="GigabitEthernet0/0")
        self.iface_name.grid(row=0, column=1, sticky="ew", padx=5, pady=2)
        self.iface_name.bind("<KeyRelease>", self._on_iface_change)

        # Description
        ctk.CTkLabel(frame, text="Description:").grid(row=1, column=0, sticky="w", padx=5, pady=2)
        self.iface_desc = ctk.CTkEntry(frame, placeholder_text="Link to Switch1")
        self.iface_desc.grid(row=1, column=1, sticky="ew", padx=5, pady=2)
        self.iface_desc.bind("<KeyRelease>", self._on_iface_change)

        # Mode
        ctk.CTkLabel(frame, text="Mode:").grid(row=2, column=0, sticky="w", padx=5, pady=2)
        self.iface_mode = ctk.CTkComboBox(frame, values=["routed", "access", "trunk"])
        self.iface_mode.grid(row=2, column=1, sticky="ew", padx=5, pady=2)
        self.iface_mode.configure(command=self._on_iface_change)

        # IP Address (for routed)
        ctk.CTkLabel(frame, text="IP Address (CIDR):").grid(
            row=3, column=0, sticky="w", padx=5, pady=2
        )
        self.iface_ip = ctk.CTkEntry(frame, placeholder_text="192.168.1.1/24")
        self.iface_ip.grid(row=3, column=1, sticky="ew", padx=5, pady=2)
        self.iface_ip.bind("<KeyRelease>", self._on_iface_change)

        # Access VLAN
        ctk.CTkLabel(frame, text="Access VLAN:").grid(row=4, column=0, sticky="w", padx=5, pady=2)
        self.iface_access_vlan = ctk.CTkEntry(frame, placeholder_text="10")
        self.iface_access_vlan.grid(row=4, column=1, sticky="ew", padx=5, pady=2)
        self.iface_access_vlan.bind("<KeyRelease>", self._on_iface_change)

        # Trunk Allowed VLANs
        ctk.CTkLabel(frame, text="Trunk Allowed VLANs:").grid(
            row=5, column=0, sticky="w", padx=5, pady=2
        )
        self.iface_trunk_vlans = ctk.CTkEntry(frame, placeholder_text="10,20,30")
        self.iface_trunk_vlans.grid(row=5, column=1, sticky="ew", padx=5, pady=2)
        self.iface_trunk_vlans.bind("<KeyRelease>", self._on_iface_change)

        frame.columnconfigure(1, weight=1)

    def _setup_vlans_section(self, parent):
        frame = parent

        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(toolbar, text="+ Add VLAN", width=100, command=self._add_vlan).pack(
            side="left", padx=5
        )
        ctk.CTkButton(toolbar, text="− Remove", width=80, command=self._remove_vlan).pack(
            side="left", padx=5
        )

        # VLAN tree
        columns = ("ID", "Name", "Interfaces")
        self.vlan_tree = ttk.Treeview(frame, columns=columns, show="headings", height=10)
        for col in columns:
            self.vlan_tree.heading(col, text=col)
            self.vlan_tree.column(col, width=80, anchor="center")
        self.vlan_tree.pack(fill="both", expand=True, padx=5, pady=5)

        # VLAN config
        vlan_config = ctk.CTkFrame(frame)
        vlan_config.pack(fill="x", padx=5, pady=5)

        ctk.CTkLabel(vlan_config, text="VLAN ID:").grid(row=0, column=0, padx=5, pady=2)
        self.vlan_id = ctk.CTkEntry(vlan_config, width=80)
        self.vlan_id.grid(row=0, column=1, padx=5, pady=2)
        self.vlan_id.bind("<KeyRelease>", self._on_vlan_change)

        ctk.CTkLabel(vlan_config, text="Name:").grid(row=1, column=0, padx=5, pady=2)
        self.vlan_name = ctk.CTkEntry(vlan_config)
        self.vlan_name.grid(row=1, column=1, sticky="ew", padx=5, pady=2)
        self.vlan_name.bind("<KeyRelease>", self._on_vlan_change)

        vlan_config.columnconfigure(1, weight=1)

    def _setup_routing_section(self, parent):
        frame = parent

        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(toolbar, text="+ Add Route", width=100, command=self._add_route).pack(
            side="left", padx=5
        )
        ctk.CTkButton(toolbar, text="− Remove", width=80, command=self._remove_route).pack(
            side="left", padx=5
        )

        # Routing list
        columns = ("Type", "Networks", "Process/AS")
        self.route_tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        for col in columns:
            self.route_tree.heading(col, text=col)
            self.route_tree.column(col, width=100, anchor="center")
        self.route_tree.pack(fill="both", expand=True, padx=5, pady=5)

        # Route config
        route_config = ctk.CTkFrame(frame)
        route_config.pack(fill="x", padx=5, pady=5)

        ctk.CTkLabel(route_config, text="Type:").grid(row=0, column=0, padx=5, pady=2)
        self.route_type = ctk.CTkComboBox(route_config, values=["static", "ospf", "eigrp", "rip"])
        self.route_type.grid(row=0, column=1, sticky="ew", padx=5, pady=2)
        self.route_type.configure(command=self._on_route_change)

        ctk.CTkLabel(route_config, text="Network(s):").grid(row=1, column=0, padx=5, pady=2)
        self.route_networks = ctk.CTkEntry(
            route_config, placeholder_text="192.168.1.0/24, 10.0.0.0/8"
        )
        self.route_networks.grid(row=1, column=1, sticky="ew", padx=5, pady=2)
        self.route_networks.bind("<KeyRelease>", self._on_route_change)

        ctk.CTkLabel(route_config, text="Process ID / AS:").grid(row=2, column=0, padx=5, pady=2)
        self.route_process = ctk.CTkEntry(route_config, placeholder_text="1 (OSPF) or 100 (EIGRP)")
        self.route_process.grid(row=2, column=1, sticky="ew", padx=5, pady=2)
        self.route_process.bind("<KeyRelease>", self._on_route_change)

        ctk.CTkLabel(route_config, text="Next hop (static):").grid(row=3, column=0, padx=5, pady=2)
        self.route_hop = ctk.CTkEntry(route_config, placeholder_text="10.0.0.2")
        self.route_hop.grid(row=3, column=1, sticky="ew", padx=5, pady=2)
        self.route_hop.bind("<KeyRelease>", self._on_route_change)

        route_config.columnconfigure(1, weight=1)

    def _setup_ssh_section(self, parent):
        frame = parent

        ctk.CTkLabel(frame, text="SSH Configuration", font=("Arial", 14, "bold")).pack(pady=10)

        # Enable SSH checkbox
        self.ssh_enabled = ctk.CTkCheckBox(frame, text="Enable SSH", command=self._on_ssh_toggle)
        self.ssh_enabled.pack(anchor="w", padx=20, pady=5)

        ssh_frame = ctk.CTkFrame(frame)
        ssh_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(ssh_frame, text="Username:").grid(row=0, column=0, padx=5, pady=5)
        self.ssh_user = ctk.CTkEntry(ssh_frame, placeholder_text="admin")
        self.ssh_user.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        self.ssh_user.bind("<KeyRelease>", self._on_ssh_change)

        ctk.CTkLabel(ssh_frame, text="Password:").grid(row=1, column=0, padx=5, pady=5)
        self.ssh_pass = ctk.CTkEntry(ssh_frame, placeholder_text="cisco", show="*")
        self.ssh_pass.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        self.ssh_pass.bind("<KeyRelease>", self._on_ssh_change)

        ctk.CTkLabel(ssh_frame, text="Domain:").grid(row=2, column=0, padx=5, pady=5)
        self.ssh_domain = ctk.CTkEntry(ssh_frame, placeholder_text="local")
        self.ssh_domain.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
        self.ssh_domain.bind("<KeyRelease>", self._on_ssh_change)

        ctk.CTkLabel(ssh_frame, text="Key Modulus:").grid(row=3, column=0, padx=5, pady=5)
        self.ssh_modulus = ctk.CTkComboBox(ssh_frame, values=["1024", "2048", "4096"])
        self.ssh_modulus.grid(row=3, column=1, sticky="ew", padx=5, pady=5)
        self.ssh_modulus.configure(command=self._on_ssh_change)

        ssh_frame.columnconfigure(1, weight=1)

    def show_device(self, device: Device):
        """Display configuration for a device."""
        self.current_device = device
        self._filled.clear()
        self.device_info.configure(text=f"{device.type.value.upper()}: {device.name}")
        self.type_label.configure(text=device.type.value.upper())

        # Load values
        config = device.config

        self.hostname_entry.delete(0, "end")
        self.hostname_entry.insert(0, config.hostname)

        self.enable_entry.delete(0, "end")
        if config.enable_password:
            self.enable_entry.insert(0, config.enable_password)

        self._load_interfaces()
        self._load_vlans()
        self._load_routing()
        self._load_ssh()
        self._load_dhcp()
        self._load_nat()
        self._load_acl()
        self._load_portsec()
        self._load_stp()
        self._load_etherchannel()
        self._load_hsrp()
        self._load_hardening()

    def clear(self):
        """Clear the panel."""
        self.current_device = None
        self.device_info.configure(text="No device selected")
        self.type_label.configure(text="—")

        self.hostname_entry.delete(0, "end")
        self.enable_entry.delete(0, "end")
        self.interface_listbox.delete(0, "end")
        self._clear_interface_form()
        self.vlan_tree.delete(*self.vlan_tree.get_children())
        self._clear_vlan_form()
        self.route_tree.delete(*self.route_tree.get_children())
        self._clear_route_form()
        self._clear_ssh_form()
        self.ssh_enabled.deselect()
        self._clear_dhcp_form()
        self.dhcp_tree.delete(*self.dhcp_tree.get_children())
        self._clear_nat_form()
        self._clear_acl_form()
        self.acl_tree.delete(*self.acl_tree.get_children())
        self.portsec_enabled.deselect()
        self._clear_ec_form()
        self.ec_tree.delete(*self.ec_tree.get_children())
        self._clear_hsrp_form()
        self.hsrp_tree.delete(*self.hsrp_tree.get_children())
        self._load_hardening()

    def _load_interfaces(self):
        self.interface_listbox.delete(0, "end")
        for iface in self.current_device.config.interfaces:
            self.interface_listbox.insert("end", f"{iface.name} ({iface.mode.value})")

    def _load_vlans(self):
        self.vlan_tree.delete(*self.vlan_tree.get_children())
        for vlan in self.current_device.config.vlans:
            ifaces = ", ".join(vlan.interfaces) if vlan.interfaces else "—"
            self.vlan_tree.insert("", "end", values=(vlan.id, vlan.name, ifaces))

    def _load_routing(self):
        self.route_tree.delete(*self.route_tree.get_children())
        for route in self.current_device.config.routing:
            networks = ", ".join(route.networks) if route.networks else "—"
            process = str(route.process_id) if route.process_id else "—"
            self.route_tree.insert("", "end", values=(route.type, networks, process))

    def _load_ssh(self):
        if self.current_device.config.ssh_config:
            ssh = self.current_device.config.ssh_config
            self.ssh_enabled.select()
            self.ssh_user.delete(0, "end")
            self.ssh_user.insert(0, ssh.username)
            self.ssh_pass.delete(0, "end")
            self.ssh_pass.insert(0, ssh.password)
            self.ssh_domain.delete(0, "end")
            self.ssh_domain.insert(0, ssh.domain_name)
            self.ssh_modulus.set(str(ssh.key_modulus))
        else:
            self.ssh_enabled.deselect()
            self._clear_ssh_form()

    def _clear_interface_form(self):
        self.iface_name.delete(0, "end")
        self.iface_desc.delete(0, "end")
        self.iface_mode.set("routed")
        self.iface_ip.delete(0, "end")
        self.iface_access_vlan.delete(0, "end")
        self.iface_trunk_vlans.delete(0, "end")

    def _clear_vlan_form(self):
        self.vlan_id.delete(0, "end")
        self.vlan_name.delete(0, "end")

    def _clear_route_form(self):
        self.route_type.set("static")
        self.route_networks.delete(0, "end")
        self.route_process.delete(0, "end")

    def _clear_ssh_form(self):
        self.ssh_user.delete(0, "end")
        self.ssh_pass.delete(0, "end")
        self.ssh_domain.delete(0, "end")
        self.ssh_modulus.set("2048")

    # Event handlers
    def _on_hostname_change(self, event=None):
        if self.current_device:
            self.current_device.config.hostname = self.hostname_entry.get()
            self.current_device.name = self.hostname_entry.get()
            self.app.canvas.device_widgets[self.current_device.id].update_name(
                self.current_device.name
            )
            self.device_info.configure(
                text=f"{self.current_device.type.value.upper()}: {self.current_device.name}"
            )

    def _on_enable_change(self, event=None):
        if self.current_device:
            val = self.enable_entry.get()
            self.current_device.config.enable_password = val if val else None

    def _add_interface(self):
        if not self.current_device:
            return
        names = self.app._get_available_interfaces(self.current_device)
        used = {i.name for i in self.current_device.config.interfaces}
        name = next((n for n in names if n not in used), None)
        if not name:
            return
        mode = "access" if self.current_device.type.value == "switch" else "routed"
        iface = Interface(name=name, mode=mode)
        self.current_device.config.interfaces.append(iface)
        self._load_interfaces()

    def _remove_interface(self):
        if not self.current_device:
            return
        sel = self.interface_listbox.curselection()
        if sel:
            idx = sel[0]
            self.current_device.config.interfaces.pop(idx)
            self._load_interfaces()
            self._clear_interface_form()

    def _on_interface_select(self, event=None):
        if not self.current_device:
            return
        sel = self.interface_listbox.curselection()
        if sel:
            idx = sel[0]
            iface = self.current_device.config.interfaces[idx]
            self._fill_interface_form(iface)

    def _fill_interface_form(self, iface: Interface):
        self.iface_name.delete(0, "end")
        self.iface_name.insert(0, iface.name)
        self.iface_desc.delete(0, "end")
        if iface.description:
            self.iface_desc.insert(0, iface.description)
        self.iface_mode.set(iface.mode.value)
        self.iface_ip.delete(0, "end")
        if iface.ip_address:
            self.iface_ip.insert(0, iface.ip_address)
        self.iface_access_vlan.delete(0, "end")
        if iface.vlan:
            self.iface_access_vlan.insert(0, str(iface.vlan))
        self.iface_trunk_vlans.delete(0, "end")
        if iface.trunk_allowed_vlans:
            self.iface_trunk_vlans.insert(0, ",".join(str(v) for v in iface.trunk_allowed_vlans))

    @_edit('interface_listbox')
    def _on_iface_change(self, event=None):
        if not self.current_device:
            return
        sel = self.interface_listbox.curselection()
        if sel:
            idx = sel[0]
            iface = self.current_device.config.interfaces[idx]
            iface.name = self.iface_name.get()
            iface.description = self.iface_desc.get() or None
            iface.mode = InterfaceMode(self.iface_mode.get())
            mode = iface.mode.value
            svi = iface.name.lower().startswith("vlan")
            ip = self.iface_ip.get().strip()
            # Only keep a complete address, so half-typed text can't break generation
            try:
                ipaddress.IPv4Interface(ip)
                valid = "/" in ip
            except ValueError:
                valid = False
            iface.ip_address = ip if valid and (mode == "routed" or svi) else None
            vlan = self.iface_access_vlan.get()
            iface.vlan = int(vlan) if mode == "access" and vlan else None
            trunk = self.iface_trunk_vlans.get().split(",") if mode == "trunk" else []
            iface.trunk_allowed_vlans = [int(v) for v in trunk if v.strip()]
            self._load_interfaces()

    def _add_vlan(self):
        if not self.current_device:
            return
        used = {v.id for v in self.current_device.config.vlans}
        new_id = next(i for i in range(10, 4095) if i not in used)
        vlan = VLAN(id=new_id, name=f"VLAN{new_id}")
        self.current_device.config.vlans.append(vlan)
        self._load_vlans()

    def _remove_vlan(self):
        if not self.current_device:
            return
        sel = self.vlan_tree.selection()
        if sel:
            item = sel[0]
            idx = self.vlan_tree.index(item)
            self.current_device.config.vlans.pop(idx)
            self._load_vlans()
            self._clear_vlan_form()

    @_edit('vlan_tree')
    def _on_vlan_change(self, event=None):
        if not self.current_device:
            return
        sel = self.vlan_tree.selection()
        if sel:
            item = sel[0]
            idx = self.vlan_tree.index(item)
            vlan = self.current_device.config.vlans[idx]
            vlan.id = int(self.vlan_id.get()) if self.vlan_id.get() else 1
            vlan.name = self.vlan_name.get()
            self._load_vlans()

    def _add_route(self):
        if not self.current_device:
            return
        route = RoutingProtocol(type="static", networks=[], next_hop="")
        self.current_device.config.routing.append(route)
        self._load_routing()

    def _remove_route(self):
        if not self.current_device:
            return
        sel = self.route_tree.selection()
        if sel:
            item = sel[0]
            idx = self.route_tree.index(item)
            self.current_device.config.routing.pop(idx)
            self._load_routing()
            self._clear_route_form()

    @_edit('route_tree')
    def _on_route_change(self, event=None):
        if not self.current_device:
            return
        sel = self.route_tree.selection()
        if sel:
            item = sel[0]
            idx = self.route_tree.index(item)
            route = self.current_device.config.routing[idx]
            route.type = self.route_type.get()
            route.networks = [n.strip() for n in self.route_networks.get().split(",") if n.strip()]
            pid = int(self.route_process.get()) if self.route_process.get() else None
            route.process_id = None if route.type == "rip" else pid
            if route.type in ("ospf", "eigrp") and pid is None:
                route.process_id = 1
            route.next_hop = self.route_hop.get().strip()
            self._load_routing()

    def _on_ssh_toggle(self):
        if not self.current_device:
            return
        if self.ssh_enabled.get():
            from ..models.topology import SSHConfig

            self.current_device.config.ssh_config = SSHConfig(username="admin", password="cisco")
            self._load_ssh()
        else:
            self.current_device.config.ssh_config = None
            self._clear_ssh_form()

    @_edit(None)
    def _on_ssh_change(self, event=None):
        if not self.current_device or not self.current_device.config.ssh_config:
            return
        ssh = self.current_device.config.ssh_config
        ssh.username = self.ssh_user.get()
        ssh.password = self.ssh_pass.get()
        ssh.domain_name = self.ssh_domain.get()
        ssh.key_modulus = int(self.ssh_modulus.get())

    # ==================== NEW CCNA TABS ====================

    def _setup_dhcp_section(self, parent):
        frame = parent

        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(toolbar, text="+ Add Pool", width=100, command=self._add_dhcp_pool).pack(
            side="left", padx=5
        )
        ctk.CTkButton(toolbar, text="− Remove", width=80, command=self._remove_dhcp_pool).pack(
            side="left", padx=5
        )

        columns = ("Name", "Network", "Router", "DNS", "Lease")
        self.dhcp_tree = ttk.Treeview(frame, columns=columns, show="headings", height=8)
        for col in columns:
            self.dhcp_tree.heading(col, text=col)
            self.dhcp_tree.column(col, width=70, anchor="center")
        self.dhcp_tree.pack(fill="both", expand=True, padx=5, pady=5)

        dhcp_form = ctk.CTkFrame(frame)
        dhcp_form.pack(fill="x", padx=5, pady=5)

        ctk.CTkLabel(dhcp_form, text="Pool Name:").grid(row=0, column=0, padx=5, pady=2)
        self.dhcp_name = ctk.CTkEntry(dhcp_form, width=100)
        self.dhcp_name.grid(row=0, column=1, padx=5, pady=2)
        self.dhcp_name.bind("<KeyRelease>", self._on_dhcp_change)

        ctk.CTkLabel(dhcp_form, text="Network (CIDR):").grid(row=1, column=0, padx=5, pady=2)
        self.dhcp_network = ctk.CTkEntry(dhcp_form, placeholder_text="192.168.10.0/24")
        self.dhcp_network.grid(row=1, column=1, sticky="ew", padx=5, pady=2)
        self.dhcp_network.bind("<KeyRelease>", self._on_dhcp_change)

        ctk.CTkLabel(dhcp_form, text="Default Router:").grid(row=2, column=0, padx=5, pady=2)
        self.dhcp_router = ctk.CTkEntry(dhcp_form, placeholder_text="192.168.10.1")
        self.dhcp_router.grid(row=2, column=1, sticky="ew", padx=5, pady=2)
        self.dhcp_router.bind("<KeyRelease>", self._on_dhcp_change)

        ctk.CTkLabel(dhcp_form, text="DNS Servers:").grid(row=3, column=0, padx=5, pady=2)
        self.dhcp_dns = ctk.CTkEntry(dhcp_form, placeholder_text="8.8.8.8, 8.8.4.4")
        self.dhcp_dns.grid(row=3, column=1, sticky="ew", padx=5, pady=2)
        self.dhcp_dns.bind("<KeyRelease>", self._on_dhcp_change)

        ctk.CTkLabel(dhcp_form, text="Lease Days:").grid(row=4, column=0, padx=5, pady=2)
        self.dhcp_lease = ctk.CTkEntry(dhcp_form, placeholder_text="1")
        self.dhcp_lease.grid(row=4, column=1, sticky="ew", padx=5, pady=2)
        self.dhcp_lease.bind("<KeyRelease>", self._on_dhcp_change)

        dhcp_form.columnconfigure(1, weight=1)

    def _setup_nat_section(self, parent):
        frame = parent

        ctk.CTkLabel(frame, text="NAT/PAT Configuration", font=("Arial", 14, "bold")).pack(pady=10)

        # Inside interfaces
        inside_frame = ctk.CTkFrame(frame)
        inside_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(inside_frame, text="Inside Interfaces (comma-separated):").pack(
            anchor="w", padx=10, pady=5
        )
        self.nat_inside = ctk.CTkEntry(inside_frame, placeholder_text="GigabitEthernet0/0")
        self.nat_inside.pack(fill="x", padx=10, pady=5)
        self.nat_inside.bind("<KeyRelease>", self._on_nat_change)

        # Outside interfaces
        outside_frame = ctk.CTkFrame(frame)
        outside_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(outside_frame, text="Outside Interfaces (comma-separated):").pack(
            anchor="w", padx=10, pady=5
        )
        self.nat_outside = ctk.CTkEntry(outside_frame, placeholder_text="GigabitEthernet0/1")
        self.nat_outside.pack(fill="x", padx=10, pady=5)
        self.nat_outside.bind("<KeyRelease>", self._on_nat_change)

        # PAT interface
        pat_frame = ctk.CTkFrame(frame)
        pat_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(pat_frame, text="PAT Overload Interface:").pack(anchor="w", padx=10, pady=5)
        self.nat_pat = ctk.CTkEntry(pat_frame, placeholder_text="GigabitEthernet0/1")
        self.nat_pat.pack(fill="x", padx=10, pady=5)
        self.nat_pat.bind("<KeyRelease>", self._on_nat_change)

        # Access list
        acl_frame = ctk.CTkFrame(frame)
        acl_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(acl_frame, text="Access List Name/Number:").pack(anchor="w", padx=10, pady=5)
        self.nat_acl = ctk.CTkEntry(acl_frame, placeholder_text="1 or NAT_ACL")
        self.nat_acl.pack(fill="x", padx=10, pady=5)
        self.nat_acl.bind("<KeyRelease>", self._on_nat_change)

        # Static mappings
        static_frame = ctk.CTkFrame(frame)
        static_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(
            static_frame, text="Static Mappings (inside_ip=outside_ip, one per line):"
        ).pack(anchor="w", padx=10, pady=5)
        self.nat_static = ctk.CTkTextbox(static_frame, height=80)
        self.nat_static.pack(fill="x", padx=10, pady=5)
        self.nat_static.bind("<KeyRelease>", self._on_nat_change)

    def _setup_acl_section(self, parent):
        frame = parent

        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(toolbar, text="+ Add ACL", width=100, command=self._add_acl).pack(
            side="left", padx=5
        )
        ctk.CTkButton(toolbar, text="− Remove", width=80, command=self._remove_acl).pack(
            side="left", padx=5
        )

        columns = ("Name", "Type", "Rules", "Applied")
        self.acl_tree = ttk.Treeview(frame, columns=columns, show="headings", height=6)
        for col in columns:
            self.acl_tree.heading(col, text=col)
            self.acl_tree.column(col, width=80, anchor="center")
        self.acl_tree.pack(fill="both", expand=True, padx=5, pady=5)

        acl_form = ctk.CTkFrame(frame)
        acl_form.pack(fill="x", padx=5, pady=5)

        ctk.CTkLabel(acl_form, text="ACL Name/Number:").grid(row=0, column=0, padx=5, pady=2)
        self.acl_name = ctk.CTkEntry(acl_form, width=100)
        self.acl_name.grid(row=0, column=1, padx=5, pady=2)
        self.acl_name.bind("<KeyRelease>", self._on_acl_change)

        ctk.CTkLabel(acl_form, text="Type:").grid(row=1, column=0, padx=5, pady=2)
        self.acl_type = ctk.CTkComboBox(acl_form, values=["standard", "extended"])
        self.acl_type.grid(row=1, column=1, sticky="ew", padx=5, pady=2)
        self.acl_type.configure(command=self._on_acl_change)

        ctk.CTkLabel(acl_form, text="Apply to:").grid(row=2, column=0, padx=5, pady=2)
        self.acl_apply = ctk.CTkEntry(acl_form, placeholder_text="GigabitEthernet0/0")
        self.acl_apply.grid(row=2, column=1, sticky="ew", padx=5, pady=2)
        self.acl_apply.bind("<KeyRelease>", self._on_acl_change)
        ctk.CTkLabel(acl_form, text="Direction:").grid(row=3, column=0, padx=5, pady=2)
        self.acl_dir = ctk.CTkComboBox(acl_form, values=["in", "out"], command=self._on_acl_change)
        self.acl_dir.grid(row=3, column=1, sticky="ew", padx=5, pady=2)
        ctk.CTkLabel(acl_form, text="Rules, one per line, e.g.\npermit tcp 192.168.1.0/24 any eq 80").grid(
            row=4, column=0, columnspan=2, padx=5)
        self.acl_rules = ctk.CTkTextbox(acl_form, height=90, wrap="none")
        self.acl_rules.grid(row=5, column=0, columnspan=2, sticky="ew", padx=5, pady=2)
        self.acl_rules.bind("<KeyRelease>", self._on_acl_change)

        acl_form.columnconfigure(1, weight=1)

    def _setup_portsec_section(self, parent):
        frame = parent

        ctk.CTkLabel(frame, text="Port Security Configuration", font=("Arial", 14, "bold")).pack(
            pady=10
        )

        self.portsec_enabled = ctk.CTkCheckBox(
            frame, text="Enable Port Security", command=self._on_portsec_toggle
        )
        self.portsec_enabled.pack(anchor="w", padx=20, pady=5)

        ps_frame = ctk.CTkFrame(frame)
        ps_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(ps_frame, text="Max MAC Addresses:").grid(row=0, column=0, padx=5, pady=5)
        self.portsec_max = ctk.CTkEntry(ps_frame, width=80, placeholder_text="1")
        self.portsec_max.grid(row=0, column=1, padx=5, pady=5)
        self.portsec_max.bind("<KeyRelease>", self._on_portsec_change)

        ctk.CTkLabel(ps_frame, text="Violation Mode:").grid(row=1, column=0, padx=5, pady=5)
        self.portsec_violation = ctk.CTkComboBox(
            ps_frame, values=["protect", "restrict", "shutdown"]
        )
        self.portsec_violation.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        self.portsec_violation.configure(command=self._on_portsec_change)

        ctk.CTkLabel(ps_frame, text="Aging Time (min):").grid(row=2, column=0, padx=5, pady=5)
        self.portsec_aging = ctk.CTkEntry(ps_frame, width=80, placeholder_text="0")
        self.portsec_aging.grid(row=2, column=1, padx=5, pady=5)
        self.portsec_aging.bind("<KeyRelease>", self._on_portsec_change)

        ctk.CTkLabel(ps_frame, text="Aging Type:").grid(row=3, column=0, padx=5, pady=5)
        self.portsec_aging_type = ctk.CTkComboBox(ps_frame, values=["absolute", "inactivity"])
        self.portsec_aging_type.grid(row=3, column=1, sticky="ew", padx=5, pady=5)
        self.portsec_aging_type.configure(command=self._on_portsec_change)

        ps_frame.columnconfigure(1, weight=1)

    def _setup_stp_section(self, parent):
        frame = parent

        ctk.CTkLabel(
            frame, text="Spanning Tree Protocol Configuration", font=("Arial", 14, "bold")
        ).pack(pady=10)

        stp_frame = ctk.CTkFrame(frame)
        stp_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(stp_frame, text="Mode:").grid(row=0, column=0, padx=5, pady=5)
        self.stp_mode = ctk.CTkComboBox(stp_frame, values=["pvst", "rapid-pvst", "mst"])
        self.stp_mode.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        self.stp_mode.configure(command=self._on_stp_change)

        ctk.CTkLabel(stp_frame, text="Priority:").grid(row=1, column=0, padx=5, pady=5)
        self.stp_priority = ctk.CTkEntry(stp_frame, width=80, placeholder_text="32768")
        self.stp_priority.grid(row=1, column=1, padx=5, pady=5)
        self.stp_priority.bind("<KeyRelease>", self._on_stp_change)

        ctk.CTkLabel(stp_frame, text="Hello Time:").grid(row=2, column=0, padx=5, pady=5)
        self.stp_hello = ctk.CTkEntry(stp_frame, width=80, placeholder_text="2")
        self.stp_hello.grid(row=2, column=1, padx=5, pady=5)
        self.stp_hello.bind("<KeyRelease>", self._on_stp_change)

        ctk.CTkLabel(stp_frame, text="Forward Delay:").grid(row=3, column=0, padx=5, pady=5)
        self.stp_forward = ctk.CTkEntry(stp_frame, width=80, placeholder_text="15")
        self.stp_forward.grid(row=3, column=1, padx=5, pady=5)
        self.stp_forward.bind("<KeyRelease>", self._on_stp_change)

        ctk.CTkLabel(stp_frame, text="Max Age:").grid(row=4, column=0, padx=5, pady=5)
        self.stp_maxage = ctk.CTkEntry(stp_frame, width=80, placeholder_text="20")
        self.stp_maxage.grid(row=4, column=1, padx=5, pady=5)
        self.stp_maxage.bind("<KeyRelease>", self._on_stp_change)

        ctk.CTkLabel(stp_frame, text="PortFast Interfaces:").grid(row=5, column=0, padx=5, pady=5)
        self.stp_portfast = ctk.CTkEntry(stp_frame, placeholder_text="Fa0/1, Fa0/2")
        self.stp_portfast.grid(row=5, column=1, sticky="ew", padx=5, pady=5)
        self.stp_portfast.bind("<KeyRelease>", self._on_stp_change)

        ctk.CTkLabel(stp_frame, text="BPDU Guard Interfaces:").grid(row=6, column=0, padx=5, pady=5)
        self.stp_bpduguard = ctk.CTkEntry(stp_frame, placeholder_text="Fa0/1, Fa0/2")
        self.stp_bpduguard.grid(row=6, column=1, sticky="ew", padx=5, pady=5)
        self.stp_bpduguard.bind("<KeyRelease>", self._on_stp_change)

        stp_frame.columnconfigure(1, weight=1)

    def _setup_etherchannel_section(self, parent):
        frame = parent

        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(
            toolbar, text="+ Add Channel", width=120, command=self._add_etherchannel
        ).pack(side="left", padx=5)
        ctk.CTkButton(toolbar, text="− Remove", width=80, command=self._remove_etherchannel).pack(
            side="left", padx=5
        )

        columns = ("Group", "Protocol", "Mode", "Members")
        self.ec_tree = ttk.Treeview(frame, columns=columns, show="headings", height=6)
        for col in columns:
            self.ec_tree.heading(col, text=col)
            self.ec_tree.column(col, width=80, anchor="center")
        self.ec_tree.pack(fill="both", expand=True, padx=5, pady=5)

        ec_form = ctk.CTkFrame(frame)
        ec_form.pack(fill="x", padx=5, pady=5)

        ctk.CTkLabel(ec_form, text="Group Number:").grid(row=0, column=0, padx=5, pady=2)
        self.ec_group = ctk.CTkEntry(ec_form, width=80, placeholder_text="1")
        self.ec_group.grid(row=0, column=1, padx=5, pady=2)
        self.ec_group.bind("<KeyRelease>", self._on_ec_change)

        ctk.CTkLabel(ec_form, text="Protocol:").grid(row=1, column=0, padx=5, pady=2)
        self.ec_protocol = ctk.CTkComboBox(ec_form, values=["lacp", "pagp", "on"])
        self.ec_protocol.grid(row=1, column=1, sticky="ew", padx=5, pady=2)
        self.ec_protocol.configure(command=self._on_ec_change)

        ctk.CTkLabel(ec_form, text="Mode:").grid(row=2, column=0, padx=5, pady=2)
        self.ec_mode = ctk.CTkComboBox(
            ec_form, values=["active", "passive", "desirable", "auto", "on"]
        )
        self.ec_mode.grid(row=2, column=1, sticky="ew", padx=5, pady=2)
        self.ec_mode.configure(command=self._on_ec_change)

        ctk.CTkLabel(ec_form, text="Members:").grid(row=3, column=0, padx=5, pady=2)
        self.ec_members = ctk.CTkEntry(ec_form, placeholder_text="Fa0/1, Fa0/2")
        self.ec_members.grid(row=3, column=1, sticky="ew", padx=5, pady=2)
        self.ec_members.bind("<KeyRelease>", self._on_ec_change)

        ctk.CTkLabel(ec_form, text="Load Balance:").grid(row=4, column=0, padx=5, pady=2)
        self.ec_lb = ctk.CTkComboBox(
            ec_form, values=["src-mac", "dst-mac", "src-dst-mac", "src-ip", "dst-ip", "src-dst-ip"]
        )
        self.ec_lb.grid(row=4, column=1, sticky="ew", padx=5, pady=2)
        self.ec_lb.configure(command=self._on_ec_change)

        ec_form.columnconfigure(1, weight=1)

    def _setup_hsrp_section(self, parent):
        frame = parent

        toolbar = ctk.CTkFrame(frame)
        toolbar.pack(fill="x", padx=5, pady=5)

        ctk.CTkButton(toolbar, text="+ Add Group", width=100, command=self._add_hsrp).pack(
            side="left", padx=5
        )
        ctk.CTkButton(toolbar, text="− Remove", width=80, command=self._remove_hsrp).pack(
            side="left", padx=5
        )

        columns = ("Protocol", "Group", "Virtual IP", "Priority", "Interface")
        self.hsrp_tree = ttk.Treeview(frame, columns=columns, show="headings", height=6)
        for col in columns:
            self.hsrp_tree.heading(col, text=col)
            self.hsrp_tree.column(col, width=80, anchor="center")
        self.hsrp_tree.pack(fill="both", expand=True, padx=5, pady=5)

        hsrp_form = ctk.CTkFrame(frame)
        hsrp_form.pack(fill="x", padx=5, pady=5)

        ctk.CTkLabel(hsrp_form, text="Protocol:").grid(row=0, column=0, padx=5, pady=2)
        self.hsrp_protocol = ctk.CTkComboBox(hsrp_form, values=["hsrp", "vrrp", "glbp"])
        self.hsrp_protocol.grid(row=0, column=1, sticky="ew", padx=5, pady=2)
        self.hsrp_protocol.configure(command=self._on_hsrp_change)

        ctk.CTkLabel(hsrp_form, text="Group:").grid(row=1, column=0, padx=5, pady=2)
        self.hsrp_group = ctk.CTkEntry(hsrp_form, width=80, placeholder_text="1")
        self.hsrp_group.grid(row=1, column=1, padx=5, pady=2)
        self.hsrp_group.bind("<KeyRelease>", self._on_hsrp_change)

        ctk.CTkLabel(hsrp_form, text="Virtual IP:").grid(row=2, column=0, padx=5, pady=2)
        self.hsrp_vip = ctk.CTkEntry(hsrp_form, placeholder_text="192.168.1.254")
        self.hsrp_vip.grid(row=2, column=1, sticky="ew", padx=5, pady=2)
        self.hsrp_vip.bind("<KeyRelease>", self._on_hsrp_change)

        ctk.CTkLabel(hsrp_form, text="Priority:").grid(row=3, column=0, padx=5, pady=2)
        self.hsrp_priority = ctk.CTkEntry(hsrp_form, width=80, placeholder_text="100")
        self.hsrp_priority.grid(row=3, column=1, padx=5, pady=2)
        self.hsrp_priority.bind("<KeyRelease>", self._on_hsrp_change)

        ctk.CTkLabel(hsrp_form, text="Preempt:").grid(row=4, column=0, padx=5, pady=2)
        self.hsrp_preempt = ctk.CTkCheckBox(hsrp_form, text="", command=self._on_hsrp_change)
        self.hsrp_preempt.grid(row=4, column=1, sticky="w", padx=5, pady=2)

        ctk.CTkLabel(hsrp_form, text="Interface:").grid(row=5, column=0, padx=5, pady=2)
        self.hsrp_interface = ctk.CTkEntry(hsrp_form, placeholder_text="Vlan10")
        self.hsrp_interface.grid(row=5, column=1, sticky="ew", padx=5, pady=2)
        self.hsrp_interface.bind("<KeyRelease>", self._on_hsrp_change)

        hsrp_form.columnconfigure(1, weight=1)

    def _setup_hardening_section(self, parent):
        frame = parent

        ctk.CTkLabel(frame, text="Device Hardening", font=("Arial", 14, "bold")).pack(pady=10)

        # Banners
        banner_frame = ctk.CTkFrame(frame)
        banner_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(banner_frame, text="MOTD Banner:").grid(row=0, column=0, padx=5, pady=5)
        self.hard_motd = ctk.CTkEntry(
            banner_frame, placeholder_text="Unauthorized access prohibited"
        )
        self.hard_motd.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        self.hard_motd.bind("<KeyRelease>", self._on_hardening_change)

        ctk.CTkLabel(banner_frame, text="Login Banner:").grid(row=1, column=0, padx=5, pady=5)
        self.hard_login = ctk.CTkEntry(banner_frame, placeholder_text="Authorized users only")
        self.hard_login.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        self.hard_login.bind("<KeyRelease>", self._on_hardening_change)

        # Security settings
        sec_frame = ctk.CTkFrame(frame)
        sec_frame.pack(fill="x", padx=20, pady=5)

        self.hard_pw_enc = ctk.CTkCheckBox(
            sec_frame,
            text="Password Encryption (service password-encryption)",
            command=self._on_hardening_change,
        )
        self.hard_pw_enc.grid(row=0, column=0, sticky="w", padx=10, pady=5)

        ctk.CTkLabel(sec_frame, text="Exec Timeout (min):").grid(row=1, column=0, padx=5, pady=5)
        self.hard_timeout = ctk.CTkEntry(sec_frame, width=80, placeholder_text="10")
        self.hard_timeout.grid(row=1, column=1, padx=5, pady=5)
        self.hard_timeout.bind("<KeyRelease>", self._on_hardening_change)

        ctk.CTkLabel(sec_frame, text="Login Block (sec):").grid(row=2, column=0, padx=5, pady=5)
        self.hard_block = ctk.CTkEntry(sec_frame, width=80, placeholder_text="120")
        self.hard_block.grid(row=2, column=1, padx=5, pady=5)
        self.hard_block.bind("<KeyRelease>", self._on_hardening_change)

        ctk.CTkLabel(sec_frame, text="Max Login Attempts:").grid(row=3, column=0, padx=5, pady=5)
        self.hard_attempts = ctk.CTkEntry(sec_frame, width=80, placeholder_text="3")
        self.hard_attempts.grid(row=3, column=1, padx=5, pady=5)
        self.hard_attempts.bind("<KeyRelease>", self._on_hardening_change)

        # Logging/Monitoring
        log_frame = ctk.CTkFrame(frame)
        log_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(log_frame, text="Syslog Server:").grid(row=0, column=0, padx=5, pady=5)
        self.hard_syslog = ctk.CTkEntry(log_frame, placeholder_text="192.168.1.100")
        self.hard_syslog.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        self.hard_syslog.bind("<KeyRelease>", self._on_hardening_change)

        ctk.CTkLabel(log_frame, text="NTP Server:").grid(row=1, column=0, padx=5, pady=5)
        self.hard_ntp = ctk.CTkEntry(log_frame, placeholder_text="pool.ntp.org")
        self.hard_ntp.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        self.hard_ntp.bind("<KeyRelease>", self._on_hardening_change)

        # SNMP
        snmp_frame = ctk.CTkFrame(frame)
        snmp_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(snmp_frame, text="SNMP Community:").grid(row=0, column=0, padx=5, pady=5)
        self.hard_snmp_comm = ctk.CTkEntry(snmp_frame, placeholder_text="public")
        self.hard_snmp_comm.grid(row=0, column=1, sticky="ew", padx=5, pady=5)
        self.hard_snmp_comm.bind("<KeyRelease>", self._on_hardening_change)

        ctk.CTkLabel(snmp_frame, text="SNMP Location:").grid(row=1, column=0, padx=5, pady=5)
        self.hard_snmp_loc = ctk.CTkEntry(snmp_frame, placeholder_text="Server Room A")
        self.hard_snmp_loc.grid(row=1, column=1, sticky="ew", padx=5, pady=5)
        self.hard_snmp_loc.bind("<KeyRelease>", self._on_hardening_change)

        ctk.CTkLabel(snmp_frame, text="SNMP Contact:").grid(row=2, column=0, padx=5, pady=5)
        self.hard_snmp_contact = ctk.CTkEntry(snmp_frame, placeholder_text="admin@example.com")
        self.hard_snmp_contact.grid(row=2, column=1, sticky="ew", padx=5, pady=5)
        self.hard_snmp_contact.bind("<KeyRelease>", self._on_hardening_change)

        banner_frame.columnconfigure(1, weight=1)
        log_frame.columnconfigure(1, weight=1)
        snmp_frame.columnconfigure(1, weight=1)

    # ==================== LOAD/CLEAR METHODS FOR NEW TABS ====================

    def _load_dhcp(self):
        self.dhcp_tree.delete(*self.dhcp_tree.get_children())
        for pool in self.current_device.config.dhcp_pools:
            dns = ", ".join(pool.dns_servers) if pool.dns_servers else "—"
            self.dhcp_tree.insert(
                "",
                "end",
                values=(pool.name, pool.network, pool.default_router or "—", dns, pool.lease_days),
            )

    def _clear_dhcp_form(self):
        self.dhcp_name.delete(0, "end")
        self.dhcp_network.delete(0, "end")
        self.dhcp_router.delete(0, "end")
        self.dhcp_dns.delete(0, "end")
        self.dhcp_lease.delete(0, "end")

    def _load_nat(self):
        self._clear_nat_form()
        if self.current_device.config.nat_config:
            nat = self.current_device.config.nat_config
            self.nat_inside.delete(0, "end")
            self.nat_inside.insert(0, ", ".join(nat.inside_interfaces))
            self.nat_outside.delete(0, "end")
            self.nat_outside.insert(0, ", ".join(nat.outside_interfaces))
            self.nat_pat.delete(0, "end")
            if nat.pat_interface:
                self.nat_pat.insert(0, nat.pat_interface)
            self.nat_acl.delete(0, "end")
            if nat.access_list:
                self.nat_acl.insert(0, nat.access_list)
            self.nat_static.delete("1.0", "end")
            for mapping in nat.static_mappings:
                for inside, outside in mapping.items():
                    self.nat_static.insert("end", f"{inside}={outside}\n")

    def _clear_nat_form(self):
        self.nat_inside.delete(0, "end")
        self.nat_outside.delete(0, "end")
        self.nat_pat.delete(0, "end")
        self.nat_acl.delete(0, "end")
        self.nat_static.delete("1.0", "end")

    def _load_acl(self):
        self.acl_tree.delete(*self.acl_tree.get_children())
        for acl in self.current_device.config.acls:
            applied = ", ".join(acl.applied_interfaces) if acl.applied_interfaces else "—"
            self.acl_tree.insert("", "end", values=(acl.name, acl.type, len(acl.rules), applied))

    def _clear_acl_form(self):
        self.acl_name.delete(0, "end")
        self.acl_type.set("extended")
        self.acl_apply.delete(0, "end")
        self.acl_dir.set("in")
        self.acl_rules.delete("1.0", "end")

    def _load_portsec(self):
        if self.current_device.config.port_security:
            ps = self.current_device.config.port_security
            if ps.enabled:
                self.portsec_enabled.select()
            else:
                self.portsec_enabled.deselect()
            self.portsec_max.delete(0, "end")
            self.portsec_max.insert(0, str(ps.max_mac_addresses))
            self.portsec_violation.set(ps.violation_mode)
            self.portsec_aging.delete(0, "end")
            self.portsec_aging.insert(0, str(ps.aging_time))
            self.portsec_aging_type.set(ps.aging_type)
        else:
            self.portsec_enabled.deselect()
            self.portsec_max.delete(0, "end")
            self.portsec_max.insert(0, "1")
            self.portsec_violation.set("shutdown")
            self.portsec_aging.delete(0, "end")
            self.portsec_aging.insert(0, "0")
            self.portsec_aging_type.set("absolute")

    def _load_stp(self):
        if self.current_device.config.stp_config:
            stp = self.current_device.config.stp_config
            self.stp_mode.set(stp.mode)
            self.stp_priority.delete(0, "end")
            self.stp_priority.insert(0, str(stp.priority))
            self.stp_hello.delete(0, "end")
            self.stp_hello.insert(0, str(stp.hello_time))
            self.stp_forward.delete(0, "end")
            self.stp_forward.insert(0, str(stp.forward_delay))
            self.stp_maxage.delete(0, "end")
            self.stp_maxage.insert(0, str(stp.max_age))
            self.stp_portfast.delete(0, "end")
            self.stp_portfast.insert(0, ", ".join(stp.portfast_interfaces))
            self.stp_bpduguard.delete(0, "end")
            self.stp_bpduguard.insert(0, ", ".join(stp.bpduguard_interfaces))
        else:
            self.stp_mode.set("pvst")
            self.stp_priority.delete(0, "end")
            self.stp_priority.insert(0, "32768")
            self.stp_hello.delete(0, "end")
            self.stp_hello.insert(0, "2")
            self.stp_forward.delete(0, "end")
            self.stp_forward.insert(0, "15")
            self.stp_maxage.delete(0, "end")
            self.stp_maxage.insert(0, "20")
            self.stp_portfast.delete(0, "end")
            self.stp_bpduguard.delete(0, "end")

    def _load_etherchannel(self):
        self.ec_tree.delete(*self.ec_tree.get_children())
        for ec in self.current_device.config.etherchannels:
            members = ", ".join(ec.member_interfaces) if ec.member_interfaces else "—"
            self.ec_tree.insert("", "end", values=(ec.group_number, ec.protocol, ec.mode, members))

    def _clear_ec_form(self):
        self.ec_group.delete(0, "end")
        self.ec_protocol.set("lacp")
        self.ec_mode.set("active")
        self.ec_members.delete(0, "end")
        self.ec_lb.set("src-dst-mac")

    def _load_hsrp(self):
        self.hsrp_tree.delete(*self.hsrp_tree.get_children())
        for hsrp in self.current_device.config.hsrp_configs:
            self.hsrp_tree.insert(
                "",
                "end",
                values=(hsrp.protocol, hsrp.group, hsrp.virtual_ip, hsrp.priority, hsrp.interface),
            )

    def _clear_hsrp_form(self):
        self.hsrp_protocol.set("hsrp")
        self.hsrp_group.delete(0, "end")
        self.hsrp_vip.delete(0, "end")
        self.hsrp_priority.delete(0, "end")
        self.hsrp_preempt.deselect()
        self.hsrp_interface.delete(0, "end")

    def _load_hardening(self):
        for name in ("motd", "login", "syslog", "ntp", "snmp_comm", "snmp_loc", "snmp_contact"):
            getattr(self, f"hard_{name}").delete(0, "end")
        if self.current_device and self.current_device.config.hardening:
            h = self.current_device.config.hardening
            self.hard_motd.delete(0, "end")
            if h.banner_motd:
                self.hard_motd.insert(0, h.banner_motd)
            self.hard_login.delete(0, "end")
            if h.banner_login:
                self.hard_login.insert(0, h.banner_login)
            if h.password_encryption:
                self.hard_pw_enc.select()
            else:
                self.hard_pw_enc.deselect()
            self.hard_timeout.delete(0, "end")
            self.hard_timeout.insert(0, str(h.exec_timeout))
            self.hard_block.delete(0, "end")
            self.hard_block.insert(0, str(h.login_block_for))
            self.hard_attempts.delete(0, "end")
            self.hard_attempts.insert(0, str(h.login_attempts))
            self.hard_syslog.delete(0, "end")
            if h.logging_host:
                self.hard_syslog.insert(0, h.logging_host)
            self.hard_ntp.delete(0, "end")
            if h.ntp_server:
                self.hard_ntp.insert(0, h.ntp_server)
            self.hard_snmp_comm.delete(0, "end")
            if h.snmp_community:
                self.hard_snmp_comm.insert(0, h.snmp_community)
            self.hard_snmp_loc.delete(0, "end")
            if h.snmp_location:
                self.hard_snmp_loc.insert(0, h.snmp_location)
            self.hard_snmp_contact.delete(0, "end")
            if h.snmp_contact:
                self.hard_snmp_contact.insert(0, h.snmp_contact)
        else:
            self.hard_pw_enc.select()
            self.hard_timeout.delete(0, "end")
            self.hard_timeout.insert(0, "10")
            self.hard_block.delete(0, "end")
            self.hard_block.insert(0, "120")
            self.hard_attempts.delete(0, "end")
            self.hard_attempts.insert(0, "3")

    # ==================== EVENT HANDLERS FOR NEW TABS ====================

    def _add_dhcp_pool(self):
        if not self.current_device:
            return
        pool = DHCPPool(name="Pool1", network="192.168.10.0/24")
        self.current_device.config.dhcp_pools.append(pool)
        self._load_dhcp()

    def _remove_dhcp_pool(self):
        if not self.current_device:
            return
        sel = self.dhcp_tree.selection()
        if sel:
            item = sel[0]
            idx = self.dhcp_tree.index(item)
            self.current_device.config.dhcp_pools.pop(idx)
            self._load_dhcp()
            self._clear_dhcp_form()

    @_edit('dhcp_tree')
    def _on_dhcp_change(self, event=None):
        if not self.current_device:
            return
        sel = self.dhcp_tree.selection()
        if sel:
            item = sel[0]
            idx = self.dhcp_tree.index(item)
            pool = self.current_device.config.dhcp_pools[idx]
            pool.name = self.dhcp_name.get()
            pool.network = self.dhcp_network.get()
            pool.default_router = self.dhcp_router.get() or None
            pool.dns_servers = [d.strip() for d in self.dhcp_dns.get().split(",") if d.strip()]
            pool.lease_days = int(self.dhcp_lease.get()) if self.dhcp_lease.get() else 1
            self._load_dhcp()

    @_edit(None)
    def _on_nat_change(self, event=None):
        if not self.current_device:
            return
        if not self.current_device.config.nat_config:
            self.current_device.config.nat_config = NATConfig()
        nat = self.current_device.config.nat_config
        nat.inside_interfaces = [i.strip() for i in self.nat_inside.get().split(",") if i.strip()]
        nat.outside_interfaces = [i.strip() for i in self.nat_outside.get().split(",") if i.strip()]
        nat.pat_interface = self.nat_pat.get() or None
        nat.access_list = self.nat_acl.get() or None
        # Parse static mappings
        static_text = self.nat_static.get("1.0", "end-1c")
        nat.static_mappings = []
        for line in static_text.split("\n"):
            line = line.strip()
            if "=" in line:
                inside, outside = line.split("=", 1)
                nat.static_mappings.append({inside.strip(): outside.strip()})

    @_edit('acl_tree')
    def _on_acl_change(self, event=None):
        if not self.current_device:
            return
        sel = self.acl_tree.selection()
        if sel:
            item = sel[0]
            idx = self.acl_tree.index(item)
            acl = self.current_device.config.acls[idx]
            acl.name = self.acl_name.get()
            acl.type = self.acl_type.get()
            acl.direction = self.acl_dir.get()
            acl.applied_interfaces = [i.strip() for i in self.acl_apply.get().split(",") if i.strip()]
            rules, bad = [], []
            for number, line in enumerate(self.acl_rules.get("1.0", "end").splitlines(), 1):
                if line.strip():
                    try:
                        rules.append(parse_rule(line, acl.type))
                    except (ValueError, IndexError):
                        bad.append(str(number))
            acl.rules = rules
            self.app.status_var.set(
                f"Rule line {', '.join(bad)} is incomplete and is left out" if bad else "Rules saved")
            self._load_acl()

    def _add_acl(self):
        if not self.current_device:
            return
        acl = ACL(name="ACL1", type="extended")
        self.current_device.config.acls.append(acl)
        self._load_acl()

    def _remove_acl(self):
        if not self.current_device:
            return
        sel = self.acl_tree.selection()
        if sel:
            item = sel[0]
            idx = self.acl_tree.index(item)
            self.current_device.config.acls.pop(idx)
            self._load_acl()
            self._clear_acl_form()

    def _on_portsec_toggle(self):
        if not self.current_device:
            return
        if self.portsec_enabled.get():
            from ..models.topology import PortSecurityConfig

            self.current_device.config.port_security = PortSecurityConfig()
            self._load_portsec()
        else:
            self.current_device.config.port_security = None

    @_edit(None)
    def _on_portsec_change(self, event=None):
        if not self.current_device or not self.current_device.config.port_security:
            return
        ps = self.current_device.config.port_security
        ps.enabled = self.portsec_enabled.get()
        ps.max_mac_addresses = int(self.portsec_max.get()) if self.portsec_max.get() else 1
        ps.violation_mode = self.portsec_violation.get()
        ps.aging_time = int(self.portsec_aging.get()) if self.portsec_aging.get() else 0
        ps.aging_type = self.portsec_aging_type.get()

    @_edit(None)
    def _on_stp_change(self, event=None):
        if not self.current_device:
            return
        if not self.current_device.config.stp_config:
            self.current_device.config.stp_config = STPConfig()
        stp = self.current_device.config.stp_config
        stp.mode = self.stp_mode.get()
        stp.priority = int(self.stp_priority.get()) if self.stp_priority.get() else 32768
        stp.hello_time = int(self.stp_hello.get()) if self.stp_hello.get() else 2
        stp.forward_delay = int(self.stp_forward.get()) if self.stp_forward.get() else 15
        stp.max_age = int(self.stp_maxage.get()) if self.stp_maxage.get() else 20
        stp.portfast_interfaces = [
            i.strip() for i in self.stp_portfast.get().split(",") if i.strip()
        ]
        stp.bpduguard_interfaces = [
            i.strip() for i in self.stp_bpduguard.get().split(",") if i.strip()
        ]

    def _add_etherchannel(self):
        if not self.current_device:
            return
        ec = EtherChannelConfig(group_number=1, protocol="lacp", mode="active")
        self.current_device.config.etherchannels.append(ec)
        self._load_etherchannel()

    def _remove_etherchannel(self):
        if not self.current_device:
            return
        sel = self.ec_tree.selection()
        if sel:
            item = sel[0]
            idx = self.ec_tree.index(item)
            self.current_device.config.etherchannels.pop(idx)
            self._load_etherchannel()
            self._clear_ec_form()

    @_edit('ec_tree')
    def _on_ec_change(self, event=None):
        if not self.current_device:
            return
        sel = self.ec_tree.selection()
        if sel:
            item = sel[0]
            idx = self.ec_tree.index(item)
            ec = self.current_device.config.etherchannels[idx]
            ec.group_number = int(self.ec_group.get()) if self.ec_group.get() else 1
            ec.protocol = self.ec_protocol.get()
            ec.mode = self.ec_mode.get()
            ec.member_interfaces = [
                m.strip() for m in self.ec_members.get().split(",") if m.strip()
            ]
            ec.load_balance = self.ec_lb.get()
            self._load_etherchannel()

    def _add_hsrp(self):
        if not self.current_device:
            return
        hsrp = HSRPConfig(protocol="hsrp", group=1, virtual_ip="192.168.1.254", interface="Vlan1")
        self.current_device.config.hsrp_configs.append(hsrp)
        self._load_hsrp()

    def _remove_hsrp(self):
        if not self.current_device:
            return
        sel = self.hsrp_tree.selection()
        if sel:
            item = sel[0]
            idx = self.hsrp_tree.index(item)
            self.current_device.config.hsrp_configs.pop(idx)
            self._load_hsrp()
            self._clear_hsrp_form()

    @_edit('hsrp_tree')
    def _on_hsrp_change(self, event=None):
        if not self.current_device:
            return
        sel = self.hsrp_tree.selection()
        if sel:
            item = sel[0]
            idx = self.hsrp_tree.index(item)
            hsrp = self.current_device.config.hsrp_configs[idx]
            hsrp.protocol = self.hsrp_protocol.get()
            hsrp.group = int(self.hsrp_group.get()) if self.hsrp_group.get() else 1
            hsrp.virtual_ip = self.hsrp_vip.get()
            hsrp.priority = int(self.hsrp_priority.get()) if self.hsrp_priority.get() else 100
            hsrp.preempt = self.hsrp_preempt.get()
            hsrp.interface = self.hsrp_interface.get()
            self._load_hsrp()

    @_edit(None)
    def _on_hardening_change(self, event=None):
        if not self.current_device:
            return
        if not self.current_device.config.hardening:
            self.current_device.config.hardening = DeviceHardeningConfig()
        h = self.current_device.config.hardening
        h.banner_motd = self.hard_motd.get() or None
        h.banner_login = self.hard_login.get() or None
        h.password_encryption = self.hard_pw_enc.get()
        h.exec_timeout = int(self.hard_timeout.get()) if self.hard_timeout.get() else 10
        h.login_block_for = int(self.hard_block.get()) if self.hard_block.get() else 120
        h.login_attempts = int(self.hard_attempts.get()) if self.hard_attempts.get() else 3
        h.logging_host = self.hard_syslog.get() or None
        h.ntp_server = self.hard_ntp.get() or None
        h.snmp_community = self.hard_snmp_comm.get() or None
        h.snmp_location = self.hard_snmp_loc.get() or None
        h.snmp_contact = self.hard_snmp_contact.get() or None
